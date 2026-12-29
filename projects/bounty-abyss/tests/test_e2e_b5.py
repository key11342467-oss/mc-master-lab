#!/usr/bin/env python3
"""test_e2e_b5.py — offline unit tests for B5/B6 (确认与翻面) real-machine E2E deliverable.

对 B5/B6 E2E 交付物做静态/结构校验，**不启动 Java、不起服、不连端口、不运行 bot**：

  * 驱动 `tools/e2e_b5.py`：存在、可编译、有 `__main__`、证据四件套文件名、关键 SUT 契约词
    （`ab_word`/`ab_confirm`/`#cw`/`#fl`/`#c_cnt`、`trigger ab_word`、`confirm/hint` 热重载探针、
    `confirm/reset`、`flip_*`、`/reload`、`room/enter`、`ab_start`、`finish/abandon`、回归摘要
    `--regression`、`--allow-other-java`、`restore_main_pack`、日志扫描）；反作弊（不得直接 set
    `#cw/#fl/#c_cnt` 伪造状态）；不用 taskkill/Stop-Process 杀 java；
  * bot `tools/bot-e2e/b4_verb_bot.mjs`：驱动复用该 bot；`node --check`、chat 命令、JSONL 事件；
  * SUT 契约快照（只读 `game.json`、`tools/confirm_words.json`、`tools/flip_texts.json`、`pack/`）：
    - B5 确认协议：9 词（灯门影火石水字风归=1..9）、9 簇 × 12 词、额度 2、4 条消息；confirm 23 函数
      （save/record/bad/hint/reset + on_wait 1..9 + go 1..9）；`confirm/record` 按 `ab_room`→`#cw`
      映射（1→1,2→2,3→3,4→5,5→6,6→7,7→8,8→4,9→9，即 cw 序=动词层 RUN_ROOMS 序）登记 `@s ab_word`；
      `confirm/on_wait` 条件（phase 1..6 / fl=0 / c_cnt≤1 / cw 1..9）；`confirm/go` 置 fl、额度+1、
      调 `flip/{r}` 与 9 条 `flip/text` 分派、清 cw、刷 HUD；`hud/confirm` 三档 holder；
      `player/triggers` 的 `ab_word 1..9→save`、`10..→bad`、清零与 enable；`lobby/help` 含说词帮助；
      `run/start` 顺序（world/setup→reset_scores→verb/reset→confirm/reset→echo/apply；末尾
      confirm/hint 紧接 verb/hint）；`run/cleanup` 调 confirm/reset；`load` 初始化 9×(cw,fl)+c_cnt；
    - B6 翻面：`flip.rooms` 9 房 × 3 类（visual=fork/shop/boss；light=combat_a/elite/rest；
      block=entrance/combat_b/event）、逐房 ops 数 = 1/16/5/2/1/10/3/2/2、额外浮字 fork1/shop2/boss1、
      text_at（rest/shop z=16.5，其余 13.5）；pack：`flip/1..9` 含 playsound + N 条 fill/setblock +
      额外条数；`flip/text/{r}/{w}` ×81 共 162 条 summon（+4 条额外=166 条 `ab_flip_txt`），
      tag `ab_flip_txt`/`ab_flip_{room}`/`ab_flip_w{w}`/`ab_flip_{room}_l1|_l2`，base 色 gold+yellow、
      额外色 aqua；关键格：entrance `oxidized_copper replace gold_block`、combat_b 4 替换 + 錾制黑石
      回写、fork `glowstone replace sea_lantern`、elite `redstone_lamp[lit=false]`、rest
      `soul_campfire[lit=true]`×4 + `soul_lantern[hanging=true]`×6、event 3 替换、shop/boss 旗帜；
    - 模块接线：9 个 `verb/touch/{r}/w` 末尾调 `confirm/on_wait/{r}`（m/l/s/r 不调）；B4 的 36 个
      单 criterion 进度与 B2 的 12 个读碑进度仍在（48 个 advancements），B5/B6 不走 advancement；
  * 证据 `tests/evidence/b5-e2e-*`（若已生成）：JSONL 可解析、rcon ≥600、bot ≥30；rcon 含
    world/setup、room/enter、finish/abandon、data get entity、execute if block、confirm/hint、reload、
    `#cw`/`ab_confirm`、`ab_flip_txt`；bot 含局外/越界/提示消息、`/trigger ab_word`、`已离开深渊`；
    playthrough 有 `105 PASS`/`0 FAIL`、A–G 组、主题覆盖、回归数字（e2e_b2=91 / e2e_b3=106 /
    e2e_b4=89 / gen_world）；server.log 无加载/执行错误且 Done/Stopping/Reloading 正常；
  * 报告 `docs/research/2026-12-29-b5-confirm-flip-e2e.md`：存在、≤220 行、含 依据来源/成功判据、
    环境/覆盖组/判据/未验证/证据/回归、证据四文件名、e2e_b5.py 与 test_e2e_b5.py、e2e_b2/b3/b4 与
    gen_world 回归数字、改动说明、无占位符；
  * 骨架阶段（默认）允许缺陷/未生成项 → 打印 `[PENDING]` 不判 FAIL；`--final` 时 PENDING 升级。

Run:  python projects/bounty-abyss/tests/test_e2e_b5.py [--final]
      （`--final` 或环境变量 `E2E_B5_FINAL=1`：所有 PENDING 升级为 FAIL，用于实跑收尾验收）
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
E2E = TOOLS / "e2e_b5.py"
BOT = BOT_DIR / "b4_verb_bot.mjs"
EVIDENCE_DIR = HERE / "evidence"
REPORT = REPO / "docs" / "research" / "2026-12-29-b5-confirm-flip-e2e.md"
GAME_JSON = PROJECT / "game.json"
CONFIRM_WORDS = TOOLS / "confirm_words.json"
FLIP_TEXTS = TOOLS / "flip_texts.json"
PACK = PROJECT / "pack"
FUNCS = PACK / "data" / "abyss" / "functions"
ADV_DIR = PACK / "data" / "abyss" / "advancements"
NODE = os.environ.get("E2E_B5_NODE") or shutil.which("node") or r"C:\Program Files\nodejs\node.exe"

EVIDENCE_FILES = (
    "b5-e2e-playthrough.txt",
    "b5-e2e-rcon.jsonl",
    "b5-e2e-bot.jsonl",
    "b5-e2e-server.log",
)
EXPECTED_BAD_HINTS: tuple[str, ...] = ()
LOG_BAD_RE = re.compile(
    r"Failed to load function|Couldn't load tag|Unknown function|Unknown or incomplete command|"
    r"Failed to execute|Incorrect argument|Expected integer|Unknown scoreboard objective|"
    r"Only one entity is allowed|parse error|Could not|Failed to parse|Invalid "
)
FINAL = "--final" in sys.argv or os.environ.get("E2E_B5_FINAL") == "1"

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
    (r"ab_word", "ab_word 说词触发口"),
    (r"trigger\s+ab_word", "/trigger ab_word 说词"),
    (r"ab_confirm", "ab_confirm 确认/翻面 objective"),
    (r"ab_flip_", "ab_flip_* 浮字分类 tag"),
    (r"confirm/hint", "confirm/hint 热重载探针"),
    (r"confirm/reset", "confirm/reset 新局/清场"),
    (r"#cw", "#cw 词位读取"),
    (r"#c_cnt", "#c_cnt 额度读取"),
    (r"#fl|def fl\(|\bfl\(ctx", "#fl 翻面标记读取"),
    (r"room/enter|ab_room", "room/enter / ab_room 房间切换"),
    (r"ab_start", "开局 ab_start"),
    (r"finish/abandon", "终局 finish/abandon"),
    (r"restore_main_pack", "恢复主树 main pack"),
    (r"start_server", "起服 start_server"),
    (r"stop_server", "停服 stop_server"),
    (r"Failed to execute|Failed to load function", "server.log 坏行扫描"),
    (r"/reload|reload", "热重载 /reload"),
    (r"b4_verb_bot", "复用 bot 脚本 b4_verb_bot.mjs"),
    (r"FlipB5Bot", "专用账号 FlipB5Bot"),
    (r"b5-e2e-", "证据前缀 b5-e2e-"),
    (r"evidence", "evidence 证据目录"),
    (r"--allow-other-java|allow_other_java", "其他 java 进程门禁"),
    (r"--regression|REGRESSION", "回归摘要 --regression"),
    (r"e2e_b2", "回归 e2e_b2"),
    (r"e2e_b3", "回归 e2e_b3"),
    (r"e2e_b4", "回归 e2e_b4"),
    (r"gen_world", "回归 gen_world --check"),
    (r"argparse", "CLI argparse"),
]
DRIVER_SOFT = [
    (r"不是说话的时候|局外", "局外说词只提示"),
    (r"没听清|越界|bad", "越界词只提示"),
    (r"保留|独立登记|相邻", "词按房保留/相邻房互不覆盖"),
    (r"额度|max_flips|第三间", "额度 2 检查"),
    (r"收局不重置|跨局|上一局", "收局不重置方块/跨局保留"),
    (r"HUD|里侧", "HUD 里侧行"),
    (r"额外|extra", "额外浮字（fork/shop/boss）"),
    (r"不重翻|重发|D1", "已翻面不重翻/不重发"),
]


def test_driver() -> None:
    section("1. 驱动 tools/e2e_b5.py：存在/编译/关键契约/证据名")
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
    for pat, label in DRIVER_HARD:
        check(re.search(pat, src) is not None, f"驱动覆盖：{label}")
    for pat, label in DRIVER_SOFT:
        pending(re.search(pat, src) is not None, f"驱动覆盖（软）：{label}")
    check("taskkill" not in src.lower() and "stop-process" not in src.lower(),
          "驱动不使用 taskkill/Stop-Process 杀 java")
    # 反作弊：不得直接 set #cw/#fl/#c_cnt 为非零，或 set_score ab_confirm 为非零
    forged_cmd = re.findall(r"scoreboard players set #(?:cw\d?|fl\d?|c_cnt)\s+ab_confirm\s+[1-9]", src)
    forged_api = re.findall(r"set_score\(\s*\"[^\"]*\"\s*,\s*\"ab_confirm\"\s*,\s*([1-9]\d*)\s*\)", src)
    pending(not forged_cmd and not forged_api,
            f"驱动未伪造 #cw/#fl/#c_cnt 状态（命令={forged_cmd[:3]}，API={forged_api[:3]}）")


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
    check("b4_verb_bot.mjs" in e2e_src, "e2e_b5 驱动复用 b4_verb_bot.mjs（不另起 bot 脚本）")


# ---------------------------------------------------------------------------------------------
# 3. SUT 契约快照（只读配置 + pack；防止 E2E 依据漂移）
# ---------------------------------------------------------------------------------------------
ROOMS = ["entrance", "combat_a", "combat_b", "fork", "elite", "rest", "event", "shop", "boss"]
# ab_room（gen_world 序：entrance=1, combat_a=2, combat_b=3, fork=8, elite=4, rest=5, event=6, shop=7, boss=9）
# → #cw（动词层 RUN_ROOMS 序：entrance=1 … fork=4, elite=5, rest=6, event=7, shop=8, boss=9）
AB_TO_CW = {1: 1, 2: 2, 3: 3, 4: 5, 5: 6, 6: 7, 7: 8, 8: 4, 9: 9}
KINDS = {
    "entrance": "block", "combat_a": "light", "combat_b": "block",
    "fork": "visual", "elite": "light", "rest": "light",
    "event": "block", "shop": "visual", "boss": "visual",
}
OPS_N = {"entrance": 1, "combat_a": 16, "combat_b": 5, "fork": 2, "elite": 1,
         "rest": 10, "event": 3, "shop": 2, "boss": 2}
EXTRAS_N = {"entrance": 0, "combat_a": 0, "combat_b": 0, "fork": 1, "elite": 0,
            "rest": 0, "event": 0, "shop": 2, "boss": 1}
WORDS = {1: "灯", 2: "门", 3: "影", 4: "火", 5: "石", 6: "水", 7: "字", 8: "风", 9: "归"}
EXTRA_TEXTS = {
    "fork": ["四面都换了边"],
    "shop": ["货换了颜色", "价签没换"],
    "boss": ["王座背过身去"],
}


def test_sut() -> None:
    section("3. SUT 契约快照（game.json / confirm_words / flip_texts / pack，只读）")
    game = json.loads(_read(GAME_JSON))
    conf = game["confirm"]
    flip = game["flip"]
    words = json.loads(_read(PROJECT / conf["words"]))
    clusters = words["clusters"]
    check(len(clusters) == 9 and [c["word"] for c in clusters] == [WORDS[i] for i in range(1, 10)],
          "confirm_words：9 簇词头 = 灯门影火石水字风归（1..9）")
    check(all(isinstance(c.get("words"), list) and len(c["words"]) == 12 for c in clusters),
          "confirm_words：每簇 12 词（9×12=108）")
    check(len({w for c in clusters for w in c["words"]}) == 108, "confirm_words：108 词互不重复")
    check(conf["max_flips"] == 2, f"confirm.max_flips = 2（{conf['max_flips']}）")
    msgs = conf["messages"]
    check(set(msgs) == {"hint", "help_line", "bad_word", "outside"} and all(msgs.values()),
          "confirm.messages 四键（hint/help_line/bad_word/outside）非空")

    fr = flip["rooms"]
    check(list(fr) == ROOMS, f"flip.rooms = 9 房固定顺序（{list(fr)}）")
    check({r: fr[r]["kind"] for r in ROOMS} == KINDS,
          "flip.kinds：visual=fork/shop/boss，light=combat_a/elite/rest，block=entrance/combat_b/event")
    check({r: len(fr[r]["ops"]) for r in ROOMS} == OPS_N,
          f"flip.ops 条数 = {OPS_N}")
    check({r: len(fr[r]["extra_texts"]) for r in ROOMS} == EXTRAS_N,
          f"flip.extra_texts 条数 = fork1/shop2/boss1")
    check(all(float(fr[r]["text_at"][1]) == 4.35 and float(fr[r]["text_at"][2]) == (16.5 if r in ("rest", "shop") else 13.5)
              for r in ROOMS),
          "flip.text_at：y=4.35，rest/shop z=16.5，其余 z=13.5（避开滑石/触石）")
    for r, exp in EXTRA_TEXTS.items():
        got = [ln for e in fr[r]["extra_texts"] for ln in e["lines"]]
        check(got == exp, f"flip.extra_texts[{r}] = {exp}")
    check(flip["sound"]["id"] == "minecraft:block.beacon.power_select" and float(flip["sound"]["volume"]) == 0.8,
          "flip.sound = beacon.power_select 0.8/1.4")
    check(flip["style"]["colors"] == ["gold", "yellow"] and float(flip["style"]["line_gap"]) == 0.3
          and flip["extra"]["color"] == "aqua" and float(flip["extra"]["line_gap"]) == 0.32,
          "flip.style：base 金+黄 gap 0.3；extra aqua gap 0.32")
    ftexts = json.loads(_read(PROJECT / flip["texts"]))
    check(list(ftexts["texts"]) == ROOMS and all(len(v) == 2 for v in ftexts["texts"].values()),
          "flip_texts.json：9 房 × 2 行模板")
    check(all(any("{word}" in ln for ln in ftexts["texts"][r]) for r in ROOMS)
          and all(sum("{word}" in ln for ln in ftexts["texts"][r]) == 1 for r in ROOMS),
          "flip_texts：每房两行中恰有一行含 {word} 占位（按词渲染；fork/shop/boss 在第二行）")

    # --- pack：confirm 文件与语义 ---
    cdir = FUNCS / "confirm"
    cfiles = sorted(p.relative_to(cdir).as_posix() for p in cdir.rglob("*.mcfunction")) if cdir.is_dir() else []
    check(len(cfiles) == 23 and {"save.mcfunction", "record.mcfunction", "bad.mcfunction", "hint.mcfunction",
                                 "reset.mcfunction"} <= set(cfiles),
          f"confirm/ 23 个函数（save/record/bad/hint/reset + on_wait×9 + go×9）：{len(cfiles)}")
    save = _func("confirm/save.mcfunction")
    check("execute if score #run ab_phase matches 1..6 run function abyss:confirm/record" in save
          and "execute unless score #run ab_phase matches 1..6 run tellraw @s" in save
          and msgs["outside"] in save,
          "confirm/save：局内(phase 1..6)静默登记；局外 tellraw「不是说话的时候…」")
    rec = _func("confirm/record.mcfunction")
    rec_ok = all(
        f"execute if score #run ab_room matches {ab} run scoreboard players operation #cw{cw} ab_confirm = @s ab_word" in rec
        for ab, cw in AB_TO_CW.items()
    )
    check(rec_ok, "confirm/record：ab_room→#cw 映射 1→1,2→2,3→3,4→5,5→6,6→7,7→8,8→4,9→9（cw=动词层序）登记 @s ab_word")
    check(msgs["bad_word"] in _func("confirm/bad.mcfunction"), "confirm/bad：tellraw bad_word（越界词只提示）")
    check(msgs["hint"] in _func("confirm/hint.mcfunction"), "confirm/hint：tellraw hint（开场提示）")
    for r in range(1, 10):
        ow = _func(f"confirm/on_wait/{r}.mcfunction")
        check(all(s in ow for s in ("#run ab_phase matches 1..6", f"#fl{r} ab_confirm matches 0",
                                    "#c_cnt ab_confirm matches ..1", f"#cw{r} ab_confirm matches 1..9",
                                    f"function abyss:confirm/go/{r}")),
              f"confirm/on_wait/{r}：phase 1..6 + fl=0 + 额度≤1 + cw 1..9 → go/{r}")
    for r in range(1, 10):
        go = _func(f"confirm/go/{r}.mcfunction")
        disp = [f"execute if score #cw{r} ab_confirm matches {w} run function abyss:flip/text/{r}/{w}" for w in range(1, 10)]
        check(all(s in go for s in (f"scoreboard players set #fl{r} ab_confirm 1", "scoreboard players add #c_cnt ab_confirm 1",
                                    f"function abyss:flip/{r}", f"scoreboard players set #cw{r} ab_confirm 0",
                                    "function abyss:hud/sidebar_update")) and all(d in go for d in disp),
              f"confirm/go/{r}：置 fl{r}、额度+1、调 flip/{r}、9 条文本分派、清 cw{r}、刷 HUD")
    reset = _func("confirm/reset.mcfunction")
    check(len(reset.splitlines()) == 21
          and all(f"scoreboard players set #cw{i} ab_confirm 0" in reset for i in range(1, 10))
          and all(f"scoreboard players set #fl{i} ab_confirm 0" in reset for i in range(1, 10))
          and "scoreboard players set #c_cnt ab_confirm 0" in reset
          and "kill @e[type=minecraft:text_display,tag=ab_flip_txt]" in reset,
          "confirm/reset：21 行（cw×9 + fl×9 + c_cnt + 清 ab_flip_txt）")
    hc = _func("hud/confirm.mcfunction")
    check(all(f"§8里侧§f{c}§8/2 ab_hud 2" in hc for c in (0, 1, 2)) and hc.count("scoreboard players set") == 3,
          "hud/confirm：持有者 §8里侧§f0..2§8/2 = 2（三档）")
    check("function abyss:hud/confirm" in _func("hud/sidebar_update.mcfunction"),
          "hud/sidebar_update 调 hud/confirm")
    check("function abyss:hud/verb" in _func("hud/sidebar_update.mcfunction"),
          "hud/sidebar_update 仍调 hud/verb（B4 HUD 不回归）")
    trig = _func("player/triggers.mcfunction")
    check("execute if score @s ab_word matches 1..9 run function abyss:confirm/save" in trig
          and "execute if score @s ab_word matches 10.. run function abyss:confirm/bad" in trig
          and "scoreboard players set @s ab_word 0" in trig and "scoreboard players enable @s ab_word" in trig,
          "player/triggers：ab_word 1..9→confirm/save、10..→confirm/bad、清零+enable")
    check("ab_word" in _func("lobby/help.mcfunction"), "lobby/help 含 ab_word 说词帮助")
    load = _func("load.mcfunction")
    check(all(f"scoreboard players add #cw{i} ab_confirm 0" in load for i in range(1, 10))
          and all(f"scoreboard players add #fl{i} ab_confirm 0" in load for i in range(1, 10))
          and "scoreboard players add #c_cnt ab_confirm 0" in load,
          "load：初始化 ab_confirm 的 9×(cw,fl)+c_cnt（add … 0）")
    start = _func("run/start.mcfunction")
    sl = start.splitlines()
    order = {k: next((i for i, ln in enumerate(sl) if k in ln), -1)
             for k in ("abyss:world/setup", "function abyss:run/reset_scores", "function abyss:verb/reset",
                       "function abyss:confirm/reset", "function abyss:echo/apply", "function abyss:verb/hint",
                       "function abyss:confirm/hint")}
    check(all(v >= 0 for v in order.values())
          and order["abyss:world/setup"] < order["function abyss:run/reset_scores"] < order["function abyss:verb/reset"]
          < order["function abyss:confirm/reset"] < order["function abyss:echo/apply"],
          "run/start 顺序：world/setup → reset_scores → verb/reset → confirm/reset → echo/apply")
    check(0 < order["function abyss:verb/hint"] and order["function abyss:confirm/hint"] == order["function abyss:verb/hint"] + 1,
          "run/start：confirm/hint 紧接 verb/hint 之后")
    check("tag @s add ab_owner" in start, "run/start 仍加 ab_owner")
    rcl = _func("run/cleanup.mcfunction")
    check("function abyss:confirm/reset" in rcl and "function abyss:verb/cleanup" in rcl and "tag @s remove ab_owner" in rcl,
          "run/cleanup：confirm/reset + verb/cleanup + 移除 ab_owner")

    # --- pack：flip 文件与语义 ---
    fdir = FUNCS / "flip"
    ffiles = sorted(p.relative_to(fdir).as_posix() for p in fdir.rglob("*.mcfunction")) if fdir.is_dir() else []
    check(len(ffiles) == 90, f"flip/ 90 个函数（flip/1..9 + flip/text/{{1..9}}/{{1..9}}）：{len(ffiles)}")
    check(all(f"{r}.mcfunction" in ffiles for r in range(1, 10))
          and all(f"text/{r}/{w}.mcfunction" in ffiles for r in range(1, 10) for w in range(1, 10)),
          "flip/1..9 与 flip/text/{r}/{w} ×81 齐全")
    for r in range(1, 10):
        body = _func(f"flip/{r}.mcfunction")
        n_ops = len(re.findall(r"run (?:fill|setblock) ", body))
        n_ex = len(re.findall(r"run summon minecraft:text_display", body))
        check(f"run playsound {flip['sound']['id']}" in body and n_ops == OPS_N[ROOMS[r - 1]] and n_ex == EXTRAS_N[ROOMS[r - 1]],
              f"flip/{r}（{ROOMS[r - 1]}）：playsound + {OPS_N[ROOMS[r - 1]]} 条方块指令 + {EXTRAS_N[ROOMS[r - 1]]} 条额外浮字")
    f1 = _func("flip/1.mcfunction")
    check("fill 1904 251 2080 1930 254 2106 oxidized_copper replace gold_block" in f1,
          "flip/1（entrance）：133 格 gold_block→oxidized_copper（原点 1904,251,2080 + 0..26 × 0..3）")
    f2 = _func("flip/2.mcfunction")
    check(f2.count("soul_lantern[hanging=true]") == 8 and f2.count("sea_lantern") == 8
          and "shroomlight" not in f2,
          "flip/2（combat_a）：8 檐灯→soul_lantern[hanging=true] + 8 shroomlight→sea_lantern")
    f3 = _func("flip/3.mcfunction")
    check(all(s in f3 for s in ("deepslate_bricks replace blackstone", "polished_deepslate replace polished_blackstone",
                                "deepslate_tiles replace polished_blackstone_bricks",
                                "chiseled_deepslate replace chiseled_polished_blackstone",
                                "setblock 2023 252 2103 chiseled_polished_blackstone")),
          "flip/3（combat_b）：四族黑石→深板岩四族 + 回写 (23,1,23) 触石 chiseled_polished_blackstone（保住保护格）")
    f4 = _func("flip/4.mcfunction")
    check("fill 2058 251 2090 2064 251 2096 oxidized_copper replace gold_block" in f4
          and "fill 2060 251 2092 2062 251 2094 glowstone replace sea_lantern" in f4
          and "四面都换了边" in f4 and '"color":"aqua"' in f4,
          "flip/4（fork）：21 gold→oxidized_copper + 4 sea_lantern→glowstone + 额外 aqua「四面都换了边」")
    f5 = _func("flip/5.mcfunction")
    check("fill 2056 251 2040 2066 251 2050 redstone_lamp[lit=false] replace redstone_lamp" in f5
          and f5.count("redstone_lamp") == 2,
          "flip/5（elite）：地面 8 格 redstone_lamp[lit=true]→[lit=false]（其余高位灯不动）")
    f6 = _func("flip/6.mcfunction")
    check(f6.count("soul_campfire[lit=true]") == 4 and f6.count("soul_lantern[hanging=true]") == 6,
          "flip/6（rest）：4 campfire→soul_campfire[lit=true] + 6 檐灯→soul_lantern[hanging=true]")
    f7 = _func("flip/7.mcfunction")
    check(all(s in f7 for s in ("polished_blackstone replace deepslate_tiles", "gilded_blackstone replace polished_deepslate",
                                "chiseled_polished_blackstone replace chiseled_deepslate")),
          "flip/7（event）：祭坛 3 层 49 格深板岩→黑石/鎏金/錾制黑石")
    f8 = _func("flip/8.mcfunction")
    check("setblock 2058 252 1911 white_banner[rotation=0]" in f8
          and "setblock 2064 252 1911 red_banner[rotation=0]" in f8
          and "货换了颜色" in f8 and "价签没换" in f8,
          "flip/8（shop）：红/白旗帜互换（(10,1,23)/(16,1,23)）+ 额外 aqua 两行（货换了颜色/价签没换）")
    f9 = _func("flip/9.mcfunction")
    check(f9.count("white_banner[rotation=0]") == 2 and "red_banner" not in f9
          and "王座背过身去" in f9,
          "flip/9（boss）：两面红幡→白幡（(9,1,2)/(17,1,2)）+ 额外 aqua「王座背过身去」")

    # flip/text：81 文件 / 162 base 行 / 4 额外 / 166 条 ab_flip_txt
    textdir = fdir / "text"
    tfiles = sorted(p.relative_to(textdir).as_posix() for p in textdir.rglob("*.mcfunction")) if textdir.is_dir() else []
    base_disp = sum(_func(f"flip/text/{r}/{w}.mcfunction").count("run summon minecraft:text_display")
                    for r in range(1, 10) for w in range(1, 10))
    extra_disp = sum(_func(f"flip/{r}.mcfunction").count("run summon minecraft:text_display") for r in range(1, 10))
    check(len(tfiles) == 81 and base_disp == 162 and extra_disp == 4,
          f"flip/text ×81：162 条 base 浮字 + 4 条额外 = 166 条 ab_flip_txt（{len(tfiles)}/{base_disp}/{extra_disp}）")
    tag_ok = True
    color_ok = True
    for r in range(1, 10):
        room = ROOMS[r - 1]
        for w in range(1, 10):
            body = _func(f"flip/text/{r}/{w}.mcfunction")
            if not (all(t in body for t in ('"ab_flip_txt"', f'"ab_flip_{room}"', f'"ab_flip_w{w}"',
                                            f'"ab_flip_{room}_l1"', f'"ab_flip_{room}_l2"'))
                    and '"color":"gold"' in body and '"color":"yellow"' in body):
                tag_ok = False
        for k in range(1, 10):
            if f'"ab_flip_{room}"' not in _func(f"flip/text/{r}/{k}.mcfunction"):
                tag_ok = False
    check(tag_ok, "每个 flip/text/{r}/{w}：tags ab_flip_txt + ab_flip_{room} + ab_flip_w{w} + _l1/_l2；色 gold+yellow")
    check(all(all(f'"{ln}"' in _func(f"flip/{r}.mcfunction") for ln in EXTRA_TEXTS[ROOMS[r - 1]])
              and '"color":"aqua"' in _func(f"flip/{r}.mcfunction")
              for r in range(1, 10) if ROOMS[r - 1] in EXTRA_TEXTS),
          "额外浮字文案在 flip/4、8、9 中（aqua、_x{n}_{m} tag）")
    check(all(f"summon minecraft:text_display" in _func(f"flip/text/4/{w}.mcfunction") for w in range(1, 10)),
          "fork 的 9 个词都有 2 行 base 浮字")
    # 房号映射守卫：flip/text/{r} 的坐标必须位于 RUN_ROOMS 第 r 个房（用 world.rooms 原点 + text_at）
    wrooms = game["world"]["rooms"]
    pos_bad = []
    for r in range(1, 10):
        ox, oy, oz = wrooms[ROOMS[r - 1]]
        tx, ty, tz = fr[ROOMS[r - 1]]["text_at"]
        want = f"summon minecraft:text_display {ox + tx:.1f} {oy + ty:.2f} {oz + tz:.1f}"
        if want not in _func(f"flip/text/{r}/1.mcfunction"):
            pos_bad.append((r, want))
    check(not pos_bad, f"flip/text/{{r}} 坐标 = 该房原点 + text_at（r 用 RUN_ROOMS 序，非 ab_room 序）：{pos_bad[:2]}")

    # --- 模块接线：verb/touch/{r}/w 末尾调 confirm/on_wait/{r} ---
    onwait_ok = all(_func(f"verb/touch/{r}/w.mcfunction").rstrip().endswith(f"function abyss:confirm/on_wait/{r}")
                    for r in range(1, 10))
    check(onwait_ok, "9 个 verb/touch/{r}/w 末尾调 confirm/on_wait/{r}（站滑石/trigger 3 首次触等即登记）")
    check(all(f"abyss:confirm/on_wait/{r}" not in _func(f"verb/touch/{r}/{v}.mcfunction")
              for r in range(1, 10) for v in ("m", "l", "s", "r")),
          "verb/touch m/l/s/r 不调 confirm/on_wait（只有「等」能触发翻面）")
    check(all(_func(f"verb/touch/{r}/w.mcfunction").count(f"abyss:confirm/on_wait/{r}") == 1 for r in range(1, 10)),
          "每个 verb/touch/{r}/w 只调一次 confirm/on_wait/{r}（不重复调用）")

    # --- 非回归：B4 36 单进度 + B2 12 读碑进度；B5/B6 不走 advancement ---
    advs = sorted(p.name for p in ADV_DIR.glob("*.json")) if ADV_DIR.is_dir() else []
    n_verb = sum(1 for n in advs if n.startswith("verb_touch_"))
    n_stele = sum(1 for n in advs if n.startswith("stele_read_"))
    check(n_verb == 36 and n_stele == 12 and not any("confirm" in n or "flip" in n for n in advs),
          f"advancements：36 单 criterion 动词触 + 12 读碑；无 confirm/flip 进度（{n_verb}/{n_stele}/{len(advs)}）")
    check("function abyss:verb/pad" in _func("verb/tick.mcfunction") or "verb/pad/" in _func("verb/tick.mcfunction")
          or "abyss:verb/pad/1" in _func("verb/tick.mcfunction"),
          "verb/tick 滑石路径仍在（B4 不回归）")
    check("function abyss:echo/apply" in start and "function abyss:verb/tick" in _func("tick.mcfunction"),
          "run/start 仍调 echo/apply、tick 仍调 verb/tick（B3/B4 不回归）")


# ---------------------------------------------------------------------------------------------
# 4. 证据（已生成时校验；未生成时 PENDING）
# ---------------------------------------------------------------------------------------------
TOPICS = (
    ("不是说话的时候|局外", "局外说词只提示"),
    ("没听清|越界", "越界词只提示"),
    ("/reload|重载", "热重载 /reload"),
    ("四面都换了边|货换了颜色|价签没换|王座背过身去|额外", "额外浮字 4 条"),
    ("oxidized_copper|铜绿", "entrance 铜绿"),
    ("soul_campfire|soul_lantern|魂火|魂灯", "rest 魂火魂灯"),
    ("redstone_lamp|红石灯", "elite 熄灯"),
    ("deepslate|深板岩|gilded|鎏金", "combat_b/event 深板岩/祭坛"),
    ("banner|白幡", "shop/boss 旗帜"),
    ("HUD|里侧", "HUD 里侧 x/2"),
    ("额度|第三间|最多翻两间", "额度 2"),
    ("保留|独立登记|相邻", "词按房保留"),
    ("收局不重置方块|保留到下一局", "跨局保留"),
    ("不重翻|不重发", "已翻不重翻"),
    ("已触", "B4 已触行不回归"),
)


def test_evidence() -> None:
    section("4. 证据 tests/evidence/b5-e2e-*（已生成则校验，未生成则 PENDING）")
    paths = {n: EVIDENCE_DIR / n for n in EVIDENCE_FILES}
    present = [n for n, p in paths.items() if p.is_file() and p.stat().st_size > 0]
    if not present:
        for n in EVIDENCE_FILES:
            pending(False, f"证据 {n} 已生成（实跑后存在）")
        pending(False, "证据 JSONL 可解析且含关键命令/事件")
        pending(False, "playthrough 含 105 PASS/0 FAIL 与 A–G 组/主题覆盖")
        pending(False, "server.log 无加载/执行错误且正常启停")
        return
    for n in EVIDENCE_FILES:
        p = paths[n]
        check(p.is_file() and p.stat().st_size > 0, f"证据 {n} 存在且非空（{p.stat().st_size if p.is_file() else 0} bytes）")

    # --- rcon.jsonl ---
    rpath = paths["b5-e2e-rcon.jsonl"]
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
        check(rlines_bad == 0 and len(cmds) >= 600, f"rcon.jsonl 全部可解析且 ≥600 条命令（{len(cmds)} 条，坏行 {rlines_bad}）")
        joined = "\n".join(cmds)
        for tok, label in (
            ("world/setup", "world/setup 清场"),
            ("room/enter", "room/enter 进房"),
            ("finish/abandon", "finish/abandon 收局"),
            ("data get entity", "data get entity 读 NBT"),
            ("execute if block", "execute if block 验方块"),
            ("confirm/hint", "confirm/hint 热重载探针"),
            ("reload", "/reload 重载"),
            ("ab_confirm", "ab_confirm 分数读取"),
            ("ab_flip_txt", "ab_flip_txt 浮字读取"),
        ):
            check(tok in joined, f"rcon.jsonl 含 {label}（`{tok}`）")

    # --- bot.jsonl ---
    bpath = paths["b5-e2e-bot.jsonl"]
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
        check(blines_bad == 0 and len(evs) >= 30, f"bot.jsonl 全部可解析且 ≥30 事件（{len(evs)} 条，坏行 {blines_bad}）")
        check("spawn" in kinds and "message" in kinds, f"bot.jsonl 有 spawn/message 事件（{sorted(kinds)}）")
        braw = _read(bpath)
        for tok, label in (
            ("不是说话的时候", "局外说词提示消息"),
            ("没听清", "越界词提示消息"),
            ("\u25c6", "confirm/hint 开场提示「◆」"),
            ("/trigger ab_word", "真实聊天发 /trigger ab_word"),
            ("已离开深渊", "终局 title「已离开深渊」"),
        ):
            check(tok in braw, f"bot.jsonl 抓到 {label}（`{tok}`）")
        check("chat_sent" in kinds or "chat" in kinds, "bot.jsonl 记录 chat_sent/chat（说词命令确由客户端发出）")

    # --- server.log ---
    spath = paths["b5-e2e-server.log"]
    if spath.is_file():
        stext = _read(spath)
        bad = [ln.strip()[:160] for ln in stext.splitlines()
               if LOG_BAD_RE.search(ln) and not any(h in ln for h in EXPECTED_BAD_HINTS)]
        check(not bad, f"server.log 无函数加载/执行错误（坏行 {len(bad)}）")
        if bad:
            for b in bad[:8]:
                print(f"       bad: {b}")
        check("Done (" in stext, "server.log 有正常启动完成行 `Done (`")
        check(("Stopping server" in stext or "Stopping the server" in stext), "server.log 有正常停服行 `Stopping`")
        check("Reloading" in stext, "server.log 有 /reload 记录（Reloading）")
        check("abyss" in stext.lower(), "server.log 加载了 abyss 数据包")

    # --- playthrough ---
    ppath = paths["b5-e2e-playthrough.txt"]
    if ppath.is_file():
        ptxt = _read(ppath)
        check("105 PASS" in ptxt and "0 FAIL" in ptxt, "playthrough 汇总 = 105 PASS / 0 FAIL")
        npass = len(re.findall(r"PASS", ptxt))
        check(npass >= 90, f"playthrough 含 ≥90 处 PASS（{npass}）")
        groups = [g for g in ("A", "B", "C", "D", "E", "G") if re.search(rf"^### {g} 组", ptxt, re.M)]
        check(len(groups) == 6, f"playthrough 含 A–E、G 六个分组（{''.join(groups)}）")
        hit = [label for pat, label in TOPICS if re.search(pat, ptxt)]
        check(len(hit) >= 12, f"playthrough 覆盖 ≥12/15 主题（{len(hit)}：{'、'.join(hit)}）")
        for pat, label in (
            (r"e2e_b2=91 PASS / 0 FAIL", "e2e_b2=91 PASS / 0 FAIL"),
            (r"e2e_b3=106 PASS / 0 FAIL", "e2e_b3=106 PASS / 0 FAIL"),
            (r"e2e_b4=89 PASS / 0 FAIL", "e2e_b4=89 PASS / 0 FAIL"),
            (r"gen_world --check 10/10", "gen_world --check 10/10"),
        ):
            pending(re.search(pat, ptxt) is not None, f"playthrough 回归摘要含 {label}")
        pending("未通过 `--regression`" not in ptxt, "playthrough 已由 --regression 写入回归摘要（非占位）")


# ---------------------------------------------------------------------------------------------
# 5. 报告 docs/research/2026-12-29-b5-confirm-flip-e2e.md
# ---------------------------------------------------------------------------------------------
def test_report() -> None:
    section("5. 报告 docs/research/2026-12-29-b5-confirm-flip-e2e.md（≤220 行/结构/证据/占位符）")
    if not REPORT.is_file():
        check(False, f"报告存在: {REPORT}")
        return
    txt = _read(REPORT)
    lines = txt.splitlines()
    check(True, f"报告存在: {REPORT}（{len(lines)} 行，{len(txt)} chars）")
    check(len(lines) <= 220, f"报告 ≤220 行（{len(lines)} 行）")
    for label, pat in (
        ("依据来源/成功判据", r"依据来源|成功判据"),
        ("§1 环境与方法", r"环境"),
        ("§2 覆盖组设计", r"覆盖组|覆盖设计|分组设计"),
        ("§3 判据→实测", r"判据"),
        ("§4 未验证/边界", r"未验证"),
        ("§5 证据路径", r"证据"),
        ("§6 回归", r"回归"),
    ):
        check(re.search(pat, txt) is not None, f"报告含 {label}")
    for n in EVIDENCE_FILES:
        check(n in txt, f"报告链接/引用证据 {n}")
    check("b5-e2e-" in txt and "tests/evidence" in txt, "报告给出证据目录/路径")
    check("e2e_b5.py" in txt and "test_e2e_b5.py" in txt, "报告列出 e2e_b5.py 与 test_e2e_b5.py")
    check("未验证" in txt, "报告有未验证项说明")
    for pat, label in (
        (r"e2e_b2=91", "e2e_b2=91"),
        (r"e2e_b3=106", "e2e_b3=106"),
        (r"e2e_b4=89", "e2e_b4=89"),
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
    for p in (E2E, BOT, HERE / "test_e2e_b5.py", REPORT):
        check(p.exists(), f"交付物在位: {p}")
    for p in (TOOLS / "confirm_words.json", TOOLS / "flip_texts.json", TOOLS / "flip_ingame.py",
              TOOLS / "confirm_ingame.py"):
        check(p.is_file(), f"B5/B6 交付物在位: {p.name}")
    if E2E.is_file():
        src = _read(E2E)
        check("PROJECT" in src or "bounty-abyss" in src or "__file__" in src, "驱动用 __file__/项目相对路径定位（非硬编码 CWD）")
        check("restore_main_pack" in src and "start_server" in src, "驱动自带部署/停服/恢复主 pack 收尾")
    pending(not any(p.name.startswith("tmp") or p.name.startswith("_") for p in EVIDENCE_DIR.glob("b5*")),
            "证据目录无 tmp/_ 残留（仅 b5-e2e-* 正式文件）")
    pending(not any(p.name.startswith("tmp") or p.name.startswith("_") for p in EVIDENCE_DIR.glob("b4*")),
            "b4 证据无 tmp/_ 残留（b4-e2e-* 完整）")


def main() -> int:
    print("test_e2e_b5.py — B5/B6 确认与翻面 E2E 离线静态单测"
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
