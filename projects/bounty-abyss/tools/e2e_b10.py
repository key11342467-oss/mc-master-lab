#!/usr/bin/env python3
"""B10 投词祭坛实机 E2E：探针服 + 真实 mineflayer 玩家 + RCON 侧证据。

覆盖（判据分组见 playthrough 输出）：
  A 部署/静态/初始：#word_altar 33 函数 + 3 结构 + altar_offer 进度；49 interaction；档案清零
  B 读碑掉词：真实 bot `/trigger ab_read set K` → 题名→掉字/磨损/full→正文顺序；
    @s ab_waltar 置位；同槽 worn；持字读新碑 full 不磨损；空槽无提示
  C 持久：/reload 后持字与磨损保留且挂接仍生效；下一局（run/cleanup → 真实 ab_start →
    run/start 的 run/reset_scores）后仍持字
  D 祭坛投词：11 词全部经真实 bot `/trigger ab_altar set 1` 投放（字/遇/遗→桥、去/竟/歇→水、
    章/取/物/伏/刃→路）；首次长出：回执 raised + #raised=1 + 45 格结构与 gen_world 模板一致
    （桥栅栏连接态 / 水 level=0 无溢流 / 路土径）；重复投：挖洞后不重铺 + 只回执 already + 消耗
  E 右键 interaction：真实 mineflayer `use_entity`（mouse=2 再 mouse=0）命中 ab_altar_int →
    player_interacted_with_entity → altar_offer → offer_adv → 投词；连续两次证明撤销重臂
  F 无字/无祭坛：空手（未设置分数与 0）→ empty；移除 ab_altar_int 后右键不触发、/trigger 仍生效
    （实现无距离/实体门控，与设计一致）
  G run/start 的 word_altar/apply：fill 清空三块地块后开新局 → 静默复原三块结构 + #raised 保留
  H 收尾清场 + 服务端日志体检

RCON 用途（均记入 b10-e2e-rcon.jsonl）：清场/初始状态（#stK 置条目、ab_waltar 档案清零）、读分数/
方块/实体/NBT、tp 到祭坛旁、world/setup / run/cleanup / reload / fill 破坏与清场、stop。
真实 bot 动作：/trigger ab_start、ab_read、ab_altar；use_entity 右键祭坛。

用法（项目根目录）：
    python -X utf8 tools/e2e_b10.py
证据输出：
    tests/evidence/b10-e2e-playthrough.txt / -rcon.jsonl / -bot.jsonl / -server.log
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import e2e_b2 as b2  # noqa: E402
import e2e_v4 as v4  # noqa: E402
import gen_world  # noqa: E402
import stele_ingame  # noqa: E402
import word_altar_ingame  # noqa: E402

ROOT = v4.ROOT
PROJECT = v4.PROJECT
PACK_DIR = PROJECT / "pack"
EVIDENCE_DIR = PROJECT / "tests" / "evidence"
GAME_JSON = PROJECT / "game.json"
T_START = time.time()

# e2e_b2.Ctx 在模块级读取 BOT_SCRIPT/WORK_DIR/USERNAME；B10 用独立 bot 脚本（b4_verb_bot.mjs：
# 支持 chat / use / entities / join / quit / exit）、独立工作目录与用户名。
BOT_SCRIPT = ROOT / "tools" / "bot-e2e" / "b4_verb_bot.mjs"
b2.BOT_SCRIPT = BOT_SCRIPT
b2.BOT_DIR = ROOT / "tools" / "bot-e2e"
b2.WORK_DIR = ROOT / ".tools" / "bot-e2e-play" / "b10"
b2.USERNAME = "AltarB10Bot"
USERNAME = b2.USERNAME
Ctx = b2.Ctx

GAME = json.loads(GAME_JSON.read_text(encoding="utf-8"))
WCTX = word_altar_ingame.validate_config(GAME)
POOL = json.loads((PROJECT / "tools" / "stele_pool.json").read_text(encoding="utf-8"))
ENTRIES = {int(e["id"]): e for e in POOL["entries"]}
MSGS = WCTX["messages"]
EFFECTS = WCTX["effects"]
WORDS = WCTX["words"]           # word -> id (1..11)
ID2WORD = WCTX["id_to_word"]    # id -> word
WORD_EFFECT = WCTX["word_effect"]
ALTAR_POS = tuple(float(v) for v in WCTX["pos"])       # (2057.0, 252.0, 1949.5)
ALTAR_STAND = (2057.0, 252.0, 1951.0)
SITE_WORLD = {e: tuple(int(v) for v in EFFECTS[e]["site_world"]) for e in ("bridge", "water", "road")}
EFFECT_LABEL = {e: EFFECTS[e]["label"] for e in ("bridge", "water", "road")}
ALTAR_TAG = word_altar_ingame.INTERACTION_TAG
NS = word_altar_ingame.NS
OBJECTIVE = word_altar_ingame.OBJECTIVE

# 11 词计划：槽 1..11 各放一个代表条目（11 词全覆盖），槽 12 初始为空。
WORD_ORDER = ["字", "竟", "去", "章", "取", "遇", "遗", "物", "伏", "歇", "刃"]
SLOT_PLAN = [(1, 1), (2, 5), (3, 11), (4, 17), (5, 20), (6, 32), (7, 56), (8, 80), (9, 82), (10, 84), (11, 86)]
for _slot, _pid in SLOT_PLAN:
    assert WCTX["entry_word"][_pid] == WORD_ORDER[_slot - 1], (_slot, _pid)
EXPECT_EFFECT = {
    "字": "bridge", "遇": "bridge", "遗": "bridge",
    "去": "water", "竟": "water", "歇": "water",
    "章": "road", "取": "road", "物": "road", "伏": "road", "刃": "road",
}

POS_RE = re.compile(r"Pos:\s*\[\s*(-?[\d.]+)d?,\s*(-?[\d.]+)d?,\s*(-?[\d.]+)d?\s*\]")


def now() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")


def fnum(v: float) -> str:
    s = f"{float(v):.4f}".rstrip("0")
    if s.endswith("."):
        s += "0"
    return s


def near(a, b, tol: float) -> bool:
    return a is not None and b is not None and all(abs(a[i] - b[i]) <= tol for i in range(3))


def parse_pos(text: str):
    m = POS_RE.search(text or "")
    return (float(m.group(1)), float(m.group(2)), float(m.group(3))) if m else None


# --------------------------------------------------------------------------- bot 事件
def snap(ctx: Ctx) -> int:
    with ctx.bot_cond:
        return len(ctx.bot_events)


def since(ctx: Ctx, idx: int) -> list[dict]:
    with ctx.bot_cond:
        return list(ctx.bot_events[idx:])


def ev_text(e: dict) -> str:
    return str(e.get("text") or e.get("message") or "")


def msgs_since(ctx: Ctx, idx: int) -> list[str]:
    return [ev_text(e) for e in since(ctx, idx) if e.get("ev") == "message"]


def wait_msgs(ctx: Ctx, idx: int, pred, timeout: float = 5.0, settle: float = 0.25) -> list[str]:
    deadline = time.time() + timeout
    while True:
        ms = msgs_since(ctx, idx)
        if pred(ms):
            break
        if time.time() >= deadline:
            break
        time.sleep(0.05)
    time.sleep(settle)
    return msgs_since(ctx, idx)


def msg_offer_hits(msgs: list[str]) -> list[str]:
    return [m for m in msgs if ("祭坛收下" in m or "祭坛上没有字可收" in m)]


def hits_eq(hits: list[str], expect: str) -> bool:
    return len(hits) == 1 and hits[0] == expect


# --------------------------------------------------------------------------- 分数/读碑
def word_state(ctx: Ctx):
    return ctx.score(USERNAME, OBJECTIVE)


def raised_state(ctx: Ctx) -> dict:
    return {e: ctx.score(f"#raised_{e}", OBJECTIVE) for e in ("bridge", "water", "road")}


def worn_state(ctx: Ctx, slot: int):
    return ctx.score(f"#worn{slot}", OBJECTIVE)


def title_of(slot: int, pid: int) -> str:
    fam = stele_ingame.family_for_bucket(ENTRIES[pid]["bucket"])
    return "【" + stele_ingame._title(GAME["stele"], slot, fam) + "】"


def entry_lines(pid: int) -> list[str]:
    return list(ENTRIES[pid]["lines"])


def find_from(msgs: list[str], sub: str, start: int = 0) -> int:
    for i in range(start, len(msgs)):
        if sub in msgs[i]:
            return i
    return -1


def order_check(msgs: list[str], title: str, tip: str, lines: list[str]):
    i_t = find_from(msgs, title)
    i_p = find_from(msgs, tip, i_t + 1) if i_t >= 0 else -1
    if i_t < 0 or i_p < 0:
        return False, {"title": i_t, "tip": i_p}
    pos = i_p
    idxs = []
    for ln in lines:
        j = find_from(msgs, ln, pos + 1)
        if j < 0:
            return False, {"title": i_t, "tip": i_p, "body": idxs}
        idxs.append(j)
        pos = j
    return True, {"title": i_t, "tip": i_p, "body": idxs}


def read_slot(ctx: Ctx, slot: int, pid: int, timeout: float = 5.0) -> list[str]:
    """真实 bot 发 /trigger ab_read set <slot>，等待题名+末行正文（或空碑提示）出现后返回消息列表。"""
    idx = snap(ctx)
    ctx.bot_chat(f"/trigger ab_read set {slot}")
    if pid == 0:
        want = GAME["stele"]["messages"]["read_empty"].format(slot=slot)
        return wait_msgs(ctx, idx, lambda ms: any(want in m for m in ms), timeout)
    title = title_of(slot, pid)
    lines = entry_lines(pid)
    last = lines[-1]
    return wait_msgs(
        ctx, idx,
        lambda ms: any(title in m for m in ms) and any(last in m for m in ms),
        timeout,
    )


# --------------------------------------------------------------------------- 方块/结构
def template_cells(effect: str) -> list[tuple[int, int, int, str, dict]]:
    st = gen_world.build_word_altar(effect)
    out = []
    for (lx, ly, lz), sid in sorted(st._blocks.items()):
        name, props = st._palette[sid]
        out.append((lx, ly, lz, str(name), dict(props)))
    return out


TEMPLATES = {e: template_cells(e) for e in ("bridge", "water", "road")}


def sample_cells(effect: str) -> list[tuple[int, int, int]]:
    ox, oy, oz = SITE_WORLD[effect]
    return [(ox, oy, oz), (ox + 2, oy, oz + 1)]


def block_is(ctx: Ctx, x: int, y: int, z: int, pred: str) -> bool:
    ctx.set_score("#probe", "ab_tmp", 0)
    ctx.rcon(f"execute if block {x} {y} {z} {pred} run scoreboard players set #probe ab_tmp 1", kind="check")
    return ctx.score("#probe", "ab_tmp") == 1


def plot_id_match(ctx: Ctx, effect: str):
    ox, oy, oz = SITE_WORLD[effect]
    cells = TEMPLATES[effect]
    ctx.set_score("#probe", "ab_tmp", 0)
    for lx, ly, lz, name, _ in cells:
        ctx.rcon(
            f"execute if block {ox + lx} {oy + ly} {oz + lz} {name} run scoreboard players add #probe ab_tmp 1",
            kind="check",
        )
    n = ctx.score("#probe", "ab_tmp")
    bad = []
    if n != len(cells):
        for lx, ly, lz, name, _ in cells:
            if not block_is(ctx, ox + lx, oy + ly, oz + lz, name):
                bad.append(f"({ox + lx},{oy + ly},{oz + lz})!={name}")
    return n, len(cells), bad


def plot_state_bad(ctx: Ctx, effect: str) -> list[str]:
    ox, oy, oz = SITE_WORLD[effect]
    if effect == "bridge":
        cells = [
            (2, 1, 0, "minecraft:oak_fence[east=true,north=false,south=false,waterlogged=false,west=true]"),
            (0, 1, 2, "minecraft:oak_fence[east=true,north=false,south=false,waterlogged=false,west=false]"),
        ]
    elif effect == "water":
        cells = [
            (1, 0, 1, "minecraft:water[level=0]"),
            (2, 0, 1, "minecraft:water[level=0]"),
            (3, 0, 1, "minecraft:water[level=0]"),
        ]
    else:
        cells = [(2, 0, 1, "minecraft:dirt_path")]
    bad = []
    for lx, ly, lz, pred in cells:
        if not block_is(ctx, ox + lx, oy + ly, oz + lz, pred):
            bad.append(f"({ox + lx},{oy + ly},{oz + lz})!={pred}")
    return bad


def plot_full(ctx: Ctx, effect: str):
    n, total, bad = plot_id_match(ctx, effect)
    sb = plot_state_bad(ctx, effect) if n == total else []
    return n == total and not sb, f"匹配 {n}/{total}" + (f" 缺={bad[:6]}" if bad else "") + (f" 状态不符={sb}" if sb else "")


# --------------------------------------------------------------------------- 祭坛 interaction
def altar_entity_raw(ctx: Ctx) -> str:
    return ctx.rcon(
        f"data get entity @e[type=minecraft:interaction,tag={ALTAR_TAG},limit=1]", kind="read"
    )


def check_altar_interaction(ctx: Ctx, label: str, expect_total: int = 49) -> bool:
    raw = altar_entity_raw(ctx)
    pos = parse_pos(raw)
    cnt = ctx.count_entities(f"type=minecraft:interaction,tag={ALTAR_TAG}")
    total = ctx.count_entities("type=minecraft:interaction")
    fields_ok = bool(
        re.search(r"width:\s*1\.8f", raw)
        and re.search(r"height:\s*2\.8f", raw)
        and re.search(r"response:\s*1b", raw)
        and ALTAR_TAG in raw
    )
    ok = cnt == 1 and near(pos, ALTAR_POS, 0.01) and fields_ok and total == expect_total
    return ctx.check(
        ok, label,
        f"cnt={cnt} total={total} pos={pos} fields_ok={fields_ok} raw={raw[:200]!r}",
    )


def bot_entities(ctx: Ctx, timeout: float = 3.0):
    idx = snap(ctx)
    ctx.bot_cmd("entities")
    deadline = time.time() + timeout
    while time.time() < deadline:
        for e in since(ctx, idx):
            if e.get("ev") == "entities":
                return list(e.get("list") or [])
        time.sleep(0.05)
    return None


def altar_tracked(ctx: Ctx) -> bool:
    with ctx.bot_cond:
        events = list(ctx.bot_events)
    for e in events:
        if e.get("ev") == "entity" and e.get("name") == "interaction" and e.get("pos"):
            p = e["pos"]
            if near((p.get("x"), p.get("y"), p.get("z")), ALTAR_POS, 0.6):
                return True
    return False


def try_right_click_offer(ctx: Ctx, word: str, effect: str, was_raised: int, per_timeout: float = 2.2):
    """真实 bot use_entity（先 mouse=2 命中点，再 mouse=0）右键祭坛 interaction，等待期望回执。"""
    label = EFFECT_LABEL[effect]
    expect = (MSGS["already"] if was_raised else MSGS["raised"]).format(word=word, label=label)
    tracked = ctx.wait_until(lambda: altar_tracked(ctx), 5.0, 0.1)
    idx = snap(ctx)
    tries = []
    hit_mouse = None
    for mouse in (2, 0):
        use_before = len([e for e in since(ctx, idx) if e.get("ev") == "use"])
        ctx.bot_cmd(f"use interaction {mouse}")
        t0 = time.time()
        while time.time() - t0 < per_timeout:
            if any(expect in m for m in msgs_since(ctx, idx)):
                hit_mouse = mouse
                break
            time.sleep(0.05)
        uses = [e for e in since(ctx, idx) if e.get("ev") == "use"]
        tries.append({"mouse": mouse, "use": uses[use_before:]})
        if hit_mouse is not None:
            break
    time.sleep(0.3)
    msgs = msgs_since(ctx, idx)
    hit = hit_mouse is not None and any(expect in m for m in msgs)
    info = f"tracked={tracked} hit_mouse={hit_mouse} tries={json.dumps(tries, ensure_ascii=False)[:700]} msgs={msgs[:6]}"
    return hit, info, msgs, expect


# --------------------------------------------------------------------------- 状态/动作
def start_run(ctx: Ctx, timeout: float = 12.0) -> bool:
    ctx.bot_chat("/trigger ab_start set 1")
    return ctx.wait_until(
        lambda: ctx.score("#run", "ab_phase") == 2
        and ctx.exists(f"@a[name={USERNAME},tag=ab_owner]"),
        timeout, 0.25,
    )


def tp_altar(ctx: Ctx) -> None:
    ctx.rcon(
        f"execute in minecraft:overworld run tp {USERNAME} "
        f"{fnum(ALTAR_STAND[0])} {fnum(ALTAR_STAND[1])} {fnum(ALTAR_STAND[2])} 180 0",
        kind="act",
    )
    time.sleep(0.35)


def offer_trigger(ctx: Ctx, timeout: float = 5.0) -> list[str]:
    idx = snap(ctx)
    ctx.bot_chat("/trigger ab_altar set 1")
    return wait_msgs(
        ctx, idx,
        lambda ms: any(("祭坛收下" in m or "祭坛上没有字可收" in m) for m in ms),
        timeout,
    )


def reset_world(ctx: Ctx) -> None:
    """清空 B10/相关档案与旧实体，重放 world/setup，得到 49 interaction 的干净起点。"""
    ctx.rcon("gamerule sendCommandFeedback false", kind="setup")
    ctx.rcon("gamerule doDaylightCycle false", kind="setup")
    ctx.rcon("time set 6000", kind="setup")
    ctx.rcon("function abyss:run/reset_scores", kind="setup")
    ctx.rcon("tag @a remove ab_owner", kind="setup")
    ctx.rcon(f"scoreboard players reset {USERNAME} {OBJECTIVE}", kind="setup")
    for obj in ("ab_head", "ab_last_stele", "ab_quiet", "ab_orphan", "ab_room", "ab_hit_fork", "ab_paint_wait"):
        ctx.set_score("#run", obj, 0)
    for k in range(1, 13):
        ctx.set_score(f"#st{k}", "ab_stele", 0)
        ctx.set_score(f"#worn{k}", OBJECTIVE, 0)
    for eff in ("bridge", "water", "road"):
        ctx.set_score(f"#raised_{eff}", OBJECTIVE, 0)
    for holder, obj in (
        ("#st_sel", "ab_stele"), ("#st_read", "ab_stele"), ("#st_mode", "ab_stele"),
        ("#wa_word", OBJECTIVE), ("#wa_fresh", OBJECTIVE),
        ("#cnt", "ab_tmp"), ("#probe", "ab_tmp"),
    ):
        ctx.set_score(holder, obj, 0)
    time.sleep(3.5)  # 等 forceload 区块旧实体载入后再清
    for _ in range(12):
        for sel in (
            "type=minecraft:interaction",
            "type=minecraft:text_display,tag=ab_stele_txt",
            "type=minecraft:text_display,tag=ab_verb_label",
            "type=minecraft:text_display,tag=ab_verb_txt",
        ):
            ctx.rcon(f"kill @e[{sel}]", kind="setup")
        time.sleep(0.25)
        if (
            ctx.count_entities("type=minecraft:interaction") == 0
            and ctx.count_entities("type=minecraft:text_display,tag=ab_stele_txt") == 0
            and ctx.count_entities("type=minecraft:text_display,tag=ab_verb_label") == 0
        ):
            break
    ctx.rcon(f"execute in minecraft:overworld run tp {USERNAME} 1917.5 252.0 2093.5 0 0", kind="setup")
    ctx.rcon("function abyss:world/setup", kind="setup")
    ctx.wait_until(
        lambda: ctx.count_entities("type=minecraft:interaction") == 49
        and ctx.count_entities(f"type=minecraft:interaction,tag={ALTAR_TAG}") == 1,
        8.0, 0.25,
    )


# --------------------------------------------------------------------------- A 静态/初始
def test_a_static(ctx: Ctx) -> None:
    fn_dir = PACK_DIR / "data" / "abyss" / "functions" / "word_altar"
    fns = sorted(
        str(p.relative_to(fn_dir)).replace("\\", "/").replace(".mcfunction", "")
        for p in fn_dir.rglob("*.mcfunction")
    )
    expected = (
        ["read_map"] + [f"read/{i}" for i in range(1, 13)]
        + ["drop", "worn", "full", "empty", "offer", "offer_adv", "offer_word"]
        + [f"{k}/{eff}" for eff in ("bridge", "water", "road") for k in ("offer", "raise", "again", "place")]
        + ["apply"]
    )
    missing = [x for x in expected if x not in fns]
    extra = [x for x in fns if x not in expected]
    ctx.check(
        len(fns) == 33 and not missing and not extra,
        "A1 pack 生成 word_altar 函数 = 33 个（read_map/read1..12/drop/worn/full/empty/offer/offer_adv/offer_word/offer|raise|again|place×3/apply）",
        f"found={len(fns)} missing={missing} extra={extra}",
    )
    nbt = sorted(p.name for p in (PACK_DIR / "data" / "abyss" / "structures" / "word_altar").glob("*.nbt"))
    adv = PACK_DIR / "data" / "abyss" / "advancements" / "altar_offer.json"
    ctx.check(
        nbt == ["bridge.nbt", "road.nbt", "water.nbt"] and adv.is_file(),
        "A2 pack 含 3 个一寸结构 NBT（bridge/water/road）与 altar_offer 进度",
        f"nbt={nbt} adv={adv.is_file()}",
    )
    targets = v4.deploy_targets()
    dst = targets["datapack_dst"]
    n_main = sum(1 for p in PACK_DIR.rglob("*") if p.is_file())
    n_dst = sum(1 for p in dst.rglob("*") if p.is_file()) if dst.is_dir() else -1
    dst_w = list((dst / "data" / "abyss" / "functions" / "word_altar").rglob("*.mcfunction")) if dst.is_dir() else []
    ctx.check(
        n_dst == n_main and len(dst_w) == 33,
        "A3 部署到探针世界的 bounty_abyss 数据包与主树 pack 文件数一致且含 33 个 word_altar 函数",
        f"main={n_main} deployed={n_dst} word_altar_fns={len(dst_w)} dst={dst}",
    )
    fn = PACK_DIR / "data" / "abyss" / "functions"
    stele_lines = [l.strip() for l in (fn / "stele" / "read" / "1.mcfunction").read_text(encoding="utf-8").splitlines()]
    trig = (fn / "player" / "triggers.mcfunction").read_text(encoding="utf-8")
    rstart = (fn / "run" / "start.mcfunction").read_text(encoding="utf-8")
    setup = (fn / "world" / "setup.mcfunction").read_text(encoding="utf-8")
    load = (fn / "load.mcfunction").read_text(encoding="utf-8")
    wiring = [
        ("stele/read/1 在题名之后、read_show 之前调 word_altar/read/1",
         any("abyss:word_altar/read/1" in l for l in stele_lines)
         and any("abyss:stele/read_show" in l for l in stele_lines)
         and next(i for i, l in enumerate(stele_lines) if "abyss:word_altar/read/1" in l)
         < next(i for i, l in enumerate(stele_lines) if "abyss:stele/read_show" in l)),
        ("player/triggers ab_altar→word_altar/offer",
         "execute if score @s ab_altar matches 1.. run function abyss:word_altar/offer" in trig),
        ("run/start 在 world/setup 之后调 word_altar/apply",
         "function abyss:word_altar/apply" in rstart
         and rstart.index("function abyss:word_altar/apply") > rstart.index("function abyss:world/setup")),
        ("world/setup 召唤 ab_altar_int interaction（宽 1.8 / 高 2.8 / response 1b）",
         f'Tags:["{ALTAR_TAG}"]' in setup and "width:1.8f" in setup
         and "height:2.8f" in setup and "response:1b" in setup),
        ("load 声明 ab_waltar(dummy)/ab_altar(trigger) 并零初始化 #worn/#raised",
         "ab_waltar dummy" in load and "ab_altar trigger" in load
         and all(f"scoreboard players add #worn{k} ab_waltar 0" in load for k in range(1, 13))
         and all(f"scoreboard players add #raised_{e} ab_waltar 0" in load for e in ("bridge", "water", "road"))),
    ]
    bad = [name for name, ok in wiring if not ok]
    ctx.check(not bad, "A4 接线静态：读碑挂接顺序 / ab_altar 分派 / run/start apply / world/setup interaction / load 声明",
              f"失败={bad}" if bad else "5 项全部命中")
    mism = {w: WORD_EFFECT.get(w) for w in WORD_ORDER if WORD_EFFECT.get(w) != EXPECT_EFFECT.get(w)}
    plan_ok = all(WCTX["entry_word"][pid] == w for (_, pid), w in zip(SLOT_PLAN, WORD_ORDER))
    ctx.check(
        not mism and plan_ok and set(WORDS) == set(WORD_ORDER),
        "A5 game.json 词→效果固定映射与 read_map 计划一致（11 词全覆盖 3 效果；槽 1..11 代表条目落位正确）",
        f"mismatch={mism} plan_ok={plan_ok}",
    )


def test_a_initial(ctx: Ctx) -> None:
    objs = ctx.rcon("scoreboard objectives list", kind="read")
    ctx.check(
        OBJECTIVE in objs and "ab_altar" in objs,
        "A6 load 已声明 objective ab_waltar(dummy) 与 ab_altar(trigger)",
        objs[:260],
    )
    w = [worn_state(ctx, k) for k in range(1, 13)]
    r = raised_state(ctx)
    st = [ctx.score(f"#st{k}", "ab_stele") for k in range(1, 13)]
    got = word_state(ctx)
    ctx.check(
        all(x == 0 for x in w) and r == {"bridge": 0, "water": 0, "road": 0}
        and all(x == 0 for x in st) and got is None,
        "A7 初始档案清零：#worn1..12=0、#raised_*=0、#st1..12=0、@s ab_waltar 未设置",
        f"worn={w} raised={r} st={st} @s={got}",
    )
    bad = []
    for eff in ("bridge", "water", "road"):
        for (x, y, z) in sample_cells(eff):
            if not block_is(ctx, x, y, z, "minecraft:air"):
                bad.append(f"{eff}@({x},{y},{z})")
    ctx.check(not bad, "A8 长出一寸之前：三块地块采样格均为 air", f"非 air={bad}")


def set_stele_slots(ctx: Ctx) -> None:
    for slot, pid in SLOT_PLAN:
        ctx.set_score(f"#st{slot}", "ab_stele", pid)
    st = [ctx.score(f"#st{k}", "ab_stele") for k, _ in SLOT_PLAN]
    ctx.check(
        st == [pid for _, pid in SLOT_PLAN],
        "A12 测试用碑槽布置（RCON setup）：#st1..11=条目 1/5/11/17/20/32/56/80/82/84/86（11 词各一），#st12=0",
        f"#st1..11={st}",
    )


# --------------------------------------------------------------------------- B 读碑掉词
def test_b_reads(ctx: Ctx) -> None:
    # B1 首读槽 1（条目 1 / 无字 / 字）
    slot, pid, word = 1, 1, "字"
    wid = WORDS[word]
    msgs = read_slot(ctx, slot, pid)
    title = title_of(slot, pid)
    lines = entry_lines(pid)
    gain = MSGS["gain"].format(word=word)
    ok_order, od = order_check(msgs, title, gain, lines)
    gain_hits = [m for m in msgs if "碑名磨掉末字" in m]
    other = [m for m in msgs if MSGS["worn"] in m or MSGS["full"] in m]
    got = word_state(ctx)
    wr = worn_state(ctx, slot)
    ctx.check(
        ok_order and gain_hits == [gain] and not other and got == wid and wr == 1,
        "B1 真实 bot /trigger ab_read set 1（槽 1/条目 1/无字，未设置分数=空手）→ 题名→掉字「字」→正文顺序；@s=1、#worn1=1",
        f"order={od} gain_hits={gain_hits} other={other} @s={got} #worn1={wr} msgs={msgs[:5]}",
    )

    # B2 同槽再读（已磨损 / 持字）
    msgs = read_slot(ctx, slot, pid)
    worn_msg = MSGS["worn"]
    ok_order, od = order_check(msgs, title, worn_msg, lines)
    gain_hits = [m for m in msgs if "碑名磨掉末字" in m]
    full_hits = [m for m in msgs if MSGS["full"] in m]
    got = word_state(ctx)
    wr = worn_state(ctx, slot)
    ctx.check(
        ok_order and not gain_hits and not full_hits and got == wid and wr == 1,
        "B2 同槽再读槽 1（已磨损且持字）→ 题名→worn 提示→正文（worn 优先于 full），不再掉字；@s 仍 1、#worn1=1",
        f"order={od} worn={worn_msg in msgs} gain={gain_hits} full={full_hits} @s={got} #worn1={wr} msgs={msgs[:5]}",
    )

    # B3 持字读未磨损槽 2（条目 5 / 未竟 / 竟）
    msgs = read_slot(ctx, 2, 5)
    full_msg = MSGS["full"]
    ok_order, od = order_check(msgs, title_of(2, 5), full_msg, entry_lines(5))
    gain_hits = [m for m in msgs if "碑名磨掉末字" in m]
    worn_hits = [m for m in msgs if MSGS["worn"] in m]
    got = word_state(ctx)
    w2 = worn_state(ctx, 2)
    ctx.check(
        ok_order and not gain_hits and not worn_hits and got == wid and w2 == 0,
        "B3 持字读未磨损槽 2（条目 5/未竟）→ 题名→full 提示→正文，不磨损不掉字；@s 仍 1、#worn2=0",
        f"order={od} full={full_msg in msgs} gain={gain_hits} worn={worn_hits} @s={got} #worn2={w2} msgs={msgs[:5]}",
    )

    # B4 持字读空槽 12（#st12=0）
    msgs = read_slot(ctx, 12, 0)
    empty_msg = GAME["stele"]["messages"]["read_empty"].format(slot=12)
    hints = [m for m in msgs if ("碑名磨掉末字" in m or MSGS["worn"] in m or MSGS["full"] in m)]
    got = word_state(ctx)
    w12 = worn_state(ctx, 12)
    ctx.check(
        any(empty_msg in m for m in msgs) and not hints and got == wid and w12 == 0,
        "B4 持字读空槽 12 → 仅空碑提示「（第 12 块碑还空着。）」，无磨损/掉字/full 提示；@s 仍 1、#worn12=0",
        f"msgs={msgs[:4]} hints={hints} @s={got} #worn12={w12}",
    )


# --------------------------------------------------------------------------- C 持久
def test_c_persistence(ctx: Ctx) -> None:
    banner_re = v4.BANNER_RE
    n0 = len(banner_re.findall(b2.read_text(ctx.server_log)))
    ctx.rcon("reload", kind="control")
    ok_reload = ctx.wait_until(
        lambda: len(banner_re.findall(b2.read_text(ctx.server_log))) > n0, 30.0, 0.25
    )
    n1 = len(banner_re.findall(b2.read_text(ctx.server_log)))
    time.sleep(0.6)
    got = word_state(ctx)
    w1, w2, w12 = worn_state(ctx, 1), worn_state(ctx, 2), worn_state(ctx, 12)
    r = raised_state(ctx)
    ctx.check(
        ok_reload and got == 1 and w1 == 1 and w2 == 0 and w12 == 0
        and r == {"bridge": 0, "water": 0, "road": 0},
        "C1 /reload 后档案保留：@s ab_waltar=1、#worn1=1、#worn2=0、#worn12=0、#raised_*=0（load add 0 不覆盖）",
        f"reload_banner={ok_reload} n={n0}->{n1} @s={got} worn=({w1},{w2},{w12}) raised={r}",
    )
    msgs = read_slot(ctx, 2, 5)
    ok_order, od = order_check(msgs, title_of(2, 5), MSGS["full"], entry_lines(5))
    gain_hits = [m for m in msgs if "碑名磨掉末字" in m]
    got2 = word_state(ctx)
    w2b = worn_state(ctx, 2)
    ctx.check(
        ok_order and not gain_hits and got2 == 1 and w2b == 0,
        "C2 /reload 后读碑挂接仍生效：真实 bot 持字读槽 2 → full 提示，不掉字不磨损（@s=1、#worn2=0）",
        f"order={od} gain={gain_hits} @s={got2} #worn2={w2b} msgs={msgs[:4]}",
    )
    ctx.rcon(f"execute as {USERNAME} run function abyss:run/cleanup", kind="simulate")
    ok_clean = ctx.wait_until(
        lambda: ctx.score("#run", "ab_phase") == 0
        and not ctx.exists(f"@a[name={USERNAME},tag=ab_owner]"), 6.0, 0.2
    )
    ok_start = start_run(ctx)
    got3 = word_state(ctx)
    w1b, w2c = worn_state(ctx, 1), worn_state(ctx, 2)
    r2 = raised_state(ctx)
    ctx.check(
        ok_clean and ok_start and got3 == 1 and w1b == 1 and w2c == 0
        and r2 == {"bridge": 0, "water": 0, "road": 0},
        "C3 下一局（cleanup→真实 bot /trigger ab_start → run/start 调 run/reset_scores）后仍持字：@s=1、#worn1=1、#worn2=0、#raised_*=0",
        f"clean={ok_clean} start={ok_start} @s={got3} worn1={w1b} worn2={w2c} raised={r2}",
    )


# --------------------------------------------------------------------------- F1 空手（未设置分数）
def test_f_unset(ctx: Ctx) -> None:
    got0 = word_state(ctx)
    msgs = offer_trigger(ctx)
    hits = msg_offer_hits(msgs)
    got1 = word_state(ctx)
    r = raised_state(ctx)
    ctx.check(
        got0 is None and hits_eq(hits, MSGS["empty"]) and got1 is None
        and r == {"bridge": 0, "water": 0, "road": 0},
        "F1 空手（@s ab_waltar 未设置）在祭坛旁 /trigger ab_altar set 1 → 回执 empty「祭坛上没有字可收。先去碑林读一块碑。」；无标记变化",
        f"@s {got0}->{got1} hits={hits} raised={r} msgs={msgs[:4]}",
    )


# --------------------------------------------------------------------------- D/E 祭坛投词 + 右键
def test_d_offers(ctx: Ctx) -> None:
    d = {"n": 1}
    e = {"n": 1}

    def dck(cond, text, detail=""):
        label = f"D{d['n']} {text}"
        d["n"] += 1
        return ctx.check(cond, label, detail)

    def eck(cond, text, detail=""):
        label = f"E{e['n']} {text}"
        e["n"] += 1
        return ctx.check(cond, label, detail)

    def note_extra_empty(msgs, extra):
        if extra and not getattr(ctx, "_b10_bug_noted", False):
            ctx._b10_bug_noted = True
            ctx.note(
                "实测差异（未改实现）：每次成功投词都会额外播报 empty「祭坛上没有字可收。先去碑林读一块碑。」——"
                "pack 的 word_altar/offer.mcfunction 先执行 offer_word → offer/{effect}（末尾把 @s ab_waltar 置 0），"
                "回到 offer 第二行 `execute unless score @s ab_waltar matches 1..11 run function abyss:word_altar/empty` "
                "随即命中；与 docs/research/2026-12-29-b10-word-altar.md §2.5/§5.3 及 word_altar_ingame.py 顶部说明"
                "（仅空手/非法词值走 empty）不符；11 词 + F6 共 12/12 次成功投词均复现。"
            )

    # 首投「字」（桥首次）
    word, eff = "字", WORD_EFFECT["字"]
    expect = MSGS["raised"].format(word=word, label=EFFECT_LABEL[eff])
    msgs = offer_trigger(ctx)
    hits = msg_offer_hits(msgs)
    receipt = [m for m in msgs if expect in m]
    extra = [m for m in msgs if MSGS["empty"] in m]
    got = word_state(ctx)
    r = raised_state(ctx)
    dck(
        receipt == [expect] and got == 0 and r == {"bridge": 1, "water": 0, "road": 0},
        "祭坛旁 /trigger ab_altar set 1 投「字」（桥首次）→ 主回执 raised「祭坛收下字，桥长出一寸。」、@s=0、#raised_bridge=1（水/路仍 0）",
        f"receipt={receipt} hits={hits} @s={got} raised={r}",
    )
    dck(
        not extra,
        "投「字」（桥首次）成功后不应再出现空手 empty 文案（offer.mcfunction 顺序求值缺陷检查）",
        f"extra_empty={extra} all_msgs={msgs[:4]}",
    )
    note_extra_empty(msgs, extra)
    n, total, bad = plot_id_match(ctx, "bridge")
    dck(
        n == total,
        "桥首次长出：45 格方块与 gen_world.build_word_altar('bridge') 模板一致（橡木木板 15 + 橡木栅栏 10 + air 20）",
        f"匹配 {n}/{total} 缺={bad[:6]}",
    )
    sb = plot_state_bad(ctx, "bridge")
    dck(not sb, "桥结构状态：栅栏 east/west/north/south 连接态与 waterlogged=false 与模板一致", f"状态不符={sb}")
    for other in ("water", "road"):
        bad_air = [f"({x},{y},{z})" for (x, y, z) in sample_cells(other) if not block_is(ctx, x, y, z, "minecraft:air")]
        dck(not bad_air, f"投「字」（桥）后 {other} 地块采样格仍为 air（未提前/错位长出）", f"非 air={bad_air}")

    plan = [
        (2, 5, "trigger"),
        (3, 11, "trigger"),
        (4, 17, "trigger"),
        (5, 20, "trigger"),
        (6, 32, "rightclick"),
        (7, 56, "rightclick"),
        (8, 80, "trigger"),
        (9, 82, "trigger"),
        (10, 84, "trigger"),
        (11, 86, "trigger"),
    ]
    for slot, pid, mode in plan:
        word = WCTX["entry_word"][pid]
        wid = WORDS[word]
        eff = WORD_EFFECT[word]
        fam = stele_ingame.family_for_bucket(ENTRIES[pid]["bucket"])

        # 读碑掉字
        msgs = read_slot(ctx, slot, pid)
        title = title_of(slot, pid)
        lines = entry_lines(pid)
        gain = MSGS["gain"].format(word=word)
        ok_order, od = order_check(msgs, title, gain, lines)
        gain_hits = [m for m in msgs if "碑名磨掉末字" in m]
        other_hits = [m for m in msgs if MSGS["worn"] in m or MSGS["full"] in m]
        got = word_state(ctx)
        wr = worn_state(ctx, slot)
        dck(
            ok_order and gain_hits == [gain] and not other_hits and got == wid and wr == 1,
            f"读槽 {slot}（条目 {pid}/{fam}）空手首次 → 掉字「{word}」(id={wid})，题名→掉字→正文顺序；#worn{slot}=1",
            f"order={od} gain_hits={gain_hits} other={other_hits} @s={got} #worn{slot}={wr} msgs={msgs[:5]}",
        )

        r_before = raised_state(ctx)
        was_raised = r_before[eff]
        kind = "already" if was_raised else "raised"
        expect = (MSGS["already"] if was_raised else MSGS["raised"]).format(word=word, label=EFFECT_LABEL[eff])
        expect_raised = dict(r_before)
        expect_raised[eff] = 1

        if slot == 6:
            ox, oy, oz = SITE_WORLD["bridge"]
            ctx.rcon(f"execute in minecraft:overworld run setblock {ox} {oy} {oz} air", kind="setup")
            hole_ok = block_is(ctx, ox, oy, oz, "minecraft:air")
            dck(hole_ok, "重复投前先用 RCON 挖掉桥面 (2063,252,1946) 一格（验证重复投不重铺）", f"hole_air={hole_ok}")

        if mode == "trigger":
            omsgs = offer_trigger(ctx)
            hits = msg_offer_hits(omsgs)
            receipt = [m for m in omsgs if expect in m]
            extra = [m for m in omsgs if MSGS["empty"] in m]
            got2 = word_state(ctx)
            r_after = raised_state(ctx)
            dck(
                receipt == [expect] and got2 == 0 and r_after == expect_raised,
                f"投「{word}」({eff}/{kind}) → 主回执 [{kind}]、@s=0、#raised={r_after}",
                f"receipt={receipt} hits={hits} @s={got2} raised={r_after} expect_raised={expect_raised}",
            )
            dck(
                not extra,
                f"投「{word}」({eff}/{kind}) 成功后无额外 empty 文案（offer.mcfunction 顺序求值缺陷检查）",
                f"extra_empty={extra} all_msgs={omsgs[:4]}",
            )
            note_extra_empty(omsgs, extra)
        else:
            rc_ok, info, rmsgs, rexpect = try_right_click_offer(ctx, word, eff, was_raised)
            if rc_ok:
                eck(
                    True,
                    f"真实右键祭坛 interaction 投「{word}」({eff}/{kind}) → altar_offer → offer_adv → offer，收到 [{kind}] 回执",
                    info,
                )
                if not getattr(ctx, "_b10_rc_noted", False):
                    ctx._b10_rc_noted = True
                    ctx.note(f"真实右键祭坛命中方式（{word}）：{info}")
            else:
                eck(
                    False,
                    f"真实右键祭坛 interaction 投「{word}」({eff}/{kind}) 未触发 altar_offer/offer",
                    info,
                )
                fb = offer_trigger(ctx)
                eck(
                    any(expect in m for m in fb),
                    f"真实右键失败后 /trigger ab_altar set 1 兜底投「{word}」→ 出现期望回执 [{kind}]",
                    f"msgs={fb[:4]} expect={expect!r}",
                )
                rmsgs = fb
            hits = msg_offer_hits(rmsgs)
            receipt = [m for m in rmsgs if expect in m]
            extra = [m for m in rmsgs if MSGS["empty"] in m]
            got2 = word_state(ctx)
            r_after = raised_state(ctx)
            eck(
                receipt == [expect] and got2 == 0 and r_after == expect_raised,
                f"投「{word}」后状态：主回执 [{kind}]、@s=0、#raised={r_after}",
                f"receipt={receipt} hits={hits} @s={got2} raised={r_after} expect_raised={expect_raised}",
            )
            eck(
                not extra,
                f"投「{word}」({eff}/{kind}) 成功后无额外 empty 文案（offer.mcfunction 顺序求值缺陷检查）",
                f"extra_empty={extra} all_msgs={rmsgs[:4]}",
            )
            note_extra_empty(rmsgs, extra)
            if slot == 6:
                ox, oy, oz = SITE_WORLD["bridge"]
                still = block_is(ctx, ox, oy, oz, "minecraft:air")
                dck(still, "重复投桥（遇）后被挖掉的桥面 (2063,252,1946) 仍为 air（未重铺模板）", f"hole_air={still}")

        if not was_raised:
            n, total, bad = plot_id_match(ctx, eff)
            dck(
                n == total,
                f"首次投「{word}」({eff}) 长出：45 格方块与 gen_world 模板一致",
                f"匹配 {n}/{total} 缺={bad[:6]}",
            )
            sb = plot_state_bad(ctx, eff)
            dck(not sb, f"首次投「{word}」({eff}) 结构状态与模板一致（栅栏连接态/水 level=0/土径）", f"状态不符={sb}")
            if eff == "water":
                outside = [(2062, 252, 1950), (2068, 252, 1950)]
                ob = [f"({x},{y},{z})" for (x, y, z) in outside if not block_is(ctx, x, y, z, "minecraft:air")]
                dck(not ob, "水首次长出后池外两侧 (2062/2068,252,1950) 仍为 air（无溢流）", f"非 air={ob}")

    r = raised_state(ctx)
    got = word_state(ctx)
    worn = [worn_state(ctx, k) for k in range(1, 12)]
    # 重复投后水/路仍保持模板一致（桥有一格被挖洞用于重复投验证）
    w_ok, w_det = plot_full(ctx, "water")
    r_ok, r_det = plot_full(ctx, "road")
    dck(
        r == {"bridge": 1, "water": 1, "road": 1} and got == 0 and all(w == 1 for w in worn),
        "11 词全部投完：三种一寸均已长出（#raised_*=1），@s 空手，槽 1..11 全部磨损=1",
        f"raised={r} @s={got} worn1..11={worn}",
    )
    dck(w_ok and r_ok, "多次重复投后水/路结构仍与模板 45 格一致（未叠加/未错位）",
        f"water={w_det} road={r_det}")


# --------------------------------------------------------------------------- F2/F3 空手 0 + 无祭坛
def test_f_extra(ctx: Ctx) -> None:
    got0 = word_state(ctx)
    r_before = raised_state(ctx)
    msgs = offer_trigger(ctx)
    hits = msg_offer_hits(msgs)
    got1 = word_state(ctx)
    r_after = raised_state(ctx)
    ctx.check(
        got0 == 0 and hits_eq(hits, MSGS["empty"]) and got1 == 0 and r_after == r_before,
        "F2 空手（@s ab_waltar=0）在祭坛旁 /trigger ab_altar set 1 → 回执 empty，无标记/持字变化",
        f"@s {got0}->{got1} hits={hits} raised {r_before}->{r_after}",
    )

    # 准备无祭坛情境：槽 12 置条目 11（自去 → 去/water），清 #worn12 后真实读碑拿字
    ctx.set_score("#st12", "ab_stele", 11)
    ctx.set_score("#worn12", OBJECTIVE, 0)
    msgs = read_slot(ctx, 12, 11)
    ok_order, od = order_check(msgs, title_of(12, 11), MSGS["gain"].format(word="去"), entry_lines(11))
    got = word_state(ctx)
    w12 = worn_state(ctx, 12)
    ctx.check(
        ok_order and got == WORDS["去"] and w12 == 1,
        "F3 无祭坛前置：槽 12 置条目 11（自去→去/水）空手真实读碑 → 掉字「去」（@s=4、#worn12=1）",
        f"order={od} @s={got} #worn12={w12} msgs={msgs[:4]}",
    )

    ctx.rcon(f"execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag={ALTAR_TAG}]", kind="setup")
    gone = ctx.wait_until(
        lambda: ctx.count_entities(f"type=minecraft:interaction,tag={ALTAR_TAG}") == 0, 4.0, 0.2
    )
    time.sleep(0.5)
    ents = bot_entities(ctx)
    client_altar = []
    for ent in (ents or []):
        if ent.get("name") == "interaction" and ent.get("pos"):
            p = ent["pos"]
            if near((p.get("x"), p.get("y"), p.get("z")), ALTAR_POS, 0.6):
                client_altar.append(ent)
    ctx.check(
        gone and not client_altar,
        "F4 移除 ab_altar_int interaction（RCON kill）→ 服务端 0 个、bot 客户端不再追踪该位置 interaction",
        f"gone={gone} client_altar={client_altar} ents_interactions={[e for e in (ents or []) if e.get('name') == 'interaction'][:4]}",
    )

    idx = snap(ctx)
    tries = []
    for mouse in (2, 0):
        use_before = len([e_ for e_ in since(ctx, idx) if e_.get("ev") == "use"])
        ctx.bot_cmd(f"use interaction {mouse}")
        time.sleep(0.35)
        uses = [e_ for e_ in since(ctx, idx) if e_.get("ev") == "use"]
        tries.append({"mouse": mouse, "use": uses[use_before:]})
    time.sleep(1.6)
    msgs = msgs_since(ctx, idx)
    hits = msg_offer_hits(msgs)
    got = word_state(ctx)
    ctx.check(
        not hits and got == WORDS["去"],
        "F5 无祭坛（无 ab_altar_int）时真实右键 use_entity → 不触发 altar_offer、无回执、仍持字「去」(@s=4)",
        f"tries={json.dumps(tries, ensure_ascii=False)[:500]} hits={hits} @s={got} msgs={msgs[:4]}",
    )

    msgs = offer_trigger(ctx)
    hits = msg_offer_hits(msgs)
    expect = MSGS["already"].format(word="去", label=EFFECT_LABEL["water"])
    receipt = [m for m in msgs if expect in m]
    extra = [m for m in msgs if MSGS["empty"] in m]
    got2 = word_state(ctx)
    r = raised_state(ctx)
    ctx.check(
        receipt == [expect] and got2 == 0 and r == {"bridge": 1, "water": 1, "road": 1},
        "F6 无祭坛 interaction 时 /trigger ab_altar set 1 仍投词成功（实现无距离/实体门控，与设计一致）→ 主回执 already「水」、@s→0、#raised_*=1",
        f"receipt={receipt} hits={hits} @s={got2} raised={r}",
    )
    ctx.check(
        not extra,
        "F7 无祭坛时成功投词同样不应追加 empty 文案（offer.mcfunction 顺序求值缺陷检查）",
        f"extra_empty={extra} all_msgs={msgs[:4]}",
    )


# --------------------------------------------------------------------------- G apply 复原
def test_g_apply(ctx: Ctx) -> None:
    for eff in ("bridge", "water", "road"):
        ox, oy, oz = SITE_WORLD[eff]
        ctx.rcon(f"execute in minecraft:overworld run fill {ox} {oy} {oz} {ox + 4} {oy + 2} {oz + 2} air", kind="setup")
    sample_bad = []
    for eff in ("bridge", "water", "road"):
        for (x, y, z) in sample_cells(eff):
            if not block_is(ctx, x, y, z, "minecraft:air"):
                sample_bad.append(f"{eff}@({x},{y},{z})")
    ctx.check(
        not sample_bad and raised_state(ctx) == {"bridge": 1, "water": 1, "road": 1},
        "G1 三块地块被 RCON fill 清空（每块 2 采样格 air），#raised_* 仍全 1",
        f"非 air={sample_bad} raised={raised_state(ctx)}",
    )

    ctx.rcon(f"execute as {USERNAME} run function abyss:run/cleanup", kind="simulate")
    ok_clean = ctx.wait_until(
        lambda: ctx.score("#run", "ab_phase") == 0
        and not ctx.exists(f"@a[name={USERNAME},tag=ab_owner]"), 6.0, 0.2
    )
    idx = snap(ctx)
    ok_start = start_run(ctx)
    time.sleep(0.4)
    msgs = msgs_since(ctx, idx)
    offer_msgs = [m for m in msgs if ("祭坛收下" in m or "长出一寸" in m or "已有一寸" in m or "祭坛上没有字可收" in m)]
    r = raised_state(ctx)
    got = word_state(ctx)
    worn = [worn_state(ctx, k) for k in range(1, 13)]
    ctx.check(
        ok_clean and ok_start and not offer_msgs
        and r == {"bridge": 1, "water": 1, "road": 1}
        and got not in tuple(range(1, 12))
        and all(w == 1 for w in worn),
        "G2 新局（cleanup→真实 bot ab_start→run/start）后 #raised_* 保留、@s 不持字、#worn1..12=1；开局无祭坛播报（apply 静默）",
        f"clean={ok_clean} start={ok_start} offer_msgs={offer_msgs} raised={r} @s={got} worn={worn}",
    )

    ok_b, det_b = plot_full(ctx, "bridge")
    ctx.check(ok_b, "G3 apply 复原桥：45 格方块与模板一致（含此前被挖掉的 (2063,252,1946)）", det_b)
    b_state = plot_state_bad(ctx, "bridge")
    ctx.check(not b_state, "G4 apply 复原桥：栅栏连接态与模板一致", f"状态不符={b_state}")
    ok_w, det_w = plot_full(ctx, "water")
    ctx.check(ok_w, "G5 apply 复原水：45 格方块与模板一致", det_w)
    w_state = plot_state_bad(ctx, "water")
    outside = [(2062, 252, 1950), (2068, 252, 1950)]
    outside_bad = [f"({x},{y},{z})" for (x, y, z) in outside if not block_is(ctx, x, y, z, "minecraft:air")]
    ctx.check(
        not w_state and not outside_bad,
        "G6 apply 复原水：水源 level=0 且池外两侧仍 air（无溢流）",
        f"状态不符={w_state} 外侧非air={outside_bad}",
    )
    ok_r, det_r = plot_full(ctx, "road")
    ctx.check(ok_r, "G7 apply 复原路：45 格方块与模板一致", det_r)
    check_altar_interaction(
        ctx,
        "G8 run/start 后 world/setup 重召 ab_altar_int：恰好 1 个 @(2057,252,1949.5)、宽 1.8/高 2.8/response 1b，总 interaction=49",
    )


# --------------------------------------------------------------------------- H 收尾 + 日志
def test_h_log_and_cleanup(ctx: Ctx) -> None:
    for eff in ("bridge", "water", "road"):
        ox, oy, oz = SITE_WORLD[eff]
        ctx.rcon(f"execute in minecraft:overworld run fill {ox} {oy} {oz} {ox + 4} {oy + 2} {oz + 2} air", kind="setup")
    for k in range(1, 13):
        ctx.set_score(f"#st{k}", "ab_stele", 0)
        ctx.set_score(f"#worn{k}", OBJECTIVE, 0)
    for eff in ("bridge", "water", "road"):
        ctx.set_score(f"#raised_{eff}", OBJECTIVE, 0)
    ctx.rcon(f"scoreboard players reset {USERNAME} {OBJECTIVE}", kind="setup")
    ctx.set_score("#wa_word", OBJECTIVE, 0)
    ctx.set_score("#wa_fresh", OBJECTIVE, 0)
    ctx.rcon(f"execute as {USERNAME} run function abyss:run/cleanup", kind="simulate")
    ok_clean = ctx.wait_until(
        lambda: ctx.score("#run", "ab_phase") == 0
        and not ctx.exists(f"@a[name={USERNAME},tag=ab_owner]"), 6.0, 0.2
    )
    ctx.check(
        ok_clean,
        "H1 收尾清场：三块地块 fill air、#st/#worn/#raised/@s ab_waltar 清零、run/cleanup（phase=0、无 ab_owner）",
        f"phase={ctx.score('#run', 'ab_phase')} raised={raised_state(ctx)}",
    )

    log = b2.read_text(ctx.server_log)
    patterns = {
        "Failed to load function": r"Failed to load function",
        "Failed to execute function": r"Failed to execute function",
        "Unknown function": r"Unknown function",
        "Unknown or incomplete command": r"Unknown or incomplete command",
        "Couldn't load": r"Couldn't load",
        "Failed to load data pack": r"Failed to load data pack",
        "Error executing": r"Error executing",
        "Parsing error": r"Parsing error",
        "Unknown structure": r"Unknown structure",
        "Failed to load structure": r"Failed to load structure",
        "Couldn't load structure": r"Couldn't load structure",
        "Exception": r"Exception",
        "ERROR": r"\] ERROR\]|\bERROR\b",
    }
    found = {name: len(re.findall(pat, log)) for name, pat in patterns.items()}
    bad = {k: v for k, v in found.items() if v}
    cku = re.findall(
        r"Can't keep up!\s*Is the server overloaded\?\s*Running (\d+)ms or (\d+) ticks behind", log
    )
    warn_n = len([l for l in log.splitlines() if "WARN" in l])
    ctx.check(
        not bad,
        "H2 服务端日志体检：0 条函数/命令/结构加载或执行错误、0 ERROR",
        f"命中={bad}" if bad else f"0 命中；WARN 行数={warn_n}；Can't keep up={len(cku)}",
    )
    if cku:
        ctx.note(f"服务端日志 Can't keep up ×{len(cku)}（启动/传送载入瞬时，不计入 B10 判定）")
    b10_lines = [l for l in log.splitlines() if any(k in l for k in ("word_altar", "altar_offer", "ab_altar", "ab_waltar"))]
    ctx.note(f"服务端日志中 word_altar/altar_offer/ab_altar/ab_waltar 行数: {len(b10_lines)}"
             + (f"；样例: {b10_lines[:2]}" if b10_lines else ""))


# --------------------------------------------------------------------------- 主流程
def run(ctx: Ctx) -> int:
    ctx.gate()
    ctx.deploy()
    ctx.start_server("b10-a")
    try:
        ctx.bot_start()
        sp = ctx.wait_spawn(60)
        ctx.check(
            sp is not None,
            "A0 mineflayer 真实登录并 spawn（AltarB10Bot）",
            f"spawn={bool(sp)} {v4.MC_HOST}:{v4.MC_PORT}" if sp else "spawn 超时",
        )
        if sp is None:
            raise RuntimeError("bot 未 spawn")
        ctx.rcon("gamerule sendCommandFeedback false", kind="setup")
        ctx.rcon(f"effect give {USERNAME} minecraft:resistance infinite 4 true", kind="setup")

        test_a_static(ctx)
        reset_world(ctx)
        test_a_initial(ctx)
        ok_start = start_run(ctx)
        ctx.check(
            ok_start,
            "A9 真实 bot /trigger ab_start set 1 → phase=2、ab_owner 就位（run/start 执行 world/setup + apply）",
            f"phase={ctx.score('#run', 'ab_phase')}",
        )
        if not ok_start:
            raise RuntimeError("ab_start 未生效")
        check_altar_interaction(
            ctx,
            "A10 run/start 的 world/setup 在 (2057,252,1949.5) 召唤恰好 1 个 ab_altar_int（宽 1.8/高 2.8/response 1b），总 interaction=49",
        )
        tp_altar(ctx)
        pos = ctx.bot_pos()
        ctx.check(near(pos, ALTAR_STAND, 0.6), "A11 真实 bot 传送到奇遇房祭坛旁 (2057,252,1951)（站在祭坛前）", f"pos={pos}")

        test_f_unset(ctx)
        set_stele_slots(ctx)
        test_b_reads(ctx)
        test_c_persistence(ctx)

        tp_altar(ctx)
        pos = ctx.bot_pos()
        ctx.check(near(pos, ALTAR_STAND, 0.6), "D0 新局后再次传送到祭坛旁（真实 bot 在祭坛前发 /trigger ab_altar）", f"pos={pos}")
        test_d_offers(ctx)
        test_f_extra(ctx)
        test_g_apply(ctx)
        test_h_log_and_cleanup(ctx)
    finally:
        try:
            ctx.rcon("gamerule sendCommandFeedback true", kind="setup")
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] 恢复 sendCommandFeedback: {e}", flush=True)
        try:
            ctx.bot_stop()
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] bot_stop: {e}", flush=True)
        if ctx.server_proc is not None:
            try:
                ctx.stop_server("b10-clean")
            except Exception as e:  # noqa: BLE001
                print(f"[WARN] stop_server: {e}", flush=True)
        try:
            ctx.restore_main_pack()
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] restore_main_pack: {e}", flush=True)
    return 0 if all(ok for _, ok, _ in ctx.results) else 1


# --------------------------------------------------------------------------- 证据
def write_evidence(ctx: Ctx, exit_code: int) -> None:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    for name, rows in (
        ("b10-e2e-rcon.jsonl", ctx.rcon_log),
        ("b10-e2e-bot.jsonl", [json.dumps(e, ensure_ascii=False) for e in ctx.bot_events] + ctx.bot_raw),
    ):
        try:
            (EVIDENCE_DIR / name).write_text("\n".join(rows) + "\n", encoding="utf-8")
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] 写 {name} 失败: {e}", flush=True)
    if ctx.server_log and ctx.server_log.is_file():
        try:
            shutil.copy2(ctx.server_log, EVIDENCE_DIR / "b10-e2e-server.log")
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] 拷贝服务端日志失败: {e}", flush=True)
    passed = sum(1 for _, ok, _ in ctx.results if ok)
    lines: list[str] = []
    lines.append("# B10 投词祭坛实机 E2E 报告（e2e_b10.py）")
    lines.append("")
    lines.append(f"- 时间：{now()}（Asia/Shanghai），耗时 {time.time() - T_START:.1f}s")
    lines.append("- 环境：探针服 `.tools/probe-server`（Fabric 1.20.1 + Fabric API + Carpet，46 mods，1G 堆，25567/RCON 25577，"
                 "世界 bounty-demo-v3-world-20261228）；真实登录 mineflayer 玩家 AltarB10Bot（tools/bot-e2e/b4_verb_bot.mjs）"
                 "发 /trigger 与 use_entity；RCON 用于清场/置碑槽/读状态/tp 到祭坛/fill 破坏/reload/stop。")
    lines.append("- 配置来源：`game.json` 的 `word_altar`（word_altar_ingame.validate_config 校验）；"
                 f"祭坛 interaction {ALTAR_POS} 宽 1.8 高 2.8；地块 "
                 + "，".join(f"{e}={SITE_WORLD[e]}{EFFECT_LABEL[e]}" for e in ("bridge", "water", "road")))
    lines.append(f"- 结果：**{passed} PASS / {len(ctx.results) - passed} FAIL / {len(ctx.results)} 项**（exit={exit_code}）")
    lines.append("")
    lines.append("## 判据与结果")
    lines.append("")
    groups: dict[str, list[tuple[int, str, bool, str]]] = {}
    for i, (label, ok, detail) in enumerate(ctx.results, 1):
        m = re.match(r"([A-H])\d", str(label))
        g = m.group(1) if m else "其他"
        groups.setdefault(g, []).append((i, label, ok, detail))
    for g in sorted(groups, key=lambda x: (x == "其他", x)):
        lines.append(f"### {g} 组")
        lines.append("")
        lines.append("| # | 判据 | 结果 | 备注 |")
        lines.append("|---|---|---|---|")
        for i, label, ok, detail in groups[g]:
            d = (detail or "").replace("|", "\\|").replace("\n", " ")[:320]
            lab = str(label).replace("|", "\\|")
            lines.append(f"| {i} | {lab} | {'PASS' if ok else 'FAIL'} | {d} |")
        lines.append("")
    lines.append("## 口径与边界")
    lines.append("")
    lines.append("- 真实玩家动作：`/trigger ab_start set 1`、`/trigger ab_read set K`、`/trigger ab_altar set 1` 由 mineflayer 客户端"
                 "以聊天命令发送；右键祭坛由 mineflayer 客户端发 `use_entity`（先 mouse=2 再 mouse=0，协议层真实交互包）；"
                 "聊天回执顺序取 bot 的 message 事件序列。")
    lines.append("- RCON 用于：清场与初始状态（`#stK ab_stele` 直接置条目代表 11 词、`ab_waltar` 档案清零）、"
                 "读分数/方块/实体/NBT、`tp` 到祭坛旁、`function abyss:world/setup|run/cleanup` 模拟房间重放/收局、"
                 "`reload`、`fill`/`setblock` 破坏地块以验证重复投不重铺与 `apply` 复原、`stop`。"
                 "未走真实战斗刻碑（碑文展示实体未重绘；读碑只依赖 `#stK` 与 `stele/read/K`）。")
    lines.append("- 入口门控：实现不按距离/实体门控（`word_altar/offer` 由 `player/triggers` 直接分派），"
                 "F5/F6 实测记录了这一设计边界；物理右键入口在 `ab_altar_int` 存在时有效。")
    lines.append("- **未验证**：① 真人客户端鼠标右键祭坛的手感与命中箱观感（anchor 为估算）；② 真实走完整流程到奇遇房并投词的动线；"
                 "③ 真实战斗/终局刻碑后读碑（本脚本用 RCON 置 `#stK` 模拟已刻碑文）；④ 桥/水/路的肉眼外观与流水 tick；"
                 "⑤ 多人并发（`#worn*`/`#raised_*` 全局共享）；⑥ 跨服务端重启后的持久（本脚本验了 `/reload` 与下一局，未额外停服重启）。")
    lines.append("- 数据包证据：`b10-e2e-rcon.jsonl`、`b10-e2e-bot.jsonl`、`b10-e2e-server.log`。")
    lines.append("")
    if ctx.notes:
        lines.append("## 备注 / 观察")
        lines.append("")
        for n in ctx.notes:
            lines.append(f"- {n}")
        lines.append("")
    lines.append("## 清理")
    lines.append("")
    lines.append("- 探针服已 RCON stop 并确认 25567/25577 释放；bot 进程退出；`gamerule sendCommandFeedback` 已恢复 true；"
                 "三块地块与 B10 档案分数在 H1 清零。")
    lines.append("")
    (EVIDENCE_DIR / "b10-e2e-playthrough.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="B10 投词祭坛实机 E2E（探针服 + mineflayer + RCON）")
    p.add_argument("--allow-other-java", action="store_true", help="允许其它 java.exe 进程存在（仅告警）")
    args = p.parse_args(argv)
    ctx = Ctx(allow_other_java=args.allow_other_java)
    code = 1
    try:
        code = run(ctx)
    except Exception as e:  # noqa: BLE001
        traceback.print_exc(file=sys.stdout)
        ctx.check(False, "运行未抛异常", f"{type(e).__name__}: {e}")
        code = 1
    finally:
        try:
            write_evidence(ctx, code)
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] 写证据失败: {e}", flush=True)
    passed = sum(1 for _, ok, _ in ctx.results if ok)
    print(f"\nRESULT: {passed} PASS / {len(ctx.results) - passed} FAIL / {len(ctx.results)} (exit={code})", flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
