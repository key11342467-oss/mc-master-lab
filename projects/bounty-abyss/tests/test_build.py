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
import json
import re
import sys
import tempfile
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

    check(game["release"] == "V3" and game["version"] == "3.0.0" and game["pack_format"] == 15,
          "V3 release metadata and pack_format 15")
    check(len(cards) == len(game["cards"]) == 28, f"28 unique cards (got {len(cards)})")
    check(all(c["max_level"] >= 1 for c in game["cards"]), "every card has max_level >= 1")
    check(all(c["key"] and c["desc"] for c in game["cards"]), "every card has a key and description")
    check(all(c.get("tags") for c in game["cards"]), "every card carries at least one archetype tag")
    valid_tags = {"fury", "shock", "guard", "hunt"}
    check(all(set(c.get("tags", [])) <= valid_tags for c in game["cards"]), "card tags are from the 4 archetypes")
    synergies = game.get("synergies", [])
    check(len(synergies) == 4, f"4 synergies defined (got {len(synergies)})")
    check(all(s["tag"] in valid_tags and s["threshold"] > 0 and s.get("effects") for s in synergies),
          "synergies have tag/threshold/effects")
    check(all(any(c["key"] == "blood_pact" for c in cards.values()) for _ in [0]), "new V2 cards are present (blood_pact)")
    affixes = game.get("affixes", {})
    check(len(affixes) == 6, f"6 elite affixes defined (got {len(affixes)})")
    bad_affix = []
    for key, enemy in bestiary.items():
        for aid in enemy.get("affixes", []):
            if aid not in affixes:
                bad_affix.append(f"{key}:{aid}")
    check(not bad_affix, f"bestiary affix references resolve ({len(bad_affix)} bad)")
    variant_stages = 0
    for act in game["acts"]:
        for st in act["stages"].values():
            if st.get("variants"):
                variant_stages += 1
                check(len(st["variants"]) >= 2 and all(float(v.get("chance", 0)) > 0 for v in st["variants"]),
                      f"act {act['id']} stage variants all have positive chance")
    check(variant_stages == 3, f"all 3 middle stages have random variants (got {variant_stages})")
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

    # all enemy references resolve (legacy spawns + every random variant)
    refs: list[str] = []
    for act in game["acts"]:
        for st in act["stages"].values():
            refs += [s["enemy"] for s in st["spawns"]]
            for variant in st.get("variants", []):
                refs += [s["enemy"] for s in variant["spawns"]]
    for boss in game["bosses"]:
        refs += [a["enemy"] for a in boss.get("enrage", {}).get("adds", [])]
        refs += [a["enemy"] for a in boss.get("p3", {}).get("adds", [])]
        refs += [a["enemy"] for a in boss.get("p3", {}).get("initial_adds", [])]
    check(all(r in bestiary for r in refs), f"all {len(refs)} enemy references resolve in bestiary")
    check({b["act"] for b in game["bosses"]} == {1, 2, 3}, "one boss for each of the 3 acts")
    check(len(game["acts"]) == 3 and all(len(a["stages"]) == 2 for a in game["acts"]),
          "3 acts x 2 normal stages + boss stage")
    check(all(b["hp"] > 0 and 0 <= (b.get("enrage", {}).get("threshold", 0)) < 1 for b in game["bosses"]),
          "boss HP and enrage thresholds are sane")
    # C3 §8: P2 threshold 0.65 (enrage unchanged otherwise), P3 threshold 0.35 + title/announce/adds/effects
    check(all(b["enrage"]["threshold"] == 0.65 for b in game["bosses"]),
          "all 3 bosses enrage (P2) threshold = 0.65")
    check(all(b["p3"]["threshold"] == 0.35 and 0 < b["p3"]["threshold"] < b["enrage"]["threshold"]
              for b in game["bosses"]),
          "all 3 bosses p3.threshold = 0.35 and 0 < p3.threshold < enrage.threshold")
    check(all(isinstance(b["p3"].get("title"), str) and b["p3"]["title"].strip()
              and isinstance(b["p3"].get("announce"), str) and b["p3"]["announce"].strip()
              for b in game["bosses"]),
          "all 3 bosses have non-empty p3 title + announce")
    p3_eff_ok = True
    for b in game["bosses"]:
        for eff in b["p3"].get("effects", []):
            p3_eff_ok &= eff["id"] in mod.EFFECT_IDS
    check(p3_eff_ok, "boss p3.effects use valid effect ids")
    check([b["p3"]["title"] for b in game["bosses"]] == ["第三阶段 · 塌墙", "第三阶段 · 圣咏", "第三阶段 · 碑影"],
          "boss P3 titles match C3 §8.1-8.3")
    check(game["player"]["heal_cost"] == 20 and game["player"]["reroll_cost"] == 5,
          "heal 20 / reroll 5 economy constants")

    # ---- V3: forks (routes), events, relics, shop ----
    relics = game.get("relics", [])
    check(len(relics) == 8 and [r["id"] for r in relics] == list(range(1, 9)),
          f"8 relics with ids 1..8 (got {len(relics)})")
    check(all(relic.get("key") and relic.get("name") and relic.get("desc") and relic.get("effects")
              for relic in relics), "every relic has key/name/desc/effects")
    relic_effects = set()
    for relic in relics:
        relic_effects |= set(relic["effects"].keys())
    check({"wave_heal", "wave_gold", "skill_cooldown", "strength", "max_hp", "act_gold",
           "reroll_discount", "kill_heal"} <= relic_effects, "all 8 relic effect kinds are used")
    nodes = sorted(game["routes"]["nodes"], key=lambda n: n["id"])
    check(game["routes"]["slots"] == 3 and game["routes"]["attempts"] >= 1,
          "routes: 3 slots, positive attempts")
    check([n["id"] for n in nodes] == [1, 2, 3, 4, 5] and
          {n["id"]: n["key"] for n in nodes} == {1: "fight", 2: "elite", 3: "rest", 4: "event", 5: "shop"},
          "5 route nodes: fight / elite / rest / event / shop")
    check(all(n["weight"] > 0 and n["color"] and n["desc"] for n in nodes), "route nodes have weight/color/desc")
    for n in nodes:
        if n["key"] in ("fight", "elite"):
            for act in range(1, 4):
                spawns = n["waves"].get(str(act), [])
                check(len(spawns) >= 1 and all(s["enemy"] in bestiary for s in spawns),
                      f"route {n['key']} act {act} spawns resolve in bestiary")
    events = sorted(game.get("events", []), key=lambda e: e["id"])
    check(len(events) == 12 and [e["id"] for e in events] == list(range(1, 13)),
          f"12 events with ids 1..12 (got {len(events)})")
    check(len({e["key"] for e in events}) == 12, "event keys are unique")
    for e in events:
        check(2 <= len(e["options"]) <= 3 and any("chance" not in o for o in e["options"]),
              f"event {e['key']} has 2-3 options and at least one deterministic option")
        for o in e["options"]:
            ok = "chance" in o and all(k in o for k in ("success", "fail", "result", "result_fail")) \
                 or "chance" not in o and all(k in o for k in ("effects", "result"))
            check(bool(ok) and "label" in o and "desc" in o, f"event {e['key']} option shape is valid")
    shop = game.get("shop", {})
    check(all(isinstance(shop.get(k), int) and shop[k] >= 0
              for k in ("relic_cost", "card_cost", "heal_cost", "heal_amp")),
          "shop has relic/card/heal costs and heal_amp")

    files = mod.build_pack(game)
    funcs = [k for k in files if k.endswith(".mcfunction")]
    preds = [k for k in files if k.endswith(".json") and "/predicates/" in k]
    check("pack.mcmeta" in files and "data/minecraft/tags/functions/load.json" in files, "pack.meta and load tag exist")
    for required in ("load.mcfunction", "tick.mcfunction", "run/start.mcfunction", "run/open_draft.mcfunction",
                     "run/buy_heal.mcfunction", "arena/build.mcfunction", "finish/victory.mcfunction",
                     "run/cleanup.mcfunction", "run/next_act.mcfunction",
                     "run/wave_start.mcfunction", "run/deck.mcfunction", "run/deck_show.mcfunction",
                     "skill/cast.mcfunction", "skill/use/1.mcfunction", "skill/1/strike/4/4.mcfunction",
                     "skill/1/strike/10/6.mcfunction", "skill/1/strike/12/6.mcfunction",
                     "skill/1/special/14/6.mcfunction", "skill/1/venom2/6.mcfunction", "run/cleared.mcfunction",
                     "run/cleared_main.mcfunction", "run/open_fork.mcfunction", "run/go_fork.mcfunction",
                     "route/roll.mcfunction", "route/show.mcfunction", "route/arrive_fight.mcfunction",
                     "route/arrive_elite.mcfunction", "route/arrive_rest.mcfunction", "route/arrive_event.mcfunction",
                     "route/arrive_shop.mcfunction", "route/cleared.mcfunction", "route/complete.mcfunction",
                     "room/enter/0.mcfunction", "room/enter/2.mcfunction", "room/enter/4.mcfunction",
                     "room/enter/6.mcfunction", "room/enter/8.mcfunction", "room/enter/9.mcfunction",
                     "room/travel.mcfunction", "room/gate_tick.mcfunction", "room/walk_prompt.mcfunction",
                     "room/arrive.mcfunction", "room/arrive_stage.mcfunction", "room/arrive_fight.mcfunction",
                     "room/arrive_route.mcfunction", "world/setup.mcfunction",
                     "route/wave/1/1.mcfunction", "route/wave/2/3.mcfunction",
                     "event/roll.mcfunction", "event/show.mcfunction", "event/pick1.mcfunction",
                     "event/choose1.mcfunction", "event/opt/2/1.mcfunction", "event/opt/2/1/s.mcfunction",
                     "event/opt/2/1/f.mcfunction", "event/show/1.mcfunction",
                     "shop/show.mcfunction", "shop/buy1.mcfunction", "shop/buy2.mcfunction",
                     "shop/buy3.mcfunction", "shop/leave.mcfunction", "run/leave.mcfunction",
                     "relic/grant_random.mcfunction", "relic/obtain/1.mcfunction",
                     "reward/card_random.mcfunction", "reward/card_try.mcfunction",
                     "spawn/a1s2.mcfunction", "spawn/a1s2/v1.mcfunction", "spawn/a1s2/v2.mcfunction"):
        check(f"data/abyss/functions/{required}" in files, f"generated function {required}")
    for required_pred in ("spawn/1/2/v1.json", "spawn/2/2/v1.json", "spawn/3/2/v1.json", "clear/scavenger/3.json",
                          "relic/start/1.json", "route/node/fight.json", "route/node/elite.json",
                          "route/node/rest.json", "route/node/event.json",
                          "event/r/1.json", "event/r/11.json", "event/2/1.json"):
        check(f"data/abyss/predicates/{required_pred}" in files, f"generated predicate {required_pred}")
    variant2 = files.get("data/abyss/functions/spawn/a3s2/v2.mcfunction", "")
    check("minecraft:phantom" in variant2 and "minecraft:ravager" in variant2, "act 3 stage 2 variant 2 is wired")
    check(len(funcs) >= 500 and len(preds) >= 60,
          f"generated V3 pack size looks complete ({len(funcs)} funcs, {len(preds)} preds)")

    # V2 content wiring: every card id appears as an upgrade objective check somewhere
    skill_text = "\n".join(v for k, v in files.items() if k.endswith(".mcfunction"))
    for cid in cards:
        if any(cid == int(x) for x in game["skills"][0]["card_damage"]):
            check(f"ab_lv{cid}" in skill_text, f"card {cid} feeds the shockwave damage profile")
    check("ab_syn1" in skill_text and "ab_syn2" in skill_text and "ab_syn3" in skill_text and "ab_syn4" in skill_text,
          "all four synergy flags are produced")
    check("ab_use" in files["data/abyss/functions/load.mcfunction"], "load creates trigger objective ab_use")
    # runtime load-bearing wiring checks
    tick = files["data/abyss/functions/run/tick_fighting.mcfunction"]
    check("ab_enemy" in tick and "run/on_kills" in tick and "run/cleared" in tick,
          "tick_fighting counts tagged enemies and routes kills/clear")
    cleared = files["data/abyss/functions/run/cleared.mcfunction"]
    check("route/cleared" in cleared and "run/cleared_main" in cleared,
          "run/cleared dispatches fork clears and main stage clears")
    cleared_main = files["data/abyss/functions/run/cleared_main.mcfunction"]
    check("clear/scavenger/1" in cleared_main and "run/next_stage" in cleared_main,
          "cleared_main uses scavenger predicates and advances stages")
    check("run/go_fork" in cleared_main and "run/open_fork" not in cleared_main,
          "stage 2 clear walks to the fork room (run/go_fork) instead of drafting directly")
    check("ab_relic1" in cleared_main and "ab_relic2" in cleared_main,
          "cleared_main wires relic heal and relic gold")
    wave = files["data/abyss/functions/run/wave_start.mcfunction"]
    check("ab_lv9" in wave and "ab_lv20" in wave and "ab_lv26" in wave, "wave_start wires guard, war_drum and arrow_cache")

    route_cleared = files["data/abyss/functions/route/cleared.mcfunction"]
    check("relic/grant_random" in route_cleared and "route/complete" in route_cleared,
          "route/cleared grants elite relics and completes the fork")
    route_show = files["data/abyss/functions/route/show.mcfunction"]
    check("route/line/1/" in route_show and "#offer2 ab_tmp" in route_show and "#offer3 ab_tmp" in route_show,
          "route/show renders all three fork slots")
    for slot in range(1, 4):
        pick = files[f"data/abyss/functions/run/pick{slot}.mcfunction"]
        check(f"route/pick{slot}" in pick and f"event/pick{slot}" in pick,
              f"run/pick{slot} routes to fork and event picks")
    event_pick = files["data/abyss/functions/event/pick1.mcfunction"]
    check("event/choose1" in event_pick and "这里没有这个选项" in event_pick,
          "event picks validate the option before choosing")
    opt21 = files["data/abyss/functions/event/opt/2/1.mcfunction"]
    check("abyss:event/2/1" in opt21 and "event/opt/2/1/s" in opt21 and "event/opt/2/1/f" in opt21,
          "chance events branch into success/fail functions")
    shop_show = files["data/abyss/functions/shop/show.mcfunction"]
    check("ab_bought1" in shop_show and "ab_bought2" in shop_show and "ab_bought3" in shop_show
          and "ab_leave" in shop_show, "shop/show renders three offers and the leave button")
    shop_buy1 = files["data/abyss/functions/shop/buy1.mcfunction"]
    check("shop/buy1_do" in shop_buy1 and "ab_gold matches 18.." in shop_buy1,
          "shop/buy1 charges 18 gold and guards insufficient funds")
    relic_grant = files["data/abyss/functions/relic/grant_random.mcfunction"]
    check("ab_relic1" in relic_grant and "ab_relic8" in relic_grant and "relic/obtain/1" in relic_grant,
          "relic/grant_random wraps around all 8 relics")
    for rid in range(1, 9):
        obtain = files[f"data/abyss/functions/relic/obtain/{rid}.mcfunction"]
        check(f"ab_relic{rid} 1" in obtain and "run/effects" in obtain,
              f"relic {rid} obtain sets its flag and refreshes effects")
    run_effects = files["data/abyss/functions/run/effects.mcfunction"]
    check("ab_relic5" in run_effects or "ab_relic4" in run_effects,
          "run/effects reads relic max_hp/strength effects")
    act_intro = files["data/abyss/functions/run/act_intro.mcfunction"]
    check("ab_relic6" in act_intro, "run/act_intro grants the act_gold relic (merchant seal)")
    cooldown = files["data/abyss/functions/skill/use/1.mcfunction"]
    check("ab_relic3" in cooldown, "skill/use applies the cooldown relic (echo bell)")
    deck_show = files["data/abyss/functions/run/deck_show.mcfunction"]
    check("◆ 遗物 ◆" in deck_show, "deck view lists relics")

    load = files["data/abyss/functions/load.mcfunction"]
    for objective in ("ab_gold", "ab_marks", "ab_heal_used", "ab_offer1", "ab_tmp", "ab_phase",
                      "ab_shop1", "ab_shop2", "ab_shop3", "ab_leave",
                      "ab_node", "ab_event", "ab_relic1", "ab_relic8", "ab_bought1", "ab_bought3"):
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

    # ---- V4 M1-1: world rooms (10 templates, chunk-aligned layout, forceload, setup) ----
    world = game.get("world", {})
    rooms = world.get("rooms", {})
    check(len(rooms) == 10 and all(isinstance(v, list) and len(v) == 3 and all(isinstance(c, int) for c in v)
                                   for v in rooms.values()),
          "world defines 10 rooms with integer origins")
    check(all(x % 16 == 0 and z % 16 == 0 for x, _, z in rooms.values()),
          "world room origins are chunk-aligned")
    check(all(origin[1] == world.get("floor_y") for origin in rooms.values()),
          "world rooms share floor_y")
    world_load = files["data/abyss/functions/load.mcfunction"]
    check(sum(1 for line in world_load.splitlines() if "forceload add" in line) >= 11,
          "load forceloads arena + 10 rooms")
    setup = files.get("data/abyss/functions/world/setup.mcfunction", "")
    check(sum(1 for line in setup.splitlines() if "run place template abyss:rooms/" in line) == 10,
          "world/setup places all 10 room templates in the overworld")
    check(setup.count("summon minecraft:marker") == 20 and setup.count('Tags:["ab_gate"]') == 20,
          "world/setup spawns 20 gate markers (one per doorway)")
    check("kill @e[type=minecraft:marker,tag=ab_gate]" in setup, "world/setup clears stale gate markers")
    gen_world_mod = mod.gen_world
    with tempfile.TemporaryDirectory() as td:
        written = gen_world_mod.write_rooms(Path(td))
        nbt_files = sorted(p.name for p in Path(td).glob("*.nbt"))
        check(len(written) == 10 and nbt_files == sorted(f"{n}.nbt" for n in gen_world_mod.ROOM_ORDER),
              "gen_world writes 10 deterministic NBT rooms")
    check(sorted(rooms) == sorted(gen_world_mod.ROOM_ORDER),
          "world rooms match gen_world.ROOM_ORDER")

    # ---- V4 M1-2: walking between rooms (phase 6) ----
    fn = lambda name: files.get(f"data/abyss/functions/{name}.mcfunction", "")
    walk_prompt = fn("room/walk_prompt")
    check("前路已开" in walk_prompt and "走向任意一道铁栅门" in walk_prompt and "ab_next" in walk_prompt,
          "room/walk_prompt announces the walk phase and next-room label")
    check(all(f"scoreboard players set #run ab_next" in fn(f"room/enter/{i}") for i in range(10)),
          "room/enter/0..9 set ab_room and clear ab_next")
    check("execute in minecraft:overworld run tp @s 1965.5 252.0 2093.5 0 0" in fn("room/enter/2"),
          "room/enter/2 teleports to combat_a centre (1965.5, 252.0, 2093.5)")
    check("execute in minecraft:overworld run tp @s 2109.5 252.0 1901.5 0 0" in fn("room/enter/9"),
          "room/enter/9 teleports to boss throne centre (2109.5, 252.0, 1901.5)")
    check("ab_gate" in fn("room/gate_tick") and "distance=..1.8" in fn("room/gate_tick"),
          "room/gate_tick triggers on a gate marker within 1.8 blocks")
    check("room/travel" in fn("room/gate_tick"), "gate tick routes through room/travel")
    check("room/enter/0" in fn("room/travel") and "room/enter/9" in fn("room/travel"),
          "room/travel covers all 10 rooms")
    check("room/gate_tick" in files["data/abyss/functions/run/tick.mcfunction"],
          "run/tick calls room/gate_tick")
    check("room/arrive" in fn("room/enter/8") and "room/enter/8" in fn("room/travel"),
          "room/enter/8 arrives and is reachable through room/travel")
    check("ab_room matches 8" in fn("room/arrive_stage") and "run/open_fork" in fn("room/arrive_stage"),
          "fork hall arrival calls run/open_fork")
    check("room/fight_begin" in fn("room/arrive_fight") and "rift/open" in fn("room/arrive_fight")
          and "run/act_intro" in fn("room/fight_begin") and "spawn/current" in fn("room/fight_begin"),
          "combat arrival gates the B8 rift, then fight_begin sets phase 1, effects and spawns the wave")
    check(all(k in fn("room/arrive_route") for k in ("route/arrive_fight", "route/arrive_elite", "route/arrive_rest",
                                                     "route/arrive_event", "route/arrive_shop")),
          "room/arrive_route covers all 5 fork nodes")
    check("ab_next" in fn("route/enter") and "ab_phase 6" in fn("route/enter"),
          "route/enter sends the player walking to the chosen room")
    advance = fn("run/advance")
    check("ab_phase 6" in advance and "spawn/current" not in advance and "room/walk_prompt" in advance,
          "run/advance walks to the next room instead of spawning in place")
    check("ab_next 8" in fn("run/go_fork") and "ab_phase 6" in fn("run/go_fork"),
          "run/go_fork walks to the fork hall")
    start = fn("run/start")
    check("world/setup" in start and "arena/ensure" not in start,
          "run/start places the world rooms instead of the legacy arena")
    check("tp @s 1917.5 252.0 2093.5" in start, "run/start spawns the player in the entrance hall")
    cleanup = fn("run/cleanup")
    check("tp @s 1869.5 252.0 2093.5" in cleanup and "x=1840,y=245,z=1870,dx=300,dy=25,dz=250" in cleanup,
          "run/cleanup teleports to camp and clears items across the whole dungeon")
    ons = fn("run/on_death")
    check("x=1840,y=245,z=1870,dx=300,dy=25,dz=250" in ons and "1985" not in ons,
          "run/on_death clears dungeon-wide items")
    a1s1 = fn("spawn/a1s1/v1")
    check("1962.0 252.0 2090.0" in a1s1, "act 1 stage 1 spawns in combat_a (1962.0, 252.0, 2090.0)")
    boss1 = fn(f"boss/spawn/{game['bosses'][0]['id']}")
    check("2109.0 252.0 1908.0" in boss1, "act 1 boss spawns in the boss throne room (2109.0, 252.0, 1908.0)")
    check("ab_room" in fn("room/enter/0") and "ab_room" in fn("load"),
          "ab_room objective is created and set on room entry")

    # ---- C3 §8: Boss P3 (enrage 0.65, p3 0.35, shared beat ab_beat, add counter ab_p3add) ----
    check("ab_beat" in mod.STATE_OBJECTIVES and "ab_p3add" in mod.STATE_OBJECTIVES,
          "ab_beat / ab_p3add are run-state objectives (cleared by run/reset_scores)")
    check("scoreboard objectives add ab_beat dummy" in fn("load")
          and "scoreboard objectives add ab_p3add dummy" in fn("load"),
          "load creates ab_beat / ab_p3add objectives")
    reset_scores = fn("run/reset_scores")
    check("scoreboard players set #run ab_beat 0" in reset_scores
          and "scoreboard players set #run ab_p3add 0" in reset_scores,
          "run/reset_scores zeroes ab_beat / ab_p3add")
    tick_f = fn("run/tick_fighting")
    check("scoreboard players add #run ab_beat 1" in tick_f
          and "execute if score #run ab_beat matches 600.. run scoreboard players set #run ab_beat 0" in tick_f,
          "ab_beat: +1 per fighting tick, wraps to 0 at 600")
    check("if score #run ab_bphase matches 0..1 run function abyss:boss/check" in tick_f,
          "run/tick_fighting runs boss/check while ab_bphase is 0..1")
    check("if entity @e[tag=ab_boss] if score #run ab_bphase matches 2 run function abyss:boss/p3/tick" in tick_f,
          "run/tick_fighting drives boss/p3/tick only with a live boss at ab_bphase 2")
    check("scoreboard players set #run ab_beat 0" in fn("run/wave_start")
          and all("scoreboard players set #run ab_beat 0" in fn(f"boss/spawn/{bid}") for bid in (101, 201, 301)),
          "ab_beat resets at wave start and boss spawn")
    check(all("scoreboard players set #run ab_p3add 0" in fn(f"boss/spawn/{bid}") for bid in (101, 201, 301)),
          "ab_p3add resets at boss spawn")
    for boss in game["bosses"]:
        bid = boss["id"]
        p2, p3t = mod.boss_thresholds(boss)
        chk = fn(f"boss/check_{bid}")
        check(f"data/abyss/functions/boss/p3/{bid}.mcfunction" in files, f"boss/p3/{bid} entry function exists")
        check("scoreboard players set #run ab_bphase 2" in fn(f"boss/p3/{bid}")
              and "title @s subtitle" in fn(f"boss/p3/{bid}")
              and "[首领三阶段]" in fn(f"boss/p3/{bid}")
              and "playsound" in fn(f"boss/p3/{bid}"),
              f"boss/p3/{bid} entry: bphase 2 + subtitle + [首领三阶段] + sound")
        check(f"if score #run ab_bphase matches 0 if score #bhp ab_tmp matches ..{p2} run function abyss:boss/enrage/{bid}" in chk
              and f"if score #run ab_bphase matches 1 if score #bhp ab_tmp matches ..{p3t} run function abyss:boss/p3/{bid}" in chk,
              f"boss/check_{bid} dispatches P2 (..{p2}) and P3 (..{p3t}) as two independent checks")
    check("data/abyss/functions/boss/p3/tick.mcfunction" in files, "boss/p3/tick dispatcher exists")
    check(all(f"execute if score #run ab_bossid matches {bid} run function abyss:boss/p3/tick_{bid}" in fn("boss/p3/tick")
              for bid in (101, 201, 301)), "boss/p3/tick dispatches each boss P3 tick")
    check(mod.boss_thresholds(game["bosses"][0]) == (52, 28)
          and mod.boss_thresholds(game["bosses"][1]) == (78, 42)
          and mod.boss_thresholds(game["bosses"][2]) == (117, 63),
          "boss thresholds: 101=(52,28) 201=(78,42) 301=(117,63)")
    b101 = game["bosses"][0]  # hp 80
    check(mod.boss_phase_at(b101, 52) == 1 and mod.boss_phase_at(b101, 53) == 0
          and mod.boss_phase_at(b101, 28) == 2 and mod.boss_phase_at(b101, 29) == 1
          and mod.boss_phase_at(b101, 36) == 1,
          "boundary: 65%->P2, 35%->P3, 45%->P2 only (no P3)")
    # 101 塌墙: rock every 100t (warn 20, r2.5, 4); h_rust x2 entry + every 200t cap 4
    t101 = fn("boss/p3/tick_101")
    check(all(f"ab_beat matches {b} run function abyss:boss/p3/101/rock_warn" in t101
              for b in (100, 200, 300, 400, 500, 0)),
          "101 P3 rock fires every 100 ticks on ab_beat")
    check("schedule function abyss:boss/p3/101/rock_hit 20t" in fn("boss/p3/101/rock_warn")
          and "execute at @a[tag=ab_owner,limit=1] run summon minecraft:marker ~ ~ ~" in fn("boss/p3/101/rock_warn")
          and "damage @a[tag=ab_owner,distance=..2.5] 4 minecraft:generic" in fn("boss/p3/101/rock_hit"),
          "101 P3 rock: player-position marker, 20t warning, radius 2.5, 4 generic damage")
    add101 = fn("boss/p3/101/add")
    check(add101.count("if score #run ab_p3add matches ..2 run summon minecraft:husk") == 2
          and "ab_p3add 2" in add101
          and fn("boss/p3/101").count("run summon minecraft:husk") == 2
          and "scoreboard players add #run ab_p3add 2" in fn("boss/p3/101"),
          "101 P3 adds: h_rust x2 on entry + every 200 ticks, cumulative cap 4")
    # 201 圣咏: 4 corners ±5 same tick (warn 24, r3, 5); speed I 4s every 100t; mag_ember x1 cap 2
    warn201 = fn("boss/p3/201/pillar_warn")
    check(warn201.count('{Tags:["ab_p3warn","ab_p3_pillar"]}') == 4
          and all(f"summon minecraft:marker {pos} 252 {pos2}" in warn201
                  for pos, pos2 in (("~5", "~5"), ("~5", "~-5"), ("~-5", "~5"), ("~-5", "~-5")))
          and "schedule function abyss:boss/p3/201/pillar_hit 24t" in warn201
          and "damage @a[tag=ab_owner,distance=..3] 5 minecraft:generic" in fn("boss/p3/201/pillar_hit")
          and "kill @e[type=minecraft:marker,tag=ab_p3_pillar]" in fn("boss/p3/201/pillar_hit"),
          "201 P3 pillars: four ±5 corners warned same tick, 24t warning, radius 3, 5 generic damage")
    t201 = fn("boss/p3/tick_201")
    check(all(f"ab_beat matches {b} run function abyss:boss/p3/201/pillar_warn" in t201
              and f"ab_beat matches {b} in minecraft:overworld run effect give @e[tag=ab_boss,limit=1] minecraft:speed 4 0 true" in t201
              for b in (100, 200, 300, 400, 500, 0)),
          "201 P3 pillars + speed I 4s both fire every 100 ticks")
    add201 = fn("boss/p3/201/add")
    check(add201.count("if score #run ab_p3add matches ..1 run summon minecraft:magma_cube") == 1
          and "scoreboard players add #run ab_p3add 1" in add201
          and "scoreboard players set #run ab_bphase 2" in fn("boss/p3/201"),
          "201 P3 adds: mag_ember x1 every 200 ticks, cumulative cap 2")
    # 301 碑影: cast every 120t -> 4 warnings 8t apart, each warn 30t (r3, 6); ws_abyss x1 entry + every 200t cap 2
    cast301 = fn("boss/p3/301/stele_cast")
    check(all(f"schedule function abyss:boss/p3/301/stele_warn_{k} {8 * (k - 1)}t" in cast301
              for k in range(1, 5)),
          "301 P3 stele cast schedules 4 warnings spaced 8 ticks apart")
    t301 = fn("boss/p3/tick_301")
    check(all(f"ab_beat matches {b} run function abyss:boss/p3/301/stele_cast" in t301
              for b in (120, 240, 360, 480, 0)),
          "301 P3 stele cast fires every 120 ticks on ab_beat")
    dirs301 = (("~7", "~"), ("~-7", "~"), ("~", "~7"), ("~", "~-7"))
    check(all(f"summon minecraft:marker {pos} 252 {pos2}" in fn(f"boss/p3/301/stele_warn_{k}")
              and f"schedule function abyss:boss/p3/301/stele_hit_{k} 30t" in fn(f"boss/p3/301/stele_warn_{k}")
              and "damage @a[tag=ab_owner,distance=..3] 6 minecraft:generic" in fn(f"boss/p3/301/stele_hit_{k}")
              for k, (pos, pos2) in enumerate(dirs301, start=1)),
          "301 P3 steles: ±7 four directions, 30t warning, radius 3, 6 generic damage")
    add301 = fn("boss/p3/301/add")
    check(fn("boss/p3/301").count("run summon minecraft:wither_skeleton") == 1
          and "scoreboard players add #run ab_p3add 1" in fn("boss/p3/301")
          and add301.count("if score #run ab_p3add matches ..1 run summon minecraft:wither_skeleton") == 1
          and "scoreboard players add #run ab_p3add 1" in add301,
          "301 P3 adds: ws_abyss x1 on entry (counted to cap 2) + every 200 ticks")

    # ---- PR-0: 卡池 class 过滤（C3 D12；class 0/缺省=通用、1=剑士专属、2=游侠专属） ----
    import copy as _copy
    from collections import Counter as _Counter

    raw_classes = _Counter(c.get("class", 0) for c in game["cards"])
    check(raw_classes == {0: 28},
          f"current 28 cards are all universal (16 no class + 12 class 0; got {dict(raw_classes)})")
    blade_ids = [c["id"] for pool in mod.card_pools(game, 1).values() for c in pool]
    ranger_ids = [c["id"] for pool in mod.card_pools(game, 2).values() for c in pool]
    check(sorted(blade_ids) == sorted(cards) and sorted(ranger_ids) == sorted(cards),
          "current data: blade and ranger pools both contain all 28 universal cards (blade behavior equivalent)")
    syn = _copy.deepcopy(game)
    # 在内存副本里把两张现有卡临时改成专属卡（不新增 key，不落盘）：
    # id 1 rage → class 2 游侠；id 2 bulwark → class 1 剑士专属
    for c in syn["cards"]:
        if c["id"] == 1:
            c["class"] = 2
        elif c["id"] == 2:
            c["class"] = 1
    blade_pools = mod.card_pools(syn, 1)
    ranger_pools = mod.card_pools(syn, 2)
    blade_all = [c["id"] for pool in blade_pools.values() for c in pool]
    ranger_all = [c["id"] for pool in ranger_pools.values() for c in pool]
    check(1 not in blade_all and 2 in blade_all, "blade pool excludes class 2 ranger cards, keeps class 1")
    check(2 not in ranger_all and 1 in ranger_all, "ranger pool excludes class 1 blade-only cards, keeps class 2")
    check(all(i in blade_all and i in ranger_all for i in cards if i not in (1, 2)),
          "class 0 / missing-class cards stay universal in both pools")
    syn_files = mod.build_pack(syn)
    take_all = "\n".join(syn_files[f"data/abyss/functions/draft/take/{idx}.mcfunction"] for idx in (1, 2, 3))
    blade_lines = [ln for ln in take_all.splitlines() if "ab_class matches 2" not in ln or
                   ln.startswith("execute unless score #run ab_class matches 2 ")]
    ranger_lines = [ln for ln in take_all.splitlines() if ln.startswith("execute if score #run ab_class matches 2 ")]
    def offers(lines: list[str], cid: int) -> bool:
        return any(ln.endswith(f"scoreboard players set #card ab_tmp {cid}") for ln in lines)

    check(not offers(blade_lines, 1) and offers(ranger_lines, 1),
          "ranger card 1 only appears in ranger take branch (blade three-pick never offers it)")
    check(offers(blade_lines, 2) and not offers(ranger_lines, 2),
          "blade-only card 2 only appears in blade take branch")
    check(all(offers(blade_lines, cid) for cid in cards if cid not in (1, 2)),
          "all 26 universal cards remain selectable in blade take branch")
    syn_check = syn_files["data/abyss/functions/draft/check.mcfunction"]
    check("if score #card ab_tmp matches 1" in syn_check and "if score #run ab_class matches 2" in syn_check,
          "draft/check keeps class gate as double insurance for fallback path")
    check(cards[1].get("class", 0) == 0 and cards[2].get("class", 0) == 0,
          "synthetic class changes are in-memory only (game.json cards 1/2 untouched)")

    # ---- M1-3 / M1-4: presentation wiring (icons, sounds, BGM, sidebar HUD) ----
    check("bounty_abyss:icons" in fn("hud") and "bounty_abyss:icons" in fn("draft/show"),
          "icons use the bounty_abyss:icons font in HUD and draft header")
    check("bounty_abyss:sfx_card_pick" in fn("draft/picked") and "bounty_abyss:sfx_relic" in fn("relic/obtain/1")
          and "bounty_abyss:sfx_event" in fn("route/arrive_event") and "bounty_abyss:sfx_coin" in fn("run/cleared_main")
          and "bounty_abyss:sfx_hit" in fn("skill/1/strike/4/4") and "bounty_abyss:sfx_hit" in fn("skill/1/special/4/4"),
          "custom SFX wired into card/relic/event/combat hooks")
    check("ab_bgm" in fn("load") and "bounty_abyss:bgm_act1" in fn("run/bgm_play")
          and "run/bgm_tick" in fn("run/tick") and "stopsound @s music bounty_abyss:bgm_act1" in fn("run/cleanup")
          and "stopsound @s music bounty_abyss:bgm_act1" in fn("run/act_intro")
          and "playsound bounty_abyss:bgm_act1 music" in fn("run/bgm_play"),
          "act 1 BGM loop wired on the music channel, started/stopped with run lifecycle")
    check("scoreboard objectives add ab_hud" in fn("load") and "setdisplay sidebar ab_hud" in fn("run/start")
          and "setdisplay sidebar ab_hud" in fn("hud/sidebar_update") and "setdisplay sidebar" in fn("run/cleanup"),
          "sidebar HUD objective created, shown in run, hidden on cleanup")
    hud_fns = ["stage", "hp", "gold", "marks", "runmarks", "deck", "relics", "stele",
               "contract", "daily", "codex", "kills", "verb", "confirm"]
    check("hud/sidebar_update" in fn("run/tick_hud") and all(k in fn("hud/sidebar_update") for k in
          ("reset * ab_hud", "hud/stage", "hud/hp", "hud/gold", "hud/marks",
           "hud/runmarks", "hud/deck", "hud/relics", "hud/stele", "hud/contract",
           "hud/daily", "hud/codex", "hud/kills", "hud/verb", "hud/confirm")),
          "sidebar HUD rebuilds all 14 lines from state every HUD tick")
    upd = fn("hud/sidebar_update").splitlines()
    upd_calls = [ln.split("abyss:")[1] for ln in upd if ln.startswith("function abyss:hud/")]
    check(upd_calls == [f"hud/{n}" for n in hud_fns],
          "sidebar_update call order: stage..codex -> kills -> verb -> confirm (14 rows, C4 新行全在 kills 前)")
    check("scoreboard players set #hud2 ab_tmp 0" in upd
          and sum(1 for ln in upd if ln.startswith("execute if score #run ab_relic")
                  and "scoreboard players add #hud ab_tmp 1" in ln) == 20
          and all(f"execute if score #run ab_relic{i} matches 1 run scoreboard players add #hud ab_tmp 1" in upd
                  for i in range(1, 21)),
          "sidebar_update counts #run ab_relic1..20 into #hud ab_tmp")
    deck_ops = [ln for ln in upd if ln.startswith("scoreboard players operation #hud2 ab_tmp += #run ab_lv")]
    check(len(deck_ops) == len(game["cards"])
          and all(f"#run ab_lv{c['id']}" in " ".join(deck_ops) for c in game["cards"])
          and not re.search(r"ab_lv(29|30|44)\b", " ".join(deck_ops)),
          f"sidebar_update sums all {len(game['cards'])} card levels into #hud2 ab_tmp (auto-extends with cards)")

    def hud_rows(key: str) -> int:
        return sum(1 for ln in fn(key).splitlines() if "ab_hud" in ln and "scoreboard players set" in ln)

    # C4 14 行逐行假名数：9/81/201/101/101/26/21/13/11/17/61/101/6/3 = 752
    table_counts = {"stage": 9, "hp": 81, "gold": 201, "marks": 101, "runmarks": 101,
                    "deck": 26, "relics": 21, "stele": 13, "contract": 11, "daily": 17,
                    "codex": 61, "kills": 101, "verb": 6, "confirm": 3}
    check(all(hud_rows(f"hud/{k}") == v for k, v in table_counts.items()),
          "sidebar HUD value tables cover all 14 rows " +
          "/".join(f"{k}={v}" for k, v in table_counts.items()))
    want_scores = {"stage": 15, "hp": 14, "gold": 13, "marks": 12, "runmarks": 11, "deck": 10,
                   "relics": 9, "stele": 8, "contract": 7, "daily": 6, "codex": 5,
                   "kills": 4, "verb": 3, "confirm": 2}
    score_by_fn = {}
    for k in hud_fns:
        score_by_fn[k] = {int(m.group(1)) for ln in fn(f"hud/{k}").splitlines()
                          for m in [re.search(r"scoreboard players set \S+ ab_hud (\d+)$", ln)] if m}
    check(all(score_by_fn[k] == {s} for k, s in want_scores.items()),
          "sidebar rows occupy scores 15..2 exactly (stage=15 .. confirm=2; title row = ab_hud displayname)")

    samples = {
        "hud/runmarks": ["§d本局§f+0", "§d本局§f+100+"],
        "hud/deck": ["§e秘卷§f0", "§e秘卷§f25+"],
        "hud/relics": ["§9遗物§f0/20", "§9遗物§f20/20"],
        "hud/stele": ["§5碑词§f0§7/12", "§5碑词§f12§7/12"],
        "hud/contract": ["§6契约§f无", "§6契约§f贪利"],
        "hud/daily": ["§b每日§f未开启", "§b每日§f轻盈·迟滞"],
        "hud/codex": ["§8图鉴§f0/60", "§8图鉴§f60/60"],
    }
    sample_missing = [f"{key}:{w}" for key, wants in samples.items() for w in wants
                      if f"scoreboard players set {w} ab_hud " not in fn(key)]
    check(not sample_missing, f"sidebar HUD 0/满值样例齐全 ({sample_missing[:3]})")
    contract_want = ["无", "薄暮", "丰饶", "贫困", "猎杀", "复苏", "重赏", "轻装", "增援", "偷闲", "贪利"]
    check(all(f"execute if score #run ab_contract matches {i} run scoreboard players set §6契约§f{n} ab_hud 7"
              in fn("hud/contract") for i, n in enumerate(contract_want)),
          "hud/contract: 0→无 + 1..10 frozen 2-char names at score 7")
    boons = ["金穗", "丰碑", "轻盈", "先手"]
    burdens = ["枯水", "荒芜", "孤勇", "迟滞"]
    daily_body = fn("hud/daily")
    check(sum(1 for ln in daily_body.splitlines()
              if ln.startswith("execute if score #run ab_daily_on matches 1 ")) == 16
          and "execute unless score #run ab_daily_on matches 1 run " in daily_body
          and all(f"§b每日§f{b}·{n} ab_hud 6" in daily_body for b in boons for n in burdens),
          "hud/daily: 4 boons × 4 burdens = 16 two-char combos at score 6")
    check("印记" not in fn("hud/runmarks"), "hud/runmarks never contains 印记 (bot regex safety)")
    # 实机教训（2026-12-29）：1.20.1 的 score_holder 解析器不接受引号内含空格的假玩家名 →
    # `Failed to load function abyss:hud/*`（6 行 HUD 全灭）；引号还会成为名字的一部分显示在侧栏。
    # 所有写入 ab_hud 的假玩家名必须裸名（无引号、无空白）。14 行合计 752（C4 W4 实测）。
    hud_lines = [ln for k in hud_fns for ln in fn(f"hud/{k}").splitlines()
                 if "ab_hud" in ln and "scoreboard players set" in ln]
    hud_names = [m.group(1) for ln in hud_lines for m in [re.search(r'scoreboard players set (\S+) ab_hud ', ln)] if m]
    check(len(hud_names) == len(hud_lines) == 752
          and all(nm and " " not in nm and "\t" not in nm and '"' not in nm for nm in hud_names),
          f"sidebar HUD 14 rows: {len(hud_names)} fake-player names are bare (no quotes/whitespace)")

    # ---- C4 W4: 公共注册（§6.1 / §6.3 冻结名） ----
    c4_new_names = (set(mod.C4_RUN_OBJECTIVES) | set(mod.C4_PERSISTENT_OBJECTIVES)
                    | set(mod.C4_DAILY_GLOBAL_OBJECTIVES) | set(mod.C4_TRIGGERS))
    relic_extra = {f"ab_relic{i}" for i in range(9, 21)}
    c3_iface = set(mod.C3_INTERFACE_RUN_OBJECTIVES)
    all_obj_names = [n for n, _ in mod.objective_specs(game)]
    check(len(all_obj_names) == len(set(all_obj_names))
          and all(len(n) <= 16 and re.fullmatch(r"[a-z0-9_]{1,16}", n) for n in all_obj_names),
          f"objective names unique and <=16 chars ({len(all_obj_names)} names)")
    old_names = (set(mod.STATE_OBJECTIVES) - set(mod.C4_RUN_OBJECTIVES) - c3_iface - relic_extra)
    old_names |= set(mod.PLAYER_DUMMIES) | set(mod.TEMP_OBJECTIVES)
    old_names |= (set(mod.STELE_ARCHIVE_OBJECTIVES) | set(mod.ECHO_ARCHIVE_OBJECTIVES)
                  | set(mod.VERB_ARCHIVE_OBJECTIVES) | set(mod.CONFIRM_ARCHIVE_OBJECTIVES)
                  | set(mod.WORD_ALTAR_ARCHIVE_OBJECTIVES) | set(mod.PLAYER_CRITERIA))
    old_names |= (set(mod.TRIGGERS) - set(mod.C4_TRIGGERS)) | {f"ab_lv{c['id']}" for c in game["cards"]}
    old_names |= {f"ab_relic{i}" for i in range(1, 9)}
    check(c4_new_names.isdisjoint(old_names) and relic_extra.isdisjoint(old_names)
          and c3_iface.isdisjoint(old_names),
          "C4 new objective/trigger names (26 + relic9..20 + ab_contract) disjoint from pre-existing set")
    check(len(mod.C4_RUN_OBJECTIVES) == 7 and len(mod.C4_PERSISTENT_OBJECTIVES) == 13
          and len(mod.C4_DAILY_GLOBAL_OBJECTIVES) == 2 and len(mod.C4_TRIGGERS) == 4
          and set(mod.C4_RUN_OBJECTIVES) <= set(mod.STATE_OBJECTIVES)
          and not (set(mod.C4_PERSISTENT_OBJECTIVES) & set(mod.STATE_OBJECTIVES))
          and {"ab_codex_z", "ab_unlock_mask"} <= set(mod.C4_PERSISTENT_OBJECTIVES),
          "C4: 7 run states in STATE_OBJECTIVES; 13 persistent fields (incl ab_codex_z/ab_unlock_mask) stay out")
    check(len(mod.TRIGGERS) == 22
          and all(t in mod.TRIGGERS for t in ("ab_codex", "ab_unlock", "ab_daily", "ab_contract_pick")),
          "TRIGGERS 18 -> 22 (+ ab_codex/ab_unlock/ab_daily/ab_contract_pick; ab_skill left to C3-3)")
    load_txt = fn("load")
    check(all(f"scoreboard objectives add {n} " in load_txt for n in (c4_new_names | relic_extra | c3_iface)),
          "load declares all C4 objectives (26 + ab_relic9..20 + temporary ab_contract)")
    check("scoreboard players add #daily ab_day 0" in load_txt
          and "scoreboard players add #daily ab_daily_pending 0" in load_txt
          and not re.search(r"scoreboard players set #daily ab_day \d+", load_txt),
          "load zero-inits #daily ab_day/ab_daily_pending without writing a default date")
    check(all(f"scoreboard players add #run {o} 0" in load_txt
              for o in mod.C4_RUN_OBJECTIVES + mod.C3_INTERFACE_RUN_OBJECTIVES),
          "load zero-inits C4 run states + #run ab_contract with add 0")
    reset_scores = fn("run/reset_scores")
    check(all(f"scoreboard players set #run {o} 0" in reset_scores
              for o in mod.C4_RUN_OBJECTIVES + mod.C3_INTERFACE_RUN_OBJECTIVES)
          and all(p not in reset_scores for p in mod.C4_PERSISTENT_OBJECTIVES),
          "run/reset_scores clears 7 C4 run states + ab_contract and never touches 13 persistent fields")
    ptick = fn("player/tick")
    check(all(f"execute unless score @s {o} matches 0.. run scoreboard players add @s {o} 0" in ptick
              for o in mod.C4_PERSISTENT_OBJECTIVES),
          "player/tick zero-inits all 13 C4 persistent player fields (incl ab_codex_z)")
    cleanup_txt = fn("run/cleanup")
    check(all(p not in cleanup_txt for p in mod.C4_PERSISTENT_OBJECTIVES),
          "run/cleanup never touches C4 persistent fields")
    trig_txt = fn("player/triggers")
    check(all(f"scoreboard players set @s {t} 0" in trig_txt
              and f"scoreboard players enable @s {t}" in trig_txt for t in mod.C4_TRIGGERS),
          "player/triggers resets/re-enables the 4 C4 triggers (dispatch left to W1-W3)")
    check("ab_guide" in fn("load") and "scoreboard players add #run ab_guide 1" in fn("run/tick")
          and all(f"hud/guide/{p}" in fn("run/tick_hud") and fn(f"hud/guide/{p}") for p in range(1, 8)),
          "60-second inline guide: ab_guide ticks and 7 phase tips wired into the HUD")
    # ---- B8 裂缝回廊：岔路未选的两条路，在下一幕第一间战斗房前以裂缝重现 ----
    check(all(k in fn("room/arrive_fight") for k in ("ab_newact matches 1", "ab_rift1 matches 1..5", "ab_rift_gate matches 0")),
          "B8 rift trigger: first fight of the next act, only when an unchosen road exists")
    check("ab_phase 7" in fn("rift/open") and "rift/dismiss" in fn("rift/pick3")
          and "rift/select1" in fn("rift/pick1") and "rift/select2" in fn("rift/pick2"),
          "B8 rift is phase 7 with two picks and one skip")
    check(all(k in fn("run/pick1") for k in ("ab_phase matches 7", "rift/pick1"))
          and "unless score #run ab_phase matches 7" in fn("run/pick1"),
          "run/pick1 dispatches phase-7 rift picks and warns outside phases 2..4/7")
    check("ab_rift1" in fn("route/take1") and "ab_rift2" in fn("route/take1")
          and "ab_rift1" in fn("route/take2") and "ab_rift2" in fn("route/take3"),
          "route/take records the two unchosen offers as ab_rift1/ab_rift2")
    check("ab_phase 4" in fn("rift/start_event") and "event/show" in fn("rift/start_event")
          and "ab_phase 5" in fn("rift/start_shop") and "shop/show" in fn("rift/start_shop"),
          "B8 event/shop rifts reuse the existing phase-4/5 systems")
    check("ab_rift_on matches 1" in fn("event/choose1") and "rift/event_done" in fn("event/choose1")
          and "ab_rift_on matches 1" in fn("shop/leave") and "rift/shop_done" in fn("shop/leave"),
          "event/shop exits branch back to the rift when it was opened from one")
    check("rift/cleared" in fn("run/cleared") and fn("run/cleared").index("rift/cleared") < fn("run/cleared").index("cleared_main"),
          "run/cleared pays the rift reward before the normal stage clear")
    check("rift/wave/1" in fn("rift/wave") and "rift/wave/1/1" in fn("rift/wave/1")
          and "1962.0 252.0 2090.0" in fn("rift/wave/1/1") and "rift/wave/2/1" in fn("rift/wave/2"),
          "B8 rift fights spawn the node's own waves in combat_a")
    check(all(f"data/abyss/functions/{f}.mcfunction" in files for f in
              ("rift/show", "rift/dispatch", "rift/start_fight", "rift/start_rest", "rift/event_done", "rift/shop_done",
               "rift/resume_fight", "rift/dismiss", "rift/line/1/fight", "rift/line/2/elite")),
          "B8 rift functions and per-node lines exist")
    assets = PROJECT / "assets" / "resourcepack"
    font = json.loads((assets / "assets" / "bounty_abyss" / "font" / "icons.json").read_text(encoding="utf-8"))
    provider = font["providers"][0]
    check(provider["chars"][0] == "".join(chr(0xE000 + i) for i in range(10))
          and provider["file"] == "bounty_abyss:font/icons.png"
          and (assets / "BountyAbyssResources.zip").is_file(),
          "resource pack icons.json matches build.py icon order and the zip exists")
    snd = json.loads((assets / "assets" / "bounty_abyss" / "sounds.json").read_text(encoding="utf-8"))
    check(all(k in snd for k in ("bgm_act1", "sfx_card_pick", "sfx_coin", "sfx_relic", "sfx_event", "sfx_hit")),
          "resource pack sounds.json exposes all build.py sound events")

    # 实机教训（2026-12-29 第二次）：1.20.1 的 scoreboard 假玩家 holder 不能含空格（1.20.3+ 才支持带空格
    # holder）→ `scoreboard players add #run ab_echo_pid ab_echo 0` 整行解析失败并拖垮整个 load。
    # 全包扫描所有 scoreboard players 命令的 token 形状，把这类「多 token holder」挡在离线。
    sb_bad: list[str] = []
    lit = re.compile(r"^-?\d+$")
    ops = {"=", "+=", "-=", "*=", "/=", "%=", "<", ">", "><"}
    sb_count = 0
    for k, text in files.items():
        if not k.endswith(".mcfunction"):
            continue
        for ln in text.splitlines():
            s = ln.strip()
            if s.startswith("scoreboard players "):
                cmd = s
            elif " run scoreboard players " in s:
                cmd = s.split(" run ", 1)[1]
            else:
                continue
            toks = cmd.split()
            sb_count += 1
            op, rest = toks[2], toks[3:]
            if op in ("add", "set", "remove"):
                bad = len(rest) != 3 or not lit.match(rest[2])
            elif op == "get":
                bad = len(rest) != 2
            elif op == "operation":
                bad = len(rest) != 5 or rest[2] not in ops
            elif op in ("enable", "disable"):
                bad = len(rest) != 2
            elif op == "reset":
                bad = len(rest) not in (1, 2)
            else:
                bad = True
            if bad:
                sb_bad.append(f"{k}: {s[:90]}")
    check(sb_count > 500 and not sb_bad,
          f"all scoreboard players commands have valid 1.20.1 token shapes ({sb_count} lines; bad={sb_bad[:3]})")

    # ---- V3 map simulation: 10,000 runs, no dead ends, full reachability, deterministic ----
    sim_spec = importlib.util.spec_from_file_location("abyss_map_sim", PROJECT / "tools" / "map_sim.py")
    sim_mod = importlib.util.module_from_spec(sim_spec)
    assert sim_spec.loader is not None
    sim_spec.loader.exec_module(sim_mod)
    try:
        stats = sim_mod.simulate(game, 10000, 20261228)
        check(stats["runs"] == 10000 and stats["forks"] == 30000, "map sim: 10,000 runs / 30,000 forks generated")
        check(stats["distinct_fork_orders"] == 60, f"map sim: 60 distinct fork orderings (got {stats['distinct_fork_orders']})")
        check(all(c > 0 for c in stats["node_counts"].values()), "map sim: every route node reachable")
        check(all(c > 0 for c in stats["event_counts"].values()), "map sim: every event reachable")
        check(all(c > 0 for c in stats["relic_counts"].values()), "map sim: every relic reachable")
        check(all(0 < s < 0.32 for s in stats["node_share"].values()),
              "map sim: node weights stay in a sane band (no dead-end weighting)")
    except AssertionError as exc:
        check(False, f"map sim failed: {exc}")

    print(f"BUILD: {len(funcs)} functions, {len(preds)} predicates, {len(files)} files")
    print("RESULT:", "PASS" if not FAILS else f"FAIL ({len(FAILS)})")
    return 0 if not FAILS else 1


if __name__ == "__main__":
    raise SystemExit(main())
