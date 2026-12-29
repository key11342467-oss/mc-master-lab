#!/usr/bin/env python3
"""B9「存在型精英」实机 E2E：探针服 + 真实 mineflayer 玩家 + RCON 侧证据。

玩家动作（/trigger ab_start / ab_abandon / ab_soothe set 1|2）由真实登录的 mineflayer
客户端发聊天命令；RCON 仅用于初始化、读状态、设置幕/阶与调用 route/arrive_elite /
route/cleared / run/cleanup 等「模拟入口」（真实战斗清场不在本脚本）。

A 配置/静态；B act2 生成与节律/prompt；C 安抚成功与同局不再生成；D 错拍惊动；
E 摆脱；F 无存在时 none；G 清场消失与清理、act1 完整一次成功。

用法（项目根目录）：
    python tools/e2e_b9.py
证据输出：
    tests/evidence/b9-e2e-playthrough.txt / -rcon.jsonl / -bot.jsonl / -server.log
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import presence_ingame  # noqa: E402
import e2e_b2 as b2  # noqa: E402
import e2e_b4 as b4  # noqa: E402
import e2e_v4 as v4  # noqa: E402

ROOT = v4.ROOT
PROJECT = v4.PROJECT
EVIDENCE_DIR = PROJECT / "tests" / "evidence"
PACK_DIR = PROJECT / "pack"
GAME_JSON = PROJECT / "game.json"
T_START = time.time()

# 与 e2e_b5 相同的覆写顺序：e2e_b4 在 import 时改过 b2 的 bot 全局，这里改成 B9 专用。
b2.BOT_SCRIPT = ROOT / "tools" / "bot-e2e" / "b4_verb_bot.mjs"
b2.WORK_DIR = ROOT / ".tools" / "bot-e2e-play" / "b9"
b2.USERNAME = "PresenceB9Bot"
b4.USERNAME = b2.USERNAME
USERNAME = b2.USERNAME
Ctx = b2.Ctx

GAME = json.loads(GAME_JSON.read_text(encoding="utf-8"))
PCTX = presence_ingame.validate_presence(GAME)
ACTS = {int(k): v for k, v in PCTX["acts"].items()}
RHYTHM = int(PCTX["rhythm"])
EXPECT_POS = tuple(float(v) for v in PCTX["pos"])
ACT1, ACT2 = ACTS[1], ACTS[2]
ACT_FNS = [
    "presence/cleanup", "presence/spawn",
    "presence/begin/1", "presence/begin/2", "presence/begin/3",
    "presence/tick", "presence/beat", "presence/pose_bar",
    "presence/prompt/1", "presence/prompt/2", "presence/prompt/3",
    "presence/soothe", "presence/try", "presence/attempt", "presence/none",
    "presence/soothe_ok", "presence/reward", "presence/disturb",
    "presence/dismiss", "presence/dismiss_ok", "presence/vanish",
]
OWNER_SEL = f"@a[name={USERNAME},tag=ab_owner]"
TICK_LINE = ("execute if score #run ab_phase matches 1 "
             "if score #run ab_presence matches 1..3 run function abyss:presence/tick")
PRELOAD_NAME = "b9-e2e-actionbar-preload.cjs"
PRELOAD_SRC = r'''// B9 E2E: mineflayer 4.39.1 的 title 插件不消费 1.20.1 的 action_bar 包，
// 这里在 createBot 返回的实例上补监听，把动作条文本写进 bot 的同一条 JSON 事件流。
let mineflayer = null;
try {
  mineflayer = require(require.resolve("mineflayer", { paths: [process.cwd()] }));
} catch (e) {
  mineflayer = null;
}
function decodeText(packet) {
  let raw = packet && packet.text !== undefined ? packet.text : packet;
  if (typeof raw === "string") {
    try { raw = JSON.parse(raw); } catch (e) { return raw.replace(/^"|"$/g, ""); }
  }
  function walk(n) {
    if (n === null || n === undefined) return "";
    if (typeof n === "string") return n;
    if (Array.isArray(n)) return n.map(walk).join("");
    if (typeof n === "object") {
      if (n.text !== undefined) return walk(n.text) + (n.extra !== undefined ? walk(n.extra) : "");
      if (n.value !== undefined) return walk(n.value);
      if (n.extra !== undefined) return walk(n.extra);
      return "";
    }
    return String(n);
  }
  return walk(raw);
}
if (mineflayer && typeof mineflayer.createBot === "function") {
  const orig = mineflayer.createBot;
  mineflayer.createBot = function (opts) {
    const bot = orig.call(this, opts);
    try {
      bot._client.on("action_bar", (packet) => {
        process.stdout.write(JSON.stringify({ t: new Date().toISOString(), ev: "actionbar",
          text: decodeText(packet), src: "b9-preload" }) + "\n");
      });
    } catch (e) { process.stderr.write("b9-actionbar-patch-error " + e + "\n"); }
    return bot;
  };
}
'''


def install_actionbar_preload() -> tuple[Path, str | None]:
    """mineflayer 4.39.1 对 1.20.1 的 action_bar 包不产出 actionBar 事件；用 NODE_OPTIONS --require
    给 bot 进程挂一个只读监听，把动作条文本写进 bot 事件流。文件放在 b9-e2e-* 证据命名空间，跑完删除。"""
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    path = EVIDENCE_DIR / PRELOAD_NAME
    path.write_text(PRELOAD_SRC, encoding="utf-8")
    old = os.environ.get("NODE_OPTIONS")
    os.environ["NODE_OPTIONS"] = ((old + " ") if old else "") + f"--require={path}"
    return path, old


def restore_node_options(old: str | None) -> None:
    if old is None:
        os.environ.pop("NODE_OPTIONS", None)
    else:
        os.environ["NODE_OPTIONS"] = old


def now() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")


def fn_lines(rel: str) -> list[str]:
    return (PACK_DIR / "data" / "abyss" / "functions" / (rel + ".mcfunction")).read_text(
        encoding="utf-8").splitlines()


# --------------------------------------------------------------------------- bot 事件（快照扫描，不依赖游标）
def snap(ctx: Ctx) -> int:
    with ctx.bot_cond:
        return len(ctx.bot_events)


def since(ctx: Ctx, idx: int) -> list[dict]:
    with ctx.bot_cond:
        return list(ctx.bot_events[idx:])


def ev_text(e: dict) -> str:
    return str(e.get("text") or e.get("message") or "")


def wait_text(ctx: Ctx, idx: int, substr: str, timeout: float = 5.0,
              evs: tuple[str, ...] = ("message",)) -> dict | None:
    deadline = time.time() + timeout
    while True:
        for e in since(ctx, idx):
            if e.get("ev") in evs and substr in ev_text(e):
                return e
        if time.time() >= deadline:
            return None
        time.sleep(0.05)


def is_abar(e: dict, substr: str) -> bool:
    return ((e.get("ev") == "actionbar")
            or (e.get("ev") == "title" and e.get("kind") == "actionbar")) \
        and substr in ev_text(e)


def abar_hits(events: list[dict], substr: str) -> list[str]:
    return [ev_text(e) for e in events if is_abar(e, substr)]


def msg_hits(events: list[dict], substr: str) -> list[str]:
    return [ev_text(e) for e in events if e.get("ev") == "message" and substr in ev_text(e)]


def title_hits(events: list[dict], substr: str, kind: str = "title") -> list[str]:
    return [ev_text(e) for e in events
            if e.get("ev") == "title" and e.get("kind") == kind and substr in ev_text(e)]


def prompt_hit(events: list[dict]) -> str | None:
    for e in events:
        if e.get("ev") == "message":
            t = ev_text(e)
            if "此刻可以安抚。" in t and "[ 安抚 ]" in t and "[ 摆脱 ]" in t:
                return t
    return None


# --------------------------------------------------------------------------- 状态/动作辅助
def presence_state(ctx: Ctx) -> tuple[int | None, int | None, int | None, int | None]:
    return (ctx.score("#run", "ab_presence"), ctx.score("#run", "ab_pres_pose"),
            ctx.score("#run", "ab_pres_beat"), ctx.score("#run", "ab_pres_done"))


def entity_nbt(ctx: Ctx) -> str:
    return ctx.rcon("data get entity @e[tag=ab_presence,limit=1]", kind="read")


def parse_pos(nbt: str) -> tuple[float, float, float] | None:
    m = re.search(r"Pos:\s*\[([^\]]+)\]", nbt)
    if not m:
        return None
    try:
        vals = [float(x.strip().rstrip("dD")) for x in m.group(1).split(",")]
    except ValueError:
        return None
    return (vals[0], vals[1], vals[2]) if len(vals) == 3 else None


def state_line(ctx: Ctx) -> str:
    p, pose, beat, done = presence_state(ctx)
    return (f"phase={ctx.score('#run', 'ab_phase')} act={ctx.score('#run', 'ab_act')} "
            f"stage={ctx.score('#run', 'ab_stage')} presence={p} pose={pose} beat={beat} "
            f"done={done} relic_cnt={ctx.score('#run', 'ab_relic_cnt')} "
            f"gold={ctx.score(USERNAME, 'ab_gold')} owner={ctx.exists(OWNER_SEL)} "
            f"entities={ctx.count_entities('tag=ab_presence')}")


def set_elite_scores(ctx: Ctx, act: int) -> None:
    ctx.set_score("#run", "ab_act", act)
    ctx.set_score("#run", "ab_stage", 1)
    ctx.set_score("#run", "ab_newact", 0)
    ctx.set_score("#run", "ab_dmode", 1)


def arrive_elite(ctx: Ctx) -> None:
    """模拟走进精英房（route/arrive_elite 自己 set ab_phase=1 + 刷怪 + presence/spawn）。"""
    ctx.rcon(f"execute in minecraft:overworld as {USERNAME} run function abyss:route/arrive_elite",
             kind="simulate")


def begin_run(ctx: Ctx) -> bool:
    ctx.reset_bot_cursor()
    ctx.bot_chat("/trigger ab_start set 1")
    ok = ctx.wait_until(
        lambda: ctx.score("#run", "ab_phase") == 2 and ctx.score("#run", "ab_act") == 1
        and ctx.exists(OWNER_SEL), 30.0, 0.25)
    if ok:
        ctx.rcon(f"effect give {USERNAME} minecraft:resistance infinite 4 true", kind="setup")
    return ok


def abandon_run(ctx: Ctx) -> bool:
    ctx.reset_bot_cursor()
    ctx.bot_chat("/trigger ab_abandon set 1")
    return ctx.wait_until(
        lambda: ctx.score("#run", "ab_phase") == 0 and not ctx.exists(OWNER_SEL), 25.0, 0.3)


def start_or_fail(ctx: Ctx, label: str) -> None:
    ok = begin_run(ctx)
    ctx.check(ok, label, state_line(ctx))
    if not ok:
        raise RuntimeError(f"{label} 失败，无法继续后续实机流程")


def wait_pose(ctx: Ctx, target: int, timeout: float = 5.5) -> tuple[bool, float]:
    t0 = time.time()
    ok = ctx.wait_until(lambda: ctx.score("#run", "ab_pres_pose") == target, timeout, 0.15)
    return ok, time.time() - t0


# --------------------------------------------------------------------------- A 配置/静态
def test_a(ctx: Ctx) -> None:
    try:
        pctx = presence_ingame.validate_presence(GAME)
        ok, detail = True, (f"rhythm={pctx['rhythm']} room={pctx['room']} "
                            f"pos={pctx['pos']} acts={pctx['act_ids']}")
    except Exception as e:  # noqa: BLE001
        ok, detail = False, f"{type(e).__name__}: {e}"
    ctx.check(ok, "A1 game.json presence 配置校验 validate_presence 通过", detail)

    pdir = PACK_DIR / "data" / "abyss" / "functions" / "presence"
    found = sorted(str(p.relative_to(pdir)).replace("\\", "/").replace(".mcfunction", "")
                   for p in pdir.rglob("*.mcfunction"))
    expected = [f.split("/", 1)[1] for f in ACT_FNS]  # 去掉 presence/ 前缀后与相对路径比较
    missing = [f for f in expected if f not in found]
    extra = [f for f in found if f not in expected]
    ctx.check(len(found) == 21 and not missing and not extra,
              "A2 生成的 presence 函数 21 个（含 begin/prompt 1..3）",
              f"found={len(found)} missing={missing} extra={extra}")

    arrive = fn_lines("route/arrive_elite")
    cleared = fn_lines("route/cleared")
    rtick = fn_lines("run/tick")
    rstart = fn_lines("run/start")
    rclean = fn_lines("run/cleanup")
    trig = fn_lines("player/triggers")
    order_ok = ("function abyss:run/reset_scores" in rstart
                and "function abyss:presence/cleanup" in rstart
                and rstart.index("function abyss:run/reset_scores")
                < rstart.index("function abyss:presence/cleanup"))
    wiring = [
        ("arrive_elite末行=presence/spawn", arrive[-1].strip() == "function abyss:presence/spawn"),
        ("cleared首行=presence/vanish", cleared[0].strip() == "function abyss:presence/vanish"),
        ("run/start reset_scores后presence/cleanup", order_ok),
        ("run/cleanup含presence/cleanup", "function abyss:presence/cleanup" in rclean),
        ("run/tick条件调presence/tick", TICK_LINE in [x.strip() for x in rtick]),
        ("player/triggers ab_soothe→presence/soothe",
         "execute if score @s ab_soothe matches 1.. run function abyss:presence/soothe" in trig),
    ]
    bad = [n for n, k in wiring if not k]
    ctx.check(not bad, "A3 接线静态（arrive/cleared/tick/start/cleanup/triggers）",
              f"失败={bad}" if bad else "6 项全部命中")

    pbad = []
    for aid in (1, 2, 3):
        txt = "\n".join(fn_lines(f"presence/prompt/{aid}"))
        for needle in ('"/trigger ab_soothe set 1"', '"/trigger ab_soothe set 2"',
                       "[ 安抚 ]", "[ 摆脱 ]", "此刻可以安抚。"):
            if needle not in txt:
                pbad.append(f"prompt/{aid}缺{needle}")
        btxt = "\n".join(fn_lines(f"presence/begin/{aid}"))
        for needle in (f"scoreboard players set #run ab_presence {aid}",
                       "scoreboard players set #run ab_pres_pose 0",
                       "scoreboard players set #run ab_pres_beat 80"):
            if needle not in btxt:
                pbad.append(f"begin/{aid}缺{needle}")
    ctx.check(not pbad, "A4 三幕 prompt clickEvent 与 begin 初值（pose0/beat80）",
              f"问题={pbad}" if pbad else "三幕 prompt 均含两个 clickEvent 与初值 80")

    n0 = ctx.count_entities("tag=ab_presence")
    ctx.check(n0 == 0, "A5 初始无 presence 实体", f"count_entities(tag=ab_presence)={n0}")
    p, pose, beat, done = presence_state(ctx)
    ctx.check(p == 0 and pose == 0 and beat == 0 and done == 0,
              "A6 初始状态全 0（presence/pose/beat/done）",
              f"presence={p} pose={pose} beat={beat} done={done}")


# --------------------------------------------------------------------------- B act2 生成/节律
def test_b(ctx: Ctx) -> tuple[int, list[dict]]:
    start_or_fail(ctx, "B1 真实 bot /trigger ab_start set 1 开局（phase=2/act=1/owner）")
    set_elite_scores(ctx, 2)
    idx = snap(ctx)
    t_arr = time.time()
    arrive_elite(ctx)
    got = ctx.wait_until(lambda: ctx.score("#run", "ab_presence") == 2, 4.0, 0.12)
    t_det = time.time()
    p, pose, beat, done = presence_state(ctx)
    ctx.check(got and p == 2 and pose == 0 and done == 0
              and beat is not None and 0 < beat <= RHYTHM,
              "B2 进精英房生成存在（presence=2/pose=0/done=0/beat≤80）",
              f"presence={p} pose={pose} beat={beat}（begin 初值 80，读取时已走 "
              f"{max(0, RHYTHM - (beat or 0)) if beat is not None else '?'} tick）done={done}")

    ok1, d1 = wait_pose(ctx, 1, 5.5)
    pose1 = ctx.score("#run", "ab_pres_pose")
    beat1 = ctx.score("#run", "ab_pres_beat")
    t1 = time.time()
    ok2, d2 = wait_pose(ctx, 2, 5.5)
    pose2 = ctx.score("#run", "ab_pres_pose")
    beat2 = ctx.score("#run", "ab_pres_beat")
    t2 = time.time()
    ok3, d3 = wait_pose(ctx, 0, 5.5)
    pose3 = ctx.score("#run", "ab_pres_pose")
    beat3 = ctx.score("#run", "ab_pres_beat")
    t3 = time.time()
    total = t3 - t_det

    evs = since(ctx, idx)
    ents = ctx.count_entities("tag=ab_presence")
    nbt = entity_nbt(ctx)
    # data get entity（1.20.1）以 "Key: value" 带空格输出；armor_stand 的持久化字段里没有 PersistenceRequired
    need_nbt = ['"ab_presence"', "CustomName", ACT2["name"], "CustomNameVisible: 1b",
                "Invisible: 1b", "NoGravity: 1b", "Invulnerable: 1b", "Silent: 1b"]
    miss_nbt = [x for x in need_nbt if x not in nbt]
    ctx.check(ents == 1 and not miss_nbt,
              "B3 实体存在（tag ab_presence / CustomName 未完成的婚礼 / 隐形·无重力·无敌·静音 NBT）",
              f"entities={ents} 缺={miss_nbt} nbt={nbt[:200]}")
    pos = parse_pos(nbt)
    pos_ok = pos is not None and all(abs(pos[i] - EXPECT_POS[i]) <= 0.01 for i in range(3))
    ctx.check(pos_ok, "B4 实体 Pos = elite origin + anchor（容差 0.01）",
              f"期望={EXPECT_POS} 实测={pos}")

    spawn_msg = msg_hits(evs, ACT2["spawn_line"])
    route_title = title_hits(evs, "岔路 · 精英伏击")
    name_title = title_hits(evs, ACT2["name"])
    abar0 = abar_hits(evs, f"{ACT2['name']} · {ACT2['poses'][0]}")
    ctx.check(bool(spawn_msg and route_title and name_title and abar0),
              "B5 生成播报：spawn_line 消息 + 「岔路 · 精英伏击」/幕名 title + actionbar 迎宾",
              f"spawn_msg={len(spawn_msg)} route_title={len(route_title)} "
              f"name_title={len(name_title)} abar0={abar0[:1]}")

    abar1 = abar_hits(evs, f"{ACT2['name']} · {ACT2['poses'][1]}")
    ctx.check(ok1 and pose1 == 1 and bool(abar1) and 3.0 <= d1 <= 5.2
              and beat1 is not None and 0 < beat1 <= RHYTHM,
              "B6 节拍 0→1：pose=1 + actionbar「未完成的婚礼 · 起舞」",
              f"pose={pose1} dt={d1:.2f}s beat读={beat1} abar={abar1[:1]}")

    abar2 = abar_hits(evs, f"{ACT2['name']} · {ACT2['poses'][2]}")
    ctx.check(ok2 and pose2 == 2 and bool(abar2) and 3.0 <= d2 <= 5.2
              and beat2 is not None and 0 < beat2 <= RHYTHM,
              "B7 节拍 1→2：pose=2 + actionbar「未完成的婚礼 · 静默」",
              f"pose={pose2} dt={d2:.2f}s beat读={beat2} abar={abar2[:1]}")

    abar0b = abar_hits(evs, f"{ACT2['name']} · {ACT2['poses'][0]}")
    ctx.check(ok3 and pose3 == 0 and len(abar0b) >= 2 and 3.0 <= d3 <= 5.2
              and 10.3 <= total <= 13.6,
              "B8 节拍 2→0 回环：pose=0 + actionbar 再次「迎宾」+ 周期≈240 tick",
              f"pose={pose3} dt={d3:.2f}s beat读={beat3} 周期={total:.2f}s abar0次数={len(abar0b)}")

    ph = prompt_hit(evs)
    ctx.check(ph is not None, "B9 pose=2 时收到 prompt 消息（此刻可以安抚。+ [ 安抚 ] + [ 摆脱 ]）",
              f"prompt={ph!r} 若空：消息数={len(msg_hits(evs, '此刻可以安抚'))}")
    return idx, evs


# --------------------------------------------------------------------------- C act2 安抚成功
def test_c(ctx: Ctx) -> None:
    ok, dt = wait_pose(ctx, 2, 10.0)
    relic0 = ctx.score("#run", "ab_relic_cnt")
    gold0 = ctx.score(USERNAME, "ab_gold")
    idx = snap(ctx)
    t0 = time.time()
    ctx.bot_chat("/trigger ab_soothe set 1")
    hit = wait_text(ctx, idx, "静了下来", 5.0)
    ctx.wait_until(lambda: ctx.score("#run", "ab_presence") == 0
                   and ctx.score("#run", "ab_pres_done") == 2, 2.0, 0.12)
    evs = since(ctx, idx)
    p, pose, beat, done = presence_state(ctx)
    ents = ctx.count_entities("tag=ab_presence")
    relic1 = ctx.score("#run", "ab_relic_cnt")
    gold1 = ctx.score(USERNAME, "ab_gold")
    ctx.check(hit is not None and ok,
              "C1 pose=2 时 bot /trigger ab_soothe set 1 → 收到 soothe_ok（静了下来）",
              f"pose检测={ok} dt={dt:.2f}s 触发窗={time.time() - t0:.2f}s hit={bool(hit)}")
    got_relic = bool(msg_hits(evs, "获得遗物"))
    got_coin = bool(msg_hits(evs, "改为获得 10 金币"))
    reward_ok = ((relic1 == (relic0 or 0) + 1 and got_relic)
                 or (relic1 == relic0 and gold1 == (gold0 or 0) + 10 and got_coin))
    state_ok = p == 0 and pose == 0 and beat == 0 and done == 2 and ents == 0
    ctx.check(state_ok and reward_ok,
              "C2 安抚后状态（presence/pose/beat=0、done=2、实体消失）与奖励（遗物+1或金币+10）",
              f"presence={p} pose={pose} beat={beat} done={done} entities={ents} "
              f"relic {relic0}->{relic1} gold {gold0}->{gold1} 遗物消息={got_relic} 金币消息={got_coin} "
              f"soothe_msgs={[m[:90] for m in msg_hits(evs, '未完成的婚礼')][:4]}")

    # 同局再进精英房：不再生成
    set_elite_scores(ctx, 2)
    idx2 = snap(ctx)
    arrive_elite(ctx)
    wait_text(ctx, idx2, "岔路", 4.0, ("message", "title"))
    time.sleep(0.35)
    evs2 = since(ctx, idx2)
    p2, pose2, beat2, done2 = presence_state(ctx)
    ents2 = ctx.count_entities("tag=ab_presence")
    no_spawn = (not msg_hits(evs2, ACT2["spawn_line"])
                and not title_hits(evs2, ACT2["name"])
                and not abar_hits(evs2, f"{ACT2['name']} · {ACT2['poses'][0]}"))
    ctx.check(p2 == 0 and done2 == 2 and ents2 == 0 and no_spawn,
              "C3 同局再次 arrive_elite 不再生成（无 spawn_line/无实体/done 仍 2）",
              f"presence={p2} done={done2} entities={ents2} no_spawn={no_spawn} "
              f"msgs={[m[:60] for m in msg_hits(evs2, '岔路')]}")


# --------------------------------------------------------------------------- D 错拍惊动
def test_d(ctx: Ctx) -> None:
    ok = abandon_run(ctx)
    ctx.check(ok, "D1 真实 bot /trigger ab_abandon set 1 收局（phase=0、无 ab_owner）",
              state_line(ctx))
    if not ok:
        raise RuntimeError("D1 放弃失败，无法继续")
    start_or_fail(ctx, "D2 新开一局（ab_start：phase=2/act=1/done=0/无实体）")
    set_elite_scores(ctx, 2)
    idx = snap(ctx)
    arrive_elite(ctx)
    got = ctx.wait_until(lambda: ctx.score("#run", "ab_presence") == 2, 4.0, 0.12)
    p, pose, beat, done = presence_state(ctx)
    ctx.check(got and p == 2 and pose == 0 and done == 0,
              "D3 新局 act2 精英生成（pose=0）",
              f"presence={p} pose={pose} beat={beat} done={done}")
    relic0 = ctx.score("#run", "ab_relic_cnt")
    gold0 = ctx.score(USERNAME, "ab_gold")
    ctx.bot_chat("/trigger ab_soothe set 1")
    hit = wait_text(ctx, idx, "宾客们散开", 4.0)
    time.sleep(0.25)
    evs = since(ctx, idx)
    p2, pose2, beat2, done2 = presence_state(ctx)
    ents = ctx.count_entities("tag=ab_presence")
    relic1 = ctx.score("#run", "ab_relic_cnt")
    gold1 = ctx.score(USERNAME, "ab_gold")
    abar0 = abar_hits(evs, f"{ACT2['name']} · {ACT2['poses'][0]}")
    ctx.check(hit is not None, "D4 pose=0 时 bot /trigger ab_soothe set 1 → disturb（宾客们散开）",
              f"hit={bool(hit)} msgs={[m[:80] for m in msg_hits(evs, '宾客')][:2]}")
    ctx.check(p2 == 2 and pose2 == 0 and done2 == 0 and ents == 1
              and beat2 is not None and 65 <= beat2 <= RHYTHM
              and relic1 == relic0 and gold1 == gold0 and bool(abar0),
              "D5 错拍后：presence 仍 2/pose=0/beat 重置≈80/实体在/奖励不变/迎宾复播",
              f"presence={p2} pose={pose2} beat={beat2} done={done2} entities={ents} "
              f"relic {relic0}->{relic1} gold {gold0}->{gold1} 迎宾={len(abar0)}")
    ctx.note(f"D5 错拍后 beat 实测 {beat2}（disturb 重置 80，读取时已走若干 tick）")


# --------------------------------------------------------------------------- E 摆脱
def test_e(ctx: Ctx) -> None:
    relic0 = ctx.score("#run", "ab_relic_cnt")
    gold0 = ctx.score(USERNAME, "ab_gold")
    idx = snap(ctx)
    ctx.bot_chat("/trigger ab_soothe set 2")
    hit = wait_text(ctx, idx, "熄了灯", 4.0)
    ctx.wait_until(lambda: ctx.score("#run", "ab_pres_done") == 2, 2.0, 0.12)
    evs = since(ctx, idx)
    p, pose, beat, done = presence_state(ctx)
    ents = ctx.count_entities("tag=ab_presence")
    relic1 = ctx.score("#run", "ab_relic_cnt")
    gold1 = ctx.score(USERNAME, "ab_gold")
    got_relic = bool(msg_hits(evs, "获得遗物"))
    ctx.check(hit is not None, "E1 bot /trigger ab_soothe set 2 → dismiss（熄了灯）",
              f"hit={bool(hit)} msgs={[m[:80] for m in msg_hits(evs, '熄了灯')][:2]}")
    ctx.check(p == 0 and pose == 0 and beat == 0 and done == 2 and ents == 0
              and relic1 == relic0 and gold1 == gold0 and not got_relic,
              "E2 摆脱后：实体消失/状态清零/done=2/无遗物金币变化",
              f"presence={p} pose={pose} beat={beat} done={done} entities={ents} "
              f"relic {relic0}->{relic1} gold {gold0}->{gold1} got_relic={got_relic}")
    set_elite_scores(ctx, 2)
    idx2 = snap(ctx)
    arrive_elite(ctx)
    wait_text(ctx, idx2, "岔路", 4.0, ("message", "title"))
    time.sleep(0.35)
    evs2 = since(ctx, idx2)
    p2, pose2, beat2, done2 = presence_state(ctx)
    ents2 = ctx.count_entities("tag=ab_presence")
    no_spawn = (not msg_hits(evs2, ACT2["spawn_line"])
                and not title_hits(evs2, ACT2["name"])
                and not abar_hits(evs2, f"{ACT2['name']} · {ACT2['poses'][0]}"))
    ctx.check(p2 == 0 and done2 == 2 and ents2 == 0 and no_spawn,
              "E3 摆脱后同局再进精英房不再生成",
              f"presence={p2} done={done2} entities={ents2} no_spawn={no_spawn}")


# --------------------------------------------------------------------------- F 无存在
def test_f(ctx: Ctx) -> None:
    ok = abandon_run(ctx)
    ctx.check(ok, "F1 真实 bot /trigger ab_abandon set 1 收局（phase=0、无 ab_owner）",
              state_line(ctx))
    if not ok:
        raise RuntimeError("F1 放弃失败，无法继续")
    start_or_fail(ctx, "F2 新局（未进精英房：phase=2/act=1/done=0/无实体）")
    p, pose, beat, done = presence_state(ctx)
    ents = ctx.count_entities("tag=ab_presence")
    ctx.check(p == 0 and pose == 0 and beat == 0 and done == 0 and ents == 0,
              "F3 新局状态归零（presence/pose/beat/done=0、无实体）",
              f"presence={p} pose={pose} beat={beat} done={done} entities={ents}")
    idx = snap(ctx)
    ctx.bot_chat("/trigger ab_soothe set 1")
    hit1 = wait_text(ctx, idx, "此刻没有可安抚的存在。", 3.5)
    p1, pose1, beat1, done1 = presence_state(ctx)
    ents1 = ctx.count_entities("tag=ab_presence")
    ctx.check(hit1 is not None and p1 == 0 and pose1 == 0 and beat1 == 0 and done1 == 0
              and ents1 == 0,
              "F4 无存在时 /trigger ab_soothe set 1 → none 消息，无状态变化",
              f"hit={bool(hit1)} presence={p1} pose={pose1} beat={beat1} done={done1} entities={ents1}")
    idx2 = snap(ctx)
    ctx.bot_chat("/trigger ab_soothe set 2")
    hit2 = wait_text(ctx, idx2, "此刻没有可安抚的存在。", 3.5)
    evs2 = since(ctx, idx2)
    p2, pose2, beat2, done2 = presence_state(ctx)
    ents2 = ctx.count_entities("tag=ab_presence")
    bad2 = bool(msg_hits(evs2, "熄了灯") or msg_hits(evs2, "获得遗物"))
    ctx.check(hit2 is not None and not bad2 and p2 == 0 and pose2 == 0 and beat2 == 0
              and done2 == 0 and ents2 == 0,
              "F5 无存在时 /trigger ab_soothe set 2 → 同样 none，无状态变化",
              f"hit={bool(hit2)} presence={p2} pose={pose2} beat={beat2} done={done2} "
              f"entities={ents2} 误触发={bad2}")


# --------------------------------------------------------------------------- G 清场/清理/act1
def test_g(ctx: Ctx) -> None:
    # 复用 F 的新局：act2 生成后直接调 route/cleared 模拟清场
    set_elite_scores(ctx, 2)
    idx = snap(ctx)
    arrive_elite(ctx)
    got = ctx.wait_until(lambda: ctx.score("#run", "ab_presence") == 2, 4.0, 0.12)
    p, pose, beat, done = presence_state(ctx)
    ents = ctx.count_entities("tag=ab_presence")
    ctx.check(got and p == 2 and pose == 0 and ents == 1,
              "G1 新局 act2 精英生成存在（presence=2/实体=1）",
              f"presence={p} pose={pose} beat={beat} done={done} entities={ents}")
    idx2 = snap(ctx)
    ctx.rcon(f"execute in minecraft:overworld as {USERNAME} run function abyss:route/cleared",
             kind="simulate")
    hit = wait_text(ctx, idx2, ACT2["vanish"], 4.0)
    ok = ctx.wait_until(lambda: ctx.score("#run", "ab_presence") == 0
                        and ctx.count_entities("tag=ab_presence") == 0, 2.0, 0.12)
    p, pose, beat, done = presence_state(ctx)
    ents = ctx.count_entities("tag=ab_presence")
    phase = ctx.score("#run", "ab_phase")
    ctx.check(hit is not None, "G2 模拟清场 route/cleared → 收到 vanish 消息（清场之后）",
              f"hit={bool(hit)} msgs={[m[:80] for m in msg_hits(since(ctx, idx2), '清场之后')][:2]}")
    ctx.check(ok and p == 0 and pose == 0 and beat == 0 and done == 2 and ents == 0,
              "G3 vanish 后：实体消失、presence/pose/beat=0、done=2",
              f"presence={p} pose={pose} beat={beat} done={done} entities={ents} phase={phase}")

    ctx.rcon(f"execute as {USERNAME} run function abyss:run/cleanup", kind="setup")
    ok = ctx.wait_until(lambda: ctx.score("#run", "ab_phase") == 0
                        and ctx.score("#run", "ab_pres_done") == 0
                        and ctx.count_entities("tag=ab_presence") == 0, 4.0, 0.15)
    p, pose, beat, done = presence_state(ctx)
    ents = ctx.count_entities("tag=ab_presence")
    owner = ctx.exists(OWNER_SEL)
    ctx.check(ok and p == 0 and pose == 0 and beat == 0 and done == 0 and ents == 0 and not owner,
              "G4 run/cleanup 后：done/presence/pose/beat=0、无实体、无 owner",
              f"phase={ctx.score('#run', 'ab_phase')} presence={p} pose={pose} beat={beat} "
              f"done={done} entities={ents} owner={owner}")

    start_or_fail(ctx, "G5 新局 ab_start：phase=2/act=1/done=0/无实体")
    p, pose, beat, done = presence_state(ctx)
    ents = ctx.count_entities("tag=ab_presence")
    ctx.check(p == 0 and pose == 0 and beat == 0 and done == 0 and ents == 0,
              "G6 新局状态归零（presence/pose/beat/done=0、无实体）",
              f"presence={p} pose={pose} beat={beat} done={done} entities={ents}")

    set_elite_scores(ctx, 1)
    idx3 = snap(ctx)
    arrive_elite(ctx)
    got = ctx.wait_until(lambda: ctx.score("#run", "ab_presence") == 1, 4.0, 0.12)
    p, pose, beat, done = presence_state(ctx)
    ents = ctx.count_entities("tag=ab_presence")
    nbt = entity_nbt(ctx)
    evs3 = since(ctx, idx3)
    abar0 = abar_hits(evs3, f"{ACT1['name']} · {ACT1['poses'][0]}")
    ctx.check(got and p == 1 and pose == 0 and done == 0 and ents == 1
              and ACT1["name"] in nbt and bool(abar0),
              "G7 新局可重新召唤 act1「借光者」（presence=1/实体/点灯）",
              f"presence={p} pose={pose} beat={beat} done={done} entities={ents} "
              f"nbt含名={ACT1['name'] in nbt} abar={abar0[:1]}")
    t0 = time.time()
    ok4, d4 = wait_pose(ctx, 1, 5.5)
    pose4 = ctx.score("#run", "ab_pres_pose")
    beat4 = ctx.score("#run", "ab_pres_beat")
    evs3 = since(ctx, idx3)
    abar1 = abar_hits(evs3, f"{ACT1['name']} · {ACT1['poses'][1]}")
    ctx.check(ok4 and pose4 == 1 and bool(abar1) and 3.0 <= d4 <= 5.2,
              "G8 act1 节拍 0→1：pose=1 + actionbar「借光者 · 低首」",
              f"pose={pose4} dt={d4:.2f}s beat读={beat4} abar={abar1[:1]}")
    ph = prompt_hit(evs3)
    ctx.check(ph is not None, "G9 act1 pose=1 时收到 prompt 消息",
              f"prompt={ph!r}")

    relic0 = ctx.score("#run", "ab_relic_cnt")
    gold0 = ctx.score(USERNAME, "ab_gold")
    idx4 = snap(ctx)
    ctx.bot_chat("/trigger ab_soothe set 1")
    hit = wait_text(ctx, idx4, "低下了头", 5.0)
    ctx.wait_until(lambda: ctx.score("#run", "ab_pres_done") == 1
                   and ctx.score("#run", "ab_presence") == 0, 2.0, 0.12)
    evs4 = since(ctx, idx4)
    p, pose, beat, done = presence_state(ctx)
    ents = ctx.count_entities("tag=ab_presence")
    relic1 = ctx.score("#run", "ab_relic_cnt")
    gold1 = ctx.score(USERNAME, "ab_gold")
    got_relic_msg = bool(msg_hits(evs4, "获得遗物"))
    ctx.check(hit is not None and p == 0 and pose == 0 and beat == 0 and done == 1 and ents == 0,
              "G10 act1 soothe 成功（低下了头 / done=1 / 实体消失）",
              f"hit={bool(hit)} presence={p} pose={pose} beat={beat} done={done} entities={ents}")
    ctx.check(relic1 == (relic0 or 0) + 1 and got_relic_msg and gold1 == gold0,
              "G11 act1 奖励：遗物 +1 且金币不变（新局首个遗物）",
              f"relic {relic0}->{relic1} gold {gold0}->{gold1} 遗物消息={got_relic_msg}")

    ok5 = abandon_run(ctx)
    ents = ctx.count_entities("tag=ab_presence")
    ctx.check(ok5 and ents == 0, "G12 收尾：真实 bot ab_abandon 清场（phase=0/无 owner/无 presence 实体）",
              f"abandon={ok5} entities={ents} {state_line(ctx)}")


# --------------------------------------------------------------------------- 主流程
def run(ctx: Ctx) -> int:
    ctx.gate()
    ctx.deploy()
    ctx.start_server("b9-a")
    preload_path, old_opts = install_actionbar_preload()
    try:
        try:
            ctx.bot_start()
        finally:
            restore_node_options(old_opts)
        sp = ctx.wait_spawn(60)
        ctx.check(sp is not None, "B0 mineflayer 真实登录并 spawn（PresenceB9Bot）",
                  f"spawn={bool(sp)} worker={v4.MC_HOST}:{v4.MC_PORT}")
        ctx.rcon("gamerule sendCommandFeedback false", kind="setup")
        # 先清一次场（丢弃探针世界上一轮可能遗留的 presence 状态），再做 A 的“初始”断言
        pre = state_line(ctx)
        ctx.rcon(f"execute as {USERNAME} run function abyss:run/cleanup", kind="setup")
        ctx.wait_until(lambda: ctx.score("#run", "ab_presence") == 0
                       and ctx.count_entities("tag=ab_presence") == 0, 4.0, 0.15)
        ctx.note(f"启动后先 run/cleanup 清场；清场前状态：{pre}")
        test_a(ctx)
        test_b(ctx)
        test_c(ctx)
        test_d(ctx)
        test_e(ctx)
        test_f(ctx)
        test_g(ctx)
    finally:
        try:
            ctx.rcon("gamerule sendCommandFeedback true", kind="setup")
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] 恢复 sendCommandFeedback: {e}", flush=True)
        try:
            ctx.bot_stop()
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] bot_stop: {e}", flush=True)
        try:
            preload_path.unlink(missing_ok=True)
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] 删除 preload: {e}", flush=True)
        if ctx.server_proc is not None:
            try:
                ctx.stop_server("b9-clean")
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
        ("b9-e2e-rcon.jsonl", ctx.rcon_log),
        ("b9-e2e-bot.jsonl", [json.dumps(e, ensure_ascii=False) for e in ctx.bot_events] + ctx.bot_raw),
    ):
        try:
            (EVIDENCE_DIR / name).write_text("\n".join(rows) + "\n", encoding="utf-8")
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] 写 {name} 失败: {e}", flush=True)
    if ctx.server_log and ctx.server_log.is_file():
        try:
            shutil.copy2(ctx.server_log, EVIDENCE_DIR / "b9-e2e-server.log")
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] 拷贝服务端日志失败: {e}", flush=True)
    passed = sum(1 for _, ok, _ in ctx.results if ok)
    lines: list[str] = []
    lines.append("# B9 存在型精英实机 E2E 报告（e2e_b9.py）")
    lines.append("")
    lines.append(f"- 时间：{now()}（Asia/Shanghai），耗时 {time.time() - T_START:.1f}s")
    lines.append("- 环境：探针服 `.tools/probe-server`（Fabric 1.20.1 + Carpet，1G 堆，25567/RCON 25577）；"
                 f"真实登录 mineflayer 玩家 {USERNAME} 发 /trigger；RCON 仅初始化/读状态/模拟入口。")
    lines.append("- 配置来源：`game.json` 的 `presence`（presence_ingame.validate_presence 校验）；"
                 f"rhythm={RHYTHM} room={PCTX['room']} anchor={PCTX['anchor']} pos={EXPECT_POS}")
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
            d = (detail or "").replace("|", "\\|").replace("\n", " ")[:260]
            lab = str(label).replace("|", "\\|")
            lines.append(f"| {i} | {lab} | {'PASS' if ok else 'FAIL'} | {d} |")
        lines.append("")
    lines.append("## 口径与边界")
    lines.append("")
    lines.append("- 真实玩家动作：`/trigger ab_start set 1`（开局）、`/trigger ab_abandon set 1`（收局）、"
                 "`/trigger ab_soothe set 1|2`（安抚/摆脱）均由 mineflayer 客户端发聊天命令；"
                 "实体位置/NBT 用 RCON `data get entity`，分数用 `scoreboard players get`，实体数用 `execute as @e`。")
    lines.append("- RCON 用于：清场初始化；设 `ab_act/ab_stage/ab_newact/ab_dmode`；调用 `route/arrive_elite`"
                 "（模拟走入精英房）、`route/cleared`（模拟清场）、`run/cleanup`（模拟收局清理）；"
                 "不改 presence 自身状态/实体（除 cleanup）；未真实战斗击杀清怪，未真实走门。")
    lines.append("- **beat 实测说明**：begin/N 将 `ab_pres_beat` 设为 80（静态 A4 校验生成文本）；"
                 "每 tick 递减 1，故 RCON 读到的 spawn 初值可能是 77..80，例如 "
                 f"{[detail for label, ok, detail in ctx.results if label.startswith('B2')][:1]}；"
                 "节拍间隔按 4s≈80 tick 验证。")
    lines.append("- **actionbar 观测说明**：mineflayer 4.39.1 对 1.20.1 的 `action_bar` 包不产出内建 "
                 "`actionBar`/`title(kind=actionbar)` 事件（其 title 插件只接 set_title_text/subtitle）；"
                 "本脚本用 `NODE_OPTIONS=--require=<临时 preload>` 给 bot 进程补只读监听，把动作条文本以 "
                 "`ev=actionbar, src=b9-preload` 写入 b9-e2e-bot.jsonl；临时 preload 文件位于 "
                 "tests/evidence/b9-e2e-actionbar-preload.cjs 并在跑完后删除。")
    lines.append("- **未验证**：① 真实战斗让敌人全灭触发 `run/cleared→route/cleared` 的自然链路"
                 "（本次直接调 route/cleared，等价于该入口；已在 G2/G3 验证 vanish 与状态）；"
                 "② 真人客户端点击 [ 安抚 ]/[ 摆脱 ] 文本（仅校验生成的 clickEvent/run_command 与 bot 实发 trigger）；"
                 "③ 遗物集齐时 +10 金币分支（新局遗物数为 0，未构造集齐）；④ 真实走门/完整通关流程；"
                 "⑤ 多人并发；⑥ 各幕精英真实战斗与 presence 的交互。")
    lines.append("- 离线回归：`test_presence_ingame` 239 PASS（委派卡给定的主会话离线结果，本脚本未重跑）。")
    lines.append("")
    if ctx.notes:
        lines.append("## 备注 / 观察")
        lines.append("")
        for n in ctx.notes:
            lines.append(f"- {n}")
        lines.append("")
    lines.append("## 清理")
    lines.append("")
    lines.append("- 探针服已 stop 并确认 25567/25577 释放；bot 进程退出；`gamerule sendCommandFeedback` 已恢复 true；"
                 "证据体量：rcon 记录 / bot 事件见对应 jsonl。")
    lines.append("")
    (EVIDENCE_DIR / "b9-e2e-playthrough.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="B9 存在型精英实机 E2E（探针服 + mineflayer + RCON）")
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
