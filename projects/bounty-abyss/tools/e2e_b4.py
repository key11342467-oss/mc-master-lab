#!/usr/bin/env python3
"""B4 动词层实机 E2E：探针服 + 真实 mineflayer 玩家 + RCON 侧证据。

回归：同包另跑 e2e_b2（碑林）与 e2e_b3（回响），结果经 --regression 写入本证据；本驱动不内联重跑它们。

验证 B4「九房五触」在真实 1.20.1 服务端上的行为（不是离线单测的复述）：
  1. 部署 B4 数据包到探针服，启动、banner、datapack 加载；清场后检查 55 个 interaction
     （36 触石 + 12 碑）、45 个标签浮字（36 石标 + 9 滑石标）、0 浮字、触石/滑石方块就位；
  2. 真实玩家 `/trigger ab_start set 1` 开局 → 入口提示、HUD「已触 0/5」；
  3. 入口四触石用 `/trigger ab_verb set 1/2/4/5` 兜底触发：首触出字（内容/颜色/坐标）、
     计数 +1、HUD「已触 k/5」；重复触只给一句短句、不增字不增计数；越界 6 给提示；
  4. 滑石「等」：真实传送站上入口滑石，等 50 tick 首触（浮字 + 计数 5/5 + HUD）；继续站到
     第 80 tick 出现重复短句；离开滑石后累计清零（#v_wait=0）；
  5. 休整房：进入落点正在滑石上 → 等 首触；离位后 `#v_wait` 清零；随后真实玩家
     mineflayer 发 `use_entity(mouse=2)` 右键休整房「摸」触石 → advancement →
     `abyss:verb/touch/6/m` 首触（绕过 /trigger 的完整读取链路）；
  6. 岔路：进岔路 → `ab_hit_fork`；放弃刻碑（槽 1）→ `ab_crack=1`、`ab_echo_pid` ∈ abandon_1；
  7. 静默：再开一局、进岔路、真实断线 → `ab_orphan` 200 tick 静默刻碑（槽 2，无字）→
     重进 quiet_greet；裂纹 = 2；无字碑 → 无实词、灯按「常」30 tick 走；
  8. 终章：新局进岔路后 `finish/victory`（槽 3）→ 裂纹 3、实词上墙、灯「缓」50 tick；
  9. 未竟：新局进岔路后 `finish/defeat`（槽 4）→ 裂纹 4、实词上墙、灯「急」15 tick；
  10. 服务端日志体检（无 Failed to execute / Unknown function 等）。

RCON 在本脚本里用于：清场初始化、读取服务端状态、模拟「走进休整房/岔路」与终局
（`room/enter/{5,8}`、`finish/*`；真实战斗不在 B4 范围）、停服与存档。
玩家动作（开局、/trigger 兜底、站滑石、断线/重连、右键触石）全部由真实 mineflayer 客户端完成。

用法（在项目根目录）：
    python tools/e2e_b4.py
证据输出：
    tests/evidence/b4-e2e-playthrough.txt
    tests/evidence/b4-e2e-rcon.jsonl
    tests/evidence/b4-e2e-bot.jsonl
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
import verb_ingame  # noqa: E402

ROOT = v4.ROOT
PROJECT = v4.PROJECT
PACK_DIR = PROJECT / "pack"
EVIDENCE_DIR = PROJECT / "tests" / "evidence"
GAME_JSON = PROJECT / "game.json"
T_START = time.time()

# e2e_b2.Ctx 的 bot 脚本/工作目录/用户名在模块级读取；B4 用独立 bot 与工作目录
BOT_SCRIPT = ROOT / "tools" / "bot-e2e" / "b4_verb_bot.mjs"
b2.BOT_SCRIPT = BOT_SCRIPT
b2.BOT_DIR = ROOT / "tools" / "bot-e2e"
b2.WORK_DIR = ROOT / ".tools" / "bot-e2e-play" / "b4"
b2.USERNAME = "VerbB4Bot"
USERNAME = b2.USERNAME
Ctx = b2.Ctx

GAME = json.loads(GAME_JSON.read_text(encoding="utf-8"))
VERB = GAME["verb"]
VERBS = {str(k): v for k, v in VERB["verbs"].items()}
ROOM_NAMES = list(VERB["rooms"])
R = {name: i for i, name in enumerate(ROOM_NAMES, 1)}  # 动词层编号：entrance=1…boss=9（gen_world.RUN_ROOMS 顺序）
AB = {name: gen_world.ROOM_ORDER.index(name) for name in ROOM_NAMES}  # #run ab_room 取值
ORG = {k: tuple(int(x) for x in v) for k, v in GAME["world"]["rooms"].items()}
ANCHORS = VERB["anchors"]
TXT = VERB["text"]
LAB = VERB["labels"]
TRIGGER = [(1, "m"), (2, "l"), (4, "s"), (5, "r")]  # 等(w) 用滑石，不走 /trigger 首触
TRIGGER_VERB = {v: n for n, v in [(1, "m"), (2, "l"), (3, "w"), (4, "s"), (5, "r")]}
VERB_KEYS = [("m", "摸"), ("l", "听"), ("w", "等"), ("s", "说"), ("r", "读")]
VERB_NAME = {k: str(VERBS[k]["label"]) for k in VERBS}
VCTX = verb_ingame.validate_config(GAME, PROJECT)
VERB_TEXTS_PATH = PROJECT / "tools" / "verb_texts.json"
VERB_TEXTS = json.loads(VERB_TEXTS_PATH.read_text(encoding="utf-8"))
REGRESSION = ""  # --regression 传入的回归数字摘要（写进 playthrough）

POOL = json.loads((PROJECT / "tools" / "stele_pool.json").read_text(encoding="utf-8"))
BUCKETS = {name: [int(i) for i in ids] for name, ids in POOL["buckets"].items()}
PID_BUCKET = {int(e["id"]): str(e["bucket"]) for e in POOL["entries"]}
ECHO_JSON = json.loads((PROJECT / "tools" / "stele_echo.json").read_text(encoding="utf-8"))
WORD = {int(k): v for k, v in ECHO_JSON["words"].items()}
ECHO = GAME["echo"]
RHYTHM = {str(k): int(v) for k, v in ECHO["rhythm"].items()}
ENT = ORG["entrance"]


def wpos(local) -> tuple[float, float, float]:
    """入口原点 + 局部坐标 → 世界坐标（实词/灯/滑石都用它）。"""
    return (ENT[0] + float(local[0]), ENT[1] + float(local[1]), ENT[2] + float(local[2]))


STILL_POS = wpos(ECHO["wanderer"]["still"])
WAYPOINTS = [wpos(p) for p in ECHO["wanderer"]["waypoints"]]
CRACKS = [
    [(16, 10), (17, 9), (18, 10), (19, 9), (20, 10)],  # K1 NE
    [(10, 16), (9, 17), (10, 18), (9, 19), (10, 20)],  # K2 SW
    [(10, 10), (9, 9), (10, 8), (9, 7), (10, 6)],      # K3 NW
    [(16, 16), (17, 17), (16, 18), (17, 19), (16, 20)],  # K4 SE
    [(12, 8), (13, 8), (14, 8), (13, 7), (13, 6)],     # K5 N
    [(12, 18), (13, 18), (14, 18), (13, 19), (13, 20)],  # K6 S
]
FORK = ORG["fork"]
POS_RE = re.compile(r"\[\s*(-?[\d.]+)d?,\s*(-?[\d.]+)d?,\s*(-?[\d.]+)d?\s*\]")
POS_NBT_RE = re.compile(r"Pos:\s*\[\s*(-?[\d.]+)d,\s*(-?[\d.]+)d,\s*(-?[\d.]+)d\s*\]")
FAIL_RE = re.compile(
    r"Failed to load function|Couldn't load tag|Unknown function|Failed to execute|"
    r"Incorrect argument|Expected integer|Unknown scoreboard objective|Only one entity is allowed"
)


def now() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")


def fnum(v: float) -> str:
    return f"{v:.10f}".rstrip("0").rstrip(".")


def parse_pos(out: str):
    """实体坐标：优先取 NBT 的 `Pos: [x d, y d, z d]`（transformation.translation 也是 [..] 且先出现，不能先匹配）。"""
    text = out or ""
    m = POS_NBT_RE.search(text) or POS_RE.search(text)
    if not m:
        return None
    return (float(m.group(1)), float(m.group(2)), float(m.group(3)))


def near(pos, target, tol: float = 0.5) -> bool:
    return pos is not None and all(abs(pos[i] - target[i]) <= tol for i in range(3))


# --------------------------------------------------------------------------- 坐标推导
def stone_pos(room: str, v: str) -> tuple[float, float, float]:
    """触石 interaction 坐标（石上方 1 格中心）。"""
    ax, az = ANCHORS[room][v]
    ox, oy, oz = ORG[room]
    return (ox + ax + 0.5, oy + 1.0, oz + az + 0.5)


def stone_block(room: str, v: str) -> tuple[int, int, int]:
    ax, az = ANCHORS[room][v]
    ox, oy, oz = ORG[room]
    return (ox + ax, oy + 1, oz + az)


def stone_label_pos(room: str, v: str) -> tuple[float, float, float]:
    x, _, z = stone_pos(room, v)
    return (x, ORG[room][1] + float(LAB["y"]), z)


def pad_blocks(room: str) -> list[tuple[int, int, int]]:
    ax, az = ANCHORS[room]["w"]
    ox, oy, oz = ORG[room]
    return [(ox + ax + dx, oy, oz + az + dz) for dx in (0, 1) for dz in (0, 1)]


def pad_center(room: str) -> tuple[float, float, float]:
    ax, az = ANCHORS[room]["w"]
    ox, oy, oz = ORG[room]
    return (ox + ax + 1.0, oy + 1.0, oz + az + 1.0)


def pad_label_pos(room: str) -> tuple[float, float, float]:
    x, _, z = pad_center(room)
    return (x, ORG[room][1] + float(LAB["y"]), z)


def room_center(room: str) -> tuple[float, float, float]:
    ox, oy, oz = ORG[room]
    return (ox + 13.5, oy + 1.0, oz + 13.5)


def text_pos(room: str, v: str, i: int, n: int) -> tuple[float, float, float]:
    """首触浮字坐标：x/z 同触点；1 行居中，2 行上/下。"""
    ox, oy, oz = ORG[room]
    if v == "w":
        x, _, z = pad_center(room)
    else:
        x, _, z = stone_pos(room, v)
    if n == 1:
        y = float(TXT["y"])
    elif i == 0:
        y = float(TXT["y2"])
    else:
        y = float(TXT["y3"])
    return (x, oy + y, z)


def first_lines(room: str, v: str) -> list[str]:
    return list(VCTX["texts"][(room, v)]["first"])


def repeat_line(room: str, v: str) -> str:
    return str(VCTX["texts"][(room, v)]["repeat"])


def first_total(room: str, verbs) -> int:
    return sum(len(first_lines(room, v)) for v in verbs)


# --------------------------------------------------------------------------- 状态读取
def e_score(ctx: Ctx, holder: str, obj: str) -> int | None:
    return ctx.score(holder, obj)


def room_flag(ctx: Ctx, room: str, v: str) -> int | None:
    return ctx.score(f"#v{R[room]}{v}", "ab_vflag")


def room_count(ctx: Ctx, room: str) -> int | None:
    return ctx.score(f"#v{R[room]}c", "ab_vflag")


def v_runtime(ctx: Ctx, holder: str) -> int | None:
    return ctx.score(holder, "ab_vflag")


def ab_phase(ctx: Ctx) -> int | None:
    return ctx.score("#run", "ab_phase")


def ab_room(ctx: Ctx) -> int | None:
    return ctx.score("#run", "ab_room")


def hit_fork(ctx: Ctx) -> int | None:
    return ctx.score("#run", "ab_hit_fork")


def echo_pid(ctx: Ctx) -> int | None:
    return ctx.score("#echo_pid", "ab_echo")


def echo_crack(ctx: Ctx) -> int | None:
    return ctx.score("#echo_crack", "ab_echo")


def echo_w_pos(ctx: Ctx) -> int | None:
    return ctx.score("#echo_w_pos", "ab_echo")


def echo_period(ctx: Ctx) -> int | None:
    return ctx.score("#echo_period", "ab_echo")


def count_sel(ctx: Ctx, selector: str) -> int | None:
    return ctx.count_entities(selector)


def vtxt(ctx: Ctx) -> int | None:
    return count_sel(ctx, "type=minecraft:text_display,tag=ab_verb_txt")


def vlabels(ctx: Ctx) -> int | None:
    return count_sel(ctx, "type=minecraft:text_display,tag=ab_verb_label")


def ints(ctx: Ctx) -> int | None:
    return count_sel(ctx, "type=minecraft:interaction")


def stele_txt(ctx: Ctx) -> int | None:
    return count_sel(ctx, "type=minecraft:text_display,tag=ab_stele_txt")


def echo_word_n(ctx: Ctx) -> int | None:
    return count_sel(ctx, "type=minecraft:text_display,tag=ab_echo_word")


def allay_n(ctx: Ctx) -> int | None:
    return count_sel(ctx, "type=minecraft:allay,tag=ab_echo_wanderer")


def allay_pos(ctx: Ctx):
    raw = ctx.rcon("data get entity @e[type=minecraft:allay,tag=ab_echo_wanderer,limit=1] Pos", kind="read")
    return parse_pos(raw)


def allay_raw(ctx: Ctx) -> str:
    return ctx.rcon("data get entity @e[type=minecraft:allay,tag=ab_echo_wanderer,limit=1]", kind="read")


def hud_holder(c: int) -> str:
    return f"§8已触§f{c}§8/5"


def hud_ok(ctx: Ctx, c: int) -> bool:
    return ctx.score(hud_holder(c), "ab_hud") == 3


def verb_txt_raw(ctx: Ctx, room: str, v: str, role: str) -> str:
    r = R[room]
    return ctx.rcon(
        f"data get entity @e[type=minecraft:text_display,tag=ab_verb_txt,tag=ab_verb_{v}_{r},"
        f"tag=ab_verb_{role},limit=1]",
        kind="read",
    )


def check_first_text(ctx: Ctx, room: str, v: str, label: str) -> bool:
    lines = first_lines(room, v)
    color = str(VERBS[v]["color"])
    bad: list[str] = []
    for i, ln in enumerate(lines):
        role = "l1" if i == 0 else "l2"
        raw = verb_txt_raw(ctx, room, v, role)
        ep = text_pos(room, v, i, len(lines))
        pos = parse_pos(raw)
        ok = (f'"text":"{ln}"' in raw and f'"color":"{color}"' in raw and near(pos, ep, 0.06))
        if not ok:
            bad.append(f"{role}: got_pos={pos} want={tuple(round(x, 2) for x in ep)} raw={raw[:170]!r}")
    return ctx.check(not bad, label, "; ".join(bad))


def check_cracks(ctx: Ctx, cracked: int, label: str) -> bool:
    bad: list[str] = []
    for k in range(1, 7):
        coords = [(FORK[0] + x, FORK[1], FORK[2] + z) for (x, z) in CRACKS[k - 1]]
        if k <= cracked:
            n = sum(1 for c in coords if ctx.has_block(*c, "blackstone"))
            if n != len(coords):
                bad.append(f"K{k}={n}/5")
        else:
            # 未刻的裂纹只抽样首尾两格，避免 30 格全查太慢
            n = sum(1 for c in (coords[0], coords[-1]) if ctx.has_block(*c, "blackstone"))
            if n != 0:
                bad.append(f"K{k}(未刻)={n}/2")
    return ctx.check(not bad, label, "; ".join(bad))


def check_word(ctx: Ctx, pid: int, label: str) -> bool:
    word = WORD.get(pid)
    if word is None:
        n = echo_word_n(ctx)
        return ctx.check(n == 0, label, f"pid={pid} bucket={PID_BUCKET.get(pid)} 无字碑应无实词，实际 {n} 个")
    raw = ctx.rcon("data get entity @e[type=minecraft:text_display,tag=ab_echo_word,limit=1]", kind="read")
    pos = parse_pos(raw)
    ok = (f'"text":"{word}"' in raw and echo_word_n(ctx) == 1 and near(pos, wpos(ECHO["word"]["local"]), 0.1))
    return ctx.check(ok, label, f"pid={pid} word={word!r} pos={pos} raw={raw[:170]!r}")


# --------------------------------------------------------------------------- 动作
def enter_room(ctx: Ctx, room: str, timeout: float = 6.0) -> bool:
    """RCON 模拟「走进某房」：调与走门相同的 room/enter/{ab_room}。"""
    ab = AB[room]
    ctx.rcon(f"execute in minecraft:overworld as {USERNAME} run function abyss:room/enter/{ab}", kind="act")
    return ctx.wait_until(lambda: ab_room(ctx) == ab, timeout)


def enter_fork(ctx: Ctx, timeout: float = 6.0) -> bool:
    ok = enter_room(ctx, "fork", timeout)
    return ok and ctx.wait_until(lambda: ab_phase(ctx) == 3 and hit_fork(ctx) == 1, timeout)


def start_run(ctx: Ctx, expect_room: int = 1, timeout: float = 8.0) -> bool:
    ctx.reset_bot_cursor()
    ok = ctx.start_run(2, timeout)
    return ok and ctx.wait_until(lambda: ab_room(ctx) == expect_room, 3.0)


def finish_via_rcon(ctx: Ctx, kind: str, expect_head: int, timeout: float = 10.0) -> bool:
    return ctx.finish_via_rcon(kind, expect_head, timeout)


def check_lamp(ctx: Ctx, period: int, label: str) -> bool:
    """按周期验证灯的行进（与 e2e_b3 同款稳健版）：一致基线 + 首步时刻 ≈ (period-w_t)/20s + 步数/位置。

    注意 `#echo_w_pos` 在 `echo/step` 里是 mod 4（0..3 循环），不能用 `w_pos >= 2` 这类绝对值判断
    （走到第 3 步后下一步会回到 0）；用「相邻两读 w_pos 不变」取基线，避免读 wp0 后、读 w_t 前
    正好走一步导致期望被错算。
    """
    wp0 = wt0 = None
    for _ in range(30):
        wp_a = echo_w_pos(ctx)
        wt_a = e_score(ctx, "#echo_w_t", "ab_echo")
        wp_b = echo_w_pos(ctx)
        if wp_a is not None and wp_a == wp_b:
            wp0, wt0 = wp_a, max(0, wt_a or 0)
            break
        time.sleep(0.03)
    if wp0 is None:
        wp0 = echo_w_pos(ctx) or 0
        wt0 = max(0, e_score(ctx, "#echo_w_t", "ab_echo") or 0)
    t0 = time.time()
    first = None
    end = t0 + 4.4
    samples = []
    while time.time() < end:
        wp = echo_w_pos(ctx)
        pos = allay_pos(ctx)
        t = time.time() - t0
        samples.append((t, wp, pos))
        if first is None and wp is not None and wp != wp0:
            first = t
            end = t0 + first + (1.3 if period <= 20 else 1.2)
        time.sleep(0.05)
    changes = 0
    prev = wp0
    for _, wp, _ in samples:
        if wp is not None and wp != prev:
            changes += 1
            prev = wp
    bad = []
    for _, wp, pos in samples:
        if wp is None or pos is None:
            bad.append((wp, pos))
        elif not any(near(pos, WAYPOINTS[(wp + d) % 4], 0.75) for d in (-1, 0, 1)):
            # w_pos 先读、pos 后读：两步之间若刚好走位，pos 可能是 wp±1
            bad.append((wp, pos))
    expected = max(0.0, (period - wt0) / 20.0)
    ok_first = first is not None and abs(first - expected) <= 0.5
    ok_steps = changes >= 2 if period <= 20 else changes == 1
    ok = ok_first and ok_steps and not bad
    return ctx.check(ok, label, f"wt0={wt0} 首步t={first} 期望≈{expected:.2f}s 步数={changes} bad={bad[:3]}")


def check_period(ctx: Ctx, want: int, label: str) -> bool:
    got = echo_period(ctx)
    return ctx.check(got == want, label, f"#echo_period={got} 期望 {want}")


# --------------------------------------------------------------------------- 清场
def reset_verb_env(ctx: Ctx) -> None:
    """清空档案/分数/实体/方块：重放 world/setup 后应回到「55 interaction / 45 标签 / 0 浮字」。"""
    ctx.rcon("function abyss:run/reset_scores", kind="setup")
    # 上一轮若在局中结束（H 组以未竟收尾），ab_owner 标签会随玩家数据落盘，下一轮开局即被
    # 「你已在悬赏深渊中」拒绝；清场顺手把标签摘掉（e2e_b2 的 reset 同款处理）。
    ctx.rcon("tag @a remove ab_owner", kind="setup")
    for obj in ("ab_head", "ab_last_stele", "ab_quiet", "ab_orphan", "ab_hit_fork", "ab_room"):
        ctx.set_score("#run", obj, 0)
    for k in range(1, 13):
        ctx.set_score(f"#st{k}", "ab_stele", 0)
    for name, obj in (("st_sel", "ab_stele"), ("st_read", "ab_stele"), ("st_mode", "ab_stele"),
                      ("cnt", "ab_tmp"), ("probe", "ab_tmp")):
        ctx.set_score("#" + name, obj, 0)
    for holder in ("#echo_pid", "#echo_crack", "#echo_w_t", "#echo_w_pos", "#echo_period"):
        ctx.set_score(holder, "ab_echo", 0)
    ctx.rcon("function abyss:verb/reset", kind="setup")
    ctx.rcon("function abyss:world/setup", kind="setup")
    # 启动后 forceload 区块内的旧实体约在 Done 后 2~3 秒才进入世界；先等 chunk/entity 载入
    time.sleep(3.6)
    for _ in range(16):
        for sel in (
            "type=minecraft:text_display,tag=ab_verb_txt",
            "type=minecraft:text_display,tag=ab_verb_label",
            "type=minecraft:text_display,tag=ab_stele_txt",
            "type=minecraft:interaction",
            "type=minecraft:allay,tag=ab_echo_wanderer",
            "type=minecraft:text_display,tag=ab_echo_word",
        ):
            ctx.rcon(f"kill @e[{sel}]", kind="setup")
        time.sleep(0.3)
        if (vtxt(ctx) == 0 and vlabels(ctx) == 0 and ints(ctx) == 0 and stele_txt(ctx) == 0
                and allay_n(ctx) == 0 and echo_word_n(ctx) == 0):
            break
    ctx.rcon("function abyss:world/setup", kind="setup")
    ctx.wait_until(
        lambda: ints(ctx) == 55 and vlabels(ctx) == 45 and vtxt(ctx) == 0 and stele_txt(ctx) == 0
        and allay_n(ctx) == 0 and echo_word_n(ctx) == 0,
        8.0,
    )


# --------------------------------------------------------------------------- 主流程
def run(ctx: Ctx) -> int:
    print("=== B4 动词层 E2E ===", flush=True)
    ctx.gate()
    ctx.deploy()
    ctx.start_server("b4-a")
    try:
        ctx.bot_start()
        sp = ctx.wait_spawn(40.0)
        ctx.check(sp is not None, "bot 进服（spawn）", "" if sp else "等待 spawn 超时")
        reset_verb_env(ctx)
        n_tx = len(VERB_TEXTS.get("entries", []))
        ctx.check(n_tx == 45, "A0：verb_texts.json 载入（45 条首触文案）",
                  f"{n_tx} 条；{VERB_TEXTS_PATH.name}")

        # =====================================================================
        print("--- A. 开局清场与静态布置", flush=True)
        # =====================================================================
        n_int, n_lab, n_txt, n_st = ints(ctx), vlabels(ctx), vtxt(ctx), stele_txt(ctx)
        ctx.check(
            n_int == 55 and n_lab == 45 and n_txt == 0 and n_st == 0 and allay_n(ctx) == 0 and echo_word_n(ctx) == 0,
            "A1：清场后实体 = 55 interaction（36 触石 + 12 碑 + 2 选职石 + 1 投词祭坛 + 4 四件套）/ 45 标签 / 0 浮字 / 0 碑文 / 0 回响",
            f"interaction={n_int} label={n_lab} verb_txt={n_txt} stele_txt={n_st} allay={allay_n(ctx)} word={echo_word_n(ctx)}",
        )
        # 石方块 9 房 × 4
        bad = []
        for room in ROOM_NAMES:
            for v in ("m", "l", "s", "r"):
                bx, by, bz = stone_block(room, v)
                if not ctx.has_block(bx, by, bz, str(VERBS[v]["block"]).split(":")[-1]):
                    bad.append(f"{room}/{v}@({bx},{by},{bz})")
        ctx.check(not bad, "A2：9 房 × 4 触石方块（纹石/回音石/刻字石/低语石）全部就位", "; ".join(bad))
        # 滑石 9 房 × 4 blocks
        bad = []
        for room in ROOM_NAMES:
            for (bx, by, bz) in pad_blocks(room):
                if not ctx.has_block(bx, by, bz, "mossy_stone_bricks"):
                    bad.append(f"{room}@({bx},{by},{bz})")
        ctx.check(not bad, "A3：9 房 × 4 滑石（mossy_stone_bricks）全部就位", "; ".join(bad))
        # 36 触石 interaction（tag + 位置）
        bad = []
        for room in ROOM_NAMES:
            r = R[room]
            for v in ("m", "l", "s", "r"):
                x, y, z = stone_pos(room, v)
                sel = f"@e[type=minecraft:interaction,tag=ab_verb_{v}_{r},x={fnum(x)},y={fnum(y)},z={fnum(z)},distance=..0.6]"
                if not ctx.exists(sel):
                    bad.append(f"{room}/{v}@({x},{y},{z})")
        ctx.check(not bad, "A4：36 个触石 interaction 命中箱（9 房 × 4，位置误差 ≤0.6）", "; ".join(bad))
        # 45 标签（36 石标 + 9 滑石标）
        bad = []
        for room in ROOM_NAMES:
            for v in ("m", "l", "s", "r"):
                x, y, z = stone_label_pos(room, v)
                sel = f"@e[type=minecraft:text_display,tag=ab_verb_label,x={fnum(x)},y={fnum(y)},z={fnum(z)},distance=..0.8]"
                if not ctx.exists(sel):
                    bad.append(f"{room}/{v}石标")
            x, y, z = pad_label_pos(room)
            sel = f"@e[type=minecraft:text_display,tag=ab_verb_label,x={fnum(x)},y={fnum(y)},z={fnum(z)},distance=..0.8]"
            if not ctx.exists(sel):
                bad.append(f"{room}/滑石标")
        ctx.check(not bad, "A5：45 个标签浮字就位（36 石标 + 9 滑石标）", "; ".join(bad))
        # 标签文本（入口）：摸 石标 / 等 滑石标
        raw_m = ctx.rcon(
            f"execute positioned {fnum(stone_label_pos('entrance', 'm')[0])} {fnum(stone_label_pos('entrance', 'm')[1])} "
            f"{fnum(stone_label_pos('entrance', 'm')[2])} run data get entity "
            f"@e[type=minecraft:text_display,tag=ab_verb_label,distance=..1.6,limit=1]",
            kind="read",
        )
        raw_w = ctx.rcon(
            f"execute positioned {fnum(pad_label_pos('entrance')[0])} {fnum(pad_label_pos('entrance')[1])} "
            f"{fnum(pad_label_pos('entrance')[2])} run data get entity "
            f"@e[type=minecraft:text_display,tag=ab_verb_label,distance=..1.6,limit=1]",
            kind="read",
        )
        ctx.check(
            '"text":"摸"' in raw_m and '"color":"gray"' in raw_m and '"text":"等"' in raw_w and '"color":"gray"' in raw_w,
            "A6：标签文本 = 触石单字（入口「摸」「等」，灰色）",
            f"raw_m={raw_m[:120]!r} raw_w={raw_w[:120]!r}",
        )
        # 初始分数全零
        bad = []
        for room in ROOM_NAMES:
            for v in ("m", "l", "w", "s", "r"):
                if room_flag(ctx, room, v) != 0:
                    bad.append(f"#v{R[room]}{v}")
            if room_count(ctx, room) != 0:
                bad.append(f"#v{R[room]}c")
        for h in ("#v_first", "#v_wait", "#v_onpad", "#v_show"):
            if v_runtime(ctx, h) != 0:
                bad.append(h)
        if ab_room(ctx) != 0 or ab_phase(ctx) != 0:
            bad.append(f"ab_room={ab_room(ctx)} ab_phase={ab_phase(ctx)}")
        ctx.check(not bad, "A7：清场后分数全零（45 旗标 + 9 计数 + 4 运行时 + ab_room/ab_phase）", ", ".join(bad))

        # =====================================================================
        print("--- B. 开局 + 入口四触石（/trigger 兜底）", flush=True)
        # =====================================================================
        ctx.reset_bot_cursor()
        ok = start_run(ctx)
        ctx.check(ok and ab_phase(ctx) == 2, "B0：真实玩家 /trigger ab_start → 第 1 幕入口（phase 2、ab_room 1）",
                  f"ok={ok} phase={ab_phase(ctx)} room={ab_room(ctx)}")
        hint_ev = ctx.wait_chat("每间房有五处可触", 6.0)
        ctx.check(hint_ev is not None, "B0：开局提示（九房五触说明）出现在聊天栏",
                  f"最近消息: {ctx.chat_since(6)}")
        ctx.check(ctx.near(ctx.bot_pos(), room_center("entrance"), 3.0), "B0：玩家被传送到入口中心",
                  f"bot_pos={ctx.bot_pos()} want≈{room_center('entrance')}")
        ctx.check(hud_ok(ctx, 0) and room_count(ctx, "entrance") == 0 and v_runtime(ctx, "#v_show") == 0,
                  "B0：HUD「已触 0/5」、#v1c=0、#v_show=0",
                  f"hud0={hud_ok(ctx, 0)} c={room_count(ctx, 'entrance')} v_show={v_runtime(ctx, '#v_show')}")

        k = 0
        for n, v in TRIGGER:
            k += 1
            want_txt = first_total("entrance", [vv for _, vv in TRIGGER[:k]])
            ctx.reset_bot_cursor()
            ctx.bot_chat(f"/trigger ab_verb set {n}")
            ok = ctx.wait_until(
                lambda: room_flag(ctx, "entrance", v) == 1 and room_count(ctx, "entrance") == k and vtxt(ctx) == want_txt,
                4.5,
            )
            ctx.check(
                ok,
                f"B{k}：/trigger ab_verb set {n} → 入口「{VERB_NAME[v]}」首触（#v1{v}=1、#v1c={k}、浮字 {want_txt}）",
                f"flag={room_flag(ctx, 'entrance', v)} c={room_count(ctx, 'entrance')} txt={vtxt(ctx)}/{want_txt}",
            )
            ctx.check(hud_ok(ctx, k), f"B{k}：HUD「已触 {k}/5」（持有人 {hud_holder(k)} = 3）",
                      f"hud={ctx.score(hud_holder(k), 'ab_hud')} 最近消息: {ctx.chat_since(4)}")
            check_first_text(ctx, "entrance", v, f"B{k}：「{VERB_NAME[v]}」首触浮字内容/颜色/坐标（{len(first_lines('entrance', v))} 行）")
            # 重复触：短句 + 不增字不增计数
            ctx.reset_bot_cursor()
            ctx.bot_chat(f"/trigger ab_verb set {n}")
            rep = repeat_line("entrance", v)
            ev = ctx.wait_chat(rep, 3.5)
            ctx.check(
                ev is not None and room_count(ctx, "entrance") == k and vtxt(ctx) == want_txt,
                f"B{k}：「{VERB_NAME[v]}」重复触 → 只给短句「{rep}」，不加字不加计数",
                f"ev={'ok' if ev else None} c={room_count(ctx, 'entrance')} txt={vtxt(ctx)}/{want_txt} 最近消息: {ctx.chat_since(5)}",
            )
        # 越界：/trigger ab_verb set 6
        ctx.reset_bot_cursor()
        ctx.bot_chat("/trigger ab_verb set 6")
        ev = ctx.wait_chat("触点只有五个", 3.5)
        ctx.check(
            ev is not None and room_count(ctx, "entrance") == 4 and vtxt(ctx) == first_total("entrance", ["m", "l", "s", "r"]),
            "B5：/trigger ab_verb set 6（越界）→ 提示「触点只有五个」、计数不变",
            f"ev={'ok' if ev else None} c={room_count(ctx, 'entrance')} 最近消息: {ctx.chat_since(5)}",
        )

        # =====================================================================
        print("--- C. 滑石「等」（入口）", flush=True)
        # =====================================================================
        if v_runtime(ctx, "#v_wait") != 0:
            time.sleep(0.4)
        pc = pad_center("entrance")
        ctx.reset_bot_cursor()
        ctx.rcon(f"execute in minecraft:overworld run tp {USERNAME} {fnum(pc[0])} 252.0 {fnum(pc[2])} 0 0", kind="act")
        want_txt = first_total("entrance", ["m", "l", "w", "s", "r"])
        ok = ctx.wait_until(
            lambda: room_flag(ctx, "entrance", "w") == 1 and room_count(ctx, "entrance") == 5 and vtxt(ctx) == want_txt,
            6.5,
        )
        ctx.check(
            ok,
            f"C1：站上滑石 50 tick → 「等」首触（#v1w=1、#v1c=5、浮字 {want_txt}）",
            f"flag={room_flag(ctx, 'entrance', 'w')} c={room_count(ctx, 'entrance')} txt={vtxt(ctx)}/{want_txt}",
        )
        ctx.check(hud_ok(ctx, 5), "C1：HUD「已触 5/5」", f"hud={ctx.score(hud_holder(5), 'ab_hud')} 最近消息: {ctx.chat_since(4)}")
        check_first_text(ctx, "entrance", "w", "C1：「等」首触浮字内容/颜色/坐标（滑石正上方）")
        rep = repeat_line("entrance", "w")
        ev = ctx.wait_chat(rep, 6.5)  # 首触后第 80 tick（≈4.0s）重复短句
        ctx.check(
            ev is not None and room_count(ctx, "entrance") == 5 and vtxt(ctx) == want_txt,
            f"C2：继续站在滑石上 → 第 80 tick 给短句「{rep}」，不加字不加计数",
            f"ev={'ok' if ev else None} c={room_count(ctx, 'entrance')} txt={vtxt(ctx)}/{want_txt} 最近消息: {ctx.chat_since(6)}",
        )
        # 离开滑石：累计清零
        ec = room_center("entrance")
        ctx.rcon(f"execute in minecraft:overworld run tp {USERNAME} {fnum(ec[0])} 252.0 {fnum(ec[2])} 0 0", kind="act")
        ok = ctx.wait_until(lambda: v_runtime(ctx, "#v_wait") == 0 and v_runtime(ctx, "#v_onpad") == 0, 2.0)
        ctx.check(ok, "C3：离开滑石 → 累计清零（#v_wait=0、#v_onpad=0）",
                  f"wait={v_runtime(ctx, '#v_wait')} onpad={v_runtime(ctx, '#v_onpad')}")

        # =====================================================================
        print("--- D. 休整房：落点滑石 + 真实右键触石", flush=True)
        # =====================================================================
        ctx.reset_bot_cursor()
        ok = enter_room(ctx, "rest")
        ctx.check(ok and ab_room(ctx) == AB["rest"], "D0：进入休整房（ab_room=5；落点正在滑石上）",
                  f"ok={ok} room={ab_room(ctx)}")
        ent_all = first_total("entrance", ["m", "l", "w", "s", "r"])  # 入口 5 触浮字仍在本局世界里（全局计数）
        want_txt = ent_all + first_total("rest", ["w"])
        ok = ctx.wait_until(lambda: room_flag(ctx, "rest", "w") == 1 and room_count(ctx, "rest") == 1 and vtxt(ctx) == want_txt, 6.0)
        ctx.check(ok, "D1：休整房滑石 → 「等」首触（#v6w=1、#v6c=1）",
                  f"flag={room_flag(ctx, 'rest', 'w')} c={room_count(ctx, 'rest')} txt={vtxt(ctx)}/{want_txt}")
        check_first_text(ctx, "rest", "w", "D1：休整房「等」首触浮字内容/颜色/坐标")
        # 离位去「摸」石旁（站回滑石会继续累计，先离位）
        sx, sy, sz = stone_pos("rest", "m")  # (2051.5, 252.0, 1987.5)
        bot_stand = (sx, sy, sz + 1.1)
        ctx.reset_bot_cursor()
        ctx.rcon(f"execute in minecraft:overworld run tp {USERNAME} {fnum(bot_stand[0])} {fnum(bot_stand[1])} "
                 f"{fnum(bot_stand[2])} 180 0", kind="act")
        ok = ctx.wait_until(lambda: v_runtime(ctx, "#v_wait") == 0 and v_runtime(ctx, "#v_onpad") == 0, 2.0)
        ctx.check(ok, "D2：离开休整房滑石 → 累计清零（#v_wait=0）",
                  f"wait={v_runtime(ctx, '#v_wait')} onpad={v_runtime(ctx, '#v_onpad')}")
        # 等 bot 客户端认识休整房「摸」触石的 interaction 实体
        ent_seen = ctx.wait_until(
            lambda: any(
                e.get("ev") == "entity" and e.get("name") == "interaction" and e.get("pos")
                and near((e["pos"].get("x"), e["pos"].get("y"), e["pos"].get("z")),
                         (sx, sy, sz), 0.8)
                for e in ctx.bot_events
            ),
            4.0,
        )
        ctx.note(f"bot 客户端追踪到休整房「摸」触石 interaction：{ent_seen}（bot 位置 {ctx.bot_pos()}）")
        real_ok = False
        how = ""
        use_events: list[dict] = []
        for mouse in (2, 0):
            ctx.reset_bot_cursor()
            ctx.bot_cmd(f"use interaction {mouse}")
            hit = ctx.wait_until(lambda: room_flag(ctx, "rest", "m") == 1, 2.8)
            use_events += [e for e in ctx.bot_events if e.get("ev") == "use"]
            if hit:
                real_ok = True
                how = f"mouse={mouse}"
                break
        ctx.check(
            real_ok,
            "D3：真实 mineflayer 右键（use_entity mouse=2 再 mouse=0 → player_interacted_with_entity → advancement abyss:verb_touch_m_6（单 criterion）→ touch/6/m）→ 休整房「摸」首触",
            f"how={how!r} flag={room_flag(ctx, 'rest', 'm')} use_events={[e for e in use_events][-3:]}",
        )
        if not real_ok:
            ctx.bot_chat("/trigger ab_verb set 1")
            ctx.wait_until(lambda: room_flag(ctx, "rest", "m") == 1, 3.5)
            ctx.note("D3 真实右键链路未触发（见上方 use_events/最近消息）；已用 /trigger ab_verb set 1 兜底完成后续判据")
        want_txt = ent_all + first_total("rest", ["w", "m"])
        ok = ctx.wait_until(lambda: room_count(ctx, "rest") == 2 and vtxt(ctx) == want_txt, 3.0)
        ctx.check(ok, "D4：休整房「摸」首触后 #v6c=2、浮字 = 等 + 摸 共 %d 行" % want_txt,
                  f"c={room_count(ctx, 'rest')} txt={vtxt(ctx)}/{want_txt}")
        check_first_text(ctx, "rest", "m", "D4：休整房「摸」首触浮字内容/颜色/坐标")
        ctx.check(hud_ok(ctx, 2), "D4：HUD 在该房显示「已触 2/5」", f"hud={ctx.score(hud_holder(2), 'ab_hud')} 最近消息: {ctx.chat_since(5)}")

        # D5：RCON 以玩家身份走 /trigger ab_verb 兜底（3→等；休整房「等」已触 → 短句回响、计数不变）
        ctx.reset_bot_cursor()
        ctx.rcon(f"execute as {USERNAME} run trigger ab_verb set 3", kind="act")
        ev = ctx.wait_chat(repeat_line("rest", "w"), 3.5)
        ctx.check(
            ev is not None and room_count(ctx, "rest") == 2,
            "D5：/trigger ab_verb 兜底（3→等，RCON 以玩家身份触发）→ 已触房回短句、计数不变",
            f"ev={(ev or {}).get('text', '')[:40]!r} c={room_count(ctx, 'rest')} 最近消息: {ctx.chat_since(4)}",
        )

        # =====================================================================
        print("--- E. 岔路 + 放弃刻碑（槽 1）", flush=True)
        # =====================================================================
        ok = enter_fork(ctx)
        ctx.check(ok, "E1：进入岔路 → phase 3、#run ab_hit_fork=1",
                  f"ok={ok} phase={ab_phase(ctx)} room={ab_room(ctx)} hit_fork={hit_fork(ctx)}")
        ctx.reset_bot_cursor()
        ok = finish_via_rcon(ctx, "abandon", 1)
        ctx.check(ok, "E1：放弃终局 → 槽 1 刻碑、清场回营（ab_head=1、phase 0）",
                  f"ok={ok} head={ctx.score('#run', 'ab_head')} phase={ab_phase(ctx)}")
        ev_t = ctx.wait_chat("已离开深渊", 5.0)
        ctx.check(ev_t is not None, "E2：放弃终局 title「已离开深渊」到达客户端（finish/abandon）",
                  f"ev={ev_t} 最近消息: {ctx.chat_since(6)}")
        ev = ctx.wait_chat("碑林记下了这一局", 5.0)
        txt = str(ev.get("text", "")) if ev else ""
        ctx.check(ev is not None and "读最近的碑" in txt, "E2：放弃刻碑 notify 出现（含「读最近的碑」按钮）",
                  f"ev={ev} 最近消息: {ctx.chat_since(6)}")
        pid1, ck1 = echo_pid(ctx), echo_crack(ctx)
        ctx.check(
            pid1 in BUCKETS["abandon_1"] and ck1 == 1,
            f"E3：ab_echo_pid ∈ abandon_1（{BUCKETS['abandon_1']}）且到过岔路 → ab_crack=1",
            f"pid={pid1} bucket={PID_BUCKET.get(pid1)} crack={ck1}",
        )
        ctx.note("E4：裂纹在刻碑后「下一局 run/start → echo/apply」重放（B3 语义），故 K1 的方块断言放在 F0 新局开局后。")
        ctx.check(
            vtxt(ctx) == 0 and vlabels(ctx) == 45 and ints(ctx) == 55
            and not ctx.exists("@a[tag=ab_owner]")
            and room_count(ctx, "entrance") == 5 and room_count(ctx, "rest") == 2,
            "E5：run/cleanup + verb/cleanup 清场（浮字 0、标签 45、interaction 55 保留；owner 移除；#v1c=5/#v6c=2 档案保留）",
            f"txt={vtxt(ctx)} labels={vlabels(ctx)} ints={ints(ctx)} owner={ctx.exists('@a[tag=ab_owner]')} "
            f"c1={room_count(ctx, 'entrance')} c6={room_count(ctx, 'rest')}",
        )

        # =====================================================================
        print("--- F. 新局回响：无字？不——放弃题名「自去」→ 停", flush=True)
        # =====================================================================
        ok = start_run(ctx)
        ctx.check(ok and ab_phase(ctx) == 2 and ab_room(ctx) == 1, "F0：新局开始（phase 2、入口）",
                  f"ok={ok} phase={ab_phase(ctx)} room={ab_room(ctx)}")
        ctx.check(
            room_count(ctx, "rest") == 0 and room_count(ctx, "entrance") == 0 and room_flag(ctx, "entrance", "m") == 0 and vtxt(ctx) == 0,
            "F0：verb/reset 生效（新局 #v6c=0、#v6m=0、浮字 0）",
            f"c6={room_count(ctx, 'rest')} c1={room_count(ctx, 'entrance')} m1={room_flag(ctx, 'entrance', 'm')} txt={vtxt(ctx)}",
        )
        check_cracks(ctx, 1, "F0：岔路地面 K1（东北）5 格 blackstone 重现（上局到过岔路）、K2..K6 未刻")
        check_period(ctx, 0, "F1：上一碑为放弃（abandon → 「停」）→ #echo_period=0")
        ctx.check(allay_n(ctx) == 1, "F1：游荡的灯在入口出现（1 只 allay）", f"allay={allay_n(ctx)}")
        time.sleep(1.4)
        pos = allay_pos(ctx)
        ctx.check(
            near(pos, STILL_POS, 0.25) and echo_w_pos(ctx) == 0,
            "F2：停：灯停在原地（入口北侧 still 点），1.4s 内未起步",
            f"pos={pos} want≈{STILL_POS} w_pos={echo_w_pos(ctx)}",
        )
        time.sleep(1.2)
        pos2 = allay_pos(ctx)
        ctx.check(
            near(pos2, STILL_POS, 0.25) and echo_w_pos(ctx) == 0,
            "F2：停：再过 1.2s 仍停在原处（w_pos=0）",
            f"pos={pos2} w_pos={echo_w_pos(ctx)}",
        )
        check_word(ctx, pid1, "F3：措辞回响：入口西墙浮字 = 上一碑实词（带金色）")

        # 静默：进岔路后真实断线 → 200 tick 静默刻碑（白碑）
        ok = enter_fork(ctx)
        ctx.check(ok and hit_fork(ctx) == 1, "F4：本局进岔路（hit_fork=1）", f"ok={ok} hit_fork={hit_fork(ctx)}")
        ctx.reset_bot_cursor()
        ctx.bot_stop()
        ok = ctx.wait_until(lambda: ctx.score("#run", "ab_quiet") == 1 and ctx.score("#run", "ab_head") == 2, 15.0)
        ctx.check(ok, "F5：真实断线 → ab_orphan 累计 200 tick → 静默刻碑（槽 2，无字白碑）",
                  f"quiet={ctx.score('#run', 'ab_quiet')} head={ctx.score('#run', 'ab_head')} orphan={ctx.score('#run', 'ab_orphan')}")
        pid2, ck2 = echo_pid(ctx), echo_crack(ctx)
        ctx.check(
            pid2 in BUCKETS["white"] and ck2 == 2,
            f"F6：静默刻碑 pid ∈ white（{BUCKETS['white']}）、到过岔路 → ab_crack=2（白碑）",
            f"pid={pid2} bucket={PID_BUCKET.get(pid2)} crack={ck2}",
        )
        # 重进：quiet_greet
        ctx.bot_start()
        sp2, greet = ctx.wait_join_greet("上一局没有走到尽头", 35.0)
        ctx.check(
            sp2 is not None and greet is not None,
            "F7：重进 → 问候「上一局没有走到尽头，碑替你记下了。」（含读碑按钮）",
            f"spawn={'ok' if sp2 else None} greet={(greet or {}).get('text', '')[:80]!r} 最近消息: {ctx.chat_since(8)}",
        )
        ok = ctx.wait_until(lambda: ctx.score("#run", "ab_quiet") == 0 and ab_phase(ctx) == 0 and ab_room(ctx) == 0, 6.0)
        ctx.check(ok, "F7：quiet_greet 清场完成（ab_quiet=0、phase 0、room 0）",
                  f"quiet={ctx.score('#run', 'ab_quiet')} phase={ab_phase(ctx)} room={ab_room(ctx)}")
        # K2 在下一局（G0）run/start → echo/apply 时重放；断言移到 G0 后

        # =====================================================================
        print("--- G. 常速（白碑 30 tick）→ 终章「缓」（boss 50 tick）", flush=True)
        # =====================================================================
        ok = start_run(ctx)
        ctx.check(ok, "G0：新局开始", f"ok={ok} phase={ab_phase(ctx)}")
        check_cracks(ctx, 2, "G0：岔路地面 K1+K2 各 5 格 blackstone 重现（静默刻碑后下一局）、K3..K6 未刻")
        check_period(ctx, 30, "G1：上一碑为无字（white → 「常」）→ #echo_period=30")
        check_word(ctx, pid2, "G1：无字碑 → 入口无实词（0 个 ab_echo_word）")
        ok = ctx.wait_until(lambda: echo_w_pos(ctx) >= 1, 2.8)
        ctx.check(ok and echo_w_pos(ctx) >= 1, "G2：常：站定约 1.5s 后灯走起（30 tick 一步，w_pos≥1）",
                  f"w_pos={echo_w_pos(ctx)} period={echo_period(ctx)}")
        ok = enter_fork(ctx)
        ctx.check(ok and hit_fork(ctx) == 1, "G3：本局进岔路（hit_fork=1）", f"ok={ok} hit_fork={hit_fork(ctx)}")
        ctx.reset_bot_cursor()
        ok = finish_via_rcon(ctx, "victory", 3)
        ctx.check(ok, "G3：胜利终局 → 槽 3 刻碑（boss 桶）", f"ok={ok} head={ctx.score('#run', 'ab_head')}")
        pid3, ck3 = echo_pid(ctx), echo_crack(ctx)
        ctx.check(
            pid3 in BUCKETS["boss"] and ck3 == 3,
            f"G4：ab_echo_pid ∈ boss（{BUCKETS['boss']}）、ab_crack=3",
            f"pid={pid3} bucket={PID_BUCKET.get(pid3)} crack={ck3}",
        )
        # K3 在下一局（G5）run/start → echo/apply 时重放；断言移到 G5 后

        ok = start_run(ctx)
        ctx.check(ok, "G5：新局开始", f"ok={ok} phase={ab_phase(ctx)}")
        check_cracks(ctx, 3, "G5：岔路地面 K1..K3 各 5 格 blackstone 重现（终章刻碑后下一局）、K4..K6 未刻")
        check_period(ctx, 50, "G5：上一碑为终章（boss → 「缓」）→ #echo_period=50")
        check_word(ctx, pid3, "G5：措辞回响：入口浮字 = 终章碑实词（金色）")
        check_lamp(ctx, 50, "G6：缓（50t=2.5s/步）→ 首步时刻≈(50-w_t)/20s、到位后 1.2s 内不再走（一次一步）、坐标对齐航点")

        # =====================================================================
        print("--- H. 未竟「急」（death 15 tick）", flush=True)
        # =====================================================================
        ok = enter_fork(ctx)
        ctx.check(ok and hit_fork(ctx) == 1, "H0：本局进岔路（hit_fork=1）", f"ok={ok} hit_fork={hit_fork(ctx)}")
        ok = finish_via_rcon(ctx, "defeat", 4)
        ctx.check(ok, "H1：败北终局 → 槽 4 刻碑（death_1 桶）", f"ok={ok} head={ctx.score('#run', 'ab_head')}")
        pid4, ck4 = echo_pid(ctx), echo_crack(ctx)
        ctx.check(
            pid4 in BUCKETS["death_1"] and ck4 == 4,
            f"H2：ab_echo_pid ∈ death_1（{BUCKETS['death_1']}）、ab_crack=4",
            f"pid={pid4} bucket={PID_BUCKET.get(pid4)} crack={ck4}",
        )
        # K4 在下一局（H3）run/start → echo/apply 时重放；断言移到 H3 后
        ok = start_run(ctx)
        ctx.check(ok, "H3：新局开始", f"ok={ok} phase={ab_phase(ctx)}")
        check_cracks(ctx, 4, "H3：岔路地面 K1..K4 各 5 格 blackstone 重现（未竟刻碑后下一局）、K5/K6 未刻")
        check_period(ctx, 15, "H3：上一碑为未竟（death → 「急」）→ #echo_period=15")
        check_word(ctx, pid4, "H3：措辞回响：入口浮字 = 未竟碑实词（金色）")
        check_lamp(ctx, 15, "H4：急（15t=0.75s/步）→ 首步时刻吻合、随后 1.3s 内再走 ≥1 步（w_pos mod4 循环）、坐标对齐航点")

        # =====================================================================
        print("--- I. 日志与收尾", flush=True)
        # =====================================================================
        # 日志体检在 finally 之后才能读（停服后文件完整）；这里只做运行期尾部检查
        logs = [p for p in ctx.work_dir.glob("server-b4-*.log") if p.stat().st_mtime >= T_START]
        bad_hits: list[str] = []
        for lg in logs:
            txt = lg.read_text(encoding="utf-8", errors="replace")
            for m in FAIL_RE.finditer(txt):
                bad_hits.append(f"{lg.name}: {txt[max(0, m.start() - 40):m.start() + 120].replace(chr(10), ' ')}")
        ctx.check(not bad_hits, "I1：运行期服务端日志无加载/执行错误（Failed to execute / Unknown function 等）",
                  " | ".join(bad_hits[:4]))
        ctx.note(f"本次 E2E 共 4 次刻碑（槽 1 放弃 / 槽 2 静默无字 / 槽 3 终章 / 槽 4 未竟），岔路裂纹 4 道。")
    finally:
        if ctx.server_proc is not None:
            try:
                ctx.stop_server("b4-clean")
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
        ("b4-e2e-rcon.jsonl", ctx.rcon_log),
        ("b4-e2e-bot.jsonl", [json.dumps(e, ensure_ascii=False) for e in ctx.bot_events] + ctx.bot_raw),
    ):
        try:
            (EVIDENCE_DIR / name).write_text("\n".join(rows) + "\n", encoding="utf-8")
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] 写 {name} 失败: {e}", flush=True)
    if ctx.server_log and ctx.server_log.is_file():
        try:
            shutil.copy2(ctx.server_log, EVIDENCE_DIR / "b4-e2e-server.log")
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] 拷贝服务端日志失败: {e}", flush=True)
    passed = sum(1 for _, ok, _ in ctx.results if ok)
    lines: list[str] = []
    lines.append("# B4 动词层实机 E2E 报告（e2e_b4.py）")
    lines.append("")
    lines.append(f"- 时间：{now()}（Asia/Shanghai）")
    lines.append("- 环境：探针服 `.tools/probe-server`（Fabric 1.20.1 + Carpet，1G 堆，端口 25567/RCON 25577）；"
                 f"玩家客户端 mineflayer（真实登录/断线/重连/右键；用户名 {USERNAME}）")
    lines.append("- 文案来源：`tools/verb_texts.json`（45 条首触 + 2 条提示；本驱动读入核对 45 条）")
    lines.append(f"- 结果：**{passed} PASS / {len(ctx.results) - passed} FAIL / {len(ctx.results)} 项**（exit={exit_code}）")
    lines.append("")
    lines.append("## 判据与结果")
    lines.append("")
    groups: dict[str, list[tuple[int, str, bool, str]]] = {}
    for i, (label, ok, detail) in enumerate(ctx.results, 1):
        m = re.match(r"([A-K])\d", str(label))
        g = m.group(1) if m else "其他"
        groups.setdefault(g, []).append((i, label, ok, detail))
    for g in sorted(groups, key=lambda x: (x == "其他", x)):
        lines.append(f"### {g} 组")
        lines.append("")
        lines.append("| # | 判据 | 结果 | 备注 |")
        lines.append("|---|---|---|---|")
        for i, label, ok, detail in groups[g]:
            d = (detail or "").replace("|", "\\|").replace("\n", " ")[:140]
            lab = str(label).replace("|", "\\|")
            lines.append(f"| {i} | {lab} | {'PASS' if ok else 'FAIL'} | {d} |")
        lines.append("")
    lines.append("## 回归（同一数据包上的相关套件）")
    lines.append("")
    if REGRESSION:
        lines.append(f"- {REGRESSION}")
    else:
        lines.append("- 未通过 `--regression` 传入回归结果；见任务板 / daily。")
    lines.append("")
    lines.append("## 口径与边界")
    lines.append("")
    lines.append("- 真实玩家动作：`/trigger ab_start set 1`、`/trigger ab_verb set n` 兜底、断线/重连由 mineflayer 客户端发聊天命令/真实断线；"
                 "右键触石由 mineflayer 发 `use_entity`（mouse=2 带命中点，失败再退 mouse=0），经服务端 `player_interacted_with_entity` "
                 "→ 单 criterion advancement abyss:verb_touch_{v}_{r} 的奖励函数 → `abyss:verb/touch/*`（1.20.1 的 rewards.function 只在整条进度完成时执行，36 条 criteria 合并成一条时永不触发，故拆成 36 条）；浮字/标签/滑石/灯/裂纹/分数均用 RCON 读取服务端真实状态"
                 "（`data get entity` / `scoreboard players get` / `execute if block` / `execute if entity`）。")
    lines.append("- RCON 仅用于：清场初始化与读取；`room/enter/5`、`room/enter/8` 模拟「走进休整房/岔路」（与走门同一入口函数，"
                 "真实走门 → 房已由 B2/B3 走过）；`finish/victory|defeat|abandon` 模拟终局；`execute as 玩家 run trigger ab_verb set 3`（D5 兜底路径）；"
                 "停服/存档。本脚本不发送 RCON setblock 造滑石/触石，不直接写档案分数，不直接调 `verb/touch/*`（除真实右键失败时的 /trigger 兜底，会 note）。")
    lines.append("- **未验证**：① 真人肉眼观感（触石单字标签/首触浮字的字号、朝向、可读性；滑石 2×2 的辨识度；灯的形象与走位观感）；"
                 "② 真实步行触发滑石（本脚本用 RCON tp 到滑石上，站位命中逻辑与步行一致，但未走完整动线）；"
                 "③ 多人并发（多玩家各自进度时档案为全局单份，与 B2/B3 同）；④ 真实战斗流程里走门进房（房间到达由 RCON `room/enter` 模拟，"
                 "触摸触发本身与房间到达无关）；⑤ 四类真实终局（胜/败/弃/静默）之外的其它刻碑路径。")
    lines.append("- 数据包证据：`tests/evidence/b4-e2e-rcon.jsonl`、`b4-e2e-bot.jsonl`、`b4-e2e-server.log`（本次服务端日志）。")
    lines.append("")
    if ctx.notes:
        lines.append("## 备注 / 观察")
        lines.append("")
        for n in ctx.notes:
            lines.append(f"- {n}")
        lines.append("")
    lines.append("## 清理")
    lines.append("")
    lines.append("- 探针服已 `stop` 并确认 25567/25577 释放；bot 进程退出；主树 pack 已重新部署。"
                 "探针世界存档保留本次刻下的 4 块碑/4 道裂纹（下一轮 E2E 清场会重置）。")
    lines.append("")
    (EVIDENCE_DIR / "b4-e2e-playthrough.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="B4 动词层实机 E2E（探针服 + mineflayer + RCON）")
    p.add_argument("--allow-other-java", action="store_true", help="允许其它 java.exe 进程存在（仅告警）")
    p.add_argument("--regression", default="", help="回归数字摘要（写进证据；如 e2e_b2=91 PASS…）")
    args = p.parse_args(argv)
    global REGRESSION
    REGRESSION = str(args.regression or "")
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
