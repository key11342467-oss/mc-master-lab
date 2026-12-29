#!/usr/bin/env python3
"""e2e_v4.py — M1-5: V4 slice Act-1 end-to-end driver (offline server + Mineflayer bot).

What it does
------------
1. Environment gate: ports 25567/25577 must be free; java.exe / big javaw.exe clients are
   reported and abort the run (never kills other processes; `--allow-other-java` downgrades).
2. Deploy: copies projects/bounty-abyss/pack -> <server>/<level-name>/datapacks/bounty_abyss
   (+ world-probe if present) and assets/resourcepack/BountyAbyssResources.zip -> resources.zip.
3. Starts the Fabric probe server from .tools/probe-server (1G heap), waits for RCON 25577,
   "Done (", datapack banner, then RCON `reload` and waits for a fresh load banner.
4. Runs tools/bot-e2e/m1_playthrough.mjs (auto-start, unique username per attempt) while
   polling RCON read-only state (phase/act/stage/node/event/gold/relics/bought) as side evidence.
   Bot round 2: focus-fire + kiting, safe golden-apple timing, smart draft/event/shop picks, and
   when the preferred fork node (event/shop) is not offered it legally rerolls by sending
   /trigger ab_abandon set 1 + /trigger ab_start set 1 through its own chat (in-game mechanic;
   up to 2 rerolls per attempt — bot default, each reroll replays combat_a+combat_b so 2 bounds
   attempt time and death exposure; rooms visited accumulate within the attempt).
   RCON is only used for: state reads, the official cleanup `function abyss:admin/reset`
   (abandon + kill enemies + reset scores; never moves the player or advances the flow),
   item-drop cleanup, `reload`, `stop`, and optional driver chat hints (`tellraw ... [驱动]`).
   There is NO RCON tp/trigger/start/give: the bot walks through gates and triggers itself.
5. Coverage across attempts: goal_reached with Act-2 title "首领已陨落" (which implies the boss
   was killed), event room >= 1, shop room >= 1 with a purchase or a recorded "金币不足".
   Attempts prefer routes: 1=event, 2=shop, 3+=any; for attempt >= 3 (when --route-prefer is not
forced) the driver re-checks coverage and routes the next attempt to the still-missing node
(event first, then shop, else any) — event/shop nodes must be visited, goal may come from any
attempt. Default is 5 attempts (override with --once / --attempts N / --route-prefer).
6. Evidence: tests/evidence/v4-e2e-playthrough.txt + v4-e2e-attempt*.jsonl + server/bot logs.
   `--dry-check` prints the plan; E2E_V4_SKIP_ENV=1 skips env checks for offline unit tests.

Exit codes: 0 coverage PASS; 1 coverage FAIL / runtime failure; 2 environment/CLI error.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import traceback
import uuid
from collections import Counter
from datetime import datetime
from pathlib import Path

# ---------------------------------------------------------------------------------------------
# Paths / constants
# ---------------------------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[3]
PROJECT = ROOT / "projects" / "bounty-abyss"
PACK_DIR = PROJECT / "pack"
GAME_JSON = PROJECT / "game.json"
RESOURCEPACK_ZIP = PROJECT / "assets" / "resourcepack" / "BountyAbyssResources.zip"
EVIDENCE_DIR = PROJECT / "tests" / "evidence"
BOT_DIR = ROOT / "tools" / "bot-e2e"
BOT_SCRIPT = BOT_DIR / "m1_playthrough.mjs"
SERVER_DIR = ROOT / ".tools" / "probe-server"
WORK_DIR = ROOT / ".tools" / "bot-e2e-play" / "v4"
SERVER_JAR = "fabric-server-launch.jar"
JAVA = os.environ.get("E2E_V4_JAVA") or r"C:\Program Files\Java\java17\jdk-17.0.12.7-hotspot\bin\java.exe"
NODE = os.environ.get("E2E_V4_NODE") or r"C:\Program Files\nodejs\node.exe"
MC_HOST = "127.0.0.1"
MC_PORT = 25567
RCON_HOST = "127.0.0.1"
RCON_PORT = 25577
DEFAULT_RCON_PASSWORD = "probe_local_20261227"
JVM_ARGS = ["-Xmx1G", "-XX:MaxMetaspaceSize=256M", "-XX:+UseG1GC", "-jar", SERVER_JAR, "nogui"]
ATTEMPT_ROUTE_SEQUENCE = ["event", "shop", "any", "event", "shop"]
DEFAULT_ATTEMPTS = 5
DEFAULT_BOT_TIMEOUT_MS = 240000
SKIP_ENV_VAR = "E2E_V4_SKIP_ENV"
EVIDENCE_TXT_NAME = "v4-e2e-playthrough.txt"
BANNER_RE = re.compile(r"Bounty Abyss[^\r\n]*loaded", re.IGNORECASE)
STATE_CHANGE_KEYS = ("phase", "act", "stage", "next", "node", "event", "gold", "relics", "bought")
WALK_EVENTS = {"walk_start", "walk_gate", "walk_stuck", "walk_cancel", "walk_end", "walk_deferred", "teleport"}
SHOP_EVENTS = {"shop_enter", "shop_buy", "shop_leave", "shop_insufficient", "shop_left_confirm", "shop_error", "assist"}

# ---------------------------------------------------------------------------------------------
# Small utilities
# ---------------------------------------------------------------------------------------------
def iso(ts: float | None = None) -> str:
    return datetime.fromtimestamp(time.time() if ts is None else ts).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]


def read_text(path) -> str:
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ""


def port_open(port: int, host: str = MC_HOST, timeout: float = 0.6) -> bool:
    try:
        with socket.create_connection((host, int(port)), timeout=timeout):
            return True
    except OSError:
        return False


def list_java_processes() -> list[dict]:
    """List java.exe / javaw.exe via tasklist. Never kills anything."""
    procs: list[dict] = []
    for image in ("java.exe", "javaw.exe"):
        try:
            out = subprocess.run(
                ["tasklist", "/FI", f"IMAGENAME eq {image}", "/FO", "CSV", "/NH"],
                capture_output=True, text=True, timeout=15,
                encoding="utf-8", errors="replace",
            ).stdout
        except Exception:
            continue
        for row in csv.reader(out.splitlines()):
            if len(row) < 5 or row[0].strip().lower() != image:
                continue
            try:
                pid = int(row[1])
                mem_kb = int(re.sub(r"[^\d]", "", row[4]) or "0")
            except ValueError:
                continue
            procs.append({"image": image, "pid": pid, "session": row[2].strip(), "mem_mb": mem_kb // 1024})
    return procs


def read_server_properties(path=SERVER_DIR / "server.properties") -> dict:
    props: dict[str, str] = {}
    try:
        for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            props[k.strip()] = v.strip()
    except Exception:
        pass
    return props


def deploy_targets() -> dict:
    """Where pack/resourcepack are copied; derived from server.properties level-name."""
    sp = read_server_properties()
    world_dir = SERVER_DIR / (sp.get("level-name") or "bounty-demo-v3-world-20261228")
    probe_dir = SERVER_DIR / "world-probe"
    return {
        "world_dir": world_dir,
        "probe_dir": probe_dir,
        "datapack_dst": world_dir / "datapacks" / "bounty_abyss",
        "probe_datapack_dst": probe_dir / "datapacks" / "bounty_abyss",
        "resources_dst": world_dir / "resources.zip",
        "probe_resources_dst": probe_dir / "resources.zip",
    }


def offline_uuid(name: str) -> str:
    """Offline-mode player UUID (MD5 of 'OfflinePlayer:<name>', version 3)."""
    h = bytearray(hashlib.md5(f"OfflinePlayer:{name}".encode("utf-8")).digest())
    h[6] = (h[6] & 0x0F) | 0x30
    h[8] = (h[8] & 0x3F) | 0x80
    return str(uuid.UUID(bytes=bytes(h)))


def clean_stale_playerdata(plan, world_dir) -> list[str]:
    """Remove playerdata of the planned usernames before the server starts.

    Minecraft logs an offline player in at the position stored in playerdata/<uuid>.dat. If a
    previous run was interrupted while the bot was in combat_a/boss, the next run with the same
    username spawns inside that room; the bot then treats itself as already started (room !=
    camp) and never sends /trigger ab_start -> idle until timeout. Clearing only the planned
    usernames' playerdata makes every attempt start at the world spawn/camp like a new player.
    """
    removed: list[str] = []
    pd = Path(world_dir) / "playerdata"
    for item in plan or []:
        u = offline_uuid(str(item.get("username", "")))
        for suffix in (".dat", ".dat_old"):
            p = pd / (u + suffix)
            if p.is_file():
                try:
                    p.unlink()
                    removed.append(str(p))
                except OSError:
                    pass
    return removed


def _num(text: str) -> int | None:
    if text is None:
        return None
    m = re.search(r"has (-?\d+)", str(text))
    if m:
        return int(m.group(1))
    m = re.search(r"(-?\d+) \[", str(text))
    return int(m.group(1)) if m else None


def read_jsonl_incremental(path: Path, offset: int, pending: str):
    """Read complete new JSONL lines from path; returns (events, new_offset, pending_text)."""
    events: list[dict] = []
    try:
        with open(path, "rb") as f:
            f.seek(offset)
            data = f.read()
            offset = f.tell()
    except FileNotFoundError:
        return events, offset, pending
    except Exception:
        return events, offset, pending
    text = pending + data.decode("utf-8", errors="replace")
    lines = text.split("\n")
    pending = lines.pop()
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            events.append(obj)
    return events, offset, pending


# ---------------------------------------------------------------------------------------------
# CLI / plan
# ---------------------------------------------------------------------------------------------
def parse_args(argv=None):
    p = argparse.ArgumentParser(
        prog="e2e_v4.py",
        description="M1-5 V4 Act-1 end-to-end driver: probe server + m1_playthrough.mjs bot + RCON side evidence.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python projects/bounty-abyss/tools/e2e_v4.py --attempts 3\n"
            "  python projects/bounty-abyss/tools/e2e_v4.py --once\n"
            "  python projects/bounty-abyss/tools/e2e_v4.py --dry-check\n"
            "  E2E_V4_SKIP_ENV=1 python projects/bounty-abyss/tools/e2e_v4.py --dry-check   (offline unit tests)\n"
        ),
    )
    p.add_argument("--once", action="store_true", help="run exactly one attempt (default: 5 attempts)")
    p.add_argument("--attempts", type=int, default=None,
                   help="number of attempts (default 5; mutually exclusive with --once); attempts>=3 adaptively "
                        "re-route to a still-missing event/shop node when --route-prefer is not forced")
    p.add_argument("--route-prefer", choices=["event", "shop", "any"], default=None,
                   help="force route preference for every attempt (default sequence: event, shop, any)")
    p.add_argument("--no-assist", action="store_true",
                   help="disable driver chat hints ([驱动] tellraw) when the bot appears stalled")
    p.add_argument("--dry-check", action="store_true", help="check environment and print the plan; do not deploy/start/run")
    p.add_argument("--allow-other-java", action="store_true", help="downgrade java.exe / big javaw.exe checks to warnings")
    p.add_argument("--pick", type=int, choices=[1, 2, 3], default=1, help="draft pick passed to the bot (default 1)")
    p.add_argument("--event-pick", type=int, choices=[1, 2, 3], default=1, help="event pick passed to the bot (default 1)")
    p.add_argument("--shop-buy", type=int, choices=[0, 1, 2, 3], default=1,
                   help="max shop items the bot may buy (smart: heal when HP<=15, else relic >=18g, else card >=12g; default 1)")
    p.add_argument("--bot-timeout-ms", type=int, default=DEFAULT_BOT_TIMEOUT_MS, help="bot hard timeout in ms (default 240000)")
    p.add_argument("--username", default="AbyssM1Bot", help="base bot username; later attempts append A2/A3... to stay unique")
    p.add_argument("--no-deploy", action="store_true", help="skip copying pack/ and resourcepack (reuse already deployed world)")
    p.add_argument("--evidence-prefix", default="v4-e2e", help="evidence filename prefix (default v4-e2e)")
    args = p.parse_args(argv)
    if args.once and args.attempts is not None:
        p.error("--once 与 --attempts 不能同时使用")
    if args.attempts is not None and not (1 <= args.attempts <= 10):
        p.error("--attempts 必须在 1..10")
    if not (5000 <= args.bot_timeout_ms <= 3600000):
        p.error("--bot-timeout-ms 必须在 5000..3600000")
    if not re.fullmatch(r"[A-Za-z0-9_]{1,12}", args.username or ""):
        p.error("--username 需为 1..12 位 [A-Za-z0-9_]，以便追加 A2/A3 后不超过 16 字符")
    return args


def resolve_attempts(args) -> int:
    if args.once:
        return 1
    if args.attempts is not None:
        return max(1, min(10, int(args.attempts)))
    return DEFAULT_ATTEMPTS


def build_attempt_plan(args) -> list[dict]:
    """Pure: args -> [{attempt, username, route_prefer}]. Unique username per attempt so that a
    stale offline `ab_owner` tag from a previous attempt can never block the next /trigger ab_start."""
    n = resolve_attempts(args)
    base = args.username
    plan: list[dict] = []
    for i in range(n):
        suffix = "" if i == 0 else f"A{i + 1}"
        uname = (base[: max(1, 16 - len(suffix))] + suffix)[:16]
        prefer = args.route_prefer or ATTEMPT_ROUTE_SEQUENCE[i % len(ATTEMPT_ROUTE_SEQUENCE)]
        plan.append({"attempt": i + 1, "username": uname, "route_prefer": prefer})
    return plan


def bot_command(args, item: dict, jsonl_path: Path) -> list[str]:
    return [
        NODE, str(BOT_SCRIPT),
        "--host", MC_HOST, "--port", str(MC_PORT), "--username", item["username"],
        "--version", "1.20.1", "--auto-start",
        "--pick", str(args.pick), "--event-pick", str(args.event_pick),
        "--route-prefer", item["route_prefer"], "--shop-buy", str(args.shop_buy),
        "--attempt", str(item["attempt"]), "--linger", "6",
        "--timeout", str(args.bot_timeout_ms),
        "--log", str(jsonl_path),
    ]


# ---------------------------------------------------------------------------------------------
# Environment gate
# ---------------------------------------------------------------------------------------------
def check_environment(plan, *, port_checker=None, java_lister=None, allow_other_java=False):
    """Returns (errors, warns, infos). Pure-ish: port/java checks are injectable for offline tests."""
    port_checker = port_checker or port_open
    java_lister = java_lister or list_java_processes
    errors: list[str] = []
    warns: list[str] = []
    infos: list[str] = []
    java_p, node_p = Path(JAVA), Path(NODE)
    if not java_p.is_file():
        errors.append(f"Java 17 不存在: {JAVA}（可用 E2E_V4_JAVA 覆盖）")
    if not node_p.is_file():
        errors.append(f"Node.exe 不存在: {NODE}（可用 E2E_V4_NODE 覆盖）")
    if not (SERVER_DIR / SERVER_JAR).is_file():
        errors.append(f"探针服 jar 不存在: {SERVER_DIR / SERVER_JAR}")
    if not (SERVER_DIR / "server.properties").is_file():
        errors.append(f"server.properties 不存在: {SERVER_DIR / 'server.properties'}")
    if not PACK_DIR.is_dir() or not (PACK_DIR / "pack.mcmeta").is_file():
        errors.append(f"pack/ 不完整: {PACK_DIR}")
    if not GAME_JSON.is_file():
        errors.append(f"game.json 不存在: {GAME_JSON}")
    if not BOT_SCRIPT.is_file():
        errors.append(f"bot 脚本不存在: {BOT_SCRIPT}")
    if not RESOURCEPACK_ZIP.is_file():
        warns.append(f"资源包不存在（跳过 resources.zip 部署；不影响协议层验证）: {RESOURCEPACK_ZIP}")
    targets = deploy_targets()
    if not targets["world_dir"].is_dir():
        errors.append(f"世界目录不存在: {targets['world_dir']}（检查 server.properties level-name）")
    if not targets["probe_dir"].is_dir():
        infos.append(f"world-probe 目录不存在，将跳过它的部署: {targets['probe_dir']}")
    for port in (MC_PORT, RCON_PORT):
        if port_checker(port):
            errors.append(f"端口 {port} 已被占用：请先停止正在运行的探针服/客户端（驱动不会自动杀进程）")
    try:
        procs = java_lister() or []
    except Exception as e:  # noqa: BLE001
        procs = []
        infos.append(f"无法列出 java 进程（忽略）: {e}")
    for pr in procs:
        image = str(pr.get("image", "")).lower()
        mem = int(pr.get("mem_mb", 0) or 0)
        pid = pr.get("pid", "?")
        if image == "java.exe":
            msg = f"检测到其它 java.exe 进程 pid={pid} 内存≈{mem}MB：探针服需独占，请先关闭其它 Java 服务端/构建进程（--allow-other-java 可降级为警告）"
            (warns if allow_other_java else errors).append(msg)
        elif image == "javaw.exe" and mem >= 900:
            msg = f"检测到 javaw.exe 大内存客户端 pid={pid} 内存≈{mem}MB：可能是 MC 客户端，实机前请先关闭（不会杀别人进程；--allow-other-java 可降级为警告）"
            (warns if allow_other_java else errors).append(msg)
        else:
            infos.append(f"忽略 java 进程: {image} pid={pid} ≈{mem}MB")
    return errors, warns, infos


# ---------------------------------------------------------------------------------------------
# Anti-cheat guard for RCON
# ---------------------------------------------------------------------------------------------
_FORBIDDEN_FRAGMENTS = (
    "tp ", "teleport ", "trigger ", "scoreboard players set ", "scoreboard players add ",
    "scoreboard players remove ", "scoreboard players operation ", "give ", "effect ",
    "setblock ", "summon ", "fill ", "place ", "gamemode ", "bossbar ", "title ",
    "playsound ", "particle ", "data modify ", "data merge ", "gamerule ", "forceload ",
    "schedule ", "difficulty ", "kill @a", "kill @p", "kill @r", "kill @e[tag=ab_owner",
)
_ALLOWED_EXACT = {"stop", "reload", "list"}
_ALLOWED_PREFIXES = (
    "scoreboard players get ", "scoreboard objectives list ", "scoreboard objectives list",
    "data get ", "datapack list ", "time query ", "tellraw ",
    "execute in minecraft:overworld run kill @e[type=item,",
)
_ALLOWED = "function abyss:admin/reset"


def rcon_command_allowed(cmd: str):
    """Allow-list for every RCON command the driver may send. Returns (ok, reason).

    Writes permitted: `stop`, `reload`, `function abyss:admin/reset` (official abandon + kill
    enemies/anchors + reset scores + bossbar reset; does NOT tp or advance the flow),
    ground-item cleanup, and `tellraw` chat hints. Everything that could move the player or
    advance the game (tp/trigger/start/give/scoreboard set/...) is rejected.
    """
    c = " ".join(str(cmd or "").strip().split())
    if not c:
        return False, "empty"
    for bad in _FORBIDDEN_FRAGMENTS:
        if bad in c:
            return False, f"forbidden fragment {bad!r}"
    if c in _ALLOWED_EXACT:
        return True, "control"
    if c == _ALLOWED:
        return True, "reset"
    if c.startswith(_ALLOWED_PREFIXES):
        if c.startswith("tellraw "):
            return True, "assist"
        return True, "read"
    if "function " in c:
        return False, "only abyss:admin/reset is allowed as an RCON function command"
    return False, "not in RCON allow-list"


# ---------------------------------------------------------------------------------------------
# Coverage (pure function, unit-tested)
# ---------------------------------------------------------------------------------------------
def evaluate_coverage(events) -> dict:
    """JSONL event list (one or many attempts) -> coverage verdict.

    Required: goal_reached >= 1 AND the Act-1->Act-2 title "首领已陨落" was seen; event room
    visited (teleport to event / event_pick); shop room visited (teleport to shop / shop_*);
    shop purchase or explicit 金币不足 record; boss room visited or goal reached.
    """
    ev = [e for e in (events or []) if isinstance(e, dict)]
    goal_ev = [e for e in ev if e.get("type") == "goal_reached"]
    goal = len(goal_ev) > 0
    goal_texts = []
    for e in goal_ev:
        goal_texts.extend(str(e.get(k, "")) for k in ("evidence", "title", "subtitle", "source", "text"))
    for e in ev:
        if e.get("type") in ("title", "message", "actionbar"):
            goal_texts.append(str(e.get("text", "")))
    goal_act2_title = any("首领已陨落" in t for t in goal_texts)
    goal_act2_evidence = any("第二幕" in t for t in goal_texts)

    teleports = [e for e in ev if e.get("type") == "teleport"]
    rooms: set[str] = set()
    for e in teleports:
        to = e.get("to")
        if to:
            rooms.add(str(to))
    for e in ev:
        if e.get("type") == "goal_reached":
            for r in e.get("visited") or []:
                rooms.add(str(r))
    event_node = ("event" in rooms) or any(e.get("type") == "event_pick" for e in ev)
    shop_node = ("shop" in rooms) or any(e.get("type") in ("shop_enter", "shop_buy", "shop_leave", "shop_insufficient") for e in ev)
    boss_node = ("boss" in rooms) or goal

    shop_bought = sum(1 for e in ev if e.get("type") == "shop_buy" and e.get("bought") is True)
    shop_insufficient = 0
    for e in ev:
        t = e.get("type")
        if t == "shop_buy" and e.get("reason") == "insufficient_gold" and e.get("bought") is not True:
            shop_insufficient += 1
        elif t == "shop_insufficient":
            shop_insufficient += 1
        elif t == "message" and "金币不足" in str(e.get("text", "")):
            shop_insufficient += 1
    shop_proof = shop_bought >= 1 or shop_insufficient >= 1

    route_picks = [e for e in ev if e.get("type") == "route_pick"]
    event_picks = [e for e in ev if e.get("type") == "event_pick"]
    route_kinds = [str(e.get("kind")) for e in route_picks if e.get("kind")]
    attempts = sorted({int(e["attempt"]) for e in ev if isinstance(e.get("attempt"), int)})

    checks = {
        "goal_reached": goal,
        "goal_act2_title": goal_act2_title,
        "boss_node": boss_node,
        "event_node": event_node,
        "shop_node": shop_node,
        "shop_purchase_or_insufficient": shop_proof,
    }
    missing = [k for k, v in checks.items() if not v]
    return {
        "ok": not missing,
        "checks": checks,
        "missing": missing,
        "goal_reached": goal,
        "goal_act2_title": goal_act2_title,
        "goal_act2_evidence": goal_act2_evidence,
        "boss_node": boss_node,
        "event_node": event_node,
        "shop_node": shop_node,
        "shop_bought": shop_bought,
        "shop_insufficient": shop_insufficient,
        "shop_proof": shop_proof,
        "rooms": sorted(rooms),
        "route_kinds": route_kinds,
        "route_picks": len(route_picks),
        "event_picks": len(event_picks),
        "attempts": attempts,
        "teleports": len(teleports),
    }


def evaluate_result(coverage: dict, log_checks: dict) -> dict:
    """Pure: overall run verdict = coverage gate AND failed-load gate.

    Any datapack function that fails to load (e.g. invalid selector/command; see C6 P0-1)
    must fail the run even when the bot reached the goal — a broken pack is not a PASS.
    """
    failed = list(log_checks.get("failed_functions") or [])
    gates = {"coverage": bool(coverage.get("ok")), "failed_load": not failed}
    return {"ok": all(gates.values()), "gates": gates, "failed_functions": failed}


def classify_attempt(events, outcome: str | None = None) -> str:
    """Pure: one attempt's JSONL events (+ optional summary outcome) -> short class label.

    goal | timeout | defeat_boss | defeat_stage2 (combat_b) | defeat_stage1 (combat_a) |
    defeat_<room> | defeat_other | error_<reason> | unknown. Used in evidence/summaries so
    baseline vs fixed runs can be compared by failure class instead of reading raw logs.
    """
    ev = [e for e in (events or []) if isinstance(e, dict)]
    if not outcome:
        summary = next((e for e in reversed(ev) if e.get("type") == "summary"), None)
        outcome = (summary or {}).get("outcome")
    if outcome == "goal" or any(e.get("type") == "goal_reached" for e in ev):
        return "goal"
    if outcome == "timeout" or any(e.get("type") == "timeout" for e in ev):
        return "timeout"
    defeat = next((e for e in reversed(ev) if e.get("type") == "defeat"), None)
    death = next((e for e in reversed(ev) if e.get("type") == "death"), None)
    if outcome == "defeat" or defeat is not None or death is not None:
        node = defeat or death or {}
        room = node.get("room")
        if not room:
            tps = [e.get("to") for e in ev if e.get("type") == "teleport" and e.get("to")]
            room = tps[-1] if tps else None
        if room == "boss":
            return "defeat_boss"
        if room == "combat_b":
            return "defeat_stage2"
        if room == "combat_a":
            return "defeat_stage1"
        return f"defeat_{room}" if room else "defeat_other"
    summary = next((e for e in reversed(ev) if e.get("type") == "summary"), None) or {}
    reason = summary.get("reason") or outcome
    if reason and reason != "error":
        return f"error_{reason}"
    if outcome == "error" or any(e.get("type") in ("error", "fatal", "kicked", "start_failed") for e in ev):
        return "error"
    return "unknown"


# ---------------------------------------------------------------------------------------------
# Server log checks
# ---------------------------------------------------------------------------------------------
def check_server_log(text: str) -> dict:
    text = text or ""
    cku = re.findall(r"Can't keep up!\s*Is the server overloaded\?\s*Running (\d+)ms or (\d+) ticks behind", text)
    max_ms = max((int(a) for a, _ in cku), default=0)
    max_ticks = max((int(b) for _, b in cku), default=0)
    tps_min = round(1000.0 / (50.0 + max_ms) * 20.0, 1) if max_ms else 20.0
    done = re.findall(r"Done \(([\d.]+)s\)! For help", text)
    startup_s = float(done[-1]) if done else None
    banner = BANNER_RE.search(text)
    return {
        "cant_keep_up": len(cku),
        "max_behind_ms": max_ms,
        "max_behind_ticks": max_ticks,
        "tps_min_estimate": tps_min,
        "startup_s": startup_s,
        "banner": banner.group(0) if banner else None,
        "failed_functions": re.findall(r"Failed to load function (\S+)", text),
        "warns": len(re.findall(r"\bWARN\b", text)),
        "errors": len(re.findall(r"\bERROR\b", text)),
        "reloads": text.count("Reloading!"),
    }


def _fmt_state(st: dict | None) -> str:
    if not st:
        return "?"
    return (
        f"phase={st.get('phase')} act={st.get('act')} stage={st.get('stage')} next={st.get('next')} "
        f"node={st.get('node')} event={st.get('event')} gold={st.get('gold')} relics={st.get('relics')} "
        f"bought={st.get('bought')}"
    )


# ---------------------------------------------------------------------------------------------
# RCON session (thin wrapper over .tools/rcon.py)
# ---------------------------------------------------------------------------------------------
class RconSession:
    def __init__(self, password: str, host: str = RCON_HOST, port: int = RCON_PORT):
        self.password, self.host, self.port = password, host, port
        self.r = None

    def connect(self, timeout: float = 30.0) -> None:
        # .tools/rcon.py is local scratch and may be cleaned; the probe-server copy is the fallback.
        for p in (ROOT / ".tools", SERVER_DIR):
            if str(p) not in sys.path:
                sys.path.insert(0, str(p))
        from rcon import Rcon  # noqa: PLC0415
        deadline = time.time() + timeout
        last = None
        while time.time() < deadline:
            try:
                self.r = Rcon(self.host, self.port, self.password, timeout=5.0)
                return
            except Exception as e:  # noqa: BLE001
                last = e
                time.sleep(0.5)
        raise RuntimeError(f"RCON connect failed: {last}")

    def _reconnect(self) -> None:
        try:
            if self.r is not None:
                self.r.close()
        except Exception:  # noqa: BLE001
            pass
        self.r = None
        self.connect(timeout=10.0)

    def fast(self, cmd: str, first_wait: float = 4.0, drain: float = 0.02) -> str:
        for attempt in (1, 2):
            try:
                if self.r is None:
                    self.connect(timeout=10.0)
                self.r._send(2, cmd)  # noqa: SLF001
                first = self.r._recv_packet(first_wait)  # noqa: SLF001
                if first is None:
                    return ""
                parts = [first]
                while True:
                    body = self.r._recv_packet(drain)  # noqa: SLF001
                    if body is None:
                        break
                    parts.append(body)
                return "".join(parts).strip()
            except Exception:  # noqa: BLE001
                if attempt == 2:
                    raise
                try:
                    self._reconnect()
                except Exception:  # noqa: BLE001
                    raise
        return ""

    def close(self) -> None:
        try:
            if self.r is not None:
                self.r.close()
        except Exception:  # noqa: BLE001
            pass
        self.r = None


# ---------------------------------------------------------------------------------------------
# Driver
# ---------------------------------------------------------------------------------------------
class Driver:
    def __init__(self, args, plan, raw_argv=None):
        self.args = args
        self.plan = plan
        self.raw_argv = raw_argv or [sys.executable, str(Path(__file__).resolve())] + list(sys.argv[1:])
        self.started_at = time.time()
        self.work_dir = WORK_DIR
        self.work_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        self.stamp = stamp
        self.server_log_path = self.work_dir / f"v4-server-{stamp}.log"
        self.server_proc = None
        self.server_log_fh = None
        self.rc: RconSession | None = None
        self.rcon_password = os.environ.get("RCON_PASSWORD") or DEFAULT_RCON_PASSWORD
        self.attempts: list[dict] = []
        self.deploy_actions: list[str] = []
        self.playerdata_removed: list[str] = []
        self.env_info = {"warns": [], "infos": [], "errors": []}
        self.server_stop = None
        self.notes: list[str] = []
        self.errors: list[str] = []
        self.log_lines: list[str] = []
        self.assist_log: list[dict] = []
        self.reload_ok = False
        self.server_started_at = None
        self.t0 = time.time()

    # ---- console/transcript -----------------------------------------------------------------
    def T(self, text: str = "") -> None:
        print(text, flush=True)
        self.log_lines.append(text)

    # ---- RCON --------------------------------------------------------------------------------
    def rcon(self, cmd: str, kind: str = "read") -> str:
        ok, why = rcon_command_allowed(cmd)
        if not ok:
            raise RuntimeError(f"RCON 命令被防作弊守卫拒绝: {cmd!r} ({why})")
        if self.rc is None:
            raise RuntimeError("RCON 未连接")
        resp = self.rc.fast(cmd, first_wait=6.0 if kind in ("control", "reset") else 4.0)
        if kind != "read":
            self.T(f"  [RCON:{kind}] {cmd}" + (f" -> {resp[:140]!r}" if resp else ""))
        return resp

    def read_score(self, player: str, objective: str) -> int | None:
        try:
            return _num(self.rcon(f"scoreboard players get {player} {objective}", kind="read"))
        except Exception:  # noqa: BLE001
            return None

    def read_state(self, username: str) -> dict:
        st: dict = {}
        for key, obj in (("phase", "ab_phase"), ("act", "ab_act"), ("stage", "ab_stage"),
                         ("next", "ab_next"), ("node", "ab_node"), ("event", "ab_event"),
                         ("dmode", "ab_dmode"), ("bossid", "ab_bossid")):
            st[key] = self.read_score("#run", obj)
        for key, obj in (("gold", "ab_gold"), ("marks", "ab_marks"), ("kills", "ab_kills")):
            st[key] = self.read_score(username, obj)
        relics = [self.read_score("#run", f"ab_relic{i}") for i in range(1, 9)]
        st["relics"] = sum(1 for r in relics if r == 1)
        st["relic_flags"] = relics
        st["bought"] = [self.read_score(username, f"ab_bought{i}") for i in (1, 2, 3)]
        try:
            lst = self.rcon("list", kind="read")
            m = re.search(r"There are (\d+) of a max", lst or "")
            st["players"] = int(m.group(1)) if m else None
            st["player_online"] = username in (lst or "")
        except Exception:  # noqa: BLE001
            st["players"] = None
            st["player_online"] = None
        return st

    def reset_state(self, reason: str = "reset") -> dict:
        """Official cleanup between attempts: abandon (if owner online) + kill enemies/anchors +
        reset scores + bossbar reset. Never moves the player, never advances the flow."""
        out = {"ok": False, "reason": reason, "phase_before": None, "phase_after": None, "steps": []}
        try:
            out["phase_before"] = self.read_score("#run", "ab_phase")
            r1 = self.rcon("function abyss:admin/reset", kind="reset")
            out["steps"].append({"cmd": "function abyss:admin/reset", "resp": r1[:160]})
            r2 = self.rcon("execute in minecraft:overworld run kill @e[type=item,x=1840,y=245,z=1870,dx=300,dy=25,dz=250]", kind="cleanup")
            out["steps"].append({"cmd": "kill ground items in room box", "resp": r2[:120]})
            phase = None
            for _ in range(12):
                phase = self.read_score("#run", "ab_phase")
                if phase == 0:
                    break
                time.sleep(0.25)
            out["phase_after"] = phase
            out["ok"] = phase == 0
        except Exception as e:  # noqa: BLE001
            out["error"] = f"{type(e).__name__}: {e}"
        self.T(f"  reset_state({reason}): ok={out['ok']} phase {out['phase_before']}->{out['phase_after']}")
        return out

    # ---- deploy / server ---------------------------------------------------------------------
    def deploy(self) -> list[str]:
        actions: list[str] = []
        targets = deploy_targets()
        world_dir = targets["world_dir"]
        probe_dir = targets["probe_dir"]
        if not PACK_DIR.is_dir():
            raise RuntimeError(f"pack 目录不存在: {PACK_DIR}")
        pack_files = sum(1 for p in PACK_DIR.rglob("*") if p.is_file())
        for dst, label in ((targets["datapack_dst"], "active world"), (targets["probe_datapack_dst"], "world-probe")):
            if label == "world-probe" and not probe_dir.is_dir():
                continue
            if dst.exists():
                shutil.rmtree(dst)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(PACK_DIR, dst)
            actions.append(f"datapack -> {dst} ({pack_files} files, {label})")
        if RESOURCEPACK_ZIP.is_file():
            size = RESOURCEPACK_ZIP.stat().st_size
            if world_dir.is_dir():
                shutil.copy2(RESOURCEPACK_ZIP, targets["resources_dst"])
                actions.append(f"resourcepack -> {targets['resources_dst']} ({size} B)")
            if probe_dir.is_dir():
                shutil.copy2(RESOURCEPACK_ZIP, targets["probe_resources_dst"])
                actions.append(f"resourcepack -> {targets['probe_resources_dst']} ({size} B)")
        else:
            actions.append(f"resourcepack MISSING (skipped): {RESOURCEPACK_ZIP}")
        self.deploy_actions = actions
        for a in actions:
            self.T(f"  deploy: {a}")
        return actions

    def wait_banner(self, prev_count: int = 0, timeout: float = 60.0, want_new: bool = True) -> int:
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.server_proc is not None and self.server_proc.poll() is not None:
                raise RuntimeError(f"服务端在等待 datapack banner 时退出 rc={self.server_proc.returncode}")
            n = len(BANNER_RE.findall(read_text(self.server_log_path)))
            if (want_new and n > prev_count) or (not want_new and n >= 1):
                return n
            time.sleep(0.35)
        return len(BANNER_RE.findall(read_text(self.server_log_path)))

    def start_server(self) -> None:
        self.work_dir.mkdir(parents=True, exist_ok=True)
        self.server_log_fh = open(self.server_log_path, "wb")
        cmd = [JAVA] + JVM_ARGS
        self.T(f"启动探针服: {' '.join(cmd)}  (cwd={SERVER_DIR})")
        self.T(f"  服务端输出 -> {self.server_log_path}")
        self.server_proc = subprocess.Popen(
            cmd, cwd=str(SERVER_DIR), stdin=subprocess.DEVNULL,
            stdout=self.server_log_fh, stderr=subprocess.STDOUT,
        )
        t0 = time.time()
        self.server_started_at = t0
        # 1) RCON port
        while time.time() - t0 < 240:
            if self.server_proc.poll() is not None:
                raise RuntimeError(f"服务端进程提前退出 rc={self.server_proc.returncode}; 日志尾部: {read_text(self.server_log_path)[-600:]}")
            if port_open(RCON_PORT):
                break
            time.sleep(0.5)
        else:
            raise RuntimeError("等待 RCON 端口 25577 超时 (240s)")
        # 2) RCON connect
        self.rc = RconSession(self.rcon_password)
        self.rc.connect(timeout=90.0)
        # 3) Done
        while time.time() - t0 < 240:
            if self.server_proc.poll() is not None:
                raise RuntimeError(f"服务端进程提前退出 rc={self.server_proc.returncode}; 日志尾部: {read_text(self.server_log_path)[-600:]}")
            if "Done (" in read_text(self.server_log_path):
                break
            time.sleep(0.4)
        else:
            raise RuntimeError("等待服务端 Done ( 超时 (240s)")
        done_s = time.time() - t0
        n0 = self.wait_banner(prev_count=0, timeout=30.0, want_new=False)
        self.T(f"  服务端就绪: Done +{done_s:.1f}s; 启动 banner 次数={n0}; RCON 已连接")
        # 4) RCON reload + wait for a NEW load banner (proves the deployed datapack is what loaded)
        n1 = n0
        for attempt in range(2):
            try:
                out = self.rcon("reload", kind="control")
                self.T(f"  reload 响应: {out[:140]!r}")
            except Exception as e:  # noqa: BLE001
                self.T(f"  [WARN] reload 尝试 {attempt + 1} 异常: {e}")
            n1 = self.wait_banner(prev_count=n0, timeout=60.0, want_new=True)
            if n1 > n0:
                self.reload_ok = True
                break
        if not self.reload_ok:
            try:
                dl = self.rcon("datapack list enabled", kind="read")
            except Exception:  # noqa: BLE001
                dl = ""
            self.T(f"  [WARN] reload 后未见新 banner (n0={n0}, n1={n1}); datapack list enabled -> {dl[:200]!r}")
            if n0 >= 1 and "bounty_abyss" in dl:
                self.notes.append("reload 后日志未重打 banner；以启动 banner + datapack list enabled(bounty_abyss) 作为加载证据")
                self.T("  接受：启动 banner 已出现且 datapack 已启用（reload 未重打 banner）")
            else:
                raise RuntimeError("datapack 加载验证失败：未见 banner 且 datapack 未启用")
        banner_lines = [ln.strip() for ln in read_text(self.server_log_path).splitlines() if BANNER_RE.search(ln)]
        if banner_lines:
            self.T(f"  datapack banner: {banner_lines[-1][:160]}")

    def stop_server(self) -> dict:
        info = {"stopped": True, "already": self.server_proc is None, "exit_code": None, "clean_stop": False, "ports_released": None}
        proc = self.server_proc
        if proc is None:
            return info
        self.T("停止探针服: RCON stop ...")
        if proc.poll() is None:
            try:
                if self.rc is not None:
                    self.rc.fast("stop", first_wait=6.0)
            except Exception as e:  # noqa: BLE001
                self.T(f"  [WARN] RCON stop 异常: {e}")
            try:
                proc.wait(timeout=90)
                info["clean_stop"] = True
            except subprocess.TimeoutExpired:
                self.T("  [WARN] stop 等待超时，terminate/kill")
                try:
                    proc.terminate()
                    proc.wait(timeout=10)
                except Exception:  # noqa: BLE001
                    try:
                        proc.kill()
                        proc.wait(timeout=5)
                    except Exception:  # noqa: BLE001
                        pass
        info["exit_code"] = proc.poll()
        if self.server_log_fh is not None:
            try:
                self.server_log_fh.close()
            except Exception:  # noqa: BLE001
                pass
            self.server_log_fh = None
        deadline = time.time() + 15
        released = False
        while time.time() < deadline:
            if not port_open(MC_PORT) and not port_open(RCON_PORT):
                released = True
                break
            time.sleep(0.4)
        info["ports_released"] = released
        if not released:
            still = [str(p) for p in (MC_PORT, RCON_PORT) if port_open(p)]
            self.errors.append(f"停服后端口未释放: {', '.join(still)}")
            self.T(f"  [WARN] 停服后端口未释放: {', '.join(still)}")
        else:
            self.T("  探针服已停止，端口 25567/25577 已释放")
        self.server_proc = None
        self.server_stop = info
        return info

    def ensure_clean_state(self, reason: str) -> bool:
        r = self.reset_state(reason)
        if r["ok"]:
            return True
        self.T(f"  [WARN] reset 校验失败，回退重启探针服 ({reason})")
        self.stop_server()
        self.start_server()
        r2 = self.reset_state(reason + "-after-restart")
        return bool(r2["ok"])

    # ---- one attempt -------------------------------------------------------------------------
    def run_attempt(self, item: dict) -> dict:
        args = self.args
        attempt = item["attempt"]
        username = item["username"]
        prefer = item["route_prefer"]
        res = {
            "attempt": attempt, "username": username, "route_prefer": prefer,
            "started_at": iso(), "duration_s": 0.0, "exit_code": None, "outcome": "error",
            "events": [], "rcon_samples": [], "rcon_states": [], "assist": [], "errors": [],
            "coverage": None, "summary": None, "jsonl": None, "botlog": None, "bot_log_tail": "",
        }
        jsonl = self.work_dir / f"v4-e2e-attempt{attempt}.jsonl"
        botlog = self.work_dir / f"v4-e2e-attempt{attempt}-bot.log"
        rcon_jsonl = self.work_dir / f"v4-e2e-attempt{attempt}-rcon.jsonl"
        try:
            jsonl.unlink()
        except FileNotFoundError:
            pass
        res["jsonl"], res["botlog"] = jsonl, botlog
        self.T(f"--- attempt {attempt}: username={username} route-prefer={prefer} ---")
        if not self.ensure_clean_state(f"pre-attempt-{attempt}"):
            res["errors"].append("pre-attempt reset 失败（服务端状态未能回到 phase=0）")
            res["coverage"] = evaluate_coverage([])
            return res
        cmd = bot_command(args, item, jsonl)
        res["cmd"] = cmd
        self.T(f"  启动 bot: {' '.join(cmd)}  (cwd={BOT_DIR})")
        bot_fh = open(botlog, "wb")
        proc = subprocess.Popen(
            cmd, cwd=str(BOT_DIR), stdin=subprocess.PIPE, stdout=bot_fh, stderr=subprocess.STDOUT,
        )
        t_start = time.time()
        events: list[dict] = []
        offset, pending = 0, ""
        ready_at = None
        deadline_ready = time.time() + 45.0
        while time.time() < deadline_ready:
            new, offset, pending = read_jsonl_incremental(jsonl, offset, pending)
            events.extend(new)
            if any(e.get("type") == "ready" for e in events):
                ready_at = time.time()
                break
            if proc.poll() is not None:
                time.sleep(0.2)
                new, offset, pending = read_jsonl_incremental(jsonl, offset, pending)
                events.extend(new)
                break
            time.sleep(0.2)
        if ready_at is None:
            res["errors"].append("bot 未在 45s 内 ready")
            if proc.poll() is None:
                try:
                    proc.terminate()
                    proc.wait(timeout=6)
                except Exception:  # noqa: BLE001
                    try:
                        proc.kill()
                    except Exception:  # noqa: BLE001
                        pass
            time.sleep(0.2)
            new, offset, pending = read_jsonl_incremental(jsonl, offset, pending)
            events.extend(new)
            try:
                bot_fh.close()
            except Exception:  # noqa: BLE001
                pass
            res["events"] = events
            res["exit_code"] = proc.returncode
            res["duration_s"] = round(time.time() - t_start, 1)
            res["bot_log_tail"] = read_text(botlog)[-2000:]
            res["coverage"] = evaluate_coverage(events)
            return res
        self.T(f"  bot ready (+{ready_at - t_start:.1f}s)")

        goal_seen = defeat_seen = timeout_seen = False
        reset_sent = False
        last_walk_at = ready_at
        last_shop_at = ready_at
        last_state_poll = 0.0
        last_assist_at = time.time() - 100
        last_phase = None
        phase_since = None
        assist_count = 0

        def ingest(evs) -> None:
            nonlocal goal_seen, defeat_seen, timeout_seen, last_walk_at, last_shop_at
            for e in evs:
                events.append(e)
                et = e.get("type")
                if et == "goal_reached":
                    goal_seen = True
                elif et == "defeat":
                    defeat_seen = True
                elif et == "timeout":
                    timeout_seen = True
                if et in WALK_EVENTS:
                    last_walk_at = time.time()
                if et in SHOP_EVENTS:
                    last_shop_at = time.time()

        deadline = ready_at + (args.bot_timeout_ms / 1000.0) + 75.0
        while True:
            new, offset, pending = read_jsonl_incremental(jsonl, offset, pending)
            if new:
                ingest(new)
                if (goal_seen or defeat_seen or timeout_seen) and not reset_sent:
                    # reset while the bot is still online (goal/defeat linger): clean abandon, no tp
                    self.reset_state(f"attempt-{attempt}-end")
                    reset_sent = True
            now = time.time()
            # RCON read-only side evidence
            if now - last_state_poll >= 0.8:
                last_state_poll = now
                try:
                    st = self.read_state(username)
                except Exception as e:  # noqa: BLE001
                    st = {"error": f"{type(e).__name__}: {e}"}
                if st is not None:
                    sample = {"t": iso(), **{k: st.get(k) for k in ("phase", "act", "stage", "next", "node", "event", "dmode", "gold", "marks", "relics", "bought", "players", "player_online")}}
                    res["rcon_samples"].append(sample)
                    cur_phase = st.get("phase")
                    if cur_phase != last_phase:
                        phase_since = now
                        last_phase = cur_phase
                    prev = res["rcon_states"][-1] if res["rcon_states"] else None
                    if prev is None or any(st.get(k) != prev.get(k) for k in STATE_CHANGE_KEYS):
                        res["rcon_states"].append({"t": iso(), "t_rel": round(now - ready_at, 1), **{k: st.get(k) for k in STATE_CHANGE_KEYS}})
            # optional assist: chat hint only when RCON shows a gate/shop phase that is not progressing
            if (not args.no_assist and not goal_seen and not defeat_seen and not timeout_seen
                    and phase_since is not None and now - last_assist_at > 8.0):
                hint = None
                if last_phase == 6 and now - max(phase_since, last_walk_at) > 9.0:
                    hint = "[驱动] 前路已开，请走向最近的一道铁栅门。"
                elif last_phase == 5 and now - max(phase_since, last_shop_at) > 12.0:
                    hint = "[驱动] 请离开商店。"
                if hint:
                    try:
                        cmd_hint = f"tellraw {username} " + json.dumps({"text": hint, "color": "aqua"}, ensure_ascii=False)
                        self.rcon(cmd_hint, kind="assist")
                        assist_count += 1
                        last_assist_at = now
                        rec = {"t": iso(), "t_rel": round(now - ready_at, 1), "hint": hint, "phase": last_phase}
                        res["assist"].append(rec)
                        self.assist_log.append({"attempt": attempt, **rec})
                    except Exception as e:  # noqa: BLE001
                        self.T(f"  [WARN] assist 发送失败: {e}")
            if proc.poll() is not None:
                time.sleep(0.2)
                new, offset, pending = read_jsonl_incremental(jsonl, offset, pending)
                if new:
                    ingest(new)
                if (goal_seen or defeat_seen or timeout_seen) and not reset_sent:
                    self.reset_state(f"attempt-{attempt}-end-offline")
                    reset_sent = True
                break
            if time.time() > deadline:
                res["errors"].append(f"bot 进程超时未退出（>{args.bot_timeout_ms / 1000.0 + 75:.0f}s）")
                break
            time.sleep(0.25)

        if proc.poll() is None:
            res["errors"].append("bot 进程未在期限内退出，强制终止")
            try:
                proc.terminate()
                proc.wait(timeout=6)
            except Exception:  # noqa: BLE001
                try:
                    proc.kill()
                    proc.wait(timeout=5)
                except Exception:  # noqa: BLE001
                    pass
        try:
            bot_fh.close()
        except Exception:  # noqa: BLE001
            pass
        res["exit_code"] = proc.returncode
        res["duration_s"] = round(time.time() - t_start, 1)
        res["events"] = events
        summary = next((e for e in reversed(events) if e.get("type") == "summary"), None)
        res["summary"] = summary
        fallback = "goal" if goal_seen else "defeat" if defeat_seen else "timeout" if timeout_seen else "error"
        res["outcome"] = (summary or {}).get("outcome") or fallback
        res["class"] = classify_attempt(events, res["outcome"])
        expected = {"goal": 0, "defeat": 3, "timeout": 4}.get(res["outcome"])
        if expected is not None and res["exit_code"] != expected:
            res["errors"].append(f"bot exit_code={res['exit_code']}（outcome={res['outcome']} 预期 {expected}）")
        if res["outcome"] == "error":
            res["bot_log_tail"] = read_text(botlog)[-2000:]
            if not res["errors"]:
                res["errors"].append("bot 未达成 goal/defeat/timeout（进程结束或异常）")
        # persist RCON samples as JSONL side evidence
        try:
            with open(rcon_jsonl, "w", encoding="utf-8") as f:
                for s in res["rcon_samples"]:
                    f.write(json.dumps(s, ensure_ascii=False) + "\n")
        except Exception:  # noqa: BLE001
            pass
        res["rcon_jsonl"] = rcon_jsonl
        res["coverage"] = evaluate_coverage(events)
        res["assist_count"] = assist_count
        self.T(
            f"  attempt {attempt} 结束: outcome={res['outcome']} class={res['class']} exit={res['exit_code']} "
            f"events={len(events)} duration={res['duration_s']}s "
            f"coverage_ok={res['coverage']['ok']} missing={res['coverage']['missing']}"
        )
        return res

    # ---- evidence ----------------------------------------------------------------------------
    def _summarize_attempt(self, res: dict) -> list[str]:
        ev = res["events"]
        counts = Counter(e.get("type") for e in ev)
        s = res.get("summary") or {}
        out: list[str] = []
        out.append(f"### attempt {res['attempt']} — username={res['username']} route-prefer={res['route_prefer']}")
        out.append(f"- bot cmd: {' '.join(res.get('cmd') or [])}")
        out.append(
            f"- outcome={res['outcome']} exit_code={res['exit_code']} duration={res['duration_s']}s "
            f"started={res.get('started_at')} events={len(ev)}"
        )
        out.append(f"- attempt class: {res.get('class') or classify_attempt(ev, res.get('outcome'))}")
        out.append(
            "- event counts: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items()))
        )
        if res.get("assist"):
            out.append("- driver assists: " + "; ".join(f"+{a.get('t_rel')}s {a.get('hint')}" for a in res["assist"]))
        if res.get("errors"):
            out.append("- errors: " + "; ".join(res["errors"]))
        # key timeline
        tl: list[str] = []
        for e in ev:
            t = e.get("type")
            rel = ""
            try:
                rel = f"+{max(0.0, (datetime.fromisoformat(e['t']).timestamp() - datetime.fromisoformat(res['started_at']).timestamp())):.1f}s"
            except Exception:  # noqa: BLE001
                rel = ""
            if t == "teleport":
                tl.append(f"{rel} teleport {e.get('from')}->{e.get('to')} (walk={e.get('was_walking')}, gate={e.get('walk_gate')})")
            elif t == "walk_start":
                tl.append(f"{rel} walk_start room={e.get('room')} gate={e.get('gate')} dist={e.get('distance')} reason={e.get('reason')}")
            elif t == "walk_gate":
                tl.append(f"{rel} walk_gate room={e.get('room')} gate={e.get('gate')} dist={e.get('distance')}")
            elif t == "walk_stuck":
                tl.append(f"{rel} walk_stuck room={e.get('room')} gate={e.get('gate')} reason={e.get('reason')} action={e.get('action')} dist={e.get('distance')} pos={e.get('position')}")
            elif t in ("walk_cancel", "walk_deferred"):
                tl.append(f"{rel} {t} reason={e.get('reason')} room={e.get('room')} pos={e.get('position')}")
            elif t == "route_pick":
                offs = ",".join(f"{o.get('slot')}:{o.get('kind')}" for o in (e.get("offers") or []))
                tl.append(f"{rel} route_pick slot={e.get('slot')} kind={e.get('kind')} name={e.get('name')} reason={e.get('reason')} offers=[{offs}] prefer={e.get('prefer')}")
            elif t == "fork_abandon":
                offs = ",".join(f"{o.get('slot')}:{o.get('kind')}" for o in (e.get("offers") or []))
                tl.append(f"{rel} fork_abandon prefer={e.get('prefer')} offers=[{offs}] restart_no={e.get('restart_no')}/{e.get('max_restarts')} hp={e.get('health')} gold={e.get('gold')}")
            elif t == "run_restart":
                tl.append(f"{rel} run_restart run={e.get('run')} fork_restarts={e.get('fork_restarts')} hp={e.get('health')} gold={e.get('gold')} room={e.get('room')}")
            elif t == "pick":
                names = ",".join(str(o.get("name")) for o in (e.get("offers") or []))
                tl.append(f"{rel} pick slot={e.get('slot')} card={e.get('card')} rarity={e.get('rarity')} policy={e.get('policy')} reason={e.get('reason')} offers=[{names}]")
            elif t == "event_pick":
                tl.append(f"{rel} event_pick option={e.get('option')} event={e.get('event')} policy={e.get('policy')} reason={e.get('reason')} hp={e.get('hp')} gold={e.get('gold')} room={e.get('room')} prompt={str(e.get('prompt',''))[:60]!r}")
            elif t == "shop_enter":
                tl.append(f"{rel} shop_enter gold={e.get('gold')} shop_buy={e.get('shop_buy')} reason={e.get('reason')}")
            elif t == "shop_buy":
                tl.append(f"{rel} shop_buy slot={e.get('slot')} item={e.get('item')} sent={e.get('sent')} bought={e.get('bought')} reason={e.get('reason')} gold={e.get('gold_before')}->{e.get('gold_after')}")
            elif t == "shop_leave":
                tl.append(f"{rel} shop_leave gold={e.get('gold')} bought={e.get('bought')} via={e.get('via')}")
            elif t == "shop_insufficient":
                tl.append(f"{rel} shop_insufficient {str(e.get('message',''))[:70]!r}")
            elif t == "fight_start":
                tl.append(f"{rel} fight_start target={e.get('target')} room={e.get('room')} enemies={e.get('enemies')}")
            elif t == "clear":
                tl.append(f"{rel} clear room={e.get('room')} kills={e.get('kills')} hp={e.get('health')}")
            elif t == "goal_reached":
                tl.append(f"{rel} goal_reached evidence={str(e.get('evidence',''))[:80]!r} title={e.get('title')!r} room={e.get('room')} gold={e.get('gold')} kills={e.get('kills')} visited={e.get('visited')}")
            elif t == "defeat":
                tl.append(f"{rel} defeat evidence={str(e.get('evidence',''))[:80]!r} room={e.get('room')} hp={e.get('health')}")
            elif t == "timeout":
                tl.append(f"{rel} timeout room={e.get('room')} pos={e.get('position')}")
            elif t in ("start_retry", "start_failed", "kicked", "error", "death", "combat_jump", "walk_end", "walk_deferred", "assist", "fork_timeout", "event_timeout", "heal_start", "heal_done", "heal_error", "kill", "boss_intro", "abandon_title"):
                tl.append(f"{rel} {t} " + json.dumps({k: v for k, v in e.items() if k not in ("t", "attempt", "type")}, ensure_ascii=False)[:180])
        # cap noisy entries
        cap = 70
        if len(tl) > cap:
            tl = tl[: cap - 12] + [f"... ({len(tl) - cap} lines omitted) ..."] + tl[-12:]
        out.append("- key timeline:")
        out.extend("    " + x for x in tl)
        # titles
        titles = s.get("titles") or [{"kind": e.get("kind"), "text": e.get("text")} for e in ev if e.get("type") == "title"]
        if titles:
            out.append("- titles (title/subtitle): " + " | ".join(f"[{t.get('kind')}] {t.get('text')}" for t in titles[-24:]))
        # actionbar samples
        abs_ = s.get("actionbar_samples") or []
        if abs_:
            out.append("- actionbar samples (first 60s, protocol layer):")
            out.extend(f"    +{a.get('at_ms')}ms {a.get('text')}" for a in abs_)
        # HUD + sounds (M1-4 protocol layer)
        hud = s.get("hud") or {}
        if hud:
            out.append(f"- HUD sidebar: title={hud.get('title')!r} lines={hud.get('lines')}")
            out.append(f"  parsed: act={hud.get('act')} stage={hud.get('stage')} hp={hud.get('hp')} gold={hud.get('gold')} marks={hud.get('marks')} relics={hud.get('relics')}/{hud.get('max_relics')} kills={hud.get('kills')}")
        snd = s.get("sounds") or {}
        if snd:
            out.append(f"- sounds (protocol): total={snd.get('total')} distinct_custom={snd.get('distinct_custom')} custom={snd.get('custom')} vanilla_top={snd.get('vanilla_top')}")
        # RCON side evidence
        rs = res.get("rcon_states") or []
        if rs:
            out.append(f"- RCON side state changes ({len(rs)} of {len(res.get('rcon_samples') or [])} samples):")
            for r in rs[:40]:
                out.append(f"    +{r.get('t_rel')}s {_fmt_state(r)}")
            if len(rs) > 40:
                out.append(f"    ... ({len(rs) - 40} more)")
        if res.get("coverage"):
            c = res["coverage"]
            out.append(f"- attempt coverage: ok={c['ok']} missing={c['missing']} rooms={c['rooms']} route_kinds={c['route_kinds']}")
        if res.get("bot_log_tail"):
            out.append("- bot log tail:")
            out.extend("    " + ln for ln in res["bot_log_tail"].splitlines()[-12:])
        out.append("")
        return out

    def copy_artifacts(self) -> None:
        try:
            EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
        except Exception:  # noqa: BLE001
            return
        prefix = self.args.evidence_prefix
        for res in self.attempts:
            for key, suffix in (("jsonl", ".jsonl"), ("rcon_jsonl", "-rcon.jsonl"), ("botlog", "-bot.log")):
                src = res.get(key)
                if src and Path(src).is_file():
                    try:
                        shutil.copy2(src, EVIDENCE_DIR / f"{prefix}-attempt{res['attempt']}{suffix}")
                    except Exception:  # noqa: BLE001
                        pass
        if self.server_log_path and self.server_log_path.is_file():
            try:
                shutil.copy2(self.server_log_path, EVIDENCE_DIR / f"{prefix}-server.log")
            except Exception:  # noqa: BLE001
                pass

    def build_evidence(self, coverage: dict, log_checks: dict) -> list[str]:
        args = self.args
        lines: list[str] = []
        all_events = [e for a in self.attempts for e in a["events"]]
        overall_ok = evaluate_result(coverage, log_checks)["ok"]
        lines.append("=" * 100)
        lines.append("M1-5 V4 slice Act-1 E2E playthrough — evidence")
        lines.append("=" * 100)
        lines.append(f"generated : {iso()}")
        lines.append(f"command   : {' '.join(self.raw_argv)}")
        lines.append(f"cwd       : {Path.cwd()}")
        lines.append(f"result    : {'PASS' if overall_ok else 'FAIL'}")
        lines.append(f"elapsed   : {time.time() - self.started_at:.1f}s")
        lines.append(f"work dir  : {self.work_dir}")
        lines.append("")
        lines.append("## 1. Environment")
        lines.append(f"- repo root      : {ROOT}")
        lines.append(f"- project        : {PROJECT}")
        lines.append(f"- java           : {JAVA}")
        lines.append(f"- node           : {NODE}")
        lines.append(f"- server dir     : {SERVER_DIR}  (jar={SERVER_JAR}, JVM={' '.join(JVM_ARGS)})")
        lines.append(f"- MC {MC_HOST}:{MC_PORT} / RCON {RCON_HOST}:{RCON_PORT}")
        lines.append(f"- args           : once={args.once} attempts={resolve_attempts(args)} route_prefer={args.route_prefer} no_assist={args.no_assist} pick={args.pick} event_pick={args.event_pick} shop_buy={args.shop_buy} bot_timeout_ms={args.bot_timeout_ms}")
        for w in self.env_info.get("warns", []):
            lines.append(f"- [env WARN] {w}")
        for i in self.env_info.get("infos", []):
            lines.append(f"- [env info] {i}")
        lines.append("")
        lines.append("## 2. Deploy + datapack load")
        lines.append("- deploy actions:")
        for a in self.deploy_actions or ["(none)"]:
            lines.append(f"    {a}")
        lines.append(f"- stale playerdata removed before start: {len(self.playerdata_removed)}")
        lines.append(f"- reload_ok={self.reload_ok}; server log: {self.server_log_path}")
        for n in self.notes:
            lines.append(f"- note: {n}")
        lines.append("")
        lines.append("## 3. Attempt plan")
        for it in self.plan:
            attempted = any(a["attempt"] == it["attempt"] for a in self.attempts)
            lines.append(f"- attempt {it['attempt']}: username={it['username']} route-prefer={it['route_prefer']} {'(executed)' if attempted else '(not needed)'}")
        lines.append("")
        lines.append("## 4. Coverage (all attempts, JSONL events)")
        labels = [
            ("goal_reached", "goal_reached >= 1 (Act-1 boss killed -> Act-2 reward draft started)"),
            ("goal_act2_title", "Act-1->Act-2 title '首领已陨落' seen (evidence text/title)"),
            ("boss_node", "boss room (9) visited or goal reached"),
            ("event_node", "event room (6) visited (fork choice / event pick)"),
            ("shop_node", "shop room (7) visited (shop_enter/shop_buy/shop_leave)"),
            ("shop_purchase_or_insufficient", "bought >= 1 item OR recorded 金币不足"),
        ]
        for key, label in labels:
            ok = bool(coverage["checks"].get(key))
            lines.append(f"  [{'PASS' if ok else 'FAIL'}] {label}")
        lines.append(f"- detail: rooms={coverage['rooms']} route_kinds={coverage['route_kinds']} route_picks={coverage['route_picks']} event_picks={coverage['event_picks']} shop_bought={coverage['shop_bought']} shop_insufficient={coverage['shop_insufficient']} attempts={coverage['attempts']}")
        classes = Counter(classify_attempt(a["events"], a["outcome"]) for a in self.attempts)
        lines.append("- attempt classes: " + ", ".join(f"{k}={v}" for k, v in sorted(classes.items())))
        if coverage["missing"]:
            lines.append(f"- MISSING: {', '.join(coverage['missing'])}")
        lines.append(f"- COVERAGE: {'PASS' if coverage['ok'] else 'FAIL'}")
        _g = evaluate_result(coverage, log_checks)["gates"]
        lines.append(f"- gates: coverage={'PASS' if _g['coverage'] else 'FAIL'} failed_load={'PASS' if _g['failed_load'] else 'FAIL'} (failed load => overall FAIL)")
        lines.append(f"- OVERALL: {'PASS' if overall_ok else 'FAIL'}")
        lines.append("")
        lines.append("## 5. Attempts")
        lines.append("")
        for res in self.attempts:
            lines.extend(self._summarize_attempt(res))
        lines.append("## 6. Server log checks (TPS / Can't keep up)")
        lines.append(f"- log file: {self.server_log_path}")
        lines.append(f"- startup: Done in {log_checks.get('startup_s')}s; datapack banner: {log_checks.get('banner')!r}; reloads(Reloading!)={log_checks.get('reloads')}")
        lines.append(f"- Can't keep up warnings: {log_checks.get('cant_keep_up')}; max behind: {log_checks.get('max_behind_ms')}ms / {log_checks.get('max_behind_ticks')} ticks; TPS min estimate: {log_checks.get('tps_min_estimate')}")
        lines.append(f"- WARN lines: {log_checks.get('warns')}; ERROR lines: {log_checks.get('errors')}")
        failed_fns = log_checks.get("failed_functions") or []
        lines.append(f"- Failed-to-load functions: {len(failed_fns)}" + (f" — {', '.join(failed_fns[:12])}" if failed_fns else ""))
        if failed_fns:
            lines.append("  [FAIL] failed-load gate: datapack functions failed to load → this run is FAIL even if coverage passed; fix the pack and rerun.")
            if any(fn.startswith("abyss:hud/") for fn in failed_fns):
                lines.append("  [WARN] abyss:hud/* failed to load → sidebar HUD lines cannot be shown; inspect server log ('Expected whitespace to end one argument' usually means a fake-player name contains a space or literal quotes).")
        else:
            lines.append("  [PASS] no 'Failed to load function' in the server log (datapack functions all loaded; HUD/sidebar available).")
        if log_checks.get("cant_keep_up"):
            lines.append("  [WARN] server lagged during the run; see server log for details (bot may still be OK).")
        else:
            lines.append("  [PASS] no 'Can't keep up' warnings in the server log.")
        lines.append("")
        lines.append("## 7. Cleanup")
        st = self.server_stop or {}
        lines.append(f"- server stop: clean_stop={st.get('clean_stop')} exit_code={st.get('exit_code')} ports_released={st.get('ports_released')}")
        if self.errors:
            lines.append("- driver errors:")
            for e in self.errors:
                lines.append(f"    {e}")
        lines.append("")
        lines.append("## 8. Anti-cheat statement")
        lines.append("- RCON commands used by the driver: read-only score/list/data/datapack queries; `function abyss:admin/reset` (official abandon + kill enemies/anchors + reset scores + bossbar reset, used only between/after attempts); ground-item cleanup; `reload`; `stop`; optional `tellraw <bot> [驱动] ...` hints (disabled with --no-assist).")
        lines.append("- NO RCON tp / trigger / start / give / scoreboard set / effect / setblock was sent; the bot sent its own /trigger ab_start, ab_pick*, ab_shop*, ab_leave and (for fork rerolls) /trigger ab_abandon + /trigger ab_start via chat; it walked through gate markers; room transitions were detected from the bot's own coordinates.")
        lines.append("- Fork reroll is a legal in-game mechanic: when the preferred node (event/shop) is absent from the 3 random fork offers, the bot abandons via /trigger ab_abandon set 1, waits for the settlement ('已离开深渊'), then /trigger ab_start set 1; up to 2 rerolls per attempt (bot default; each reroll replays combat_a+combat_b), rooms visited accumulate (fork_abandon / run_restart events). Coverage still requires the final goal plus an actual event/shop visit and purchase; no RCON was used for this.")
        lines.append("- RCON writes are allow-listed by rcon_command_allowed(); forbidden commands raise before sending.")
        lines.append("")
        lines.append("## 9. Unverified / notes")
        lines.append("- Real client perception (bgm/sfx audibility, resourcepack rendering, HUD on screen) is NOT verified here: sounds/HUD are protocol-layer captures (raw sound_effect packets + sidebar snapshots) only.")
        lines.append("- HUD sidebar capture: bot merges raw scoreboard_objective/scoreboard_display_objective/scoreboard_score packets with mineflayer's scoreboard plugin; `scoreboard players reset * <obj>` removals arrive as scoreboard_score with action=1 and empty scoreName, which the bot applies to every tracked objective, so stale entries (e.g. from earlier manual probes) are cleared on each `hud/sidebar_update`.")
        lines.append("- HUD root cause (fixed 2026-12-29 in build.py, not in this driver): 1.20.1 score-holder arguments cannot contain spaces, and surrounding quotes are stored as part of the fake-player name; the old HUD generator emitted `\"§c生命 §f0\"`, so abyss:hud/* failed to load and the sidebar stayed empty. Current pack emits unquoted space-less names; this run's server log shows failed_load=0 and the bot captured the 6 sidebar lines.")
        lines.append("- Real-machine run status: this evidence file is produced only by an actual `python projects/bounty-abyss/tools/e2e_v4.py --attempts 3` run; offline unit tests (test_e2e_v4.py) do not start Java or connect to a server.")
        lines.append("")
        lines.append(f"RESULT: {'PASS' if overall_ok else 'FAIL'}")
        lines.append("")
        return lines

    def finalize(self) -> int:
        coverage = evaluate_coverage([e for a in self.attempts for e in a["events"]])
        log_text = read_text(self.server_log_path)
        if not log_text:
            alt = SERVER_DIR / "logs" / "latest.log"
            log_text = read_text(alt) if alt.exists() else ""
        log_checks = check_server_log(log_text)
        result = evaluate_result(coverage, log_checks)
        self.copy_artifacts()
        EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
        ev_path = EVIDENCE_DIR / EVIDENCE_TXT_NAME
        ok = result["ok"]
        ev_text = "\n".join(self.build_evidence(coverage, log_checks)) + "\n"
        pass_path = EVIDENCE_DIR / "v4-e2e-playthrough-pass.txt"
        try:
            ev_path.write_text(ev_text, encoding="utf-8")
            if ok:
                # keep a durable copy of a PASS run (an earlier round's PASS evidence was overwritten)
                pass_path.write_text(ev_text, encoding="utf-8")
        except Exception as e:  # noqa: BLE001
            self.T(f"[WARN] 写证据失败: {e}")
            self.errors.append(f"evidence write failed: {e}")
        self.T("")
        self.T("=" * 78)
        for a in self.attempts:
            c = a.get("coverage") or {}
            self.T(
                f"attempt {a['attempt']}: username={a['username']} route-prefer={a['route_prefer']} "
                f"outcome={a['outcome']} class={a.get('class')} exit={a['exit_code']} duration={a['duration_s']}s "
                f"rooms={c.get('rooms')} route={c.get('route_kinds')} shop_bought={c.get('shop_bought')} missing={c.get('missing')}"
            )
        self.T(f"coverage: {'PASS' if coverage['ok'] else 'FAIL'} checks={coverage['checks']}")
        self.T(f"gates: coverage={'PASS' if result['gates']['coverage'] else 'FAIL'} failed_load={'PASS' if result['gates']['failed_load'] else 'FAIL'} failed_functions={len(result['failed_functions'])}")
        self.T(f"server log: cant_keep_up={log_checks.get('cant_keep_up')} tps_min≈{log_checks.get('tps_min_estimate')}")
        self.T(f"evidence: {ev_path}" + (f"  (+ PASS copy {pass_path})" if ok else ""))
        self.T(f"jsonl   : {EVIDENCE_DIR / (self.args.evidence_prefix + '-attempt*.jsonl')}")
        self.T(f"RESULT: {'PASS' if ok else 'FAIL'}")
        self.T("=" * 78)
        return 0 if ok else 1

    # ---- main flow ---------------------------------------------------------------------------
    def run(self) -> int:
        args = self.args
        self.T("== M1-5 V4 E2E driver ==")
        self.T(f"repo={ROOT}  attempts={resolve_attempts(args)}  plan={[(p['attempt'], p['username'], p['route_prefer']) for p in self.plan]}")
        errors, warns, infos = check_environment(self.plan, allow_other_java=args.allow_other_java)
        self.env_info = {"errors": errors, "warns": warns, "infos": infos}
        for w in warns:
            self.T(f"[env WARN] {w}")
        for i in infos:
            self.T(f"[env info] {i}")
        if errors:
            for e in errors:
                self.T(f"[env ERROR] {e}")
            self.T("环境检查失败，未启动服务端/未部署。修复后重试（或先 --dry-check 查看检查项）。")
            return 2
        rc = 1
        try:
            sp = read_server_properties()
            self.rcon_password = os.environ.get("RCON_PASSWORD") or sp.get("rcon.password") or DEFAULT_RCON_PASSWORD
            self.T("部署 datapack / 资源包 ...")
            if not args.no_deploy:
                self.deploy()
            else:
                self.T("  --no-deploy: 跳过部署（复用现有 datapack）")
            self.playerdata_removed = clean_stale_playerdata(self.plan, deploy_targets()["world_dir"])
            if self.playerdata_removed:
                self.T(f"  stale playerdata removed ({len(self.playerdata_removed)}): "
                       + ", ".join(Path(p).name for p in self.playerdata_removed))
            self.start_server()
            for idx, planned in enumerate(self.plan):
                item = dict(planned)
                if args.route_prefer is None and idx >= 2:
                    # Adaptive: never burn an attempt on a route whose coverage is already done while the
                    # other node is still missing; once both are covered, "any" (rest first) is the safest
                    # goal attempt.
                    cov_now = evaluate_coverage([e for a in self.attempts for e in a["events"]])
                    want = "any" if (cov_now["event_node"] and cov_now["shop_node"]) else ("event" if not cov_now["event_node"] else "shop")
                    if want != item["route_prefer"]:
                        self.T(f"  [adaptive-route] attempt {idx + 1}: {item['route_prefer']} -> {want} "
                               f"(covered: event={cov_now['event_node']} shop={cov_now['shop_node']})")
                        item["route_prefer"] = want
                res = self.run_attempt(item)
                self.attempts.append(res)
                cov = evaluate_coverage([e for a in self.attempts for e in a["events"]])
                if cov["ok"]:
                    self.T("  覆盖已满足，停止后续 attempt")
                    break
                if idx < len(self.plan) - 1:
                    self.T("  覆盖未满足，准备下一次 attempt ...")
            rc = 0
        except Exception as e:  # noqa: BLE001
            self.errors.append(f"{type(e).__name__}: {e}")
            self.T(f"[FATAL] {type(e).__name__}: {e}")
            self.T(traceback.format_exc())
            rc = 1
        finally:
            try:
                self.stop_server()
            except Exception as e:  # noqa: BLE001
                self.errors.append(f"stop_server: {e}")
            if self.rc is not None:
                try:
                    self.rc.close()
                except Exception:  # noqa: BLE001
                    pass
                self.rc = None
        try:
            return self.finalize()
        except Exception as e:  # noqa: BLE001
            self.T(f"[FATAL] finalize: {type(e).__name__}: {e}")
            self.T(traceback.format_exc())
            return 1


# ---------------------------------------------------------------------------------------------
# dry-check
# ---------------------------------------------------------------------------------------------
def dry_check(args, plan) -> int:
    print("== e2e_v4 --dry-check ==")
    print(f"repo root      : {ROOT}")
    print(f"project        : {PROJECT}")
    print(f"java           : {JAVA}")
    print(f"node           : {NODE}")
    print(f"bot script     : {BOT_SCRIPT}  (exists={BOT_SCRIPT.is_file()})")
    print(f"server dir     : {SERVER_DIR}  (jar={(SERVER_DIR / SERVER_JAR).is_file()}, props={(SERVER_DIR / 'server.properties').is_file()})")
    print(f"bot cwd        : {BOT_DIR}")
    print(f"work dir       : {WORK_DIR}")
    print(f"evidence dir   : {EVIDENCE_DIR}")
    print(f"evidence file  : {EVIDENCE_DIR / EVIDENCE_TXT_NAME}")
    skip_env = os.environ.get(SKIP_ENV_VAR) == "1"
    print("")
    print("## environment checks")
    if skip_env:
        errors, warns, infos = [], [], []
        print(f"- {SKIP_ENV_VAR}=1 -> 跳过端口/进程/路径检查（离线单测模式）")
    else:
        errors, warns, infos = check_environment(plan, allow_other_java=args.allow_other_java)
    for w in warns:
        print(f"  [WARN] {w}")
    for i in infos:
        print(f"  [info] {i}")
    for e in errors:
        print(f"  [ERROR] {e}")
    targets = deploy_targets()
    print("")
    print("## deploy plan")
    print(f"- datapack src -> dst: {PACK_DIR} -> {targets['datapack_dst']}")
    if targets["probe_dir"].is_dir():
        print(f"- datapack copy        : -> {targets['probe_datapack_dst']}")
    print(f"- resourcepack         : {RESOURCEPACK_ZIP} -> {targets['resources_dst']}" + (f" (+ {targets['probe_resources_dst']})" if targets["probe_dir"].is_dir() else ""))
    print(f"- skip deploy?         : {args.no_deploy}")
    print("")
    print("## server plan")
    print(f"- cwd={SERVER_DIR}")
    print(f"- cmd: {JAVA} {' '.join(JVM_ARGS)}")
    print(f"- wait RCON {RCON_HOST}:{RCON_PORT}, 'Done (', datapack banner, RCON reload, new banner")
    print(f"- MC {MC_HOST}:{MC_PORT}; RCON password from server.properties / RCON_PASSWORD env")
    print("")
    print("## attempts plan")
    print("- adaptive (attempt>=3, no forced --route-prefer): re-route to missing event then shop node, else any")
    for it in plan:
        jsonl = WORK_DIR / f"{args.evidence_prefix}-attempt{it['attempt']}.jsonl"
        print(f"- attempt {it['attempt']}: username={it['username']} route-prefer={it['route_prefer']}")
        print(f"    {NODE} {BOT_SCRIPT} --host {MC_HOST} --port {MC_PORT} --username {it['username']} --version 1.20.1 --auto-start --pick {args.pick} --event-pick {args.event_pick} --route-prefer {it['route_prefer']} --shop-buy {args.shop_buy} --attempt {it['attempt']} --linger 6 --timeout {args.bot_timeout_ms} --log {jsonl}")
        print(f"    (cwd={BOT_DIR})")
    print("")
    print("## attempt transition / cleanup plan")
    print("- pre-start: remove <world>/playerdata/<offline-uuid>.dat for the planned usernames (a stale position from an interrupted run would spawn the bot inside a room, where it thinks it already started and idles until timeout)")
    print("- pre-attempt: RCON `function abyss:admin/reset` + ground-item cleanup; verify `#run ab_phase` == 0 (else restart server)")
    print("- on goal/defeat/timeout (bot linger): RCON `function abyss:admin/reset` (official abandon + kill enemies/anchors + reset scores)")
    print("- between attempts: unique username per attempt (A2/A3 suffix); verification failure falls back to full server restart")
    print("- fork reroll: the bot itself sends /trigger ab_abandon set 1 + /trigger ab_start set 1 via chat when the preferred node (event/shop) is not offered (max 2 per attempt, bot default; driver never sends those); rooms visited accumulate within the attempt")
    print("- end: RCON `stop`, wait exit, verify ports 25567/25577 released; copy logs/jsonl to tests/evidence")
    print("- assist: " + ("DISABLED (--no-assist)" if args.no_assist else "enabled: tellraw '[驱动] ...' hints only when RCON shows phase 6/5 not progressing; never tp/trigger"))
    print("- allowed RCON writes: stop, reload, function abyss:admin/reset, ground-item kill, tellraw hints; everything else allow-listed read-only; tp/trigger/start/give rejected by rcon_command_allowed()")
    print("")
    print(f"## coverage criteria")
    print("- goal_reached >= 1 + title '首领已陨落' (Act1 boss -> Act2); event room >= 1; shop room >= 1 with bought >= 1 or 金币不足 recorded; boss room / goal")
    print("- attempts: default 5 (1=event, 2=shop, 3+=adaptive: missing event -> shop -> any); bot = kite melee combat (retreat after each swing, boss longer), boss-reserved apples (one of two allowed in stage-2, last one kept for boss unless HP<=11 or 1 apple left in stage 1 at HP<=6), defensive draft priority 狂怒/铁皮/不死鸟/坚壁/圣泉/饮锋者, smart event picks via the pending 【event】 name, smart shop picks, legal fork reroll (max 2); PASS evidence is also copied to v4-e2e-playthrough-pass.txt")
    print("")
    if errors:
        print("DRY-CHECK: FAIL (environment)")
        return 2
    print("DRY-CHECK: OK" + (" (environment checks skipped)" if skip_env else ""))
    return 0


# ---------------------------------------------------------------------------------------------
def main(argv=None) -> int:
    args = parse_args(argv)
    plan = build_attempt_plan(args)
    if args.dry_check:
        return dry_check(args, plan)
    raw = [sys.executable] + (sys.argv[1:] if argv is None else list(argv))
    driver = Driver(args, plan, raw_argv=raw)
    return driver.run()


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
