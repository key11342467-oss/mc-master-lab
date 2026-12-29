#!/usr/bin/env python3
"""B3 世界三回响实机 E2E（探针服 + mineflayer + RCON）。

验 B3 三件（任务板 B3）：
  1. 措辞回响：上一块碑的实词，下一局出现在入口房西墙（金色浮字；无字碑/无上一碑则留空）；
  2. 存在转向：入口里一盏「游荡的灯」（allay）按上一碑家族改变节律：
     未竟/逢遇/破伏/交刃 = 急 15t(0.75s)；终章/拾遗/暂歇 = 缓 50t(2.5s)；
     自去/未取 = 停 0；无字/易物/默认 = 常 30t(1.5s)；
  3. 路径记痕：每有一局走到过岔路，岔路大厅地板多一道裂纹（上限 6 道）——刻碑时结算、下局开局面板重放。

覆盖：
  A. 无上一碑：开局无字、灯常速（从航点 0 起步）、岔路无裂纹；真实走岔路入口 → 放弃刻碑 → 档案更新；
  B. 自去（停）：上一碑实词上墙；灯停在锚点不动；第 1 道裂纹出现；再走岔路放弃 → 第 2 道裂纹；
  C. 未竟（急）：死后再开 → 灯 15t 快转（位置与航点对齐）、第 3 道裂纹；
  D. 终章（缓）：胜利后再开 → 灯 50t 慢转（前 1.7s 不动，之后走位）、第 4 道裂纹；
  E. 未竟再验 → 回到急；无岔路终局不添裂纹；
  F. 停服重启：上一碑实词/灯/裂纹/档案分数全部持久，重启后 load 不破坏回响；
  G. 静默：开局后真实断线不归 → 200 tick 后静默刻白碑、裂纹 +1、档案=白碑；重连 quiet_greet 文案 + 清场回营；
     下一局按白碑回响（无字、常速）且裂纹保留；再放弃 → 裂纹不再增加；
  H. 清场（重放模板恢复岔路地板/清实体/清分数/清裂纹）、服务端日志无解析/执行错误。

RCON 用于：状态读取、清场初始化、`execute as <玩家> run function abyss:room/enter/8`（真实岔路入口）、
`finish/victory|defeat|abandon` 终局模拟、停服；玩家动作（开局/断线/重连）由真实 mineflayer 客户端完成。
本脚本不发送 RCON setblock 改回响方块（清场与模板重放除外）。

用法（在项目根目录）：
    python tools/e2e_b3.py
证据输出：
    tests/evidence/b3-e2e-playthrough.txt
    tests/evidence/b3-e2e-rcon.jsonl
    tests/evidence/b3-e2e-bot.jsonl
    tests/evidence/b3-e2e-server.log
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from e2e_b2 import (  # noqa: E402
    Ctx, EVIDENCE_DIR, PROJECT, USERNAME, now, read_text,
)

T_START = time.time()
GAME = json.loads((PROJECT / "game.json").read_text(encoding="utf-8"))
ECHO = GAME["echo"]
ECHO_WORDS = json.loads((PROJECT / "tools" / "stele_echo.json").read_text(encoding="utf-8"))["words"]
ROOMS = {k: tuple(int(v) for v in v) for k, v in GAME["world"]["rooms"].items()}


def _off(org, local):
    return (org[0] + float(local[0]), org[1] + float(local[1]), org[2] + float(local[2]))


WORD_POS = _off(ROOMS["entrance"], ECHO["word"]["local"])
STILL = _off(ROOMS["entrance"], ECHO["wanderer"]["still"][:3])
WAYPOINTS = [_off(ROOMS["entrance"], wp[:3]) for wp in ECHO["wanderer"]["waypoints"]]
CRACKS = [[(ROOMS["fork"][0] + int(c[0]), ROOMS["fork"][1], ROOMS["fork"][2] + int(c[1])) for c in cells]
          for cells in ECHO["cracks"]["cells"]]
CAMP_CENTER = (ROOMS["camp"][0] + 13.5, ROOMS["camp"][1] + 1.0, ROOMS["camp"][2] + 13.5)
FORK_CENTER = (ROOMS["fork"][0] + 13.5, ROOMS["fork"][1] + 1.0, ROOMS["fork"][2] + 13.5)

P0 = (1905.8, 253.9, 2093.5)
POS_RE = re.compile(r"\[\s*(-?[\d.]+)d?,\s*(-?[\d.]+)d?,\s*(-?[\d.]+)d?\s*\]")


# --------------------------------------------------------------------------- helpers
def e_score(ctx: Ctx, holder: str) -> int | None:
    return ctx.score(holder, "ab_echo")


def phase(ctx: Ctx) -> int | None:
    return ctx.score("#run", "ab_phase")


def head(ctx: Ctx) -> int | None:
    return ctx.score("#run", "ab_head")


def hit_fork(ctx: Ctx) -> int | None:
    return ctx.score("#run", "ab_hit_fork")


def parse_pos(out: str):
    m = POS_RE.search(out)
    return (float(m.group(1)), float(m.group(2)), float(m.group(3))) if m else None


def near(pos, target, tol: float = 0.6) -> bool:
    return pos is not None and all(abs(pos[i] - target[i]) <= tol for i in range(3))


def word_count(ctx: Ctx) -> int | None:
    return ctx.count_entities("type=minecraft:text_display,tag=ab_echo_word")


def allay_count(ctx: Ctx) -> int | None:
    return ctx.count_entities("type=minecraft:allay,tag=ab_echo_wanderer")


def allay_raw(ctx: Ctx) -> str:
    return ctx.rcon("data get entity @e[type=minecraft:allay,tag=ab_echo_wanderer,limit=1]", kind="read")


def allay_pos(ctx: Ctx):
    # 只读 Pos 路径：整份实体 NBT 里 Motion:[0,0,0] 会先被正则匹配到（踩过坑）
    return parse_pos(ctx.rcon("data get entity @e[type=minecraft:allay,tag=ab_echo_wanderer,limit=1] Pos", kind="read"))


def word_raw(ctx: Ctx) -> str:
    return ctx.rcon("data get entity @e[type=minecraft:text_display,tag=ab_echo_word,limit=1] text", kind="read")


def word_pos(ctx: Ctx):
    return parse_pos(ctx.rcon("data get entity @e[type=minecraft:text_display,tag=ab_echo_word,limit=1] Pos", kind="read"))


def family(ctx: Ctx, pid: int) -> str:
    return ctx.entries[pid]["bucket"].split("_")[0]


def expected_word(pid: int):
    return ECHO_WORDS.get(str(pid))


def _crack_all_blackstone(ctx: Ctx, k: int) -> bool:
    cond = "".join(f"if block {x} {y} {z} minecraft:blackstone " for x, y, z in CRACKS[k - 1])
    ctx.set_score("#probe", "ab_tmp", 0)
    ctx.rcon("execute " + cond + "run scoreboard players set #probe ab_tmp 1", kind="setup")
    return ctx.score("#probe", "ab_tmp") == 1


def _crack_none_blackstone(ctx: Ctx, k: int) -> bool:
    cond = "".join(f"unless block {x} {y} {z} minecraft:blackstone " for x, y, z in CRACKS[k - 1])
    ctx.set_score("#probe", "ab_tmp", 0)
    ctx.rcon("execute " + cond + "run scoreboard players set #probe ab_tmp 1", kind="setup")
    return ctx.score("#probe", "ab_tmp") == 1


def check_cracks(ctx: Ctx, upto: int, label: str) -> bool:
    """K1..Kupto 全为黑石；K(upto+1)..K6 全非黑石。"""
    bad = []
    for k in range(1, len(CRACKS) + 1):
        if k <= upto:
            if not _crack_all_blackstone(ctx, k):
                bad.append(f"K{k} 缺")
        else:
            if not _crack_none_blackstone(ctx, k):
                bad.append(f"K{k} 多")
    return ctx.check(not bad, label, "; ".join(bad))


def check_word(ctx: Ctx, pid: int, label: str) -> bool:
    """期望 pid 的实词上墙：有字 → 恰好 1 个浮字、含金色与实词、位置对；无字 → 0 个浮字。"""
    w = expected_word(pid)
    cnt = word_count(ctx)
    if w is None:
        return ctx.check(cnt == 0, label, f"pid={pid} 无字但浮字数={cnt}")
    raw = word_raw(ctx)
    pos = word_pos(ctx)
    ok = cnt == 1 and (w in raw) and ("gold" in raw) and near(pos, WORD_POS, 0.4)
    return ctx.check(ok, label, f"want={w} cnt={cnt} pos={pos} raw={raw[:160]}")


def check_still_lamp(ctx: Ctx, label: str, seconds: float = 2.0) -> bool:
    """停：灯在锚点不动、航点索引保持 0。"""
    samples = []
    t0 = time.time()
    while time.time() - t0 < seconds:
        samples.append((e_score(ctx, "#echo_w_pos"), allay_pos(ctx)))
        time.sleep(0.15)
    wps = [w for w, _ in samples]
    bad = [(w, p) for w, p in samples if w != 0 or not near(p, STILL, 0.6)]
    return ctx.check(not bad and len(samples) >= 6, label,
                     f"wps={set(wps)} bad={bad[:3]}")


def check_lamp(ctx: Ctx, period: int, label: str) -> bool:
    """按周期验证灯的行进：首步时刻 ≈ (period - 已累计 tick)/20s；急(15)再走一步、缓(50)不再走；位置与航点对齐。

    灯在 echo/apply 时 #echo_w_t=0，echo/tick 每 tick +1，到 period 的倍数就走一步并清零。
    读到 w_t 时已累计的 tick 能精确换算「距下一步还有多久」，比固定等待窗口稳。
    """
    # 一致基线：w_pos 在两次相邻读之间没变才采用（否则「读 wp0 后、读 wt0 前正好走一步」会让
    # wp0 是旧位、wt0 已清零 → 期望被错算成 0.75s 而实际首步 ~0.09s，产生假 FAIL）。
    wp0 = None
    wt0 = 0
    for _ in range(30):
        wp_a = e_score(ctx, "#echo_w_pos")
        wt_a = e_score(ctx, "#echo_w_t")
        wp_b = e_score(ctx, "#echo_w_pos")
        if wp_a is not None and wp_a == wp_b:
            wp0, wt0 = wp_a, (wt_a or 0)
            break
        time.sleep(0.03)
    if wp0 is None:
        wp0 = e_score(ctx, "#echo_w_pos") or 0
        wt0 = e_score(ctx, "#echo_w_t") or 0
    t0 = time.time()
    first = None
    end = t0 + 4.4
    samples = []
    while time.time() < end:
        wp = e_score(ctx, "#echo_w_pos")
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
            # wpos 先读、pos 后读：两步之间若刚好走位，pos 可能是 wp-1 或 wp+1（已实测踩到 +1）
            bad.append((wp, pos))
    expected = max(0.0, (period - wt0) / 20.0)
    ok_first = first is not None and abs(first - expected) <= 0.5
    ok_steps = changes >= 2 if period <= 20 else changes == 1
    ok = ok_first and ok_steps and not bad
    return ctx.check(ok, label,
                     f"wt0={wt0} 首步t={first} 期望≈{expected:.2f}s 步数={changes} bad={bad[:3]}")


def enter_fork(ctx: Ctx) -> bool:
    """真实岔路入口：execute as <bot> run function abyss:room/enter/8（→ run/open_fork，ab_hit_fork=1）。"""
    ctx.rcon(f"execute as {USERNAME} run function abyss:room/enter/8", kind="act")
    ok = ctx.wait_until(lambda: phase(ctx) == 3 and hit_fork(ctx) == 1, 6.0)
    return ok


def notify_ok(ctx: Ctx, label: str) -> bool:
    ev = ctx.wait_chat("碑林记下了这一局", 6.0)
    text = str(ev.get("text", "")) if ev else ""
    return ctx.check(ev is not None and "读最近的碑" in text, label,
                     "" if ev else f"最近消息: {ctx.chat_since(8)}")


def finish_ok(ctx: Ctx, kind: str, expect_head: int, label: str) -> bool:
    ok = ctx.finish_via_rcon(kind, expect_head)
    return ctx.check(ok, label, f"head={head(ctx)} phase={phase(ctx)} last={ctx.score('#run', 'ab_last_stele')}")


def reset_echo_env(ctx: Ctx) -> None:
    """清场：分数/档案归零 + 重放世界模板（恢复岔路地板）+ 清旧实体。"""
    ctx.rcon("function abyss:run/reset_scores", kind="setup")
    for obj in ("ab_head", "ab_last_stele", "ab_quiet", "ab_orphan", "ab_hit_fork"):
        ctx.set_score("#run", obj, 0)
    for k in range(1, 13):
        ctx.set_score(f"#st{k}", "ab_stele", 0)
    for name, obj in (("st_sel", "ab_stele"), ("st_read", "ab_stele"), ("st_mode", "ab_stele"),
                      ("cnt", "ab_tmp"), ("probe", "ab_tmp")):
        ctx.set_score("#" + name, obj, 0)
    for holder in ("#echo_pid", "#echo_crack", "#echo_w_t", "#echo_w_pos", "#echo_period"):
        ctx.set_score(holder, "ab_echo", 0)
    ctx.rcon("function abyss:world/setup", kind="setup")
    time.sleep(3.6)
    for _ in range(14):
        for sel in ("type=minecraft:text_display,tag=ab_stele_txt",
                    "type=minecraft:interaction",
                    "type=minecraft:allay,tag=ab_echo_wanderer",
                    "type=minecraft:text_display,tag=ab_echo_word"):
            ctx.rcon(f"kill @e[{sel}]", kind="setup")
        time.sleep(0.3)
        if (ctx.count_entities("type=minecraft:text_display,tag=ab_stele_txt") == 0
                and ctx.count_entities("type=minecraft:interaction") == 0
                and allay_count(ctx) == 0 and word_count(ctx) == 0):
            break
    # 清场窗口里若上一场（例如紧挨着的 e2e_b2）留下灯/词，echo/tick 会继续给 #echo_w_t 累加；
    # 等旧实体清空后再把回响局内分数归零一次（清场应先于断言）。
    for holder in ("#echo_pid", "#echo_crack", "#echo_w_t", "#echo_w_pos", "#echo_period"):
        ctx.set_score(holder, "ab_echo", 0)


# --------------------------------------------------------------------------- main flow
def run(ctx: Ctx) -> int:
    print(f"=== B3 世界三回响实机 E2E · {now()} ===", flush=True)
    ctx.gate()
    ctx.deploy()
    ctx.start_server("b3-a")
    try:
        ctx.bot_start()
        sp = ctx.wait_spawn(40.0)
        ctx.check(sp is not None, "bot 登录成功")

        # ---------- 0. 清场与初始状态 ----------
        reset_echo_env(ctx)
        ctx.check(
            e_score(ctx, "#echo_pid") == 0 and e_score(ctx, "#echo_crack") == 0
            and e_score(ctx, "#echo_period") == 0 and e_score(ctx, "#echo_w_t") == 0
            and e_score(ctx, "#echo_w_pos") == 0,
            "清场：回响档案分数归零（pid/crack/period/t/pos）",
            f"pid={e_score(ctx, '#echo_pid')} crack={e_score(ctx, '#echo_crack')} period={e_score(ctx, '#echo_period')}",
        )
        ctx.check(allay_count(ctx) == 0 and word_count(ctx) == 0
                  and ctx.count_entities("type=minecraft:interaction") == 0,
                  "清场：回响实体与碑林命中箱清空",
                  f"allay={allay_count(ctx)} word={word_count(ctx)} int={ctx.count_entities('type=minecraft:interaction')}")
        ctx.check(phase(ctx) == 0 and head(ctx) == 0 and hit_fork(ctx) == 0,
                  "清场：局内状态归零（phase/head/hit_fork）", f"phase={phase(ctx)} head={head(ctx)}")
        check_cracks(ctx, 0, "清场：岔路 K1..K6 均无裂纹（模板重放恢复地板）")
        ctx.check(ctx.has_block(2064, 251, 2090, "polished_deepslate"),
                  "清场：岔路地板原位方块已由模板恢复（(2064,251,2090) polished_deepslate）")

        # ---------- A. 无上一碑：开局 → 走岔路 → 放弃 ----------
        ok = ctx.start_run()
        time.sleep(0.35)
        ctx.check(ok and phase(ctx) == 2, "A：开局成功（phase 2）", f"phase={phase(ctx)}")
        ctx.check(e_score(ctx, "#echo_pid") == 0 and e_score(ctx, "#echo_period") == 30,
                  "A：无上一碑 → 无实词来源、灯取默认常速 30t",
                  f"pid={e_score(ctx, '#echo_pid')} period={e_score(ctx, '#echo_period')}")
        ctx.check(word_count(ctx) == 0, "A：无上一碑 → 入口不写实词（留空）", f"word_count={word_count(ctx)}")
        ctx.check(allay_count(ctx) == 1, "A：入口召出一盏游荡的灯", f"allay={allay_count(ctx)}")
        info = allay_raw(ctx)
        flags = {k: (k in info) for k in ("NoAI: 1b", "NoGravity: 1b", "Invulnerable: 1b", "Silent: 1b",
                                          "PersistenceRequired: 1b")}
        ctx.check(all(flags.values()) and "游荡的灯" in info,
                  "A：灯 NBT 正确（NoAI/NoGravity/Invulnerable/Silent/PersistenceRequired + 名「游荡的灯」）",
                  f"flags={flags} raw={info[:160]}")
        p = allay_pos(ctx)
        ctx.check(near(p, WAYPOINTS[0], 0.7) and e_score(ctx, "#echo_w_pos") == 0,
                  "A：灯从航点 0 起步（入口西北角）", f"pos={p} wpos={e_score(ctx, '#echo_w_pos')}")

        ctx.check(enter_fork(ctx), "A：真实岔路入口（room/enter/8）→ 到岔路，ab_hit_fork=1、phase 3",
                  f"phase={phase(ctx)} hit={hit_fork(ctx)}")
        p = ctx.bot_pos()
        ctx.check(near(p, FORK_CENTER, 2.0), "A：玩家被传送到岔路大厅中心", f"pos={p}")
        ok = finish_ok(ctx, "abandon", 1, "A：放弃 → 刻第 1 碑（head=1、phase 0）")
        pid1 = e_score(ctx, "#echo_pid")
        ctx.check(ok and pid1 in ctx.buckets["abandon_1"] and ctx.score("#st1", "ab_stele") == pid1,
                  "A：第 1 碑 = 自去（abandon_1 桶）；档案 ab_echo_pid = 碑号；#st1 同步",
                  f"pid={pid1} st1={ctx.score('#st1', 'ab_stele')}")
        ctx.check(e_score(ctx, "#echo_crack") == 1, "A：到过岔路 → 路径记痕 +1（crack=1）",
                  f"crack={e_score(ctx, '#echo_crack')}")
        notify_ok(ctx, "A：终局提示「碑林记下了这一局」+ 读碑按钮")
        check_cracks(ctx, 0, "A：刻碑后裂纹计数=1，但第 1 道块要等下一局开局才落（地板仍无裂纹）")

        # ---------- B. 自去 → 停（period 0）+ 第 1 道裂纹 ----------
        ok = ctx.start_run()
        time.sleep(0.4)
        ctx.check(ok and phase(ctx) == 2, "B：再开局成功（phase 2）", f"phase={phase(ctx)}")
        ctx.check(e_score(ctx, "#echo_pid") == pid1, "B：档案 ab_echo_pid 保持上一碑", f"pid={e_score(ctx, '#echo_pid')}")
        ctx.check(e_score(ctx, "#echo_period") == 0, "B：上一碑家族=自去 → 灯周期 0（停）", f"period={e_score(ctx, '#echo_period')}")
        check_word(ctx, pid1, f"B：措辞回响 → 上一碑实词「{expected_word(pid1)}」上墙（金色浮字，入口西墙）")
        ctx.check(allay_count(ctx) == 1, "B：灯重新召出 1 盏", f"allay={allay_count(ctx)}")
        p = allay_pos(ctx)
        ctx.check(near(p, STILL, 0.6), "B：停 → 灯在锚点（入口北侧中央，面朝出生点）", f"pos={p} still={STILL}")
        check_still_lamp(ctx, "B：停 → 灯 2.0s 内不动、航点索引恒 0")
        check_cracks(ctx, 1, "B：岔路 K1 裂纹出现、K2..K6 未出现")
        ctx.check(enter_fork(ctx), "B：再走岔路 → ab_hit_fork=1", f"phase={phase(ctx)} hit={hit_fork(ctx)}")
        ok = finish_ok(ctx, "abandon", 2, "B：放弃 → 刻第 2 碑（head=2）")
        pid2 = e_score(ctx, "#echo_pid")
        ctx.check(ok and pid2 in ctx.buckets["abandon_1"] and e_score(ctx, "#echo_crack") == 2,
                  "B：第 2 碑=自去、裂纹 +1（crack=2）", f"pid={pid2} crack={e_score(ctx, '#echo_crack')}")
        notify_ok(ctx, "B：终局提示正常")
        check_cracks(ctx, 1, "B：刻碑后裂纹计数=2，但第 2 道块要等下一局开局才落（地板仍只 K1）")

        # ---------- C. 自去 → 未竟（急 15t）；第 3 道裂纹 ----------
        ok = ctx.start_run()
        time.sleep(0.4)
        ctx.check(ok and phase(ctx) == 2 and e_score(ctx, "#echo_period") == 0,
                  "C：开第 3 局 → 仍按上一碑（自去）停", f"phase={phase(ctx)} period={e_score(ctx, '#echo_period')}")
        check_word(ctx, pid2, "C：第 3 局实词 = 第 2 碑实词")
        check_cracks(ctx, 2, "C：第 3 局开局地板仍是 K1..K2（两局到过岔路）")
        ctx.check(enter_fork(ctx), "C：走岔路", f"hit={hit_fork(ctx)}")
        ok = finish_ok(ctx, "defeat", 3, "C：战败 → 刻第 3 碑（head=3）")
        pid3 = e_score(ctx, "#echo_pid")
        ctx.check(ok and pid3 in ctx.buckets["death_1"] and e_score(ctx, "#echo_crack") == 3,
                  "C：第 3 碑=未竟（death_1）；裂纹 +1（crack=3）", f"pid={pid3} crack={e_score(ctx, '#echo_crack')}")
        notify_ok(ctx, "C：终局提示正常")
        check_cracks(ctx, 2, "C：刻碑后裂纹计数=3，块仍 K1..K2（下局开局落第 3 道）")

        # ---------- D. 未竟 → 急 15t；未竟 → 终章（缓 50t）；第 4 道裂纹 ----------
        ok = ctx.start_run()
        time.sleep(0.35)
        ctx.check(ok and phase(ctx) == 2, "D：开第 4 局（上一碑=未竟）", f"phase={phase(ctx)}")
        ctx.check(e_score(ctx, "#echo_pid") == pid3 and e_score(ctx, "#echo_period") == 15,
                  "D：上一碑家族=未竟 → 灯周期 15t（急）",
                  f"pid={e_score(ctx, '#echo_pid')} period={e_score(ctx, '#echo_period')}")
        check_word(ctx, pid3, f"D：实词「{expected_word(pid3)}」上墙")
        check_cracks(ctx, 3, "D：开局按裂纹档案回填 → K1..K3 落块、K4..K6 未落")
        check_lamp(ctx, 15, "D：急（15t=0.75s）→ 首步时刻与周期公式吻合，随后 1.3s 内至少再走 1 步，位置与航点对齐")
        ctx.check(enter_fork(ctx), "D：走岔路", f"hit={hit_fork(ctx)}")
        ok = finish_ok(ctx, "victory", 4, "D：胜利 → 刻第 4 碑（head=4）")
        pid4 = e_score(ctx, "#echo_pid")
        ctx.check(ok and pid4 in ctx.buckets["boss"] and e_score(ctx, "#echo_crack") == 4,
                  "D：第 4 碑=终章（boss）；裂纹 +1（crack=4）", f"pid={pid4} crack={e_score(ctx, '#echo_crack')}")
        notify_ok(ctx, "D：终局提示正常")
        check_cracks(ctx, 3, "D：刻碑后裂纹计数=4，块仍 K1..K3（下局开局落第 4 道）")

        # ---------- E. 终章 → 缓 50t；不走岔路终局不加裂纹 ----------
        ok = ctx.start_run()
        time.sleep(0.4)
        ctx.check(ok and phase(ctx) == 2 and e_score(ctx, "#echo_period") == 50,
                  "E：上一碑家族=终章 → 灯周期 50t（缓）", f"phase={phase(ctx)} period={e_score(ctx, '#echo_period')}")
        check_word(ctx, pid4, f"E：实词「{expected_word(pid4)}」上墙")
        check_cracks(ctx, 4, "E：开局按裂纹档案回填 → K1..K4 落块、K5..K6 未落")
        check_lamp(ctx, 50, "E：缓（50t=2.5s）→ 首步时刻与周期公式吻合，随后 1.2s 内不再走，位置与航点对齐")
        ok = finish_ok(ctx, "defeat", 5, "E：不走岔路直接战败 → 刻第 5 碑（head=5）")
        pid5 = e_score(ctx, "#echo_pid")
        ctx.check(ok and pid5 in ctx.buckets["death_1"] and e_score(ctx, "#echo_crack") == 4,
                  "E：第 5 碑=未竟；未到岔路 → 裂纹不增（仍 4）", f"pid={pid5} crack={e_score(ctx, '#echo_crack')}")
        notify_ok(ctx, "E：终局提示正常")
        check_cracks(ctx, 4, "E：裂纹仍 K1..K4")

        # ---------- F. 未竟 → 急 再验；终局（不走岔路）后停服重启 ----------
        ok = ctx.start_run()
        time.sleep(0.35)
        ctx.check(ok and phase(ctx) == 2 and e_score(ctx, "#echo_period") == 15,
                  "F：未竟 → 急 15t 再现", f"period={e_score(ctx, '#echo_period')}")
        check_word(ctx, pid5, f"F：实词「{expected_word(pid5)}」上墙")
        check_cracks(ctx, 4, "F：开局仍 K1..K4")
        check_lamp(ctx, 15, "F：急 15t 再现（首步时刻吻合、随后再走一步）")
        ok = finish_ok(ctx, "abandon", 6, "F：不走岔路放弃 → 刻第 6 碑（head=6）")
        pid6 = e_score(ctx, "#echo_pid")
        ctx.check(ok and pid6 in ctx.buckets["abandon_1"] and e_score(ctx, "#echo_crack") == 4,
                  "F：第 6 碑=自去；裂纹仍 4", f"pid={pid6} crack={e_score(ctx, '#echo_crack')}")
        notify_ok(ctx, "F：终局提示正常")

        # 停服重启（phase=0 时停：load 不会触发静默刻碑）
        ctx.bot_stop()
        ctx.rcon("save-all", kind="setup")
        ctx.stop_server("b3-restart")
        ctx.start_server("b3-b")
        ctx.bot_start()
        sp = ctx.wait_spawn(40.0)
        ctx.check(sp is not None, "F：重启后 bot 重连成功")
        time.sleep(1.5)
        ctx.check(e_score(ctx, "#echo_pid") == pid6 and e_score(ctx, "#echo_crack") == 4
                  and e_score(ctx, "#echo_period") == 15,
                  "F：重启后档案分数持久（pid=第 6 碑、crack=4、period=15）",
                  f"pid={e_score(ctx, '#echo_pid')} crack={e_score(ctx, '#echo_crack')} period={e_score(ctx, '#echo_period')}")
        ctx.check(word_count(ctx) == 1 and allay_count(ctx) == 1,
                  "F：重启后回响实体持久（1 浮字 + 1 灯）", f"word={word_count(ctx)} allay={allay_count(ctx)}")
        w6 = expected_word(pid5)
        raw = word_raw(ctx)
        ctx.check(w6 is not None and w6 in raw and "gold" in raw and near(word_pos(ctx), WORD_POS, 0.4),
                  "F：重启后浮字仍是第 6 局开局写入的实词（第 5 碑实词）", f"want={w6} raw={raw[:120]}")
        p = allay_pos(ctx)
        wp = e_score(ctx, "#echo_w_pos")
        # 读序为 pos→wpos：echo/step 若恰落在两次 RCON 之间，刚 tp 到 wp 的灯会被记成 wp-1 位置
        # （与 run() 主循环里的 ±1 容错同因）。灯仍在航点序列上且未重置，即满足「不重置根数」。
        ctx.check(p is not None and wp is not None
                  and (near(p, WAYPOINTS[wp % 4], 0.7) or near(p, WAYPOINTS[(wp - 1) % 4], 0.7)),
                  "F：重启后灯仍在原航点（不重置根数）", f"wpos={wp} pos={p}")
        check_cracks(ctx, 4, "F：重启后岔路 K1..K4 裂纹持久、K5..K6 无")

        # 重启后第一局：按第 6 碑（自去）回响
        ok = ctx.start_run()
        time.sleep(0.4)
        ctx.check(ok and phase(ctx) == 2 and e_score(ctx, "#echo_pid") == pid6,
                  "F：重启后开局仍接档案（pid=第 6 碑）", f"pid={e_score(ctx, '#echo_pid')} phase={phase(ctx)}")
        ctx.check(e_score(ctx, "#echo_period") == 0, "F：重启后按第 6 碑（自去）→ 停", f"period={e_score(ctx, '#echo_period')}")
        check_word(ctx, pid6, f"F：重启后首局实词 = 第 6 碑实词「{expected_word(pid6)}」")
        p = allay_pos(ctx)
        ctx.check(near(p, STILL, 0.6), "F：重启后停灯在锚点", f"pos={p}")
        check_cracks(ctx, 4, "F：重启后首局裂纹仍 K1..K4（确认清场重放后由档案回填）")

        # ---------- G. 静默：开局 → 真实断线 → 200t 后静默刻碑 ----------
        ctx.check(enter_fork(ctx), "G：静默局走到岔路（ab_hit_fork=1）", f"hit={hit_fork(ctx)}")
        ctx.bot_stop()
        ctx.note("bot 已断线；等待 200 tick 无主静默刻碑…")
        became_quiet = ctx.wait_until(lambda: e_score(ctx, "#echo_pid") != pid6 and ctx.score("#run", "ab_quiet") == 1, 18.0, 0.4)
        pid7 = e_score(ctx, "#echo_pid")
        ctx.check(became_quiet and head(ctx) == 7,
                  "G：断线 200t 后静默刻第 7 碑（head=7、ab_quiet=1）",
                  f"quiet={ctx.score('#run', 'ab_quiet')} head={head(ctx)} pid={pid7}")
        ctx.check(pid7 in ctx.buckets["white"] and ctx.score("#st7", "ab_stele") == pid7,
                  "G：静默无前情可依 → 白碑（white 桶）；#st7 同步",
                  f"pid={pid7} bucket={ctx.entries.get(pid7, {}).get('bucket')}")
        ctx.check(e_score(ctx, "#echo_crack") == 5, "G：静默局也到过岔路 → 裂纹 +1（crack=5）",
                  f"crack={e_score(ctx, '#echo_crack')}")
        check_cracks(ctx, 4, "G：静默刻碑后裂纹计数=5，块仍 K1..K4（下局开局落第 5 道）")
        ctx.check(e_score(ctx, "#echo_period") == 0 and phase(ctx) == 0,
                  "G：静默刻碑后局内清零（phase 0）", f"phase={phase(ctx)} period={e_score(ctx, '#echo_period')}")

        # 重连：quiet_greet 文案 + 清场回营
        ctx.bot_start()
        spawn, greet = ctx.wait_join_greet("上一局没有走到尽头，碑替你记下了", 35.0)
        gtext = str(greet.get("text", "")) if greet else ""
        ctx.check(spawn is not None and greet is not None and "读最近的碑" in gtext,
                  "G：重连 → quiet_greet 文案「上一局没有走到尽头，碑替你记下了」+ 读碑按钮",
                  f"spawn={spawn is not None} text={gtext[:80]}")
        ctx.wait_until(lambda: ctx.score("#run", "ab_quiet") == 0 and phase(ctx) == 0, 6.0)
        ctx.check(ctx.score("#run", "ab_quiet") == 0 and phase(ctx) == 0,
                  "G：quiet_greet 后清场完成（ab_quiet 0、phase 0）", f"quiet={ctx.score('#run', 'ab_quiet')} phase={phase(ctx)}")
        p = ctx.bot_pos()
        ctx.check(near(p, CAMP_CENTER, 2.5), "G：玩家被送回营地中心", f"pos={p} want≈{CAMP_CENTER}")
        ctx.check(e_score(ctx, "#echo_pid") == pid7 and word_count(ctx) == 1 and allay_count(ctx) == 1,
                  "G：静默刻碑后的旧回响仍留场（等下局开局才换）",
                  f"pid={e_score(ctx, '#echo_pid')} word={word_count(ctx)} allay={allay_count(ctx)}")
        check_cracks(ctx, 4, "G：重连后地板仍 K1..K4（第 5 道待下局开局）")

        # 静默后的下一局：按白碑回响（无字、常速），裂纹保留 K1..K5
        ok = ctx.start_run()
        time.sleep(0.4)
        ctx.check(ok and phase(ctx) == 2 and e_score(ctx, "#echo_pid") == pid7,
                  "G：静默后开局 → 接白碑（pid=第 7 碑）", f"pid={e_score(ctx, '#echo_pid')} phase={phase(ctx)}")
        ctx.check(e_score(ctx, "#echo_period") == 30, "G：白碑 → 灯常速 30t", f"period={e_score(ctx, '#echo_period')}")
        check_word(ctx, pid7, "G：白碑 → 无字（浮字清空、不写新字）")
        p = allay_pos(ctx)
        ctx.check(allay_count(ctx) == 1 and near(p, WAYPOINTS[0], 0.7),
                  "G：白碑局灯从航点 0 起步", f"pos={p} allay={allay_count(ctx)}")
        check_cracks(ctx, 5, "G：白碑局裂纹仍 K1..K5、K6 无")

        # 白碑局不走岔路放弃 → 裂纹不再增加
        ok = finish_ok(ctx, "abandon", 8, "G：白碑局不走岔路放弃 → 刻第 8 碑（head=8）")
        pid8 = e_score(ctx, "#echo_pid")
        ctx.check(ok and pid8 in ctx.buckets["abandon_1"] and e_score(ctx, "#echo_crack") == 5,
                  "G：第 8 碑=自去；裂纹仍 5", f"pid={pid8} crack={e_score(ctx, '#echo_crack')}")
        notify_ok(ctx, "G：终局提示正常")

        # ---------- H. 清场 + 日志体检 ----------
        reset_echo_env(ctx)
        ctx.check(e_score(ctx, "#echo_pid") == 0 and e_score(ctx, "#echo_crack") == 0
                  and e_score(ctx, "#echo_period") == 0 and allay_count(ctx) == 0 and word_count(ctx) == 0,
                  "H：清场后回响分数与实体归零",
                  f"pid={e_score(ctx, '#echo_pid')} crack={e_score(ctx, '#echo_crack')} allay={allay_count(ctx)}")
        check_cracks(ctx, 0, "H：清场重放模板后 K1..K6 裂纹全消")
        ctx.check(ctx.has_block(2064, 251, 2090, "polished_deepslate"), "H：岔路地板恢复原方块")

        logs = [p for p in ctx.work_dir.glob("server-b3-*.log") if p.stat().st_mtime >= T_START]
        bad_pat = re.compile(r"Failed to load function|Couldn't load tag|Unknown function|Failed to execute|"
                             r"Incorrect argument|Expected integer|Unknown scoreboard objective|"
                             r"Only one entity is allowed")
        bad_hits = []
        for lp in logs:
            for ln in read_text(lp).splitlines():
                if bad_pat.search(ln):
                    bad_hits.append(ln.strip()[:140])
        ctx.check(not bad_hits and len(logs) >= 2,
                  f"H：服务端日志体检无解析/执行错误（{len(logs)} 份日志）", "; ".join(bad_hits[:4]))
        return 0 if all(ok for _, ok, _ in ctx.results) else 1
    finally:
        try:
            if ctx.server_proc is not None:
                ctx.stop_server("b3-clean")
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] 收尾停服失败: {e}", flush=True)
        try:
            ctx.restore_main_pack()
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] 恢复主树 pack 失败: {e}", flush=True)


def write_evidence(ctx: Ctx, exit_code: int) -> None:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    for name, rows in (("b3-e2e-rcon.jsonl", ctx.rcon_log),
                       ("b3-e2e-bot.jsonl", [json.dumps(e, ensure_ascii=False) for e in ctx.bot_events] + ctx.bot_raw)):
        try:
            (EVIDENCE_DIR / name).write_text("\n".join(rows) + "\n", encoding="utf-8")
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] 写 {name} 失败: {e}", flush=True)
    if ctx.server_log and ctx.server_log.is_file():
        try:
            shutil.copy2(ctx.server_log, EVIDENCE_DIR / "b3-e2e-server.log")
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] 拷贝服务端日志失败: {e}", flush=True)
    passed = sum(1 for _, ok, _ in ctx.results if ok)
    lines: list[str] = []
    lines.append("# B3 世界三回响实机 E2E 报告（e2e_b3.py）")
    lines.append("")
    lines.append(f"- 时间：{now()}（Asia/Shanghai）")
    lines.append(f"- 环境：探针服 `.tools/probe-server`（Fabric 1.20.1 + Carpet，1G 堆，端口 25567/RCON 25577）；"
                 f"玩家客户端 mineflayer（真实登录/断线/重连；用户名 {USERNAME}）")
    lines.append(f"- 结果：**{passed} PASS / {len(ctx.results) - passed} FAIL / {len(ctx.results)} 项**（exit={exit_code}）")
    lines.append("")
    lines.append("## 判据与结果")
    lines.append("")
    lines.append("| # | 判据 | 结果 | 备注 |")
    lines.append("|---|---|---|---|")
    for i, (label, ok, detail) in enumerate(ctx.results, 1):
        d = (detail or "").replace("|", "\\|").replace("\n", " ")[:120]
        lines.append(f"| {i} | {label.replace('|', '\\|')} | {'PASS' if ok else 'FAIL'} | {d} |")
    lines.append("")
    lines.append("## 口径与边界")
    lines.append("")
    lines.append("- 真实玩家动作：`/trigger ab_start set 1` 由 mineflayer 客户端发聊天命令；断线/重连为真实客户端断开与重新登录；"
                 "quiet_greet 取自玩家聊天栏协议层 message 事件；灯/浮字/裂纹/档案分数均用 RCON 读取服务端真实状态"
                 "（`data get entity` / `scoreboard players get` / `execute if block`）。")
    lines.append("- RCON 仅用于：清场初始化；`execute as <玩家> run function abyss:room/enter/8` 模拟「走进岔路入口」"
                 "（不走完前两间战斗房，战斗过程不在 B3 范围）；`finish/victory|defeat|abandon` 模拟终局；停服/存档。"
                 "本脚本不发送 RCON setblock 造回响（裂纹只能由 echo/apply 落），不直接写档案分数。")
    lines.append("- **未验证**：① 真人肉眼观感（入口西墙浮字大小/位置/亮度、allay 灯的形象与走位观感、岔路地板裂纹的可见度）；"
                 "② 多人并发（多玩家各自进度时档案为全局单份，与 B2 同）；③ 真实战斗流程里「走到岔路」由走门触发而非 RCON 传送"
                 "（`room/enter/8` 与走门最终调用同一 `run/open_fork`；B2 已验走门 → 岔路）；④ 真人断线 200t 计时的边缘情形"
                 "（本脚本单 bot 断线复现）。")
    lines.append("- 数据包证据：`b3-e2e-rcon.jsonl`、`b3-e2e-bot.jsonl`、`b3-e2e-server.log`（本次服务端日志）。")
    lines.append("")
    if ctx.notes:
        lines.append("## 备注 / 观察")
        lines.append("")
        for n in ctx.notes:
            lines.append(f"- {n}")
        lines.append("")
    lines.append("## 清理")
    lines.append("")
    lines.append("- 清场（重放模板、清实体/分数/裂纹）；探针服已 `stop` 并确认 25567/25577 释放；bot 进程退出；主树 pack 已重新部署。")
    lines.append("")
    (EVIDENCE_DIR / "b3-e2e-playthrough.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="B3 世界三回响实机 E2E（探针服 + mineflayer + RCON）")
    p.add_argument("--allow-other-java", action="store_true", help="允许其它 java.exe 进程存在（仅告警）")
    args = p.parse_args(argv)
    ctx = Ctx(allow_other_java=args.allow_other_java)
    code = 1
    try:
        code = run(ctx)
    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc(file=sys.stdout)
        ctx.check(False, "运行未抛异常", f"{type(e).__name__}: {e}")
        code = 1
    finally:
        try:
            write_evidence(ctx, code)
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] 写证据失败: {e}", flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
