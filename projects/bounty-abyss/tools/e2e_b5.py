#!/usr/bin/env python3
"""B5/B6 确认与翻面实机 E2E：探针服 + 真实 mineflayer 玩家 + RCON 侧证据。

回归：同包另跑 e2e_b2（碑林）、e2e_b3（三回响）、e2e_b4（动词层）；本驱动不内联重跑它们。

验证 B5「说词确认 → 滑石等 → 翻面」与 B6「九房翻面 + 每次开局复原」在真实 1.20.1 服务端上的行为：
  A. 清场静态：9 词 / 9 簇 × 12 词 / 翻面额度 2 / 提示文案；翻面分类（3 类 × 3 房）与改动格数；
     55 interaction / 45 标签 / 0 浮字；9 房基线方块采样与 72 格保护（36 触石 + 36 滑石）；
  B. 说词：局外说词只得到「不是说话的时候」；房内说词只记下词、无确认消息、不翻面；越界词只得到
     「没听清」；/reload 后词与局内状态保留（archive 不清）、包已重载；站上滑石 50 tick 才翻面；
  C. 翻面：9 房各自翻面后 base 2 行（金/黄）+ 额外浮字（aqua：岔路 1 / 商店 2 / 王座 1）的
     文本/颜色/坐标/条数；改动格翻成里侧方块（≤30 格全查；入口/事件/战斗房 B 采样 24 格）；
  D. 确认协议：说词 → 滑石等 → 翻面（词被消费）；已翻不重翻；满 2 间后第 3 间只说词不翻；
     两词不同房各自登记、后房翻面不影响前房保留的词；休整/商店落点即滑石（进房立即说词才翻）；
     每局从新局重置（翻面复原/计数清零）；
  E. 收局：每局 abandon 后清场（浮字 0 / 55 interaction / 45 标签 / 计数 0），已翻方块保留到
     下一局；下一局基线复原（world/setup 重放）；六局不同翻面组合；局外再说词仍只得到提示；
  G. 运行期服务端日志无加载/执行错误；证据体量（rcon / bot 记录条数）。

RCON 在本脚本里用于：清场初始化、传送站位、读取服务端状态、模拟「走进某房」（room/enter）、
终局（finish/abandon）与 /reload；玩家动作（`/trigger ab_word set n` 说词、`/trigger ab_start set 1`
开局）由真实 mineflayer 客户端发聊天命令完成；/reload 后 `confirm/hint` 的提示消息用于确认包已重载。

用法（在项目根目录）：
    python tools/e2e_b5.py
    python tools/e2e_b5.py --regression "e2e_b2=91 PASS / 0 FAIL；e2e_b3=106 PASS / 0 FAIL；…"
证据输出：
    tests/evidence/b5-e2e-playthrough.txt
    tests/evidence/b5-e2e-rcon.jsonl
    tests/evidence/b5-e2e-bot.jsonl
    tests/evidence/b5-e2e-server.log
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
import confirm_ingame  # noqa: E402
import e2e_b2 as b2  # noqa: E402
import e2e_b4 as b4  # noqa: E402
import e2e_v4 as v4  # noqa: E402
import flip_ingame  # noqa: E402

ROOT = v4.ROOT
PROJECT = v4.PROJECT
EVIDENCE_DIR = PROJECT / "tests" / "evidence"
GAME_JSON = PROJECT / "game.json"
T_START = time.time()

# e2e_b4 在模块级把 e2e_b2 的 bot 脚本/工作目录/用户名改成了 B4 专用；B5 再改成自己的。
b2.BOT_SCRIPT = ROOT / "tools" / "bot-e2e" / "b4_verb_bot.mjs"
b2.WORK_DIR = ROOT / ".tools" / "bot-e2e-play" / "b5"
b2.USERNAME = "FlipB5Bot"
b4.USERNAME = b2.USERNAME
USERNAME = b2.USERNAME
Ctx = b2.Ctx

GAME = json.loads(GAME_JSON.read_text(encoding="utf-8"))
FCTX = flip_ingame.validate_config(GAME, PROJECT)
CCTX = confirm_ingame.validate_config(GAME, PROJECT)
KINDS = {str(k): str(v) for k, v in FCTX["kinds"].items()}
CHANGED = {str(k): [tuple(x) for x in v] for k, v in FCTX["changed"].items()}
EXTRAS = {str(k): list(v) for k, v in FCTX["extras"].items()}
TEXTS = FCTX["texts"]
TEXT_POS = {str(k): tuple(float(x) for x in v) for k, v in FCTX["text_pos"].items()}
STYLE = FCTX["style"]
ESTYLE = FCTX["extra"]
BASE_COLORS = [str(c) for c in STYLE["colors"]]
BASE_GAP = float(STYLE["line_gap"])
EXTRA_GAP = float(ESTYLE["line_gap"])
EXTRA_COLOR = str(ESTYLE["color"])
FLIP_TAG = str(FCTX["flip_tag"])
WORDS = {int(k): str(v) for k, v in CCTX["words"].items()}
CLUSTERS = list(CCTX["clusters"])
MSG = {str(k): str(v) for k, v in CCTX["messages"].items()}
MAX_FLIPS = int(CCTX["max_flips"])

ROOM_NAMES = list(b4.ROOM_NAMES)
R = b4.R  # 动词/确认/翻面编号：entrance=1 … boss=9（RUN_ROOMS 顺序）
AB = b4.AB  # #run ab_room 取值（gen_world 顺序）
ORG = {str(k): tuple(int(x) for x in v) for k, v in FCTX["origins"].items()}
EXPECT_KINDS = {
    "entrance": "block", "combat_a": "light", "combat_b": "block",
    "fork": "visual", "elite": "light", "rest": "light",
    "event": "block", "shop": "visual", "boss": "visual",
}
EXPECT_CHANGED = {
    "entrance": 133, "combat_a": 16, "combat_b": 1127, "fork": 25, "elite": 8,
    "rest": 10, "event": 49, "shop": 2, "boss": 2,
}
FAIL_RE = re.compile(
    r"Failed to load function|Couldn't load tag|Unknown function|Failed to execute|"
    r"Incorrect argument|Expected integer|Unknown scoreboard objective|Only one entity is allowed"
)
REGRESSION = ""


def now() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")


def fnum(v: float) -> str:
    return f"{v:.10f}".rstrip("0").rstrip(".")


# --------------------------------------------------------------------------- 状态读取
def c_cnt(ctx: Ctx) -> int | None:
    return ctx.score("#c_cnt", "ab_confirm")


def cw(ctx: Ctx, room: str) -> int | None:
    return ctx.score(f"#cw{R[room]}", "ab_confirm")


def fl(ctx: Ctx, room: str) -> int | None:
    return ctx.score(f"#fl{R[room]}", "ab_confirm")


def ab_phase(ctx: Ctx) -> int | None:
    return ctx.score("#run", "ab_phase")


def ab_room(ctx: Ctx) -> int | None:
    return ctx.score("#run", "ab_room")


def v_show(ctx: Ctx) -> int | None:
    return ctx.score("#v_show", "ab_vflag")


def v_wait(ctx: Ctx) -> int | None:
    return ctx.score("#v_wait", "ab_vflag")


def v_flag(ctx: Ctx, room: str, v: str) -> int | None:
    return ctx.score(f"#v{R[room]}{v}", "ab_vflag")


def flip_txt_n(ctx: Ctx) -> int | None:
    return ctx.count_entities(f"type=minecraft:text_display,tag={FLIP_TAG}")


def flip_room_n(ctx: Ctx, room: str) -> int | None:
    return ctx.count_entities(f"type=minecraft:text_display,tag={FLIP_TAG},tag=ab_flip_{room}")


def confirm_hud(ctx: Ctx, c: int) -> bool:
    """HUD「里侧 c/2」：当前档持有人 = 2，其余档位不残留。"""
    ok = ctx.score(f"§8里侧§f{c}§8/2", "ab_hud") == 2
    others = [d for d in range(MAX_FLIPS + 1) if d != c and ctx.score(f"§8里侧§f{d}§8/2", "ab_hud") is not None]
    return ok and not others


def verb_hud(ctx: Ctx, c: int) -> bool:
    """HUD「已触 c/5」：当前档持有人 = 3，其余档位不残留。"""
    ok = ctx.score(f"§8已触§f{c}§8/5", "ab_hud") == 3
    others = [d for d in range(6) if d != c and ctx.score(f"§8已触§f{d}§8/5", "ab_hud") is not None]
    return ok and not others


def msgs_since(ctx: Ctx) -> list[str]:
    """自上次 bot 游标以来收到的聊天消息文本（不含 title/actionbar/event）。"""
    with ctx.bot_cond:
        evs = list(ctx.bot_events[ctx.bot_index:])
    return [str(e.get("text", "")) for e in evs if e.get("ev") == "message"]


# --------------------------------------------------------------------------- 坐标推导
def base_line_pos(room: str, i: int) -> tuple[float, float, float]:
    ox, oy, oz = ORG[room]
    tx, ty, tz = TEXT_POS[room]
    return (ox + tx, oy + ty - i * BASE_GAP, oz + tz)


def extra_line_pos(room: str, ei: int, li: int) -> tuple[float, float, float]:
    ox, oy, oz = ORG[room]
    ex, ey, ez = EXTRAS[room][ei]["pos"]
    return (ox + float(ex), oy + float(ey) - li * EXTRA_GAP, oz + float(ez))


def flip_raw(ctx: Ctx, room: str, line_no: int = 0, cid: int | None = None, extra: tuple[int, int] | None = None) -> str:
    tags = [f"tag={FLIP_TAG}", f"tag=ab_flip_{room}"]
    if extra is not None:
        ei, li = extra
        tags.append(f"tag=ab_flip_{room}_x{ei + 1}_{li + 1}")
    else:
        tags.append(f"tag=ab_flip_{room}_l{line_no}")
    if cid is not None:
        tags.append(f"tag=ab_flip_w{cid}")
    sel = "type=minecraft:text_display," + ",".join(tags)
    return ctx.rcon(f"data get entity @e[{sel},limit=1]", kind="read")


def sample_indices(n: int, cap: int) -> list[int]:
    """从 n 格里取 ≤cap 个：总数不超过 cap 时全取；否则首尾各 2 + 均布。"""
    if n <= cap:
        return list(range(n))
    idx = {0, 1, n - 1, n - 2}
    k = max(0, cap - 4)
    if k > 0:
        step = (n - 5) / (k - 1) if k > 1 else 0
        for j in range(k):
            idx.add(int(round(2 + j * step)))
    return sorted(i for i in idx if 0 <= i < n)


# --------------------------------------------------------------------------- 检查
def room_text_check(ctx: Ctx, room: str, cid: int, label: str) -> bool:
    """翻面浮字：base 行（text/颜色金/黄/坐标）+ extras（aqua/坐标）+ 本房条数。"""
    bad: list[str] = []
    rendered = TEXTS[room]["rendered"]
    lines = [str(x) for x in (rendered.get(cid, rendered.get(str(cid))) or [])]
    base = [str(x) for x in TEXTS[room]["base"]]
    word_idx = next((i for i, b in enumerate(base) if "{word}" in b), None)
    if not lines:
        bad.append(f"rendered[cid={cid}] 不存在")
    for i, ln in enumerate(lines):
        raw = flip_raw(ctx, room, line_no=i + 1, cid=cid if i == word_idx else None)
        ep = base_line_pos(room, i)
        pos = b4.parse_pos(raw)
        color = BASE_COLORS[i] if i < len(BASE_COLORS) else BASE_COLORS[-1]
        if f'"text":"{ln}"' not in raw:
            bad.append(f"l{i + 1} text≠{ln!r}")
        if f'"color":"{color}"' not in raw:
            bad.append(f"l{i + 1} color≠{color}")
        if not b4.near(pos, ep, 0.06):
            bad.append(f"l{i + 1} pos={pos} want={tuple(round(v, 2) for v in ep)}")
    n_exp = len(lines)
    for ei, e in enumerate(EXTRAS[room]):
        ec = str(e.get("color", EXTRA_COLOR))
        elines = [str(x) for x in e["lines"]]
        n_exp += len(elines)
        for li, ln in enumerate(elines):
            raw = flip_raw(ctx, room, extra=(ei, li))
            ep = extra_line_pos(room, ei, li)
            pos = b4.parse_pos(raw)
            if f'"text":"{ln}"' not in raw:
                bad.append(f"x{ei + 1}.{li + 1} text≠{ln!r}")
            if f'"color":"{ec}"' not in raw:
                bad.append(f"x{ei + 1}.{li + 1} color≠{ec}")
            if not b4.near(pos, ep, 0.06):
                bad.append(f"x{ei + 1}.{li + 1} pos={pos} want={tuple(round(v, 2) for v in ep)}")
    n = flip_room_n(ctx, room)
    if n != n_exp:
        bad.append(f"本房浮字={n} want={n_exp}")
    return ctx.check(not bad, label, f"cid={cid}; " + "; ".join(bad[:5]))


def room_changed_check(ctx: Ctx, room: str, label: str, cap: int = 30) -> bool:
    """翻面落格：CHANGED 里每格 new 已就位（≤cap 全查，否则采样）。"""
    ox, oy, oz = ORG[room]
    cells = CHANGED[room]
    idxs = sample_indices(len(cells), cap)
    bad: list[str] = []
    for i in idxs:
        dx, dy, dz, _orig, new = cells[i]
        if not ctx.has_block(ox + dx, oy + dy, oz + dz, new):
            bad.append(f"({ox + dx},{oy + dy},{oz + dz})≠{new}")
    scope = "全查" if len(idxs) == len(cells) else "采样"
    return ctx.check(not bad, label, f"{scope} {len(idxs)}/{len(cells)} 格; " + "; ".join(bad[:5]))


def room_protect_check(ctx: Ctx, room: str, label: str) -> bool:
    """翻面保护：本房 4 触石 + 4 滑石不被翻动。"""
    bad: list[str] = []
    for v in ("m", "l", "s", "r"):
        bx, by, bz = b4.stone_block(room, v)
        blk = str(b4.VERBS[v]["block"]).split(":")[-1]
        if not ctx.has_block(bx, by, bz, blk):
            bad.append(f"{v}触石@({bx},{by},{bz})≠{blk}")
    for (bx, by, bz) in b4.pad_blocks(room):
        if not ctx.has_block(bx, by, bz, "mossy_stone_bricks"):
            bad.append(f"滑石@({bx},{by},{bz})")
    return ctx.check(not bad, label, "; ".join(bad[:8]))


def baseline_bad(ctx: Ctx, room: str, cap: int = 8) -> list[str]:
    """基线采样：CHANGED 里的 orig 方块仍在原位（未翻面/已复原）。"""
    ox, oy, oz = ORG[room]
    cells = CHANGED[room]
    bad: list[str] = []
    for i in sample_indices(len(cells), cap):
        dx, dy, dz, orig, _new = cells[i]
        if not ctx.has_block(ox + dx, oy + dy, oz + dz, orig):
            bad.append(f"({ox + dx},{oy + dy},{oz + dz})≠{orig}")
    return bad


def retention_check(ctx: Ctx, rooms: list[str], label: str) -> bool:
    """收局后翻面仍在：各房 CHANGED[0] 的 new 仍在（cleanup 不重放 world/setup）。"""
    bad: list[str] = []
    for room in rooms:
        dx, dy, dz, _orig, new = CHANGED[room][0]
        ox, oy, oz = ORG[room]
        if not ctx.has_block(ox + dx, oy + dy, oz + dz, new):
            bad.append(f"{room}@({ox + dx},{oy + dy},{oz + dz})≠{new}")
    return ctx.check(not bad, label, "; ".join(bad) or f"{len(rooms)} 房首格")


# --------------------------------------------------------------------------- 动作
def ask(ctx: Ctx, n: int) -> None:
    """真实玩家发 `/trigger ab_word set n`。"""
    ctx.bot_chat(f"/trigger ab_word set {n}")


def tp_pad(ctx: Ctx, room: str) -> tuple[float, float, float]:
    x, y, z = b4.pad_center(room)
    ctx.rcon(f"execute in minecraft:overworld run tp {USERNAME} {fnum(x)} {fnum(y)} {fnum(z)} 0 0", kind="act")
    return (x, y, z)


def clear_enemies(ctx: Ctx) -> None:
    """清掉战斗房/王座房进门时刷出的敌怪（spawn/* 召唤物带 tag=ab_enemy）；E2E 只测文本与翻面，不陪怪打。"""
    ctx.rcon("kill @e[tag=ab_enemy]", kind="act")


def enter_safe(ctx: Ctx, room: str, timeout: float = 6.0) -> bool:
    """进战斗房/王座房：先进房（会触发 room/arrive_fight 刷怪），随即清掉 ab_enemy。"""
    ok = b4.enter_room(ctx, room, timeout)
    clear_enemies(ctx)
    return ok


def clean_bad(ctx: Ctx) -> list[str]:
    """收局清场断言缺项（空列表 = 清干净）。"""
    bad: list[str] = []
    cw_bad = [r for r in ROOM_NAMES if cw(ctx, r) != 0]
    fl_bad = [r for r in ROOM_NAMES if fl(ctx, r) != 0]
    if cw_bad:
        bad.append(f"cw≠0:{cw_bad}")
    if fl_bad:
        bad.append(f"fl≠0:{fl_bad}")
    n = flip_txt_n(ctx)
    if n != 0:
        bad.append(f"flip_txt={n}")
    n_i, n_l, n_v = b4.ints(ctx), b4.vlabels(ctx), b4.vtxt(ctx)
    if n_i != 55:
        bad.append(f"int={n_i}")
    if n_l != 45:
        bad.append(f"label={n_l}")
    if n_v != 0:
        bad.append(f"vtxt={n_v}")
    return bad


def begin_run(ctx: Ctx, idx: int, rooms: list[str]) -> None:
    """开新局并断言：开局成功 / 提示 / HUD 归零 / 新局清空 / 基线复原。"""
    ok = b4.start_run(ctx)
    # B5 只测桥面/翻面装置，不测战斗：room/enter 进战斗房会刷怪，站桩 bot 被打死后
    # 会真实走 finish/defeat 再刻一块碑（head 多 +1，后续局槽位全偏移）。
    # 开局 run/start 会 clear_run_effects，所以抵抗在 start 之后再给。
    # 必须用 amplifier 4（Resistance V = 满减伤）；用 255 会按 byte 回绕成 -1 反而无效。
    ctx.rcon(f"effect give {USERNAME} minecraft:resistance infinite 4 true", kind="setup")
    ctx.check(ok and ab_phase(ctx) == 2 and ab_room(ctx) == 1,
              f"E{idx}a：开局（ab_phase=2 / ab_room=1）",
              f"ok={ok} phase={ab_phase(ctx)} room={ab_room(ctx)}")
    hint = ctx.wait_chat("它不答话", 7.0)
    ctx.check(bool(hint), f"E{idx}b：开局提示含「它不答话」", "" if hint else "等待 hint 超时")
    time.sleep(0.5)
    hc, hv = confirm_hud(ctx, 0), verb_hud(ctx, 0)
    ctx.check(hc and hv, f"E{idx}c：HUD「里侧 0/2」+「已触 0/5」",
              f"confirm_hud={hc} verb_hud={hv}")
    cw_bad = [r for r in ROOM_NAMES if cw(ctx, r) != 0]
    fl_bad = [r for r in ROOM_NAMES if fl(ctx, r) != 0]
    fresh = (c_cnt(ctx) == 0 and not cw_bad and not fl_bad and flip_txt_n(ctx) == 0
             and b4.vtxt(ctx) == 0 and v_show(ctx) == 0)
    ctx.check(fresh, f"E{idx}d：新局清空（c_cnt=0 / 9×(cw,fl)=0 / 翻面浮字=0 / 动词浮字=0 / #v_show=0）",
              f"c_cnt={c_cnt(ctx)} cw≠0:{cw_bad} fl≠0:{fl_bad} flip_txt={flip_txt_n(ctx)} vtxt={b4.vtxt(ctx)} v_show={v_show(ctx)}")
    bad: list[str] = []
    for room in rooms:
        bad += [f"{room}:{x}" for x in baseline_bad(ctx, room)]
    ctx.check(not bad, f"E{idx}e：开局基线（{'/'.join(rooms)} 原方块在位）", "; ".join(bad[:8]))


def end_run(ctx: Ctx, idx: int, head: int, flipped: list[str]) -> None:
    """abandon 收局并断言：清场 + 已翻方块保留。"""
    ok = b4.finish_via_rcon(ctx, "abandon", head)
    time.sleep(0.6)
    bad = clean_bad(ctx)
    clean = (ab_phase(ctx) == 0 and c_cnt(ctx) == 0 and not bad)
    ctx.check(ok and clean, f"E{idx}f：abandon 收局（槽 {head}）——清场（浮字 0 / 55 interaction / 45 标签 / 计数 0）",
              f"ok={ok} phase={ab_phase(ctx)} c_cnt={c_cnt(ctx)} " + ("; ".join(bad) or "clean"))
    retention_check(ctx, flipped, f"E{idx}g：收局不重置方块——{'/'.join(flipped)} 翻面保留到下一局")


# --------------------------------------------------------------------------- 主流程
def run(ctx: Ctx) -> int:
    print("=== B5/B6 确认与翻面 E2E ===", flush=True)
    ctx.gate()
    ctx.deploy()
    ctx.start_server("b5-a")
    try:
        ctx.bot_start()
        sp = ctx.wait_spawn(40.0)
        ctx.check(sp is not None, "bot 进服（spawn）", "" if sp else "等待 spawn 超时")
        b4.reset_verb_env(ctx)
        ctx.rcon("function abyss:confirm/reset", kind="setup")
        ctx.rcon("gamerule sendCommandFeedback false", kind="setup")
        ctx.wait_until(lambda: flip_txt_n(ctx) == 0, 5.0)

        # =====================================================================
        print("--- A. 清场静态：配置 / 分类 / 实体 / 基线 / 保护", flush=True)
        # =====================================================================
        word_list = [WORDS[k] for k in sorted(WORDS)]
        want_words = list("灯门影火石水字风归")
        clusters_ok = (len(CLUSTERS) == 9 and all(
            int(c["id"]) == i and str(c["word"]) == WORDS[i] and len(c["words"]) == 12
            for i, c in enumerate(CLUSTERS, 1)))
        msgs_ok = (all(MSG.get(k) for k in ("hint", "bad_word", "outside", "help_line"))
                   and "它不答话" in MSG["hint"] and "没听清" in MSG["bad_word"]
                   and "不是说话的时候" in MSG["outside"])
        ctx.check(word_list == want_words and clusters_ok and MAX_FLIPS == 2 and msgs_ok,
                  "A0a：确认词表（9 词=灯门影火石水字风归 / 9 簇 × 12 词 / 额度 2 / 提示文案齐全）",
                  f"words={''.join(word_list)} clusters={len(CLUSTERS)} max_flips={MAX_FLIPS} msgs={msgs_ok}")

        kinds_ok = KINDS == EXPECT_KINDS
        lens_ok = {r: len(CHANGED[r]) for r in ROOM_NAMES} == EXPECT_CHANGED
        texts_ok = all(
            len(TEXTS[r]["base"]) == 2
            and all(len(TEXTS[r]["rendered"].get(c, TEXTS[r]["rendered"].get(str(c), []))) == 2 for c in range(1, 10))
            for r in ROOM_NAMES)
        ctx.check(kinds_ok and lens_ok and texts_ok and CCTX["flip_tag"] == FLIP_TAG,
                  "A0b：翻面分类（3 类 × 3 房）/ 改动格数 / 9 房 base 2 行 × 9 词渲染 / flip_tag 一致",
                  f"kinds={KINDS == EXPECT_KINDS} lens={lens_ok} texts={texts_ok} kinds_val={KINDS if not kinds_ok else 'ok'}")

        n_int, n_lab, n_v, n_f = b4.ints(ctx), b4.vlabels(ctx), b4.vtxt(ctx), flip_txt_n(ctx)
        ctx.check(n_int == 55 and n_lab == 45 and n_v == 0 and n_f == 0 and b4.stele_txt(ctx) == 0,
                  "A2：清场后实体 = 55 interaction / 45 标签 / 0 动词浮字 / 0 翻面浮字 / 0 碑文",
                  f"int={n_int} label={n_lab} vtxt={n_v} flip={n_f} stele={b4.stele_txt(ctx)}")

        cw_bad = [r for r in ROOM_NAMES if cw(ctx, r) != 0]
        fl_bad = [r for r in ROOM_NAMES if fl(ctx, r) != 0]
        vw_bad = [r for r in ROOM_NAMES if v_flag(ctx, r, "w") != 0]
        sc_ok = (c_cnt(ctx) == 0 and not cw_bad and not fl_bad and ab_phase(ctx) == 0 and ab_room(ctx) == 0
                 and v_show(ctx) == 0 and v_wait(ctx) == 0 and not vw_bad)
        ctx.check(sc_ok, "A3：清场后分数清零（c_cnt / 9×(cw,fl) / phase=0 / room=0 / #v_show / #v_wait / 9×#v*w）",
                  f"c_cnt={c_cnt(ctx)} cw≠0:{cw_bad} fl≠0:{fl_bad} phase={ab_phase(ctx)} room={ab_room(ctx)} "
                  f"v_show={v_show(ctx)} v_wait={v_wait(ctx)} vw≠0:{vw_bad}")

        bad: list[str] = []
        for room in ROOM_NAMES:
            bad += [f"{room}:{x}" for x in baseline_bad(ctx, room)]
        ctx.check(not bad, "A4：9 房基线（player 改动格 orig 方块均在位）", "; ".join(bad[:8]))

        bad = []
        for room in ROOM_NAMES:
            for v in ("m", "l", "s", "r"):
                bx, by, bz = b4.stone_block(room, v)
                blk = str(b4.VERBS[v]["block"]).split(":")[-1]
                if not ctx.has_block(bx, by, bz, blk):
                    bad.append(f"{room}/{v}触石@({bx},{by},{bz})")
            for (bx, by, bz) in b4.pad_blocks(room):
                if not ctx.has_block(bx, by, bz, "mossy_stone_bricks"):
                    bad.append(f"{room}滑石@({bx},{by},{bz})")
        ctx.check(not bad, "A5：9 房 × 8 保护格（4 触石 + 4 滑石）全部就位（翻面不得动它们）", "; ".join(bad[:8]))

        # =====================================================================
        print("--- B. 说词确认（局外 / 房内 / 越界 / reload）", flush=True)
        # =====================================================================
        ctx.reset_bot_cursor()
        ask(ctx, 6)
        outside = ctx.wait_chat("不是说话的时候", 4.0)
        time.sleep(0.4)
        extra = msgs_since(ctx)
        ctx.check(bool(outside) and not extra and cw(ctx, "entrance") == 0 and fl(ctx, "entrance") == 0 and c_cnt(ctx) == 0,
                  "B0：局外说词 6——只得到「不是说话的时候」，不记词、不翻面",
                  f"outside={'ok' if outside else 'timeout'} extra={extra[:3]} cw1={cw(ctx, 'entrance')} "
                  f"fl1={fl(ctx, 'entrance')} c_cnt={c_cnt(ctx)}")

        # ---------------------------------------------------------------------
        print("--- E1. 第 1 局：入口 等→翻（水）→ 岔路 等→翻（石）→ 战斗房 A 说 2 等（额度挡）", flush=True)
        # ---------------------------------------------------------------------
        begin_run(ctx, 1, ["entrance", "fork"])

        ctx.reset_bot_cursor()
        ask(ctx, 6)
        recorded = ctx.wait_until(lambda: cw(ctx, "entrance") == 6, 4.0, interval=0.08)
        time.sleep(0.7)
        msgs = msgs_since(ctx)
        ctx.check(recorded and not msgs and fl(ctx, "entrance") == 0 and c_cnt(ctx) == 0 and flip_txt_n(ctx) == 0
                  and confirm_hud(ctx, 0) and verb_hud(ctx, 0),
                  "B1：房内说 6（水）——只记下词（#cw1=6），无确认消息、不翻面；HUD 仍 0/2、已触 0/5",
                  f"cw1={cw(ctx, 'entrance')} msgs={msgs[:3]} fl1={fl(ctx, 'entrance')} c_cnt={c_cnt(ctx)} "
                  f"flip_txt={flip_txt_n(ctx)}")

        ctx.reset_bot_cursor()
        ask(ctx, 10)
        badm = ctx.wait_chat("没听清", 4.0)
        time.sleep(0.4)
        msgs = msgs_since(ctx)
        ctx.check(bool(badm) and not msgs and cw(ctx, "entrance") == 6 and fl(ctx, "entrance") == 0 and c_cnt(ctx) == 0,
                  "B2：越界词 10——只得到「没听清」提示，词不变（仍 6）、不翻面",
                  f"got={'没听清' in str(badm)} msgs={msgs[:3]} cw1={cw(ctx, 'entrance')} fl1={fl(ctx, 'entrance')}")

        ctx.rcon("reload", kind="act")
        time.sleep(4.5)
        ctx.reset_bot_cursor()
        ctx.rcon(f"execute as {USERNAME} run function abyss:confirm/hint", kind="act")
        hint2 = ctx.wait_chat("它不答话", 4.0)
        reload_ok = (bool(hint2) and cw(ctx, "entrance") == 6 and ab_phase(ctx) == 2 and ab_room(ctx) == 1
                     and fl(ctx, "entrance") == 0 and c_cnt(ctx) == 0 and flip_txt_n(ctx) == 0
                     and b4.ints(ctx) == 55 and b4.vlabels(ctx) == 45)
        ctx.check(reload_ok, "B3：/reload 后包已重载（confirm/hint 可调）且词保留（#cw1=6）、局内状态不变（phase=2/room=1）、实体 55/45",
                  f"hint2={'ok' if hint2 else 'timeout'} cw1={cw(ctx, 'entrance')} phase={ab_phase(ctx)} room={ab_room(ctx)} "
                  f"fl1={fl(ctx, 'entrance')} c_cnt={c_cnt(ctx)} flip_txt={flip_txt_n(ctx)} ints={b4.ints(ctx)} labels={b4.vlabels(ctx)}")

        tp_pad(ctx, "entrance")
        okf = ctx.wait_until(lambda: fl(ctx, "entrance") == 1 and c_cnt(ctx) == 1 and cw(ctx, "entrance") == 0, 9.0, interval=0.1)
        time.sleep(0.5)
        st = (okf and fl(ctx, "entrance") == 1 and c_cnt(ctx) == 1 and cw(ctx, "entrance") == 0 and flip_txt_n(ctx) == 2
              and confirm_hud(ctx, 1) and verb_hud(ctx, 1) and v_flag(ctx, "entrance", "w") == 1 and v_show(ctx) == 1)
        ctx.check(st, "B4：站上入口滑石 50 tick → 翻面（fl1=1 / c_cnt=1 / cw1=0 / 浮字 2 / HUD 里侧 1/2 + 已触 1/5 / #v1w=1）",
                  f"fl1={fl(ctx, 'entrance')} c_cnt={c_cnt(ctx)} cw1={cw(ctx, 'entrance')} flip_txt={flip_txt_n(ctx)} "
                  f"confirm_hud={confirm_hud(ctx, 1)} verb_hud={verb_hud(ctx, 1)} v1w={v_flag(ctx, 'entrance', 'w')} v_show={v_show(ctx)}")

        room_text_check(ctx, "entrance", 6, "C1a：入口翻面浮字（2 行：文本 / 颜色金+黄 / 坐标 / 条数 2）")
        room_changed_check(ctx, "entrance", "C1b：入口翻面落格（133 格 gold_block → oxidized_copper，采样 24）", cap=24)
        room_protect_check(ctx, "entrance", "C1c：入口翻面保护（4 触石 + 4 滑石未被翻动）")

        time.sleep(4.6)
        ctx.check(fl(ctx, "entrance") == 1 and c_cnt(ctx) == 1 and cw(ctx, "entrance") == 0 and flip_txt_n(ctx) == 2,
                  "D1：已翻面后再站 4.6s（>80 tick）不重翻、不重发浮字（fl1=1 / c_cnt=1 / 浮字 2）",
                  f"fl1={fl(ctx, 'entrance')} c_cnt={c_cnt(ctx)} cw1={cw(ctx, 'entrance')} flip_txt={flip_txt_n(ctx)}")

        ok = b4.enter_room(ctx, "fork")
        time.sleep(0.3)
        ctx.check(ok and ab_room(ctx) == AB["fork"] and cw(ctx, "fork") == 0 and fl(ctx, "fork") == 0,
                  "D2a：进门到岔路——本房词位空（#cw4=0）、未翻（#fl4=0）",
                  f"ok={ok} room={ab_room(ctx)} cw4={cw(ctx, 'fork')} fl4={fl(ctx, 'fork')}")

        ctx.reset_bot_cursor()
        ask(ctx, 5)
        rec = ctx.wait_until(lambda: cw(ctx, "fork") == 5, 4.0, interval=0.08)
        time.sleep(0.6)
        msgs = msgs_since(ctx)
        ctx.check(rec and not msgs and fl(ctx, "fork") == 0 and c_cnt(ctx) == 1 and v_show(ctx) == 0,
                  "D2b：岔路说 5（石）——词记下（#cw4=5）、无消息、未翻面；HUD 已触 0/5",
                  f"cw4={cw(ctx, 'fork')} msgs={msgs[:3]} fl4={fl(ctx, 'fork')} c_cnt={c_cnt(ctx)} v_show={v_show(ctx)}")

        tp_pad(ctx, "fork")
        okf = ctx.wait_until(lambda: fl(ctx, "fork") == 1 and c_cnt(ctx) == 2 and cw(ctx, "fork") == 0, 9.0, interval=0.1)
        time.sleep(0.5)
        st = (okf and fl(ctx, "fork") == 1 and c_cnt(ctx) == 2 and cw(ctx, "fork") == 0 and flip_txt_n(ctx) == 5
              and confirm_hud(ctx, 2) and verb_hud(ctx, 1) and v_flag(ctx, "fork", "w") == 1 and v_show(ctx) == 1)
        ctx.check(st, "D2c：站上岔路滑石 50 tick → 翻面（fl4=1 / c_cnt=2 / cw4=0 / 浮字 5 / HUD 里侧 2/2 + 已触 1/5）",
                  f"fl4={fl(ctx, 'fork')} c_cnt={c_cnt(ctx)} cw4={cw(ctx, 'fork')} flip_txt={flip_txt_n(ctx)} "
                  f"confirm_hud={confirm_hud(ctx, 2)} verb_hud={verb_hud(ctx, 1)} v4w={v_flag(ctx, 'fork', 'w')} v_show={v_show(ctx)}")

        room_text_check(ctx, "fork", 5, "C4a：岔路翻面浮字（base 2 行金/黄 + 额外 1 行 aqua「四面都换了边」= 3 行）")
        room_changed_check(ctx, "fork", "C4b：岔路翻面落格（25 格：gold→oxidized_copper、sea_lantern→glowstone，全查）")
        room_protect_check(ctx, "fork", "C4c：岔路翻面保护（4 触石 + 4 滑石未被翻动）")

        ok = enter_safe(ctx, "combat_a")
        time.sleep(0.3)
        ctx.reset_bot_cursor()
        ask(ctx, 2)
        rec = ctx.wait_until(lambda: cw(ctx, "combat_a") == 2, 4.0, interval=0.08)
        time.sleep(0.6)
        msgs = msgs_since(ctx)
        ctx.check(ok and rec and not msgs and fl(ctx, "combat_a") == 0 and cw(ctx, "combat_a") == 2 and v_show(ctx) == 0,
                  "D3a：满 2 间后进第三间（战斗房 A）说 2（影）——词记下（#cw2=2）、无消息、未翻面（额度挡）",
                  f"ok={ok} cw2={cw(ctx, 'combat_a')} msgs={msgs[:3]} fl2={fl(ctx, 'combat_a')} c_cnt={c_cnt(ctx)} v_show={v_show(ctx)}")

        tp_pad(ctx, "combat_a")
        time.sleep(3.4)
        st = (fl(ctx, "combat_a") == 0 and cw(ctx, "combat_a") == 2 and c_cnt(ctx) == 2 and flip_txt_n(ctx) == 5
              and confirm_hud(ctx, 2) and verb_hud(ctx, 1) and v_flag(ctx, "combat_a", "w") == 1 and v_show(ctx) == 1)
        ctx.check(st, "D3b：站上战斗房 A 滑石 3.4s（>50 tick）——额度满不翻：fl2=0 / 词保留（#cw2=2）/ c_cnt=2 / 浮字仍 5 / HUD 里侧 2/2 + 已触 1/5",
                  f"fl2={fl(ctx, 'combat_a')} cw2={cw(ctx, 'combat_a')} c_cnt={c_cnt(ctx)} flip_txt={flip_txt_n(ctx)} "
                  f"confirm_hud={confirm_hud(ctx, 2)} verb_hud={verb_hud(ctx, 1)} v2w={v_flag(ctx, 'combat_a', 'w')} v_show={v_show(ctx)}")

        end_run(ctx, 1, 1, ["entrance", "fork"])

        # ---------------------------------------------------------------------
        print("--- E2. 第 2 局：休整 改口 4→9 等→翻（归）→ 精英 说 1 等→翻（灯）", flush=True)
        # ---------------------------------------------------------------------
        begin_run(ctx, 2, ["entrance", "fork", "rest", "elite"])

        ok = b4.enter_room(ctx, "rest", timeout=4.0)
        ctx.reset_bot_cursor()
        ask(ctx, 4)
        r4 = ctx.wait_until(lambda: cw(ctx, "rest") == 4, 2.0, interval=0.06)
        ask(ctx, 9)
        r9 = ctx.wait_until(lambda: cw(ctx, "rest") == 9, 2.0, interval=0.06)
        okf = ctx.wait_until(lambda: fl(ctx, "rest") == 1 and c_cnt(ctx) == 1 and cw(ctx, "rest") == 0, 9.0, interval=0.1)
        time.sleep(0.5)
        st = (ok and r4 and r9 and okf and fl(ctx, "rest") == 1 and c_cnt(ctx) == 1 and cw(ctx, "rest") == 0
              and flip_txt_n(ctx) == 2 and confirm_hud(ctx, 1) and verb_hud(ctx, 1)
              and v_flag(ctx, "rest", "w") == 1 and v_show(ctx) == 1)
        ctx.check(st, "D4a：休整房（落点即滑石）——进房即说 4（火）再改口 9（归）；50 tick 时以最后一词「归」翻面：fl6=1 / c_cnt=1 / cw6=0 / 浮字 2 / HUD 里侧 1/2",
                  f"ok={ok} r4={r4} r9={r9} okf={okf} fl6={fl(ctx, 'rest')} c_cnt={c_cnt(ctx)} cw6={cw(ctx, 'rest')} "
                  f"flip_txt={flip_txt_n(ctx)} confirm_hud={confirm_hud(ctx, 1)} verb_hud={verb_hud(ctx, 1)} "
                  f"v6w={v_flag(ctx, 'rest', 'w')} v_show={v_show(ctx)}")

        room_text_check(ctx, "rest", 9, "C6a：休整房翻面浮字（以 9=归 成文，2 行：文本 / 颜色 / 坐标 / 条数 2）")
        room_changed_check(ctx, "rest", "C6b：休整房翻面落格（10 格：campfire→soul_campfire ×4、lantern→soul_lantern ×6，全查）")
        room_protect_check(ctx, "rest", "C6c：休整房翻面保护（4 触石 + 4 滑石未被翻动）")

        ok = b4.enter_room(ctx, "elite")
        time.sleep(0.3)
        ctx.reset_bot_cursor()
        ask(ctx, 1)
        rec = ctx.wait_until(lambda: cw(ctx, "elite") == 1, 4.0, interval=0.08)
        time.sleep(0.5)
        msgs = msgs_since(ctx)
        ctx.check(ok and rec and not msgs and cw(ctx, "elite") == 1 and fl(ctx, "elite") == 0,
                  "D4b：进精英房说 1（灯）——词记下（#cw5=1）、无消息、未翻面（还在等滑石）",
                  f"ok={ok} cw5={cw(ctx, 'elite')} msgs={msgs[:3]} fl5={fl(ctx, 'elite')}")

        tp_pad(ctx, "elite")
        okf = ctx.wait_until(lambda: fl(ctx, "elite") == 1 and c_cnt(ctx) == 2 and cw(ctx, "elite") == 0, 9.0, interval=0.1)
        time.sleep(0.5)
        st = (okf and fl(ctx, "elite") == 1 and c_cnt(ctx) == 2 and cw(ctx, "elite") == 0 and flip_txt_n(ctx) == 4
              and confirm_hud(ctx, 2) and verb_hud(ctx, 1) and v_flag(ctx, "elite", "w") == 1 and v_show(ctx) == 1)
        ctx.check(st, "D4c：站上精英房滑石 → 翻面（fl5=1 / c_cnt=2 / cw5=0 / 浮字 4 = 休整 2 + 精英 2 / HUD 里侧 2/2）",
                  f"fl5={fl(ctx, 'elite')} c_cnt={c_cnt(ctx)} cw5={cw(ctx, 'elite')} flip_txt={flip_txt_n(ctx)} "
                  f"confirm_hud={confirm_hud(ctx, 2)} verb_hud={verb_hud(ctx, 1)} v5w={v_flag(ctx, 'elite', 'w')} v_show={v_show(ctx)}")

        room_text_check(ctx, "elite", 1, "C5a：精英房翻面浮字（以 1=灯 成文，2 行：文本 / 颜色 / 坐标 / 条数 2）")
        room_changed_check(ctx, "elite", "C5b：精英房翻面落格（8 格 redstone_lamp[lit=true]→[lit=false]，全查）")
        room_protect_check(ctx, "elite", "C5c：精英房翻面保护（4 触石 + 4 滑石未被翻动）")

        end_run(ctx, 2, 2, ["rest", "elite"])

        # ---------------------------------------------------------------------
        print("--- E3. 第 3 局：战斗房 A 说 2 / B 说 5 → B 等翻 → 回 A 用保留词翻", flush=True)
        # ---------------------------------------------------------------------
        begin_run(ctx, 3, ["rest", "elite", "combat_a", "combat_b"])

        ok1 = enter_safe(ctx, "combat_a")
        time.sleep(0.3)
        ctx.reset_bot_cursor()
        ask(ctx, 2)
        r2 = ctx.wait_until(lambda: cw(ctx, "combat_a") == 2, 4.0, interval=0.08)
        time.sleep(0.5)
        msgs1 = msgs_since(ctx)
        ok2 = enter_safe(ctx, "combat_b")
        time.sleep(0.3)
        ctx.reset_bot_cursor()
        ask(ctx, 5)
        r5 = ctx.wait_until(lambda: cw(ctx, "combat_b") == 5, 4.0, interval=0.08)
        time.sleep(0.5)
        msgs2 = msgs_since(ctx)
        st = (ok1 and ok2 and r2 and r5 and not msgs1 and not msgs2
              and cw(ctx, "combat_a") == 2 and cw(ctx, "combat_b") == 5
              and fl(ctx, "combat_a") == 0 and fl(ctx, "combat_b") == 0 and c_cnt(ctx) == 0)
        ctx.check(st, "D5a：相邻两房各说一词（战斗房 A 2=影 → 战斗房 B 5=石）——各房 #cw 独立登记、互不覆盖、无消息",
                  f"cw2={cw(ctx, 'combat_a')} cw3={cw(ctx, 'combat_b')} msgs1={msgs1[:2]} msgs2={msgs2[:2]} "
                  f"fl2={fl(ctx, 'combat_a')} fl3={fl(ctx, 'combat_b')} c_cnt={c_cnt(ctx)}")

        tp_pad(ctx, "combat_b")
        okf = ctx.wait_until(lambda: fl(ctx, "combat_b") == 1 and c_cnt(ctx) == 1 and cw(ctx, "combat_b") == 0, 9.0, interval=0.1)
        time.sleep(0.5)
        st = (okf and fl(ctx, "combat_b") == 1 and c_cnt(ctx) == 1 and cw(ctx, "combat_b") == 0 and cw(ctx, "combat_a") == 2
              and flip_txt_n(ctx) == 2 and confirm_hud(ctx, 1) and verb_hud(ctx, 1) and v_show(ctx) == 1)
        ctx.check(st, "D5b：站上战斗房 B 滑石 → 只翻 B：fl3=1 / c_cnt=1 / cw3=0；战斗房 A 的词保留（#cw2=2）/ 浮字 2 / HUD 1/2",
                  f"fl3={fl(ctx, 'combat_b')} c_cnt={c_cnt(ctx)} cw3={cw(ctx, 'combat_b')} cw2={cw(ctx, 'combat_a')} "
                  f"fl2={fl(ctx, 'combat_a')} flip_txt={flip_txt_n(ctx)} confirm_hud={confirm_hud(ctx, 1)} verb_hud={verb_hud(ctx, 1)} v_show={v_show(ctx)}")

        room_text_check(ctx, "combat_b", 5, "C3a：战斗房 B 翻面浮字（以 5=石 成文，2 行：文本 / 颜色 / 坐标 / 条数 2）")
        room_changed_check(ctx, "combat_b", "C3b：战斗房 B 翻面落格（1127 格：黑石/磨制黑石/黑石砖/錾制黑石 → 深板岩四族，采样 24）", cap=24)
        room_protect_check(ctx, "combat_b", "C3c：战斗房 B 翻面保护（4 触石 + 4 滑石未被翻动）")

        ok = enter_safe(ctx, "combat_a")
        time.sleep(0.3)
        st0 = ok and cw(ctx, "combat_a") == 2 and fl(ctx, "combat_a") == 0
        tp_pad(ctx, "combat_a")
        okf = ctx.wait_until(lambda: fl(ctx, "combat_a") == 1 and c_cnt(ctx) == 2 and cw(ctx, "combat_a") == 0, 9.0, interval=0.1)
        time.sleep(0.5)
        st = (st0 and okf and fl(ctx, "combat_a") == 1 and c_cnt(ctx) == 2 and cw(ctx, "combat_a") == 0
              and cw(ctx, "combat_b") == 0 and flip_txt_n(ctx) == 4 and confirm_hud(ctx, 2)
              and verb_hud(ctx, 1) and v_show(ctx) == 1)
        ctx.check(st, "D5c：回战斗房 A（词仍在 #cw2=2）站滑石 → 用保留的词翻 A：fl2=1 / c_cnt=2 / cw2=0 / 浮字 4（B 2 + A 2）/ HUD 2/2",
                  f"ok={ok} st0={st0} fl2={fl(ctx, 'combat_a')} c_cnt={c_cnt(ctx)} cw2={cw(ctx, 'combat_a')} "
                  f"cw3={cw(ctx, 'combat_b')} flip_txt={flip_txt_n(ctx)} confirm_hud={confirm_hud(ctx, 2)} verb_hud={verb_hud(ctx, 1)} v_show={v_show(ctx)}")

        room_text_check(ctx, "combat_a", 2, "C2a：战斗房 A 翻面浮字（以 2=影 成文，2 行：文本 / 颜色 / 坐标 / 条数 2）")
        room_changed_check(ctx, "combat_a", "C2b：战斗房 A 翻面落格（16 格：shroomlight→sea_lantern ×8、lantern→soul_lantern ×8，全查）")
        room_protect_check(ctx, "combat_a", "C2c：战斗房 A 翻面保护（4 触石 + 4 滑石未被翻动）")

        end_run(ctx, 3, 3, ["combat_a", "combat_b"])

        # ---------------------------------------------------------------------
        print("--- E4. 第 4 局：事件房 说 7 等→翻（字）→ 商店（落点即滑石）即说 8 等→翻（风）", flush=True)
        # ---------------------------------------------------------------------
        begin_run(ctx, 4, ["combat_a", "combat_b", "event", "shop"])

        ok = b4.enter_room(ctx, "event")
        time.sleep(0.3)
        ctx.reset_bot_cursor()
        ask(ctx, 7)
        rec = ctx.wait_until(lambda: cw(ctx, "event") == 7, 4.0, interval=0.08)
        time.sleep(0.5)
        msgs = msgs_since(ctx)
        ctx.check(ok and rec and not msgs and cw(ctx, "event") == 7 and fl(ctx, "event") == 0,
                  "D6a：进事件房说 7（字）——词记下（#cw7=7）、无消息、未翻面",
                  f"ok={ok} cw7={cw(ctx, 'event')} msgs={msgs[:3]} fl7={fl(ctx, 'event')}")

        tp_pad(ctx, "event")
        okf = ctx.wait_until(lambda: fl(ctx, "event") == 1 and c_cnt(ctx) == 1 and cw(ctx, "event") == 0, 9.0, interval=0.1)
        time.sleep(0.5)
        st = (okf and fl(ctx, "event") == 1 and c_cnt(ctx) == 1 and cw(ctx, "event") == 0 and flip_txt_n(ctx) == 2
              and confirm_hud(ctx, 1) and verb_hud(ctx, 1) and v_flag(ctx, "event", "w") == 1 and v_show(ctx) == 1)
        ctx.check(st, "D6b：站上事件房滑石 → 翻面（fl7=1 / c_cnt=1 / cw7=0 / 浮字 2 / HUD 里侧 1/2）",
                  f"fl7={fl(ctx, 'event')} c_cnt={c_cnt(ctx)} cw7={cw(ctx, 'event')} flip_txt={flip_txt_n(ctx)} "
                  f"confirm_hud={confirm_hud(ctx, 1)} verb_hud={verb_hud(ctx, 1)} v7w={v_flag(ctx, 'event', 'w')} v_show={v_show(ctx)}")

        room_text_check(ctx, "event", 7, "C7a：事件房翻面浮字（以 7=字 成文，2 行：文本 / 颜色 / 坐标 / 条数 2）")
        room_changed_check(ctx, "event", "C7b：事件房翻面落格（49 格祭坛：deepslate_tiles→polished_blackstone、polished_deepslate→gilded_blackstone、chiseled_deepslate→chiseled_polished_blackstone，采样 24）", cap=24)
        room_protect_check(ctx, "event", "C7c：事件房翻面保护（4 触石 + 4 滑石未被翻动）")

        ok = b4.enter_room(ctx, "shop", timeout=4.0)
        ctx.reset_bot_cursor()
        ask(ctx, 8)
        r8 = ctx.wait_until(lambda: cw(ctx, "shop") == 8, 2.0, interval=0.06)
        okf = ctx.wait_until(lambda: fl(ctx, "shop") == 1 and c_cnt(ctx) == 2 and cw(ctx, "shop") == 0, 9.0, interval=0.1)
        time.sleep(0.5)
        st = (ok and r8 and okf and fl(ctx, "shop") == 1 and c_cnt(ctx) == 2 and cw(ctx, "shop") == 0
              and flip_txt_n(ctx) == 6 and confirm_hud(ctx, 2) and verb_hud(ctx, 1)
              and v_flag(ctx, "shop", "w") == 1 and v_show(ctx) == 1)
        ctx.check(st, "D6c：进商店（落点即滑石）——立即说 8（风），50 tick 前登记 → 翻面：fl8=1 / c_cnt=2 / cw8=0 / 浮字 6（事件 2 + 商店 4）/ HUD 2/2",
                  f"ok={ok} r8={r8} okf={okf} fl8={fl(ctx, 'shop')} c_cnt={c_cnt(ctx)} cw8={cw(ctx, 'shop')} "
                  f"flip_txt={flip_txt_n(ctx)} confirm_hud={confirm_hud(ctx, 2)} verb_hud={verb_hud(ctx, 1)} "
                  f"v8w={v_flag(ctx, 'shop', 'w')} v_show={v_show(ctx)}")

        room_text_check(ctx, "shop", 8, "C8a：商店翻面浮字（base 2 行金/黄 + 额外 2 行 aqua「货换了颜色」「价签没换」= 4 行）")
        room_changed_check(ctx, "shop", "C8b：商店翻面落格（2 格：红/白旗帜互换：red_banner→white_banner、white_banner→red_banner，全查）")
        room_protect_check(ctx, "shop", "C8c：商店翻面保护（4 触石 + 4 滑石未被翻动）")

        end_run(ctx, 4, 4, ["event", "shop"])

        # ---------------------------------------------------------------------
        print("--- E5. 第 5 局：王座房 说 9 等→翻（归）", flush=True)
        # ---------------------------------------------------------------------
        begin_run(ctx, 5, ["event", "shop", "boss"])

        ok = enter_safe(ctx, "boss")
        time.sleep(0.3)
        ctx.reset_bot_cursor()
        ask(ctx, 9)
        rec = ctx.wait_until(lambda: cw(ctx, "boss") == 9, 4.0, interval=0.08)
        time.sleep(0.5)
        msgs = msgs_since(ctx)
        ctx.check(ok and rec and not msgs and cw(ctx, "boss") == 9 and fl(ctx, "boss") == 0,
                  "D7a：进王座房说 9（归）——词记下（#cw9=9）、无消息、未翻面",
                  f"ok={ok} cw9={cw(ctx, 'boss')} msgs={msgs[:3]} fl9={fl(ctx, 'boss')}")

        tp_pad(ctx, "boss")
        okf = ctx.wait_until(lambda: fl(ctx, "boss") == 1 and c_cnt(ctx) == 1 and cw(ctx, "boss") == 0, 9.0, interval=0.1)
        time.sleep(0.5)
        st = (okf and fl(ctx, "boss") == 1 and c_cnt(ctx) == 1 and cw(ctx, "boss") == 0 and flip_txt_n(ctx) == 3
              and confirm_hud(ctx, 1) and verb_hud(ctx, 1) and v_flag(ctx, "boss", "w") == 1 and v_show(ctx) == 1)
        ctx.check(st, "D7b：站上王座房滑石 → 翻面（fl9=1 / c_cnt=1 / cw9=0 / 浮字 3 = base 2 + 额外 1 / HUD 里侧 1/2）",
                  f"fl9={fl(ctx, 'boss')} c_cnt={c_cnt(ctx)} cw9={cw(ctx, 'boss')} flip_txt={flip_txt_n(ctx)} "
                  f"confirm_hud={confirm_hud(ctx, 1)} verb_hud={verb_hud(ctx, 1)} v9w={v_flag(ctx, 'boss', 'w')} v_show={v_show(ctx)}")

        room_text_check(ctx, "boss", 9, "C9a：王座房翻面浮字（base 2 行金/黄 + 额外 1 行 aqua「王座背过身去」= 3 行）")
        room_changed_check(ctx, "boss", "C9b：王座房翻面落格（2 格：两面红幡→白幡，全查）")
        room_protect_check(ctx, "boss", "C9c：王座房翻面保护（4 触石 + 4 滑石未被翻动）")

        end_run(ctx, 5, 5, ["boss"])

        # ---------------------------------------------------------------------
        print("--- E6. 第 6 局：九房基线全部复原（不翻）→ abandon", flush=True)
        # ---------------------------------------------------------------------
        begin_run(ctx, 6, ROOM_NAMES)
        end_run(ctx, 6, 6, [])

        ctx.reset_bot_cursor()
        ask(ctx, 6)
        outside = ctx.wait_chat("不是说话的时候", 4.0)
        time.sleep(0.4)
        extra = msgs_since(ctx)
        ctx.check(bool(outside) and not extra and cw(ctx, "entrance") == 0 and fl(ctx, "entrance") == 0 and c_cnt(ctx) == 0,
                  "E11：六局结束后局外说词 6——仍只得到「不是说话的时候」，不记词、不翻面",
                  f"outside={'ok' if outside else 'timeout'} extra={extra[:3]} cw1={cw(ctx, 'entrance')} "
                  f"fl1={fl(ctx, 'entrance')} c_cnt={c_cnt(ctx)}")
        ctx.rcon("gamerule sendCommandFeedback true", kind="setup")

        # =====================================================================
        print("--- G. 日志与收尾", flush=True)
        # =====================================================================
        logs = [p for p in ctx.work_dir.glob("server-b5-*.log") if p.stat().st_mtime >= T_START]
        bad_hits: list[str] = []
        for lg in logs:
            txt = lg.read_text(encoding="utf-8", errors="replace")
            for m in FAIL_RE.finditer(txt):
                bad_hits.append(f"{lg.name}: {txt[max(0, m.start() - 40):m.start() + 120].replace(chr(10), ' ')}")
        ctx.check(not bad_hits, "G1：运行期服务端日志无加载/执行错误（Failed to execute / Unknown function 等；含 /reload）",
                  " | ".join(bad_hits[:4]))
        ctx.check(len(ctx.rcon_log) >= 600 and len(ctx.bot_events) >= 30,
                  "G2：证据体量（rcon ≥ 600 条、bot 事件 ≥ 30 条）",
                  f"rcon={len(ctx.rcon_log)} bot={len(ctx.bot_events)}")

        ctx.note("六局翻面编排：局1 入口 等→水 + 岔路 等→石（战斗房 A 说 2 等 3.4s 被额度挡）；"
                 "局2 休整 4→改口 9→归 + 精英 说 1 等→灯；局3 战斗房 A 说 2 / B 说 5 → B 等翻 → 回 A 用保留词翻；"
                 "局4 事件 说 7 等→字 + 商店 即说 8 等→风；局5 王座 说 9 等→归；局6 九房基线复原后 abandon，再局外说词。")
        ctx.note("说词后「无任何消息」成立的前提：`gamerule sendCommandFeedback false` 抑制 `/trigger` 自身的命令反馈；"
                 "tellraw 的 bad_word / outside / hint 不受影响。B0 在开局前、E11 在收局后各验证一次局外说词。")
        ctx.note("/reload 后 `#cw1=6`、phase=2、room=1、flip 浮字 0 保持不变（archive 不被 load 重置），且 `abyss:confirm/hint` "
                 "仍可调用并送出提示（证明包已重载完成）；reload 期间 55 interaction / 45 标签不变。")
        ctx.note("休整房/商店的 `room/enter` 落点正在滑石上（与入口/战斗房/岔路/王座不同）：D4a 进房后连发 4→9 两词，"
                 "在 50 tick 前以「归」翻面（改口语义）；D6c 进商店后立即说 8。若机器更慢导致 50 tick 先到，D4a/D6c 会失败而非误过。")
    finally:
        try:
            ctx.rcon("gamerule sendCommandFeedback true", kind="setup")
        except Exception:  # noqa: BLE001
            pass
        if ctx.server_proc is not None:
            try:
                ctx.stop_server("b5-clean")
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
        ("b5-e2e-rcon.jsonl", ctx.rcon_log),
        ("b5-e2e-bot.jsonl", [json.dumps(e, ensure_ascii=False) for e in ctx.bot_events] + ctx.bot_raw),
    ):
        try:
            (EVIDENCE_DIR / name).write_text("\n".join(rows) + "\n", encoding="utf-8")
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] 写 {name} 失败: {e}", flush=True)
    if ctx.server_log and ctx.server_log.is_file():
        try:
            shutil.copy2(ctx.server_log, EVIDENCE_DIR / "b5-e2e-server.log")
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] 拷贝服务端日志失败: {e}", flush=True)
    passed = sum(1 for _, ok, _ in ctx.results if ok)
    lines: list[str] = []
    lines.append("# B5/B6 确认与翻面实机 E2E 报告（e2e_b5.py）")
    lines.append("")
    lines.append(f"- 时间：{now()}（Asia/Shanghai）")
    lines.append("- 环境：探针服 `.tools/probe-server`（Fabric 1.20.1 + Carpet，1G 堆，端口 25567/RCON 25577）；"
                 f"玩家客户端 mineflayer（真实登录/发聊天命令；用户名 {USERNAME}）")
    lines.append("- 配置来源：`game.json` 的 `confirm` / `flip` 块（由 `confirm_ingame` / `flip_ingame` 校验并生成）；"
                 "本驱动读入 `validate_config` 结果核对词表、簇、分类、改动格数、浮字坐标")
    lines.append(f"- 结果：**{passed} PASS / {len(ctx.results) - passed} FAIL / {len(ctx.results)} 项**（exit={exit_code}）")
    lines.append("")
    lines.append("## 判据与结果")
    lines.append("")
    groups: dict[str, list[tuple[int, str, bool, str]]] = {}
    for i, (label, ok, detail) in enumerate(ctx.results, 1):
        m = re.match(r"([A-G])\d", str(label))
        g = m.group(1) if m else "其他"
        groups.setdefault(g, []).append((i, label, ok, detail))
    for g in sorted(groups, key=lambda x: (x == "其他", x)):
        lines.append(f"### {g} 组")
        lines.append("")
        lines.append("| # | 判据 | 结果 | 备注 |")
        lines.append("|---|---|---|---|")
        for i, label, ok, detail in groups[g]:
            d = (detail or "").replace("|", "\\|").replace("\n", " ")[:150]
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
    lines.append("- 真实玩家动作：`/trigger ab_start set 1` 开局、`/trigger ab_word set n` 说词由 mineflayer 客户端发聊天命令；"
                 "翻面浮字/额外浮字用 RCON `data get entity` 读 NBT（文本/颜色/`Pos` 坐标），方块用 `execute if block`，"
                 "分数用 `scoreboard players get`，实体用 `execute if entity` 计数。")
    lines.append("- RCON 仅用于：清场初始化与读取；`tp` 到滑石/门口站位（模拟站位，与步行到同一坐标等价；真实走门/步行不在本脚本）；"
                 "`room/enter/{n}` 模拟「走进某房」（与走门同一入口函数；真实战斗不触发、真实终局不走）；`finish/abandon` 模拟放弃终局；"
                 "`/reload` 测试 archive 持久；`confirm/hint` 调用验证包重载。本脚本不发送 RCON setblock 造翻面、不直接写翻面分数、"
                 "不直接调 `flip/*` / `confirm/go/*`。")
    lines.append("- **未验证**：① 真人肉眼观感（翻面浮字字号/朝向/可读性；铜绿、魂灯、深板岩、鎏金祭坛、白幡等里侧材质观感；"
                 "翻面音效听感）；② 真实走门/真实战斗/真实终局流程里完成整套「说词→滑石→翻面」（房间到达与终局由 RCON 模拟，"
                 "说词与翻面触发链路本身是真实的）；③ 多人并发（确认/翻面状态为全局单份，与 B2/B3/B4 同）；"
                 "④ 翻面在战斗/事件结算等其它模块中的耦合（如战斗房 A 翻面后战斗是否照常——本次仅验证翻面机制本身）。")
    lines.append("- 数据包证据：`tests/evidence/b5-e2e-rcon.jsonl`、`b5-e2e-bot.jsonl`、`b5-e2e-server.log`（本次服务端日志）。")
    lines.append("")
    if ctx.notes:
        lines.append("## 备注 / 观察")
        lines.append("")
        for n in ctx.notes:
            lines.append(f"- {n}")
        lines.append("")
    lines.append("## 清理")
    lines.append("")
    lines.append("- 探针服已 `stop` 并确认 25567/25577 释放；bot 进程退出；主树 pack 已重新部署；"
                 "`gamerule sendCommandFeedback` 已恢复 true。探针世界存档保留本次六局翻面的最终状态"
                 "（第 6 局开局已 world/setup 复原 + 第 6 局未翻，最终为原始态）。")
    lines.append("")
    (EVIDENCE_DIR / "b5-e2e-playthrough.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="B5/B6 确认与翻面实机 E2E（探针服 + mineflayer + RCON）")
    p.add_argument("--allow-other-java", action="store_true", help="允许其它 java.exe 进程存在（仅告警）")
    p.add_argument("--regression", default="", help="回归数字摘要（写进证据；如 e2e_b2=91 PASS / e2e_b3=106 PASS / …）")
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
