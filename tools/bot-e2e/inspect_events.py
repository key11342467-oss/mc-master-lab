#!/usr/bin/env python3
"""Condensed timeline of evidence/bot-events.jsonl (skips noisy sound events).

Usage: python inspect_events.py [path-to-jsonl] [--all]
"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
path = Path(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else Path(__file__).parent / "evidence" / "bot-events.jsonl"
show_all = "--all" in sys.argv
evs = [json.loads(line) for line in path.open(encoding="utf-8") if line.strip()]
print("total events:", len(evs))
raw_titles = ("set_title_text", "set_title_subtitle", "system_chat", "profileless_chat", "clear_titles", "set_title_time")
for i, e in enumerate(evs):
    ts = e.get("t", "")[11:23]
    ty = e.get("type")
    if ty == "sound" and not show_all:
        continue
    if ty == "raw_packet":
        if show_all or e.get("name") in raw_titles:
            d = e.get("data") or {}
            c = d.get("content") or d.get("text")
            s = str(c)
            if len(s) > 130 and not show_all:
                s = s[:130] + "…"
            print(f"{i:4d} {ts} RAW {e.get('name')} ab={d.get('isActionBar')} :: {s}")
        continue
    if ty == "message":
        print(f"{i:4d} {ts} MSG[{e.get('position')}] {str(e.get('text'))[:130]}")
    elif ty == "title":
        print(f"{i:4d} {ts} TITLE[{e.get('kind')}] {e.get('text')}")
    elif ty in ("spawn", "respawn", "death", "login", "status", "attack_start", "attack_target", "attack_end",
                "attack_waiting", "attack_swing", "entity_spawn", "entity_dead", "actionbar", "chat", "send_chat",
                "kicked", "end", "error", "sound"):
        extra = {k: v for k, v in e.items() if k not in ("t", "type")}
        s = json.dumps(extra, ensure_ascii=False)
        print(f"{i:4d} {ts} {ty} {s[:500]}")
    elif ty not in ("config", "process_started", "title_times", "title_clear"):
        # entity_spawn used to overwrite "type" with the entity category (fixed in bot-e2e.mjs)
        print(f"{i:4d} {ts} OTHER({ty}) {json.dumps({k: v for k, v in e.items() if k not in ('t', 'type')}, ensure_ascii=False)[:300]}")
