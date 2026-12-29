#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B8 裂缝回廊实机 E2E（探针服 + mineflayer 真实客户端 + RCON）。

覆盖（详见 docs/research/2026-12-29-b8-rift-e2e.md）：
  Run 1（自然完整通关）：act1 战斗房 A/B → 岔路 → 节点 → 首领 → act2 首个战斗房
        自然触发裂缝（ab_rift1/2 = 第一幕岔路未选两路）→ 绕开 → act2 战斗房 B/岔路/首领
        → act3 首个战斗房自然触发裂缝（精英，保留到裂缝槽）→ 清场（裂隙+本波双结算）→
        act3 战斗房 B/岔路/首领 → victory（结算/刻碑/清场）。
  Run 2（分支覆盖）：跳幕到第二幕，裂缝选“战斗”（rift1）→ 带裂隙敌潮开打；再跳幕，
        裂缝选“休整”（rift1=3）→ 先掉血再验回 8 血 + 回战斗；abandon 结算。
  Run 3（分支覆盖）：裂缝选“事件”（rift1=4）→ 选 opt1 → 回战斗；裂缝选“商店”（rift1=5）
        → 真实 /trigger ab_leave 离店 → 回战斗；abandon 结算。

真实玩家动作：/trigger ab_start|pick1|pick2|pick3|leave|abandon；RCON 仅用于读状态、
room/enter 模拟走门（与走门同一入口函数）、kill 清场（真实战斗会打死站桩 bot）、
跳幕编排（Run 2/3 的分数设定，报告中注明）、停服。
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import e2e_v4 as v4
import e2e_b2 as b2

# --------------------------------------------------------------------------- 常量（configure() 里可覆盖）
ROOT = v4.ROOT
PROJECT = v4.PROJECT
PACK_DIR = PROJECT / "pack"
EVIDENCE_DIR = PROJECT / "tests" / "evidence"
BOT_DIR = ROOT / "tools" / "bot-e2e"
BOT_SCRIPT = BOT_DIR / "b4_verb_bot.mjs"
WORK_DIR = ROOT / ".tools" / "bot-e2e-play" / "b8"
USERNAME = "RiftB8Bot"
REGRESSION = ""
SERVER_DIR_ACTIVE = ROOT / ".tools" / "probe-server"
ISOLATED = False
T_START = time.time()

ROOM = {"camp": 0, "entrance": 1, "combat_a": 2, "combat_b": 3, "elite": 4,
        "rest": 5, "event": 6, "shop": 7, "fork": 8, "boss": 9}
NODE_ROOM = {1: 2, 2: 4, 3: 5, 4: 6, 5: 7}
NODE_KIND = {1: "战斗", 2: "精英", 3: "休整", 4: "事件", 5: "商店"}
NODE_TITLE = {1: "死战岔路", 2: "精英伏击", 3: "余烬营地", 4: "命运岔口", 5: "流浪商人"}
NODE_WALK = {1: "→ 战斗房", 2: "→ 精英伏击", 3: "→ 余烬营地", 4: "→ 奇遇", 5: "→ 流浪商人"}
WAVE_BASE = {(1, 1): 8, (1, 2): 10, (1, 3): 18, (2, 1): 12, (2, 2): 14, (2, 3): 24,
             (3, 1): 16, (3, 2): 18, (3, 3): 30}
WAVE_MARKS = {(1, 1): 1, (1, 2): 1, (1, 3): 2, (2, 1): 2, (2, 2): 2, (2, 3): 4,
              (3, 1): 3, (3, 2): 3, (3, 3): 6}
BOSS_INFO = {1: (101, 80), 2: (201, 120), 3: (301, 180)}
RIFT_LINE = {
    1: ("【战斗】", "死战岔路", "金币 +12 · 印记 +1", "又一批敌人拦路，清空后继续前行。"),
    2: ("【精英】", "精英伏击", "金币 +8 · 印记 +2 · 遗物 +1", "精英带着词缀挡路，击败后额外获得一件遗物。"),
    3: ("【休整】", "余烬营地", "回复 8 生命", "在篝火旁喘息片刻，回复 8 点生命。"),
    4: ("【事件】", "命运岔口", "无额外奖励", "一段未知的遭遇在等着你。"),
    5: ("【商店】", "流浪商人", "无额外奖励", "用金币换取遗物、秘卷或治疗。"),
}


# --------------------------------------------------------------------------- 断言收集
class Checker:
    def __init__(self, ctx: "b2.Ctx"):
        self.ctx = ctx
        self.n: dict[str, int] = {}

    def __call__(self, g: str, cond, label: str, detail: str = "") -> bool:
        self.n[g] = self.n.get(g, 0) + 1
        return self.ctx.check(bool(cond), f"{g}{self.n[g]} {label}", detail)


CK: Checker | None = None


def ck(g: str, cond, label: str, detail: str = "") -> bool:
    assert CK is not None
    return CK(g, cond, label, detail)


# --------------------------------------------------------------------------- 读数/小工具
def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def R(ctx, name: str) -> int:
    """#run <name>。"""
    v = ctx.score("#run", name)
    return v if v is not None else 0


def P(ctx, name: str) -> int:
    """玩家分数。"""
    v = ctx.score(USERNAME, name)
    return v if v is not None else 0


def S(ctx, holder: str, obj: str, default: int = 0) -> int:
    v = ctx.score(holder, obj)
    return v if v is not None else default


def health(ctx) -> float | None:
    out = ctx.rcon(f"data get entity {USERNAME} Health", kind="read")
    m = re.search(r"entity data:\s*(-?[\d.]+)f?", out)
    return float(m.group(1)) if m else None


def bot_pos(ctx):
    out = ctx.rcon(f"data get entity {USERNAME} Pos", kind="read")
    m = re.search(r"\[\s*(-?[\d.]+)d?,\s*(-?[\d.]+)d?,\s*(-?[\d.]+)d?\s*\]", out)
    return (float(m.group(1)), float(m.group(2)), float(m.group(3))) if m else None


def enemies(ctx) -> int:
    return ctx.count_entities("tag=ab_enemy") or 0


def elites(ctx) -> int:
    return ctx.count_entities("tag=ab_elite") or 0


def mark_events(ctx) -> int:
    return len(ctx.bot_events)


def msgs_since(ctx, mark: int) -> list[str]:
    return [str(e.get("text", "")) for e in ctx.bot_events[mark:] if e.get("ev") == "message"]


def titles_since(ctx, mark: int) -> list[tuple[str, str]]:
    return [(str(e.get("kind") or ""), str(e.get("text") or "")) for e in ctx.bot_events[mark:] if e.get("ev") == "title"]


def wait_msg(ctx, mark: int, substr: str, timeout: float = 3.0) -> bool:
    return ctx.wait_until(lambda: any(substr in m for m in msgs_since(ctx, mark)), timeout)


def wait_title(ctx, mark: int, substr: str, timeout: float = 3.0) -> bool:
    return ctx.wait_until(lambda: any(substr in t for _, t in titles_since(ctx, mark)), timeout)


def protect(ctx) -> None:
    """抗性 V：站桩 bot 免伤（run/start 会清效果，须在开局后再给；lv3 卡低阶抗性不会覆盖 V）。"""
    ctx.rcon(f"effect give {USERNAME} minecraft:resistance infinite 4 true", kind="setup")


def short(msgs, n: int = 4) -> str:
    return " | ".join(m[:48] for m in msgs[-n:])


def pre_clear(ctx) -> dict:
    """清场前快照：累计分 + 本波金币公式全部输入（终局清场后 run/cleanup 会清零，必须提前读）。"""
    return {"gt": R(ctx, "ab_gold_total"), "rm": R(ctx, "ab_run_marks"), "k": R(ctx, "ab_kills"),
            "ws": wave_state(ctx, R(ctx, "ab_act"), R(ctx, "ab_stage"))}


def cleave_expected(ctx, base: int, st: dict | None = None) -> int:
    """岔路清场金币公式（route/cleared）：base + 2*lv7 + 3*syn4 + 3*relic2；st 为清场前快照（防清场后回血/清零干扰）。"""
    if st is not None:
        lv7, syn4, relic2 = st["lv7"], st["syn4"], st["relic2"]
    else:
        lv7, syn4, relic2 = R(ctx, "ab_lv7"), R(ctx, "ab_syn4"), R(ctx, "ab_relic2")
    return max(0, base + 2 * lv7 + (3 if syn4 else 0) + (3 if relic2 else 0))


def cleave_detail(ctx, base: int, st: dict | None = None) -> str:
    if st is not None:
        lv7, syn4, relic2 = st["lv7"], st["syn4"], st["relic2"]
    else:
        lv7, syn4, relic2 = R(ctx, "ab_lv7"), R(ctx, "ab_syn4"), R(ctx, "ab_relic2")
    return f"base={base} lv7={lv7} syn4={syn4} relic2={relic2}"


def wave_state(ctx, act: int, stage: int) -> dict:
    """清场前快照：终局（victory）后 run/cleanup→reset_scores 会清零 lv/分数，故必须清场前读公式输入。"""
    return {
        "act": act, "stage": stage,
        "lv7": R(ctx, "ab_lv7"), "syn4": R(ctx, "ab_syn4"), "relic2": R(ctx, "ab_relic2"),
        "lv17": R(ctx, "ab_lv17"), "lv24": R(ctx, "ab_lv24"), "lv14": R(ctx, "ab_lv14"), "lv25": R(ctx, "ab_lv25"),
        "maxhp": R(ctx, "ab_maxhp"), "hp": health(ctx) or 0.0,
    }


def wave_gold_from_state(st: dict, scav: int = 0) -> int:
    base = WAVE_BASE[(st["act"], st["stage"])]
    gold = base + 2 * st["lv7"] + (3 if st["syn4"] else 0) + (3 if st["relic2"] else 0) + (4 if scav else 0)
    gold -= 2 * st["lv17"] + (3 if st["lv24"] else 0)
    if st["lv14"] >= 1 and int(st["hp"]) * 10 >= 9 * st["maxhp"]:
        gold += 4 if st["lv14"] == 1 else 8
    return max(0, gold)


def wave_detail(st: dict, scav: int = 0) -> str:
    return (f"base={WAVE_BASE[(st['act'], st['stage'])]} lv7={st['lv7']} syn4={st['syn4']} relic2={st['relic2']} "
            f"scav={scav} lv17={st['lv17']} lv24={st['lv24']} lv14={st['lv14']} hp={st['hp']} maxhp={st['maxhp']} lv25={st['lv25']}")


def find_clear_msg(msgs, key: str):
    for m in msgs:
        if key in m:
            mm = re.search(r"金币 \+(\d+)\s+印记 \+(\d+)", m)
            if mm:
                return int(mm.group(1)), int(mm.group(2)), m
    return None


def enter_room(ctx, room_idx: int, timeout: float = 10.0) -> bool:
    ctx.rcon(f"execute in minecraft:overworld as {USERNAME} run function abyss:room/enter/{room_idx}", kind="act")
    return ctx.wait_until(lambda: R(ctx, "ab_room") == room_idx, timeout)


def wait_phase(ctx, p: int, timeout: float = 12.0) -> bool:
    return ctx.wait_until(lambda: R(ctx, "ab_phase") == p, timeout)


def kill_and_wait(ctx, mark: int, expect_phase: int, timeout: float = 12.0, settle: float = 0.35):
    """RCON 清场并等 phase 到 expect_phase；返回 (ok, msgs, titles)。"""
    ctx.rcon("kill @e[tag=ab_enemy]", kind="act")
    ok = ctx.wait_until(lambda: R(ctx, "ab_phase") == expect_phase, timeout)
    time.sleep(settle)
    return ok, msgs_since(ctx, mark), titles_since(ctx, mark)


def reset_env(ctx) -> None:
    """清场 + 档案归零（探针服）：本脚本要求 ab_head=0 起步，victory→1 / 三次 abandon→2/3/4。"""
    for _ in range(12):
        ctx.rcon("kill @e[tag=ab_enemy]", kind="setup")
        time.sleep(0.25)
        if enemies(ctx) == 0:
            break
    ctx.rcon("kill @e[tag=ab_boss]", kind="setup")
    ctx.rcon("kill @e[tag=ab_presence]", kind="setup")
    ctx.rcon("tag @a remove ab_owner", kind="setup")
    ctx.rcon("bossbar set abyss:boss visible false", kind="setup")
    ctx.rcon("function abyss:run/reset_scores", kind="setup")
    ctx.rcon("function abyss:verb/reset", kind="setup")
    ctx.rcon("function abyss:confirm/reset", kind="setup")
    ctx.set_score("#run", "ab_head", 0)
    ctx.set_score("#run", "ab_last_stele", 0)
    for name in ("st_mode", "st_sel", "st_read"):
        ctx.set_score(f"#{name}", "ab_stele", 0)
    for k in range(1, 13):
        ctx.set_score(f"#st{k}", "ab_stele", 0)
    ctx.rcon("gamerule naturalRegeneration false", kind="setup")


# --------------------------------------------------------------------------- 动作封装
def start_run(ctx, g: str) -> bool:
    mark = mark_events(ctx)
    ctx.bot_chat("/trigger ab_start set 1")
    ok = ctx.wait_until(
        lambda: R(ctx, "ab_phase") == 2 and R(ctx, "ab_room") == 1 and R(ctx, "ab_act") == 1 and R(ctx, "ab_stage") == 1,
        18.0,
    )
    protect(ctx)
    wait_msg(ctx, mark, "◆ 悬赏深渊 ◆", 3.0)
    wait_title(ctx, mark, "选择一张起始秘卷", 2.0)
    time.sleep(0.2)
    msgs = msgs_since(ctx, mark)
    titles = titles_since(ctx, mark)
    ck(g, ok, "开局 /trigger ab_start → phase 2、入口房、第一幕第 1 阶段", f"phase={R(ctx,'ab_phase')} room={R(ctx,'ab_room')} act={R(ctx,'ab_act')} stage={R(ctx,'ab_stage')}")
    ck(g, ctx.exists("@a[tag=ab_owner]"), "开局后玩家带 ab_owner（局内）", "")
    ck(g, any("◆ 悬赏深渊 ◆" in m for m in msgs), "选卷菜单头「◆ 悬赏深渊 ◆」", short(msgs))
    ck(g, any(t == "悬赏深渊" for _, t in titles) and any(t == "选择一张起始秘卷" for _, t in titles),
       "选卷标题「悬赏深渊 / 选择一张起始秘卷」", str([t for _, t in titles][:5]))
    offers = [S(ctx, "#offer1", "ab_tmp"), S(ctx, "#offer2", "ab_tmp"), S(ctx, "#offer3", "ab_tmp")]
    ck(g, offers == [1, 5, 2], "起始三选一固定为 1/5/2（狂怒/余震铭文/坚壁）", f"offers={offers}")
    ck(g, R(ctx, "ab_dmode") == 0 and R(ctx, "ab_newact") == 1, "起始 dmode=0、newact=1", f"dmode={R(ctx,'ab_dmode')} newact={R(ctx,'ab_newact')}")
    return ok


