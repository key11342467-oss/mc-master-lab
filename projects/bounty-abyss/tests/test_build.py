#!/usr/bin/env python3
"""Offline invariant tests for Bounty Abyss (no Minecraft server needed).

Run:  python projects/bounty-abyss/tests/test_build.py
Covers:
  * JSON references (cards, bestiary, classes, skills, start draft)
  * balance caps promised in the design review
  * generated pack structure and a few load-bearing functions
  * forbidden 1.20.1 syntax (literal score comparisons in execute)
"""
from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("abyss_build", PROJECT / "tools" / "build.py")
mod = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(mod)

FAILS: list[str] = []


def check(cond: bool, label: str) -> None:
    print(("PASS: " if cond else "FAIL: ") + label)
    if not cond:
        FAILS.append(label)


def main() -> int:
    game = mod.load_game()
    cards = {c["id"]: c for c in game["cards"]}
    bestiary = game["bestiary"]
    skills = {s["id"]: s for s in game["skills"]}
    classes = {c["id"]: c for c in game["classes"]}

    check(game["release"] == "V1" and game["pack_format"] == 15, "V1 release metadata and pack_format 15")
    check(len(cards) == len(game["cards"]) == 16, f"16 unique cards (got {len(cards)})")
    check(all(c["max_level"] >= 1 for c in game["cards"]), "every card has max_level >= 1")
    check(all(c["key"] and c["desc"] for c in game["cards"]), "every card has a key and description")
    check(game["draft"]["slots"] == 3, "draft offers exactly 3 cards")
    check(all(cid in cards for cid in game["draft"]["start_fixed"]), "start_fixed only references existing cards")
    check(len(set(game["draft"]["start_fixed"])) == len(game["draft"]["start_fixed"]), "start_fixed has no duplicates")
    check(all(c in classes for c in range(1, 2)), "class 1 exists")
    for cid, cls in classes.items():
        check(cls["skill"] in skills, f"class {cid} skill exists")
        check(any(e["item"] == "minecraft:fishing_rod" for e in cls["kit"]), f"class {cid} has skill trigger item")
        check(all(e["item"] for e in cls["kit"]), f"class {cid} kit entries are complete")

    check(any(c["key"] in ("shock", "resonance", "shock_master") for c in cards.values()),
          "shockwave skill cards exist")
    for sk in skills.values():
        check(sk["cap_damage"] <= 10, f"skill {sk['key']} damage cap <= 10")
        check(sk["cap_radius"] <= 6, f"skill {sk['key']} radius cap <= 6")
        check(sk["min_cooldown"] >= 60, f"skill {sk['key']} minimum cooldown >= 60 ticks")
        total_dmg = sk["base_damage"] + sum(
            bonus * cards[int(cid)]["max_level"] for cid, bonus in sk["card_damage"].items())
        check(total_dmg >= sk["cap_damage"], f"skill {sk['key']} can reach its damage cap in config ({total_dmg} >= {sk['cap_damage']})")

    # all enemy references resolve
    refs: list[str] = []
    for act in game["acts"]:
        for st in act["stages"].values():
            refs += [s["enemy"] for s in st["spawns"]]
    for boss in game["bosses"]:
        refs += [a["enemy"] for a in boss.get("enrage", {}).get("adds", [])]
    check(all(r in bestiary for r in refs), f"all {len(refs)} enemy references resolve in bestiary")
    check({b["act"] for b in game["bosses"]} == {1, 2, 3}, "one boss for each of the 3 acts")
    check(len(game["acts"]) == 3 and all(len(a["stages"]) == 2 for a in game["acts"]),
          "3 acts x 2 normal stages + boss stage")
    check(all(b["hp"] > 0 and 0 <= (b.get("enrage", {}).get("threshold", 0)) < 1 for b in game["bosses"]),
          "boss HP and enrage thresholds are sane")
    check(game["player"]["heal_cost"] == 20 and game["player"]["reroll_cost"] == 5,
          "heal 20 / reroll 5 economy constants")

    files = mod.build_pack(game)
    funcs = [k for k in files if k.endswith(".mcfunction")]
    preds = [k for k in files if k.endswith(".json") and "/predicates/" in k]
    check("pack.mcmeta" in files and "data/minecraft/tags/functions/load.json" in files, "pack.meta and load tag exist")
    for required in ("load.mcfunction", "tick.mcfunction", "run/start.mcfunction", "run/open_draft.mcfunction",
                     "run/buy_heal.mcfunction", "arena/build.mcfunction", "finish/victory.mcfunction",
                     "run/cleanup.mcfunction", "run/next_act.mcfunction"):
        check(f"data/abyss/functions/{required}" in files, f"generated function {required}")
    check(len(funcs) >= 150 and len(preds) >= 15, f"generated pack size looks complete ({len(funcs)} funcs, {len(preds)} preds)")

    load = files["data/abyss/functions/load.mcfunction"]
    for objective in ("ab_gold", "ab_marks", "ab_heal_used", "ab_offer1", "ab_tmp", "ab_phase"):
        check(f"scoreboard objectives add {objective} " in load, f"load creates objective {objective}")

    bad_exec = re.compile(r"if score \S+ \S+ [<>]=? -?\d+")
    syntax_bad = []
    for name, text in files.items():
        if not name.endswith(".mcfunction"):
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            if bad_exec.search(line):
                syntax_bad.append(f"{name}:{lineno}: {line}")
    check(not syntax_bad, f"no literal-score comparisons in generated execute commands ({len(syntax_bad)} hits)")
    if syntax_bad:
        print("\n".join(syntax_bad[:10]))

    print(f"BUILD: {len(funcs)} functions, {len(preds)} predicates, {len(files)} files")
    print("RESULT:", "PASS" if not FAILS else f"FAIL ({len(FAILS)})")
    return 0 if not FAILS else 1


if __name__ == "__main__":
    raise SystemExit(main())
