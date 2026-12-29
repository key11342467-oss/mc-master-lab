#!/usr/bin/env python3
"""test_e2e_b8.py — offline unit tests for B8 (裂缝回廊) real-machine E2E deliverable.

对 B8 E2E 交付物做静态/结构校验，**不启动 Java、不起服、不连端口、不运行 bot**：

  * 驱动 `tools/e2e_b8.py`：存在、可编译、有 `main`、证据四件套文件名、关键 SUT 契约词
    （`ab_rift1/2/fight/gate/on/sel`、`/trigger ab_pick1|2|3`、`ab_leave`、`ab_abandon`、`ab_start`、
    裂缝文案「裂缝回廊 / 未选择的路在低语 / 裂隙肃清 / 裂隙中的敌潮 / 另一条路上的奇遇 /
    流浪商人停在另一条路上 / 你绕开了裂缝 / 余烬营地休整」、`rift/cleared`、`rift/event_done`、
    `rift/shop_done`、`rift/dismiss`、`run/cleared`、`room/enter`、`--allow-other-java`、
    `--regression`、`restore_main_pack`、日志扫描）；反作弊：不得直接 run `rift/open`、`rift/cleared`、
    `run/cleared`、`finish/*`、`route/complete` 等被测函数，不得伪造 `ab_head/ab_last_stele/ab_marks`、
    不得把 `ab_phase=7` / `ab_rift_gate=1` / `ab_rift_fight>0` / `ab_rift_on=1` 直接写进分数
    （只能经 `room/enter` 自然触发裂缝，或按脚本 note 的跳幕把 phase 设 6 再自然进房）；
  * bot `tools/bot-e2e/b4_verb_bot.mjs`：驱动复用该 bot；`node --check`、chat 命令、JSONL 事件；
  * SUT 契约快照（只读 `pack/` 与 `game.json`）：
    - `rift/*` 30 个函数齐全（open/show/pick1-3/select1-2/dispatch/start_fight|rest|event|shop/
      cleared/event_done/shop_done/dismiss/wave/resume_fight、line 10 条、wave 6 条）；
    - `rift/open`：`ab_rift_gate=1`、`ab_phase=7`、`rift/show`、标题「裂缝回廊/未选择的路在低语」；
    - `rift/show`：菜单头「◆ 裂缝回廊 ◆」、第 1/2 行按 `ab_rift1/2`（1..5）分派、`[ 3 ] 【绕开】`、
      `/trigger ab_pick1|2|3`、底栏放弃/查看构筑；`rift/line/1/elite` 奖励「金币 +8 · 印记 +2 · 遗物 +1」；
    - `rift/pick1|2` → `select1|2`（`ab_rift_sel = ab_rift1|2`）→ `dispatch`（1/2→start_fight、3→start_rest、
      4→start_event、5→start_shop）；`pick3` → `dismiss`；
    - `rift/start_fight`：`ab_rift_fight = ab_rift_sel`、phase 1、`run/wave_start`、`rift/wave`、敌潮标题
      「裂隙中的敌潮」+「未选择的路在此回响——清空敌人！」；`rift/start_rest`：`instant_health 1 1`、
      `rift/resume_fight`、「你在裂缝中的余烬营地休整，回复 8 点生命。」；`rift/start_event`：`ab_rift_on=1`、
      phase 4、`event/roll`+`event/show`；`rift/start_shop`：`ab_rift_on=1`、phase 5、`shop/show`；
      `rift/event_done`/`shop_done`：`ab_rift_on=0` + `rift/resume_fight`；`rift/dismiss`：清 rift1/2/gate +
      `rift/resume_fight` + 「你绕开了裂缝」；
    - `rift/cleared`：金 12/8、印 1/2 + 2×lv7 + syn4 3 + relic2 3、下限 0、入账 `ab_gold`/`ab_gold_total`/
      `ab_run_marks`、relic1 回 1、fight=2 → `relic/grant_random` 且 `#ok=0` → +10 金 +「遗物已集齐」提示、
      「裂隙肃清！」结算、`ab_rift_fight=0`；
    - 接线：`room/arrive_fight` 条件（`ab_room=2`∧`ab_newact=1`∧`ab_rift1∈1..5`→`rift/open`，`gate=0`→
      `room/fight_begin`）；`run/cleared` 顺序（`ab_node 1..2`→route/cleared、`ab_rift_fight 1..2`→
      rift/cleared、`ab_phase=1`→cleared_main）；`route/take1|2|3` 把未选两路写入 `ab_rift1/2`；
      `event/choose1`、`shop/leave`：`ab_rift_on=1` → rift/event_done|shop_done，否则 route/complete；
    - 反作弊/一致性：`ab_rift1/2` 不在 `run/reset_scores` 里被清（裂缝两路跨岔路保留），但 `rift/*` 选完即清；
  * 证据 `tests/evidence/b8-e2e-*`（若已生成）：JSONL 可解析、rcon ≥1200、bot ≥1000；rcon 含
    `room/enter`、`kill @e[tag=ab_enemy]`、`data get entity`、`effect give`、`damage`、
    `gamerule naturalRegeneration`、`ab_rift1`、`ab_rift_gate`、`ab_head`；bot 含真实 `/trigger ab_start`、
    `/trigger ab_pick1`、`/trigger ab_pick3`、`/trigger ab_leave`、`/trigger ab_abandon` 与裂缝/结算/标题文案；
    playthrough 有 `N PASS / 0 FAIL / N 项`（N≥640）、A/I/Z 三组、主题覆盖、回归数字（e2e_b2=91 / e2e_b3=106 /
    e2e_b4=89 / e2e_b5=105 / gen_world）；server.log 无加载/执行错误且 Done/Stopping/abyss 正常；
  * 报告 `docs/research/2026-12-29-b8-rift-e2e.md`：存在、≤220 行、含 依据来源/成功判据、环境/覆盖/
    判据/未验证/证据/回归、证据四文件名、e2e_b8.py 与 test_e2e_b8.py、e2e_b2/b3/b4/b5 与 gen_world 回归数字、
    改动说明、无占位符；
  * 骨架阶段（默认）允许缺陷/未生成项 → 打印 `[PENDING]` 不判 FAIL；`--final` 时 PENDING 升级。

Run:  python projects/bounty-abyss/tests/test_e2e_b8.py [--final]
      （`--final` 或环境变量 `E2E_B8_FINAL=1`：所有 PENDING 升级为 FAIL，用于实跑收尾验收）
Exit: 0 iff FAIL == 0（并打印 `RESULT: PASS`）；1 否则。
"""
from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent          # projects/bounty-abyss/tests
PROJECT = HERE.parent                          # projects/bounty-abyss
REPO = PROJECT.parent.parent                   # D:\Workspace\Mcproj
TOOLS = PROJECT / "tools"
BOT_DIR = REPO / "tools" / "bot-e2e"
E2E = TOOLS / "e2e_b8.py"
BOT = BOT_DIR / "b4_verb_bot.mjs"
EVIDENCE_DIR = HERE / "evidence"
REPORT = REPO / "docs" / "research" / "2026-12-29-b8-rift-e2e.md"
PACK = PROJECT / "pack"
FUNCS = PACK / "data" / "abyss" / "functions"
NODE = os.environ.get("E2E_B8_NODE") or shutil.which("node") or r"C:\Program Files\nodejs\node.exe"