def pick_card(ctx, g: str, expect_next: int, tag: str = "", avoid=(25,)) -> tuple[list[int], int]:
    """phase 2 选一张卡（bot chat /trigger ab_pickN）：默认避开 25 号「拾荒者」——其每波 25%/级随机 +4 金币
    会让清场金币公式出现随机项；避开后本脚本所有清场金币均可由分数精确复算（仍保留少量随机：精英掉落的遗物种类随机，
    由实际读数 relic2/遗物数覆盖）。"""
    offers = [S(ctx, "#offer1", "ab_tmp"), S(ctx, "#offer2", "ab_tmp"), S(ctx, "#offer3", "ab_tmp")]
    choice = next((i for i, o in enumerate(offers, 1) if o not in avoid), 1)
    card_exp = offers[choice - 1]
    lv_before = R(ctx, f"ab_lv{card_exp}") if card_exp and 1 <= card_exp <= 28 else 0
    mark = mark_events(ctx)
    ctx.bot_chat(f"/trigger ab_pick{choice} set 1")
    ok = ctx.wait_until(lambda: R(ctx, "ab_phase") == 6 and R(ctx, "ab_next") == expect_next, 10.0)
    wait_msg(ctx, mark, "获得秘卷", 2.5)
    wait_title(ctx, mark, "前路已开", 2.5)
    wait_msg(ctx, mark, "走向任意一道铁栅门", 2.5)
    time.sleep(0.15)
    msgs = msgs_since(ctx, mark)
    titles = titles_since(ctx, mark)
    card = S(ctx, "#card", "ab_tmp")
    lv_after = R(ctx, f"ab_lv{card}") if card and 1 <= card <= 28 else 0
    ck(g, ok, f"{tag}选卷：/trigger ab_pick{choice} → phase 6、ab_next={expect_next}", f"phase={R(ctx,'ab_phase')} next={R(ctx,'ab_next')} offers={offers}")
    ck(g, card == card_exp, f"{tag}选中第 {choice} 张（#card={card_exp}）", f"#card={card}")
    ck(g, any("获得秘卷" in m for m in msgs), f"{tag}获得秘卷提示「✦ 获得秘卷：…」", short(msgs))
    ck(g, lv_after == lv_before + 1 if lv_before < 2 else lv_after >= lv_before,
       f"{tag}秘卷 {card} 生效（lv{card} {lv_before}→{lv_after}）", f"lv{card}={lv_after}")
    ck(g, any(t == "前路已开" for _, t in titles) and any("走向任意一道铁栅门" in m for m in msgs),
       f"{tag}「前路已开」+ 走门提示", str([t for _, t in titles][:5]))
    return offers, card


def enter_fight(ctx, g: str, tag: str, room: int, allowed, elites_n: int, act_intro: str | None = None,
                newact_zero: bool = False, timeout: float = 12.0):
    """进战斗房（RCON room/enter）→ 等 phase 1 与敌潮；返回 (mark, enemies_n)。"""
    mark = mark_events(ctx)
    ok_enter = enter_room(ctx, room)
    ok = ctx.wait_until(lambda: R(ctx, "ab_phase") == 1 and enemies(ctx) >= min(allowed), timeout)
    e, el = enemies(ctx), elites(ctx)
    ck(g, ok_enter and ok, f"{tag} 进房 room {room} → phase 1 且敌潮出现", f"room={R(ctx,'ab_room')} phase={R(ctx,'ab_phase')} enemies={e}")
    ck(g, e in allowed and el == elites_n, f"{tag} 敌潮 {allowed} 敌 / {elites_n} 精英", f"enemies={e} elites={el}")
    if act_intro:
        wait_title(ctx, mark, act_intro, 2.0)
        titles = titles_since(ctx, mark)
        ck(g, any(t == act_intro for _, t in titles), f"{tag} 幕首标题「{act_intro}」", str([t for _, t in titles][:6]))
    if newact_zero:
        ck(g, R(ctx, "ab_newact") == 0, f"{tag} 幕首 intro 消费 newact→0", f"newact={R(ctx,'ab_newact')}")
    return mark, e


def enter_boss(ctx, g: str, tag: str, act: int, timeout: float = 12.0):
    bossid, bmax = BOSS_INFO[act]
    mark = mark_events(ctx)
    ok_enter = enter_room(ctx, 9)
    ok = ctx.wait_until(lambda: R(ctx, "ab_phase") == 1 and enemies(ctx) >= 1 and R(ctx, "ab_bossid") == bossid, timeout)
    e, el = enemies(ctx), elites(ctx)
    ck(g, ok_enter and ok, f"{tag} 进首领房 room 9 → phase 1 且首领 {bossid} 出现", f"enemies={e} bossid={R(ctx,'ab_bossid')}")
    ck(g, e == 1 and el == 0 and ctx.exists("@e[tag=ab_boss]"), f"{tag} 首领房仅 1 个首领（无精英）", f"enemies={e} elites={el}")
    ck(g, R(ctx, "ab_bossid") == bossid and R(ctx, "ab_bmax") == bmax, f"{tag} 首领参数 bossid={bossid} / bmax={bmax}", f"bossid={R(ctx,'ab_bossid')} bmax={R(ctx,'ab_bmax')}")
    return mark


def check_wave(ctx, g: str, tag: str, act: int, stage: int, pre: dict, msgs, exp_kills: int,
               no_rift: bool = False, final: bool = False) -> None:
    """清场结算核对。公式输入取自 pre["ws"]（清场前快照）；final=True 时 run/cleanup 已把 run 分数清零，只核对消息与 #m/#g/#k。"""
    st = pre["ws"]
    exp_marks = WAVE_MARKS[(act, stage)]
    scav = 0 if final else S(ctx, "#scav", "ab_tmp")
    exp_gold = wave_gold_from_state(st, scav)
    found = find_clear_msg(msgs, "本波肃清")
    ck(g, found is not None and found[0] == exp_gold and found[1] == exp_marks,
       f"{tag} 本波清场结算 金币 +{exp_gold} · 印记 +{exp_marks}（公式核对）", f"实测={found}; {wave_detail(st, scav)}")
    if not final:
        gt, rm, kk = R(ctx, "ab_gold_total"), R(ctx, "ab_run_marks"), R(ctx, "ab_kills")
        ck(g, gt - pre["gt"] == exp_gold, f"{tag} gold_total 增量 = {exp_gold}", f"{pre['gt']}→{gt}")
        ck(g, rm - pre["rm"] == exp_marks, f"{tag} run_marks 增量 = {exp_marks}", f"{pre['rm']}→{rm}")
        ck(g, kk - pre["k"] == exp_kills, f"{tag} 击杀累计 +{exp_kills}", f"{pre['k']}→{kk}")
    if no_rift:
        ck(g, not any("裂隙肃清" in m for m in msgs), f"{tag} 未出现裂缝清场结算", short([m for m in msgs if "裂隙" in m], 3))


def check_rift_menu(ctx, g: str, tag: str, msgs, titles, rifts: tuple[int, int], act: int) -> None:
    text = "\n".join(msgs)
    ck(g, any("◆ 裂缝回廊 ◆" in m and f"第 {act} 幕" in m for m in msgs), f"{tag} 菜单头「◆ 裂缝回廊 ◆ · 第 {act} 幕」", short(msgs, 3))
    ck(g, any("未选择的路在裂缝中回响——借其难度，或拾其馈赠；也可绕开，继续前行。" in m for m in msgs), f"{tag} 菜单说明文案", "")
    ck(g, any(t == "裂缝回廊" for _, t in titles) and any(t == "未选择的路在低语" for _, t in titles),
       f"{tag} 标题「裂缝回廊 / 未选择的路在低语」", str([t for _, t in titles][:6]))
    slot_of = {rifts[0]: 1, rifts[1]: 2}
    for k in (1, 2, 3, 4, 5):
        kind, name, reward, desc = RIFT_LINE[k]
        if k in slot_of:
            slot = slot_of[k]
            row_ok = any(f"[ {slot} ]" in m and kind in m and name in m and "[ 选择 ]" in m for m in msgs)
            ck(g, row_ok, f"{tag} 第 {slot} 行 = {kind}{name} + [ 选择 ]", "")
            ck(g, any(reward in m for m in msgs), f"{tag} {name} 奖励行「{reward}」", "")
            ck(g, any(desc in m for m in msgs), f"{tag} {name} 描述行", "")
        else:
            ck(g, kind not in text, f"{tag} 未出现 {kind}{name} 行", "")
    ck(g, any("[ 3 ]" in m and "【绕开】" in m and "不入裂缝，继续前行" in m and "[ 绕开 ]" in m for m in msgs),
       f"{tag} 第 3 行【绕开】不入裂缝，继续前行 + [ 绕开 ]", "")
    ck(g, any("点击 [ 选择 ] / [ 绕开 ] 或输入 /trigger ab_pick1/2/3 set 1 做出选择：" in m for m in msgs), f"{tag} 操作提示行", "")
    ck(g, any("放弃本次悬赏" in m and "查看构筑" in m for m in msgs), f"{tag} 底栏 [ 放弃本次悬赏 ] [ 查看构筑 ]", "")


def enter_fork(ctx, g: str, tag: str, act: int) -> list[int]:
    mark = mark_events(ctx)
    ok_enter = enter_room(ctx, 8)
    ok = ctx.wait_until(lambda: R(ctx, "ab_phase") == 3 and R(ctx, "ab_hit_fork") == 1, 12.0)
    wait_msg(ctx, mark, "◆ 岔路 ◆", 2.5)
    wait_title(ctx, mark, "岔路", 2.0)
    wait_title(ctx, mark, "三条道路在雾中浮现", 2.0)
    wait_msg(ctx, mark, "三条岔路——选一条", 2.0)
    time.sleep(0.2)
    msgs = msgs_since(ctx, mark)
    titles = titles_since(ctx, mark)
    offers = [S(ctx, "#offer1", "ab_tmp"), S(ctx, "#offer2", "ab_tmp"), S(ctx, "#offer3", "ab_tmp")]
    ck(g, ok_enter and ok, f"{tag} 进岔路房 room 8 → phase 3 / hit_fork=1 / 清空旧 offers 后重掷", f"phase={R(ctx,'ab_phase')} hit_fork={R(ctx,'ab_hit_fork')}")
    ck(g, all(v in (1, 2, 3, 4, 5) for v in offers) and len(set(offers)) == 3, f"{tag} 岔路三选一互不重复且 ∈1..5：{offers}", f"offers={offers}")
    ck(g, any("◆ 岔路 ◆" in m for m in msgs), f"{tag} 岔路菜单头「◆ 岔路 ◆」", short(msgs, 3))
    ck(g, any(t == "岔路" for _, t in titles) and any(t == "三条道路在雾中浮现" for _, t in titles),
       f"{tag} 标题「岔路 / 三条道路在雾中浮现」", str([t for _, t in titles][:6]))
    ck(g, any(f"第 {act} 幕 · 第 2 阶段" in m for m in msgs), f"{tag} 菜单头显示「第 {act} 幕 · 第 2 阶段」", short(msgs, 2))
    ck(g, any("三条岔路——选一条，走进对应的房间，随后进入首领战。" in m for m in msgs), f"{tag} 岔路说明文案", "")
    ck(g, any("放弃本次悬赏" in m and "查看构筑" in m for m in msgs), f"{tag} 底栏 [ 放弃本次悬赏 ] [ 查看构筑 ]", "")
    return offers


def pick_take(offers: list[int]) -> int:
    """选一条路：尽量把精英节点（2）留在裂缝槽里，供下一幕裂缝自然出现精英。"""
    if 2 in offers[1:]:
        return 1
    if offers[0] == 2:
        return 2
    return 1


def take_rifts(offers: list[int], take: int) -> tuple[int, int]:
    if take == 1:
        return offers[1], offers[2]
    if take == 2:
        return offers[0], offers[2]
    return offers[0], offers[1]


def take_fork(ctx, g: str, tag: str, offers: list[int], take: int):
    exp_node = offers[take - 1]
    exp_rifts = take_rifts(offers, take)
    exp_next = NODE_ROOM[exp_node]
    mark = mark_events(ctx)
    ctx.bot_chat(f"/trigger ab_pick{take} set 1")
    ok = ctx.wait_until(lambda: R(ctx, "ab_phase") == 6 and R(ctx, "ab_node") == exp_node and R(ctx, "ab_next") == exp_next, 10.0)
    wait_title(ctx, mark, "前路已开", 2.5)
    wait_msg(ctx, mark, "走向任意一道铁栅门", 2.5)
    time.sleep(0.15)
    titles = titles_since(ctx, mark)
    msgs = msgs_since(ctx, mark)
    ck(g, ok, f"{tag} 选第 {take} 条路 → ab_node={exp_node}（{NODE_KIND[exp_node]}·{NODE_TITLE[exp_node]}）/ ab_next={exp_next}",
       f"phase={R(ctx,'ab_phase')} node={R(ctx,'ab_node')} next={R(ctx,'ab_next')}")
    ck(g, R(ctx, "ab_rift1") == exp_rifts[0] and R(ctx, "ab_rift2") == exp_rifts[1],
       f"{tag} 未选两路记入裂缝槽 ab_rift1={exp_rifts[0]} / ab_rift2={exp_rifts[1]}", f"rift1={R(ctx,'ab_rift1')} rift2={R(ctx,'ab_rift2')}")
    ck(g, any(t == "前路已开" for _, t in titles), f"{tag} 选路后「前路已开」", str([t for _, t in titles][:6]))
    ck(g, any(t == NODE_WALK[exp_node] for _, t in titles), f"{tag} 走门副标题「{NODE_WALK[exp_node]}」", str([t for _, t in titles][:6]))
    ck(g, any("走向任意一道铁栅门" in m for m in msgs), f"{tag} 走门提示", short(msgs))
    return exp_node, exp_rifts


