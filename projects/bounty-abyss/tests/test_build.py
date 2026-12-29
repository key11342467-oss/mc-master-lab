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
    check(len(cards) == len(game["cards"]) == 44, f"44 unique cards (got {len(cards)})")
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
    check(len(affixes) == 8, f"8 elite affixes defined (got {len(affixes)})")
    check({"split", "thorns"} <= set(affixes) and affixes["split"]["name"] == "分裂"
          and affixes["thorns"]["name"] == "荆棘"
          and all(affixes[k].get("desc") and affixes[k].get("prefix") for k in ("split", "thorns")),
          "C3 affixes split/thorns carry name/prefix/desc")
    check(affixes["split"].get("spawn") == 2 and affixes["split"].get("trigger_hp_ratio") == 0.5
          and affixes["thorns"].get("reflect_damage") == 2 and affixes["thorns"].get("radius") == 4,
          "split/thorns numeric fields follow C3 §5")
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
    check(all(c in classes for c in range(1, 3)), "classes 1 (blade) and 2 (ranger) exist")
    check(len(classes) == 2 and len(skills) == 5,
          f"2 classes / 5 skills (shockwave + 4 ranger actives; got {len(classes)}/{len(skills)})")
    for cid, cls in classes.items():
        check(cls["skill"] in skills, f"class {cid} skill exists")
        check(any(e["item"] == "minecraft:fishing_rod" for e in cls["kit"]), f"class {cid} has skill trigger item")
        check(all(e["item"] for e in cls["kit"]), f"class {cid} kit entries are complete")

    check(any(c["key"] in ("shock", "resonance", "shock_master") for c in cards.values()),
          "shockwave skill cards exist")
    shockwave_skills = {sid: sk for sid, sk in skills.items() if sk.get("kind") != "ranger"}
    check(list(shockwave_skills) == [1], "only shockwave keeps the shockwave-style skill profile")
    for sk in shockwave_skills.values():
        check(sk["cap_damage"] <= 10, f"skill {sk['key']} damage cap <= 10")
        check(sk["cap_radius"] <= 6, f"skill {sk['key']} radius cap <= 6")
        check(sk["min_cooldown"] >= 60, f"skill {sk['key']} minimum cooldown >= 60 ticks")
        total_dmg = sk["base_damage"] + sum(
            bonus * cards[int(cid)]["max_level"] for cid, bonus in sk["card_damage"].items())
        check(total_dmg >= sk["cap_damage"], f"skill {sk['key']} can reach its damage cap in config ({total_dmg} >= {sk['cap_damage']})")
    # C3 游侠 4 主动技能（数据层；函数由 C3-3 生成）
    ranger_specs = {s["key"]: s for s in skills.values() if s.get("kind") == "ranger"}
    check(list(ranger_specs) == ["arrow_rain", "stalk_arrow", "pierce_cloud", "return_wind"],
          f"ranger skills are arrow_rain/stalk_arrow/pierce_cloud/return_wind (got {list(ranger_specs)})")
    check([ranger_specs[k]["name"] for k in ranger_specs] == ["箭雨", "追猎箭", "穿云箭", "回风"],
          "ranger skill names follow C3 §7.1")
    check(ranger_specs["arrow_rain"]["trigger"] == "ab_use" and ranger_specs["arrow_rain"]["ammo_cost"] == 4
          and ranger_specs["arrow_rain"]["base_cooldown"] == 120 and ranger_specs["arrow_rain"]["cap_damage"] == 8
          and ranger_specs["arrow_rain"]["cap_radius"] == 6 and ranger_specs["arrow_rain"]["min_cooldown"] == 70,
          "arrow_rain numbers follow C3 §7.1 (120/70, 4 arrows, cap 8 dmg / 6 radius)")
    check(ranger_specs["stalk_arrow"]["trigger"] == "ab_shot" and ranger_specs["stalk_arrow"]["cooldown_slot"] == "ab_cd2"
          and ranger_specs["stalk_arrow"]["base_damage"] == 8 and ranger_specs["stalk_arrow"]["base_cooldown"] == 100
          and ranger_specs["stalk_arrow"]["mark_seconds"] == 6 and ranger_specs["stalk_arrow"]["cap_damage"] == 16,
          "stalk_arrow numbers follow C3 §7.1 (slot ab_cd2, 8 dmg, 6 s mark, cap 16)")
    check(ranger_specs["pierce_cloud"]["trigger"] == "ab_bolt" and ranger_specs["pierce_cloud"]["cooldown_slot"] == "ab_cd3"
          and ranger_specs["pierce_cloud"]["base_damage"] == 7 and ranger_specs["pierce_cloud"]["targets"] == 2
          and ranger_specs["pierce_cloud"]["base_cooldown"] == 160 and ranger_specs["pierce_cloud"]["cap_damage"] == 14,
          "pierce_cloud numbers follow C3 §7.1 (slot ab_cd3, 2 targets, 7 dmg, cap 14)")
    check(ranger_specs["return_wind"]["trigger"] == "ab_skill" and ranger_specs["return_wind"]["cooldown_slot"] == "ab_cd4"
          and ranger_specs["return_wind"]["base_arrows"] == 4 and ranger_specs["return_wind"]["cap_arrows"] == 8
          and ranger_specs["return_wind"]["base_cooldown"] == 120 and ranger_specs["return_wind"]["min_cooldown"] == 90,
          "return_wind numbers follow C3 §7.1 (slot ab_cd4, 4->8 arrows, 120/90)")
    ranger_cls = classes[2]
    check(ranger_cls["key"] == "ranger" and ranger_cls["name"] == "游侠" and ranger_cls["unlock_marks"] == 30
          and ranger_cls["skill"] == 2 and ranger_cls.get("unlock_tag") == "ab_unlock_3",
          "class 2 ranger: unlock 30 (C4 N3 tag ab_unlock_3), skill 2")
    ranger_passive = ranger_cls.get("passive", {})
    check(ranger_passive.get("key") == "far_sight" and ranger_passive.get("name") == "远目"
          and ranger_passive.get("effects", {}).get("wave_clear_arrows") == 4
          and ranger_passive.get("effects", {}).get("wave_start_refill") == {"below": 1, "to": 8},
          "ranger passive 远目 data (wave clear +4 arrows, wave start 0 -> 8)")
    ranger_items = {e["slot"]: e["item"] for e in ranger_cls["kit"]}
    check(ranger_items.get("hotbar.0") == "minecraft:bow" and ranger_items.get("weapon.offhand") == "minecraft:crossbow"
          and ranger_items.get("hotbar.8") == "minecraft:fishing_rod"
          and ranger_items.get("hotbar.3") == "minecraft:arrow" and ranger_items.get("hotbar.1") == "minecraft:golden_apple"
          and ranger_items.get("armor.head") == "minecraft:chainmail_helmet"
          and ranger_items.get("armor.chest") == "minecraft:leather_chestplate",
          "ranger kit follows C3 §7.2 (bow/crossbow/arrow/fishing_rod/chainmail+leather)")

    # all enemy references resolve (legacy spawns + every random variant)
    refs: list[str] = []
    for act in game["acts"]:
        for st in act["stages"].values():
            refs += [s["enemy"] for s in st["spawns"]]
            for variant in st.get("variants", []):
                refs += [s["enemy"] for s in variant["spawns"]]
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

    # ---- V3: forks (routes), events, relics, shop ----
    relics = game.get("relics", [])
    check(len(relics) == 20 and [r["id"] for r in relics] == list(range(1, 21)),
          f"20 relics with ids 1..20 (got {len(relics)})")
    check(all(relic.get("key") and relic.get("name") and relic.get("desc") and relic.get("effects")
              for relic in relics), "every relic has key/name/desc/effects")
    check(all(relic.get("rarity") in ("common", "rare", "epic") for relic in relics),
          "every relic carries a rarity (common/rare/epic)")
    check([r["rarity"] for r in relics[:8]] == ["common", "common", "rare", "rare", "rare", "common", "common", "rare"],
          "legacy 8 relics keep C3 §2 rarity mapping (1/2/6/7 common, 3/4/5/8 rare)")
    c3_relic_rarity = {r["id"]: r["rarity"] for r in relics[8:]}
    check(c3_relic_rarity == {9: "common", 10: "common", 11: "common", 12: "rare", 13: "rare", 14: "rare",
                              15: "rare", 16: "epic", 17: "epic", 18: "epic", 19: "epic", 20: "common"},
          "C3 relics 9..20 rarity follow C3 §2 (common 4 / rare 4 / epic 4)")
    relic_names_new = [r["name"] for r in relics[8:]]
    check(relic_names_new == ["弦音盒", "猎获袋", "砺石", "风铃", "鹰羽", "赤铜哨", "铜弦匣", "猎印钉",
                              "回风匣", "守夜灯", "悬赏令残页", "备份弦"],
          "C3 relic names follow C3 §2 / PR-0 freeze")
    relic_effects = set()
    for relic in relics:
        relic_effects |= set(relic["effects"].keys())
    check({"wave_heal", "wave_gold", "skill_cooldown", "strength", "max_hp", "act_gold",
           "reroll_discount", "kill_heal"} <= relic_effects, "all 8 legacy relic effect kinds are used")
    check({"wave_arrows", "kill_gold", "kill_arrows", "skill_damage", "mark_duration", "mark_damage",
           "low_wave_heal", "arrow_refill", "boss_absorb", "p3_buff", "boss_marks", "boss_heal",
           "act_arrows"} <= relic_effects, "all 13 new relic effect keys are used")
    relic_by_id = {r["id"]: r for r in relics}
    check(relic_by_id[9]["effects"] == {"wave_arrows": 3, "wave_gold": 1}
          and relic_by_id[15]["effects"] == {"wave_arrows": 2, "wave_gold": 2}
          and relic_by_id[10]["effects"]["kill_gold"] == {"every": 6, "amount": 1}
          and relic_by_id[17]["effects"]["arrow_refill"] == {"below": 4, "to": 8}
          and relic_by_id[18]["effects"]["boss_absorb"] == 8
          and relic_by_id[18]["effects"]["p3_buff"] == {"speed": 160, "absorb": 4}
          and relic_by_id[20]["effects"] == {"act_arrows": 6, "act_gold": 1},
          "C3 relic effect values follow C3 §2")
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
    check(len(events) == 20 and [e["id"] for e in events] == list(range(1, 21)),
          f"20 events with ids 1..20 (got {len(events)})")
    check(len({e["key"] for e in events}) == 20, "event keys are unique")
    check([e["name"] for e in events[12:]] == ["井台绳结", "井底回音", "烛台余温", "铜环下的名字",
                                               "白地车辙", "碑背的刻痕", "无人收的灯", "池边的空舟"],
          "C3 event names 13..20 follow C3 §3")
    for e in events:
        check(2 <= len(e["options"]) <= 3 and any("chance" not in o for o in e["options"]),
              f"event {e['key']} has 2-3 options and at least one deterministic option")
        for o in e["options"]:
            ok = "chance" in o and all(k in o for k in ("success", "fail", "result", "result_fail")) \
                 or "chance" not in o and all(k in o for k in ("effects", "result"))
            check(bool(ok) and "label" in o and "desc" in o, f"event {e['key']} option shape is valid")
    event_by_id = {e["id"]: e for e in events}
    chain_only = sorted(e["id"] for e in events if e.get("chain_only"))
    check(chain_only == [14, 16, 18], f"chain-only events are 14/16/18 (got {chain_only})")
    next_links = [(e["id"], o["next"]) for e in events for o in e["options"] if "next" in o]
    check(next_links == [(13, 14), (15, 16), (17, 18)],
          f"event chains are 13->14, 15->16, 17->18 (got {next_links})")
    check(event_by_id[13]["acts"] == [1] and event_by_id[14]["acts"] == [1]
          and event_by_id[15]["acts"] == [2] and event_by_id[16]["acts"] == [2]
          and event_by_id[17]["acts"] == [3] and event_by_id[18]["acts"] == [3]
          and event_by_id[19]["acts"] == [1, 2, 3] and event_by_id[20]["acts"] == [3],
          "C3 events acts follow C3 §3 (E13/14 act1, E15/16 act2, E17/18 act3, E19 all, E20 act3)")
    arrow_events = sorted({e["id"] for e in events if any("arrows" in (o.get("effects") or {})
                                                         for o in e["options"])})
    check(arrow_events == [13, 17], f"arrows effect key used by events 13/17 (got {arrow_events})")
    check(event_by_id[13]["options"][0]["effects"] == {"gold": 2, "arrows": 6}
          and event_by_id[17]["options"][0]["effects"] == {"gold": 3, "arrows": 6}
          and event_by_id[14]["options"][0]["effects"] == {"hp": -3, "relic": True},
          "C3 event effects values follow C3 §3")
    for e in events:
        for o in e["options"]:
            for branch in ([o.get("effects")] if "chance" not in o else [o.get("success"), o.get("fail")]):
                if branch and "hp" in branch and branch["hp"] > 0:
                    check(branch["hp"] % 4 == 0,
                          f"event {e['key']} positive hp is a multiple of 4 (1.20.1 instant_health granularity)")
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
                          "event/r/1/1.json", "event/r/2/13.json", "event/r/3/14.json", "event/2/1.json"):
        check(f"data/abyss/predicates/{required_pred}" in files, f"generated predicate {required_pred}")
    variant2 = files.get("data/abyss/functions/spawn/a3s2/v2.mcfunction", "")
    check("minecraft:phantom" in variant2 and "spawn/elite/rav_elite3b" in variant2,
          "act 3 stage 2 variant 2 is wired (phantom summon + rav_elite3b elite spawner)")
    check(len(funcs) == 1453 and len(preds) == 172 and len(files) == 1683,
          f"pack size: 1453 funcs / 172 preds / 1683 files "
          f"(956+140 C3-1+6 HUD+23 P3+64 C3-3+82 W1+151 C3-2+11 W3+20 W2; got {len(funcs)}/{len(preds)}/{len(files)})")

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
    shop_buy1_body = files.get("data/abyss/functions/shop/buy1_body.mcfunction", "")
    check("shop/buy1_body" in shop_buy1 and "ab_contract matches 3" in shop_buy1
          and "shop/buy1_do" in shop_buy1_body and "scoreboard players set #cost ab_tmp 18" in shop_buy1_body
          and "scoreboard players set #cost ab_tmp 27" in shop_buy1_body,
          "shop/buy1 guards poverty (3) and uses #cost 18 / contract-6 27")
    relic_grant = files["data/abyss/functions/relic/grant_random.mcfunction"]
    check("ab_relic1" in relic_grant and "ab_relic20" in relic_grant and "relic/obtain/1" in relic_grant
          and "relic/obtain/20" in relic_grant,
          "relic/grant_random wraps around all 20 relics")
    for rid in range(1, 21):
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
                      "ab_node", "ab_event", "ab_relic1", "ab_relic8", "ab_relic9", "ab_relic20",
                      "ab_evnext", "ab_lv15_act", "ab_lv44", "ab_bought1", "ab_bought3"):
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

    # ---- PR-0: 卡池 class 过滤（C3 D12；class 0/缺省=通用、1=剑士专属、2=游侠专属） ----
    import copy as _copy
    from collections import Counter as _Counter

    raw_classes = _Counter(c.get("class", 0) for c in game["cards"])
    check(raw_classes == {0: 30, 2: 14},
          f"C3 cards: 30 universal (28 legacy + 2 neutral) + 14 ranger (class 2; got {dict(raw_classes)})")
    blade_ids = sorted(c["id"] for pool in mod.card_pools(game, 1).values() for c in pool)
    ranger_ids = sorted(c["id"] for pool in mod.card_pools(game, 2).values() for c in pool)
    check(blade_ids == [i for i in range(1, 45) if not (29 <= i <= 42)],
          f"blade pool = 30 cards: 28 legacy + 2 neutral, excludes ranger 29..42 (got {len(blade_ids)})")
    check(ranger_ids == list(range(1, 45)),
          f"ranger pool = all 44 cards (got {len(ranger_ids)})")
    check([c["id"] for c in cards.values() if c.get("class") == 2] == list(range(29, 43)),
          "cards 29..42 are ranger-only (class 2); cards 43/44 are neutral (class 0)")
    check([cards[i]["name"] for i in range(29, 45)] == [
        "猎印", "箭雨铭文", "追猎铭文", "续弦", "猎风", "踏风", "逆鳞", "穿云",
        "鹰眼", "回风铭文", "连珠", "长弦", "百步", "密雨", "守约", "积宝"],
        "C3 card names 29..44 follow C3 §1.2")
    c3_tables = {cards[i]["key"]: (cards[i]["rarity"], cards[i]["max_level"], cards[i].get("class")) for i in range(29, 45)}
    check(c3_tables["hunt_mark"] == ("rare", 3, 2) and c3_tables["rain_inscription"] == ("common", 2, 2)
          and c3_tables["keep_oath"] == ("common", 2, 0) and c3_tables["hoard"] == ("epic", 1, 0)
          and c3_tables["hundred_steps"] == ("epic", 1, 2) and c3_tables["dense_rain"] == ("epic", 1, 2),
          "C3 card rarity / max_level / class follow C3 §1.2 table")
    check(all(c.get("tags") == ["hunt"] for c in game["cards"][28:42])
          and cards[43]["tags"] == ["guard"] and cards[44]["tags"] == ["hunt"],
          "C3 ranger cards use hunt; 守约 guard; 积宝 hunt (no 5th tag)")
    syn = _copy.deepcopy(game)
    # 在内存副本里把两张现有卡临时改成专属卡（不新增 key，不落盘；只验 card_pools 过滤，不跑 build_pack）：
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
    check(all(i in blade_all and i in ranger_all for i in cards
              if i not in (1, 2) and not (29 <= i <= 42)),
          "class 0 / missing-class cards stay universal in both pools")

    def offers(lines: list[str], cid: int) -> bool:
        return any(ln.endswith(f"scoreboard players set #card ab_tmp {cid}") for ln in lines)

    real_take = "\n".join(files[f"data/abyss/functions/draft/take/{idx}.mcfunction"] for idx in (1, 2, 3))
    real_blade = [ln for ln in real_take.splitlines() if ln.startswith("execute unless score #run ab_class matches 2 ")]
    real_ranger = [ln for ln in real_take.splitlines() if ln.startswith("execute if score #run ab_class matches 2 ")]
    check(all(offers(real_blade, cid) for cid in blade_ids) and all(not offers(real_blade, cid) for cid in range(29, 43)),
          "blade take branch offers the 30 universal cards and never ranger cards 29..42")
    check(all(offers(real_ranger, cid) for cid in range(1, 45)),
          "ranger take branch offers all 44 cards (14 ranger-only + 30 universal)")
    real_check = fn("draft/check")
    check("if score #card ab_tmp matches 29 if score #run ab_lv29 matches ..2 if score #run ab_class matches 2" in real_check
          and "if score #card ab_tmp matches 43 if score #run ab_lv43 matches ..1" in real_check,
          "draft/check keeps the class gate as double insurance for ranger cards (and not for neutral 43/44)")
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
          and len(set(deck_ops)) == 44,
          f"sidebar_update sums all {len(game['cards'])} card levels into #hud2 ab_tmp (auto-extends with cards: 44)")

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
    # `Failed to load function abyss:hud/*`；引号还会成为名字的一部分显示在侧栏。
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
    check(len(mod.TRIGGERS) == 23
          and all(t in mod.TRIGGERS for t in ("ab_codex", "ab_unlock", "ab_daily", "ab_contract_pick", "ab_skill")),
          "TRIGGERS 18 -> 23 (+ ab_codex/ab_unlock/ab_daily/ab_contract_pick + C3-3 ab_skill)")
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
    check(all((f"scoreboard players set @s {t} 0" if t != "ab_contract_pick"
               else "scoreboard players set @s ab_contract_pick -1") in trig_txt
              and f"scoreboard players enable @s {t}" in trig_txt for t in mod.C4_TRIGGERS),
          "player/triggers resets/re-enables the 4 C4 triggers (ab_contract_pick 复位 -1)")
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

    # ---- C3-1: 数据/静态生效/事件链/契约/游侠数据 ----
    check("ab_lv15_act" in fn("card/apply/43") and "ab_lv15_act" in fn("run/keep_oath"),
          "守约 (card 43): pick resets per-act flag; keep_oath sets it once per act")
    check("minecraft:resistance 4" in fn("run/keep_oath") and "minecraft:resistance 6" in fn("run/keep_oath"),
          "守约: resistance I 4s / 6s at L1/L2")
    check("keep_oath_check" in fn("run/tick_fighting"), "守约: health check wired into tick_fighting")
    check("ab_lv15_act 0" in fn("run/act_intro"), "守约: per-act flag resets at act intro")
    check("ab_lv44" in fn("finish/bank") and "finish/hoard" in fn("finish/bank"),
          "积宝 (card 44): finish/bank converts leftover gold -> marks")
    check("ab_run_marks +=" in fn("finish/hoard") and "#t2 ab_tmp 10" in fn("finish/hoard")
          and "matches 4.." in fn("finish/hoard") and "set #t1 ab_tmp 3" in fn("finish/hoard"),
          "积宝: 1 mark per 10 leftover gold, cap 3")
    check("ab_lv44 1" in fn("card/apply/44") and "run/effects" in fn("card/apply/44"),
          "积宝: card apply increments ab_lv44")
    check("ab_relic9" in fn("run/wave_start") and "ab_relic15" in fn("run/wave_start")
          and "ab_relic9" not in fn("run/cleared_main") and "ab_relic15" not in fn("run/cleared_main"),
          "弦音盒/铜弦匣: wave arrows+gold at wave start (not wave clear)")
    check("ab_relic2" in fn("run/cleared_main") and "ab_relic2" in fn("route/cleared"),
          "聚金磁石: legacy wave_gold stays at wave clear")
    check("ab_relic14" in fn("run/cleared_main") and "ab_relic14" in fn("route/cleared")
          and "instant_health 1 1" in fn("run/cleared_main"),
          "赤铜哨: low-health wave-clear heal wired in main + fork clears")
    check("ab_relic19" in fn("run/cleared_main") and "ab_stage matches 3" in fn("run/cleared_main"),
          "悬赏令残页: boss_marks added on boss clear (stage 3)")
    for bid in (101, 201, 301):
        bspawn = fn(f"boss/spawn/{bid}")
        check("ab_relic18" in bspawn and "minecraft:absorption 300 1" in bspawn
              and "ab_relic19" in bspawn and "instant_health 1 0" in bspawn,
              f"守夜灯/悬赏令残页: boss start absorb/heal wired in boss/spawn/{bid}")
    check("ab_relic20" in fn("run/act_intro") and "give @s" in fn("run/act_intro")
          and "scoreboard players add @s ab_gold 1" in fn("run/act_intro"),
          "备份弦: act start arrows+gold wired in run/act_intro")
    on_kills = fn("run/on_kills")
    check(all(k in on_kills for k in ("relic/kill_gold_10", "relic/kill_arrows_10",
                                      "relic/kill_gold_17", "relic/kill_arrows_17")),
          "猎获袋/回风匣: on_kills calls kill_gold / kill_arrows hooks")
    check("ab_class matches 2" in fn("relic/kill_arrows_10") and "ab_class matches 2" in fn("relic/kill_arrows_17")
          and "ab_class" not in fn("relic/kill_gold_10"),
          "猎获袋/回风匣: extra arrows are ranger-only; kill gold is universal")
    check("ab_relic11" in fn("skill/use/1") and "ab_relic12" in fn("skill/use/1"),
          "砺石/风铃: skill_damage +1 and skill_cooldown -8 wired into shockwave cast")
    check("ab_class matches 2" in fn("skill/cast")
          and all(f"data/abyss/functions/skill/use/{sid}.mcfunction" in files for sid in (2, 3, 4, 5)),
          "C3-3 ranger skills generated (skill/use/2..5 + class-2 cast branch)")
    check("kit/ranger" in fn("run/start") and "data/abyss/functions/kit/ranger.mcfunction" in files,
          "run/start dispatches kit/ranger for class 2")
    ranger_kit_fn = fn("kit/ranger")
    check(all(k in ranger_kit_fn for k in ("minecraft:bow", "minecraft:crossbow", "minecraft:fishing_rod",
                                           "猎风长弓", "回风轻弩", "箭雨符文", "悬赏箭矢",
                                           "minecraft:chainmail_helmet", "minecraft:leather_chestplate")),
          "kit/ranger gives bow/crossbow/skill rod with C3 §7.2 names")
    clear_kit = fn("run/clear_kit")
    check("猎风长弓" in clear_kit and "回风轻弩" in clear_kit and "箭雨符文" in clear_kit,
          "run/clear_kit also clears ranger kit variants")
    roll_fn = fn("event/roll")
    check("ab_evnext" in roll_fn and "ab_event = #run ab_evnext" in roll_fn,
          "event/roll: ab_evnext takes priority and is consumed")
    roll_pred_lines = "\n".join(ln for ln in roll_fn.splitlines() if "predicate" in ln)
    check(all(f"ab_event {cid}" not in roll_pred_lines for cid in (14, 16, 18)),
          "event/roll: chain-only events 14/16/18 never enter the random roll")
    check("event/r/1/13" in roll_fn and "event/r/3/14" in roll_fn and "ab_event 20" in roll_fn,
          "event/roll: per-act pools (act1 14 / act2 14 / act3 15 regular events)")
    check("ab_evnext 14" in fn("event/opt/13/1") and "ab_evnext 16" in fn("event/opt/15/1")
          and "ab_evnext 18" in fn("event/opt/17/1"),
          "event chain: next=14/16/18 written by the head options")
    check("ab_evnext" not in fn("event/opt/13/2") and "ab_evnext" not in fn("event/opt/13/3"),
          "event chain: options without next do not touch ab_evnext")
    check("ab_gold 2" in fn("event/fx/13/1") and "marks_award" in fn("event/fx/13/3")
          and "#marks ab_tmp 1" in fn("event/fx/13/3")
          and "relic/grant_random" in fn("event/fx/14/1") and "damage @s 3 minecraft:magic" in fn("event/fx/14/1")
          and "instant_health 1 0" in fn("event/fx/17/2") and "instant_health 1 1" in fn("event/fx/18/3"),
          "C3 events: gold/marks(marks_award)/hp/relic fx lines follow the existing event fx pattern")
    check(all("ab_ev_arrows 6" in fn(f"event/fx/{eid}/1") and "give @s" in fn(f"event/fx/{eid}/1")
              for eid in (13, 17)),
          "C3 events: arrows effects grant arrows (ab_ev_arrows + give)")
    show13 = fn("event/show/13")
    check("井台绳结" in show13 and "井台的石沿上绕着三圈新绳" in show13,
          "C3 events: event/show/13 shows name + narrative text")
    check(all(f"event/opt/{eid}/1" in fn("event/choose1") for eid in range(13, 21)),
          "C3 events: event/choose1 routes all 8 new events")

    # 契约 10 条（数据 + 校验；钩子留给 C3-2）
    contracts = game.get("contracts", [])
    check(len(contracts) == 10 and [c["id"] for c in contracts] == list(range(1, 11)),
          f"10 contracts with ids 1..10 (got {len(contracts)})")
    check([c["name"] for c in contracts] == ["薄暮", "丰饶", "贫困", "猎杀", "复苏", "重赏", "轻装", "增援", "偷闲", "贪利"],
          "contract names follow PR-0 freeze §4.1")
    check(all(c.get("key") and c.get("rule") and c.get("hooks") and c.get("effects")
              and c.get("unlock_marks") == 0 for c in contracts),
          "contracts carry key/rule/hooks/effects and unlock_marks 0")
    check(all(c.get("requires_tag") is None for c in contracts[:5])
          and all(c.get("requires_tag") == "ab_unlock_7" for c in contracts[5:]),
          "contracts 1..5 default unlocked; 6..10 gated by tag ab_unlock_7 (C4 N7, PR-0 freeze)")
    check(contracts[0]["key"] == "dusk" and contracts[0]["effects"].get("gold_mult") == 1.4
          and contracts[0]["effects"].get("enemy_speed_mult") == 1.3
          and contracts[6]["effects"].get("max_hp_delta") == -6
          and contracts[6]["effects"].get("skill_cooldown_delta") == -15
          and contracts[9]["effects"].get("kill_gold_add") == 1,
          "contract effect numbers follow C3 §4.2 table")
    check(fn("contract/apply") and all(fn(f"contract/apply/{cid}") for cid in range(1, 11)),
          "C3-2 contract/apply dispatches 1..10 (0 = no-op)")
    check(fn("affix/split") and fn("affix/thorns") and fn("marks_award") and fn("beh/tick"),
          "C3-2 affix/split, affix/thorns, marks_award and beh/tick exist")

    # ---- C4 W1: 图鉴 60 条 / 9 页 / 首见钩子（详细断言见 tests/test_w1_codex.py） ----
    codex = game.get("codex", {})
    cx_entries = codex.get("entries", [])
    check(codex.get("cap") == 60 and len(cx_entries) == 60
          and {c: sum(1 for e in cx_entries if e["cat"] == c) for c in ("enemy", "zone", "relic", "boss", "event")}
          == {"enemy": 21, "zone": 9, "relic": 20, "boss": 3, "event": 7},
          "codex: cap 60 + 60 entries = enemy 21 / zone 9 / relic 20 / boss 3 / event 7")
    codex_fns = sorted(k for k in files if "/functions/codex/" in k)
    check(len([k for k in codex_fns if "/codex/entry/" in k]) == 60
          and len([k for k in codex_fns if "/codex/page/" in k]) == 9
          and len([k for k in codex_fns if "/codex/room/" in k]) == 12
          and "data/abyss/functions/codex/show.mcfunction" in files
          and len(codex_fns) == 82,
          f"C4 W1 codex functions: 60 entries + 9 pages + 12 rooms + show = 82 (got {len(codex_fns)})")
    check("data/abyss/advancements/codex_open.json" in files
          and json.loads(files["data/abyss/advancements/codex_open.json"])["rewards"]["function"] == "abyss:codex/show"
          and fn("codex/show").splitlines()[0] == "advancement revoke @s only abyss:codex_open",
          "codex_open advancement -> codex/show (revokes itself first for repeat interaction)")
    check(all(f"data/abyss/functions/codex/room/{r}.mcfunction" in files for r in
              ("a1s1", "a1s2", "a1s3", "a2s1", "a2s2", "a2s3", "a3s1", "a3s2", "a3s3",
               "route_fight", "route_elite", "rift")),
          "codex room functions: 9 main stages + route_fight/route_elite + rift")
    check("codex/room/a1s1" in fn("run/cleared_main").splitlines()[0]
          and "codex/room/a3s3" in fn("run/cleared_main")
          and fn("run/cleared_main").index("codex/room/a3s3") < fn("run/cleared_main").index("run/next_stage"),
          "run/cleared_main dispatches codex/room/a{act}s{stage} first (before next_stage/next_act)")
    check("codex/room/route_fight" in fn("route/cleared") and "codex/room/route_elite" in fn("route/cleared")
          and fn("route/cleared").index("codex/room/route_fight") < fn("route/cleared").index("route/complete"),
          "route/cleared dispatches codex rooms by ab_node before route/complete clears it")
    check(fn("rift/cleared").splitlines()[-1] == "function abyss:codex/room/rift",
          "rift/cleared ends with codex/room/rift")
    check(all(f"codex/entry/b_{b['key']}" in fn("finish/victory") for b in game["bosses"]),
          "finish/victory has 3 guarded boss codex fallbacks")
    check(all(fn(f"relic/obtain/{r['id']}").splitlines()[0] ==
              f"execute unless entity @s[tag=ab_cx_r_{r['key']}] run function abyss:codex/entry/r_{r['key']}"
              for r in game["relics"]),
          "relic/obtain/1..20 first line: guarded codex entry call")
    check(all(fn(f"event/show/{ev['id']}").splitlines()[0] ==
              f"execute unless entity @s[tag=ab_cx_v_{ev['key']}] run function abyss:codex/entry/v_{ev['key']}"
              for ev in game["events"] if ev["key"] in
              ("blood_spring", "bounty_note", "stone_tablet", "abyss_echo", "well_knot", "untended_lamp", "pool_boat")),
          "event/show/{1,7,8,10,13,19,20} first line: guarded codex entry call (7 events only)")
    check(all(f"execute if score @s ab_codex matches {n} run function abyss:codex/page/{n}" in fn("player/triggers")
              for n in range(1, 10)),
          "player/triggers dispatches ab_codex 1..9 -> codex/page/N")
    check("kill @e[type=minecraft:interaction,tag=ab_codex_int]" in fn("world/setup")
          and "summon minecraft:interaction 1862.0 252.0 2103.0" in fn("world/setup")
          and 'Tags:["ab_codex_int"]' in fn("world/setup"),
          "world/setup: codex bookshelf interaction at old camp south wall (1862,252,2103)")
    check(all(fn(f"stele/read/{k}").splitlines()[1] ==
              f"execute unless entity @s[tag=ab_sread_{k}] run scoreboard players add @s ab_stele_read 1"
              and fn(f"stele/read/{k}").splitlines()[2] ==
              f"execute unless entity @s[tag=ab_sread_{k}] run tag @s add ab_sread_{k}"
              for k in range(1, 13)),
          "stele/read/1..12: ab_stele_read +1 hook (+ ab_sread_K tag) after the leading comment")
    check(all("execute if entity @s[tag=ab_unlock_5] run scoreboard players add @s ab_marks 1" in
              fn(f"codex/entry/{mod.CODEX_CAT_CODES[e['cat']]}_{e['key']}") for e in cx_entries),
          "codex/entry/* (all 60): N5 古碑拓片 tag adds +1 ab_marks on first sight")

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
        check(sorted(stats["event_counts"]) == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 17, 19, 20],
              "map sim: regular event pool = 17 (chain-only 14/16/18 excluded from random roll)")
        check(sorted(stats["relic_counts"]) == list(range(1, 21)),
              "map sim: relic pool = 20 (C3 relics 9..20 reachable)")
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