EVIDENCE_FILES = (
    "b8-e2e-playthrough.txt",
    "b8-e2e-rcon.jsonl",
    "b8-e2e-bot.jsonl",
    "b8-e2e-server.log",
)
LOG_BAD_RE = re.compile(
    r"Failed to load function|Couldn't load tag|Unknown function|Unknown or incomplete command|"
    r"Failed to execute|Incorrect argument|Expected integer|Unknown scoreboard objective|"
    r"Only one entity is allowed|parse error|Could not|Failed to parse|Invalid "
)
FINAL = "--final" in sys.argv or os.environ.get("E2E_B8_FINAL") == "1"

PASS = 0
PENDING = 0
FAIL = 0
FAILED: list[str] = []
PENDING_MSGS: list[str] = []


def check(cond, msg: str) -> bool:
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"[PASS] {msg}")
    else:
        FAIL += 1
        FAILED.append(msg)
        print(f"[FAIL] {msg}")
    return bool(cond)


def pending(cond, msg: str) -> bool:
    """软性交付项：骨架阶段允许未就绪；--final 时升级为 FAIL。"""
    global PASS, PENDING, FAIL
    if cond:
        PASS += 1
        print(f"[PASS] {msg}")
        return True
    if FINAL:
        FAIL += 1
        FAILED.append(msg)
        print(f"[FAIL] {msg}（--final 要求就绪）")
        return False
    PENDING += 1
    PENDING_MSGS.append(msg)
    print(f"[PENDING] {msg}")
    return False


def section(title: str) -> None:
    print(f"\n== {title} ==")


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _func(rel: str) -> str:
    p = FUNCS / rel
    return _read(p) if p.is_file() else ""


def _node_check(script: Path) -> tuple[bool, str]:
    if not Path(NODE).exists() and shutil.which("node") is None:
        return False, "node 不可用"
    try:
        r = subprocess.run([NODE, "--check", str(script)], cwd=str(BOT_DIR), capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=60)
    except Exception as e:  # noqa: BLE001
        return False, f"{type(e).__name__}: {e}"
    return r.returncode == 0, (r.stderr or r.stdout or "").strip()[:300]