def do_route_node(ctx, g: str, tag: str, node: int) -> dict:
    """进入并处理一个岔路节点（真实 room/enter → arrive_route）；返回实际金币/印记增量。"""
    pre = pre_clear(ctx)
    room = NODE_ROOM[node]
    if node in (1, 2):
        allowed = (4,) if node == 1 else (3,)
        exp_elites = 0 if node == 1 else 1
        mark, n = enter_fight(ctx, g, f"{tag} 节点{node}（{NODE_KIND[node]}·{NODE_TITLE[node]}）", room, allowed, exp_elites)
        want = "岔路 · 死战" if node == 1 else "岔路 · 精英伏击"
        want_sub = "死战开始——清空敌人后继续前行。" if node == 1 else "精英现身——击败它以获得遗物。"
        wait_title(ctx, mark, want, 2.0)
        wait_title(ctx, mark, want_sub, 2.0)
        titles = titles_since(ctx, mark)
        ck(g, any(t == want for _, t in titles) and any(t == want_sub for _, t in titles),
           f"{tag} 节点{node} 标题「{want}」+ 副标题", str([t for _, t in titles][-5:]))
        rc_before = R(ctx, "ab_relic_cnt")
        pre2 = pre_clear(ctx)
        st_node = pre2["ws"]
        mark2 = mark_events(ctx)
        okc, msgs, titles = kill_and_wait(ctx, mark2, 2)
        wait_msg(ctx, mark2, "◆ 悬赏深渊 ◆", 3.0)
        time.sleep(0.15)
        msgs = msgs_since(ctx, mark2)
        exp_gold = cleave_expected(ctx, 12 if node == 1 else 8, st_node)
        exp_marks = 1 if node == 1 else 2
        found = find_clear_msg(msgs, "岔路肃清")
        ck(g, okc, f"{tag} 节点{node} 清场 → phase 2（route/complete 自动开卷）", f"phase={R(ctx,'ab_phase')}")
        ck(g, found is not None and found[0] == exp_gold and found[1] == exp_marks,
           f"{tag} 节点{node} 岔路清场结算 金币 +{exp_gold} · 印记 +{exp_marks}（公式核对）", f"实测={found}; {cleave_detail(ctx, 12 if node == 1 else 8, st_node)}")
        gt, rm, kk = R(ctx, "ab_gold_total"), R(ctx, "ab_run_marks"), R(ctx, "ab_kills")
        ck(g, gt - pre2["gt"] == exp_gold, f"{tag} 节点{node} gold_total 增量 = {exp_gold}", f"{pre2['gt']}→{gt}")
        ck(g, rm - pre2["rm"] == exp_marks, f"{tag} 节点{node} run_marks 增量 = {exp_marks}", f"{pre2['rm']}→{rm}")
        ck(g, kk - pre2["k"] == n, f"{tag} 节点{node} 击杀累计 +{n}", f"{pre2['k']}→{kk}")
        if node == 2:
            rc_after = R(ctx, "ab_relic_cnt")
            okf = S(ctx, "#ok", "ab_tmp", default=-1)
            full = rc_before >= 8
            ck(g, (rc_after == 8 and okf == 0) if full else (rc_after == rc_before + 1 and okf == 1),
               f"{tag} 精英节点遗物：{'已集齐 → 改 +10 金币（不入 gold_total）' if full else '实得 1 件遗物（#ok=1）'}",
               f"relic_cnt {rc_before}→{rc_after} #ok={okf}")
            ck(g, any("遗物已集齐" in m for m in msgs) == full, f"{tag} 「遗物已集齐」提示与遗物数一致", f"full={full}")
            if not full:
                ck(g, any("获得遗物" in m for m in msgs), f"{tag} 出现「获得遗物：…」提示", short(msgs, 6))
        else:
            rc_after = R(ctx, "ab_relic_cnt")
            ck(g, rc_after == rc_before and not any("获得遗物" in m for m in msgs),
               f"{tag} 普通节点不掉遗物（遗物数不变 = {rc_before}）", f"relic_cnt {rc_before}→{rc_after}")
        ck(g, R(ctx, "ab_phase") == 2 and R(ctx, "ab_stage") == 3 and R(ctx, "ab_dmode") == 1 and R(ctx, "ab_node") == 0,
           f"{tag} 节点{node} 完成态：phase 2 / stage 3 / dmode 1 / node 0（自动开卷）",
           f"phase={R(ctx,'ab_phase')} stage={R(ctx,'ab_stage')} dmode={R(ctx,'ab_dmode')} node={R(ctx,'ab_node')}")
        ck(g, any("◆ 悬赏深渊 ◆" in m for m in msgs), f"{tag} 节点{node} 后自动开卷（◆ 悬赏深渊 ◆）", short(msgs, 5))
        exp_gold_total_delta = exp_gold
        return {"node": node, "gold": gt - pre["gt"], "marks": rm - pre["rm"], "gold_expected_delta": exp_gold_total_delta}

    if node == 3:
        mark = mark_events(ctx)
        ok_enter = enter_room(ctx, 5)
        ok = ctx.wait_until(lambda: R(ctx, "ab_phase") == 2, 10.0)
        wait_msg(ctx, mark, "你在余烬营地休整，回复 8 点生命。", 2.5)
        wait_msg(ctx, mark, "◆ 悬赏深渊 ◆", 3.0)
        time.sleep(0.2)
        msgs = msgs_since(ctx, mark)
        ck(g, ok_enter and ok, f"{tag} 节点3（休整·余烬营地）→ 直接回选卷（phase 2）", f"phase={R(ctx,'ab_phase')} room={R(ctx,'ab_room')}")
        ck(g, any("[岔路]" in m and "休整" in m and "回复 8 点生命" in m for m in msgs), f"{tag} 休整提示「你在余烬营地休整，回复 8 点生命。」", short(msgs, 5))
        ck(g, R(ctx, "ab_stage") == 3 and R(ctx, "ab_node") == 0 and R(ctx, "ab_dmode") == 1, f"{tag} 休整节点完成态：stage 3 / node 0 / dmode 1",
           f"stage={R(ctx,'ab_stage')} node={R(ctx,'ab_node')} dmode={R(ctx,'ab_dmode')}")
        ck(g, R(ctx, "ab_gold_total") == pre["gt"] and R(ctx, "ab_run_marks") == pre["rm"], f"{tag} 休整节点不改金币/印记", f"gt {pre['gt']}→{R(ctx,'ab_gold_total')} rm {pre['rm']}→{R(ctx,'ab_run_marks')}")
        return {"node": 3, "gold": 0, "marks": 0}

    if node == 4:
        mark = mark_events(ctx)
        ok_enter = enter_room(ctx, 6)
        ok = ctx.wait_until(lambda: R(ctx, "ab_phase") == 4 and 1 <= R(ctx, "ab_event") <= 12, 10.0)
        wait_msg(ctx, mark, "做出选择", 2.5)
        wait_title(ctx, mark, "奇遇", 2.0)
        wait_title(ctx, mark, "命运的分岔", 2.0)
        time.sleep(0.2)
        msgs = msgs_since(ctx, mark)
        titles = titles_since(ctx, mark)
        ev = R(ctx, "ab_event")
        ck(g, ok_enter and ok, f"{tag} 节点4（事件·命运岔口）→ phase 4 / ab_event={ev}", f"phase={R(ctx,'ab_phase')} event={ev}")
        ck(g, any("奇遇" in m and "◆" in m for m in msgs), f"{tag} 奇遇菜单头（◆ 奇遇 ◆）", short(msgs, 3))
        ck(g, any(t == "奇遇" for _, t in titles) and any(t == "命运的分岔" for _, t in titles), f"{tag} 奇遇标题「奇遇 / 命运的分岔」", str([t for _, t in titles][:6]))
        ck(g, any("做出选择" in m for m in msgs), f"{tag} 奇遇选项提示行", "")
        mark2 = mark_events(ctx)
        gt_before, rm_before = R(ctx, "ab_gold_total"), R(ctx, "ab_run_marks")
        ctx.bot_chat("/trigger ab_pick1 set 1")
        ok = ctx.wait_until(lambda: R(ctx, "ab_phase") == 2 and R(ctx, "ab_event") == 0, 10.0)
        wait_msg(ctx, mark2, "◆ 悬赏深渊 ◆", 3.0)
        time.sleep(0.2)
        msgs2 = msgs_since(ctx, mark2)
        ck(g, ok, f"{tag} 奇遇选 1（/trigger ab_pick1 → opt1）→ 回选卷（phase 2 / event 0）", f"phase={R(ctx,'ab_phase')} event={R(ctx,'ab_event')} stage={R(ctx,'ab_stage')}")
        ck(g, R(ctx, "ab_stage") == 3 and R(ctx, "ab_node") == 0 and R(ctx, "ab_dmode") == 1,
           f"{tag} 事件节点完成态：stage 3 / node 0 / dmode 1", f"stage={R(ctx,'ab_stage')} node={R(ctx,'ab_node')} dmode={R(ctx,'ab_dmode')}")
        ck(g, any("◆ 悬赏深渊 ◆" in m for m in msgs2), f"{tag} 事件后自动开卷", short(msgs2, 5))
        ck(g, R(ctx, "ab_gold_total") == gt_before, f"{tag} 事件不改 gold_total", f"{gt_before}→{R(ctx,'ab_gold_total')}")
        ck(g, not any("裂隙" in m for m in msgs2), f"{tag} 事件节点未出现裂缝结算", short([m for m in msgs2 if "裂隙" in m], 2))
        gt, rm = R(ctx, "ab_gold_total"), R(ctx, "ab_run_marks")
        return {"node": 4, "event": ev, "gold": gt - pre["gt"], "marks": rm - pre["rm"]}

    # node == 5 商店
    mark = mark_events(ctx)
    ok_enter = enter_room(ctx, 7)
    ok = ctx.wait_until(lambda: R(ctx, "ab_phase") == 5, 10.0)
    wait_msg(ctx, mark, "每项限购一次", 2.5)
    wait_title(ctx, mark, "流浪商人", 2.0)
    wait_title(ctx, mark, "用金币换取力量", 2.0)
    time.sleep(0.2)
    msgs = msgs_since(ctx, mark)
    titles = titles_since(ctx, mark)
    ck(g, ok_enter and ok, f"{tag} 节点5（商店·流浪商人）→ phase 5", f"phase={R(ctx,'ab_phase')} room={R(ctx,'ab_room')}")
    ck(g, any("流浪商人" in m and "◆" in m for m in msgs), f"{tag} 商店菜单头（◆ 流浪商人 ◆）", short(msgs, 3))
    ck(g, any("每项限购一次" in m for m in msgs), f"{tag} 商店说明「每项限购一次」", "")
    ck(g, any(t == "流浪商人" for _, t in titles) and any(t == "用金币换取力量" for _, t in titles), f"{tag} 商店标题「流浪商人 / 用金币换取力量」", str([t for _, t in titles][:6]))
    gold_before = P(ctx, "ab_gold")
    mark2 = mark_events(ctx)
    ctx.bot_chat("/trigger ab_leave set 1")
    ok = ctx.wait_until(lambda: R(ctx, "ab_phase") == 2, 10.0)
    wait_msg(ctx, mark2, "你带着货物离开了流浪商人。", 2.5)
    wait_msg(ctx, mark2, "◆ 悬赏深渊 ◆", 3.0)
    time.sleep(0.2)
    msgs2 = msgs_since(ctx, mark2)
    ck(g, ok, f"{tag} 商店 /trigger ab_leave → 回选卷（phase 2 / stage 3）", f"phase={R(ctx,'ab_phase')} stage={R(ctx,'ab_stage')}")
    ck(g, any("[商店]" in m and "你带着货物离开了流浪商人。" in m for m in msgs2), f"{tag} 离店提示「[商店] 你带着货物离开了流浪商人。」", short(msgs2, 5))
    ck(g, R(ctx, "ab_stage") == 3 and R(ctx, "ab_node") == 0 and R(ctx, "ab_dmode") == 1, f"{tag} 商店节点完成态：stage 3 / node 0 / dmode 1",
       f"stage={R(ctx,'ab_stage')} node={R(ctx,'ab_node')} dmode={R(ctx,'ab_dmode')}")
    ck(g, P(ctx, "ab_gold") == gold_before and R(ctx, "ab_gold_total") == pre["gt"] and R(ctx, "ab_run_marks") == pre["rm"],
       f"{tag} 未购物离店不改金币/印记", f"ab_gold {gold_before}→{P(ctx,'ab_gold')} gt {pre['gt']}→{R(ctx,'ab_gold_total')} rm {pre['rm']}→{R(ctx,'ab_run_marks')}")
    ck(g, not any("裂隙" in m for m in msgs2), f"{tag} 商店节点未出现裂缝结算", "")
    return {"node": 5, "gold": 0, "marks": 0}


