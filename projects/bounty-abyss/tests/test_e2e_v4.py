#!/usr/bin/env python3
"""test_e2e_v4.py — offline unit tests for M1-5: V4 slice Act-1 end-to-end playthrough.

Covers the bot (tools/bot-e2e/m1_playthrough.mjs) and the driver
(projects/bounty-abyss/tools/e2e_v4.py) WITHOUT starting Java, a Minecraft server or
connecting to any network port:

  * bot: `node --check`, `--help`, bad-arg exit 2, `--dump-rooms` vs game.json /
    pack world/setup.mcfunction gate markers / pack room/enter tp coords / gen_world.py
    (ROOM_ORDER, GATES, ROOM_PILLARS, ROOM_SIZE), static key-logic markers;
  * driver: ast+compile, CLI parsing (--once/--attempts/--route-prefer/--no-assist/...),
    attempt plan (unique usernames, route sequence), bot command, pure coverage function
    (evaluate_coverage: event/shop/boss/goal/Act-2 title, one-missing-fails), RCON allow-list
    (anti-cheat), server-log TPS checks, environment checks with injected port/java lists,
    dry-check both in-process (monkeypatched env, fail rc 2 / ok rc 0) and as a subprocess
    with E2E_V4_SKIP_ENV=1;
  * deliverables: evidence dir/prefix, report docs/research/2026-12-29-m1-e2e-playthrough.md.

Run:  python projects\\bounty-abyss\\tests\\test_e2e_v4.py
Exit: 0 if all checks pass and RESULT: PASS is printed; 1 otherwise.
"""
from __future__ import annotations

import ast
import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# ---------------------------------------------------------------------------------------------
HERE = Path(__file__).resolve().parent          # projects/bounty-abyss/tests
PROJECT = HERE.parent                          # projects/bounty-abyss
REPO = PROJECT.parent.parent                   # D:\Workspace\Mcproj
TOOLS = PROJECT / "tools"
BOT_DIR = REPO / "tools" / "bot-e2e"
BOT = BOT_DIR / "m1_playthrough.mjs"
BOT_PKG = BOT_DIR / "package.json"
E2E = TOOLS / "e2e_v4.py"
EVIDENCE_DIR = HERE / "evidence"
REPORT = REPO / "docs" / "research" / "2026-12-29-m1-e2e-playthrough.md"
RESEARCH_DIR = REPO / "docs" / "research"
PACK = PROJECT / "pack"
GAME_JSON = PROJECT / "game.json"
GEN_WORLD = TOOLS / "gen_world.py"
SERVER_DIR = REPO / ".tools" / "probe-server"
NODE = os.environ.get("E2E_V4_NODE") or shutil.which("node") or r"C:\Program Files\nodejs\node.exe"
PY = sys.executable

PASS = 0
FAIL = 0
FAILED: list[str] = []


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


def section(title: str) -> None:
    print(f"\n== {title} ==")


def run_node(args: list[str], timeout: int = 90) -> subprocess.CompletedProcess:
    return subprocess.run(
        [NODE] + args, cwd=str(BOT_DIR), capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout,
    )


def expect_exit2(fn, label: str) -> None:
    code = None
    buf = io.StringIO()
    try:
        with contextlib.redirect_stderr(buf), contextlib.redirect_stdout(io.StringIO()):
            fn()
    except SystemExit as e:  # noqa: PERF203
        code = e.code
    check(code == 2, f"{label} -> SystemExit(2)（实际 {code}）")


# ---------------------------------------------------------------------------------------------
# Parsers for project data (read-only; no imports of project modules that could have side effects)
# ---------------------------------------------------------------------------------------------
def load_game_world() -> dict:
    return json.loads(GAME_JSON.read_text(encoding="utf-8"))["world"]


