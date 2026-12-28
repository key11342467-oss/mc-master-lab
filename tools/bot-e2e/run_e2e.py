#!/usr/bin/env python3
"""Real-client E2E for Bounty Abyss (pack copy inside the probe-server world named by server.properties).

What it does:
  1. Starts .tools/probe-server (unless RCON 25577 is already open -> then it is reused and NOT stopped).
  2. Starts tools/bot-e2e/bot-e2e.mjs (mineflayer, Java 1.20.1, offline auth) as a subprocess.
  3. Drives the bot through: join -> /trigger ab_start -> draft -> /trigger ab_pick1 (fight starts).
  4. Survival aid (Resistance V) so the bot survives the 3 real spawned enemies, summons a 1 HP
     "ab_enemy" zombie next to the bot via RCON, commands the bot to melee it, and checks both the
     datapack's #run ab_kills and the vanilla killed-stat objective for the bot.
  5. Reads the actionbar HUD from the 1.20.1 `action_bar` packet (mineflayer 4.39.1 has no handler).
  6. Abandons the run, removes test artifacts, stops the server only if it started it.
  7. Writes the full evidence file to evidence/2026-12-28-client-e2e.txt.

RCON password is read from the RCON_PASSWORD environment variable (never stored in the repo).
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
from pathlib import Path

ROOT = Path(r"D:\Workspace\Mcproj")
BOT_DIR = ROOT / "tools" / "bot-e2e"
EVIDENCE_DIR = BOT_DIR / "evidence"
SERVER_DIR = ROOT / ".tools" / "probe-server"
JAVA = r"C:\Program Files\Java\java17\jdk-17.0.12.7-hotspot\bin\java.exe"
NODE = r"C:\Program Files\nodejs\node.exe"
RCON_HOST = "127.0.0.1"
RCON_PORT = 25577
MC_HOST = "127.0.0.1"
MC_PORT = 25567
EVIDENCE_TXT = EVIDENCE_DIR / "2026-12-28-client-e2e.txt"

sys.path.insert(0, str(ROOT / ".tools"))
from rcon import Rcon  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
except Exception:
    pass


class Transcript:
    def __init__(self) -> None:
        self.lines: list[str] = []

    def log(self, text: str = "") -> None:
        print(text, flush=True)
        self.lines.append(text)


def port_open(port: int, host: str = "127.0.0.1", timeout: float = 1.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def parse_score(text: str):
    m = re.search(r"has (-?\d+)", text)
    return int(m.group(1)) if m else None


def read_level_name() -> str:
    try:
        for line in (SERVER_DIR / "server.properties").read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("level-name="):
                return line.split("=", 1)[1].strip()
    except OSError:
        pass
    return "world"


def dir_hash_map(root: Path) -> dict:
    import hashlib

    out: dict = {}
    if root.is_dir():
        for p in root.rglob("*"):
            if p.is_file():
                out[p.relative_to(root).as_posix()] = hashlib.md5(p.read_bytes()).hexdigest()
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bot-name", default="AbyssBot")
    ap.add_argument("--timeout", type=int, default=150, help="bot session hard timeout in seconds")
    args = ap.parse_args()
    botname = args.bot_name
    password = os.environ.get("RCON_PASSWORD")
    if not password:
        print("RCON_PASSWORD env var is required", file=sys.stderr)
        return 2

    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    events_path = EVIDENCE_DIR / "bot-events.jsonl"
    bot_out_path = EVIDENCE_DIR / "bot-stdout.log"
    server_log_path = EVIDENCE_DIR / "server-console-e2e.log"
    for p in (events_path, bot_out_path, server_log_path):
        if p.exists():
            p.unlink()

    T = Transcript()
    started_at = time.strftime("%Y-%m-%d %H:%M:%S")
    verdict = {
        "真实登录": ("未验证", "not reached"),
        "聊天": ("未验证", "not reached"),
        "title/actionbar": ("未验证", "not reached"),
        "音效": ("未验证", "not reached"),
        "击杀归因": ("未验证", "not reached"),
    }
    key_section: list[str] = []
    started_by_us = False
    server_proc = None
    server_log_fh = None
    bot_proc = None
    bot_out_fh = None
    rcon = None

    def events() -> list[dict]:
        out: list[dict] = []
        if events_path.exists():
            with events_path.open("r", encoding="utf-8", errors="replace") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        out.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
        return out

    def wait_event(pred, timeout: float, desc: str, start: int = 0):
        deadline = time.time() + timeout
        while time.time() < deadline:
            evs = events()
            for i in range(start, len(evs)):
                try:
                    if pred(evs[i]):
                        return i, evs[i]
                except Exception:
                    pass
            time.sleep(0.15)
        T.log(f"[WAIT-TIMEOUT] {desc} (timeout {timeout}s, start index {start}, events now {len(events())})")
        return None

    def send_bot(text: str) -> None:
        T.log(f"[BOT-STDIN] {text}")
        assert bot_proc is not None and bot_proc.stdin is not None
        bot_proc.stdin.write((text + "\n").encode("utf-8"))
        bot_proc.stdin.flush()

    def rc(cmd: str) -> str:
        assert rcon is not None
        out = rcon.command(cmd)
        T.log(f"[RCON] > {cmd}")
        for line in str(out).splitlines():
            T.log(f"[RCON]   {line}")
        if str(out) == "":
            T.log("[RCON]   <empty response>")
        return str(out)

    def rc_safe(cmd: str) -> str | None:
        try:
            return rc(cmd)
        except Exception as e:  # cleanup should not hide the original outcome
            T.log(f"[RCON-ERR] {cmd}: {e}")
            return None

    def dump_event(ev: dict) -> str:
        return json.dumps(ev, ensure_ascii=False)

    def raw_packet_index(start: int, name: str, needle: str | None = None):
        for i, e in enumerate(events()):
            if i < start or e.get("type") != "raw_packet" or e.get("name") != name:
                continue
            blob = json.dumps(e.get("data"), ensure_ascii=False)
            if needle is None or needle in blob:
                return i, e
        return None

    try:
        T.log("=" * 78)
        T.log("Bounty Abyss real-client E2E (mineflayer / Java 1.20.1 / offline mode)")
        T.log(f"started: {started_at}")
        T.log(f"bot={botname}  mc={MC_HOST}:{MC_PORT}  rcon={RCON_HOST}:{RCON_PORT}")
        T.log("=" * 78)

        # ---- 1. server ------------------------------------------------------
        if port_open(RCON_PORT):
            T.log("[SERVER] RCON 25577 already open -> reusing existing server; it will NOT be stopped at the end.")
        else:
            T.log("[SERVER] RCON 25577 closed -> starting .tools/probe-server ourselves.")
            server_log_fh = server_log_path.open("wb")
            server_proc = subprocess.Popen(
                [JAVA, "-Xmx2G", "-jar", "fabric-server-launch.jar", "nogui"],
                cwd=str(SERVER_DIR),
                stdin=subprocess.DEVNULL,
                stdout=server_log_fh,
                stderr=subprocess.STDOUT,
            )
            started_by_us = True
            T.log(f"[SERVER] pid={server_proc.pid}; waiting for RCON port ...")
            deadline = time.time() + 240
            while time.time() < deadline and not port_open(RCON_PORT):
                if server_proc.poll() is not None:
                    raise RuntimeError(f"server process exited early with code {server_proc.returncode}")
                time.sleep(0.5)
            if not port_open(RCON_PORT):
                raise RuntimeError("server RCON port did not open within 240s")
            # wait for the "Done" line so the world/datapacks are fully loaded
            done_deadline = time.time() + 120
            done = False
            while time.time() < done_deadline:
                try:
                    if b"Done (" in server_log_path.read_bytes():
                        done = True
                        break
                except OSError:
                    pass
                time.sleep(0.5)
            T.log(f"[SERVER] RCON open; server 'Done' line seen={done}")
            if not done:
                raise RuntimeError("server did not reach 'Done' within 120s")

        # ---- 2. RCON: datapack state ---------------------------------------
        rcon_deadline = time.time() + 30
        while True:
            try:
                rcon = Rcon(RCON_HOST, RCON_PORT, password, timeout=5.0)
                break
            except Exception as e:
                if time.time() > rcon_deadline:
                    raise
                time.sleep(0.5)
        T.log("[RCON] connected")
        dp_list = rc("datapack list enabled")
        key_section.append("datapack list enabled:\n" + dp_list)
        if "bounty_abyss" not in dp_list:
            T.log("[WARN] bounty_abyss not found in 'datapack list enabled' output")
        rc("gamerule doMobSpawning false")  # keep unrelated mobs out of the arena during the probe

        # ---- 3. bot login ---------------------------------------------------
        T.log("[BOT] starting node bot-e2e.mjs ...")
        bot_out_fh = bot_out_path.open("wb")
        bot_proc = subprocess.Popen(
            [
                NODE, str(BOT_DIR / "bot-e2e.mjs"),
                "--host", MC_HOST, "--port", str(MC_PORT),
                "--username", botname, "--version", "1.20.1",
                "--timeout", str(args.timeout), "--log", str(events_path),
            ],
            cwd=str(BOT_DIR),
            stdin=subprocess.PIPE,
            stdout=bot_out_fh,
            stderr=subprocess.STDOUT,
        )
        T.log(f"[BOT] pid={bot_proc.pid}; waiting for login/spawn events ...")
        login_hit = wait_event(lambda e: e.get("type") == "login", 30, "login")
        spawn_hit = wait_event(lambda e: e.get("type") == "spawn", 20, "spawn")
        if login_hit:
            T.log(f"[BOT] login: {dump_event(login_hit[1])}")
        if spawn_hit:
            T.log(f"[BOT] spawn: {dump_event(spawn_hit[1])}")
        if login_hit and spawn_hit:
            verdict["真实登录"] = (
                "PASS",
                f"mineflayer offline login ok; login@{login_hit[1].get('t')} spawn at {spawn_hit[1].get('position')}",
            )
        else:
            verdict["真实登录"] = ("FAIL", "login/spawn event missing")

        welcome = wait_event(
            lambda e: e.get("type") == "message" and "开始挑战" in str(e.get("text", "")),
            15, "welcome message",
        )
        if welcome:
            T.log(f"[BOT] welcome: {dump_event(welcome[1])}")

        # ---- 4. test preparation via RCON ----------------------------------
        rc(f"op {botname}")
        rc("scoreboard objectives remove e2e_kills")
        rc("scoreboard objectives add e2e_kills minecraft.killed:minecraft.zombie")
        rc(f"scoreboard players set {botname} e2e_kills 0")
        time.sleep(0.3)

        # ---- 5. /trigger ab_start ------------------------------------------
        T.log("-" * 78)
        T.log("[STEP] send /trigger ab_start set 1")
        base = len(events())
        send_bot("chat /trigger ab_start set 1")

        draft = wait_event(
            lambda e: e.get("type") == "message" and (
                "选择秘卷" in str(e.get("text", "")) or "点击 [ 选择 ]" in str(e.get("text", ""))
            ),
            12, "draft prompt chat", start=base,
        )
        title_ev = wait_event(
            lambda e: e.get("type") == "title" and e.get("kind") == "title" and "悬赏深渊" in str(e.get("text", "")),
            8, "title 悬赏深渊", start=base,
        )
        subtitle_ev = wait_event(
            lambda e: e.get("type") == "title" and e.get("kind") == "subtitle" and "选择一张起始秘卷" in str(e.get("text", "")),
            5, "subtitle 选择一张起始秘卷", start=base,
        )
        beacon_ev = wait_event(
            lambda e: e.get("type") == "sound" and "beacon.activate" in str(e.get("name", "")),
            5, "sound block.beacon.activate", start=base,
        )

        # collect all sound events after the trigger (immediately, no waiting)
        evs = events()
        sounds_after_start = [e for e in evs[base:] if e.get("type") == "sound"]
        title_after_start = [e for e in evs[base:] if e.get("type") == "title"]
        chats_after_start = [e for e in evs[base:] if e.get("type") == "message" and e.get("position") in ("system", "game_info")]

        if draft:
            T.log(f"[ASSERT chat] draft prompt: {dump_event(draft[1])}")
        if title_ev:
            T.log(f"[ASSERT title] {dump_event(title_ev[1])}")
        if subtitle_ev:
            T.log(f"[ASSERT subtitle] {dump_event(subtitle_ev[1])}")
        if beacon_ev:
            T.log(f"[ASSERT sound] {dump_event(beacon_ev[1])}")
        T.log(f"[INFO] sounds after start trigger: {[e.get('name') for e in sounds_after_start]}")
        T.log(f"[INFO] titles after start trigger: {[(e.get('kind'), e.get('text')) for e in title_after_start]}")

        raw_chat = raw_packet_index(base, "system_chat", "选择秘卷")
        raw_title = raw_packet_index(base, "set_title_text", "悬赏深渊")
        raw_sound = raw_packet_index(base, "sound_effect")
        key_section.append("raw system_chat (draft prompt) = " + (dump_event(raw_chat[1]) if raw_chat else "NOT SEEN"))
        key_section.append("raw set_title_text = " + (dump_event(raw_title[1]) if raw_title else "NOT SEEN"))
        key_section.append("raw sound_effect = " + (dump_event(raw_sound[1]) if raw_sound else "NOT SEEN"))

        if draft:
            verdict["聊天"] = (
                "PASS",
                f"system chat after trigger: {draft[1].get('text')}",
            )
        else:
            verdict["聊天"] = ("FAIL", "no draft/selection chat message after /trigger ab_start")

        sound_ok = bool(sounds_after_start) or bool(raw_packet_index(base, "sound_effect"))
        if sound_ok:
            names = sorted({str(e.get("name")) for e in sounds_after_start})
            verdict["音效"] = ("PASS", f"sound events after trigger: {names}" + ("" if sounds_after_start else " (raw sound_effect only)"))
        else:
            verdict["音效"] = ("FAIL", "no sound event after /trigger ab_start")

        # ---- 6. pick first card -> fight phase ------------------------------
        T.log("-" * 78)
        T.log("[STEP] send /trigger ab_pick1 set 1 (starts the fight)")
        pick_base = len(events())
        send_bot("chat /trigger ab_pick1 set 1")
        picked = wait_event(
            lambda e: e.get("type") == "message" and "获得秘卷" in str(e.get("text", "")),
            10, "picked card message", start=pick_base,
        )
        act_title = wait_event(
            lambda e: e.get("type") == "title" and "第一幕" in str(e.get("text", "")),
            10, "act title 第一幕", start=pick_base,
        )
        if picked:
            T.log(f"[ASSERT picked] {dump_event(picked[1])}")
        if act_title:
            T.log(f"[ASSERT act title] {dump_event(act_title[1])}")

        # Harness-only survival aid: the pick starts the fight and the pack spawns 3 real enemies
        # that kill an idle bot within ~7s. Resistance V makes the bot immune while the harness
        # runs the kill-attribution step. It does not touch #run ab_kills (alive-count based) nor
        # the vanilla kill statistic we assert on.
        rc(f"effect give {botname} minecraft:resistance 60 4 true")
        time.sleep(0.9)  # let the pack's run/tick_fighting fold the 3 spawned enemies into ab_alive_prev

        # baseline scores
        kills_before_txt = rc("scoreboard players get #run ab_kills")
        e2e_before_txt = rc(f"scoreboard players get {botname} e2e_kills")
        alive_before_txt = rc("scoreboard players get #run ab_alive_prev")
        kills_before = parse_score(kills_before_txt)
        e2e_before = parse_score(e2e_before_txt)
        alive_before = parse_score(alive_before_txt)
        T.log(f"[SCORES before] pack #run ab_kills={kills_before}  bot e2e_kills={e2e_before}  #run ab_alive_prev={alive_before} (expect 3)")

        st_base = len(events())
        send_bot("status")
        wait_event(lambda e: e.get("type") == "status", 5, "bot status", start=st_base)

        # ---- 7. summon 1 HP test enemy and let the bot kill it --------------
        T.log("-" * 78)
        T.log("[STEP] summon a 1 HP ab_enemy zombie next to the bot via RCON")
        summon_cmd = (
            f"execute at {botname} run summon minecraft:zombie ~1.2 ~ ~ "
            "{Tags:[\"ab_enemy\",\"ab_e2e\"],CustomName:'{\"text\":\"E2E-Target\"}',"
            "NoAI:1b,Silent:1b,PersistenceRequired:1b,Health:1f,"
            "Attributes:[{Name:\"generic.max_health\",Base:1.0d}]}"
        )
        rc(summon_cmd)
        time.sleep(1.0)  # let tick_fighting fold the new enemy into ab_alive_prev
        alive_with_target_txt = rc("scoreboard players get #run ab_alive_prev")
        alive_with_target = parse_score(alive_with_target_txt)
        T.log(f"[SCORES after summon] #run ab_alive_prev={alive_with_target} (was {alive_before})")

        if bot_proc.poll() is not None:
            raise RuntimeError(f"bot process exited before kill step (code {bot_proc.returncode})")
        attack_base = len(events())
        send_bot("attack zombie 9000")
        attack_end = wait_event(lambda e: e.get("type") == "attack_end", 14, "attack_end", start=attack_base)
        evs = events()
        for e in evs[attack_base:]:
            if e.get("type") in ("attack_start", "attack_target", "attack_swing", "attack_end", "attack_error", "entity_dead", "death"):
                T.log(f"[BOT] {dump_event(e)}")
        time.sleep(1.2)

        kills_after_txt = rc("scoreboard players get #run ab_kills")
        e2e_after_txt = rc(f"scoreboard players get {botname} e2e_kills")
        alive_after_txt = rc("scoreboard players get #run ab_alive_prev")
        target_left = rc("execute if entity @e[tag=ab_e2e]")
        hp_txt = rc(f"data get entity {botname} Health")
        kills_after = parse_score(kills_after_txt)
        e2e_after = parse_score(e2e_after_txt)
        alive_after = parse_score(alive_after_txt)
        T.log(f"[SCORES after kill] pack #run ab_kills={kills_after} (was {kills_before})  "
              f"bot e2e_kills={e2e_after} (was {e2e_before})  #run ab_alive_prev={alive_after} (was {alive_with_target})")

        attack_reason = attack_end[1].get("reason") if attack_end else None
        entity_dead_hit = any(
            e.get("type") == "entity_dead" and e.get("id") is not None for e in evs[attack_base:]
        )
        kill_ok = (
            kills_before is not None and kills_after is not None and kills_after > kills_before
            and e2e_before is not None and e2e_after is not None and e2e_after > e2e_before
        )
        if kill_ok and attack_reason in ("target_dead", "target_gone"):
            verdict["击杀归因"] = (
                "PASS",
                f"bot melee kill confirmed (attack_end={attack_reason}); pack #run ab_kills {kills_before}->{kills_after} (alive-count based), "
                f"vanilla minecraft.killed:minecraft.zombie {e2e_before}->{e2e_after} (credited to {botname}), "
                f"ab_alive_prev {alive_with_target}->{alive_after}",
            )
        elif kills_after is not None and kills_before is not None and kills_after > kills_before:
            verdict["击杀归因"] = (
                "FAIL",
                f"pack #run ab_kills rose {kills_before}->{kills_after}, but bot kill-stat {e2e_before}->{e2e_after} / attack_end={attack_reason}",
            )
        else:
            verdict["击杀归因"] = (
                "FAIL",
                f"attack_end={attack_reason}; pack #run ab_kills {kills_before}->{kills_after}; "
                f"bot e2e_kills {e2e_before}->{e2e_after}; alive {alive_with_target}->{alive_after}",
            )

        # actionbar (HUD): run/tick_hud emits `title @s actionbar ...` every 10 ticks while the run's
        # phase is 1. In 1.20.1 this is the dedicated `action_bar` clientbound packet (0x46), NOT
        # system_chat.isActionBar. By now it must have arrived at least once during the fight.
        abar = wait_event(
            lambda e: e.get("type") == "actionbar" and "第" in str(e.get("text", "")),
            3, "actionbar HUD (action_bar packet)", start=base,
        )
        if abar:
            T.log(f"[ASSERT actionbar] {dump_event(abar[1])}")
        raw_abar = None
        for i, e in enumerate(events()):
            if i >= base and e.get("type") == "raw_packet" and e.get("name") == "action_bar":
                raw_abar = (i, e)
                break
        key_section.append("raw action_bar = " + (dump_event(raw_abar[1]) if raw_abar else "NOT SEEN"))

        if title_ev and subtitle_ev and abar:
            verdict["title/actionbar"] = (
                "PASS",
                f"title={title_ev[1].get('text')!r}, subtitle={subtitle_ev[1].get('text')!r}, actionbar={abar[1].get('text')!r}",
            )
        elif title_ev and abar:
            verdict["title/actionbar"] = ("PASS", f"title={title_ev[1].get('text')!r}, actionbar={abar[1].get('text')!r}; subtitle missing")
        else:
            verdict["title/actionbar"] = (
                "FAIL",
                f"title_seen={bool(title_ev)} subtitle_seen={bool(subtitle_ev)} actionbar_seen={bool(abar)}",
            )

        all_sound_names = sorted({str(e.get("name")) for e in events() if e.get("type") == "sound" and e.get("name")})
        T.log(f"[INFO] distinct sound names after trigger: {all_sound_names}")
        key_section.append("distinct sound names (after trigger) = " + json.dumps(all_sound_names, ensure_ascii=False))

        # counts of interesting event types, for the report
        counts: dict[str, int] = {}
        for e in events():
            t = e.get("type", "?")
            if t == "raw_packet":
                t = "raw:" + str(e.get("name"))
            counts[t] = counts.get(t, 0) + 1
        T.log("[EVENT COUNTS] " + json.dumps(counts, ensure_ascii=False, sort_keys=True))
        key_section.append("event counts = " + json.dumps(counts, ensure_ascii=False, sort_keys=True))

    except Exception as e:
        T.log("!! EXCEPTION: " + f"{type(e).__name__}: {e}")
        T.log(traceback.format_exc())
        for k, (v, _why) in list(verdict.items()):
            if v == "未验证":
                verdict[k] = ("FAIL", f"aborted before verification: {type(e).__name__}")
    finally:
        # ---- cleanup: abandon the run, remove bot/test artifacts ------------
        T.log("-" * 78)
        T.log("[CLEANUP]")
        if bot_proc is not None and bot_proc.poll() is None and rcon is not None:
            try:
                evs = events()
                ab_base = len(evs)
                send_bot("chat /trigger ab_abandon set 1")
                left = wait_event(
                    lambda e: e.get("type") == "title" and "已离开深渊" in str(e.get("text", "")),
                    6, "abandon title", start=ab_base,
                )
                if left:
                    T.log(f"[CLEANUP] abandon title: {dump_event(left[1])}")
                rc_safe("execute if entity @e[tag=ab_enemy]")
                rc_safe(f"deop {botname}")
                rc_safe("scoreboard objectives remove e2e_kills")
                send_bot("quit")
                try:
                    bot_proc.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    T.log("[CLEANUP] bot did not exit after quit; killing")
                    bot_proc.kill()
            except Exception as e:
                T.log(f"[CLEANUP-ERR] {type(e).__name__}: {e}")
                try:
                    bot_proc.kill()
                except Exception:
                    pass
        elif bot_proc is not None and bot_proc.poll() is None:
            try:
                bot_proc.kill()
            except Exception:
                pass

        if rcon is not None:
            if started_by_us:
                try:
                    T.log("[CLEANUP] stopping the server we started via RCON 'stop'")
                    try:
                        rcon.command("stop")
                    except Exception:
                        pass
                except Exception as e:
                    T.log(f"[CLEANUP] stop command error: {e}")
            else:
                T.log("[CLEANUP] server was already running before this test -> left running")

        if started_by_us and server_proc is not None:
            try:
                server_proc.wait(timeout=90)
                T.log(f"[SERVER] stopped, exit code={server_proc.returncode}")
            except subprocess.TimeoutExpired:
                T.log("[SERVER] did not stop in 90s; terminating process")
                server_proc.terminate()
                try:
                    server_proc.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    server_proc.kill()
            T.log(f"[SERVER] port 25577 open after stop: {port_open(RCON_PORT)}")
        else:
            T.log(f"[SERVER] final state: still running={port_open(25567)} (not started by this test)" if not started_by_us else "")

        if rcon is not None:
            try:
                rcon.close()
            except Exception:
                pass
        for fh in (bot_out_fh, server_log_fh):
            try:
                if fh:
                    fh.close()
            except Exception:
                pass

        # ---- write evidence -------------------------------------------------
        lines: list[str] = []
        lines.append("Bounty Abyss — real-client E2E evidence (2026-12-28)")
        lines.append("=" * 78)
        lines.append(f"Run started: {started_at}")
        lines.append("Client: tools/bot-e2e/bot-e2e.mjs (mineflayer 4.39.1, Node " + os.popen("node --version").read().strip() + ")")
        lines.append("Target: Java 1.20.1 / protocol 763, offline auth, probe server port 25567, RCON 25577")
        world_name = read_level_name()
        world_pack = SERVER_DIR / world_name / "datapacks" / "bounty_abyss"
        pack_desc = "?"
        try:
            pack_desc = str(json.loads((world_pack / "pack.mcmeta").read_text(encoding="utf-8"))["pack"]["description"])
        except Exception:
            pass
        try:
            same_as_projects = dir_hash_map(world_pack) == dir_hash_map(ROOT / "projects" / "bounty-abyss" / "pack")
        except Exception:
            same_as_projects = None
        lines.append(
            f"Datapack under test: .tools/probe-server/{world_name}/datapacks/bounty_abyss "
            f"(pack.mcmeta description: {pack_desc}; byte-identical files to projects/bounty-abyss/pack: {same_as_projects})"
        )
        lines.append(f"Server started by this test: {started_by_us} (if False, an already-running server was reused and left running)")
        lines.append("")
        lines.append("VERDICT TABLE (判据 | 实测 | 结论)")
        lines.append("-" * 78)
        for k, (v, why) in verdict.items():
            lines.append(f"{k} | {why} | {v}")
        lines.append("")
        lines.append("KEY RAW PACKET / EVENT EXCERPTS")
        lines.append("-" * 78)
        lines.extend(key_section)
        lines.append("")
        lines.append("TRANSCRIPT (commands + outputs)")
        lines.append("-" * 78)
        lines.extend(T.lines)
        lines.append("")
        lines.append("FULL BOT EVENT LOG: " + str(events_path))
        lines.append("BOT STDOUT: " + str(bot_out_path))
        lines.append("SERVER CONSOLE LOG: " + str(server_log_path))
        lines.append("")
        if started_by_us:
            lines.append("Final server state: STOPPED by this test (RCON 'stop').")
        else:
            lines.append("Final server state: LEFT RUNNING (was already running before this test; port 25567/25577).")
        EVIDENCE_TXT.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"[EVIDENCE] wrote {EVIDENCE_TXT}", flush=True)

    return 0 if all(v == "PASS" for v, _ in verdict.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