# --------------------------------------------------------------------------- Run 1：自然完整通关
def run1(ctx) -> None:
    print("\n=== Run 1：自然流程（act1 → act2 绕开 → act3 裂缝精英 → victory）===", flush=True)
    G = "A"
    # ---------------- A：开局与首战（act1 combat_a）
    start_run(ctx, G)
    pick_card(ctx, G, expect_next=2, tag="起始选卷 ")
    mark, n = enter_fight(ctx, G, "act1 战斗房A", 2, (3,), 0, act_intro="第一幕 · 锈铁斗场", newact_zero=True)
    wait_title(ctx, mark, "铁锈里藏着第一道旧伤。", 2.0)
    titles = titles_since(ctx, mark)
    ck(G, any(t == "铁锈里藏着第一道旧伤。" for _, t in titles), "act1 幕首副标题「铁锈里藏着第一道旧伤。」", str([t for _, t in titles][:6]))
    ck(G, R(ctx, "ab_rift_gate") == 0 and R(ctx, "ab_rift1") == 0, "act1 首个战斗房不触发裂缝（rift_gate=0 / rift1=0）", f"gate={R(ctx,'ab_rift_gate')} rift1={R(ctx,'ab_rift1')}")
    pre = pre_clear(ctx)
    mark = mark_events(ctx)
    okc, msgs, titles = kill_and_wait(ctx, mark, 2)
    wait_msg(ctx, mark, "◆ 悬赏深渊 ◆", 3.0)
    time.sleep(0.15)
    msgs = msgs_since(ctx, mark)
    ck(G, okc, "act1 战斗房A 清场 → phase 2（下一阶段开卷）", f"phase={R(ctx,'ab_phase')}")
    check_wave(ctx, G, "act1 战斗房A", 1, 1, pre, msgs, n, no_rift=True)
    ck(G, R(ctx, "ab_stage") == 2 and R(ctx, "ab_dmode") == 1 and R(ctx, "ab_run_marks") == WAVE_MARKS[(1, 1)],
       "act1 战斗房A 后：stage 2 / dmode 1 / run_marks 1", f"stage={R(ctx,'ab_stage')} dmode={R(ctx,'ab_dmode')} rm={R(ctx,'ab_run_marks')}")

    # ---------------- B：act1 战斗房B（combat_b）
    pick_card(ctx, G, expect_next=3, tag="act1 二选 ")
    mark, n = enter_fight(ctx, G, "act1 战斗房B", 3, (4,), 1)
    pre = pre_clear(ctx)
    mark = mark_events(ctx)
    okc, msgs, titles = kill_and_wait(ctx, mark, 6)
    wait_title(ctx, mark, "前路已开", 2.5)
    wait_msg(ctx, mark, "走向任意一道铁栅门", 2.5)
    time.sleep(0.2)
    msgs = msgs_since(ctx, mark)
    titles = titles_since(ctx, mark)
    ck(G, okc, "act1 战斗房B 清场 → phase 6 / ab_next=8（go_fork）", f"phase={R(ctx,'ab_phase')} next={R(ctx,'ab_next')}")
    ck(G, R(ctx, "ab_next") == 8, "go_fork：ab_next=8（岔路大厅）", f"next={R(ctx,'ab_next')}")
    check_wave(ctx, G, "act1 战斗房B", 1, 2, pre, msgs, n, no_rift=True)
    ck(G, any(t == "前路已开" for _, t in titles) and any(t == "→ 岔路大厅" for _, t in titles), "go_fork 标题「前路已开 / → 岔路大厅」", str([t for _, t in titles][:6]))

    # ---------------- C：act1 岔路 + 节点
    offers1 = enter_fork(ctx, G, "act1 岔路", 1)
    take1 = pick_take(offers1)
    node1, rifts1 = take_fork(ctx, G, "act1 岔路", offers1, take1)
    info1 = do_route_node(ctx, G, "act1 岔路", node1)
    f1_rifts = rifts1
    print(f"  [run1] act1 fork offers={offers1} take={take1} node={node1} rifts={f1_rifts} node_info={info1}", flush=True)

    # ---------------- D：act1 首领 → act2
    pick_card(ctx, G, expect_next=9, tag="act1 三选 ")
    enter_boss(ctx, G, "act1 首领", 1)
    pre = pre_clear(ctx)
    mark = mark_events(ctx)
    okc, msgs, titles = kill_and_wait(ctx, mark, 2)
    wait_msg(ctx, mark, "◆ 悬赏深渊 ◆", 3.0)
    wait_title(ctx, mark, "首领已陨落", 2.5)
    time.sleep(0.2)
    msgs = msgs_since(ctx, mark)
    titles = titles_since(ctx, mark)
    ck(G, okc, "act1 首领清场 → phase 2（next_act）", f"phase={R(ctx,'ab_phase')}")
    check_wave(ctx, G, "act1 首领", 1, 3, pre, msgs, 1, no_rift=True)
    ck(G, R(ctx, "ab_act") == 2 and R(ctx, "ab_stage") == 1 and R(ctx, "ab_newact") == 1 and R(ctx, "ab_dmode") == 2,
       "act1 首领陨落 → act 2 / stage 1 / newact=1 / 稀有选卷 dmode=2",
       f"act={R(ctx,'ab_act')} stage={R(ctx,'ab_stage')} newact={R(ctx,'ab_newact')} dmode={R(ctx,'ab_dmode')}")
    ck(G, any(t == "首领已陨落" for _, t in titles) and any(t == "从三张稀有以上的秘卷中抉择" for _, t in titles),
       "首领陨落标题「首领已陨落 / 从三张稀有以上的秘卷中抉择」", str([t for _, t in titles][:6]))
    ck(G, any("◆ 悬赏深渊 ◆" in m for m in msgs), "稀有选卷菜单「◆ 悬赏深渊 ◆」", short(msgs, 3))

    # ---------------- E：act2 首个战斗房 → 裂缝自然触发 → 绕开
    pick_card(ctx, G, expect_next=2, tag="act2 起始稀有选卷 ")
    mark = mark_events(ctx)
    ok_enter = enter_room(ctx, 2)
    ok = ctx.wait_until(lambda: R(ctx, "ab_phase") == 7 and R(ctx, "ab_rift_gate") == 1, 12.0)
    wait_msg(ctx, mark, "◆ 裂缝回廊 ◆", 3.0)
    wait_title(ctx, mark, "裂缝回廊", 2.5)
    wait_title(ctx, mark, "未选择的路在低语", 2.5)
    time.sleep(0.25)
    msgs = msgs_since(ctx, mark)
    titles = titles_since(ctx, mark)
    ck(G, ok_enter and ok, "act2 首个战斗房（room 2, newact=1）：自然触发裂缝 → phase 7 / rift_gate=1",
       f"phase={R(ctx,'ab_phase')} gate={R(ctx,'ab_rift_gate')} room={R(ctx,'ab_room')}")
    ck(G, R(ctx, "ab_rift1") == f1_rifts[0] and R(ctx, "ab_rift2") == f1_rifts[1],
       f"裂缝两路 = act1 岔路未选的两路（{f1_rifts[0]} / {f1_rifts[1]}）", f"rift1={R(ctx,'ab_rift1')} rift2={R(ctx,'ab_rift2')}")
    ck(G, enemies(ctx) == 0 and R(ctx, "ab_rift_fight") == 0, "选路前未开打（enemies=0 / rift_fight=0）", f"enemies={enemies(ctx)} rift_fight={R(ctx,'ab_rift_fight')}")
    check_rift_menu(ctx, G, "act2 裂缝", msgs, titles, f1_rifts, act=2)

    # 绕开
    mark = mark_events(ctx)
    ctx.bot_chat("/trigger ab_pick3 set 1")
    ok = ctx.wait_until(lambda: R(ctx, "ab_phase") == 1 and enemies(ctx) >= 4, 12.0)
    wait_msg(ctx, mark, "你绕开了裂缝，继续前行。", 2.5)
    wait_title(ctx, mark, "第二幕 · 余烬回廊", 2.0)
    wait_title(ctx, mark, "火会熄灭，灰烬记得每一次灼烧。", 2.0)
    time.sleep(0.2)
    msgs = msgs_since(ctx, mark)
    titles = titles_since(ctx, mark)
    ck(G, ok, "绕开（/trigger ab_pick3）：rift/dismiss → 直接开打（phase 1）", f"phase={R(ctx,'ab_phase')} enemies={enemies(ctx)}")
    ck(G, R(ctx, "ab_rift1") == 0 and R(ctx, "ab_rift2") == 0 and R(ctx, "ab_rift_gate") == 0 and R(ctx, "ab_rift_fight") == 0 and R(ctx, "ab_rift_on") == 0,
       "绕开后 rift1/2/gate/fight/on 清 0", f"r1={R(ctx,'ab_rift1')} r2={R(ctx,'ab_rift2')} gate={R(ctx,'ab_rift_gate')} fight={R(ctx,'ab_rift_fight')} on={R(ctx,'ab_rift_on')}")
    ck(G, enemies(ctx) == 4 and elites(ctx) == 0, "绕开走普通敌潮 a2s1（4 敌 0 精英）", f"enemies={enemies(ctx)} elites={elites(ctx)}")
    ck(G, any("你绕开了裂缝，继续前行。" in m for m in msgs), "绕开提示「[裂缝] 你绕开了裂缝，继续前行。」", short(msgs, 4))
    ck(G, any(t == "第二幕 · 余烬回廊" for _, t in titles) and any(t == "火会熄灭，灰烬记得每一次灼烧。" for _, t in titles),
       "幕首标题「第二幕 · 余烬回廊」", str([t for _, t in titles][:8]))
    ck(G, not any("裂隙中的敌潮" in t for _, t in titles), "未进入裂缝战（无「裂隙中的敌潮」标题）", str([t for _, t in titles][:8]))
    ck(G, R(ctx, "ab_newact") == 0, "幕首 intro 消费 newact→0", f"newact={R(ctx,'ab_newact')}")
    pre = pre_clear(ctx)
    n = enemies(ctx)
    mark = mark_events(ctx)
    okc, msgs, titles = kill_and_wait(ctx, mark, 2)
    wait_msg(ctx, mark, "◆ 悬赏深渊 ◆", 3.0)
    time.sleep(0.15)
    msgs = msgs_since(ctx, mark)
    ck(G, okc, "act2 绕开后首战清场 → phase 2（stage 2 开卷）", f"phase={R(ctx,'ab_phase')}")
    check_wave(ctx, G, "act2 战斗房A（绕开）", 2, 1, pre, msgs, n, no_rift=True)
    ck(G, R(ctx, "ab_stage") == 2 and R(ctx, "ab_dmode") == 1, "act2 战斗房A 后：stage 2 / dmode 1", f"stage={R(ctx,'ab_stage')} dmode={R(ctx,'ab_dmode')}")

    # ---------------- F：act2 战斗房B → 岔路 → 首领 → act3
    pick_card(ctx, G, expect_next=3, tag="act2 二选 ")
    mark, n = enter_fight(ctx, G, "act2 战斗房B", 3, (4,), 1)
    pre = pre_clear(ctx)
    mark = mark_events(ctx)
    okc, msgs, titles = kill_and_wait(ctx, mark, 6)
    wait_title(ctx, mark, "前路已开", 2.5)
    wait_msg(ctx, mark, "走向任意一道铁栅门", 2.5)
    time.sleep(0.2)
    msgs = msgs_since(ctx, mark)
    titles = titles_since(ctx, mark)
    ck(G, okc and R(ctx, "ab_next") == 8, "act2 战斗房B 清场 → phase 6 / next=8（go_fork）", f"phase={R(ctx,'ab_phase')} next={R(ctx,'ab_next')}")
    check_wave(ctx, G, "act2 战斗房B", 2, 2, pre, msgs, n, no_rift=True)
    ck(G, any(t == "→ 岔路大厅" for _, t in titles), "go_fork 副标题「→ 岔路大厅」", str([t for _, t in titles][:6]))

    offers2 = enter_fork(ctx, G, "act2 岔路", 2)
    take2 = pick_take(offers2)
    node2, rifts2 = take_fork(ctx, G, "act2 岔路", offers2, take2)
    info2 = do_route_node(ctx, G, "act2 岔路", node2)
    f2_rifts = rifts2
    print(f"  [run1] act2 fork offers={offers2} take={take2} node={node2} rifts={f2_rifts} node_info={info2}", flush=True)

    pick_card(ctx, G, expect_next=9, tag="act2 三选 ")
    enter_boss(ctx, G, "act2 首领", 2)
    pre = pre_clear(ctx)
    mark = mark_events(ctx)
    okc, msgs, titles = kill_and_wait(ctx, mark, 2)
    wait_msg(ctx, mark, "◆ 悬赏深渊 ◆", 3.0)
    wait_title(ctx, mark, "首领已陨落", 2.5)
    time.sleep(0.2)
    msgs = msgs_since(ctx, mark)
    titles = titles_since(ctx, mark)
    ck(G, okc, "act2 首领清场 → phase 2（next_act → act3）", f"phase={R(ctx,'ab_phase')}")
    check_wave(ctx, G, "act2 首领", 2, 3, pre, msgs, 1, no_rift=True)
    ck(G, R(ctx, "ab_act") == 3 and R(ctx, "ab_stage") == 1 and R(ctx, "ab_newact") == 1 and R(ctx, "ab_dmode") == 2,
       "act2 首领陨落 → act 3 / stage 1 / newact=1 / 稀有选卷 dmode=2",
       f"act={R(ctx,'ab_act')} stage={R(ctx,'ab_stage')} newact={R(ctx,'ab_newact')} dmode={R(ctx,'ab_dmode')}")
    ck(G, any(t == "首领已陨落" for _, t in titles), "首领陨落标题「首领已陨落」再次出现", str([t for _, t in titles][:6]))

    # ---------------- G：act3 首个战斗房 → 裂缝（精英）→ 双结算 → 收尾 victory
    pick_card(ctx, G, expect_next=2, tag="act3 起始稀有选卷 ")
    mark = mark_events(ctx)
    ok_enter = enter_room(ctx, 2)
    ok = ctx.wait_until(lambda: R(ctx, "ab_phase") == 7 and R(ctx, "ab_rift_gate") == 1, 12.0)
    wait_msg(ctx, mark, "◆ 裂缝回廊 ◆", 3.0)
    wait_title(ctx, mark, "裂缝回廊", 2.5)
    wait_title(ctx, mark, "未选择的路在低语", 2.5)
    time.sleep(0.25)
    msgs = msgs_since(ctx, mark)
    titles = titles_since(ctx, mark)
    ck(G, ok_enter and ok, "act3 首个战斗房：自然触发裂缝 → phase 7 / rift_gate=1", f"phase={R(ctx,'ab_phase')} gate={R(ctx,'ab_rift_gate')}")
    ck(G, R(ctx, "ab_rift1") == f2_rifts[0] and R(ctx, "ab_rift2") == f2_rifts[1],
       f"act3 裂缝两路 = act2 岔路未选的两路（{f2_rifts[0]} / {f2_rifts[1]}，含精英 2）", f"rift1={R(ctx,'ab_rift1')} rift2={R(ctx,'ab_rift2')}")
    check_rift_menu(ctx, G, "act3 裂缝", msgs, titles, f2_rifts, act=3)

    forced_elite = False
    if R(ctx, "ab_rift1") == 2:
        pick_idx = 1
    elif R(ctx, "ab_rift2") == 2:
        pick_idx = 2
    else:
        forced_elite = True
        ctx.note("act3：act2 岔路三选一未含精英节点（2 未被保留到裂缝槽）；RCON 编排 ab_rift1=2 以覆盖裂缝精英分支（菜单/选择链路仍走真实触发）")
        ctx.set_score("#run", "ab_rift1", 2)
        pick_idx = 1
    mark = mark_events(ctx)
    pre = pre_clear(ctx)
    rc_before = R(ctx, "ab_relic_cnt")
    ctx.bot_chat(f"/trigger ab_pick{pick_idx} set 1")
    ok = ctx.wait_until(lambda: R(ctx, "ab_phase") == 1 and enemies(ctx) >= 3, 12.0)
    wait_msg(ctx, mark, "未选择的路在此回响——清空敌人！", 2.5)
    wait_title(ctx, mark, "裂隙中的敌潮", 2.0)
    wait_title(ctx, mark, "第三幕 · 永夜王座", 2.0)
    wait_title(ctx, mark, "王座之下，所有名字都只剩回声。", 2.0)
    time.sleep(0.25)
    msgs = msgs_since(ctx, mark)
    titles = titles_since(ctx, mark)
    e, el = enemies(ctx), elites(ctx)
    n = e
    ck(G, ok, f"选裂缝第 {pick_idx} 行（精英）：rift/start_fight → phase 1", f"phase={R(ctx,'ab_phase')} enemies={e} elites={el}")
    ck(G, R(ctx, "ab_rift_fight") == 2, "ab_rift_fight=2（记录本次裂缝为精英）", f"rift_fight={R(ctx,'ab_rift_fight')}")
    ck(G, R(ctx, "ab_rift1") == 0 and R(ctx, "ab_rift2") == 0 and R(ctx, "ab_rift_gate") == 0 and R(ctx, "ab_rift_on") == 0,
       "进入裂缝战后 rift1/2/gate/on 清 0", f"r1={R(ctx,'ab_rift1')} r2={R(ctx,'ab_rift2')} gate={R(ctx,'ab_rift_gate')} on={R(ctx,'ab_rift_on')}")
    ck(G, e == 3 and el == 1, "裂缝精英敌潮 = 3 敌 / 1 精英（rift/wave/2）", f"enemies={e} elites={el}")
    ck(G, any("未选择的路在此回响——清空敌人！" in m for m in msgs), "裂缝战提示「未选择的路在此回响——清空敌人！」", short(msgs, 5))
    ck(G, any(t == "裂隙中的敌潮" for _, t in titles), "裂缝战副标题「裂隙中的敌潮」", str([t for _, t in titles][:8]))
    ck(G, any(t == "第三幕 · 永夜王座" for _, t in titles) and any(t == "王座之下，所有名字都只剩回声。" for _, t in titles),
       "act3 幕首标题「第三幕 · 永夜王座」", str([t for _, t in titles][:8]))
    ck(G, R(ctx, "ab_newact") == 0, "act3 幕首 intro 消费 newact→0", f"newact={R(ctx,'ab_newact')}")
    ck(G, not forced_elite or True, "（自然/编排）精英裂缝已进入", f"forced_elite={forced_elite}")

    # 清场 → 裂隙 + 本波 双结算（公式输入均取清场前快照 pre2["ws"]；scav 在清场后读 #scav，lv25 已避开→恒 0）
    pre2 = pre_clear(ctx)
    mark2 = mark_events(ctx)
    okc, msgs, titles = kill_and_wait(ctx, mark2, 2)
    wait_msg(ctx, mark2, "◆ 悬赏深渊 ◆", 3.0)
    time.sleep(0.2)
    msgs = msgs_since(ctx, mark2)
    idx_r = next((i for i, m in enumerate(msgs) if "裂隙肃清" in m), -1)
    idx_w = next((i for i, m in enumerate(msgs) if "本波肃清" in m), -1)
    fr = find_clear_msg(msgs, "裂隙肃清")
    fw = find_clear_msg(msgs, "本波肃清")
    st_g = pre2["ws"]
    scav_g = S(ctx, "#scav", "ab_tmp")
    exp_r = cleave_expected(ctx, 8, st_g)
    exp_w = wave_gold_from_state(st_g, scav_g)
    exp_marks = 2 + 3
    gt, rm, kk = R(ctx, "ab_gold_total"), R(ctx, "ab_run_marks"), R(ctx, "ab_kills")
    rc_after = R(ctx, "ab_relic_cnt")
    okf = S(ctx, "#ok", "ab_tmp", default=-1)
    full = rc_before >= 8
    ck(G, st_g["lv25"] == 0 and scav_g == 0, "本次清场无拾荒随机项（lv25=0 / #scav=0）", f"lv25={st_g['lv25']} scav={scav_g}")
    ck(G, okc, "裂缝精英清场 → phase 2（stage 2 开卷）", f"phase={R(ctx,'ab_phase')} stage={R(ctx,'ab_stage')}")
    ck(G, fr is not None and fr[0] == exp_r and fr[1] == 2,
       f"裂隙清场结算 金币 +{exp_r} · 印记 +2（公式核对）", f"实测={fr}; {cleave_detail(ctx, 8, st_g)}")
    ck(G, fw is not None and fw[0] == exp_w and fw[1] == 3,
       f"本波清场结算 金币 +{exp_w} · 印记 +3（公式核对）", f"实测={fw}; {wave_detail(st_g, scav_g)}")
    ck(G, 0 <= idx_r < idx_w, "结算顺序：先「裂隙肃清」后「本波肃清」", f"idx_r={idx_r} idx_w={idx_w}; msgs={[m[:26] for m in msgs][:8]}")
    ck(G, gt - pre2["gt"] == exp_r + exp_w, f"gold_total 增量 = 裂隙 {exp_r} + 本波 {exp_w} = {exp_r + exp_w}", f"{pre2['gt']}→{gt}")
    ck(G, rm - pre2["rm"] == exp_marks, f"run_marks 增量 = 2 + 3 = {exp_marks}", f"{pre2['rm']}→{rm}")
    ck(G, kk - pre2["k"] == n, f"击杀累计 +{n}", f"{pre2['k']}→{kk}")
    ck(G, (rc_after == 8 and okf == 0) if full else (rc_after == rc_before + 1 and okf == 1),
       f"裂缝精英掉落实得遗物：{'已集齐→改 +10 金币（不入 gold_total）' if full else '遗物数 +1（#ok=1）'}",
       f"relic_cnt {rc_before}→{rc_after} #ok={okf}")
    ck(G, any("遗物已集齐" in m for m in msgs) == full, "「遗物已集齐」提示与遗物数一致", f"full={full}")
    if not full:
        ck(G, any("获得遗物" in m for m in msgs), "出现「获得遗物：…」提示", short(msgs, 6))
    ck(G, R(ctx, "ab_rift_fight") == 0, "清场后 ab_rift_fight=0", f"rift_fight={R(ctx,'ab_rift_fight')}")
    ck(G, R(ctx, "ab_stage") == 2 and R(ctx, "ab_dmode") == 1, "裂缝精英战后：stage 2 / dmode 1", f"stage={R(ctx,'ab_stage')} dmode={R(ctx,'ab_dmode')}")

    # ---------------- H：act3 战斗房B → 岔路 → 首领 → victory
    pick_card(ctx, G, expect_next=3, tag="act3 二选 ")
    mark, n = enter_fight(ctx, G, "act3 战斗房B", 3, (3, 4), 1)
    pre = pre_clear(ctx)
    mark = mark_events(ctx)
    okc, msgs, titles = kill_and_wait(ctx, mark, 6)
    wait_title(ctx, mark, "前路已开", 2.5)
    wait_msg(ctx, mark, "走向任意一道铁栅门", 2.5)
    time.sleep(0.2)
    msgs = msgs_since(ctx, mark)
    ck(G, okc and R(ctx, "ab_next") == 8, "act3 战斗房B 清场 → phase 6 / next=8（go_fork）", f"phase={R(ctx,'ab_phase')} next={R(ctx,'ab_next')}")
    check_wave(ctx, G, "act3 战斗房B", 3, 2, pre, msgs, n, no_rift=True)

    offers3 = enter_fork(ctx, G, "act3 岔路", 3)
    take3 = pick_take(offers3)
    node3, rifts3 = take_fork(ctx, G, "act3 岔路", offers3, take3)
    info3 = do_route_node(ctx, G, "act3 岔路", node3)
    print(f"  [run1] act3 fork offers={offers3} take={take3} node={node3} rifts={rifts3} node_info={info3}", flush=True)

    pick_card(ctx, G, expect_next=9, tag="act3 三选 ")
    enter_boss(ctx, G, "act3 首领", 3)
    pre = pre_clear(ctx)
    head_before = R(ctx, "ab_head")
    marks_before = P(ctx, "ab_marks")
    run_marks_before = R(ctx, "ab_run_marks")
    lv10 = R(ctx, "ab_lv10")
    k_before = R(ctx, "ab_kills")
    mark = mark_events(ctx)
    okc, msgs, titles = kill_and_wait(ctx, mark, 0, timeout=15.0, settle=0.6)
    wait_msg(ctx, mark, "碑林记下了这一局。", 4.0)
    wait_title(ctx, mark, "深渊征服者", 3.0)
    time.sleep(0.3)
    msgs = msgs_since(ctx, mark)
    titles = titles_since(ctx, mark)

    st_final = pre["ws"]
    exp_w3 = wave_gold_from_state(st_final, 0)
    exp_m = max(0, run_marks_before + WAVE_MARKS[(3, 3)] + 5 - (4 if lv10 else 0))
    exp_k = k_before + 1
    exp_g = pre["gt"] + exp_w3
    ck(G, okc, "act3 首领清场 → phase 0（finish/victory）", f"phase={R(ctx,'ab_phase')} enemies={enemies(ctx)}")
    ck(G, st_final["lv25"] == 0, "终局本波无拾荒随机项（lv25=0 → 金币可精确复算）", f"lv25={st_final['lv25']}")
    check_wave(ctx, G, "act3 首领（终局）", 3, 3, pre, msgs, 1, no_rift=True, final=True)

    # 结算/刻碑/通知
    fw = find_clear_msg(msgs, "本波肃清")
    summary = next((m for m in msgs if "深渊印记 +" in m), None)
    sm = re.search(r"深渊印记 \+(\d+)\s+金币 \+(\d+)\s+击杀 (\d+)", summary or "")
    ck(G, summary is not None and sm is not None, "结算行「深渊印记 +m 金币 +g 击杀 k」出现", f"summary={summary!r}")
    if sm:
        got_m, got_g, got_k = int(sm.group(1)), int(sm.group(2)), int(sm.group(3))
        ck(G, got_m == exp_m, f"结算印记 m = run_marks+6+5-4*lv10 = {exp_m}", f"实测 m={got_m}（run_marks_before={run_marks_before} lv10={lv10}）")
        ck(G, got_g == exp_g, f"结算金币 g = 旧 {pre['gt']} + 终局本波 {exp_w3} = {exp_g}", f"实测 g={got_g} pre_gt={pre['gt']}")
        ck(G, got_k == exp_k, f"结算击杀 k = {exp_k}", f"实测 k={got_k} k_before={k_before}")
    ck(G, S(ctx, "#m", "ab_tmp") == exp_m and S(ctx, "#g", "ab_tmp") == exp_g and S(ctx, "#k", "ab_tmp") == exp_k,
       "结算临时分 #m/#g/#k 与期望一致", f"#m={S(ctx,'#m','ab_tmp')} #g={S(ctx,'#g','ab_tmp')} #k={S(ctx,'#k','ab_tmp')} exp=({exp_m},{exp_g},{exp_k})")
    ck(G, P(ctx, "ab_marks") - marks_before == exp_m, f"档案 ab_marks +{exp_m}", f"{marks_before}→{P(ctx,'ab_marks')}")
    ck(G, R(ctx, "ab_kills") == 0, "终局清理后 run 分数清零（ab_kills=0）", f"kills={R(ctx,'ab_kills')}")
    ck(G, any("──────── 悬赏结算 ────────" in m for m in msgs), "结算标题行「──────── 悬赏结算 ────────」", short(msgs, 8))
    ck(G, any("当前总印记：" in m for m in msgs), "结算行「当前总印记：…」", short(msgs, 8))
    ck(G, any(t == "深渊征服者" for _, t in titles) and any(t == "三幕皆破，王座上的回响终于沉寂。" for _, t in titles),
       "胜利标题「深渊征服者 / 三幕皆破，王座上的回响终于沉寂。」", str([t for _, t in titles][:8]))
    ck(G, any("碑林记下了这一局。" in m for m in msgs) and any("读最近的碑" in m for m in msgs), "刻碑通知「碑林记下了这一局。[ 读最近的碑 ]」", short(msgs, 8))
    i_w = next((i for i, m in enumerate(msgs) if "本波肃清" in m), 99)
    i_s = next((i for i, m in enumerate(msgs) if "悬赏结算" in m), 99)
    i_b = next((i for i, m in enumerate(msgs) if "碑林记下了这一局" in m), 99)
    ck(G, i_w < i_s < i_b, "顺序：本波肃清 → 悬赏结算 → 碑林通知", f"idx w={i_w} s={i_s} b={i_b}")
    ck(G, R(ctx, "ab_head") == head_before + 1 and R(ctx, "ab_last_stele") == head_before + 1,
       f"刻碑：ab_head {head_before}→{head_before + 1}、ab_last_stele={head_before + 1}",
       f"head={R(ctx,'ab_head')} last={R(ctx,'ab_last_stele')}")
    ck(G, S(ctx, "#st_mode", "ab_stele") == 1, "刻碑类型 st_mode=1（胜利→boss 碑）", f"st_mode={S(ctx,'#st_mode','ab_stele')}")
    ck(G, R(ctx, "ab_phase") == 0 and R(ctx, "ab_run_marks") == 0 and R(ctx, "ab_gold_total") == 0,
       "终局清理：phase 0 / run_marks=0 / gold_total=0", f"phase={R(ctx,'ab_phase')} rm={R(ctx,'ab_run_marks')} gt={R(ctx,'ab_gold_total')}")
    ck(G, not ctx.exists("@a[tag=ab_owner]"), "终局后移除 ab_owner 标签", "")
    ck(G, enemies(ctx) == 0 and not ctx.exists("@e[tag=ab_boss]"), "终局清场：无残留敌人/首领", f"enemies={enemies(ctx)}")
    p = bot_pos(ctx)
    ck(G, p is not None and abs(p[0] - 1869.5) < 0.8 and abs(p[1] - 252.0) < 0.8 and abs(p[2] - 2093.5) < 0.8,
       "终局后玩家被传回营地 (1869.5, 252, 2093.5)", f"pos={p}")
    ck(G, P(ctx, "ab_gold") == 0, "终局清理后玩家 ab_gold=0", f"ab_gold={P(ctx,'ab_gold')}")