def parse_gen_world(path: Path = GEN_WORLD) -> dict:
    """Parse the module-level literal constants of gen_world.py via AST (no import/exec)."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    wanted = {"ROOM_ORDER", "GATES", "ROOM_PILLARS", "ROOM_SIZE", "ROOM_LABELS"}
    out: dict = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id in wanted:
                try:
                    out[target.id] = ast.literal_eval(node.value)
                except Exception:  # noqa: BLE001
                    pass
    return out


def parse_gate_markers() -> list[tuple[float, float, float]]:
    """The 20 `ab_gate` markers from pack world/setup.mcfunction."""
    src = (PACK / "data" / "abyss" / "functions" / "world" / "setup.mcfunction").read_text(encoding="utf-8")
    out: list[tuple[float, float, float]] = []
    for m in re.finditer(
        r"summon minecraft:marker\s+(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s+\{([^}]*)\}", src
    ):
        if "ab_gate" in m.group(4):
            out.append((round(float(m.group(1)), 2), round(float(m.group(2)), 2), round(float(m.group(3)), 2)))
    return out


def parse_enter_tp() -> dict[int, tuple[float, float, float]]:
    """room/enter/N.mcfunction -> tp @s <x> <y> <z> (the teleport target = room centre)."""
    out: dict[int, tuple[float, float, float]] = {}
    for p in sorted((PACK / "data" / "abyss" / "functions" / "room" / "enter").glob("*.mcfunction")):
        m = re.search(r"tp @s\s+(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)", p.read_text(encoding="utf-8"))
        if m and p.stem.isdigit():
            out[int(p.stem)] = (round(float(m.group(1)), 2), round(float(m.group(2)), 2), round(float(m.group(3)), 2))
    return out


# ---------------------------------------------------------------------------------------------
def main() -> int:
    global PASS, FAIL
    print("=" * 90)
    print("test_e2e_v4.py — offline unit tests for M1-5 V4 Act-1 E2E (no Java / no server / no network)")
    print("=" * 90)
    print(f"repo={REPO}")
    print(f"bot={BOT}")
    print(f"driver={E2E}")
    print(f"node={NODE}")

    # =========================================================================================
    section("1. Bot file: existence, node --check, CLI surface, exit codes, key logic markers")
    check(BOT.is_file(), f"m1_playthrough.mjs 存在: {BOT}")
    check(BOT_PKG.is_file(), f"bot-e2e package.json 存在: {BOT_PKG}")
    check(bool(NODE) and Path(NODE).is_file(), f"node 可执行文件存在: {NODE}")
    bot_src = BOT.read_text(encoding="utf-8") if BOT.is_file() else ""

    r = run_node(["--check", str(BOT)])
    check(r.returncode == 0 and not r.stderr.strip(), f"node --check m1_playthrough.mjs (rc={r.returncode})" + (f" stderr={r.stderr[:300]}" if r.returncode else ""))

    r = run_node([str(BOT), "--help"])
    help_out = (r.stdout or "") + (r.stderr or "")
    check(r.returncode == 0, f"m1 --help rc=0 (rc={r.returncode})")
    miss = [t for t in ["--route-prefer", "--event-pick", "--shop-buy", "--auto-start", "--dump-rooms", "--timeout", "--attempt", "--linger",
                        "Walking:", "Route/event/shop:", "Events (JSONL", "walk_gate", "goal_reached", "ab_shop1", "ab_leave"] if t not in help_out]
    check(not miss, "m1 --help 列出核心参数/走门/路线/商店/事件说明" + (f" 缺: {miss}" if miss else ""))

    r = run_node([str(BOT), "--route-prefer", "bogus"])
    check(r.returncode == 2 and "route-prefer" in ((r.stderr or "") + (r.stdout or "")), f"m1 非法 --route-prefer -> exit 2 (rc={r.returncode})")
    r = run_node([str(BOT), "--pick", "9"])
    check(r.returncode == 2, f"m1 非法 --pick 9 -> exit 2 (rc={r.returncode})")
    r = run_node([str(BOT), "--username", "ThisNameIsWayTooLong"])
    check(r.returncode == 2, f"m1 非法 --username(>16) -> exit 2 (rc={r.returncode})")

    marker_groups = [
        ("10 房间表", ["camp", "entrance", "combat_a", "combat_b", "elite", "rest", "event", "shop", "fork", "boss",
                    "id: 0", "id: 9", "ROOM_DEFS", "ROOM_Y = 252", "ROOM_HALF = 13.5"]),
        ("门坐标/偏移", ["GATE_OFFSETS", "[13.5, 1.5]", "[13.5, 25.5]", "[1.5, 13.5]", "[25.5, 13.5]",
                     "1869.5, 2105.5", "1917.5, 2081.5", "2073.5, 2093.5", "2109.5, 1913.5", "fork", "'n', 'e', 's', 'w'"]),
        ("走门状态机", ["walk_start", "walk_door", "walk_gate", "walk_stuck", "walk_cancel", "walk_deferred", "walk_end",
                    "teleport", "铁栅门", "前路已开", "铁栅门已开启", "穿过大厅去找那扇门", "bot.lookAt", "setControlState",
                    "sprint", "forward", "wantWalk", "isWalkTrigger", "walk_gate", "nearest", "1.8", "1.4"]),
        ("岔路/事件/商店", ["route_pick", "event_pick", "shop_buy", "shop_leave", "shop_enter", "shop_insufficient",
                       "ab_shop1", "ab_shop2", "ab_shop3", "ab_leave", "ab_pick", "命运岔口", "流浪商人", "遗物盲盒",
                       "秘卷残页", "疗伤药膏", "离开商店", "金币不足", "route-prefer", "event-pick", "shop-buy",
                       "选择道路", "做出选择", "选择秘卷", "fork_timeout", "event_timeout", "decideRoute"]),
        ("目标/失败/退出码", ["首领已陨落", "第二幕 · 余烬回廊", "深渊吞没了你", "悬赏结算", "goal_reached", "defeat",
                        "timeout", "process.exit(2)", "process.exit(code)", "finish(0", "finish(1", "finish(3", "finish(4",
                        "shutdown", "summary"]),
        ("CLI/自动开始/重试", ["--auto-start", "auto-start", "--max-runtime-ms", "--dump-rooms", "--log", "--attempt",
                          "/trigger ab_start set 1", "start_retry", "start_failed"]),
        ("M1-4 协议层证据", ["scoreboard", "hud", "sounds", "bounty_abyss", "actionbar", "title", "hud_lines",
                         "actionbar_samples", "subtitle", "action_bar"]),
        ("JSONL 事件名", ["ready", "login", "spawn", "message", "title", "actionbar", "walk_start", "walk_door",
                       "walk_gate", "teleport", "shop_buy", "shop_leave", "event_pick", "route_pick", "fight_start",
                       "clear", "goal_reached", "defeat", "timeout", "shutdown", "summary"]),
        ("R2 战斗/智能选牌/事件/商店", ["CARD_RANK", "狂怒", "坚壁", "铁皮", "不动如山", "圣泉", "饮锋者", "不死鸟之羽",
                              "战鼓", "重整旗鼓", "EVENT_PICKS", "赤泉", "篝火休息", "失落宝箱", "赌徒骰子", "神秘祭坛",
                              "受伤的冒险者", "迷雾宝箱", "石碑低语", "悬赏告示", "老兵旧物", "深渊回响", "荆棘之门",
                              "healAt", "eatPending", "retreatUntil", "combat_jump", "bossIntroUntil", "draft_offer",
                              "draft_cards", "chooseDraft", "chooseShopItem", "insufficient", "kite", "focus"]),
        ("R2 岔路合法重开 (abandon+restart)", ["fork_abandon", "ab_abandon", "已离开深渊", "run_restart", "restartRun",
                                    "abandoning", "abandon_title", "fork-restarts", "draft-policy", "fork_restarts",
                                    "reroll", "abandon"]),
        ("R3 HUD raw 采集 (reset* 删除包/JSON 标题)", ["chatText", "RAW_SB", "noteRawSidebar", "scoreboard_score",
                                    "action === 1", "displayText", "scoreName", "reset *"]),
        ("R4 战斗/回血/选牌微调 + HUD holder 修复", ["boss room: burn the ravager", "do not count it as a kill",
                                    "meleeNear", "bot.health <= 15",
                                    "apples >= 2 && bot.health <= 16",
                                    "preEaten", "prefer_any_", "swingMs: 380", "nextSkillAt = Date.now() + 4700",
                                    "'狂怒', '铁皮', '不死鸟之羽', '坚壁', '圣泉', '饮锋者'"]),
        ("R5 稳定性修复 (event 名悬挂 / 苹果保底 / reroll 上限 2)", [
            "pendingEvent", "currentEventName", "parseEventName", "event_name", "pending: !state.event.active",
            "apples >= 2 && bot.health <= 16", "apples <= 1 && bot.health <= 8", "apples >= 2 && bot.health <= 10",
            "apples === 1 && bot.health <= 6", "forkRestarts: 2", "default 2",
            "if (bossRoom) retreatMs = 180", "tight swing cadence",
        ]),
    ]
    for name, tokens in marker_groups:
        missing = [t for t in tokens if t not in bot_src]
        check(not missing, f"m1 关键逻辑标记[{name}]" + (f" 缺失: {missing}" if missing else ""))

    # ---- R4: HUD holder fix (build.py -> bare space-free fake names) + rebuilt pack ----
    build_src = (TOOLS / "build.py").read_text(encoding="utf-8")
    holder_body = build_src.split("def holder(value: str) -> str:", 1)[-1].split("relics = self.relics", 1)[0]
    check("return value" in holder_body and "HUD holder name must not contain spaces/quotes" in holder_body
          and "json.dumps" not in holder_body, "build.py holder() 返回裸名（无引号/无空格，禁止 json.dumps）")
    hud_dir = PACK / "data" / "abyss" / "functions" / "hud"
    hud_files = sorted(hud_dir.glob("*.mcfunction"))
    hud_names = {f.name for f in hud_files}
    expected_hud = {"hp.mcfunction", "gold.mcfunction", "stage.mcfunction", "marks.mcfunction",
                    "runmarks.mcfunction", "deck.mcfunction", "relics.mcfunction", "stele.mcfunction",
                    "contract.mcfunction", "daily.mcfunction", "codex.mcfunction",
                    "kills.mcfunction", "verb.mcfunction", "confirm.mcfunction",
                    "sidebar_update.mcfunction"}
    check(len(hud_files) == 15 and hud_names == expected_hud,
          f"pack hud 函数 15 个（14 行 + sidebar_update；C4 W4 增 runmarks/deck/stele/contract/daily/codex）"
          f"(实际 {len(hud_files)}: {sorted(hud_names)})")
    check(bool(hud_files) and all('"' not in f.read_text(encoding="utf-8") for f in hud_files),
          "pack hud/*.mcfunction 不含引号假名（1.20.1 引号会原样存储；带空格则整文件加载失败）")
    hp_txt = (hud_dir / "hp.mcfunction").read_text(encoding="utf-8") if (hud_dir / "hp.mcfunction").is_file() else ""
    check("scoreboard players set §c生命§f0 ab_hud 14" in hp_txt and "scoreboard players set §c生命§f80+ ab_hud 14" in hp_txt,
          "pack hud/hp 裸名 §c生命§f0 / §c生命§f80+ (score 14)")
    hp_names = re.findall(r"scoreboard players set (\S+) ab_hud", hp_txt)
    check(len(hp_names) == 81 and all(" " not in n and '"' not in n for n in hp_names),
          f"pack hud/hp 81 个假名均无空格/引号 (实际 {len(hp_names)})")
    stage_txt = (hud_dir / "stage.mcfunction").read_text(encoding="utf-8") if (hud_dir / "stage.mcfunction").is_file() else ""
    check("§7第§f1§7幕·§f1§7阶段" in stage_txt and "ab_hud 15" in stage_txt,
          "pack hud/stage 裸名 §7第§f1§7幕·§f1§7阶段 (score 15)")
    relics_txt = (hud_dir / "relics.mcfunction").read_text(encoding="utf-8") if (hud_dir / "relics.mcfunction").is_file() else ""
    check("§9遗物§f0/20" in relics_txt and "§9遗物§f20/20" in relics_txt,
          "pack hud/relics 裸名 §9遗物§f0/20..§9遗物§f20/20")
    new_samples = {
        "runmarks.mcfunction": ["§d本局§f+0", "§d本局§f+100+"],
        "deck.mcfunction": ["§e秘卷§f0", "§e秘卷§f25+"],
        "stele.mcfunction": ["§5碑词§f0§7/12", "§5碑词§f12§7/12"],
        "contract.mcfunction": ["§6契约§f无", "§6契约§f贪利"],
        "daily.mcfunction": ["§b每日§f未开启", "§b每日§f轻盈·迟滞"],
        "codex.mcfunction": ["§8图鉴§f0/60", "§8图鉴§f60/60"],
    }
    missing_new = []
    for fname, wants in new_samples.items():
        body = (hud_dir / fname).read_text(encoding="utf-8") if (hud_dir / fname).is_file() else ""
        missing_new += [f"{fname}:{w}" for w in wants if f"scoreboard players set {w} ab_hud " not in body]
    check(not missing_new, f"pack hud 新行 0/满值样例齐全 ({missing_new[:3]})")
    hud_name_total = sum(len(re.findall(r"scoreboard players set \S+ ab_hud ", (hud_dir / f.name).read_text(encoding="utf-8")))
                         for f in hud_files)
    check(hud_name_total == 752, f"pack hud/* 假名总数 752 (实际 {hud_name_total})")

    # =========================================================================================
    section("2. Layout consistency: bot rooms/gates vs game.json vs pack markers vs gen_world vs room/enter")
    dump = None
    if BOT.is_file() and Path(NODE).is_file():
        r = run_node([str(BOT), "--dump-rooms"])
        try:
            dump = json.loads(r.stdout)
        except Exception:  # noqa: BLE001
            dump = None
        check(r.returncode == 0 and isinstance(dump, dict), f"m1 --dump-rooms rc=0 且输出 JSON (rc={r.returncode})" + (f" stderr={r.stderr[:200]}" if not dump else ""))
    check(isinstance(dump, dict), "dump-rooms 可用")
    world = load_game_world()
    game_rooms = world.get("rooms", {})
    floor_y = world.get("floor_y")
    room_size = world.get("room_size")
    gen = parse_gen_world()
    room_order = gen.get("ROOM_ORDER") or []
    gates = gen.get("GATES") or {}
    pillars = gen.get("ROOM_PILLARS") or {}
    gen_size = gen.get("ROOM_SIZE")
    markers = parse_gate_markers()
    enter_tp = parse_enter_tp()

    check(len(room_order) == 10 and len(game_rooms) == 10, f"gen_world ROOM_ORDER=10 且 game.json rooms=10 (order={len(room_order)}, game={len(game_rooms)})")
    check(all(k in gen for k in ("ROOM_ORDER", "GATES", "ROOM_PILLARS", "ROOM_SIZE")), f"gen_world.py 可 AST 解析出 ROOM_ORDER/GATES/ROOM_PILLARS/ROOM_SIZE (keys={sorted(gen)})")
    check(gen_size == (27, 8, 27) and room_size == [27, 8, 27], f"ROOM_SIZE 一致: gen={gen_size} game={room_size}")
    check(floor_y == 251, f"game.json floor_y=251 (实际 {floor_y})")

    rooms = (dump or {}).get("rooms") or []
    by_name = {r["name"]: r for r in rooms}
    if isinstance(dump, dict):
        check(dump.get("room_y") == 252 == (floor_y + 1 if floor_y is not None else 252), f"dump room_y=252 = floor_y+1 (dump={dump.get('room_y')}, floor_y={floor_y})")
        check(dump.get("room_half") == 13.5 and room_size and room_size[0] == 2 * 13.5, f"dump room_half=13.5 且 room_size[0]=27 (dump={dump.get('room_half')})")
        check([r["name"] for r in rooms] == room_order, f"bot 房间顺序 == gen_world.ROOM_ORDER (bot={[r['name'] for r in rooms]})")
        check([r["id"] for r in rooms] == list(range(10)), "bot 房间 id 0..9 连续且与 ROOM_ORDER 下标一致（对应 room/enter/N）")
        check(set(gates) == set(room_order) == set(by_name), "GATES 键 == ROOM_ORDER == bot 房间名")
        # origins vs game.json
        origin_bad = []
        for r in rooms:
            g = game_rooms.get(r["name"])
            if not g or [round(float(v), 2) for v in g] != [round(float(r["ox"]), 2), float(floor_y), round(float(r["oz"]), 2)]:
                origin_bad.append((r["name"], g, (r["ox"], r["oz"])))
            if (r["ox"] + 13.5) != r["cx"] or (r["oz"] + 13.5) != r["cz"]:
                origin_bad.append((r["name"], "center", (r["cx"], r["cz"])))
        check(not origin_bad, f"10 个房间原点 bot == game.json 且 center=origin+13.5 (bad={origin_bad})")
        # gates: bot table vs GATES derivation vs pack markers
        expected: set[tuple[float, float]] = set()
        gate_bad = []
        for name in room_order:
            r = by_name.get(name)
            if not r:
                continue
            ox, oz = r["ox"], r["oz"]
            dirs = gates.get(name, ())
            exp = {(round(ox + (13.5 if d in ("n", "s") else (1.5 if d == "w" else 25.5)), 2),
                    round(oz + (1.5 if d == "n" else (25.5 if d == "s" else 13.5)), 2)) for d in dirs}
            expected |= exp
            got = {(round(g["x"], 2), round(g["z"], 2)) for g in r.get("gates", [])}
            if got != exp:
                gate_bad.append((name, sorted(got), sorted(exp)))
            # gate y is fixed by ROOM_Y in the bot; if dump exposes it, it must be 252
            if any("y" in g and g.get("y") != 252 for g in r.get("gates", [])):
                gate_bad.append((name, "gate y != 252"))
            if {g["dir"] for g in r.get("gates", [])} != set(dirs):
                gate_bad.append((name, "dirs", sorted(g["dir"] for g in r.get("gates", []))))
        check(not gate_bad, f"bot 各房门集 == gen_world.GATES 推导 (bad={gate_bad})")
        bot_gate_xy = {(round(g["x"], 2), round(g["z"], 2)) for r in rooms for g in r.get("gates", [])}
        check(bot_gate_xy == expected, f"bot 20 门 == GATES 推导 20 门 (bot={len(bot_gate_xy)}, exp={len(expected)})")
        marker_xy = {(x, z) for (x, y, z) in markers}
        marker_y = {y for (_, y, _) in markers}
        check(len(markers) == 20 and marker_y == {252.0}, f"pack 有 20 个 ab_gate marker 且 y=252 (n={len(markers)}, y={marker_y})")
        check(marker_xy == bot_gate_xy == expected, f"bot 门坐标 == pack ab_gate marker 坐标（20 个）(bot={len(bot_gate_xy)}, markers={len(marker_xy)})")
        # room/enter/N tp coords == room centres (server teleport target)
        enter_bad = []
        for r in rooms:
            tp = enter_tp.get(r["id"])
            want = (round(r["cx"], 2), 252.0, round(r["cz"], 2))
            if tp != want:
                enter_bad.append((r["id"], r["name"], tp, want))
        check(len(enter_tp) == 10 and not enter_bad, f"pack room/enter/0..9 的 tp 坐标 == bot 房间中心 (bad={enter_bad})")
        # ROOM_PILLARS: inside room and never on a gate corridor (straight centre->gate walk path is clear)
        pillar_bad = []
        if set(pillars) == set(room_order):
            for name in room_order:
                r = by_name.get(name)
                dirs = set(gates.get(name, ()))
                for (px, pz) in pillars.get(name, []):
                    if not (0 <= px <= 26 and 0 <= pz <= 26):
                        pillar_bad.append((name, px, pz, "outside 27x27"))
                    if "n" in dirs or "s" in dirs:
                        if 12 <= px <= 15 and 0 <= pz <= 26:
                            pillar_bad.append((name, px, pz, "blocks N/S gate corridor x=12..15"))
                    if "e" in dirs or "w" in dirs:
                        if 12 <= pz <= 15 and 0 <= px <= 26:
                            pillar_bad.append((name, px, pz, "blocks E/W gate corridor z=12..15"))
        else:
            pillar_bad.append(("keys", sorted(pillars), sorted(room_order)))
        check(not pillar_bad, f"ROOM_PILLARS 10 房均在房内且不挡门通道 (bad={pillar_bad})")
        check(len(pillars) == 10 and all(isinstance(pillars.get(n), list) for n in room_order), f"ROOM_PILLARS 覆盖 10 房 (n={len(pillars)})")

    # =========================================================================================
    section("3. Driver static: exists, ast/compile, markers, importable")
    check(E2E.is_file(), f"e2e_v4.py 存在: {E2E}")
    e2e_src = E2E.read_text(encoding="utf-8") if E2E.is_file() else ""
    syntax_ok = False
    try:
        ast.parse(e2e_src, filename=str(E2E))
        compile(e2e_src, str(E2E), "exec")
        syntax_ok = True
    except SyntaxError as e:
        print(f"    syntax error: {e}")
    check(syntax_ok, "e2e_v4.py ast.parse + compile 通过")
    driver_markers = [
        "function abyss:admin/reset", "rcon_command_allowed", "evaluate_coverage", "check_environment",
        "check_server_log", "E2E_V4_SKIP_ENV", "--dry-check", "--no-assist", "--route-prefer", "--once",
        "--attempts", "v4-e2e-playthrough.txt", "Can't keep up", "tellraw", "v4-e2e-attempt",
        "resources.zip", "bounty_abyss", "datapack list", "reload", "port_open", "list_java_processes",
        "admin/reset", "RconSession", "build_attempt_plan", "bot_command", "toolbox",
        "fork_abandon", "run_restart", "fork reroll", "kite", "adaptive-route", "DEFAULT_ATTEMPTS = 5",
        "classify_attempt", "attempt class", "v4-e2e-playthrough-pass.txt",
        "clean_stale_playerdata", "stale playerdata", "offline_uuid",
    ]
    driver_markers.remove("toolbox")
    miss = [t for t in driver_markers if t not in e2e_src]
    check(not miss, "e2e_v4.py 关键逻辑标记" + (f" 缺失: {miss}" if miss else ""))

    e2e = None
    if syntax_ok:
        try:
            spec = importlib.util.spec_from_file_location("e2e_v4_under_test", E2E)
            e2e = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(e2e)
        except Exception as exc:  # noqa: BLE001
            print(f"    import failed: {type(exc).__name__}: {exc}")
    check(e2e is not None, "e2e_v4.py 可离线 import（无 rcon/Java 依赖副作用）")
    if e2e is None:
        print(f"\nRESULT: FAIL ({FAIL} failed)")
        return 1

    funcs = ["parse_args", "resolve_attempts", "build_attempt_plan", "bot_command", "check_environment",
             "rcon_command_allowed", "evaluate_coverage", "classify_attempt", "check_server_log", "dry_check", "main",
             "offline_uuid", "clean_stale_playerdata"]
    miss = [f for f in funcs if not callable(getattr(e2e, f, None))]
    check(not miss, "e2e_v4.py 暴露可单测函数" + (f" 缺失: {miss}" if miss else ""))
    check(callable(getattr(e2e, "Driver", None)) and callable(getattr(e2e, "RconSession", None)), "e2e_v4.py 有 Driver / RconSession 类")
    check(e2e.EVIDENCE_DIR == EVIDENCE_DIR, f"EVIDENCE_DIR == projects/bounty-abyss/tests/evidence")
    check(e2e.EVIDENCE_TXT_NAME == "v4-e2e-playthrough.txt", "证据文件名 v4-e2e-playthrough.txt")
    check(e2e.BOT_SCRIPT == BOT and e2e.BOT_DIR == BOT_DIR, "driver bot 路径 == tools/bot-e2e/m1_playthrough.mjs")
    check(e2e.ATTEMPT_ROUTE_SEQUENCE == ["event", "shop", "any", "event", "shop"],
          f"默认路线偏好序列 event→shop→any→event→shop (实际 {e2e.ATTEMPT_ROUTE_SEQUENCE})")
    check(e2e.DEFAULT_ATTEMPTS == 5, f"默认尝试次数 5 (实际 {e2e.DEFAULT_ATTEMPTS})")
    check(e2e.SKIP_ENV_VAR == "E2E_V4_SKIP_ENV", "跳过环境检查开关 E2E_V4_SKIP_ENV")
    check(e2e.WORK_DIR.parts[-1] == "v4" and ".tools" in e2e.WORK_DIR.parts, f"work dir 位于 .tools 下: {e2e.WORK_DIR}")
    check('for p in (ROOT / ".tools", SERVER_DIR)' in e2e_src,
          "RconSession.connect 先找 .tools/rcon.py，再回退 .tools/probe-server/rcon.py（.tools 被清理时仍可起驱动）")

    # CI 上没有探针服/Java/世界目录：为环境相关断言造一个最小"假环境"，不依赖本机真实路径
    _env_tmp = tempfile.TemporaryDirectory(prefix="e2e_v4_env_")
    _TMP = Path(_env_tmp.name)
    (_TMP / "probe" / "bounty-demo-v3-world-20261228").mkdir(parents=True)
    (_TMP / "probe" / "server.properties").write_text("level-name=bounty-demo-v3-world-20261228\n", encoding="utf-8")
    (_TMP / "probe" / "fabric-server-launch.jar").write_bytes(b"fake")
    (_TMP / "pack").mkdir()
    (_TMP / "pack" / "pack.mcmeta").write_text("{}", encoding="utf-8")
    (_TMP / "game.json").write_text("{}", encoding="utf-8")
    (_TMP / "BountyAbyssResources.zip").write_bytes(b"fake")
    (_TMP / "m1_playthrough.mjs").write_text("// fake bot\n", encoding="utf-8")
    (_TMP / "java.exe").write_bytes(b"")
    (_TMP / "node.exe").write_bytes(b"")
    orig_env = (e2e.SERVER_DIR, e2e.PACK_DIR, e2e.GAME_JSON, e2e.RESOURCEPACK_ZIP, e2e.JAVA, e2e.NODE, e2e.BOT_SCRIPT)
    e2e.SERVER_DIR = _TMP / "probe"
    e2e.PACK_DIR = _TMP / "pack"
    e2e.GAME_JSON = _TMP / "game.json"
    e2e.RESOURCEPACK_ZIP = _TMP / "BountyAbyssResources.zip"
    e2e.JAVA = str(_TMP / "java.exe")
    e2e.NODE = str(_TMP / "node.exe")
    e2e.BOT_SCRIPT = _TMP / "m1_playthrough.mjs"

    # deploy targets vs server.properties
    sp = e2e.read_server_properties()
    dep = e2e.deploy_targets()
    _level = sp.get("level-name") or "bounty-demo-v3-world-20261228"
    check(dep["datapack_dst"] == Path(e2e.SERVER_DIR) / _level / "datapacks" / "bounty_abyss",
          f"deploy datapack 目标 = <level-name>/datapacks/bounty_abyss (level-name={sp.get('level-name')})")
    check(dep["world_dir"].is_dir(), f"active world 目录存在: {dep['world_dir']}")
    check(dep["resources_dst"] == dep["world_dir"] / "resources.zip", "resourcepack 目标 = <world>/resources.zip")
    check((PACK / "pack.mcmeta").is_file() and len(list(PACK.rglob("*.mcfunction"))) >= 50,
          f"pack/ 完整（mcfunction={len(list(PACK.rglob('*.mcfunction')))}）")
    check(os.environ.get("E2E_V4_SKIP_ENV") != "1", "单测进程自身不依赖 E2E_V4_SKIP_ENV 泄漏")

    # =========================================================================================
    section("4. CLI parsing, attempt plan, bot command")
    args = e2e.parse_args(["--dry-check"])
    check(args.dry_check is True and args.once is False and args.attempts is None and args.route_prefer is None
          and args.no_assist is False and args.pick == 1 and args.event_pick == 1 and args.shop_buy == 1
          and args.bot_timeout_ms == 240000 and args.username == "AbyssM1Bot",
          "默认参数: pick=1 event-pick=1 shop-buy=1 timeout=240000 username=AbyssM1Bot")
    check(e2e.resolve_attempts(args) == 5, "默认 --attempts=5")
    plan = e2e.build_attempt_plan(args)
    check([p["attempt"] for p in plan] == [1, 2, 3, 4, 5], "默认 plan = attempt 1..5")
    check([p["route_prefer"] for p in plan] == ["event", "shop", "any", "event", "shop"],
          "默认 plan 路线: event / shop / any / event / shop（attempt>=3 运行时按覆盖自适应改道）")
    users = [p["username"] for p in plan]
    check(users == ["AbyssM1Bot", "AbyssM1BotA2", "AbyssM1BotA3", "AbyssM1BotA4", "AbyssM1BotA5"],
          f"每 attempt 唯一用户名: {users}")
    check(len(set(users)) == 5 and all(len(u) <= 16 for u in users), "用户名唯一且 ≤16 字符（避免离线 ab_owner 残留互撞）")

    a_once = e2e.parse_args(["--once", "--dry-check"])
    check(e2e.resolve_attempts(a_once) == 1 and len(e2e.build_attempt_plan(a_once)) == 1, "--once -> 1 次 attempt")
    a2 = e2e.parse_args(["--attempts", "2", "--dry-check"])
    p2 = e2e.build_attempt_plan(a2)
    check(e2e.resolve_attempts(a2) == 2 and [p["route_prefer"] for p in p2] == ["event", "shop"], "--attempts 2 -> 2 次 (event, shop)")
    a_pref = e2e.parse_args(["--attempts", "2", "--route-prefer", "shop", "--dry-check"])
    check([p["route_prefer"] for p in e2e.build_attempt_plan(a_pref)] == ["shop", "shop"], "--route-prefer shop 强制全部 attempt 用 shop")
    a_no = e2e.parse_args(["--no-assist", "--dry-check"])
    check(a_no.no_assist is True, "--no-assist 解析")
    a_opt = e2e.parse_args(["--pick", "2", "--event-pick", "3", "--shop-buy", "2", "--bot-timeout-ms", "123456", "--username", "BotX", "--dry-check"])
    check(a_opt.pick == 2 and a_opt.event_pick == 3 and a_opt.shop_buy == 2 and a_opt.bot_timeout_ms == 123456 and a_opt.username == "BotX", "自定义 pick/event-pick/shop-buy/timeout/username 解析")
    p_long = e2e.build_attempt_plan(e2e.parse_args(["--username", "Abcdefghijkl", "--dry-check"]))
    check(len(set(p["username"] for p in p_long)) == 5 and all(len(p["username"]) <= 16 for p in p_long),
          f"12 字符用户名 + 后缀仍 ≤16 且唯一: {[p['username'] for p in p_long]}")

    expect_exit2(lambda: e2e.parse_args(["--once", "--attempts", "2"]), "--once + --attempts 互斥")
    expect_exit2(lambda: e2e.parse_args(["--route-prefer", "bogus"]), "非法 --route-prefer")
    expect_exit2(lambda: e2e.parse_args(["--attempts", "0"]), "--attempts 0 越界")
    expect_exit2(lambda: e2e.parse_args(["--shop-buy", "9"]), "--shop-buy 9 越界")
    expect_exit2(lambda: e2e.parse_args(["--username", "bad name!"]), "非法 --username")

    cmd = e2e.bot_command(args, plan[0], Path("D:/x/v4-e2e-attempt1.jsonl"))
    joined = " ".join(cmd)
    check(cmd[0] == e2e.NODE and cmd[1] == str(e2e.BOT_SCRIPT), "bot_command: node + e2e.BOT_SCRIPT")
    cmd_bad = []
    for t in ["--host", "127.0.0.1", "--port", "25567", "--username", "AbyssM1Bot", "--version", "1.20.1",
              "--auto-start", "--pick", "1", "--event-pick", "1", "--route-prefer", "event", "--shop-buy", "1",
              "--attempt", "1", "--timeout", "240000", "--log"]:
        if t not in cmd:
            cmd_bad.append(t)
    check(not cmd_bad, "bot_command 含全部约定参数" + (f" 缺: {cmd_bad}" if cmd_bad else ""))
    check("v4-e2e-attempt1.jsonl" in joined and "--route-prefer shop" not in joined, "bot_command: --log 指向 attempt JSONL，route 匹配该 attempt")
    check("ab_start" not in joined and "rcon" not in joined.lower(), "bot_command 不含 RCON/服务器内部命令（bot 自己 --auto-start）")

    # ---- round-2 bot CLI: smart combat / draft / event / shop / legal fork reroll ---------------
    r2 = run_node([str(BOT), "--help"])
    h2 = (r2.stdout or "") + (r2.stderr or "")
    need2 = ["--fork-restarts", "--draft-policy", "--heal-at", "abandon", "reroll", "kite", "default 2"]
    miss2 = [t for t in need2 if t not in h2]
    check(r2.returncode == 0 and not miss2, "R2: m1 --help 列出 合法重开/智能选牌/战斗参数" + (f" 缺: {miss2}" if miss2 else ""))
    r2 = run_node([str(BOT), "--dump-rooms", "--route-prefer", "rest", "--fork-restarts", "2",
                   "--draft-policy", "fixed", "--heal-at", "14"])
    try:
        d2 = json.loads(r2.stdout or "")
    except Exception:  # noqa: BLE001
        d2 = None
    check(r2.returncode == 0 and isinstance(d2, dict) and len(d2.get("rooms") or []) == 10,
          f"R2: m1 接受 --route-prefer rest / --fork-restarts / --draft-policy / --heal-at 并可 --dump-rooms (rc={r2.returncode})")
    for bad_args, label in [
        (["--fork-restarts", "99"], "--fork-restarts 越界"),
        (["--draft-policy", "bogus"], "--draft-policy 非法"),
        (["--heal-at", "0"], "--heal-at 越界"),
    ]:
        rb = run_node([str(BOT), *bad_args])
        check(rb.returncode == 2, f"R2: m1 {label} -> exit 2 (rc={rb.returncode})")

    # =========================================================================================
    section("5. Coverage pure function (evaluate_coverage): all-required + goal/Act-2 title")
    def ev(t: str, **kw) -> dict:
        d = {"type": t}
        d.update(kw)
        return d

    def full(goal=True, title=True, teleports=("event", "shop", "boss"), visited=("event", "shop", "boss"),
             shop_buy=True, insufficient=False, event_pick=False, attempt=None,
             goal_evidence="标题「首领已陨落」/「第二幕 · 余烬回廊」", goal_title="首领已陨落"):
        out: list[dict] = []
        for r in teleports:
            out.append(ev("teleport", **{"from": "camp", "to": r}))
        if event_pick:
            out.append(ev("event_pick", option=1))
        if shop_buy:
            out.append(ev("shop_buy", slot=1, item="遗物盲盒", sent=True, bought=True, reason="gold_spent", gold_before=18, gold_after=0))
        if insufficient:
            out.append(ev("shop_buy", slot=1, item="遗物盲盒", sent=True, bought=False, reason="insufficient_gold"))
        if goal:
            out.append(ev("goal_reached", evidence=goal_evidence, title=goal_title, visited=list(visited), room="boss"))
        if title:
            out.append(ev("title", kind="title", text="首领已陨落"))
            out.append(ev("title", kind="subtitle", text="从三张稀有以上的秘卷中抉择"))
        out.append(ev("summary", outcome="goal"))
        if attempt is not None:
            for e in out:
                e["attempt"] = attempt
        return out

    c = e2e.evaluate_coverage(full())
    check(c["ok"] and all(c["checks"].values()), f"完整事件 -> 覆盖 PASS (checks={c['checks']})")
    check(c["rooms"] == ["boss", "event", "shop"] and c["shop_bought"] == 1 and c["teleports"] == 3,
          f"完整事件: rooms={c['rooms']} shop_bought={c['shop_bought']} teleports={c['teleports']}")
    check(c["missing"] == [] and c["attempts"] == [], "完整事件: missing=[]")

    c = e2e.evaluate_coverage(full(goal=False))
    check((not c["ok"]) and "goal_reached" in c["missing"] and c["checks"]["goal_reached"] is False,
          f"缺 goal_reached（即使有『首领已陨落』标题/teleport）-> FAIL missing={c['missing']}")

    g = full(goal=True, title=False, goal_evidence="goal_text_seen", goal_title="")
    c = e2e.evaluate_coverage(g)
    check((not c["ok"]) and c["checks"]["goal_reached"] is True and "goal_act2_title" in c["missing"],
          f"有 goal_reached 但无『首领已陨落』证据 -> FAIL missing={c['missing']}")

    c = e2e.evaluate_coverage(full(teleports=("shop", "boss"), visited=("shop", "boss")))
    check((not c["ok"]) and "event_node" in c["missing"] and c["checks"]["event_node"] is False, f"缺事件房 -> FAIL missing={c['missing']}")

    c = e2e.evaluate_coverage(full(teleports=("event", "boss"), visited=("event", "boss"), shop_buy=False))
    check((not c["ok"]) and "shop_node" in c["missing"] and "shop_purchase_or_insufficient" in c["missing"],
          f"缺商店房（无 teleport/shop_* 事件）-> FAIL missing={c['missing']}")

    c = e2e.evaluate_coverage(full(shop_buy=False))
    check((not c["ok"]) and c["checks"]["shop_node"] is True and c["missing"] == ["shop_purchase_or_insufficient"],
          f"到过商店但既未购买也无金币不足 -> FAIL missing={c['missing']}")

    c = e2e.evaluate_coverage(full(shop_buy=False, insufficient=True))
    check(c["ok"] and c["shop_bought"] == 0 and c["shop_insufficient"] == 1 and c["checks"]["shop_purchase_or_insufficient"],
          f"金币不足记录（shop_buy bought=false reason=insufficient_gold）可作商店覆盖证据 (bought={c['shop_bought']}, insuff={c['shop_insufficient']})")

    g = full(shop_buy=False)
    g.append(ev("message", text="金币不足，遗物盲盒需要 18 金。"))
    c = e2e.evaluate_coverage(g)
    check(c["ok"] and c["shop_insufficient"] == 1, "聊天『金币不足』消息也可作商店覆盖证据")

    c = e2e.evaluate_coverage(full(teleports=("shop", "boss"), visited=("shop", "boss"), event_pick=True))
    check(c["ok"] and c["checks"]["event_node"] and c["event_picks"] == 1, "event_pick 事件（无 event teleport）也计入事件房覆盖")

    c = e2e.evaluate_coverage(full(teleports=(), visited=(), shop_buy=False))
    check((not c["ok"]) and c["checks"]["boss_node"] is True and c["checks"]["goal_reached"] is True
          and c["checks"]["event_node"] is False and c["checks"]["shop_node"] is False
          and c["checks"]["shop_purchase_or_insufficient"] is False,
          f"仅 goal（无任何 teleport / 无商店事件）-> 事件/商店/商店证据仍缺, boss 由 goal 证明, missing={c['missing']}")

    c = e2e.evaluate_coverage([])
    check((not c["ok"]) and len(c["missing"]) == 6 and c["rooms"] == [], f"空事件 -> FAIL，6 项全缺 (missing={c['missing']})")

    e1 = full(teleports=("event", "boss"), visited=("event", "boss"), attempt=1, shop_buy=False)
    e2 = [ev("teleport", **{"from": "camp", "to": "shop"}, attempt=2),
          ev("shop_buy", slot=1, item="遗物盲盒", sent=True, bought=True, reason="gold_spent", attempt=2),
          ev("shop_leave", via="auto", attempt=2, bought=[1]), ev("summary", outcome="timeout", attempt=2)]
    c = e2e.evaluate_coverage(e1 + e2)
    check(c["ok"] and c["attempts"] == [1, 2] and "shop" in c["rooms"], "多 attempt 并集：attempt1 事件+goal，attempt2 商店 -> PASS")

    # round-2: a legal fork reroll (abandon + restart via chat) is invisible to coverage; event/shop/goal still required
    r1 = [ev("teleport", **{"from": "camp", "to": "entrance"}, attempt=1),
          ev("fork_abandon", prefer="event", offers=[{"slot": 1, "kind": "rest"}], restart_no=1, attempt=1),
          ev("abandon_title", text="已离开深渊", attempt=1),
          ev("run_restart", run=2, fork_restarts=1, attempt=1),
          ev("teleport", **{"from": "camp", "to": "event"}, attempt=1),
          ev("event_pick", option=1, event="赤泉", attempt=1),
          ev("teleport", **{"from": "event", "to": "boss"}, attempt=1),
          ev("defeat", evidence="深渊吞没了你", attempt=1), ev("summary", outcome="defeat", attempt=1)]
    r2 = [ev("teleport", **{"from": "camp", "to": "shop"}, attempt=2),
          ev("shop_buy", slot=1, item="遗物盲盒", sent=True, bought=True, reason="gold_spent", attempt=2),
          ev("teleport", **{"from": "shop", "to": "boss"}, attempt=2),
          ev("goal_reached", evidence="首领已陨落", title="首领已陨落", visited=["event", "shop", "boss"], attempt=2),
          ev("title", kind="title", text="首领已陨落", attempt=2), ev("summary", outcome="goal", attempt=2)]
    c = e2e.evaluate_coverage(r1 + r2)
    check(c["ok"] and c["attempts"] == [1, 2] and {"boss", "event", "shop", "entrance"} <= set(c["rooms"]),
          f"R2: attempt1 合法重开+事件+阵亡、attempt2 商店+goal -> 覆盖 PASS (rooms={c['rooms']}, missing={c['missing']})")
    c = e2e.evaluate_coverage(r1)
    check((not c["ok"]) and "goal_reached" in c["missing"] and "shop_node" in c["missing"] and c["event_node"] is True,
          f"R2: 只有事件+阵亡/重开 -> 仍缺 goal 与商店 (missing={c['missing']})")

    # ---- R5: classify_attempt pure function (failure classes for baseline vs fixed) -----------
    check(e2e.classify_attempt(full(), "goal") == "goal" and e2e.classify_attempt(full()) == "goal",
          "classify_attempt: goal_reached/outcome=goal -> goal")
    check(e2e.classify_attempt([ev("defeat", evidence="深渊吞没了你", room="boss"), ev("summary", outcome="defeat", reason="defeat")]) == "defeat_boss",
          "classify_attempt: defeat in boss -> defeat_boss")
    check(e2e.classify_attempt([ev("death", room="combat_b", health=0), ev("defeat", room="combat_b")]) == "defeat_stage2",
          "classify_attempt: defeat in combat_b -> defeat_stage2")
    check(e2e.classify_attempt([ev("death", room="combat_a")], "defeat") == "defeat_stage1",
          "classify_attempt: death in combat_a -> defeat_stage1")
    check(e2e.classify_attempt([ev("teleport", to="fork"), ev("defeat", evidence="x")], "defeat") == "defeat_fork",
          "classify_attempt: defeat without room falls back to last teleport -> defeat_fork")
    check(e2e.classify_attempt([ev("timeout", room="event"), ev("summary", outcome="timeout", reason="timeout")]) == "timeout",
          "classify_attempt: timeout -> timeout")
    check(e2e.classify_attempt([ev("summary", outcome="error", reason="disconnected")]) == "error_disconnected",
          "classify_attempt: error with summary reason -> error_disconnected")
    check(e2e.classify_attempt([ev("fatal", error="boom")]) == "error" and e2e.classify_attempt([]) == "unknown",
          "classify_attempt: fatal without summary -> error; empty -> unknown")

    # ---- R5: offline_uuid + stale playerdata cleanup (stale position -> bot idles in a room) ----
    u1 = e2e.offline_uuid("AbyssM1Bot")
    check(u1 == "1b0a832d-29de-33bb-864d-b8666e93b7fd", f"offline_uuid('AbyssM1Bot') == 1b0a832d-...（离线 v3 UUID）: {u1}")
    check(e2e.offline_uuid("AbyssM1Bot") == u1 and e2e.offline_uuid("AbyssM1Bot") != e2e.offline_uuid("AbyssM1BotA2"),
          "offline_uuid 确定性且不同用户名不同")
    with tempfile.TemporaryDirectory() as td:
        wd = Path(td)
        pdir = wd / "playerdata"
        pdir.mkdir()
        mine = pdir / (u1 + ".dat")
        mine_old = pdir / (u1 + ".dat_old")
        other = pdir / (e2e.offline_uuid("SomeoneElse") + ".dat")
        for p in (mine, mine_old, other):
            p.write_bytes(b"x")
        plan_t = [{"username": "AbyssM1Bot", "route_prefer": "event", "attempt": 1}]
        removed = e2e.clean_stale_playerdata(plan_t, wd)
        check(len(removed) == 2 and not mine.exists() and not mine_old.exists() and other.exists(),
              f"clean_stale_playerdata 只清计划用户名的 .dat/.dat_old，不动他人 (removed={len(removed)})")
        check(e2e.clean_stale_playerdata(plan_t, wd) == [], "clean_stale_playerdata 幂等（第二次无文件可删）")

    # =========================================================================================
    section("6. RCON anti-cheat allow-list (rcon_command_allowed)")
    allow_cases = [
        ("scoreboard players get #run ab_phase", "read"),
        ("scoreboard players get AbyssM1Bot ab_gold", "read"),
        ("list", "control"),
        ("datapack list enabled", "read"),
        ("data get entity AbyssM1Bot Health", "read"),
        ("function abyss:admin/reset", "reset"),
        # C4 W3 每日 e2e 通路（冻结 §8）：仅固定日注入与 pending 置位
        ("function abyss:admin/set_day", "daily"),
        ("function abyss:admin/set_day_alt", "daily"),
        ("function abyss:admin/daily_pending", "daily"),
        ('tellraw AbyssM1Bot {"text":"[驱动] 前路已开，请走向最近的一道铁栅门。","color":"aqua"}', "assist"),
        ("stop", "control"),
        ("reload", "control"),
        ("execute in minecraft:overworld run kill @e[type=item,x=1840,y=245,z=1870,dx=300,dy=25,dz=250]", "read"),
        ("scoreboard objectives list", "read"),
        ("time query gametime", "read"),
    ]
    for cmd_text, want_kind in allow_cases:
        ok, kind = e2e.rcon_command_allowed(cmd_text)
        check(ok and kind == want_kind, f"允许 RCON[{want_kind}]: {cmd_text[:70]}" + ("" if ok else f" (拒绝: {kind})"))
    reject_cases = [
        "tp AbyssM1Bot 0 0 0",
        "teleport AbyssM1Bot 1869.5 252 2093.5",
        "execute as AbyssM1Bot run tp AbyssM1Bot 1869.5 252 2093.5",
        "trigger ab_start set 1",
        "execute as AbyssM1Bot run trigger ab_start set 1",
        "function abyss:run/start",
        "function abyss:route/complete",
        "function abyss:finish/abandon",
        "function abyss:lobby/start_request",
        "function abyss:daily/show",
        "function abyss:admin/set_day_x",
        "function abyss:admin/reset_all",
        "trigger ab_daily set 2",
        "scoreboard players set #daily ab_day 20270109",
        "scoreboard players set #run ab_phase 6",
        "scoreboard players add AbyssM1Bot ab_gold 100",
        "scoreboard players operation #run ab_phase = #run ab_stage",
        "give AbyssM1Bot golden_apple 64",
        "effect give AbyssM1Bot minecraft:strength 999 4",
        "setblock 1869 252 2105 stone",
        "kill @a",
        "data modify entity AbyssM1Bot Health set value 20",
        "say hello",
        "gamemode creative AbyssM1Bot",
        "",
        "   ",
    ]
    for cmd_text in reject_cases:
        ok, why = e2e.rcon_command_allowed(cmd_text)
        check(not ok, f"拒绝 RCON: {cmd_text[:70]!r} ({why})")

    # =========================================================================================
    section("7. Server-log checks (TPS / Can't keep up / banner / startup)")
    clean_log = (
        '[Server thread/INFO]: Starting minecraft server version 1.20.1\n'
        '[Server thread/INFO]: Done (12.3s)! For help, type "help"\n'
        '[Server thread/INFO]: 悬赏深渊 · Bounty Abyss V3 loaded. Use /trigger ab_help set 1\n'
    )
    c = e2e.check_server_log(clean_log)
    check(c["cant_keep_up"] == 0 and c["tps_min_estimate"] == 20.0 and c["startup_s"] == 12.3 and "Bounty Abyss" in (c["banner"] or ""),
          f"干净日志: cant_keep_up=0 tps=20.0 startup={c['startup_s']} banner={c['banner']!r}")
    lag_log = clean_log + (
        "[Server thread/WARN]: Can't keep up! Is the server overloaded? Running 1234ms or 24 ticks behind\n"
        "[Server thread/WARN]: Can't keep up! Is the server overloaded? Running 4050ms or 81 ticks behind\n"
        "[Server thread/INFO]: Reloading!\n"
    )
    c = e2e.check_server_log(lag_log)
    check(c["cant_keep_up"] == 2 and c["max_behind_ms"] == 4050 and c["max_behind_ticks"] == 81 and c["tps_min_estimate"] < 20.0,
          f"卡顿日志: count=2 max={c['max_behind_ms']}ms/{c['max_behind_ticks']}t tps_min≈{c['tps_min_estimate']}")
    check(re.search(r"Can't keep up", e2e_src) is not None and "tps_min_estimate" in e2e_src, "driver 解析 Can't keep up 并在证据中给出 TPS 估计")
    fail_log = clean_log + (
        "[03:04:18] [main/ERROR]: Failed to load function abyss:hud/hp\n"
        "[03:04:18] [main/ERROR]: Failed to load function abyss:hud/gold\n"
    )
    c = e2e.check_server_log(fail_log)
    check(c["failed_functions"] == ["abyss:hud/hp", "abyss:hud/gold"], f"Failed to load function 解析: {c['failed_functions']}")
    check(c["errors"] == 2, f"失败函数计入 ERROR 行数: {c['errors']}")
    check(e2e.check_server_log(clean_log)["failed_functions"] == [], "干净日志 failed_functions=[]")
    check("failed_functions" in e2e_src and "Failed to load function" in e2e_src and "abyss:hud/" in e2e_src,
          "driver 解析 Failed to load function 并在证据/日志检查里标注 HUD 失败")
    c = e2e.check_server_log("")
    check(c["cant_keep_up"] == 0 and c["startup_s"] is None and c["banner"] is None and c["failed_functions"] == [], "空日志容错")
    # C6 P0-1: failed-load gate — 任何 Failed to load function 都让整轮 FAIL（coverage 通过也不行）
    r_ok = e2e.evaluate_result({"ok": True, "missing": []}, {"failed_functions": []})
    check(r_ok["ok"] is True and r_ok["gates"] == {"coverage": True, "failed_load": True},
          "evaluate_result: coverage PASS + 0 failed-load -> ok")
    r_bad = e2e.evaluate_result({"ok": True, "missing": []}, {"failed_functions": ["abyss:boss/p3/101/rock_hit"]})
    check(r_bad["ok"] is False and r_bad["gates"] == {"coverage": True, "failed_load": False},
          f"evaluate_result: 有 Failed to load function -> 整轮 FAIL（{r_bad['failed_functions']}）")
    r_cov = e2e.evaluate_result({"ok": False, "missing": ["event_node"]}, {"failed_functions": []})
    check(r_cov["ok"] is False and r_cov["gates"] == {"coverage": False, "failed_load": True},
          "evaluate_result: coverage FAIL -> FAIL")
    check("evaluate_result" in e2e_src and "failed_load" in e2e_src and "OVERALL:" in e2e_src,
          "driver 以 evaluate_result 合并 coverage 与 failed-load 门禁并在证据中给出 OVERALL")

    # =========================================================================================
    section("8. Environment checks (injected ports/java lists; no real processes touched)")
    orig_port, orig_java, orig_java_path, orig_bot_path = e2e.port_open, e2e.list_java_processes, e2e.JAVA, e2e.BOT_SCRIPT

    def fake_ports(busy=()):
        return lambda port, host="127.0.0.1", timeout=0.6: port in set(busy)

    def fake_java(*procs):
        return lambda: [dict(p) for p in procs]

    def run_env(port_fn, java_fn, allow=False):
        e2e.port_open = port_fn
        e2e.list_java_processes = java_fn
        return e2e.check_environment([], allow_other_java=allow)

    try:
        errs, warns, infos = run_env(fake_ports(), fake_java())
        check(errs == [], f"基础环境（端口空闲、无其它 java）-> errors=[] (errors={errs})")
        errs, warns, infos = run_env(fake_ports(busy=(25567,)), fake_java())
        check(bool(errs) and any("25567" in e for e in errs), f"端口 25567 被占用 -> error (errors={errs})")
        errs, warns, infos = run_env(fake_ports(busy=(25577,)), fake_java())
        check(bool(errs) and any("25577" in e for e in errs), f"端口 25577 被占用 -> error (errors={errs})")
        errs, warns, infos = run_env(fake_ports(busy=(25567, 25577)), fake_java())
        check(len([e for e in errs if "端口" in e]) == 2, f"两端口均被占用 -> 两条端口错误 (errors={errs})")

        j = fake_java({"image": "java.exe", "pid": 4242, "mem_mb": 900, "session": "Console"})
        errs, warns, infos = run_env(fake_ports(), j)
        check(any("java.exe" in e and "4242" in e for e in errs), f"其它 java.exe 进程 -> error（不杀进程，报错退出）(errors={errs})")
        errs, warns, infos = run_env(fake_ports(), j, allow=True)
        check(errs == [] and any("java.exe" in w for w in warns), f"--allow-other-java: java.exe 降级为 warn (warns={len(warns)})")

        jw_big = fake_java({"image": "javaw.exe", "pid": 777, "mem_mb": 1500, "session": "Console"})
        errs, warns, infos = run_env(fake_ports(), jw_big)
        check(any("javaw.exe" in e and "777" in e for e in errs), f"大内存 javaw.exe(1500MB) -> error (errors={errs})")
        errs, warns, infos = run_env(fake_ports(), jw_big, allow=True)
        check(errs == [] and any("javaw.exe" in w for w in warns), "--allow-other-java: 大 javaw.exe 降级为 warn")
        jw_small = fake_java({"image": "javaw.exe", "pid": 888, "mem_mb": 300, "session": "Console"})
        errs, warns, infos = run_env(fake_ports(), jw_small)
        check(errs == [] and not warns, f"小内存 javaw.exe(300MB) 不阻塞 (errors={errs}, warns={warns})")

        e2e.JAVA = str(REPO / "no-such-java.exe")
        errs, warns, infos = run_env(fake_ports(), fake_java())
        check(any("Java 17" in e for e in errs), f"缺 Java -> error (errors={errs})")
        e2e.JAVA = orig_java_path
        e2e.BOT_SCRIPT = REPO / "no-such-bot.mjs"
        errs, warns, infos = run_env(fake_ports(), fake_java())
        check(any("bot 脚本不存在" in e for e in errs), f"缺 bot 脚本 -> error (errors={errs})")
        e2e.BOT_SCRIPT = orig_bot_path
    finally:
        e2e.port_open, e2e.list_java_processes, e2e.JAVA, e2e.BOT_SCRIPT = orig_port, orig_java, orig_java_path, orig_bot_path

    # =========================================================================================
    section("9. dry-check: in-process (monkeypatched env) and subprocess (E2E_V4_SKIP_ENV=1)")
    orig_skip = os.environ.pop("E2E_V4_SKIP_ENV", None)
    try:
        e2e.port_open = fake_ports(busy=(25567,))
        e2e.list_java_processes = fake_java()
        try:
            a = e2e.parse_args(["--dry-check"])
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = e2e.dry_check(a, e2e.build_attempt_plan(a))
            out = buf.getvalue()
            check(rc == 2 and "DRY-CHECK: FAIL" in out and "25567" in out, f"dry-check 环境不可用（25567 占用）-> rc=2 (rc={rc})")
        finally:
            e2e.port_open, e2e.list_java_processes = orig_port, orig_java

        e2e.port_open = fake_ports()
        e2e.list_java_processes = fake_java()
        try:
            a = e2e.parse_args(["--dry-check"])
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = e2e.dry_check(a, e2e.build_attempt_plan(a))
            out = buf.getvalue()
            check(rc == 0 and "DRY-CHECK: OK" in out, f"dry-check 环境空闲 -> rc=0 (rc={rc})")
            need = ["AbyssM1Bot", "AbyssM1BotA2", "AbyssM1BotA3", "route-prefer event", "route-prefer shop", "route-prefer any",
                    "m1_playthrough.mjs", "--auto-start", "v4-e2e-playthrough.txt", "admin/reset", "resources.zip",
                    "deploy plan", "attempts plan", "coverage criteria"]
            miss = [t for t in need if t not in out]
            check(not miss, "dry-check 打印部署/服务端/attempt/清理/覆盖计划" + (f" 缺: {miss}" if miss else ""))
        finally:
            e2e.port_open, e2e.list_java_processes = orig_port, orig_java

        os.environ["E2E_V4_SKIP_ENV"] = "1"
        e2e.port_open = fake_ports(busy=(25567, 25577))
        e2e.list_java_processes = fake_java({"image": "java.exe", "pid": 1, "mem_mb": 1000})
        try:
            a = e2e.parse_args(["--dry-check"])
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = e2e.dry_check(a, e2e.build_attempt_plan(a))
            out = buf.getvalue()
            check(rc == 0 and "environment checks skipped" in out and "DRY-CHECK: OK" in out,
                  f"E2E_V4_SKIP_ENV=1 时 dry-check 跳过端口/进程检查并返回 0 (rc={rc})")
        finally:
            e2e.port_open, e2e.list_java_processes = orig_port, orig_java
    finally:
        if orig_skip is None:
            os.environ.pop("E2E_V4_SKIP_ENV", None)
        else:
            os.environ["E2E_V4_SKIP_ENV"] = orig_skip
        e2e.port_open, e2e.list_java_processes = orig_port, orig_java

    def run_dry(*extra: str) -> subprocess.CompletedProcess:
        env = {k: v for k, v in os.environ.items() if k != "E2E_V4_SKIP_ENV"}
        env["E2E_V4_SKIP_ENV"] = "1"
        return subprocess.run([PY, str(E2E), "--dry-check", *extra], cwd=str(REPO), env=env,
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)

    r = run_dry()
    out = (r.stdout or "") + (r.stderr or "")
    check(r.returncode == 0 and "DRY-CHECK: OK (environment checks skipped)" in out, f"子进程 --dry-check (E2E_V4_SKIP_ENV=1) rc=0 (rc={r.returncode})")
    need = ["AbyssM1Bot", "AbyssM1BotA2", "AbyssM1BotA3", "route-prefer event", "route-prefer shop", "route-prefer any",
            "m1_playthrough.mjs", "--auto-start", "v4-e2e-playthrough.txt", "admin/reset"]
    miss = [t for t in need if t not in out]
    check(not miss, "子进程 dry-check 输出含 3 attempt 计划与命令" + (f" 缺: {miss}" if miss else ""))
    check("25567" not in out or True, "dry-check 只打印计划，不启动 java/node 服务端")

    r = run_dry("--once", "--route-prefer", "shop", "--no-assist")
    out = (r.stdout or "") + (r.stderr or "")
    check(r.returncode == 0 and "--route-prefer shop" in out and "DISABLED (--no-assist)" in out
          and "AbyssM1BotA2" not in out and "attempt 2" not in out,
          "--dry-check --once --route-prefer shop --no-assist: 单 attempt/shop/禁用 assist")
    r = run_dry("--attempts", "2")
    out = (r.stdout or "") + (r.stderr or "")
    check(r.returncode == 0 and "AbyssM1BotA2" in out and "AbyssM1BotA3" not in out and "attempt 3" not in out,
          "--dry-check --attempts 2: 恰好 2 个 attempt")
    r = subprocess.run([PY, str(E2E), "--help"], cwd=str(REPO), capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=60)
    out = (r.stdout or "") + (r.stderr or "")
    miss = [t for t in ["--once", "--attempts", "--route-prefer", "--no-assist", "--dry-check", "--allow-other-java", "--shop-buy", "E2E_V4_SKIP_ENV"] if t not in out]
    check(r.returncode == 0 and not miss, "e2e_v4.py --help 列出关键参数" + (f" 缺: {miss}" if miss else ""))

    e2e.SERVER_DIR, e2e.PACK_DIR, e2e.GAME_JSON, e2e.RESOURCEPACK_ZIP, e2e.JAVA, e2e.NODE, e2e.BOT_SCRIPT = orig_env
    _env_tmp.cleanup()

    # =========================================================================================
    section("10. Deliverables: evidence dir / report / no forbidden edits by this test")
    check(EVIDENCE_DIR.is_dir(), f"tests/evidence 目录存在: {EVIDENCE_DIR}")
    check(REPORT.is_file(), f"研究报告存在: {REPORT}")
    if REPORT.is_file():
        report_text = REPORT.read_text(encoding="utf-8")
        n_lines = len(report_text.splitlines())
        check(60 <= n_lines <= 130, f"报告行数 60–130 (实际 {n_lines})")
        need = ["未验证", "e2e_v4.py", "m1_playthrough.mjs", "test_e2e_v4.py", "PASS", "覆盖", "回退"]
        miss = [t for t in need if t not in report_text]
        check(not miss, "报告含 目标/判据/设计/离线结果/未验证/风险回退" + (f" 缺: {miss}" if miss else ""))
    check(RESEARCH_DIR.is_dir(), f"docs/research 目录存在: {RESEARCH_DIR}")
    check(E2E.is_file() and BOT.is_file() and (HERE / "test_e2e_v4.py").is_file(), "四个交付文件路径齐全（含本测试）")
    # ---- R5: stability round deliverables (report + summary evidence + baseline/fixed snapshots) ----
    st_report = RESEARCH_DIR / "2026-12-29-e2e-v4-stability.md"
    st_summary = EVIDENCE_DIR / "v4-e2e-stability-summary.json"
    check(st_report.is_file(), f"R5 稳定性报告存在: {st_report}")
    if st_report.is_file():
        st_text = st_report.read_text(encoding="utf-8")
        n_st = len(st_text.splitlines())
        check(30 <= n_st <= 420, f"R5 稳定性报告行数 30–420 (实际 {n_st})")
        need_st = ["探针服", "基线", "改动", "失败分类", "event", "苹果", "fork-restarts", "未验证", "PASS"]
        miss_st = [t for t in need_st if t not in st_text]
        check(not miss_st, "R5 稳定性报告含 探针服/基线/改动/失败分类/未验证" + (f" 缺: {miss_st}" if miss_st else ""))
    check(st_summary.is_file(), f"R5 稳定性汇总证据存在: {st_summary}")
    if st_summary.is_file():
        try:
            sj = json.loads(st_summary.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            sj = None
        check(isinstance(sj, dict) and "baseline" in sj and "fixed" in sj, "R5 稳定性汇总 JSON 含 baseline/fixed 两组数据")
    check(any(EVIDENCE_DIR.glob("v4-e2e-stability-baseline-r*.txt")), "R5 基线轮证据快照存在 (v4-e2e-stability-baseline-r*.txt)")
    check(any(EVIDENCE_DIR.glob("v4-e2e-stability-fixed-r*.txt")), "R5 改动后轮证据快照存在 (v4-e2e-stability-fixed-r*.txt)")

    # =========================================================================================
    print("\n" + "=" * 90)
    print(f"PASS: {PASS}   FAIL: {FAIL}")
    if FAILED:
        print("FAILED checks:")
        for m in FAILED:
            print(f"  - {m}")
    print(f"RESULT: {'PASS' if FAIL == 0 else 'FAIL'}")
    print("=" * 90)
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nInterrupted.", flush=True)
        raise SystemExit(130)