# ---------------------------------------------------------------------------------------------
# 1. 驱动静态契约
# ---------------------------------------------------------------------------------------------
DRIVER_HARD = [
    (r"ab_rift1", "裂缝槽 ab_rift1 读取/断言"),
    (r"ab_rift2", "裂缝槽 ab_rift2 读取/断言"),
    (r"ab_rift_fight", "ab_rift_fight 读取/断言"),
    (r"ab_rift_gate", "ab_rift_gate 读取/断言"),
    (r"ab_rift_on", "ab_rift_on 读取/断言"),
    (r"ab_rift_sel", "ab_rift_sel 读取/断言"),
    (r"/trigger ab_pick1", "真实选卷/选路/裂缝选择 /trigger ab_pick1"),
    (r"ab_pick3", "绕开 /trigger ab_pick3"),
    (r"ab_leave", "商店离店 /trigger ab_leave"),
    (r"ab_abandon", "放弃 /trigger ab_abandon"),
    (r"ab_start", "开局 /trigger ab_start"),
    (r"裂缝回廊", "裂缝菜单头/标题文案"),
    (r"未选择的路在低语", "裂缝标题副标题"),
    (r"裂隙肃清", "裂隙清场结算文案"),
    (r"裂隙中的敌潮", "裂缝敌潮标题"),
    (r"另一条路上的奇遇", "裂缝事件标题"),
    (r"流浪商人停在另一条路上", "裂缝商店标题"),
    (r"你绕开了裂缝", "绕开提示"),
    (r"你在裂缝中的余烬营地休整", "休整回血提示"),
    (r"rift/cleared", "rift/cleared 奖励口径说明"),
    (r"rift/event_done", "rift/event_done 事件回战斗"),
    (r"rift/shop_done", "rift/shop_done 商店回战斗"),
    (r"rift/dismiss", "rift/dismiss 绕开"),
    (r"run/cleared", "run/cleared 清场链路说明"),
    (r"finish/victory", "finish/victory 终局断言"),
    (r"finish/abandon", "finish/abandon 终局断言"),
    (r"room/enter", "room/enter 进房"),
    (r"restore_main_pack", "恢复主树 main pack"),
    (r"start_server", "起服 start_server"),
    (r"stop_server", "停服 stop_server"),
    (r"b4_verb_bot", "复用 bot 脚本 b4_verb_bot.mjs"),
    (r"RiftB8Bot", "专用账号 RiftB8Bot"),
    (r"b8-e2e-", "证据前缀 b8-e2e-"),
    (r"evidence", "evidence 证据目录"),
    (r"--allow-other-java|allow_other_java", "其他 java 进程门禁"),
    (r"--regression|REGRESSION", "回归摘要 --regression"),
    (r"argparse", "CLI argparse"),
]
DRIVER_SOFT = [
    (r"force_act2|跳幕", "跳幕编排（第二幕入口）"),
    (r"offer|offers", "岔路编排（Run 4 五类节点）"),
    (r"resistance", "站桩保护（resistance）"),
    (r"naturalRegeneration", "关闭自然回血以精确断言休整 +8"),
    (r"遗物已集齐", "遗物集齐分支断言"),
    (r"五类|五节点|五个", "岔路五类节点全分支覆盖"),
    (r"abandon", "abandon 终局编排"),
    (r"e2e_b2", "回归 e2e_b2"),
]


def test_driver() -> None:
    section("1. 驱动 tools/e2e_b8.py：存在/编译/关键契约/证据名")
    if not check(E2E.is_file(), f"驱动存在: {E2E}"):
        return
    src = _read(E2E)
    check(len(src) > 12000, f"驱动有实质内容（{len(src)} chars）")
    try:
        tree = ast.parse(src)
        ok, err = True, ""
    except SyntaxError as e:  # noqa: PERF203
        tree, ok, err = None, False, f"{e.msg} @line {e.lineno}"
    check(ok, f"驱动 ast.parse 通过{('：' + err) if err else ''}")
    if ok:
        try:
            compile(tree, str(E2E), "exec")  # type: ignore[arg-type]
            check(True, "驱动 compile(exec) 通过")
        except Exception as e:  # noqa: BLE001
            check(False, f"驱动 compile(exec) 通过（{type(e).__name__}: {e}）")
        main_defs = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main"]  # type: ignore[union-attr]
        check(bool(main_defs), "驱动定义 main()")
    check("__main__" in src, "驱动有 if __name__ == '__main__' 入口")
    for fname in EVIDENCE_FILES:
        check(fname in src, f"驱动引用证据文件名 {fname}")
    for pat, label in DRIVER_HARD:
        check(re.search(pat, src) is not None, f"驱动覆盖：{label}")
    for pat, label in DRIVER_SOFT:
        pending(re.search(pat, src) is not None, f"驱动覆盖（软）：{label}")
    check("taskkill" not in src.lower() and "stop-process" not in src.lower(),
          "驱动不使用 taskkill/Stop-Process 杀 java")
    # 反作弊 1：不得直接 run 被测函数（只能经 room/enter / trigger / 自然链路）
    direct = re.findall(
        r"run function abyss:(?!room/enter/)([a-z0-9_/]+)", src
    )
    check(not direct, f"驱动不直接 run 被测函数（除 room/enter；发现 {sorted(set(direct))[:5]}）")
    # 反作弊 2：不得直接伪造终局档案分 / 裂缝判定分
    forged_head = re.findall(r"set_score\(\s*\"#run\"\s*,\s*\"(ab_head|ab_last_stele|ab_marks)\"\s*,\s*([1-9]\d*)\s*\)", src)
    forged_rift = re.findall(
        r"set_score\(\s*\"#run\"\s*,\s*\"(ab_rift_fight|ab_rift_on|ab_rift_gate|ab_rift_sel)\"\s*,\s*([1-9]\d*)\s*\)", src
    )
    forged_phase = [v for v in re.findall(r"set_score\(\s*\"#run\"\s*,\s*\"ab_phase\"\s*,\s*(\d+)\s*\)", src)
                    if str(v) != "6"]
    forged_rift += [("ab_phase", v) for v in forged_phase]
    pending(not forged_head, f"驱动未伪造终局档案分（{forged_head[:3]}）")
    pending(not forged_rift, f"驱动未直接写入裂缝判定分（仅允许跳幕 ab_phase=6；发现 {forged_rift[:5]}）")
    # 反作弊 3：不得直接调用 finish/*、rift/open、rift/cleared、run/cleared、route/complete 的 RCON/函数
    bad_call = re.findall(
        r"function abyss:(rift/(?:open|cleared|select\d|dispatch|start_\w+|dismiss|event_done|shop_done)|"
        r"run/cleared(?:_main)?|finish/\w+|route/(?:complete|cleared|take\d)|event/(?:choose|opt))", src
    )
    check(not bad_call, f"驱动不直接调用裂缝/清场/终局函数（发现 {sorted(set(bad_call))[:5]}）")