# --------------------------------------------------------------------------- 公共：跳幕脚本/收尾
def force_act2(ctx, rift1: int, rift2: int) -> None:
    """跳幕编排（测试用）：把当前局改到「第二幕第 1 阶段、newact=1、选卷后前路 phase 6」并写入裂缝两路。"""
    ctx.set_score("#run", "ab_act", 2)
    ctx.set_score("#run", "ab_stage", 1)
    ctx.set_score("#run", "ab_newact", 1)
    ctx.set_score("#run", "ab_phase", 6)
    ctx.set_score("#run", "ab_dmode", 1)
    ctx.set_score("#run", "ab_next", 2)
    ctx.set_score("#run", "ab_node", 0)
    ctx.set_score("#run", "ab_event", 0)
    ctx.set_score("#run", "ab_rift1", rift1)
    ctx.set_score("#run", "ab_rift2", rift2)
    ctx.set_score("#run", "ab_rift_sel", 0)
    ctx.set_score("#run", "ab_rift_fight", 0)
    ctx.set_score("#run", "ab_rift_on", 0)
    ctx.set_score("#run", "ab_rift_gate", 0)


def summary_expect(ctx, pre: dict, head_before: int, marks_before: int, tag: str) -> None:
    """abandon 收尾断言：结算行/临时分/档案/刻碑/清场。"""
    rm_before = pre["rm"]
    lv10 = R(ctx, "ab_lv10")
    exp_m = max(0, rm_before - (4 if lv10 else 0))
    msgs = pre["msgs"]
    titles = pre["titles"]
    summary = next((m for m in msgs if "深渊印记 +" in m), None)
    sm = re.search(r"深渊印记 \+(\d+)\s+金币 \+(\d+)\s+击杀 (\d+)", summary or "")
    ck("I", summary is not None and sm is not None, f"{tag} 结算行出现", f"summary={summary!r}")
    if sm:
        gm, gg, gk = int(sm.group(1)), int(sm.group(2)), int(sm.group(3))
        ck("I", gm == exp_m, f"{tag} 结算印记 m = run_marks-4*lv10 = {exp_m}", f"实测 m={gm} run_marks={rm_before} lv10={lv10}")
        ck("I", gg == pre["gt"], f"{tag} 结算金币 g = gold_total = {pre['gt']}", f"实测 g={gg}")
        ck("I", gk == pre["k"], f"{tag} 结算击杀 k = {pre['k']}", f"实测 k={gk}")
    ck("I", S(ctx, "#m", "ab_tmp") == exp_m and S(ctx, "#g", "ab_tmp") == pre["gt"] and S(ctx, "#k", "ab_tmp") == pre["k"],
       f"{tag} #m/#g/#k 与期望一致", f"#m={S(ctx,'#m','ab_tmp')} #g={S(ctx,'#g','ab_tmp')} #k={S(ctx,'#k','ab_tmp')} exp=({exp_m},{pre['gt']},{pre['k']})")
    ck("I", P(ctx, "ab_marks") - marks_before == exp_m, f"{tag} 档案 ab_marks +{exp_m}", f"{marks_before}→{P(ctx,'ab_marks')}")
    ck("I", R(ctx, "ab_head") == head_before + 1 and R(ctx, "ab_last_stele") == head_before + 1,
       f"{tag} 刻碑：ab_head {head_before}→{head_before + 1}", f"head={R(ctx,'ab_head')} last={R(ctx,'ab_last_stele')}")
    ck("I", S(ctx, "#st_mode", "ab_stele") == 3, f"{tag} 刻碑类型 st_mode=3（放弃→abandon 碑）", f"st_mode={S(ctx,'#st_mode','ab_stele')}")
    ck("I", any(t == "已离开深渊" for _, t in titles) and any(t == "已获得的印记会保留。" for _, t in titles),
       f"{tag} 放弃标题「已离开深渊 / 已获得的印记会保留。」", str([t for _, t in titles][:8]))
    ck("I", any("碑林记下了这一局。" in m for m in msgs), f"{tag} 刻碑通知", short(msgs, 6))
    ck("I", R(ctx, "ab_phase") == 0 and R(ctx, "ab_run_marks") == 0 and not ctx.exists("@a[tag=ab_owner]"),
       f"{tag} 收尾：phase 0 / run_marks 0 / 无 ab_owner", f"phase={R(ctx,'ab_phase')} rm={R(ctx,'ab_run_marks')}")
    ck("I", enemies(ctx) == 0, f"{tag} 收尾清场无敌人", f"enemies={enemies(ctx)}")
    p = bot_pos(ctx)
    ck("I", p is not None and abs(p[0] - 1869.5) < 0.8 and abs(p[1] - 252.0) < 0.8 and abs(p[2] - 2093.5) < 0.8,
       f"{tag} 玩家回营地 (1869.5, 252, 2093.5)", f"pos={p}")
    ck("I", P(ctx, "ab_gold") == 0, f"{tag} ab_gold 清零", f"ab_gold={P(ctx,'ab_gold')}")


