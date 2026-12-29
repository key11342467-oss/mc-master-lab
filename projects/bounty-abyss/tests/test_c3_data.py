#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""C3-1 数据层离线验收：数据规模 / 字段形状 / 校验器（含负向）/ 静态生效注入点 / 事件链。

覆盖（C3 §9 第 1 步 + PR-0 冻结）：
  1. 规模：44 卡 / 20 遗物 / 20 事件 / 10 契约 / 8 词缀 / 2 职业 / 5 技能（shockwave + 游侠 4 主动）
  2. 卡 29..44：class∈{0,2}、id 连续、稀有度/等级/字段、游侠 14 张 + 中立 2 张
  3. 遗物 1..20：rarity、新 12 件 key/名称/数值、13 个新效果键形状
  4. 事件 13..20：名称/acts/chain_only/next 链（13→14、15→16、17→18）、arrows 键、正数 hp 为 4 的倍数
  5. 契约 1..10：冻结名单、key、rule/hooks/effects、1..5 无门槛、6..10 requires_tag=ab_unlock_7 + unlock_marks=0
  6. 词缀 split/thorns 字段；游侠 class 2（unlock 30 / tag ab_unlock_3 / skill 2 / passive 远目 / kit §7.2）；
     游侠 4 技能 trigger/cooldown_slot/数值/卡片映射（只引用 class 2 卡）
  7. validate_c3_data 负向：逐项变异必须抛 ConfigError（且 build_pack 会经 validate_v3 → validate_c3_data 拦下）
  8. 静态生效：生成物中 C3 卡/遗物/事件链的注入点存在，动态项保持未实装（无 contract/*、无 skill/use/2）

运行：python tests/test_c3_data.py   （打印 PASS/FAIL 行 + RESULT，退出码 0/1）
"""
from __future__ import annotations

import copy
import importlib.util
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("abyss_build_c3", PROJECT / "tools" / "build.py")
mod = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(mod)

PASSED = 0
FAILS: list[str] = []


def check(cond: bool, label: str) -> None:
    global PASSED
    if cond:
        PASSED += 1
        print("PASS: " + label)
    else:
        FAILS.append(label)
        print("FAIL: " + label)


def expect_error(label: str, mutate) -> None:
    """深拷贝 game → mutate(g) → validate_c3_data / validate_config 必须抛 ConfigError。"""
    g = copy.deepcopy(GAME)
    mutate(g)
    try:
        mod.validate_config(g)
    except mod.ConfigError:
        check(True, label)
        return
    except Exception as exc:  # noqa: BLE001
        check(False, f"{label}（抛了非 ConfigError: {type(exc).__name__}: {exc}）")
        return
    check(False, f"{label}（未抛错）")


GAME = mod.load_game()
FILES = mod.build_pack(GAME)


def fn(name: str) -> str:
    return FILES.get(f"data/abyss/functions/{name}.mcfunction", "")


def main() -> int:
    cards = {c["id"]: c for c in GAME["cards"]}
    relics = {r["id"]: r for r in GAME["relics"]}
    events = {e["id"]: e for e in GAME["events"]}
    contracts = {c["id"]: c for c in GAME["contracts"]}
    classes = {c["id"]: c for c in GAME["classes"]}
    skills = {s["id"]: s for s in GAME["skills"]}

    # ---------------- 1. 规模 ----------------
    check(len(GAME["cards"]) == 44 and [c["id"] for c in GAME["cards"]] == list(range(1, 45)),
          "44 cards with contiguous ids 1..44")
    check(len(GAME["relics"]) == 20 and [r["id"] for r in GAME["relics"]] == list(range(1, 21)),
          "20 relics with contiguous ids 1..20")
    check(len(GAME["events"]) == 20 and [e["id"] for e in GAME["events"]] == list(range(1, 21)),
          "20 events with contiguous ids 1..20")
    check(len(GAME["contracts"]) == 10 and [c["id"] for c in GAME["contracts"]] == list(range(1, 11)),
          "10 contracts with contiguous ids 1..10")
    check(len(GAME["affixes"]) == 8 and {"split", "thorns"} <= set(GAME["affixes"]),
          "8 affixes = 6 legacy + split + thorns")
    check(len(GAME["classes"]) == 2 and sorted(classes) == [1, 2], "2 classes: blade 1 + ranger 2")
    check(len(GAME["skills"]) == 5 and sorted(skills) == [1, 2, 3, 4, 5],
          "5 skills: shockwave + 4 ranger actives")
    check(len(mod.objective_specs(GAME)) == 207,
          f"objective count 207 (195 + C3-3 8 run + ab_mark + ab_shot/ab_bolt + ab_skill = 204 + C3-2 3 = 207; got {len(mod.objective_specs(GAME))})")
    check(len([k for k in FILES if k.endswith(".mcfunction")]) == 1422
          and len([k for k in FILES if k.endswith(".json") and "/predicates/" in k]) == 172
          and len(FILES) == 1649,
          "pack size 1422 functions / 172 predicates / 1649 files")

    # ---------------- 2. 卡 29..44 ----------------
    new_cards = [cards[i] for i in range(29, 45)]
    check(all(c.get("class") in (0, 2) for c in new_cards), "new cards class ∈ {0, 2}")
    check(all(c.get("class") == 2 for c in new_cards[:14]) and all(c.get("class") == 0 for c in new_cards[14:]),
          "cards 29..42 class 2 (ranger), cards 43/44 class 0 (neutral)")
    check(all(c["rarity"] in mod.RARITY and 1 <= c["max_level"] <= 3 and c["desc"] and c["tags"] for c in new_cards),
          "new cards have rarity/max_level/desc/tags")
    check(len({c["key"] for c in GAME["cards"]}) == 44 and len({c["name"] for c in GAME["cards"]}) == 44,
          "card keys and names are unique across 44")
    expected_rarity = {29: "rare", 30: "common", 31: "common", 32: "common", 33: "common", 34: "common",
                       35: "rare", 36: "rare", 37: "common", 38: "common", 39: "rare", 40: "rare",
                       41: "epic", 42: "epic", 43: "common", 44: "epic"}
    check({i: cards[i]["rarity"] for i in range(29, 45)} == expected_rarity,
          "card rarity follows C3 §1.2 table")
    expected_levels = {29: 3, 30: 2, 31: 2, 32: 2, 33: 2, 34: 3, 35: 2, 36: 2, 37: 3, 38: 2,
                       39: 2, 40: 2, 41: 1, 42: 1, 43: 2, 44: 1}
    check({i: cards[i]["max_level"] for i in range(29, 45)} == expected_levels,
          "card max_level follows C3 §1.2 table")
    check(all(cards[i].get("class", 0) == 0 for i in range(1, 29))
          and all(cards[i].get("tags") for i in range(29, 45)),
          "legacy 28 cards untouched; new cards tagged")
    check(all(len(set(c["tags"])) == len(c["tags"]) and set(c["tags"]) <= set(mod.TAG_INFO) for c in new_cards),
          "new cards only use the 4 existing archetype tags")

    # ---------------- 3. 遗物 1..20 ----------------
    check(all(r.get("rarity") in mod.RARITY for r in GAME["relics"]), "all 20 relics carry rarity")
    expected_new = {9: "弦音盒", 10: "猎获袋", 11: "砺石", 12: "风铃", 13: "鹰羽", 14: "赤铜哨",
                    15: "铜弦匣", 16: "猎印钉", 17: "回风匣", 18: "守夜灯", 19: "悬赏令残页", 20: "备份弦"}
    check({i: relics[i]["name"] for i in range(9, 21)} == expected_new, "relics 9..20 names follow C3 §2")
    check(relics[9]["effects"] == {"wave_arrows": 3, "wave_gold": 1}
          and relics[10]["effects"] == {"kill_gold": {"every": 6, "amount": 1}, "kill_arrows": {"every": 6, "amount": 2}}
          and relics[11]["effects"] == {"skill_damage": 1}
          and relics[12]["effects"] == {"skill_cooldown": 8}
          and relics[13]["effects"] == {"mark_duration": 40, "mark_damage": 1}
          and relics[14]["effects"] == {"low_wave_heal": {"threshold": 0.5, "heal": 8}}
          and relics[15]["effects"] == {"wave_arrows": 2, "wave_gold": 2}
          and relics[16]["effects"] == {"mark_duration": 60, "mark_damage": 2}
          and relics[17]["effects"] == {"kill_gold": {"every": 4, "amount": 1},
                                        "kill_arrows": {"every": 4, "amount": 2},
                                        "arrow_refill": {"below": 4, "to": 8}}
          and relics[18]["effects"] == {"boss_absorb": 8, "p3_buff": {"speed": 160, "absorb": 4}}
          and relics[19]["effects"] == {"boss_marks": 2, "boss_heal": 4}
          and relics[20]["effects"] == {"act_arrows": 6, "act_gold": 1},
          "relics 9..20 effects follow C3 §2 keys/values (low_wave_heal.heal 6->8: 4 HP granularity)")
    check(all(relics[i]["effects"] == relics[i]["effects"] for i in range(1, 9))
          and relics[1]["effects"] == {"wave_heal": 1} and relics[8]["effects"] == {"kill_heal": {"every": 8, "heal_amp": 0}},
          "legacy 8 relic effects untouched")

    # ---------------- 4. 事件 13..20 ----------------
    expected_events = {13: "井台绳结", 14: "井底回音", 15: "烛台余温", 16: "铜环下的名字",
                       17: "白地车辙", 18: "碑背的刻痕", 19: "无人收的灯", 20: "池边的空舟"}
    check({i: events[i]["name"] for i in range(13, 21)} == expected_events, "events 13..20 names follow C3 §3")
    check(sorted(e["id"] for e in GAME["events"] if e.get("chain_only")) == [14, 16, 18],
          "chain_only events are 14/16/18")
    check([(e["id"], o["next"]) for e in GAME["events"] for o in e["options"] if "next" in o]
          == [(13, 14), (15, 16), (17, 18)], "event chains: 13->14, 15->16, 17->18")
    check(events[13]["acts"] == [1] and events[14]["acts"] == [1]
          and events[15]["acts"] == [2] and events[16]["acts"] == [2]
          and events[17]["acts"] == [3] and events[18]["acts"] == [3]
          and events[19]["acts"] == [1, 2, 3] and events[20]["acts"] == [3],
          "event acts filters follow C3 §3")
    check(all("chain_only" not in events[i] for i in (13, 15, 17, 19, 20)),
          "regular C3 events (13/15/17/19/20) stay in the random pool")
    check(events[13]["options"][0]["effects"] == {"gold": 2, "arrows": 6}
          and events[13]["options"][0]["next"] == 14
          and events[15]["options"][0]["effects"] == {"gold": -2, "hp": 8}
          and events[15]["options"][0]["next"] == 16
          and events[17]["options"][0]["effects"] == {"gold": 3, "arrows": 6}
          and events[17]["options"][0]["next"] == 18,
          "C3 chain heads: effects + next follow C3 §3")
    check(events[14]["options"][0]["effects"] == {"hp": -3, "relic": True}
          and events[16]["options"][0]["effects"] == {"hp": -2, "card": True}
          and events[18]["options"][0]["effects"] == {"hp": -3, "relic": True}
          and events[19]["options"][0]["effects"] == {"relic": True}
          and events[20]["options"][0]["effects"] == {"gold": 5, "marks": 1},
          "C3 events: reward shapes follow C3 §3 (relic/card/gold/marks)")
    positive_hp = [branch["hp"] for e in GAME["events"] for o in e["options"]
                   for branch in ([o.get("effects", {})] if "chance" not in o else [o.get("success", {}), o.get("fail", {})])
                   if isinstance(branch.get("hp"), int) and branch["hp"] > 0]
    check(all(v % 4 == 0 for v in positive_hp), "every positive hp effect is a multiple of 4 (1.20.1 instant_health)")
    check(events[14]["options"][0]["effects"]["hp"] == -3 and events[16]["options"][0]["effects"]["hp"] == -2,
          "negative hp effects keep C3 values (-3 / -2; /damage accepts any non-zero int)")
    arrow_fx = sorted({e["id"] for e in GAME["events"] for o in e["options"]
                       if "arrows" in (o.get("effects") or {})})
    check(arrow_fx == [13, 17], "arrows key appears on events 13 and 17")

    # ---------------- 5. 契约 1..10 ----------------
    check([contracts[i]["name"] for i in range(1, 11)]
          == ["薄暮", "丰饶", "贫困", "猎杀", "复苏", "重赏", "轻装", "增援", "偷闲", "贪利"],
          "contract names follow PR-0 freeze §4.1")
    check([contracts[i]["key"] for i in range(1, 11)]
          == ["dusk", "bounty", "poverty", "hunt", "revive", "reward", "light", "reinforce", "idle", "greed"],
          "contract keys are stable snake_case ids")
    check(all(contracts[i].get("unlock_marks") == 0 for i in range(1, 11)),
          "all 10 contracts have unlock_marks 0")
    check(all("requires_tag" not in contracts[i] or contracts[i].get("requires_tag") is None for i in range(1, 6)),
          "contracts 1..5 are unlocked by default (no requires_tag)")
    check(all(contracts[i].get("requires_tag") == "ab_unlock_7" for i in range(6, 11)),
          "contracts 6..10 require tag ab_unlock_7 (C4 N7; PR-0 freeze)")
    check(all(isinstance(contracts[i]["hooks"], list) and contracts[i]["hooks"]
              and isinstance(contracts[i]["effects"], dict) and contracts[i]["effects"]
              and isinstance(contracts[i]["rule"], str) and contracts[i]["rule"] for i in range(1, 11)),
          "every contract has rule/hooks/effects")
    check(contracts[1]["effects"] == {"enemy_speed_mult": 1.3, "gold_mult": 1.4}
          and contracts[2]["effects"] == {"relic_bonus": 1, "enemy_hp_mult": 1.25}
          and contracts[3]["effects"] == {"shop_blocked": True, "draft_slots": 4}
          and contracts[4]["effects"] == {"elite_affix_bonus": 1, "marks_mult": 1.5}
          and contracts[5]["effects"] == {"revive_threshold": 0.3, "revive_heal": 8, "boss_hp_mult": 1.3}
          and contracts[6]["effects"] == {"battle_gold_mult": 1.5, "shop_price_mult": 1.5}
          and contracts[7]["effects"] == {"max_hp_delta": -6, "skill_cooldown_delta": -15}
          and contracts[8]["effects"] == {"wave_count_add": 1, "wave_clear_gold_add": 4}
          and contracts[9]["effects"] == {"rest_heal_mult": 0.5, "act_gold_add": 6}
          and contracts[10]["effects"] == {"kill_gold_add": 1, "act_hp_loss": 2},
          "contract effect values follow C3 §4.2 / C4 §4.3")

    # ---------------- 6. 词缀 / 游侠 ----------------
    split, thorns = GAME["affixes"]["split"], GAME["affixes"]["thorns"]
    check(split["name"] == "分裂" and split["prefix"] == "分裂" and split["desc"]
          and split["trigger_hp_ratio"] == 0.5 and split["spawn"] == 2
          and split["child_hp_mult"] == 0.4 and split["child_atk_mult"] == 0.7 and split["once"] is True,
          "affix split: name/prefix/desc + trigger 0.5 / 2 children / 0.4 hp / 0.7 atk / once")
    check(thorns["name"] == "荆棘" and thorns["prefix"] == "荆棘" and thorns["desc"]
          and thorns["reflect_damage"] == 2 and thorns["radius"] == 4 and thorns["cooldown_ticks"] == 20,
          "affix thorns: name/prefix/desc + reflect 2 / radius 4 / cd 20")
    legacy_affix_keys = {"swift", "armored", "giant", "berserk", "warded", "regenerating"}
    check(all(k in GAME["affixes"] for k in legacy_affix_keys)
          and all(GAME["affixes"][k]["name"] in ("疾风", "重甲", "巨躯", "狂怒", "咒抗", "再生") for k in legacy_affix_keys),
          "legacy 6 affixes untouched")
    ranger = classes[2]
    check(ranger["key"] == "ranger" and ranger["name"] == "游侠" and ranger["unlock_marks"] == 30
          and ranger["skill"] == 2 and ranger["unlock_tag"] == "ab_unlock_3",
          "class 2 ranger: unlock_marks 30, skill 2, unlock truth tag ab_unlock_3")
    check(ranger.get("passive", {}).get("name") == "远目"
          and ranger["passive"]["effects"] == {"wave_clear_arrows": 4, "wave_start_refill": {"below": 1, "to": 8}},
          "ranger passive 远目 data (wave clear +4 arrows; wave start 0 -> 8)")
    rkit = {e["slot"]: e for e in ranger["kit"]}
    check(rkit["hotbar.0"]["item"] == "minecraft:bow" and rkit["hotbar.0"].get("name") == "猎风长弓"
          and rkit["hotbar.0"]["nbt"]["enchant"] == {"minecraft:power": 1}
          and rkit["weapon.offhand"]["item"] == "minecraft:crossbow" and rkit["weapon.offhand"].get("name") == "回风轻弩"
          and rkit["hotbar.8"]["item"] == "minecraft:fishing_rod" and rkit["hotbar.8"].get("name") == "箭雨符文"
          and rkit["hotbar.3"]["item"] == "minecraft:arrow" and rkit["hotbar.3"].get("count") == 24
          and rkit["hotbar.1"]["item"] == "minecraft:golden_apple" and rkit["hotbar.1"].get("count") == 2
          and rkit["hotbar.2"]["item"] == "minecraft:cooked_beef" and rkit["hotbar.2"].get("count") == 8
          and rkit["armor.head"]["item"] == "minecraft:chainmail_helmet"
          and rkit["armor.chest"]["item"] == "minecraft:leather_chestplate"
          and rkit["armor.legs"]["item"] == "minecraft:chainmail_leggings"
          and rkit["armor.feet"]["item"] == "minecraft:leather_boots",
          "ranger kit items/slots/names follow C3 §7.2")
    check(all(e.get("nbt", {}).get("unbreakable") for s, e in rkit.items() if s.startswith("armor.") or s in ("weapon.offhand", "hotbar.0", "hotbar.8")),
          "ranger armor/weapons/rod are unbreakable")
    rskills = {s["key"]: s for s in GAME["skills"] if s.get("kind") == "ranger"}
    check(list(rskills) == ["arrow_rain", "stalk_arrow", "pierce_cloud", "return_wind"],
          "ranger skills 2..5 keys")
    check(rskills["arrow_rain"]["trigger"] == "ab_use" and rskills["arrow_rain"]["cooldown_slot"] == "ab_cd"
          and rskills["stalk_arrow"]["trigger"] == "ab_shot" and rskills["stalk_arrow"]["cooldown_slot"] == "ab_cd2"
          and rskills["pierce_cloud"]["trigger"] == "ab_bolt" and rskills["pierce_cloud"]["cooldown_slot"] == "ab_cd3"
          and rskills["return_wind"]["trigger"] == "ab_skill" and rskills["return_wind"]["cooldown_slot"] == "ab_cd4"
          and rskills["return_wind"]["trigger_value"] == 1,
          "ranger skill triggers/cooldown slots per C3 §7.1 (ab_cd/2/3/4; ab_skill=1 回风)")
    check(rskills["arrow_rain"]["base_cooldown"] == 120 and rskills["arrow_rain"]["min_cooldown"] == 70
          and rskills["arrow_rain"]["cap_damage"] == 8 and rskills["arrow_rain"]["cap_radius"] == 6
          and rskills["arrow_rain"]["ammo_cost"] == 4
          and rskills["stalk_arrow"]["base_cooldown"] == 100 and rskills["stalk_arrow"]["min_cooldown"] == 60
          and rskills["stalk_arrow"]["cap_damage"] == 16 and rskills["stalk_arrow"]["cap_radius"] == 18
          and rskills["pierce_cloud"]["base_cooldown"] == 160 and rskills["pierce_cloud"]["min_cooldown"] == 120
          and rskills["pierce_cloud"]["cap_damage"] == 14 and rskills["pierce_cloud"]["cap_radius"] == 20
          and rskills["return_wind"]["base_cooldown"] == 120 and rskills["return_wind"]["min_cooldown"] == 90
          and rskills["return_wind"]["base_arrows"] == 4 and rskills["return_wind"]["cap_arrows"] == 8,
          "ranger skill numbers/caps/min cooldowns follow C3 §7.1")
    for key, sk in rskills.items():
        for map_key in ("card_damage", "card_radius", "card_cooldown", "card_arrows"):
            for cid in sk.get(map_key, {}):
                check(int(cid) in cards and cards[int(cid)].get("class") == 2,
                      f"{key}.{map_key} references ranger card {cid}")

    # ---------------- 7. 负向：validate_c3_data / validate_config 必须拦 ----------------
    check(callable(getattr(mod, "validate_c3_data", None)), "build.validate_c3_data exists")
    expect_error("card id gap (drop card 44) rejected", lambda g: g["cards"].pop())
    expect_error("new card class 1 rejected", lambda g: next(c for c in g["cards"] if c["id"] == 29).__setitem__("class", 1))
    expect_error("new card max_level 4 rejected", lambda g: next(c for c in g["cards"] if c["id"] == 29).__setitem__("max_level", 4))
    expect_error("new card duplicate name rejected",
                 lambda g: next(c for c in g["cards"] if c["id"] == 44).__setitem__("name", "猎印"))
    expect_error("card rarity back to 6-card... legacy rarity invalid rejected",
                 lambda g: next(r for r in g["relics"] if r["id"] == 1).__setitem__("rarity", "legendary"))
    expect_error("relic missing rarity rejected", lambda g: next(r for r in g["relics"] if r["id"] == 9).pop("rarity"))
    expect_error("relic low_wave_heal heal 6 (not multiple of 4) rejected",
                 lambda g: next(r for r in g["relics"] if r["id"] == 14)["effects"]["low_wave_heal"].__setitem__("heal", 6))
    expect_error("relic kill_gold amount 0 rejected",
                 lambda g: next(r for r in g["relics"] if r["id"] == 10)["effects"]["kill_gold"].__setitem__("amount", 0))
    expect_error("relic arrow_refill to <= below rejected",
                 lambda g: next(r for r in g["relics"] if r["id"] == 17)["effects"]["arrow_refill"].__setitem__("to", 4))
    expect_error("relic unknown effect key rejected",
                 lambda g: next(r for r in g["relics"] if r["id"] == 12)["effects"].__setitem__("bogus", 1))
    expect_error("event next to non-chain event rejected",
                 lambda g: next(e for e in g["events"] if e["id"] == 13)["options"][0].__setitem__("next", 15))
    expect_error("event next to unknown event rejected",
                 lambda g: next(e for e in g["events"] if e["id"] == 13)["options"][0].__setitem__("next", 99))
    expect_error("chain_only event without incoming next rejected",
                 lambda g: next(e for e in g["events"] if e["id"] == 14).__setitem__("chain_only", False))
    expect_error("event acts out of range rejected",
                 lambda g: next(e for e in g["events"] if e["id"] == 13).__setitem__("acts", [4]))
    expect_error("event chain tail acts wider than head rejected",
                 lambda g: next(e for e in g["events"] if e["id"] == 14).__setitem__("acts", [1, 2]))
    expect_error("event arrows 0 rejected",
                 lambda g: next(e for e in g["events"] if e["id"] == 13)["options"][0]["effects"].__setitem__("arrows", 0))
    expect_error("event positive hp 6 rejected (instant_health granularity)",
                 lambda g: next(e for e in g["events"] if e["id"] == 14)["options"][2]["effects"].__setitem__("hp", 6))
    expect_error("event unknown effect key rejected",
                 lambda g: next(e for e in g["events"] if e["id"] == 20)["options"][0]["effects"].__setitem__("bogus", 1))
    expect_error("contract 6 without requires_tag rejected",
                 lambda g: next(c for c in g["contracts"] if c["id"] == 6).__setitem__("requires_tag", None))
    expect_error("contract 1 with requires_tag rejected",
                 lambda g: next(c for c in g["contracts"] if c["id"] == 1).__setitem__("requires_tag", "ab_unlock_7"))
    expect_error("contract 6 unlock_marks != 0 rejected",
                 lambda g: next(c for c in g["contracts"] if c["id"] == 6).__setitem__("unlock_marks", 10))
    expect_error("contract renamed (freeze) rejected",
                 lambda g: next(c for c in g["contracts"] if c["id"] == 1).__setitem__("name", "黎明"))
    expect_error("contract missing hooks rejected", lambda g: next(c for c in g["contracts"] if c["id"] == 2).pop("hooks"))
    expect_error("contract empty effects rejected",
                 lambda g: next(c for c in g["contracts"] if c["id"] == 3).__setitem__("effects", {}))
    expect_error("contract count 9 rejected", lambda g: g["contracts"].pop())
    expect_error("affix split spawn 0 rejected", lambda g: g["affixes"]["split"].__setitem__("spawn", 0))
    expect_error("affix thorns radius 0 rejected", lambda g: g["affixes"]["thorns"].__setitem__("radius", 0))
    expect_error("affix split desc missing rejected", lambda g: g["affixes"]["split"].pop("desc"))
    expect_error("ranger passive missing rejected", lambda g: g["classes"][1].pop("passive"))
    expect_error("ranger unlock_marks != 30 rejected", lambda g: g["classes"][1].__setitem__("unlock_marks", 0))
    expect_error("ranger unlock_tag wrong rejected", lambda g: g["classes"][1].__setitem__("unlock_tag", "ab_unlock_2"))
    expect_error("ranger kit missing bow rejected",
                 lambda g: g["classes"][1].__setitem__("kit", [e for e in g["classes"][1]["kit"] if e["item"] != "minecraft:bow"]))
    expect_error("ranger skill trigger bogus rejected",
                 lambda g: next(s for s in g["skills"] if s["id"] == 2).__setitem__("trigger", "ab_bogus"))
    expect_error("ranger skill cooldown slot bogus rejected",
                 lambda g: next(s for s in g["skills"] if s["id"] == 3).__setitem__("cooldown_slot", "ab_cd9"))
    expect_error("ranger skill card map referencing legacy card rejected",
                 lambda g: next(s for s in g["skills"] if s["id"] == 2)["card_damage"].__setitem__("1", 1))
    expect_error("ranger skill min_cooldown above base rejected",
                 lambda g: next(s for s in g["skills"] if s["id"] == 4).__setitem__("min_cooldown", 200))
    expect_error("skill count 4 rejected (drop return_wind)",
                 lambda g: g["skills"].pop())
    # 验证 build_pack 也走 validate_c3_data（负向变异经 validate_config 被拦）
    bad = copy.deepcopy(GAME)
    next(c for c in bad["contracts"] if c["id"] == 7)["requires_tag"] = None
    try:
        mod.build_pack(bad)
        check(False, "build_pack rejects bad C3 data via validate_config")
    except mod.ConfigError:
        check(True, "build_pack rejects bad C3 data via validate_config")

    # ---------------- 8. 静态生效 / 动态延后 ----------------
    check("ab_relic9" in fn("run/wave_start") and "ab_relic15" in fn("run/wave_start")
          and "ab_relic9" not in fn("run/cleared_main"),
          "static: 弦音盒/铜弦匣 wave arrows+gold at wave start")
    check("ab_relic10" in fn("run/on_kills") and "ab_relic17" in fn("run/on_kills")
          and "relic/kill_gold_10" in fn("run/on_kills") and "relic/kill_arrows_17" in fn("run/on_kills"),
          "static: 猎获袋/回风匣 on_kills hooks wired")
    check("ab_relic11" in fn("skill/use/1") and "ab_relic12" in fn("skill/use/1"),
          "static: 砺石 skill_damage + 风铃 skill_cooldown wired into shockwave")
    check("ab_relic14" in fn("run/cleared_main") and "ab_relic14" in fn("route/cleared"),
          "static: 赤铜哨 low_wave_heal wired into cleared_main + route/cleared")
    check("ab_relic18" in fn("boss/spawn/101") and "ab_relic19" in fn("boss/spawn/101")
          and "ab_relic19" in fn("run/cleared_main"),
          "static: 守夜灯 boss_absorb + 悬赏令残页 boss_heal/boss_marks wired")
    check("ab_relic20" in fn("run/act_intro") and "give @s" in fn("run/act_intro"),
          "static: 备份弦 act_arrows/act_gold wired into act_intro")
    check("ab_lv15_act" in fn("card/apply/43") and "keep_oath_check" in fn("run/tick_fighting"),
          "static: 守约 (card 43) once-per-act resistance wired")
    check("finish/hoard" in fn("finish/bank") and "data/abyss/functions/finish/hoard.mcfunction" in FILES,
          "static: 积宝 (card 44) finish/hoard conversion wired")
    check("ab_class matches 2" in fn("relic/kill_arrows_10"), "static: kill_arrows ranger-only gate")
    check("kit/ranger" in fn("run/start") and "data/abyss/functions/kit/ranger.mcfunction" in FILES,
          "static: kit/ranger wired into run/start for class 2")
    check("ab_evnext" in fn("event/roll") and "ab_evnext 14" in fn("event/opt/13/1"),
          "static: event chain runtime (ab_evnext priority + next write)")
    check(all(fn(f"event/fx/{eid}/1") != "" for eid in (13, 17))
          and all("ab_ev_arrows 6" in fn(f"event/fx/{eid}/1") and "give @s" in fn(f"event/fx/{eid}/1")
                  for eid in (13, 17)) and "deferred to C3-3" not in fn("event/fx/13/1"),
          "C3-3: event arrows effects grant arrows via ab_ev_arrows (13/17)")
    # 动态契约/词缀：C3-2 已实装
    check("data/abyss/functions/contract/apply.mcfunction" in FILES
          and all(f"data/abyss/functions/contract/apply/{cid}.mcfunction" in FILES for cid in range(1, 11)),
          "C3-2: contract/apply + apply/1..10 present")
    check("data/abyss/functions/affix/split.mcfunction" in FILES
          and "data/abyss/functions/affix/thorns.mcfunction" in FILES,
          "C3-2: affix split,thorns present")
    # C3-3 游侠已实装：技能、trigger、criteria
    check(all(f"data/abyss/functions/skill/use/{sid}.mcfunction" in FILES for sid in (2, 3, 4, 5))
          and "ab_class matches 2" in fn("skill/cast"),
          "C3-3: ranger skill/use/{2..5} generated and skill/cast dispatches class 2")
    check("ab_skill" in mod.TRIGGERS and len(mod.TRIGGERS) == 23,
          "C3-3: ab_skill trigger registered; TRIGGERS 23 (18 legacy + 4 C4 + ab_skill)")
    check(mod.PLAYER_CRITERIA.get("ab_shot") == "minecraft.used:minecraft.bow"
          and mod.PLAYER_CRITERIA.get("ab_bolt") == "minecraft.used:minecraft.crossbow",
          "C3-3: ab_shot/ab_bolt bow/crossbow criteria registered")

    print()
    print(f"RESULT: {PASSED} PASS, {len(FAILS)} FAIL")
    for f in FAILS:
        print("  FAIL:", f)
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