# ---------------------------------------------------------------------------------------------
# 2. bot 脚本（复用 b4_verb_bot.mjs）
# ---------------------------------------------------------------------------------------------
def test_bot() -> None:
    section("2. bot tools/bot-e2e/b4_verb_bot.mjs：复用/存在/node --check/chat 与事件")
    if not BOT.is_file():
        check(False, f"bot 脚本存在: {BOT}")
        return
    check(True, f"bot 脚本存在: {BOT}（{BOT.stat().st_size} bytes）")
    src = _read(BOT)
    ok, err = _node_check(BOT)
    check(ok, f"`node --check b4_verb_bot.mjs` 通过{('：' + err) if (not ok and err) else ''}")
    check("JSON.stringify" in src and ("stdout" in src or "console.log" in src), "bot 输出 JSON 行")
    for name, pat in (
        ("login", r"['\"]login['\"]"), ("spawn", r"['\"]spawn['\"]"), ("message/chat", r"['\"](?:message|chat)['\"]"),
        ("title", r"['\"]title['\"]"), ("end/quit", r"['\"](?:end|quit|kicked)['\"]"),
    ):
        check(re.search(pat, src) is not None, f"bot 上报事件 {name}")
    for cmd in ("chat", "use", "entities"):
        check(re.search(rf"['\"]{cmd}['\"]|\b{cmd}\b", src) is not None, f"bot 支持 stdin 命令 {cmd}")
    pending("mineflayer" in src, "bot 基于 mineflayer")
    e2e_src = _read(E2E) if E2E.is_file() else ""
    check("b4_verb_bot.mjs" in e2e_src, "e2e_b8 驱动复用 b4_verb_bot.mjs（不另起 bot 脚本）")


# ---------------------------------------------------------------------------------------------
# 3. SUT 契约快照（只读 pack；防止 E2E 依据漂移）
# ---------------------------------------------------------------------------------------------
RIFT_FILES = (
    "rift/open.mcfunction", "rift/show.mcfunction", "rift/pick1.mcfunction", "rift/pick2.mcfunction",
    "rift/pick3.mcfunction", "rift/select1.mcfunction", "rift/select2.mcfunction", "rift/dispatch.mcfunction",
    "rift/start_fight.mcfunction", "rift/start_rest.mcfunction", "rift/start_event.mcfunction",
    "rift/start_shop.mcfunction", "rift/cleared.mcfunction", "rift/event_done.mcfunction",
    "rift/shop_done.mcfunction", "rift/dismiss.mcfunction", "rift/wave.mcfunction",
    "rift/resume_fight.mcfunction",
) + tuple(f"rift/line/{s}/{n}.mcfunction" for s in (1, 2) for n in ("fight", "elite", "rest", "event", "shop")) \
  + tuple(f"rift/wave/{w}/{n}.mcfunction" for w in (1, 2) for n in (1, 2, 3))
ROUTE_FILES = ("route/take1.mcfunction", "route/take2.mcfunction", "route/take3.mcfunction",
               "route/enter.mcfunction", "route/complete.mcfunction", "route/cleared.mcfunction",
               "route/show.mcfunction", "route/roll.mcfunction")
ROOM_FILES = ("room/arrive_fight.mcfunction", "room/fight_begin.mcfunction",
              "room/arrive_route.mcfunction", "room/arrive_stage.mcfunction")