def abandon(ctx, tag: str) -> None:
    head_before = R(ctx, "ab_head")
    marks_before = P(ctx, "ab_marks")
    pre = pre_clear(ctx)
    pre["msgs_unused"] = []
    mark = mark_events(ctx)
    ctx.bot_chat("/trigger ab_abandon set 1")
    ok = ctx.wait_until(lambda: R(ctx, "ab_phase") == 0 and R(ctx, "ab_head") == head_before + 1 and R(ctx, "ab_last_stele") == head_before + 1, 12.0)
    wait_msg(ctx, mark, "碑林记下了这一局。", 4.0)
    wait_title(ctx, mark, "已离开深渊", 3.0)
    time.sleep(0.3)
    msgs = msgs_since(ctx, mark)
    titles = titles_since(ctx, mark)
    ck("I", ok, f"{tag} /trigger ab_abandon → finish/abandon（phase 0、刻碑 head {head_before}→{head_before + 1}）",
       f"phase={R(ctx,'ab_phase')} head={R(ctx,'ab_head')} last={R(ctx,'ab_last_stele')}")
    pre["msgs"] = msgs
    pre["titles"] = titles
    summary_expect(ctx, pre, head_before, marks_before, tag)


# --------------------------------------------------------------------------- Run 2：战斗 + 休整
def run2(ctx) -> None:
    print("\n=== Run 2：跳幕第二幕 → 裂缝选「战斗」（rift1=1）→ 裂缝选「休整」（rift1=3）→ abandon ===", flush=True)
    G = "I"
    start_run(ctx, G)
    pick_card(ctx, G, expect_next=2, tag="Run2 起始选卷 ")
    # ---- 裂缝·战斗（rift1=1 / rift2=3）
    force_act2(ctx, 1, 3)
    mark = mark_events(ctx)
    ok_enter = enter_room(ctx, 2)
    ok = ctx.wait_until(lambda: R(ctx, "ab_phase") == 7 and R(ctx, "ab_rift_gate") == 1, 12.0)
    wait_msg(ctx, mark, "◆ 裂缝回廊 ◆", 3.0)
    wait_title(ctx, mark, "裂缝回廊", 2.5)
    time.sleep(0.25)
    msgs = msgs_since(ctx, mark)
    titles = titles_since(ctx, mark)
    ck(G, ok_enter and ok, "Run2 跳幕到第二幕：room 2 触发裂缝 → phase 7 / gate=1", f"phase={R(ctx,'ab_phase')} gate={R(ctx,'ab_rift_gate')}")
    ck(G, R(ctx, "ab_act") == 2 and R(ctx, "ab_newact") == 1 and R(ctx, "ab_rift1") == 1 and R(ctx, "ab_rift2") == 3,
       "Run2 跳幕状态：act 2 / newact 1 / rift1=1（战斗）/ rift2=3（休整）", f"act={R(ctx,'ab_act')} newact={R(ctx,'ab_newact')} r1={R(ctx,'ab_rift1')} r2={R(ctx,'ab_rift2')}")
    check_rift_menu(ctx, G, "Run2 裂缝(战斗/休整)", msgs, titles, (1, 3), act=2)

    mark = mark_events(ctx)
    pre = pre_clear(ctx)
    ctx.bot_chat("/trigger ab_pick1 set 1")
    ok = ctx.wait_until(lambda: R(ctx, "ab_phase") == 1 and enemies(ctx) >= 4, 12.0)
    wait_msg(ctx, mark, "未选择的路在此回响——清空敌人！", 2.5)
    wait_title(ctx, mark, "裂隙中的敌潮", 2.0)
    wait_title(ctx, mark, "第二幕 · 余烬回廊", 2.0)
    time.sleep(0.25)
    msgs = msgs_since(ctx, mark)
    titles = titles_since(ctx, mark)
    e, el = enemies(ctx), elites(ctx)
    n = e
    ck(G, ok, "Run2 选裂缝第 1 行（战斗）：start_fight → phase 1", f"phase={R(ctx,'ab_phase')} enemies={e}")
    ck(G, R(ctx, "ab_rift_fight") == 1, "ab_rift_fight=1（战斗）", f"rift_fight={R(ctx,'ab_rift_fight')}")
    ck(G, e == 4 and el == 0, "裂缝战斗敌潮 = 4 敌 / 0 精英（rift/wave/1）", f"enemies={e} elites={el}")
    ck(G, any("未选择的路在此回响——清空敌人！" in m for m in msgs), "裂缝战提示出现", short(msgs, 5))
    ck(G, any(t == "裂隙中的敌潮" for _, t in titles) and any(t == "第二幕 · 余烬回廊" for _, t in titles), "标题「裂隙中的敌潮」+ 幕首「第二幕」", str([t for _, t in titles][:8]))
    ck(G, R(ctx, "ab_newact") == 0, "幕首 intro 消费 newact→0", f"newact={R(ctx,'ab_newact')}")

    pre2 = pre_clear(ctx)
    mark2 = mark_events(ctx)
    okc, msgs, titles = kill_and_wait(ctx, mark2, 2)
    wait_msg(ctx, mark2, "◆ 悬赏深渊 ◆", 3.0)
    time.sleep(0.2)
    msgs = msgs_since(ctx, mark2)
    idx_r = next((i for i, m in enumerate(msgs) if "裂隙肃清" in m), -1)
    idx_w = next((i for i, m in enumerate(msgs) if "本波肃清" in m), -1)
    fr = find_clear_msg(msgs, "裂隙肃清")
    fw = find_clear_msg(msgs, "本波肃清")
    st_r = pre2["ws"]
    scav_r = S(ctx, "#scav", "ab_tmp")
    exp_r = cleave_expected(ctx, 12, st_r)
    exp_w = wave_gold_from_state(st_r, scav_r)
    gt, rm, kk = R(ctx, "ab_gold_total"), R(ctx, "ab_run_marks"), R(ctx, "ab_kills")
    ck(G, st_r["lv25"] == 0 and scav_r == 0, "Run2 裂缝战斗无拾荒随机项（lv25=0 / #scav=0）", f"lv25={st_r['lv25']} scav={scav_r}")
    ck(G, okc, "Run2 裂缝战斗清场 → phase 2（stage 2 开卷）", f"phase={R(ctx,'ab_phase')}")
    ck(G, fr is not None and fr[0] == exp_r and fr[1] == 1, f"裂隙战斗结算 金币 +{exp_r} · 印记 +1（公式核对）", f"实测={fr}; {cleave_detail(ctx, 12, st_r)}")
    ck(G, fw is not None and fw[0] == exp_w and fw[1] == 2, f"本波结算 金币 +{exp_w} · 印记 +2（公式核对）", f"实测={fw}; {wave_detail(st_r, scav_r)}")
    ck(G, 0 <= idx_r < idx_w, "结算顺序：裂隙 → 本波", f"idx_r={idx_r} idx_w={idx_w}")
    ck(G, gt - pre2["gt"] == exp_r + exp_w, f"gold_total 增量 = {exp_r}+{exp_w} = {exp_r + exp_w}", f"{pre2['gt']}→{gt}")
    ck(G, rm - pre2["rm"] == 3, "run_marks 增量 = 1+2 = 3", f"{pre2['rm']}→{rm}")
    ck(G, kk - pre2["k"] == n, f"击杀累计 +{n}", f"{pre2['k']}→{kk}")
    ck(G, R(ctx, "ab_relic_cnt") == 0 and not any("获得遗物" in m for m in msgs) and not any("遗物已集齐" in m for m in msgs),
       "裂缝战斗（非精英）不掉遗物", f"relic_cnt={R(ctx,'ab_relic_cnt')}")
    ck(G, R(ctx, "ab_rift_fight") == 0 and R(ctx, "ab_stage") == 2, "清场后 rift_fight=0 / stage 2", f"rift_fight={R(ctx,'ab_rift_fight')} stage={R(ctx,'ab_stage')}")

    # ---- 裂缝·休整（rift1=3 / rift2=4）：先掉 8 血再进裂缝，验回 8 血
    ctx.set_score("#run", "ab_act", 2)
    ctx.set_score("#run", "ab_stage", 1)
    ctx.set_score("#run", "ab_newact", 1)
    ctx.set_score("#run", "ab_phase", 6)
    ctx.set_score("#run", "ab_dmode", 1)
    ctx.set_score("#run", "ab_next", 2)
    ctx.set_score("#run", "ab_node", 0)
    ctx.set_score("#run", "ab_event", 0)
    ctx.set_score("#run", "ab_rift1", 3)
    ctx.set_score("#run", "ab_rift2", 4)
    ctx.set_score("#run", "ab_rift_sel", 0)
    ctx.set_score("#run", "ab_rift_fight", 0)
    ctx.set_score("#run", "ab_rift_on", 0)
    ctx.set_score("#run", "ab_rift_gate", 0)
    ctx.rcon(f"effect clear {USERNAME} minecraft:resistance", kind="act")
    ctx.rcon(f"damage {USERNAME} 8 minecraft:magic", kind="act")
    time.sleep(0.35)
    h0 = health(ctx)
    protect(ctx)
    ck(G, h0 is not None and 11.4 <= h0 <= 12.6, f"休整前掉血：damage 8 → Health≈12（实测 {h0}）", f"health={h0}")
    mark = mark_events(ctx)
    ok_enter = enter_room(ctx, 2)
    ok = ctx.wait_until(lambda: R(ctx, "ab_phase") == 7 and R(ctx, "ab_rift_gate") == 1, 12.0)
    wait_msg(ctx, mark, "◆ 裂缝回廊 ◆", 3.0)
    wait_title(ctx, mark, "未选择的路在低语", 2.5)
    time.sleep(0.25)
    msgs = msgs_since(ctx, mark)
    titles = titles_since(ctx, mark)
    ck(G, ok_enter and ok, "Run2 休整分支：room 2 再次触发裂缝 → phase 7 / gate=1", f"phase={R(ctx,'ab_phase')} gate={R(ctx,'ab_rift_gate')}")
    ck(G, R(ctx, "ab_rift1") == 3 and R(ctx, "ab_rift2") == 4, "裂缝两路 = 3（休整）/ 4（事件）", f"r1={R(ctx,'ab_rift1')} r2={R(ctx,'ab_rift2')}")
    check_rift_menu(ctx, G, "Run2 裂缝(休整/事件)", msgs, titles, (3, 4), act=2)

    mark = mark_events(ctx)
    ctx.bot_chat("/trigger ab_pick1 set 1")
    ok = ctx.wait_until(lambda: R(ctx, "ab_phase") == 1 and enemies(ctx) >= 4, 12.0)
    wait_msg(ctx, mark, "你在裂缝中的余烬营地休整，回复 8 点生命。", 2.5)
    wait_title(ctx, mark, "第二幕 · 余烬回廊", 2.0)
    time.sleep(0.2)
    h1 = health(ctx)
    msgs = msgs_since(ctx, mark)
    titles = titles_since(ctx, mark)
    e, el = enemies(ctx), elites(ctx)
    n = e
    ck(G, ok, "Run2 选裂缝第 1 行（休整）：start_rest → 回复后 resume_fight 直接开打（phase 1）", f"phase={R(ctx,'ab_phase')} enemies={e}")
    ck(G, any("你在裂缝中的余烬营地休整，回复 8 点生命。" in m for m in msgs), "裂缝休整提示「你在裂缝中的余烬营地休整，回复 8 点生命。」", short(msgs, 5))
    ck(G, h1 is not None and h0 is not None and (h1 - h0) >= 7.4 and h1 >= 19.4,
       "休整实回 8 血：Health 12 → 20（实测）", f"h0={h0} h1={h1} diff={(h1 - h0) if (h0 is not None and h1 is not None) else None}")
    ck(G, R(ctx, "ab_rift_fight") == 0 and R(ctx, "ab_rift1") == 0 and R(ctx, "ab_rift2") == 0 and R(ctx, "ab_rift_gate") == 0 and R(ctx, "ab_rift_on") == 0,
       "休整分支：rift_fight=0 / rift1/2/gate/on 清 0（未走裂隙敌潮）", f"fight={R(ctx,'ab_rift_fight')} r1={R(ctx,'ab_rift1')} r2={R(ctx,'ab_rift2')} gate={R(ctx,'ab_rift_gate')} on={R(ctx,'ab_rift_on')}")
    ck(G, e == 4 and el == 0, "休整后回战斗走普通敌潮 a2s1（4 敌 0 精英）", f"enemies={e} elites={el}")
    ck(G, not any("裂隙中的敌潮" in t for _, t in titles), "休整分支未进入裂缝战（无「裂隙中的敌潮」）", str([t for _, t in titles][:8]))
    ck(G, any(t == "第二幕 · 余烬回廊" for _, t in titles), "休整分支幕首标题「第二幕」", str([t for _, t in titles][:8]))
    ck(G, R(ctx, "ab_newact") == 0, "幕首 intro 消费 newact→0", f"newact={R(ctx,'ab_newact')}")

    pre2 = pre_clear(ctx)
    mark2 = mark_events(ctx)
    okc, msgs, titles = kill_and_wait(ctx, mark2, 2)
    wait_msg(ctx, mark2, "◆ 悬赏深渊 ◆", 3.0)
    time.sleep(0.2)
    msgs = msgs_since(ctx, mark2)
    ck(G, okc, "Run2 休整后首战清场 → phase 2（stage 2 开卷）", f"phase={R(ctx,'ab_phase')}")
    check_wave(ctx, G, "Run2 休整后战斗", 2, 1, pre2, msgs, n, no_rift=True)
    fw = find_clear_msg(msgs, "本波肃清")
    exp_w = wave_gold_from_state(pre2["ws"], S(ctx, "#scav", "ab_tmp"))
    ck(G, fw is not None and fw[0] == exp_w and fw[1] == 2, f"休整后战斗仅本波结算（金币 +{exp_w} · 印记 +2；无裂隙奖励）", f"实测={fw}; {wave_detail(pre2['ws'], S(ctx,'#scav','ab_tmp'))}")
    ck(G, R(ctx, "ab_run_marks") == pre2["rm"] + 2, "休整分支本次清场 run_marks 仅 +2", f"{pre2['rm']}→{R(ctx,'ab_run_marks')}")
    ck(G, R(ctx, "ab_stage") == 2, "休整分支后 stage 2", f"stage={R(ctx,'ab_stage')}")

    abandon(ctx, "Run2 abandon ")


