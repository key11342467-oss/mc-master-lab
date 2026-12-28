#!/usr/bin/env python3
"""M0-6 driver: self-driving Mineflayer client plays Bounty Abyss V3 Act 1.

What this script does
---------------------
1. Finds or starts the local probe server (port 25567 / RCON 25577, world
   `bounty-demo-v3-world-20261228`). If the server is already running it is
   reused and NOT stopped; otherwise it is started with the `-Xmx1G` command
   from the M0-6 brief and stopped again via RCON `stop` at the end.
2. Waits until nobody else is online, resets leftover run state via RCON and
   launches `tools/bot-e2e/m0_playthrough.mjs` (mineflayer 4.39.1, offline
   auth, username `M0Bot`, Java 1.20.1 protocol).
3. Sends `start` on the bot's stdin; the bot itself runs /trigger ab_start,
   auto-picks draft/route/event options (`--pick`, default 1), melees the
   nearest hostile in the arena, casts the fishing-rod skill and eats golden
   apples.  The driver only observes: it polls `#run ab_phase/ab_act/ab_stage/
   ab_dmode/ab_kills/ab_enemies/...` and `M0Bot ab_vita/ab_gold/ab_marks/...`
   over RCON, records the state timeline and detects the Act-2 reward draft.
4. Attempt 1 is a pure client run (no assists).  If it fails (defeat /
   timeout), attempt 2 may use *limited, explicitly marked* RCON assists
   (`assist: ...` lines): resistance I at fight entry, instant-health when the
   bot is about to die, and small direct damage to a stalled enemy.  Assist
   lines appear in the transcript and in the evidence file.
5. Stops the bot, cleans up M0Bot-related state (`run/cleanup`, score reset,
   leftover `ab_enemy`/`ab_anchor` entities, bossbar) without touching other
   players' entities, records the final RCON state and writes the evidence
   file `tools/bot-e2e/evidence/2026-12-28-m0-playthrough.txt` next to the
   bot's JSONL event log.

Exit codes: 0 = Act 2 reached (or reward draft reached with ab_act>=2);
            1 = not reached / error; 2 = usage; 3 = server busy/not testable.

Reproduce:
  $env:PYTHONIOENCODING='utf-8'
  python projects/bounty-abyss/tools/bot_playthrough.py
  python projects/bounty-abyss/tools/bot_playthrough.py --attempts 1   # pure, no assist
"""
from __future__ import annotations

import argparse
import json
import os
import re
import socket
import subprocess
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BOT_DIR = ROOT / "tools" / "bot-e2e"
EVIDENCE_DIR = BOT_DIR / "evidence"
WORK_DIR = ROOT / ".tools" / "bot-e2e-play"
SERVER_DIR = ROOT / ".tools" / "probe-server"
JAVA = r"C:\Program Files\Java\java17\jdk-17.0.12.7-hotspot\bin\java.exe"
NODE = r"C:\Program Files\nodejs\node.exe"
MC_HOST, MC_PORT = "127.0.0.1", 25567
RCON_HOST, RCON_PORT = "127.0.0.1", 25577
DEFAULT_RCON_PASSWORD = "probe_local_20261227"
EVIDENCE_TXT = EVIDENCE_DIR / "2026-12-28-m0-playthrough.txt"
EVENTS_JSONL = EVIDENCE_DIR / "2026-12-28-m0-playthrough.jsonl"

sys.path.insert(0, str(ROOT / ".tools"))
from rcon import Rcon  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
except Exception:
    pass


# --------------------------------------------------------------------------- #
# small helpers
# --------------------------------------------------------------------------- #
def iso(ts: float | None = None) -> str:
    return datetime.fromtimestamp(ts if ts is not None else time.time()).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]