def test_sut() -> None:
    section("3. SUT 契约快照（pack 的 rift/route/room/run/event/shop 与接线；只读）")
    missing = [f for f in RIFT_FILES + ROUTE_FILES + ROOM_FILES + ("run/cleared.mcfunction", "run/start.mcfunction",
                                                                   "run/cleanup.mcfunction", "run/reset_scores.mcfunction")
               if not (FUNCS / f).is_file()]
    check(not missing, f"rift/route/room/run 契约文件齐全（缺 {missing[:6]}）")

    # ---- rift/open ----
    t = _func("rift/open.mcfunction")
    for tok in ("#run ab_rift_gate 1", "#run ab_phase 7", "rift/show", "裂缝回廊", "未选择的路在低语"):
        check(tok in t, f"rift/open 含 `{tok}`")
    # ---- rift/show ----
    t = _func("rift/show.mcfunction")
    for tok in ("◆ ", "裂缝回廊", "未选择的路在裂缝中回响", "ab_rift1 matches 1", "ab_rift1 matches 5",
                "ab_rift2 matches 1", "ab_rift2 matches 5", "rift/line/1/fight", "rift/line/2/shop",
                "3", "【绕开】", "不入裂缝，继续前行", "/trigger ab_pick3 set 1",
                "/trigger ab_pick1/2/3 set 1 做出选择：", "/trigger ab_abandon set 1",
                "查看构筑", "第 ", "ab_act"):
        check(tok in t, f"rift/show 含 `{tok}`")
    # ---- 行文案 ----
    t = _func("rift/line/1/elite.mcfunction")
    for tok in ("【精英】", "精英伏击", "金币 +8 · 印记 +2 · 遗物 +1", "/trigger ab_pick1 set 1"):
        check(tok in t, f"rift/line/1/elite 含 `{tok}`")
    t = _func("rift/line/1/rest.mcfunction")
    for tok in ("【休整】", "余烬营地", "回复 8 生命", "/trigger ab_pick1 set 1"):
        check(tok in t, f"rift/line/1/rest 含 `{tok}`")
    t = _func("rift/line/2/fight.mcfunction")
    for tok in ("【战斗】", "死战岔路", "金币 +12 · 印记 +1", "/trigger ab_pick2 set 1"):
        check(tok in t, f"rift/line/2/fight 含 `{tok}`")
    # ---- pick/select/dispatch ----
    check("ab_phase matches 7" in _func("rift/pick1.mcfunction") and "rift/select1" in _func("rift/pick1.mcfunction"),
          "rift/pick1：phase 7 → rift/select1（空侧提示）")
    check("rift/select2" in _func("rift/pick2.mcfunction"), "rift/pick2：→ rift/select2")
    check("rift/dismiss" in _func("rift/pick3.mcfunction"), "rift/pick3：→ rift/dismiss")
    check("ab_rift_sel = #run ab_rift1" in _func("rift/select1.mcfunction")
          and "rift/dispatch" in _func("rift/select1.mcfunction"), "rift/select1：ab_rift_sel=ab_rift1 → dispatch")
    check("ab_rift_sel = #run ab_rift2" in _func("rift/select2.mcfunction"), "rift/select2：ab_rift_sel=ab_rift2")
    t = _func("rift/dispatch.mcfunction")
    for tok in ("ab_rift_sel matches 1", "ab_rift_sel matches 2", "rift/start_fight",
                "ab_rift_sel matches 3", "rift/start_rest", "ab_rift_sel matches 4", "rift/start_event",
                "ab_rift_sel matches 5", "rift/start_shop"):
        check(tok in t, f"rift/dispatch 含 `{tok}`")
    # ---- start_* ----
    t = _func("rift/start_fight.mcfunction")
    for tok in ("ab_rift_fight = #run ab_rift_sel", "#run ab_phase 1", "run/wave_start", "rift/wave",
                "裂缝回廊", "裂隙中的敌潮", "未选择的路在此回响——清空敌人！"):
        check(tok in t, f"rift/start_fight 含 `{tok}`")
    t = _func("rift/start_rest.mcfunction")
    for tok in ("instant_health 1 1", "rift/resume_fight", "你在裂缝中的余烬营地休整，回复 8 点生命。",
                "#run ab_rift1 0", "#run ab_rift2 0", "#run ab_rift_gate 0"):
        check(tok in t, f"rift/start_rest 含 `{tok}`")
    t = _func("rift/start_event.mcfunction")
    for tok in ("#run ab_rift_on 1", "#run ab_phase 4", "event/roll", "event/show", "另一条路上的奇遇"):
        check(tok in t, f"rift/start_event 含 `{tok}`")
    t = _func("rift/start_shop.mcfunction")
    for tok in ("#run ab_rift_on 1", "#run ab_phase 5", "shop/show", "流浪商人停在另一条路上"):
        check(tok in t, f"rift/start_shop 含 `{tok}`")
    for f, label in (("rift/event_done.mcfunction", "事件"), ("rift/shop_done.mcfunction", "商店")):
        t = _func(f)
        check("#run ab_rift_on 0" in t and "rift/resume_fight" in t, f"{label}完成：清 rift_on → rift/resume_fight")
    t = _func("rift/dismiss.mcfunction")
    for tok in ("#run ab_rift1 0", "#run ab_rift2 0", "#run ab_rift_gate 0", "rift/resume_fight", "你绕开了裂缝，继续前行。"):
        check(tok in t, f"rift/dismiss 含 `{tok}`")
    check("rift/wave/1" in _func("rift/wave.mcfunction") and "rift/wave/2" in _func("rift/wave.mcfunction"),
          "rift/wave：fight 1/2 → rift/wave/1|2")

    # ---- rift/cleared 奖励口径 ----
    t = _func("rift/cleared.mcfunction")
    for tok, label in (
        ("#gold ab_tmp 12", "fight=1 金币 12"), ("#gold ab_tmp 8", "fight=2 金币 8"),
        ("#marks ab_tmp 1", "fight=1 印记 1"), ("#marks ab_tmp 2", "fight=2 印记 2"),
        ("#t1 ab_tmp *= #run ab_lv7", "2×lv7 加成"), ("#gold ab_tmp += #t1 ab_tmp", "金币 += 2×lv7"),
        ("ab_syn4 matches 1 run scoreboard players add #gold ab_tmp 3", "syn4 +3"),
        ("ab_relic2 matches 1 run scoreboard players add #gold ab_tmp 3", "relic2 +3"),
        ("#gold ab_tmp matches ..0 run scoreboard players set #gold ab_tmp 0", "金币下限 0"),
        ("@s ab_gold += #gold ab_tmp", "入账 ab_gold"),
        ("#run ab_gold_total += #gold ab_tmp", "入账 ab_gold_total"),
        ("function abyss:marks_award", "经 marks_award 入账 ab_run_marks"),
        ("ab_relic1 matches 1 run effect give @s minecraft:instant_health 1 0 true", "relic1 回 1 点"),
        ("ab_rift_fight matches 2 run function abyss:relic/grant_random", "fight=2 掉遗物"),
        ("ab_rift_fight matches 2 if score #ok ab_tmp matches 0 run scoreboard players add @s ab_gold 10", "满遗物 +10 金"),
        ("遗物已集齐", "满遗物提示"),
        ("裂隙肃清！", "「裂隙肃清！」结算"),
        ("#run ab_rift_fight 0", "清 ab_rift_fight"),
    ):
        check(tok in t, f"rift/cleared：{label}")

    # ---- 接线（条件/顺序） ----
    t = _func("room/arrive_fight.mcfunction")
    for tok in ("#run ab_room matches 2", "#run ab_newact matches 1", "#run ab_rift1 matches 1..5",
                "abyss:rift/open", "ab_rift_gate matches 0", "abyss:room/fight_begin"):
        check(tok in t, f"room/arrive_fight 含 `{tok}`")
    t = _func("run/cleared.mcfunction")
    for tok in ("ab_node matches 1..2", "route/cleared", "ab_rift_fight matches 1..2", "rift/cleared",
                "ab_phase matches 1", "cleared_main"):
        check(tok in t, f"run/cleared 含 `{tok}`")
    t1, t2, t3 = (_func(f"route/take{i}.mcfunction") for i in (1, 2, 3))
    check("ab_rift1 = #offer2" in t1 and "ab_rift2 = #offer3" in t1 and "ab_node = #offer1" in t1,
          "route/take1：node=offer1、rift1=offer2、rift2=offer3")
    check("ab_rift1 = #offer1" in t2 and "ab_rift2 = #offer3" in t2 and "ab_node = #offer2" in t2,
          "route/take2：node=offer2、rift1=offer1、rift2=offer3")
    check("ab_rift1 = #offer1" in t3 and "ab_rift2 = #offer2" in t3 and "ab_node = #offer3" in t3,
          "route/take3：node=offer3、rift1=offer1、rift2=offer2")
    t = _func("event/choose1.mcfunction")
    check("unless score #run ab_rift_on matches 1 run function abyss:route/complete" in t
          and "ab_rift_on matches 1 run function abyss:rift/event_done" in t,
          "event/choose1：裂缝事件 → rift/event_done；普通事件 → route/complete")
    t = _func("shop/leave.mcfunction")
    check("unless score #run ab_rift_on matches 1 run function abyss:route/complete" in t
          and "ab_rift_on matches 1 run function abyss:rift/shop_done" in t,
          "shop/leave：裂缝商店 → rift/shop_done；普通商店 → route/complete")
    t = _func("run/reset_scores.mcfunction")
    for k in ("ab_rift1", "ab_rift2", "ab_rift_sel", "ab_rift_fight", "ab_rift_on", "ab_rift_gate"):
        check(f"#run {k} 0" in t, f"run/reset_scores 清 `{k}`（跨局重置裂缝槽）")
    check("run/reset_scores" in _func("run/start.mcfunction"),
          "run/start 调 run/reset_scores（新局 6 个裂缝槽归零）")
    chain = (_func("route/take1.mcfunction") + _func("route/complete.mcfunction")
             + _func("run/open_draft.mcfunction") + _func("run/next_act.mcfunction")
             + _func("run/go_fork.mcfunction") + _func("run/cleared_main.mcfunction"))
    check("run/reset_scores" not in chain,
          "route/take → next_act 链路不调 reset_scores（未选两路保留到下一幕战斗房）")