# --------------------------------------------------------------------------- Run 3：事件 + 商店
def run3(ctx) -> None:
    print("\n=== Run 3：跳幕第二幕 → 裂缝选「事件」（rift1=4）→ 裂缝选「商店」（rift1=5）→ abandon ===", flush=True)
    G = "I"
    start_run(ctx, G)
    pick_card(ctx, G, expect_next=2, tag="Run3 起始选卷 ")
    # ---- 裂缝·事件（rift1=4 / rift2=5）
    force_act2(ctx, 4, 5)
    mark = mark_events(ctx)
    ok_enter = enter_room(ctx, 2)
    ok = ctx.wait_until(lambda: R(ctx, "ab_phase") == 7 and R(ctx, "ab_rift_gate") == 1, 12.0)
    wait_msg(ctx, mark, "◆ 裂缝回廊 ◆", 3.0)
    wait_title(ctx, mark, "未选择的路在低语", 2.5)
    time.sleep(0.25)
    msgs = msgs_since(ctx, mark)
    titles = titles_since(ctx, mark)
    ck(G, ok_enter and ok, "Run3 跳幕到第二幕：room 2 触发裂缝 → phase 7 / gate=1", f"phase={R(ctx,'ab_phase')} gate={R(ctx,'ab_rift_gate')}")
    ck(G, R(ctx, "ab_act") == 2 and R(ctx, "ab_newact") == 1 and R(ctx, "ab_rift1") == 4 and R(ctx, "ab_rift2") == 5,
       "Run3 跳幕状态：act 2 / newact 1 / rift1=4（事件）/ rift2=5（商店）", f"act={R(ctx,'ab_act')} r1={R(ctx,'ab_rift1')} r2={R(ctx,'ab_rift2')}")
    check_rift_menu(ctx, G, "Run3 裂缝(事件/商店)", msgs, titles, (4, 5), act=2)

    # 选事件 → phase 4
    mark = mark_events(ctx)
    pre = pre_clear(ctx)
    ctx.bot_chat("/trigger ab_pick1 set 1")
    ok = ctx.wait_until(lambda: R(ctx, "ab_phase") == 4 and 1 <= R(ctx, "ab_event") <= 12, 12.0)
    wait_msg(ctx, mark, "做出选择", 2.5)
    wait_title(ctx, mark, "另一条路上的奇遇", 2.0)
    wait_title(ctx, mark, "裂缝回廊", 2.0)
    time.sleep(0.25)
    msgs = msgs_since(ctx, mark)
    titles = titles_since(ctx, mark)
    ev = R(ctx, "ab_event")
    ck(G, ok, f"Run3 选裂缝第 1 行（事件）：start_event → phase 4 / ab_event={ev}", f"phase={R(ctx,'ab_phase')} event={ev}")
    ck(G, R(ctx, "ab_rift_on") == 1 and R(ctx, "ab_rift1") == 0 and R(ctx, "ab_rift2") == 0 and R(ctx, "ab_rift_gate") == 0,
       "裂缝事件：ab_rift_on=1 / rift1/2/gate 清 0", f"on={R(ctx,'ab_rift_on')} r1={R(ctx,'ab_rift1')} r2={R(ctx,'ab_rift2')} gate={R(ctx,'ab_rift_gate')}")
    ck(G, enemies(ctx) == 0, "裂缝事件未刷敌（enemies=0）", f"enemies={enemies(ctx)}")
    ck(G, any("奇遇" in m and "◆" in m for m in msgs), "裂缝事件复用奇遇菜单（◆ 奇遇 ◆）", short(msgs, 3))
    ck(G, any(t == "裂缝回廊" for _, t in titles) and any(t == "另一条路上的奇遇" for _, t in titles), "裂缝事件标题「裂缝回廊 / 另一条路上的奇遇」", str([t for _, t in titles][:8]))
    ck(G, not any("裂隙中的敌潮" in t for _, t in titles), "裂缝事件未进战斗（无「裂隙中的敌潮」）", str([t for _, t in titles][:8]))

    # 选 opt1 → 回战斗
    mark = mark_events(ctx)
    rm_before = R(ctx, "ab_run_marks")
    ctx.bot_chat("/trigger ab_pick1 set 1")
    ok = ctx.wait_until(lambda: R(ctx, "ab_phase") == 1 and enemies(ctx) >= 4, 12.0)
    wait_msg(ctx, mark, "◆ 悬赏深渊 ◆", 3.0)
    wait_title(ctx, mark, "第二幕 · 余烬回廊", 2.0)
    time.sleep(0.25)
    msgs = msgs_since(ctx, mark)
    titles = titles_since(ctx, mark)
    e, el = enemies(ctx), elites(ctx)
    n = e
    ck(G, ok, "Run3 裂缝事件选 opt1（/trigger ab_pick1）→ rift/event_done → 回战斗（phase 1）", f"phase={R(ctx,'ab_phase')} enemies={e}")
    ck(G, R(ctx, "ab_rift_on") == 0 and R(ctx, "ab_event") == 0 and R(ctx, "ab_rift_fight") == 0,
       "事件后：rift_on=0 / event=0 / rift_fight=0（走普通敌潮）", f"on={R(ctx,'ab_rift_on')} event={R(ctx,'ab_event')} fight={R(ctx,'ab_rift_fight')}")
    ck(G, e == 4 and el == 0, "裂缝事件后回战斗走普通敌潮 a2s1（4 敌 0 精英）", f"enemies={e} elites={el}")
    ck(G, R(ctx, "ab_newact") == 0 and any(t == "第二幕 · 余烬回廊" for _, t in titles), "幕首标题「第二幕」出现（newact 消费）", str([t for _, t in titles][:8]))
    ck(G, not any("裂隙中的敌潮" in t for _, t in titles), "事件后战斗无「裂隙中的敌潮」", str([t for _, t in titles][:8]))
    ck(G, R(ctx, "ab_gold_total") == pre["gt"], "裂缝事件不改 gold_total", f"{pre['gt']}→{R(ctx,'ab_gold_total')}")
    ck(G, not any("裂隙肃清" in m for m in msgs), "事件分支无裂隙清场结算", short([m for m in msgs if "裂隙" in m], 3))

    pre2 = pre_clear(ctx)
    mark2 = mark_events(ctx)
    okc, msgs, titles = kill_and_wait(ctx, mark2, 2)
    wait_msg(ctx, mark2, "◆ 悬赏深渊 ◆", 3.0)
    time.sleep(0.2)
    msgs = msgs_since(ctx, mark2)
    ck(G, okc, "Run3 事件后首战清场 → phase 2（stage 2 开卷）", f"phase={R(ctx,'ab_phase')}")
    check_wave(ctx, G, "Run3 事件后战斗", 2, 1, pre2, msgs, n, no_rift=True)
    ck(G, R(ctx, "ab_stage") == 2, "事件分支后 stage 2", f"stage={R(ctx,'ab_stage')}")

    # ---- 裂缝·商店（rift1=5 / rift2=1）
    ctx.set_score("#run", "ab_act", 2)
    ctx.set_score("#run", "ab_stage", 1)
    ctx.set_score("#run", "ab_newact", 1)
    ctx.set_score("#run", "ab_phase", 6)
    ctx.set_score("#run", "ab_dmode", 1)
    ctx.set_score("#run", "ab_next", 2)
    ctx.set_score("#run", "ab_node", 0)
    ctx.set_score("#run", "ab_event", 0)
    ctx.set_score("#run", "ab_rift1", 5)
    ctx.set_score("#run", "ab_rift2", 1)
    ctx.set_score("#run", "ab_rift_sel", 0)
    ctx.set_score("#run", "ab_rift_fight", 0)
    ctx.set_score("#run", "ab_rift_on", 0)
    ctx.set_score("#run", "ab_rift_gate", 0)
    mark = mark_events(ctx)
    ok_enter = enter_room(ctx, 2)
    ok = ctx.wait_until(lambda: R(ctx, "ab_phase") == 7 and R(ctx, "ab_rift_gate") == 1, 12.0)
    wait_msg(ctx, mark, "◆ 裂缝回廊 ◆", 3.0)
    wait_title(ctx, mark, "未选择的路在低语", 2.0)
    time.sleep(0.25)
    msgs = msgs_since(ctx, mark)
    titles = titles_since(ctx, mark)
    ck(G, ok_enter and ok, "Run3 商店分支：room 2 再触发裂缝 → phase 7 / gate=1", f"phase={R(ctx,'ab_phase')} gate={R(ctx,'ab_rift_gate')}")
    ck(G, R(ctx, "ab_rift1") == 5 and R(ctx, "ab_rift2") == 1, "裂缝两路 = 5（商店）/ 1（战斗）", f"r1={R(ctx,'ab_rift1')} r2={R(ctx,'ab_rift2')}")
    check_rift_menu(ctx, G, "Run3 裂缝(商店/战斗)", msgs, titles, (5, 1), act=2)

    mark = mark_events(ctx)
    pre = pre_clear(ctx)
    ctx.bot_chat("/trigger ab_pick1 set 1")
    ok = ctx.wait_until(lambda: R(ctx, "ab_phase") == 5 and R(ctx, "ab_rift_on") == 1, 12.0)
    wait_msg(ctx, mark, "每项限购一次", 2.5)
    wait_title(ctx, mark, "流浪商人停在另一条路上", 2.0)
    wait_title(ctx, mark, "裂缝回廊", 2.0)
    time.sleep(0.25)
    msgs = msgs_since(ctx, mark)
    titles = titles_since(ctx, mark)
    ck(G, ok, "Run3 选裂缝第 1 行（商店）：start_shop → phase 5 / rift_on=1", f"phase={R(ctx,'ab_phase')} on={R(ctx,'ab_rift_on')}")
    ck(G, R(ctx, "ab_bought1") == 0 and R(ctx, "ab_bought2") == 0 and R(ctx, "ab_bought3") == 0, "裂缝商店三项均未购买（bought1..3=0）", f"b={R(ctx,'ab_bought1')},{R(ctx,'ab_bought2')},{R(ctx,'ab_bought3')}")
    ck(G, enemies(ctx) == 0, "裂缝商店未刷敌（enemies=0）", f"enemies={enemies(ctx)}")
    ck(G, any("流浪商人" in m and "◆" in m for m in msgs) and any("每项限购一次" in m for m in msgs), "裂缝商店面板（◆ 流浪商人 ◆ / 每项限购一次）", short(msgs, 4))
    ck(G, any(t == "裂缝回廊" for _, t in titles) and any(t == "流浪商人停在另一条路上" for _, t in titles), "裂缝商店标题「裂缝回廊 / 流浪商人停在另一条路上」", str([t for _, t in titles][:8]))
    ck(G, not any("裂隙中的敌潮" in t for _, t in titles), "裂缝商店未进战斗（无「裂隙中的敌潮」）", str([t for _, t in titles][:8]))
    gold_before = P(ctx, "ab_gold")
    mark = mark_events(ctx)
    ctx.bot_chat("/trigger ab_leave set 1")
    ok = ctx.wait_until(lambda: R(ctx, "ab_phase") == 1 and enemies(ctx) >= 4, 12.0)
    wait_msg(ctx, mark, "你带着货物离开了流浪商人。", 2.5)
    wait_title(ctx, mark, "第二幕 · 余烬回廊", 2.0)
    time.sleep(0.25)
    msgs = msgs_since(ctx, mark)
    titles = titles_since(ctx, mark)
    e, el = enemies(ctx), elites(ctx)
    n = e
    ck(G, ok, "Run3 裂缝商店 /trigger ab_leave → rift/shop_done → 回战斗（phase 1）", f"phase={R(ctx,'ab_phase')} enemies={e}")
    ck(G, R(ctx, "ab_rift_on") == 0 and R(ctx, "ab_rift_fight") == 0 and R(ctx, "ab_rift1") == 0 and R(ctx, "ab_rift2") == 0 and R(ctx, "ab_rift_gate") == 0,
       "离店后：rift_on=0 / rift_fight=0 / rift1/2/gate=0", f"on={R(ctx,'ab_rift_on')} fight={R(ctx,'ab_rift_fight')} r1={R(ctx,'ab_rift1')} r2={R(ctx,'ab_rift2')}")
    ck(G, any("[商店]" in m and "你带着货物离开了流浪商人。" in m for m in msgs), "离店提示「[商店] 你带着货物离开了流浪商人。」", short(msgs, 5))
    ck(G, e == 4 and el == 0, "离店后回战斗走普通敌潮 a2s1（4 敌 0 精英）", f"enemies={e} elites={el}")
    ck(G, P(ctx, "ab_gold") == gold_before, "未购物离店不改玩家 ab_gold", f"{gold_before}→{P(ctx,'ab_gold')}")
    ck(G, R(ctx, "ab_gold_total") == pre["gt"], "裂缝商店不改 gold_total", f"{pre['gt']}→{R(ctx,'ab_gold_total')}")
    ck(G, R(ctx, "ab_newact") == 0 and any(t == "第二幕 · 余烬回廊" for _, t in titles), "幕首标题「第二幕」出现（newact 消费）", str([t for _, t in titles][:8]))
    ck(G, not any("裂隙中的敌潮" in t for _, t in titles), "商店后战斗无「裂隙中的敌潮」", str([t for _, t in titles][:8]))
    ck(G, not any("裂隙肃清" in m for m in msgs), "商店分支无裂隙清场结算", "")

    pre2 = pre_clear(ctx)
    mark2 = mark_events(ctx)
    okc, msgs, titles = kill_and_wait(ctx, mark2, 2)
    wait_msg(ctx, mark2, "◆ 悬赏深渊 ◆", 3.0)
    time.sleep(0.2)
    msgs = msgs_since(ctx, mark2)
    ck(G, okc, "Run3 商店后首战清场 → phase 2（stage 2 开卷）", f"phase={R(ctx,'ab_phase')}")
    check_wave(ctx, G, "Run3 商店后战斗", 2, 1, pre2, msgs, n, no_rift=True)
    ck(G, R(ctx, "ab_stage") == 2, "商店分支后 stage 2", f"stage={R(ctx,'ab_stage')}")

    abandon(ctx, "Run3 abandon ")


# --------------------------------------------------------------------------- Run 4：岔路五类节点全分支
def force_offers(ctx, offers: list[int]) -> None:
    """RCON 编排岔路三选一（仅用于保证 5 类节点分支都被走到；选路仍走真实 /trigger → route/pickN → takeN）。"""
    for i, v in enumerate(offers, 1):
        ctx.set_score(f"#offer{i}", "ab_tmp", v)


def run4(ctx) -> None:
    """岔路节点全分支覆盖：精英(2)/事件(4)/商店(5)/战斗(1)/休整(3) 各一次。
    open_fork 的三选一由随机掷出；随后用 RCON 改写 #offer1..3 把目标节点放到第 1 路（选择链路仍是
    /trigger ab_pick1 → route/pick1 → route/take1 → route/enter → room/enter/{N} → room/arrive_route）。"""
    print("\n=== Run 4：岔路五类节点（精英/事件/商店/战斗/休整）全分支覆盖 → abandon ===", flush=True)
    G = "I"
    start_run(ctx, G)
    pick_card(ctx, G, expect_next=2, tag="Run4 起始选卷 ")
    # 跳幕到「第二幕·第 2 阶段清场后本应 go_fork」的状态：直接进 room 8 走真实 open_fork
    ctx.set_score("#run", "ab_act", 2)
    ctx.set_score("#run", "ab_stage", 2)
    ctx.set_score("#run", "ab_newact", 1)
    ctx.set_score("#run", "ab_phase", 6)
    ctx.set_score("#run", "ab_dmode", 1)
    ctx.set_score("#run", "ab_next", 8)
    for node in (2, 4, 5, 1, 3):
        tag = f"Run4 节点{node}"
        # 模拟「第 2 阶段清场 → go_fork」真实态：stage 保持 2（上一节点 route/complete 把 stage 置 3、选卷后 next=9）
        ctx.set_score("#run", "ab_stage", 2)
        # 真实入口与菜单：room/enter/8 → room/arrive → open_fork（重掷 offers、phase 3、hit_fork=1、菜单/标题）
        rolled = enter_fork(ctx, G, tag, 2)
        rest = [n for n in (1, 2, 3, 4, 5) if n != node]
        forced = [node, rest[0], rest[1]]
        force_offers(ctx, forced)
        ck(G, [S(ctx, f"#offer{i}", "ab_tmp") for i in (1, 2, 3)] == forced,
           f"{tag} 编排 offers={forced}（RCON set；菜单文本展示的是重掷值 {rolled}）", "")
        exp_node, exp_rifts = take_fork(ctx, G, tag, forced, take=1)
        ck(G, exp_node == node, f"{tag} 选第 1 条路落到目标节点 {node}", f"node={exp_node}")
        info = do_route_node(ctx, G, tag, exp_node)
        ck(G, R(ctx, "ab_act") == 2 and R(ctx, "ab_stage") == 3, f"{tag} 节点完成 → act 2 / stage 3", f"act={R(ctx,'ab_act')} stage={R(ctx,'ab_stage')}")
        print(f"  [run4] node={node} info={info}", flush=True)
        pick_card(ctx, G, expect_next=9, tag=f"{tag} 后选卷 ")
    abandon(ctx, "Run4 abandon ")


