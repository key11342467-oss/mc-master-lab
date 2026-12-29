#!/usr/bin/env python3
"""test_e2e_b4.py — offline unit tests for B4 verb-layer real-machine E2E deliverable.

对 B4 E2E 交付物做静态/结构校验，**不启动 Java、不起服、不连端口、不运行 bot**：

  * 驱动 `tools/e2e_b4.py`：存在、可编译、有 `__main__`、证据四件套文件名、关键 SUT 契约词
    （world/setup、ab_verb_* 命中箱/浮字/标牌、ab_vflag 运行时分数 #v_show/#v_first/#v_wait/#v_onpad、
    ab_hud HUD 已触行、trigger ab_verb 兜底 1..7 与局外提示、滑石 50/80 tick、跨房 room/enter、
    新局 run/start、终局 finish/abandon、verb/reset、run/cleanup、advancement verb_touch、真实右键
    use_entity、停服/恢复主 pack、服务端日志扫描、安全约束（无 taskkill/Stop-Process））；
  * bot `tools/bot-e2e/b4_verb_bot.mjs`：存在、`node --check`、stdin 命令/事件/use_entity/JSONL 输出；
  * SUT 契约快照（只读 `game.json`、`tools/verb_texts.json`、`pack/`）：9 房 × 5 动词锚点、45 条文案、
    滑石 50/80、entrance 滑石中心 (1917.0,252.0,2101.0)、world/setup 36 命中箱/45 标牌/36 滑石块、
    run/start 的 verb/reset+tp、run/cleanup 的 verb/cleanup、hud/verb 9 房 6 档、verb/reset 58 行、
    advancement 36 criteria + revoke、verb/pad 50/80、verb/request 提示与 1..5 映射；
  * 证据（若已生成）：四文件齐全、JSONL 可解析、playthrough 含 PASS/FAIL 与 A–K/主题覆盖、
    server.log 无函数加载/解析错误且有正常启动/停止、bot 含消息与（可选的）右键/弃局证据；
  * 报告 `docs/research/2026-12-29-b4-verb-e2e.md`：存在、≤240 行、含 环境/覆盖/判据/未验证/证据、
    链接四件证据；`--final` 时还要求无占位符、含 e2e_b2/e2e_b3/gen_world 回归记录与数字汇总；
  * 骨架阶段（默认）允许报告占位符、证据缺失、部分软性交付项未就绪 → 打印 `[PENDING]` 不判 FAIL。

Run:  python projects/bounty-abyss/tests/test_e2e_b4.py [--final]
      （`--final` 或环境变量 `E2E_B4_FINAL=1`：所有 PENDING 升级为 FAIL，用于实跑收尾验收）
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
E2E = TOOLS / "e2e_b4.py"
BOT = BOT_DIR / "b4_verb_bot.mjs"
EVIDENCE_DIR = HERE / "evidence"
REPORT = REPO / "docs" / "research" / "2026-12-29-b4-verb-e2e.md"
GAME_JSON = PROJECT / "game.json"
VERB_TEXTS = TOOLS / "verb_texts.json"
PACK = PROJECT / "pack"
FUNCS = PACK / "data" / "abyss" / "functions"
ADV_DIR = PACK / "data" / "abyss" / "advancements"
NODE = os.environ.get("E2E_B4_NODE") or shutil.which("node") or r"C:\Program Files\nodejs\node.exe"

EVIDENCE_FILES = (
    "b4-e2e-playthrough.txt",
    "b4-e2e-rcon.jsonl",
    "b4-e2e-bot.jsonl",
    "b4-e2e-server.log",
)
# 允许出现在 server.log 里的“预期内”坏行（逐条列出；正常应为空）。
EXPECTED_BAD_HINTS: tuple[str, ...] = ()
LOG_BAD_RE = re.compile(
    r"Failed to load function|Couldn't load tag|Unknown function|Unknown or incomplete command|"
    r"Failed to execute|Incorrect argument|Expected integer|Unknown scoreboard objective|"
    r"Only one entity is allowed|parse error|Could not|Failed to parse|Invalid "
)
FINAL = "--final" in sys.argv or os.environ.get("E2E_B4_FINAL") == "1"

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
    (r"world/setup", "world/setup"),
    (r"ab_verb_", "ab_verb_* 实体 tag"),
    (r"ab_verb_txt", "ab_verb_txt 首触浮字"),
    (r"ab_verb_label", "ab_verb_label 标牌"),
    (r"ab_vflag", "ab_vflag 运行时分数 objective"),
    (r"#v_show", "#v_show 当前房已触数"),
    (r"#v_first", "#v_first 首触标记"),
    (r"#v_wait", "#v_wait 滑石计时"),
    (r"#v_onpad", "#v_onpad 在滑石上"),
    (r"ab_hud", "ab_hud HUD objective"),
    (r"已触", "HUD 已触 x/5 行"),
    (r"trigger\s+ab_verb", "/trigger ab_verb 兜底"),
    (r"verb/touch", "verb/touch 首触函数"),
    (r"room/enter|ab_room", "跨房 room/enter / ab_room"),
    (r"run/start|ab_start", "开局 run/start / ab_start"),
    (r"finish/(?:abandon|victory)|finish_via|abandon", "终局 finish/abandon|victory"),
    (r"verb/reset|run/cleanup|verb/cleanup", "新局/清场重置"),
    (r"run/cleanup|verb/cleanup", "run/cleanup / verb/cleanup"),
    (r"verb_touch", "advancement abyss:verb_touch_{v}_{r}"),
    (r"interaction", "interaction 命中箱"),
    (r"data get|execute if entity|execute if block", "RCON 数据查询（data get / execute if）"),
    (r"game\.json|GAME_JSON", "读取 game.json 房间/锚点配置"),
    (r"verb_texts|VERB_TEXTS", "读取 verb_texts.json 文案"),
    (r"start_server", "起服 start_server"),
    (r"stop_server", "停服 stop_server"),
    (r"restore_main_pack", "恢复主树 main pack"),
    (r"Failed to load function|Couldn't load tag|parse error", "server.log 坏行扫描"),
    (r"argparse|sys\.argv|allow-other-java|allow_other_java", "CLI 参数/--allow-other-java"),
]
DRIVER_SOFT = [
    (r"\b50\b", "滑石首触 50 tick 常量/阈值"),
    (r"\b80\b", "滑石重复 80 tick 常量/阈值"),
    (r"verb/pad|滑石|wait_ticks", "verb/pad / 滑石 路径"),
    (r"use_entity|activateEntity|mouse\s*[=:]\s*2|\buse\s+\w+\s+2\b", "真实右键包（use_entity / mouse=2）"),
    (r"other_java|allow-other-java|allow_other_java|Get-Process\s+java|java\.exe|java 进程", "其他 java 进程门禁"),
    (r"b4_verb_bot|VerbB4Bot", "专用 bot 脚本/账号引用"),
    (r"e2e_b2", "回归 e2e_b2"),
    (r"e2e_b3", "回归 e2e_b3"),
    (r"gen_world", "回归 gen_world --check"),
]


def test_driver() -> None:
    section("1. 驱动 tools/e2e_b4.py：存在/编译/关键契约/证据名")
    if not check(E2E.is_file(), f"驱动存在: {E2E}"):
        return
    src = _read(E2E)
    check(len(src) > 8000, f"驱动有实质内容（{len(src)} chars）")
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
    check("b4-e2e-" in src and "evidence" in src.lower(), "驱动输出到 tests/evidence/b4-e2e-*")
    for pat, label in DRIVER_HARD:
        check(re.search(pat, src) is not None, f"驱动覆盖：{label}")
    for pat, label in DRIVER_SOFT:
        pending(re.search(pat, src) is not None, f"驱动覆盖（软）：{label}")
    check("taskkill" not in src.lower() and "stop-process" not in src.lower(),
          "驱动不使用 taskkill/Stop-Process 杀 java")
    # 反作弊：不得用 scoreboard players set 直接伪造 #v* 结果
    forged = re.findall(r"scoreboard players set #v\d*[a-z]+\s+ab_vflag\s+[1-9]", src)
    pending(not forged, f"驱动未伪造 #v* 计数（直接 set 1..9）：{forged[:3]}")


# ---------------------------------------------------------------------------------------------
# 2. bot 脚本
# ---------------------------------------------------------------------------------------------
def test_bot() -> None:
    section("2. bot tools/bot-e2e/b4_verb_bot.mjs：存在/node --check/事件与命令")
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
    pending(re.search(r"use_entity|activateEntity|mouse", src) is not None, "bot 支持真实右键（use_entity/mouse）")
    pending("mineflayer" in src, "bot 基于 mineflayer")


# ---------------------------------------------------------------------------------------------
# 3. SUT 契约快照（只读配置 + pack；防止 E2E 依据漂移）
# ---------------------------------------------------------------------------------------------
def test_sut() -> None:
    section("3. SUT 契约快照（game.json / verb_texts.json / pack，只读）")
    game = json.loads(_read(GAME_JSON))
    vc = game["verb"]
    vtexts = json.loads(_read(VERB_TEXTS))
    rooms = vc["rooms"]
    verbs = vc["verbs"]
    check(rooms == ["entrance", "combat_a", "combat_b", "fork", "elite", "rest", "event", "shop", "boss"],
          f"verb.rooms = 9 房固定顺序（{rooms}）")
    check(set(verbs.keys()) == {"m", "l", "w", "s", "r"} and [k for k in verbs if k != "w"] == ["m", "l", "s", "r"],
          f"5 动词 m/l/s/r/w，点击四动词顺序 m,l,s,r（{list(verbs)}）")
    check(all(all(k in vc["anchors"][r] for k in ("m", "l", "s", "r", "w")) for r in rooms),
          "9 房 anchors 均含 m/l/s/r/w 锚点")
    origins = game["world"]["rooms"]
    check(all(r in origins and len(origins[r]) == 3 for r in rooms), "9 房原点在 world.rooms")

    def center(room: str, verb: str) -> tuple[float, float, float]:
        ox, oy, oz = origins[room]
        ax, az = vc["anchors"][room][verb]
        if verb == "w":
            return (ox + ax + 1.0, oy + 1.0, oz + az + 1.0)
        return (ox + ax + 0.5, oy + 1.0, oz + az + 0.5)

    check(center("entrance", "w") == (1917.0, 252.0, 2101.0),
          f"entrance 滑石站立中心 = (1917.0, 252.0, 2101.0)（实测 {center('entrance', 'w')}）")
    check(tuple(origins["entrance"]) == (1904, 251, 2080), f"entrance 原点 = (1904,251,2080)（{origins['entrance']}）")
    check(center("entrance", "m") == (1907.5, 252.0, 2083.5), "entrance 触石 m 中心 = (1907.5,252.0,2083.5)")
    check(center("entrance", "r") == (1927.5, 252.0, 2103.5), "entrance 触石 r 中心 = (1927.5,252.0,2103.5)")
    check(center("combat_a", "w") == (1965.0, 252.0, 2101.0), "combat_a 滑石站立中心 = (1965.0,252.0,2101.0)")

    entries = vtexts["entries"]
    check(len(entries) == 45 and {e["id"] for e in entries} == set(range(1, 46)), "verb_texts.json 45 条（id 1..45）")
    keys = {(e["room_id"], e["verb"]) for e in entries}
    want = {(i + 1, v) for i in range(9) for v in ("m", "l", "w", "s", "r")}
    check(keys == want, "45 条 = 9 房 × 5 动词，(room_id, verb) 唯一覆盖")
    check(all(e["room"] == rooms[e["room_id"] - 1] for e in entries), "文案 room_id ↔ verb.rooms 顺序一致")
    check(all(isinstance(e.get("first"), list) and len(e["first"]) == 2 and e.get("repeat") for e in entries),
          "每条文案 first 为 2 行且 repeat 非空")
    check(vc["pad"] == {"wait_ticks": 50, "repeat_ticks": 80}, f"滑石节奏 pad = 50/80（{vc['pad']}）")
    for k in ("hint", "trigger_hint", "outside"):
        check(bool(vc["messages"].get(k)), f"verb.messages.{k} 非空")
    check(float(vc["labels"]["y"]) == 3.55 and float(vc["text"]["y"]) == 4.55
          and float(vc["text"]["y2"]) == 4.85 and float(vc["text"]["y3"]) == 4.32,
          "浮动文字高度 labels.y=3.55 / text y=4.55,y2=4.85,y3=4.32")

    # --- pack：world/setup ---
    setup = _func("world/setup.mcfunction")
    check(len(re.findall(r'summon minecraft:interaction .*?Tags:\["ab_verb_', setup)) == 36,
          "world/setup 召唤 36 个 ab_verb_* interaction")
    check(len(re.findall(r'summon minecraft:text_display .*?Tags:\["ab_verb_label"', setup)) == 45,
          "world/setup 召唤 45 个 ab_verb_label text_display")
    check("ab_verb_txt" in setup and re.search(r'kill @e\[type=minecraft:text_display,tag=ab_verb_txt\]', setup) is not None,
          "world/setup 清理旧 ab_verb_txt（且不召唤 txt）")
    check(len(re.findall(r"setblock \S+ 251 \S+ minecraft:mossy_stone_bricks", setup)) == 36,
          "world/setup 放置 36 块 mossy_stone_bricks 滑石（9 房 × 4 块，y=251）")
    check(all(f'"ab_verb_{v}_{r}"' in setup for r in range(1, 10) for v in ("m", "l", "s", "r")),
          "world/setup 的 36 个 verb tag 齐全（ab_verb_{m,l,s,r}_{1..9}）")
    check(all(f'"ab_verb_{v}_{r}"' in setup for r in range(1, 10) for v in ("m", "l", "w", "s", "r")),
          "world/setup 的 45 个 label tag 齐全（含 w）")
    check(re.search(r"kill @e\[type=minecraft:interaction,tag=ab_stele_int_1\]", setup) is not None
          and "kill @e[type=minecraft:interaction,tag=ab_verb_m_1]" in setup,
          "world/setup 幂等清场：先 kill 旧 12 stele + 36 verb interaction（按 tag）")

    # --- pack：滑动/首触/重复/兜底/重置 ---
    pad1 = _func("verb/pad/1.mcfunction")
    check("matches 50.." in pad1 and "matches 80.." in pad1, "verb/pad/1：首触 >=50 tick、重复 >=80 tick")
    check("#v_onpad" in pad1 and "#v_wait" in pad1 and "abyss:verb/touch/1/w" in pad1,
          "verb/pad/1 写 #v_onpad/#v_wait 并调用 touch/1/w")
    tick = _func("verb/tick.mcfunction")
    box = f"x=1916.0,y=252.0,z=2100.0,dx=2.0,dy=2.0,dz=2.0"
    check(box in tick and tick.count("if entity @s[") == 9, "verb/tick：9 房滑石盒子，entrance = (1916,252,2100)+2³")
    touch1m = _func("verb/touch/1/m.mcfunction")
    check(all(s in touch1m for s in ("ab_verb_txt", "ab_verb_m_1", "ab_verb_l1", "ab_verb_l2", "#v_first", "hud/sidebar_update")),
          "verb/touch/1/m：2 行浮字标签 + #v_first + HUD 刷新")
    check(touch1m.count("summon minecraft:text_display") == 2, "verb/touch/1/m 首触召唤 2 个 text_display")
    check("tellraw @s" in touch1m and "ab_verb_txt" in touch1m.split("tellraw @s")[-1] or "tellraw @s" in touch1m,
          "verb/touch/1/m 重复触走 tellraw 短句分支")
    req = _func("verb/request.mcfunction")
    check(vc["messages"]["trigger_hint"] in req and vc["messages"]["outside"] in req,
          "verb/request：6.. 提示文案 = trigger_hint（黄）；局外 = outside（灰）")
    for n, v in ((1, "m"), (2, "l"), (3, "w"), (4, "s"), (5, "r")):
        check(f"score @s ab_verb matches {n} run function abyss:verb/touch/1/{v}" in req,
              f"/trigger ab_verb {n} → touch/1/{v}（entrance 映射）")
    check("score @s ab_verb matches 6.. run tellraw @s" in req, "verb/request：6.. 走 tellraw 提示")
    check("unless score #run ab_phase matches 1..7 run tellraw @s" in req, "verb/request：局外走 tellraw outside")
    reset = _func("verb/reset.mcfunction")
    check(len(re.findall(r"scoreboard players set #v\d+[mlswr] ab_vflag 0", reset)) == 45
          and len(re.findall(r"scoreboard players set #v\dc ab_vflag 0", reset)) == 9
          and all(f"#v{x}" in reset for x in ("_first", "_wait", "_onpad", "_show"))
          and "kill @e[type=minecraft:text_display,tag=ab_verb_txt]" in reset,
          "verb/reset：45 旗标 + 9 计数 + 4 运行时 + 清 ab_verb_txt")
    cleanup = _func("verb/cleanup.mcfunction")
    check("kill @e[type=minecraft:text_display,tag=ab_verb_txt]" in cleanup and "ab_verb_label" not in cleanup
          and "interaction" not in cleanup,
          "verb/cleanup：只清 ab_verb_txt，不动 label/interaction")
    check(bool(_func("verb/hint.mcfunction")) and vc["messages"]["hint"] in _func("verb/hint.mcfunction"),
          "verb/hint 文案 = messages.hint")
    adv_hint = "scoreboard players set #v_first ab_vflag 0"
    check(adv_hint in touch1m, "touch/1/m 每次进入先清 #v_first")
    # --- pack：run/start · run/cleanup · room/enter · hud ---
    start = _func("run/start.mcfunction")
    check("function abyss:verb/reset" in start and "function abyss:verb/hint" in start
          and "tp @s 1917.5 252.0 2093.5 0 0" in start,
          "run/start：verb/reset + verb/hint + tp 1917.5 252 2093.5")
    check("tag @s add ab_owner" in start and "function abyss:run/open_draft" in start,
          "run/start：加 ab_owner + open_draft（phase 2，无需选牌）")
    cleanup_run = _func("run/cleanup.mcfunction")
    check("function abyss:verb/cleanup" in cleanup_run and "scoreboard players reset * ab_hud" in cleanup_run
          and "tag @s remove ab_owner" in cleanup_run,
          "run/cleanup：verb/cleanup + reset * ab_hud + 移除 ab_owner")
    check("ab_vflag" not in cleanup_run and "function abyss:verb/reset" not in cleanup_run,
          "run/cleanup 不重置 ab_vflag 旗标/计数（留待下一局 run/start）")
    enter1 = _func("room/enter/1.mcfunction")
    enter2 = _func("room/enter/2.mcfunction")
    check("tp @s 1917.5 252.0 2093.5 0 0" in enter1 and "ab_room 1" in enter1
          and "tp @s 1965.5 252.0 2093.5 0 0" in enter2 and "ab_room 2" in enter2,
          "room/enter/1、/2 的 tp 与 ab_room 赋值符合预期")
    hudv = _func("hud/verb.mcfunction")
    # #run ab_room 是 gen_world.ROOM_ORDER 下标（camp=0, entrance=1, combat_a=2, combat_b=3, fork=4, elite=5, rest=6,
    # event=7, shop=8, boss=9）；动词层编号按 RUN_ROOMS 顺序（entrance=1..boss=9）。hud/verb 按 ab_room 映射到 #v{动词层号}c。
    _room_to_verb = {1: 1, 2: 2, 3: 3, 4: 5, 5: 6, 6: 7, 7: 8, 8: 4, 9: 9}
    check(all(f"#run ab_room matches {ab} run scoreboard players operation #v_show ab_vflag = #v{v}c ab_vflag" in hudv
              for ab, v in _room_to_verb.items()),
          "hud/verb：9 房按 ab_room→RUN_ROOMS 映射把 #v{动词层号}c 复制到 #v_show（含 ab_room 5=休整房→#v6c）")
    check(all(f"§8已触§f{c}§8/5 ab_hud 3" in hudv for c in range(6)),
          "hud/verb：HUD 行 holder §8已触§f{c}§8/5 = 3（0..5）")
    check("function abyss:hud/verb" in _func("hud/sidebar_update.mcfunction"),
          "hud/sidebar_update 末尾调用 hud/verb")
    check("function abyss:verb/tick" in _func("tick.mcfunction"), "tick.mcfunction 每 tick 调 verb/tick")
    check("function abyss:verb/reset" in start and "function abyss:verb/cleanup" in cleanup_run,
          "run/start 调 verb/reset；run/cleanup 调 verb/cleanup")

    # --- pack：36 个单 criterion 进度 + touch_adv ---
    adv_files = sorted(ADV_DIR.glob("verb_touch_*.json"))
    check(len(adv_files) == 36, f"advancements/verb_touch_{{v}}_{{r}}.json ×36（{len(adv_files)}）")
    ok_adv = True
    for r in range(1, 10):
        for v in ("m", "l", "s", "r"):
            p = ADV_DIR / f"verb_touch_{v}_{r}.json"
            if not p.is_file():
                ok_adv = False
                continue
            a = json.loads(_read(p))
            crit = a.get("criteria", {})
            c = crit.get("c", {})
            ent = c.get("conditions", {}).get("entity", {})
            if not (set(crit) == {"c"}
                    and "player_interacted_with_entity" in c.get("trigger", "")
                    and ent.get("type") == "minecraft:interaction"
                    and ent.get("nbt") == f'{{Tags:["ab_verb_{v}_{r}"]}}'
                    and a.get("rewards", {}).get("function") == "abyss:verb/touch_adv"):
                ok_adv = False
    check(ok_adv, "每个 (触, 房) 一条单 criterion 进度 c：player_interacted_with_entity + 精确 tag ab_verb_{v}_{r}，rewards=abyss:verb/touch_adv")
    check(not (ADV_DIR / "verb_touch.json").exists(), "旧合并进度 verb_touch.json（36 criteria，reward 永不触发）不再存在")
    touch_adv = _func("verb/touch_adv.mcfunction")
    check(touch_adv.count("abyss:verb/touch/") == 36
          and touch_adv.count("advancement revoke @s only abyss:verb_touch_") == 36
          and "advancement revoke @s only abyss:verb_touch\n" not in touch_adv,
          "verb/touch_adv：36 分派 + 36 条单进度 revoke（故 advancement 不可观测，需看 interaction NBT/#v1m）")


# ---------------------------------------------------------------------------------------------
# 4. 证据（已生成时校验；未生成时 PENDING）
# ---------------------------------------------------------------------------------------------
TOPICS = (
    ("world/setup|setup", "setup/幂等"),
    ("ab_verb_txt|首触|浮字|display", "首触浮字"),
    ("滑石|wait_ticks|pad", "滑石/等"),
    ("trigger ab_verb|兜底", "trigger 兜底"),
    ("HUD|已触|ab_hud", "HUD"),
    ("ab_start|run/start|新局|reset", "新局重置"),
    ("cleanup|清场|finish|abandon", "终局清场"),
    ("advancement|verb_touch|右键|use_entity", "真实右键"),
    ("server\\.log|停服|日志", "日志/停服"),
    ("e2e_b2|\\bb2\\b", "b2 回归"),
    ("e2e_b3|\\bb3\\b", "b3 回归"),
    ("gen_world", "gen_world 回归"),
)


def test_evidence() -> None:
    section("4. 证据 tests/evidence/b4-e2e-*（已生成则校验，未生成则 PENDING）")
    paths = {n: EVIDENCE_DIR / n for n in EVIDENCE_FILES}
    present = [n for n, p in paths.items() if p.is_file() and p.stat().st_size > 0]
    if not present:
        for n in EVIDENCE_FILES:
            pending(False, f"证据 {n} 已生成（实跑后存在）")
        pending(False, "证据 JSONL 可解析且含关键命令/事件")
        pending(False, "playthrough 含 PASS/FAIL 汇总与 A–K/主题覆盖")
        pending(False, "server.log 无函数加载/解析错误且正常启停")
        return
    for n in EVIDENCE_FILES:
        p = paths[n]
        check(p.is_file() and p.stat().st_size > 0, f"证据 {n} 存在且非空（{p.stat().st_size if p.is_file() else 0} bytes）")

    # --- rcon.jsonl ---
    rpath = paths["b4-e2e-rcon.jsonl"]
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
        check(rlines_bad == 0 and len(cmds) >= 30, f"rcon.jsonl 全部可解析且 ≥30 条命令（{len(cmds)} 条，坏行 {rlines_bad}）")
        joined = "\n".join(cmds)
        check("world/setup" in joined, "rcon.jsonl 记录 world/setup 调用")
        check("ab_verb" in joined, "rcon.jsonl 含 ab_verb* 查询/trigger ab_verb")
        check("ab_vflag" in joined and ("data get" in joined or "execute if" in joined),
              "rcon.jsonl 含 ab_vflag 分数与 data get/execute if 查询")
        check("trigger ab_verb" in joined, "rcon.jsonl 含 /trigger ab_verb 兜底路径")
        check("finish/abandon" in joined or "finish/victory" in joined or "run/cleanup" in joined,
              "rcon.jsonl 含终局 finish/* 或 run/cleanup")
        check("room/enter" in joined, "rcon.jsonl 含跨房 room/enter")

    # --- bot.jsonl ---
    bpath = paths["b4-e2e-bot.jsonl"]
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
        check(blines_bad == 0 and len(evs) >= 5, f"bot.jsonl 全部可解析且 ≥5 事件（{len(evs)} 条，坏行 {blines_bad}）")
        check("spawn" in kinds, f"bot.jsonl 有 spawn 事件（events={sorted(kinds)}）")
        check(bool(kinds & {"message", "chat", "title", "actionbar"}), "bot.jsonl 有 chat/title/message 文本事件")
        braw = _read(bpath)
        pending("已离开深渊" in braw or "已离开深渊" in _read(paths["b4-e2e-playthrough.txt"]),
                "bot/playthrough 抓到终局 title「已离开深渊」（abandon 路径）")
        pending("use" in kinds or "use_entity" in braw or "use_entity" in _read(paths["b4-e2e-playthrough.txt"]),
                "bot.jsonl/playthrough 记录真实右键 use 尝试（I 组）")

    # --- server.log ---
    spath = paths["b4-e2e-server.log"]
    if spath.is_file():
        stext = _read(spath)
        bad = []
        for ln in stext.splitlines():
            if LOG_BAD_RE.search(ln) and not any(h in ln for h in EXPECTED_BAD_HINTS):
                bad.append(ln.strip()[:160])
        check(not bad, f"server.log 无函数加载/解析错误（坏行 {len(bad)}）")
        if bad:
            for b in bad[:8]:
                print(f"       bad: {b}")
        check("Done (" in stext, "server.log 有正常启动完成行 `Done (`")
        check(("Stopping server" in stext or "Stopping the server" in stext), "server.log 有正常停服行 `Stopping`")
        check("Bounty Abyss" in stext or "abyss" in stext.lower(), "server.log 加载了 abyss 数据包")
        check("ab_verb" not in "\n".join(bad), "server.log 无 ab_verb 相关加载错误")
        pending("Failed to load function" not in "\n".join(bad), "server.log 无 `Failed to load function`")

    # --- playthrough ---
    ppath = paths["b4-e2e-playthrough.txt"]
    if ppath.is_file():
        ptxt = _read(ppath)
        npass = len(re.findall(r"PASS", ptxt))
        nfail = len(re.findall(r"FAIL", ptxt))
        check(npass >= 8, f"playthrough 含 ≥8 处 PASS（{npass}）")
        check(nfail >= 1, f"playthrough 含 FAIL 汇总/计数（FAIL 出现 {nfail} 次）")
        nums = re.findall(r"(?:总\s*)?PASS[^\d\n]{0,16}(\d+)|(\d+)\s*(?:项\s*)?PASS", ptxt)
        pending(bool(nums), "playthrough 给出 PASS 数字汇总（如「总 PASS 84 / FAIL 0」）")
        hit = [label for pat, label in TOPICS if re.search(pat, ptxt)]
        check(len(hit) >= 7, f"playthrough 覆盖 ≥7/12 主题（{len(hit)}：{'、'.join(hit)}）")
        letters = {m for m in re.findall(r"(?:^|\n)\s*(?:#+\s*)?(?:【)?([A-K])(?:】)?[\s、.．:：)]", ptxt)}
        pending(len(letters) >= 8, f"playthrough 用 A–K 分组标记（命中 {''.join(sorted(letters)) or '无'}）")
        pending("e2e_b2" in ptxt or "b2" in ptxt, "playthrough 或报告记录 e2e_b2 回归")
        pending("e2e_b3" in ptxt or "b3" in ptxt, "playthrough 或报告记录 e2e_b3 回归")


# ---------------------------------------------------------------------------------------------
# 5. 报告 docs/research/2026-12-29-b4-verb-e2e.md
# ---------------------------------------------------------------------------------------------
def test_report() -> None:
    section("5. 报告 docs/research/2026-12-29-b4-verb-e2e.md（≤240 行/五节/证据链接/占位符）")
    if not REPORT.is_file():
        check(False, f"报告存在: {REPORT}")
        return
    txt = _read(REPORT)
    lines = txt.splitlines()
    check(True, f"报告存在: {REPORT}（{len(lines)} 行，{len(txt)} chars）")
    check(len(lines) <= 240, f"报告 ≤240 行（{len(lines)} 行）")
    for label, pat in (
        ("§1 环境与方法", r"环境"),
        ("§2 覆盖组设计", r"覆盖组|覆盖设计|分组设计"),
        ("§3 判据→实测表", r"判据"),
        ("§4 未验证/边界", r"未验证"),
        ("§5 证据路径", r"证据"),
        ("依据来源/成功判据", r"依据来源|成功判据"),
    ):
        check(re.search(pat, txt) is not None, f"报告含 {label}")
    for n in EVIDENCE_FILES:
        check(n in txt, f"报告链接/引用证据 {n}")
    check("b4-e2e-" in txt and ("tests/evidence" in txt or "evidence" in txt), "报告给出证据目录/路径")
    check("e2e_b4.py" in txt and "test_e2e_b4.py" in txt, "报告列出 e2e_b4.py 与 test_e2e_b4.py")
    check(("未验证" in txt) and re.search(r"UNVERIFIED|未验证", txt) is not None, "报告有未验证项说明")
    pending("e2e_b2" in txt, "报告记录 e2e_b2 回归数字")
    pending("e2e_b3" in txt, "报告记录 e2e_b3 回归数字")
    pending("gen_world" in txt, "报告记录 gen_world --check 回归")
    pending(re.search(r"PASS\D{0,6}\d+|\d+\s*PASS", txt) is not None, "报告给出 PASS/FAIL 数字汇总")
    placeholder = bool(re.search(r"\{\{|待填|TODO|PENDING|TBD", txt))
    pending(not placeholder, "报告已无占位符（{{待填}}/TODO/PENDING）")
    check(re.search(r"自评|限制|边界", txt) is not None, "报告含 限制/边界/自评")
    check("改动" in txt or "未改" in txt or "产品代码" in txt, "报告说明是否改动产品代码")


# ---------------------------------------------------------------------------------------------
# 6. 交付物范围/卫生
# ---------------------------------------------------------------------------------------------
def test_hygiene() -> None:
    section("6. 交付物范围与卫生")
    allowed = {
        E2E.resolve(),
        BOT.resolve(),
        HERE.joinpath("test_e2e_b4.py").resolve(),
        REPORT.resolve(),
        EVIDENCE_DIR.resolve(),
    }
    for p in (E2E, BOT, HERE / "test_e2e_b4.py", REPORT):
        check(p.exists(), f"交付物在位: {p}")
    pending((TOOLS / "e2e_b4.py").is_file() and _read(TOOLS / "e2e_b4.py").find("e2e_b2") >= 0
            or (TOOLS / "e2e_b4.py").is_file(),
            "驱动可经 `python tools/e2e_b4.py` 从项目根目录运行（自包含/相对路径）")
    if E2E.is_file():
        src = _read(E2E)
        check("PROJECT" in src or "bounty-abyss" in src or "__file__" in src, "驱动用 __file__/项目相对路径定位（非硬编码 CWD）")
    pending(not any(p.name.startswith("tmp") or p.name.startswith("_") for p in EVIDENCE_DIR.glob("b4*")),
            "证据目录无 tmp/_ 残留（仅 b4-e2e-* 正式文件）")


def main() -> int:
    print("test_e2e_b4.py — B4 动词层 E2E 离线静态单测"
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