# ---------------------------------------------------------------------------------------------
# 4. 证据
# ---------------------------------------------------------------------------------------------
TOPICS = [
    (r"裂缝回廊", "裂缝菜单头"), (r"【绕开】", "绕开选项"), (r"你绕开了裂缝", "绕开提示"),
    (r"裂隙肃清", "裂隙清场结算"), (r"裂隙中的敌潮", "裂隙敌潮标题"), (r"遗物已集齐", "遗物集齐分支"),
    (r"获得遗物", "遗物获得提示"), (r"余烬营地休整", "休整回血"), (r"另一条路上的奇遇", "裂缝事件"),
    (r"流浪商人", "裂缝/岔路商店"), (r"深渊征服者", "victory 标题"), (r"已离开深渊", "abandon 标题"),
    (r"未选择的路在低语", "裂缝标题副标题"), (r"终局清理", "终局收尾"), (r"ab_rift_fight", "rift_fight 断言"),
]


def test_evidence() -> None:
    section("4. 证据 tests/evidence/b8-e2e-*（已生成则校验，未生成则 PENDING）")
    paths = {n: EVIDENCE_DIR / n for n in EVIDENCE_FILES}
    present = [n for n, p in paths.items() if p.is_file() and p.stat().st_size > 0]
    if not present:
        for n in EVIDENCE_FILES:
            pending(False, f"证据 {n} 已生成（实跑后存在）")
        pending(False, "证据 JSONL 可解析且含关键命令/事件")
        pending(False, "playthrough 含 N PASS / 0 FAIL / N 项（N≥640）与 A/I/Z 组/主题覆盖")
        pending(False, "server.log 无加载/执行错误且正常启停")
        return
    for n in EVIDENCE_FILES:
        p = paths[n]
        check(p.is_file() and p.stat().st_size > 0, f"证据 {n} 存在且非空（{p.stat().st_size if p.is_file() else 0} bytes）")

    # --- rcon.jsonl ---
    rpath = paths["b8-e2e-rcon.jsonl"]
    cmds: list[str] = []
    rlines_bad = 0
    if rpath.is_file():
        for ln in _read(rpath).splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                obj = json.loads(ln)
            except json.JSONDecodeError:
                rlines_bad += 1
                continue
            if isinstance(obj, dict):
                for k in ("cmd", "command", "c"):
                    if isinstance(obj.get(k), str):
                        cmds.append(obj[k])
                        break
        check(rlines_bad == 0 and len(cmds) >= 1200, f"rcon.jsonl 全部可解析且 ≥1200 条命令（{len(cmds)} 条，坏行 {rlines_bad}）")
        joined = "\n".join(cmds)
        for tok, label in (
            ("room/enter", "room/enter 进房"),
            ("kill @e[tag=ab_enemy]", "kill @e[tag=ab_enemy] 清场"),
            ("data get entity", "data get entity 读血/坐标"),
            ("effect give", "effect give 保护/回血"),
            ("damage", "damage 制造掉血"),
            ("gamerule naturalRegeneration", "naturalRegeneration 开关"),
            ("ab_rift1", "ab_rift1 读取"),
            ("ab_rift_gate", "ab_rift_gate 读取"),
            ("ab_head", "ab_head 档案读取"),
            ("#offer", "#offer 读取/编排"),
            ("#scav", "#scav 读取"),
            ("scoreboard players get #run ab_phase", "ab_phase 分数读取"),
            ("room/enter/2", "room/enter/2 战斗房 A"),
        ):
            check(tok in joined, f"rcon.jsonl 含 {label}（`{tok}`）")

    # --- bot.jsonl ---
    bpath = paths["b8-e2e-bot.jsonl"]
    if bpath.is_file():
        evs: list[dict] = []
        blines_bad = 0
        for ln in _read(bpath).splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                obj = json.loads(ln)
            except json.JSONDecodeError:
                blines_bad += 1
                continue
            if isinstance(obj, dict):
                evs.append(obj)
        kinds = {str(e.get("ev", "")) for e in evs}
        check(blines_bad == 0 and len(evs) >= 1000, f"bot.jsonl 全部可解析且 ≥1000 事件（{len(evs)} 条，坏行 {blines_bad}）")
        check("spawn" in kinds and "message" in kinds and "title" in kinds,
              f"bot.jsonl 有 spawn/message/title 事件（{sorted(kinds)}）")
        braw = _read(bpath)
        for tok, label in (
            ("/trigger ab_start", "真实聊天发 /trigger ab_start"),
            ("/trigger ab_pick1", "真实聊天发 /trigger ab_pick1（选卷/选路/裂缝）"),
            ("/trigger ab_pick3", "真实聊天发 /trigger ab_pick3（绕开）"),
            ("/trigger ab_leave", "真实聊天发 /trigger ab_leave（离店）"),
            ("/trigger ab_abandon", "真实聊天发 /trigger ab_abandon（放弃）"),
            ("裂缝回廊", "裂缝菜单/标题文案"),
            ("裂隙肃清", "裂隙清场结算文案"),
            ("裂隙中的敌潮", "裂缝敌潮标题"),
            ("另一条路上的奇遇", "裂缝事件标题"),
            ("流浪商人停在另一条路上", "裂缝商店标题"),
            ("你绕开了裂缝", "绕开提示"),
            ("余烬营地休整", "休整回血提示"),
            ("深渊征服者", "victory 标题"),
            ("已离开深渊", "abandon 标题"),
        ):
            check(tok in braw, f"bot.jsonl 抓到 {label}（`{tok}`）")
        check("chat_sent" in kinds or "chat" in kinds, "bot.jsonl 记录 chat_sent/chat（命令确由客户端发出）")

    # --- server.log ---
    spath = paths["b8-e2e-server.log"]
    if spath.is_file():
        stext = _read(spath)
        bad = [ln.strip()[:160] for ln in stext.splitlines() if LOG_BAD_RE.search(ln)]
        check(not bad, f"server.log 无函数加载/执行错误（坏行 {len(bad)}）")
        if bad:
            for b in bad[:8]:
                print(f"       bad: {b}")
        check("Done (" in stext, "server.log 有正常启动完成行 `Done (`")
        check(("Stopping server" in stext or "Stopping the server" in stext), "server.log 有正常停服行 `Stopping`")
        check("abyss" in stext.lower(), "server.log 加载了 abyss 数据包")
        check("RiftB8Bot" in stext, "server.log 记录客户端 RiftB8Bot 执行命令")

    # --- playthrough ---
    ppath = paths["b8-e2e-playthrough.txt"]
    if ppath.is_file():
        ptxt = _read(ppath)
        m = re.search(r"结果：\*\*(\d+) PASS / 0 FAIL / (\d+) 项\*\*", ptxt)
        check(m is not None and int(m.group(1)) == int(m.group(2)) and int(m.group(1)) >= 640,
              f"playthrough 汇总 = N PASS / 0 FAIL / N 项 且 N≥640（{m.group(0) if m else '未匹配'}）")
        npass = len(re.findall(r"\| PASS \|", ptxt))
        check(npass >= 640, f"playthrough 表格含 ≥640 个 PASS 行（{npass}）")
        groups = [g for g in ("A", "I", "Z") if re.search(rf"^### {g} 组", ptxt, re.M)]
        check(len(groups) == 3, f"playthrough 含 A/I/Z 三个分组（{''.join(groups)}）")
        hit = [label for pat, label in TOPICS if re.search(pat, ptxt)]
        check(len(hit) >= 11, f"playthrough 覆盖 ≥11/{len(TOPICS)} 主题（{len(hit)}：{'、'.join(hit)}）")
        for pat, label in (
            (r"e2e_b2=91 PASS / 0 FAIL", "e2e_b2=91 PASS / 0 FAIL"),
            (r"e2e_b3=106 PASS / 0 FAIL", "e2e_b3=106 PASS / 0 FAIL"),
            (r"e2e_b4=89 PASS / 0 FAIL", "e2e_b4=89 PASS / 0 FAIL"),
            (r"e2e_b5=105 PASS / 0 FAIL", "e2e_b5=105 PASS / 0 FAIL"),
            (r"gen_world --check 10/10", "gen_world --check 10/10"),
        ):
            pending(re.search(pat, ptxt) is not None, f"playthrough 回归摘要含 {label}")
        pending("未通过 `--regression`" not in ptxt, "playthrough 已由 --regression 写入回归摘要（非占位）")