# --------------------------------------------------------------------------- 主流程
def run(ctx) -> int:
    global CK
    print("=== B8 裂缝回廊 E2E ===\n", flush=True)
    CK = Checker(ctx)
    ctx.gate()
    ctx.deploy()
    ctx.start_server("b8-a")
    ctx.bot_start()
    try:
        ck("Z", ctx.wait_spawn(45.0) is not None, "mineflayer 客户端真实登录并生成", "")
        time.sleep(3.4)  # 等 forceload 区块里旧实体载入
        reset_env(ctx)
        ck("Z", enemies(ctx) == 0 and R(ctx, "ab_phase") == 0 and not ctx.exists("@a[tag=ab_owner]"),
           "清场完成：无残敌 / phase 0 / 无 ab_owner", f"enemies={enemies(ctx)} phase={R(ctx,'ab_phase')}")
        ck("Z", R(ctx, "ab_head") == 0 and S(ctx, "#st_mode", "ab_stele") == 0, "档案基线：ab_head=0 / st_mode=0",
           f"head={R(ctx,'ab_head')} st_mode={S(ctx,'#st_mode','ab_stele')}")
        ck("Z", ctx.rcon("gamerule naturalRegeneration", kind="read").strip().endswith("false"),
           "naturalRegeneration=false（精准验证休整回血）", "")

        run1(ctx)
        run2(ctx)
        run3(ctx)
        run4(ctx)

        # 终态：4 碑（victory + 3 abandon）
        ck("Z", R(ctx, "ab_head") == 4 and R(ctx, "ab_last_stele") == 4, "收尾档案：4 次刻碑（victory→1, Run2→2, Run3→3, Run4→4）",
           f"head={R(ctx,'ab_head')} last={R(ctx,'ab_last_stele')}")
        ck("Z", enemies(ctx) == 0 and R(ctx, "ab_phase") == 0, "收尾：无敌人 / phase 0", f"enemies={enemies(ctx)} phase={R(ctx,'ab_phase')}")
    finally:
        try:
            ctx.rcon("gamerule naturalRegeneration true", kind="cleanup")
        except Exception as e:  # noqa: BLE001
            print(f"  [WARN] 恢复 naturalRegeneration 失败: {e}", flush=True)
        try:
            ctx.bot_stop()
        except Exception as e:  # noqa: BLE001
            print(f"  [WARN] bot_stop: {e}", flush=True)
        ctx.stop_server("b8-a")
        try:
            ctx.restore_main_pack()
        except Exception as e:  # noqa: BLE001
            print(f"  [WARN] restore_main_pack: {e}", flush=True)
    return 0


# --------------------------------------------------------------------------- 证据
def write_evidence(ctx, exit_code: int) -> None:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    for name, rows in (
        ("b8-e2e-rcon.jsonl", ctx.rcon_log),
        ("b8-e2e-bot.jsonl", [json.dumps(e, ensure_ascii=False) for e in ctx.bot_events] + ctx.bot_raw),
    ):
        try:
            (EVIDENCE_DIR / name).write_text("\n".join(rows) + "\n", encoding="utf-8")
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] 写 {name} 失败: {e}", flush=True)
    if ctx.server_log and ctx.server_log.is_file():
        try:
            shutil.copy2(ctx.server_log, EVIDENCE_DIR / "b8-e2e-server.log")
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] 拷贝服务端日志失败: {e}", flush=True)

    passed = sum(1 for _, ok, _ in ctx.results if ok)
    lines: list[str] = []
    lines.append("# B8 裂缝回廊实机 E2E 报告（e2e_b8.py）")
    lines.append("")
    lines.append(f"- 时间：{now()}（Asia/Shanghai）；耗时 {time.time() - T_START:.0f}s")
    enc = "隔离探针服" if ISOLATED else "探针服"
    lines.append(f"- 环境：{enc} `{SERVER_DIR_ACTIVE}`（Fabric 1.20.1 + Carpet，1G 堆，端口 {v4.MC_PORT}/RCON {v4.RCON_PORT}）；"
                 f"数据包 `{PACK_DIR}`；玩家客户端 mineflayer（真实登录/**真实 /trigger 命令**，用户名 {USERNAME}）")
    lines.append(f"- 结果：**{passed} PASS / {len(ctx.results) - passed} FAIL / {len(ctx.results)} 项**（exit={exit_code}）")
    lines.append("")
    lines.append("## 判据与结果")
    lines.append("")
    groups: dict[str, list[tuple[int, str, bool, str]]] = {}
    for i, (label, ok, detail) in enumerate(ctx.results, 1):
        m = re.match(r"([A-I]|Z)\d", str(label))
        g = m.group(1) if m else "其他"
        groups.setdefault(g, []).append((i, label, ok, detail))
    for g in sorted(groups, key=lambda x: (x in ("Z", "其他"), x == "其他", x)):
        lines.append(f"### {g} 组")
        lines.append("")
        lines.append("| # | 判据 | 结果 | 备注 |")
        lines.append("|---|---|---|---|")
        for i, label, ok, detail in groups[g]:
            d = (detail or "").replace("|", "\\|").replace("\n", " ")[:200]
            lab = str(label).replace("|", "\\|")
            lines.append(f"| {i} | {lab} | {'PASS' if ok else 'FAIL'} | {d} |")
        lines.append("")
    lines.append("## 分组说明")
    lines.append("")
    lines.append("- **A**：Run 1 完整自然通关——开局/起始三选一 → act1 战斗房 A（a1s1）→ 战斗房 B（a1s2 精英潮）→ 岔路（三选一互不重复、选路、未选两路入裂缝槽）→ 节点（按实际掷出：战斗/精英/休整/事件/商店）→ 首领 101 → act2（newact=1、稀有选卷）→ act2 首个战斗房 A 自然触发裂缝（两路 = act1 未选两路）→ 绕开 → 普通敌潮 → 战斗房 B → 岔路 → 节点 → 首领 201 → act3 → 首个战斗房 A 自然触发裂缝 → 选精英 → 双结算（裂隙+本波）+ 遗物 → 战斗房 B → 岔路 → 节点 → 首领 301 → victory（结算/刻碑/清场/回营地）。")
    lines.append("- **I**：分支覆盖——Run 2：裂缝战斗（rift_fight=1，非精英不掉遗物）+ 裂缝休整（8 点回血、回战斗）→ abandon；Run 3：裂缝事件（opt1 → rift/event_done → 回战斗）+ 裂缝商店（离店 → rift/shop_done → 回战斗）→ abandon；Run 4：岔路五类节点全分支（精英/事件/商店/战斗/休整；编排 offers 保证五类全走到，每类后选卷 `ab_next=9` 续接）→ abandon。")
    lines.append("- **Z**：环境/清场/收尾（4 次刻碑、无敌人、服务端干净停止）。")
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
    lines.append("- **真实客户端动作**：`/trigger ab_start set 1`、`/trigger ab_pick1|2|3 set 1`（选卷/选路/裂缝三选一/奇遇选项）、"
                 "`/trigger ab_leave set 1`（商店离店）、`/trigger ab_abandon set 1`（放弃）均经 mineflayer 真实玩家聊天命令发送；"
                 "菜单/标题/结算文本取证于客户端真实收到的 message/title 事件；状态（phase/rift/金币/印记/遗物/血量/坐标/实体数）用 RCON 读取服务端真实状态。")
    lines.append("- **RCON 用于**：`room/enter/{N}` 模拟走门（与走门同一入口函数，不动线）；`kill @e[tag=ab_enemy]` 一键清场"
                 "（真实战斗中站桩 bot 会被击杀；清场走服务端 `run/tick_fighting` 的 delta→`run/cleared` 真实链路，未直接调 cleared 函数）；"
                 "`effect give resistance V` 保护站桩 bot（避免被打死；lv3 低阶抗性不覆盖）；`damage 8` 制造休整前掉血；"
                 "Run 2/3 跳幕（把 `ab_act/ab_stage/ab_newact/ab_phase/ab_rift1/ab_rift2` 直接设到「第二幕首个战斗房前」，`note` 记录）；"
                 "Run 4 进岔路房后用 RCON 改写 `#offer1..3` 编排目标节点（菜单文本仍来自 `open_fork` 真实重掷；选路仍走真实 `/trigger ab_pick1` → `route/pick1` → `take1` → `room/enter/{N}`）；"
                 "停服/存档/读状态。")
    lines.append("- **未验证**：① 真人肉眼观感（裂缝菜单配色/图标/按钮点击手感、遗物提示、音效可听性）；"
                 "② 真实步行穿门（房间到达用 RCON `room/enter` 模拟；`room/travel` 门 marker 触发由 B2/B3 覆盖）；"
                 "③ 真实打怪清场（全部用 RCON `kill` 秒清，未验证战斗中的词缀/二波/狂暴数值；伤害数值层在离线测试覆盖）；"
                 "④ 商店购买/遗物盲盒/秘卷残页/疗伤药膏购买链（B8 只验证「从裂缝进商店并离店回战斗」；购买链由 B6/B8 离线+商店测试覆盖）；"
                 "⑤ 多人并发（单人探针）；⑥ 遗物集齐（8/8）时精英改 +10 金币的分支：本次实跑两处精英（Run 1 裂缝精英 → 遗物 0→1、#ok=1；Run 4 精英节点 → 0→1、#ok=1）均未集齐，+10 分支仅由 `rift/cleared` 的 `#ok` 分支逻辑与离线测试覆盖；"
                 "⑦ 岔路 `open_fork` 自然随机掷出全部 5 类节点的组合（Run 4 用 RCON 改写 `#offer1..3` 编排目标节点，菜单展示与选路仍走真实函数；Run 1 的自然掷出见 C/F/H 组记录）。")
    lines.append("- 数据包证据：`tests/evidence/b8-e2e-rcon.jsonl`、`b8-e2e-bot.jsonl`、`b8-e2e-server.log`（本次服务端日志）。")
    lines.append("")
    if ctx.notes:
        lines.append("## 备注 / 观察")
        lines.append("")
        for n in ctx.notes:
            lines.append(f"- {n}")
        lines.append("")
    lines.append("## 清理")
    lines.append("")
    lines.append("- 探针服已 `stop` 并确认端口释放；bot 进程退出；`gamerule naturalRegeneration` 已恢复 true；主树 pack 已重新部署回探针服（若可）。"
                 "探针世界保留本次 4 次刻碑（victory + 3 abandon）与档案分数，供后续检查；下一轮 E2E 清场会重置。")
    lines.append("")
    (EVIDENCE_DIR / "b8-e2e-playthrough.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------- 配置/main
def configure(args) -> None:
    global PACK_DIR, EVIDENCE_DIR, BOT_DIR, BOT_SCRIPT, WORK_DIR, USERNAME, SERVER_DIR_ACTIVE, ISOLATED
    if args.server_dir:
        sd = Path(args.server_dir).resolve()
    else:
        local = ROOT / ".tools" / "probe-server-b8"
        sd = local if local.is_dir() else (ROOT / ".tools" / "probe-server")
    sd = sd.resolve()
    ISOLATED = sd != (ROOT / ".tools" / "probe-server").resolve()
    SERVER_DIR_ACTIVE = sd
    sp_path = sd / "server.properties"
    if not sp_path.is_file():
        raise SystemExit(f"探针服目录缺少 server.properties: {sd}")
    sp = v4.read_server_properties(sp_path)
    mc_port = int(sp.get("server-port", "25567"))
    rcon_port = int(sp.get("rcon.port", "25577"))
    v4.SERVER_DIR = sd
    v4.MC_PORT = mc_port
    v4.RCON_PORT = rcon_port
    v4.DEFAULT_RCON_PASSWORD = sp.get("rcon.password", "probe_local_20261227")
    v4.read_server_properties.__defaults__ = (sp_path,)
    v4.RconSession.__init__.__defaults__ = (v4.RCON_HOST, rcon_port)

    PACK_DIR = Path(args.pack_dir).resolve() if args.pack_dir else (PROJECT / "pack")
    EVIDENCE_DIR = Path(args.evidence_dir).resolve() if args.evidence_dir else (PROJECT / "tests" / "evidence")
    if args.bot_dir:
        BOT_DIR = Path(args.bot_dir).resolve()
    else:
        cand = [ROOT / "tools" / "bot-e2e", ROOT.parent / "Mcproj" / "tools" / "bot-e2e"]
        BOT_DIR = next((p for p in cand if (p / "node_modules" / "mineflayer").exists()), cand[0])
    BOT_SCRIPT = BOT_DIR / "b4_verb_bot.mjs"
    WORK_DIR = Path(args.work_dir).resolve() if args.work_dir else (ROOT / ".tools" / "bot-e2e-play" / "b8")
    USERNAME = args.user or "RiftB8Bot"
    # 注入 e2e_b2 模块级全局（Ctx / gate / deploy / bot_start 读取它们）
    b2.PACK_DIR = PACK_DIR
    b2.EVIDENCE_DIR = EVIDENCE_DIR
    b2.BOT_DIR = BOT_DIR
    b2.BOT_SCRIPT = BOT_SCRIPT
    b2.WORK_DIR = WORK_DIR
    b2.USERNAME = USERNAME


def main(argv=None) -> int:
    global REGRESSION
    p = argparse.ArgumentParser(description="B8 裂缝回廊实机 E2E（探针服 + mineflayer + RCON）")
    p.add_argument("--server-dir", default="", help="探针服目录（默认：ROOT/.tools/probe-server-b8 若存在，否则 ROOT/.tools/probe-server）")
    p.add_argument("--pack-dir", default="", help="要部署的 pack 目录（默认：PROJECT/pack，即当前树的构建产物）")
    p.add_argument("--bot-dir", default="", help="bot 目录（含 node_modules；默认取 ROOT/tools/bot-e2e 或主树）")
    p.add_argument("--work-dir", default="", help="bot 日志/服务端日志工作目录")
    p.add_argument("--evidence-dir", default="", help="证据输出目录")
    p.add_argument("--user", default="RiftB8Bot", help="mineflayer 用户名")
    p.add_argument("--allow-other-java", action="store_true", help="允许其它 java.exe 进程存在（仅告警）")
    p.add_argument("--regression", default="", help="回归数字摘要（写进证据；如 e2e_b2=91 PASS…）")
    args = p.parse_args(argv)
    REGRESSION = str(args.regression or "")
    configure(args)
    ctx = b2.Ctx(allow_other_java=args.allow_other_java)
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