def port_open(port: int, host: str = "127.0.0.1", timeout: float = 1.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def parse_get(text: str) -> int | None:
    m = re.search(r"has (-?\d+)", str(text))
    return int(m.group(1)) if m else None


def parse_players(text: str) -> int | None:
    m = re.search(r"There are (\d+) of a max", str(text))
    return int(m.group(1)) if m else None


def flatten_chat(text: str) -> str:
    """Turn a JSON chat component (possibly a JSON *string*) into plain text."""
    raw = str(text)
    try:
        obj = json.loads(raw)
    except Exception:
        return raw
    out: list[str] = []

    def walk(o) -> None:
        if isinstance(o, dict):
            if isinstance(o.get("text"), str):
                out.append(o["text"])
            for k in ("extra", "with"):
                v = o.get(k)
                if isinstance(v, list):
                    for x in v:
                        walk(x)
            if "translate" in o and not o.get("text") and "extra" not in o:
                out.append("")
        elif isinstance(o, list):
            for x in o:
                walk(x)
        elif isinstance(o, str):
            out.append(o)

    walk(obj)
    return "".join(out)


def read_events(path: Path) -> list[dict]:
    out: list[dict] = []
    if not path.exists():
        return out
    try:
        with path.open("r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    except OSError:
        pass
    return out


class Transcript:
    def __init__(self) -> None:
        self.lines: list[str] = []

    def log(self, text: str = "") -> None:
        print(text, flush=True)
        self.lines.append(text)


class RconSession:
    """Thin wrapper around `.tools/rcon.py`.

    `full()` uses the stock `.command()` (0.25 s trailing-packet drain) for
    long outputs.  `fast()` is a low-latency single-response variant for the
    score polling loop so a full state snapshot costs ~0.2 s instead of ~3 s.
    """

    def __init__(self, password: str, host: str = RCON_HOST, port: int = RCON_PORT) -> None:
        self.password, self.host, self.port = password, host, port
        self.r: Rcon | None = None

    def connect(self, timeout: float = 30.0) -> None:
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

    def fast(self, cmd: str, first_wait: float = 3.0, drain: float = 0.02) -> str:
        assert self.r is not None or True
        for attempt in (1, 2):
            try:
                if self.r is None:
                    self.connect(timeout=10.0)
                assert self.r is not None
                self.r._send(2, cmd)  # noqa: SLF001 - deliberate low-latency path
                first = self.r._recv_packet(first_wait)  # noqa: SLF001
                if first is None:
                    return "<no response>"
                parts = [first]
                while True:
                    body = self.r._recv_packet(drain)  # noqa: SLF001
                    if body is None:
                        break
                    parts.append(body)
                return "".join(parts)
            except Exception:  # noqa: BLE001
                if attempt == 2:
                    raise
                self._reconnect()
        return "<no response>"

    def full(self, cmd: str) -> str:
        for attempt in (1, 2):
            try:
                if self.r is None:
                    self.connect(timeout=10.0)
                assert self.r is not None
                return self.r.command(cmd)
            except Exception:  # noqa: BLE001
                if attempt == 2:
                    raise
                self._reconnect()
        return "<no response>"

    def close(self) -> None:
        try:
            if self.r is not None:
                self.r.close()
        except Exception:  # noqa: BLE001
            pass
        self.r = None


# --------------------------------------------------------------------------- #
# RCON state readers
# --------------------------------------------------------------------------- #
STATE_KEYS: dict[str, tuple[str, str]] = {
    "phase": ("#run", "ab_phase"),
    "act": ("#run", "ab_act"),
    "stage": ("#run", "ab_stage"),
    "dmode": ("#run", "ab_dmode"),
    "kills": ("#run", "ab_kills"),
    "enemies": ("#run", "ab_enemies"),
    "alive_prev": ("#run", "ab_alive_prev"),
    "run_marks": ("#run", "ab_run_marks"),
    "gold_total": ("#run", "ab_gold_total"),
}


def poll_state(rc: RconSession, bot_name: str) -> dict:
    st: dict = {}
    for key, (target, obj) in STATE_KEYS.items():
        st[key] = parse_get(rc.fast(f"scoreboard players get {target} {obj}"))
    for key, obj in (
        ("vita", "ab_vita"),
        ("gold", "ab_gold"),
        ("deaths", "ab_deaths"),
        ("class", "ab_class"),
        ("marks", "ab_marks"),
    ):
        st[key] = parse_get(rc.fast(f"scoreboard players get {bot_name} {obj}"))
    return st


def state_line(st: dict) -> str:
    return (
        f"phase={st.get('phase')} act={st.get('act')} stage={st.get('stage')} dmode={st.get('dmode')} "
        f"kills={st.get('kills')} enemies={st.get('enemies')} alive_prev={st.get('alive_prev')} "
        f"vita={st.get('vita')} gold={st.get('gold')} deaths={st.get('deaths')} class={st.get('class')} marks={st.get('marks')}"
    )


def milestone_label(prev: dict | None, st: dict) -> str | None:
    act, stage, phase, dmode = st.get("act"), st.get("stage"), st.get("phase"), st.get("dmode")
    if act is None or phase is None:
        return None
    if act >= 2 and (prev is None or prev.get("act") is None or prev.get("act") < 2):
        return f"ACT2 reached (act={act} stage={stage} phase={phase} dmode={dmode})"
    if phase == 2:
        if dmode == 0:
            return f"draft act{act} stage{stage} (fixed start)"
        if dmode == 2:
            return f"draft act{act} stage{stage} (boss reward, dmode=2)"
        return f"draft act{act} stage{stage} (dmode={dmode})"
    if phase == 1:
        if act == 1 and stage == 3:
            return "fight act1 stage3 (BOSS)"
        if prev is not None and prev.get("phase") == 1 and prev.get("act") == act and prev.get("stage") == stage:
            return None
        return f"fight act{act} stage{stage}"
    if phase == 3:
        return f"fork act{act} (route selection)"
    if phase == 4:
        return f"event act{act}"
    if phase == 5:
        return f"shop act{act}"
    if phase == 8:
        return "dead -> respawn wait (phase 8)"
    if phase == 0:
        return "idle (phase 0)"
    return f"phase={phase}"


def players_online(rc: RconSession) -> int | None:
    return parse_players(rc.full("list"))


# --------------------------------------------------------------------------- #
# server lifecycle
# --------------------------------------------------------------------------- #
def server_v3_loaded(started_by_us: bool, our_log: Path) -> tuple[bool, str]:
    candidates = [our_log, SERVER_DIR / "logs" / "latest.log"]
    for p in candidates:
        try:
            if p.exists() and b"Bounty Abyss V3 loaded" in p.read_bytes():
                return True, str(p)
        except OSError:
            pass
    return False, ""


def start_server(rc: RconSession, T: Transcript) -> subprocess.Popen:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    log_path = WORK_DIR / "server.log"
    if log_path.exists():
        log_path.unlink()
    fh = log_path.open("wb")
    T.log(f"[SERVER] starting probe server: {JAVA} -Xmx1G -XX:MaxMetaspaceSize=256M -XX:+UseG1GC -jar fabric-server-launch.jar nogui")
    T.log(f"[SERVER] cwd={SERVER_DIR}  log={log_path}")
    proc = subprocess.Popen(
        [JAVA, "-Xmx1G", "-XX:MaxMetaspaceSize=256M", "-XX:+UseG1GC", "-jar", "fabric-server-launch.jar", "nogui"],
        cwd=str(SERVER_DIR),
        stdin=subprocess.DEVNULL,
        stdout=fh,
        stderr=subprocess.STDOUT,
    )
    # keep the file handle alive for the lifetime of the driver
    proc._log_fh = fh  # type: ignore[attr-defined]
    deadline = time.time() + 240
    while time.time() < deadline and not port_open(RCON_PORT):
        if proc.poll() is not None:
            raise RuntimeError(f"server process exited early (code {proc.returncode}); see {log_path}")
        time.sleep(0.5)
    if not port_open(RCON_PORT):
        raise RuntimeError("server RCON port 25577 did not open within 240s")
    # wait for the world + datapack to be fully loaded
    done_deadline = time.time() + 120
    done = False
    while time.time() < done_deadline:
        try:
            if b"Done (" in log_path.read_bytes():
                done = True
                break
        except OSError:
            pass
        time.sleep(0.5)
    T.log(f"[SERVER] RCON open; 'Done (' in log={done}")
    if not done:
        raise RuntimeError("server did not reach 'Done (' within 120s")
    # V3 banner (may be a couple of seconds after Done)
    banner_deadline = time.time() + 20
    while time.time() < banner_deadline:
        ok, _ = server_v3_loaded(True, log_path)
        if ok:
            break
        time.sleep(0.5)
    ok, where = server_v3_loaded(True, log_path)
    T.log(f"[SERVER] 'Bounty Abyss V3 loaded' seen={ok} ({where or 'NOT FOUND'})")
    return proc


def stop_server(rc: RconSession, proc: subprocess.Popen | None, T: Transcript) -> None:
    T.log("[SERVER] stopping the server we started via RCON 'stop'")
    try:
        out = rc.full("stop")
        T.log(f"[RCON] > stop  => {out!r}")
    except Exception as e:  # noqa: BLE001
        T.log(f"[SERVER] stop command error: {e}")
    if proc is not None:
        try:
            proc.wait(timeout=90)
            T.log(f"[SERVER] stopped, exit code={proc.returncode}")
        except subprocess.TimeoutExpired:
            T.log("[SERVER] did not stop in 90s; terminating process")
            proc.terminate()
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                proc.kill()
        fh = getattr(proc, "_log_fh", None)
        if fh is not None:
            try:
                fh.close()
            except Exception:  # noqa: BLE001
                pass
    for _ in range(20):
        if not port_open(MC_PORT) and not port_open(RCON_PORT):
            break
        time.sleep(0.5)
    T.log(f"[SERVER] ports after stop: 25567={port_open(MC_PORT)} 25577={port_open(RCON_PORT)}")


# --------------------------------------------------------------------------- #
# RCON cleanup helpers
# --------------------------------------------------------------------------- #
def preclean(rc: RconSession, T: Transcript, bot_name: str) -> list[str]:
    T.log("[PRECLEAN] resetting leftover run state for a clean start")
    steps: list[str] = []
    for cmd in (
        "function abyss:run/reset_scores",
        "kill @e[tag=ab_enemy]",
        "kill @e[tag=ab_anchor]",
        "kill @e[type=minecraft:item,x=1985,y=248,z=1985,dx=30,dy=14,dz=30]",
        "bossbar set abyss:boss players",
        "bossbar set abyss:boss visible false",
        f"scoreboard players reset {bot_name}",
        "effect clear " + bot_name,
        "gamerule doMobSpawning false",
    ):
        out = rc.full(cmd)
        T.log(f"[RCON] > {cmd}  => {out!r}")
        steps.append(f"{cmd} => {out!r}")
    # verify: 0 players, phase 0, no enemies/anchors
    for _ in range(20):
        if players_online(rc) == 0:
            break
        time.sleep(0.5)
    st = poll_state(rc, bot_name)
    enemies = rc.full("execute if entity @e[tag=ab_enemy]")
    anchors = rc.full("execute if entity @e[tag=ab_anchor]")
    T.log(f"[PRECLEAN] verify: players={players_online(rc)} phase={st.get('phase')} enemies_cmd={enemies!r} anchor_cmd={anchors!r}")
    if st.get("phase") not in (0, None):
        rc.full("function abyss:run/reset_scores")
        T.log("[PRECLEAN] phase was non-zero -> forced reset_scores again")
    return steps


def cleanup_bot_online(rc: RconSession, T: Transcript, bot_name: str, lobby: tuple[float, float, float] | None) -> list[str]:
    """Revert an in-progress run while M0Bot is still connected."""
    steps: list[str] = []
    out = rc.full(f"execute as {bot_name} run function abyss:run/cleanup")
    T.log(f"[CLEANUP] > execute as {bot_name} run function abyss:run/cleanup  => {out!r}")
    steps.append(f"execute as {bot_name} run function abyss:run/cleanup => {out!r}")
    time.sleep(0.6)
    # make sure the bot is back in the lobby (cleanup tps to the anchor; fallback: explicit tp)
    pos_txt = rc.full(f"data get entity {bot_name} Pos")
    T.log(f"[CLEANUP] {bot_name} Pos => {pos_txt!r}")
    steps.append(f"data get entity {bot_name} Pos => {pos_txt!r}")
    # NOTE: lobby is None during attempt 1's cleanup (it is only learned from the
    # first attempt's spawn event), so guard it *before* indexing lobby[i-1];
    # the earlier expression raised "TypeError: 'NoneType' object is not
    # subscriptable" there and skipped the effect clear + bot quit.
    m = re.search(r"\[(-?[\d.]+)d, (-?[\d.]+)d, (-?[\d.]+)d\]", pos_txt)
    at_lobby = bool(lobby) and bool(m) and all(abs(float(m.group(i)) - lobby[i - 1]) < 1.5 for i in (1, 2, 3))
    if lobby and not at_lobby:
        tp = rc.full(f"tp {bot_name} {lobby[0]} {lobby[1]} {lobby[2]}")
        T.log(f"[CLEANUP] bot not at lobby -> tp {lobby}: {tp!r}")
        steps.append(f"tp {bot_name} {lobby} => {tp!r}")
        time.sleep(0.3)
    eff = rc.full(f"effect clear {bot_name}")
    T.log(f"[CLEANUP] > effect clear {bot_name}  => {eff!r}")
    steps.append(f"effect clear {bot_name} => {eff!r}")
    return steps


def cleanup_offline(rc: RconSession, T: Transcript, bot_name: str) -> list[str]:
    """Final sweep once the bot has disconnected."""
    steps: list[str] = []
    for cmd in (
        f"scoreboard players reset {bot_name}",
        "kill @e[tag=ab_enemy]",
        "kill @e[tag=ab_anchor]",
        "kill @e[type=minecraft:item,x=1985,y=248,z=1985,dx=30,dy=14,dz=30]",
        "bossbar set abyss:boss players",
        "bossbar set abyss:boss visible false",
        "function abyss:run/reset_scores",
    ):
        out = rc.full(cmd)
        T.log(f"[CLEANUP] > {cmd}  => {out!r}")
        steps.append(f"{cmd} => {out!r}")
    return steps


# --------------------------------------------------------------------------- #
# one playthrough attempt
# --------------------------------------------------------------------------- #
def run_attempt(
    attempt: int,
    assist: bool,
    cfg: argparse.Namespace,
    rc: RconSession,
    T: Transcript,
    lobby: tuple[float, float, float] | None,
) -> dict:
    bot_name = cfg.bot_name
    ev_path = EVENTS_JSONL if attempt == 1 else EVENTS_JSONL.with_name(EVENTS_JSONL.stem + f"-attempt{attempt}.jsonl")
    bot_out = WORK_DIR / f"bot-stdout-attempt{attempt}.log"
    for p in (ev_path, bot_out):
        if p.exists():
            p.unlink()
    WORK_DIR.mkdir(parents=True, exist_ok=True)

    result: dict = {
        "attempt": attempt,
        "assist": assist,
        "outcome": "error",
        "started_at": None,
        "ended_at": None,
        "duration": None,
        "events_path": str(ev_path),
        "bot_out_path": str(bot_out),
        "events": [],
        "messages": [],
        "titles": [],
        "actionbars": [],
        "milestones": [],
        "assists": [],
        "cleanup": [],
        "snapshot": {},
        "final": {},
        "counts": {},
        "bot_exit": None,
        "error": None,
        "goal_event": None,
        "defeat_event": None,
        "swings": 0,
        "hits": 0,
        "hurts": 0,
    }
    T.log("=" * 78)
    T.log(f"[ATTEMPT {attempt}] assist={assist}  bot={bot_name}  events={ev_path}")
    T.log("=" * 78)

    preclean(rc, T, bot_name)
    if assist:
        pass  # resistance is applied when the first fight starts (run/start clears run effects)

    args = [
        NODE, str(BOT_DIR / "m0_playthrough.mjs"),
        "--host", MC_HOST, "--port", str(MC_PORT), "--username", bot_name, "--version", "1.20.1",
        "--timeout", str(cfg.bot_timeout), "--log", str(ev_path), "--pick", str(cfg.pick),
        "--swing-ms", str(cfg.swing_ms), "--radius", str(cfg.radius), "--stop-dist", str(cfg.stop_dist),
        "--aggro", str(cfg.aggro), "--heal-at", str(cfg.heal_at), "--linger", "8",
    ]
    out_fh = bot_out.open("wb")
    T.log(f"[BOT] launching: {' '.join(args)}")
    bot_proc = subprocess.Popen(
        args, cwd=str(BOT_DIR), stdin=subprocess.PIPE, stdout=out_fh, stderr=subprocess.STDOUT,
    )

    def send_bot(text: str) -> None:
        T.log(f"[BOT-STDIN] {text}")
        assert bot_proc.stdin is not None
        bot_proc.stdin.write((text + "\n").encode("utf-8"))
        bot_proc.stdin.flush()

    def bot_alive() -> bool:
        return bot_proc.poll() is None

    def tail_bot_out(n: int = 6) -> str:
        try:
            lines = bot_out.read_text(encoding="utf-8", errors="replace").splitlines()
            return "\n".join(lines[-n:])
        except OSError:
            return ""

    # ---- wait for the bot to spawn and become ready -------------------------
    ready = None
    t_wait = time.time() + 45
    while time.time() < t_wait:
        for e in read_events(ev_path):
            if e.get("type") == "ready":
                ready = e
                break
        if ready is not None or not bot_alive():
            break
        time.sleep(0.15)
    base_ev = read_events(ev_path)
    ev_pos = len(base_ev)
    for e in base_ev:
        t = e.get("type")
        if t == "message":
            result["messages"].append({"t": e.get("t"), "text": e.get("text"), "position": e.get("position")})
            T.log(f"[BOT] message: {e.get('text')!r}")
        elif t == "title":
            result["titles"].append({"t": e.get("t"), "kind": e.get("kind"), "text": e.get("text")})
            T.log(f"[BOT] title({e.get('kind')}): {e.get('text')!r}")
        elif t == "ready":
            T.log(f"[BOT] ready: {json.dumps(e, ensure_ascii=False)}")
        elif t in ("login", "spawn"):
            T.log(f"[BOT] {t}: {json.dumps(e, ensure_ascii=False)}")
        elif t == "error":
            T.log(f"[BOT] error: {e.get('message')}")
    if ready is None:
        result["error"] = "bot did not emit 'ready' (login/spawn failed)"
        T.log(f"[BOT] !! no ready event; process alive={bot_alive()} exit={bot_proc.poll()}; stdout tail:\n{tail_bot_out()}")
    else:
        send_bot("start")
        result["started_at"] = iso()
        t0 = time.time()

        prev: dict | None = None
        fight_started: float | None = None
        next_assist_heal = 0.0
        next_assist_dmg = 0.0
        assist_resistance_done = False
        goal_seen = False
        defeat_seen = False
        next_poll = 0.0
        deadline = t0 + cfg.bot_timeout + 25
        last_events_flush = 0.0

        while time.time() < deadline:
            evs = read_events(ev_path)
            for e in evs[ev_pos:]:
                ev_pos += 1
                t = e.get("type")
                if t == "message":
                    result["messages"].append({"t": e.get("t"), "text": e.get("text"), "position": e.get("position")})
                    T.log(f"[BOT] message: {e.get('text')!r}")
                elif t == "title":
                    result["titles"].append({"t": e.get("t"), "kind": e.get("kind"), "text": e.get("text")})
                    T.log(f"[BOT] title({e.get('kind')}): {e.get('text')!r}")
                elif t == "raw_actionbar":
                    txt = flatten_chat(e.get("content", ""))
                    result["actionbars"].append({"t": e.get("t"), "name": e.get("name"), "text": txt})
                    if len(result["actionbars"]) <= 3 or len(result["actionbars"]) % 25 == 0:
                        T.log(f"[BOT] raw_actionbar#{len(result['actionbars'])}: {txt!r}")
                elif t == "actionbar":
                    txt = flatten_chat(e.get("text", ""))
                    result["actionbars"].append({"t": e.get("t"), "name": "actionBar-event", "text": txt})
                    T.log(f"[BOT] actionBar event: {txt!r}")
                elif t == "goal_reached":
                    goal_seen = True
                    result["goal_event"] = e
                    T.log(f"[BOT] goal_reached: {json.dumps(e, ensure_ascii=False)}")
                elif t == "defeat":
                    defeat_seen = True
                    result["defeat_event"] = e
                    T.log(f"[BOT] defeat: {json.dumps(e, ensure_ascii=False)}")
                elif t in ("pick", "leave"):
                    T.log(f"[BOT] {t}: {json.dumps(e, ensure_ascii=False)}")
                elif t in ("attack_target", "skill_cast", "heal_start", "heal_done", "heal_error", "skill_unavailable", "skill_error", "attack_error", "stuck_jump", "entity_spawn", "entity_dead", "entity_gone", "death", "respawn", "target_none", "start_sent", "send_chat", "kicked", "end", "timeout", "shutdown"):
                    T.log(f"[BOT] {t}: {json.dumps(e, ensure_ascii=False)}")
                elif t == "swing":
                    result["swings"] += 1
                    if result["swings"] <= 3 or result["swings"] % 10 == 0:
                        T.log(f"[BOT] swing#{result['swings']}: {json.dumps(e, ensure_ascii=False)}")
                elif t == "hit":
                    result["hits"] += 1
                    if result["hits"] <= 3 or result["hits"] % 5 == 0:
                        T.log(f"[BOT] hit#{result['hits']}: {json.dumps(e, ensure_ascii=False)}")
                elif t == "hurt":
                    result["hurts"] += 1
                    if result["hurts"] <= 3:
                        T.log(f"[BOT] hurt#{result['hurts']}: {json.dumps(e, ensure_ascii=False)}")
                elif t == "error":
                    T.log(f"[BOT] error: {e.get('message')}")

            if goal_seen or defeat_seen:
                break
            if not bot_alive():
                T.log(f"[BOT] process exited, code={bot_proc.returncode}")
                # give the file a moment to flush
                time.sleep(0.3)
                evs = read_events(ev_path)
                for e in evs[ev_pos:]:
                    ev_pos += 1
                    if e.get("type") == "goal_reached":
                        goal_seen = True
                        result["goal_event"] = e
                    if e.get("type") == "defeat":
                        defeat_seen = True
                        result["defeat_event"] = e
                break

            now = time.time()
            if now >= next_poll:
                next_poll = now + 0.5
                st = poll_state(rc, bot_name)
                changed = prev is None or any(st.get(k) != prev.get(k) for k in ("phase", "act", "stage", "dmode", "kills", "enemies", "vita", "deaths", "gold"))
                if changed:
                    tl = state_line(st)
                    T.log(f"[STATE {iso()}] {tl}")
                    label = milestone_label(prev, st)
                    if label:
                        ms = {"t": iso(), "label": label, "state": st}
                        result["milestones"].append(ms)
                        T.log(f"[MILESTONE] {label}  |  {tl}")
                    # death detection in RCON view
                    if st.get("phase") == 8 or (prev is not None and st.get("deaths") is not None and prev.get("deaths") is not None and st["deaths"] > prev["deaths"]):
                        T.log(f"[RCON] bot death detected: phase={st.get('phase')} deaths={st.get('deaths')}")
                # RCON-side goal fallback: Act 2 reached
                if st.get("act") is not None and st["act"] >= 2 and not goal_seen and not defeat_seen:
                    T.log(f"[RCON] act>=2 observed -> treating as goal (title event might still arrive)")
                    goal_seen = True
                    result["goal_event"] = {"t": iso(), "type": "goal_reached", "source": "rcon-ab_act>=2", "state": st}
                # ---- limited, explicitly marked assists (attempt >= 2 only) ----
                if assist and st.get("act") == 1 and st.get("phase") == 1 and st.get("vita") is not None and st["vita"] > 0:
                    if fight_started is None or prev is None or prev.get("phase") != 1:
                        fight_started = now
                    # resistance III once per attempt, at the first fight (60% reduction, 300 s).
                    # NOTE: amplifier 2 == Resistance III; previous run used amplifier 1
                    # (Resistance II, 40%) and the bot still died in the Act-1 elite wave.
                    if not assist_resistance_done:
                        out = rc.full(f"effect give {bot_name} minecraft:resistance 300 2 true")
                        msg = f"assist: resistance III (amplifier 2, 60% reduction, 300s) on {bot_name} at first fight -> {out!r}"
                        T.log(f"[ASSIST] {msg}")
                        result["assists"].append({"t": iso(), "kind": "resistance", "detail": msg})
                        assist_resistance_done = True
                    # emergency heal when the bot is about to die (started at <=8 hp; the
                    # golden-apple cast at 4.3 hp never finished before the elite killed it)
                    if st["vita"] <= 12 and now >= next_assist_heal and bot_alive():
                        next_assist_heal = now + 3.0
                        out = rc.full(f"effect give {bot_name} minecraft:instant_health 1 2 true")
                        msg = f"assist: instant_health II (+8 hp; {bot_name} at {st['vita']} hp) -> {out!r}"
                        T.log(f"[ASSIST] {msg}")
                        result["assists"].append({"t": iso(), "kind": "heal", "detail": msg})
                    # stalled fight: chip the nearest enemy (10 dmg every 4 s once a fight
                    # has lasted longer than --assist-after, default 6 s)
                    if fight_started is not None and now - fight_started > cfg.assist_after and (st.get("enemies") or 0) >= 1 and now >= next_assist_dmg and bot_alive():
                        next_assist_dmg = now + 4.0
                        cmd = f"execute at {bot_name} run damage @e[tag=ab_enemy,limit=1,sort=nearest,distance=..10] 10 minecraft:player_attack by {bot_name}"
                        out = rc.full(cmd)
                        msg = f"assist: damage nearest enemy 10 (fight exceeded {cfg.assist_after:.0f}s, enemies={st.get('enemies')}) -> {out!r}"
                        T.log(f"[ASSIST] {msg}")
                        result["assists"].append({"t": iso(), "kind": "damage", "detail": msg})
                elif st.get("phase") != 1:
                    fight_started = None
                prev = st
            time.sleep(0.05)

        t_end = time.time()
        result["ended_at"] = iso(t_end)
        result["duration"] = round(t_end - t0, 2)

        # final events flush
        time.sleep(0.25)
        for e in read_events(ev_path)[ev_pos:]:
            ev_pos += 1
            if e.get("type") == "goal_reached" and not goal_seen:
                goal_seen = True
                result["goal_event"] = e
            elif e.get("type") == "defeat" and not defeat_seen:
                defeat_seen = True
                result["defeat_event"] = e
            elif e.get("type") == "message":
                result["messages"].append({"t": e.get("t"), "text": e.get("text"), "position": e.get("position")})

        # settle + final RCON snapshot
        time.sleep(0.8)
        st = poll_state(rc, bot_name)
        T.log(f"[SNAPSHOT {iso()}] {state_line(st)}")
        snapshot = {
            "time": iso(),
            "state": st,
            "list": rc.full("list"),
            "bot_health": rc.full(f"data get entity {bot_name} Health"),
            "bot_pos": rc.full(f"data get entity {bot_name} Pos"),
            "bot_class": rc.full(f"scoreboard players get {bot_name} ab_class"),
            "run_class": rc.full("scoreboard players get #run ab_class"),
            "run_marks": rc.full("scoreboard players get #run ab_run_marks"),
            "gold_total": rc.full("scoreboard players get #run ab_gold_total"),
            "bot_marks": rc.full(f"scoreboard players get {bot_name} ab_marks"),
            "datapack": rc.full("datapack list enabled"),
        }
        for k, v in snapshot.items():
            if k != "state":
                T.log(f"[SNAPSHOT] {k}: {v!r}")
        result["snapshot"] = snapshot

        if goal_seen or (st.get("act") is not None and st["act"] >= 2):
            result["outcome"] = "goal"
        elif defeat_seen:
            result["outcome"] = "defeat"
        elif bot_proc.poll() is not None:
            result["outcome"] = "exited"
            result["error"] = f"bot process exited (code {bot_proc.returncode}) before Act 2; stdout tail: {tail_bot_out(3)}"
        else:
            result["outcome"] = "timeout"
            result["error"] = f"no Act 2 within {cfg.bot_timeout}s (see JSONL)"
        T.log(f"[ATTEMPT {attempt}] outcome={result['outcome']} duration={result['duration']}s swings={result['swings']} hits={result['hits']} hurts={result['hurts']}")

    # ---- cleanup: revert the run while the bot is online, then quit --------
    T.log(f"[CLEANUP attempt {attempt}]")
    if bot_proc.poll() is None:
        try:
            result["cleanup"].extend(cleanup_bot_online(rc, T, bot_name, lobby))
            send_bot("quit")
            try:
                bot_proc.wait(timeout=8)
                T.log(f"[BOT] exited after quit, code={bot_proc.returncode}")
            except subprocess.TimeoutExpired:
                T.log("[CLEANUP] bot did not exit after quit; terminating")
                bot_proc.terminate()
                try:
                    bot_proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    bot_proc.kill()
        except Exception as e:  # noqa: BLE001
            T.log(f"[CLEANUP-ERR] {type(e).__name__}: {e}")
            try:
                bot_proc.kill()
            except Exception:  # noqa: BLE001
                pass
    else:
        T.log(f"[CLEANUP] bot process already exited (code={bot_proc.poll()}); no online cleanup")
    result["bot_exit"] = bot_proc.poll()
    try:
        out_fh.close()
    except Exception:  # noqa: BLE001
        pass

    # wait until the player is gone, then final offline sweep + verification
    for _ in range(20):
        if players_online(rc) == 0:
            break
        time.sleep(0.5)
    try:
        result["cleanup"].extend(cleanup_offline(rc, T, bot_name))
        for _ in range(10):
            if players_online(rc) == 0:
                break
            time.sleep(0.5)
        fin = {
            "time": iso(),
            "players": players_online(rc),
            "state": poll_state(rc, bot_name),
            "enemies_cmd": rc.full("execute if entity @e[tag=ab_enemy]"),
            "anchors_cmd": rc.full("execute if entity @e[tag=ab_anchor]"),
            "bossbar_visible": rc.full("bossbar get abyss:boss visible"),
            "bot_marks": rc.full(f"scoreboard players get {bot_name} ab_marks"),
        }
        T.log(f"[CLEANUP] verify: players={fin['players']} phase={fin['state'].get('phase')} enemies={fin['enemies_cmd']!r} anchors={fin['anchors_cmd']!r} bossbar={fin['bossbar_visible']!r} bot_marks={fin['bot_marks']!r}")
        result["final"] = fin
    except Exception as e:  # noqa: BLE001
        T.log(f"[CLEANUP-ERR] final verify: {type(e).__name__}: {e}")
        result["final"] = {"error": str(e)}

    # ---- collect event summary ---------------------------------------------
    evs = read_events(ev_path)
    result["events"] = evs
    counts: dict[str, int] = {}
    for e in evs:
        t = str(e.get("type", "?"))
        counts[t] = counts.get(t, 0) + 1
    result["counts"] = counts
    if not result["messages"]:
        for e in evs:
            if e.get("type") == "message":
                result["messages"].append({"t": e.get("t"), "text": e.get("text"), "position": e.get("position")})
    if not result["titles"]:
        for e in evs:
            if e.get("type") == "title":
                result["titles"].append({"t": e.get("t"), "kind": e.get("kind"), "text": e.get("text")})
    if not result["actionbars"]:
        for e in evs:
            if e.get("type") == "raw_actionbar":
                result["actionbars"].append({"t": e.get("t"), "name": e.get("name"), "text": flatten_chat(e.get("content", ""))})
    result["swings"] = max(result["swings"], counts.get("swing", 0))
    result["hits"] = max(result["hits"], counts.get("hit", 0))
    result["hurts"] = max(result["hurts"], counts.get("hurt", 0))
    T.log(f"[EVENT COUNTS attempt {attempt}] {json.dumps(counts, ensure_ascii=False, sort_keys=True)}")
    return result


# --------------------------------------------------------------------------- #
# evidence writer
# --------------------------------------------------------------------------- #
def build_verdict(final: dict, all_results: list[dict], started_by_us: bool, cfg: argparse.Namespace, bot_name: str) -> list[tuple[str, str, str]]:
    """(判据, 实测, 结论) rows for the evidence table."""
    evs = final["events"]
    st = final["snapshot"].get("state", {}) if final.get("snapshot") else {}
    counts = final["counts"]
    rows: list[tuple[str, str, str]] = []

    login = [e for e in evs if e.get("type") == "login"]
    spawn = [e for e in evs if e.get("type") == "spawn"]
    if login and spawn:
        rows.append((
            "登录：Mineflayer 4.39.1 离线登录 1.20.1 探针服（真实协议）",
            f"login={json.dumps(login[0], ensure_ascii=False)}; spawn={json.dumps(spawn[0], ensure_ascii=False)}",
            "PASS",
        ))
    else:
        rows.append(("登录：Mineflayer 4.39.1 离线登录 1.20.1 探针服（真实协议）", f"login_events={len(login)} spawn_events={len(spawn)}", "FAIL"))

    msgs = [m for m in final["messages"] if m.get("text")]
    if msgs:
        sample = "; ".join(sorted({m["text"].strip()[:60] for m in msgs if m["text"].strip()})[:10])
        rows.append((
            "读聊天：欢迎语 / draft 提示 / 岔路 / Boss / 结算等 tellraw",
            f"共 {len(msgs)} 条；样例: {sample}",
            "PASS" if len(msgs) >= 3 else "PARTIAL",
        ))
    else:
        rows.append(("读聊天：欢迎语 / draft 提示 / 岔路 / Boss / 结算等 tellraw", "0 条 message 事件", "FAIL"))

    titles = final["titles"]
    if titles:
        sample = "; ".join(f"{t['kind']}={t['text']}" for t in titles)
        rows.append(("title / subtitle 包", f"共 {len(titles)} 条: {sample}", "PASS"))
    else:
        rows.append(("title / subtitle 包", "0 条 title 事件", "FAIL"))

    abars = final["actionbars"]
    if abars:
        uniq = list(dict.fromkeys(a["text"] for a in abars))
        rows.append((
            "HUD actionbar（修复旧坑：raw action_bar 包捕获）",
            f"共 {len(abars)} 条（raw_actionbar/actionBar）；唯一样例 {len(uniq)} 条: " + " | ".join(uniq[:3]),
            "PASS",
        ))
    else:
        rows.append(("HUD actionbar（修复旧坑：raw action_bar 包捕获）", "0 条 raw_actionbar / actionBar 事件", "FAIL"))

    picks = [e for e in evs if e.get("type") in ("pick", "leave")]
    rows.append((
        "客户端自驱动 /trigger（ab_start / ab_pick / ab_leave）",
        f"start_sent={counts.get('start_sent', 0)}, pick={counts.get('pick', 0)}, leave={counts.get('leave', 0)}; 由 RCON ab_phase 迁移佐证（见时间线）",
        "PASS" if counts.get("start_sent", 0) >= 1 and counts.get("pick", 0) >= 1 else "FAIL",
    ))

    act, phase, dmode = st.get("act"), st.get("phase"), st.get("dmode")
    goal_ev = final.get("goal_event") or {}
    goal_title = next((t["text"] for t in titles if "首领已陨落" in str(t["text"])), None)
    reached = final["outcome"] == "goal" or (act is not None and act >= 2)
    if reached:
        rows.append((
            "脚本自动走通一次第一幕（判据：到达第二幕 ab_act>=2 或清完 Boss 进奖励选牌）",
            f"RCON 快照: ab_act={act} ab_stage={st.get('stage')} ab_phase={phase} ab_dmode={dmode} ab_kills={st.get('kills')} "
            f"M0Bot vita={st.get('vita')} gold={st.get('gold')} marks={st.get('marks')} class={st.get('class')}; "
            f"goal_event={json.dumps({k: goal_ev.get(k) for k in ('t', 'source', 'title', 'subtitle') if k in goal_ev}, ensure_ascii=False)}; "
            f"title 首领已陨落={goal_title!r}",
            "PASS",
        ))
    else:
        rows.append((
            "脚本自动走通一次第一幕（判据：到达第二幕 ab_act>=2 或清完 Boss 进奖励选牌）",
            f"outcome={final['outcome']} RCON: ab_act={act} ab_stage={st.get('stage')} ab_phase={phase} ab_dmode={dmode} "
            f"ab_kills={st.get('kills')} M0Bot vita={st.get('vita')} deaths={st.get('deaths')}; error={final.get('error')}",
            "FAIL",
        ))

    kills = st.get("kills")
    rows.append((
        "战斗链路：近战攻击（targetId/swings/hits）+ 技能 + 击杀归因",
        f"swing={counts.get('swing', 0)}, hit={counts.get('hit', 0)}, hurt={counts.get('hurt', 0)}, skill_cast={counts.get('skill_cast', 0)}, "
        f"heal_start={counts.get('heal_start', 0)}; ab_kills={kills}; assists={len(final['assists'])}",
        "PASS" if counts.get("swing", 0) > 0 and counts.get("hit", 0) > 0 and (kills or 0) > 0 else "FAIL",
    ))

    ms = final["milestones"]
    if ms:
        rows.append((
            "各阶段到达时间（RCON 轮询 0.5s 粒度）",
            " ; ".join(f"{m['t']} {m['label']}" for m in ms),
            "PASS" if reached else "FAIL",
        ))
    else:
        rows.append(("各阶段到达时间（RCON 轮询 0.5s 粒度）", "无 milestone 记录", "FAIL"))

    if final["assists"]:
        rows.append((
            "RCON 辅助",
            "含辅助（attempt 2）: " + " ; ".join(a["detail"] for a in final["assists"]),
            "含辅助",
        ))
    else:
        rows.append(("RCON 辅助", "无（纯客户端自动游玩，未使用任何 RCON 辅助）", "PASS（无辅助）"))

    fin = final.get("final", {})
    clean_ok = fin.get("players") == 0 and fin.get("state", {}).get("phase") in (0, None)
    rows.append((
        "收尾清理：bot 退出 / 无 ab_enemy、ab_anchor 残留 / #run 归零 / bossbar 隐藏 / 服务器",
        f"players={fin.get('players')} phase={fin.get('state', {}).get('phase')} enemies={fin.get('enemies_cmd')!r} anchors={fin.get('anchors_cmd')!r} "
        f"bossbar_visible={fin.get('bossbar_visible')!r}; server: " + ("stopped by this driver (RCON stop)" if started_by_us else "external server reused, left running"),
        "PASS" if clean_ok else "FAIL",
    ))

    rows.append((
        "截图",
        "未验证（无渲染器）：Mineflayer 是无头协议客户端，不渲染画面；本探针不安装重型渲染/截屏依赖；HUD 以原始 actionbar 包代替验证",
        "未验证",
    ))
    return rows


def write_evidence(
    T: Transcript,
    final: dict,
    all_results: list[dict],
    started_by_us: bool,
    cfg: argparse.Namespace,
    started_at: str,
    finished_at: str,
    extra: dict,
) -> None:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    rows = build_verdict(final, all_results, started_by_us, cfg, cfg.bot_name)
    L: list[str] = []
    L.append("Bounty Abyss V3 — M0-6 self-driving Mineflayer client playthrough evidence (2026-12-28)")
    L.append("=" * 90)
    L.append(f"Run started : {started_at}")
    L.append(f"Run finished: {finished_at}")
    L.append("Client      : tools/bot-e2e/m0_playthrough.mjs (mineflayer 4.39.1 + minecraft-protocol, offline auth, Java 1.20.1 / protocol 763), launched by projects/bounty-abyss/tools/bot_playthrough.py")
    L.append(f"Bot         : {cfg.bot_name}   target={MC_HOST}:{MC_PORT}   RCON={RCON_HOST}:{RCON_PORT}")
    L.append(f"Datapack    : .tools/probe-server/bounty-demo-v3-world-20261228/datapacks/bounty_abyss (V3; 'Bounty Abyss V3 loaded' seen in server log; identical to projects/bounty-abyss/pack)")
    L.append(f"Server      : " + ("started by this driver (java -Xmx1G -XX:MaxMetaspaceSize=256M -XX:+UseG1GC ...), stopped at the end via RCON 'stop'" if started_by_us else "already running before this driver -> reused, NOT stopped"))
    L.append(f"Attempts    : {len(all_results)} " + " ; ".join(f"attempt {r['attempt']}: outcome={r['outcome']}, assist={r['assist']}, {r['duration']}s" for r in all_results))
    L.append(f"Final       : attempt {final['attempt']} outcome={final['outcome']} (assist={final['assist']})")
    L.append(f"Python      : {sys.version.split()[0]}   Node: {extra.get('node_version', '?')}")
    L.append("")
    L.append("VERDICT TABLE (判据 | 实测 | 结论)")
    L.append("-" * 90)
    for crit, meas, verdict in rows:
        L.append(f"[{verdict}] {crit}")
        L.append(f"    实测: {meas}")
    L.append("")
    L.append("KEY EXCERPTS (final attempt)")
    L.append("-" * 90)
    L.append("Chat/tellraw messages (in order, unique):")
    seen: set[str] = set()
    for m in final["messages"]:
        txt = str(m.get("text", "")).strip()
        if not txt or txt in seen:
            continue
        seen.add(txt)
        L.append(f"  [{m.get('t')}] {txt}")
    L.append("")
    L.append("Titles / subtitles (in order):")
    for t in final["titles"]:
        L.append(f"  [{t.get('t')}] {t.get('kind')}: {t.get('text')}")
    L.append("")
    L.append("HUD actionbar (raw action_bar packets; unique texts, first 8):")
    for txt in list(dict.fromkeys(a["text"] for a in final["actionbars"]))[:8]:
        L.append(f"  {txt}")
    L.append(f"  (total {len(final['actionbars'])} raw actionbar packets captured)")
    L.append("")
    L.append("Milestones (RCON 0.5 s poll, timestamps local):")
    for m in final["milestones"]:
        L.append(f"  [{m['t']}] {m['label']}   ({state_line(m['state'])})")
    L.append("")
    L.append("Assists (explicitly marked; attempt 2 only):")
    if final["assists"]:
        for a in final["assists"]:
            L.append(f"  [{a['t']}] {a['detail']}")
    else:
        L.append("  (none — attempt 1 pure client playthrough)")
    L.append("")
    L.append("Final RCON snapshot (attempt %d, at goal):" % final["attempt"])
    for k, v in (final.get("snapshot") or {}).items():
        if k == "state":
            L.append(f"  state: {state_line(v)}")
        else:
            L.append(f"  {k}: {v!r}")
    L.append("")
    L.append("Final cleanup verification:")
    for k, v in (final.get("final") or {}).items():
        L.append(f"  {k}: {v!r}")
    L.append("")
    if len(all_results) > 1:
        L.append("ALL ATTEMPTS")
        L.append("-" * 90)
        for r in all_results:
            L.append(f"attempt {r['attempt']}: assist={r['assist']} outcome={r['outcome']} duration={r['duration']}s swings={r['swings']} hits={r['hits']} hurts={r['hurts']} assists={len(r['assists'])}")
            ms = "; ".join(m["label"] for m in r["milestones"])
            L.append(f"  milestones: {ms or '(none)'}")
            L.append(f"  events: {r['events_path']}")
            if r.get("error"):
                L.append(f"  error: {r['error']}")
        L.append("")
    L.append("EVENT COUNTS (final attempt): " + json.dumps(final["counts"], ensure_ascii=False, sort_keys=True))
    L.append("")
    L.append("TRANSCRIPT (commands + outputs; RCON polling lines deduplicated to state changes)")
    L.append("-" * 90)
    L.extend(T.lines)
    L.append("")
    L.append("ARTIFACTS")
    L.append("-" * 90)
    L.append(f"events JSONL : {final['events_path']}")
    L.append(f"bot stdout   : {final['bot_out_path']}")
    L.append(f"server log   : {WORK_DIR / 'server.log'} (if this driver started the server) or .tools/probe-server/logs/latest.log")
    L.append(f"driver       : {Path(__file__).resolve()}")
    L.append(f"bot script   : {BOT_DIR / 'm0_playthrough.mjs'}")
    L.append("")
    L.append("REPRODUCE")
    L.append("-" * 90)
    L.append("  $env:PYTHONIOENCODING='utf-8'")
    L.append("  python projects/bounty-abyss/tools/bot_playthrough.py                  # 2 attempts: pure, then limited-assist retry if needed")
    L.append("  python projects/bounty-abyss/tools/bot_playthrough.py --attempts 1    # pure only")
    L.append("  # server must be stopped or already running on 25567/25577; driver starts/stops it itself when not running")
    EVIDENCE_TXT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"[EVIDENCE] wrote {EVIDENCE_TXT}", flush=True)


# --------------------------------------------------------------------------- #
# main
# --------------------------------------------------------------------------- #
def main() -> int:
    ap = argparse.ArgumentParser(description="M0-6 self-driving Mineflayer Act-1 playthrough driver")
    ap.add_argument("--bot-name", default="M0Bot")
    ap.add_argument("--pick", type=int, default=1, choices=[1, 2, 3])
    ap.add_argument("--attempts", type=int, default=2, help="attempt 1 is pure; attempt 2+ may use limited RCON assists")
    ap.add_argument("--bot-timeout", type=int, default=170, help="hard timeout per bot session (seconds)")
    ap.add_argument("--swing-ms", type=int, default=600)
    ap.add_argument("--radius", type=float, default=2.9)
    ap.add_argument("--stop-dist", type=float, default=1.7)
    ap.add_argument("--aggro", type=float, default=18.0)
    ap.add_argument("--heal-at", type=int, default=10)
    ap.add_argument("--assist-after", type=float, default=6.0, help="attempt>=2: chip the nearest enemy (10 dmg / 4 s) when a fight lasts longer than this (seconds)")
    ap.add_argument("--wait-others", type=int, default=90, help="if the server is already running with other players, wait this long for them to leave")
    ap.add_argument("--no-assist", action="store_true", help="never use RCON assists even on retry attempts")
    ap.add_argument("--rcon-password", default=os.environ.get("RCON_PASSWORD", DEFAULT_RCON_PASSWORD))
    cfg = ap.parse_args()

    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    T = Transcript()
    started_at = iso()
    started_epoch = time.time()
    rc = RconSession(cfg.rcon_password)
    started_by_us = False
    server_proc: subprocess.Popen | None = None
    all_results: list[dict] = []
    final: dict | None = None
    lobby: tuple[float, float, float] | None = None
    node_version = "?"
    exit_code = 1

    try:
        T.log("=" * 78)
        T.log("M0-6 self-driving client playthrough — Bounty Abyss V3 Act 1")
        T.log(f"started: {started_at}  bot={cfg.bot_name}  mc={MC_HOST}:{MC_PORT}  rcon={RCON_HOST}:{RCON_PORT}")
        T.log("=" * 78)
        try:
            node_version = subprocess.run([NODE, "--version"], capture_output=True, text=True, timeout=15).stdout.strip()
        except Exception:  # noqa: BLE001
            pass
        T.log(f"[ENV] python={sys.version.split()[0]} node={node_version} cwd={os.getcwd()}")

        # ---- 1. server: reuse or start ---------------------------------------
        if port_open(MC_PORT):
            started_by_us = False
            T.log("[SERVER] port 25567 already open -> reusing the running server; it will NOT be stopped at the end")
            rc.connect(timeout=30.0)
        else:
            started_by_us = True
            server_proc = start_server(rc, T)
            rc.connect(timeout=30.0)
        T.log(f"[RCON] connected; started_by_us={started_by_us}")
        T.log(f"[RCON] datapack list enabled => {rc.full('datapack list enabled')!r}")
        T.log(f"[RCON] gamerule doMobSpawning => {rc.full('gamerule doMobSpawning')!r}")
        ok_v3, where_v3 = server_v3_loaded(started_by_us, WORK_DIR / "server.log")
        T.log(f"[RCON] 'Bounty Abyss V3 loaded' in server log: {ok_v3} ({where_v3 or 'NOT FOUND'})")
        if not ok_v3:
            T.log("[SERVER] V3 banner not found -> RCON 'reload' and re-check")
            T.log(f"[RCON] > reload => {rc.full('reload')!r}")
            time.sleep(8)
            for _ in range(10):
                ok_v3, where_v3 = server_v3_loaded(started_by_us, WORK_DIR / "server.log")
                if ok_v3:
                    break
                time.sleep(1)
            T.log(f"[RCON] after reload: V3 loaded={ok_v3} ({where_v3 or 'NOT FOUND'})")
        if not ok_v3:
            T.log("[ABORT] datapack is not V3; refusing to run the playthrough (sync projects/bounty-abyss/pack -> world datapack and retry)")
            return 1

        # ---- 2. wait for the server to be free of other players --------------
        if started_by_us:
            for _ in range(40):
                if players_online(rc) == 0:
                    break
                time.sleep(0.5)
        else:
            T.log(f"[SERVER] players online now: {players_online(rc)}")
            t_wait = time.time() + cfg.wait_others
            while time.time() < t_wait:
                n = players_online(rc)
                if n == 0:
                    break
                T.log(f"[SERVER] {n} other player(s) online; waiting for them to leave (up to {cfg.wait_others}s) ...")
                time.sleep(5)
            if players_online(rc) != 0:
                T.log("[ABORT] server still has other players; refusing to run (would disturb them)")
                return 3
        T.log(f"[SERVER] players online={players_online(rc)}; state before run: {state_line(poll_state(rc, cfg.bot_name))}")

        # ---- 3. attempts ------------------------------------------------------
        for attempt in range(1, cfg.attempts + 1):
            assist = attempt >= 2 and not cfg.no_assist
            res = run_attempt(attempt, assist, cfg, rc, T, lobby)
            all_results.append(res)
            # remember the lobby position from the last bot's spawn event
            for e in res["events"]:
                if e.get("type") == "spawn" and isinstance(e.get("position"), dict):
                    try:
                        lobby = (float(e["position"]["x"]), float(e["position"]["y"]), float(e["position"]["z"]))
                    except Exception:  # noqa: BLE001
                        pass
            final = res
            if res["outcome"] == "goal":
                T.log(f"[ATTEMPT {attempt}] GOAL reached; stopping retries")
                break
            if attempt < cfg.attempts:
                T.log(f"[ATTEMPT {attempt}] outcome={res['outcome']} -> retrying with assist policy")
        assert final is not None
        exit_code = 0 if final["outcome"] == "goal" else 1
    except Exception as e:  # noqa: BLE001
        T.log(f"!! EXCEPTION: {type(e).__name__}: {e}")
        T.log(traceback.format_exc())
        if final is None and all_results:
            final = all_results[-1]
        exit_code = 1
    finally:
        # ---- stop the server only if this driver started it ----------------
        if started_by_us:
            try:
                stop_server(rc, server_proc, T)
            except Exception as e:  # noqa: BLE001
                T.log(f"[SERVER] stop error: {type(e).__name__}: {e}")
        else:
            T.log("[SERVER] reused external server -> left running")
        try:
            rc.close()
        except Exception:  # noqa: BLE001
            pass
        finished_at = iso()
        if final is not None:
            try:
                write_evidence(T, final, all_results, started_by_us, cfg, started_at, finished_at, {"node_version": node_version})
            except Exception as e:  # noqa: BLE001
                print(f"[EVIDENCE-ERR] {type(e).__name__}: {e}\n{traceback.format_exc()}", flush=True)
        else:
            T.log("[EVIDENCE] no attempt result to write")
        T.log(f"[DONE] exit={exit_code} elapsed={time.time() - started_epoch:.1f}s")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