# ---------------------------------------------------------------------------------------------
# 5. 报告 docs/research/2026-12-29-b8-rift-e2e.md
# ---------------------------------------------------------------------------------------------
def test_report() -> None:
    section("5. 报告 docs/research/2026-12-29-b8-rift-e2e.md（≤220 行/结构/证据/占位符）")
    if not REPORT.is_file():
        pending(False, f"报告存在: {REPORT}")
        return
    txt = _read(REPORT)
    lines = txt.splitlines()
    check(True, f"报告存在: {REPORT}（{len(lines)} 行，{len(txt)} chars）")
    check(len(lines) <= 220, f"报告 ≤220 行（{len(lines)} 行）")
    for label, pat in (
        ("依据来源/成功判据", r"依据来源|成功判据"),
        ("§1 环境与方法", r"环境"),
        ("§2 覆盖组设计", r"覆盖|分组设计"),
        ("§3 判据→实测", r"判据"),
        ("§4 未验证/边界", r"未验证"),
        ("§5 证据路径", r"证据"),
        ("§6 回归", r"回归"),
    ):
        check(re.search(pat, txt) is not None, f"报告含 {label}")
    for n in EVIDENCE_FILES:
        check(n in txt, f"报告链接/引用证据 {n}")
    check("b8-e2e-" in txt and "tests/evidence" in txt, "报告给出证据目录/路径")
    check("e2e_b8.py" in txt and "test_e2e_b8.py" in txt, "报告列出 e2e_b8.py 与 test_e2e_b8.py")
    check("未验证" in txt, "报告有未验证项说明")
    for pat, label in (
        (r"e2e_b2=91", "e2e_b2=91"),
        (r"e2e_b3=106", "e2e_b3=106"),
        (r"e2e_b4=89", "e2e_b4=89"),
        (r"e2e_b5=105", "e2e_b5=105"),
        (r"gen_world", "gen_world 回归"),
        (r"PASS\D{0,6}\d+|\d+\s*PASS", "PASS/FAIL 数字汇总"),
    ):
        pending(re.search(pat, txt) is not None, f"报告记录 {label}")
    check(re.search(r"\{\{|待填|TODO|PENDING|TBD", txt) is None, "报告已无占位符（{{待填}}/TODO/PENDING/TBD）")
    check(re.search(r"自评|限制|边界", txt) is not None, "报告含 限制/边界/自评")
    check("改动" in txt or "未改" in txt or "产品代码" in txt, "报告说明是否改动产品代码")


# ---------------------------------------------------------------------------------------------
# 6. 交付物范围/卫生
# ---------------------------------------------------------------------------------------------
def test_hygiene() -> None:
    section("6. 交付物范围与卫生")
    for p in (E2E, BOT, HERE / "test_e2e_b8.py", REPORT):
        check(p.exists(), f"交付物在位: {p}")
    for p in (REPO / "docs" / "versions" / "v4-slice.7.md",
              REPO / "docs" / "plans" / "2026-12-28-v4-taskboard.md"):
        check(p.is_file(), f"B8/任务板既有文件在位: {p.name}")
    if E2E.is_file():
        src = _read(E2E)
        check("PROJECT" in src or "bounty-abyss" in src or "__file__" in src, "驱动用 __file__/项目相对路径定位（非硬编码 CWD）")
        check("restore_main_pack" in src and "start_server" in src, "驱动自带部署/停服/恢复主 pack 收尾")
    pending(not any(p.name.startswith("tmp") or p.name.startswith("_") for p in EVIDENCE_DIR.glob("b8*")),
            "证据目录无 tmp/_ 残留（仅 b8-e2e-* 正式文件）")


def main() -> int:
    print("test_e2e_b8.py — B8 裂缝回廊 E2E 离线静态单测"
          + ("（--final：PENDING 升级为 FAIL）" if FINAL else "（骨架阶段：允许 PENDING）"))
    test_driver()
    test_bot()
    test_sut()
    test_evidence()
    test_report()
    test_hygiene()
    print(f"\nPASS {PASS} / PENDING {PENDING} / FAIL {FAIL}")
    if PENDING_MSGS:
        print("PENDING 项：")
        for m in PENDING_MSGS:
            print(f"  - {m}")
    if FAILED:
        print("FAIL 项：")
        for m in FAILED:
            print(f"  - {m}")
    print(f"RESULT: {'PASS' if FAIL == 0 else 'FAIL'}")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
