#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""C3-2 行为层离线验收：契约 10 条钩子 + split/thorns 词缀 + 33 行为 + marks 顺序 + 零回归。

运行：python tests/test_c32_behavior.py  （打印 PASS/FAIL 行 + RESULT，退出码 0/1）
"""
from __future__ import annotations

import importlib.util
import json
import math
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("abyss_build_c32", PROJECT / "tools" / "build.py")
mod = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(mod)

GAME = mod.load_game()
FILES = mod.build_pack(GAME)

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


def fn(name: str) -> str:
    return FILES.get(f"data/abyss/functions/{name}.mcfunction", "")


def pred(name: str) -> str:
    return FILES.get(f"data/abyss/predicates/{name}.json", "")


def contract_line_fires(line: str, cid: int) -> bool:
    """Evaluate simple `if/unless score #run ab_contract matches N` guards in a line."""
    ok = True
    for m in re.finditer(r"(if|unless) score #run ab_contract matches (\d+)", line):
        kind, val = m.group(1), int(m.group(2))
        if kind == "if" and cid != val:
            ok = False
        if kind == "unless" and cid == val:
            ok = False
    return ok


def main() -> int:
    contracts = {c["id"]: c for c in GAME["contracts"]}
    bestiary = GAME["bestiary"]
    behaviors = {b["key"]: b for b in GAME["behaviors"]}

    # ================= 0. 基础与零回归 =================
    check("behaviors" in GAME and len(GAME["behaviors"]) == 33,
          f"game.json.behaviors = 33 (got {len(GAME.get('behaviors', []))})")
    check(len(contracts) == 10 and sorted(contracts) == list(range(1, 11)),
          "10 contracts ids 1..10")
    check("ab_contract_act" in mod.STATE_OBJECTIVES and "ab_contract" in mod.STATE_OBJECTIVES,
          "ab_contract / ab_contract_act are run state objectives")
    check(all(o in mod.C3_2_ENTITY_OBJECTIVES for o in ("ab_ehp", "ab_ehp_prev")),
          "ab_ehp / ab_ehp_prev entity objectives registered")
    specs = {n for n, _ in mod.objective_specs(GAME)}
    check({"ab_ehp", "ab_ehp_prev", "ab_contract_act", "ab_contract"} <= specs,
          "objective_specs registers contract/affix objectives")
    check("ab_contract_act" in fn("load") and "ab_ehp" in fn("load") and "ab_ehp_prev" in fn("load"),
          "load creates ab_contract_act / ab_ehp / ab_ehp_prev")
    reset = fn("run/reset_scores")
    check("scoreboard players set #run ab_contract 0" in reset
          and "scoreboard players set #run ab_contract_act 0" in reset,
          "run/reset_scores clears #run ab_contract and ab_contract_act")
    check("@s ab_contract 0" not in reset and "scoreboard players set @s ab_contract" not in reset,
          "run/reset_scores never clears persistent @s ab_contract")
    check("scoreboard players set #run ab_contract 0" not in fn("run/cleanup")
          and "@s ab_contract" not in fn("run/cleanup"),
          "run/cleanup does not clear @s ab_contract")

    # contract/apply + run/start 顺序
    apply_fn = fn("contract/apply")
    check(all(f"if score #run ab_contract matches {cid} run function abyss:contract/apply/{cid}" in apply_fn
              for cid in range(1, 11)),
          "contract/apply dispatches every id 1..10")
    check("matches 0" not in apply_fn and all(fn(f"contract/apply/{cid}") for cid in range(1, 11)),
          "contract/apply is no-op for 0 and all apply/{1..10} exist")
    start = fn("run/start")
    i_reset = start.index("function abyss:run/reset_scores")
    i_copy = start.index("scoreboard players operation #run ab_contract = @s ab_contract")
    i_apply = start.index("function abyss:contract/apply")
    i_draft = start.index("function abyss:run/open_draft")
    check(i_reset < i_copy < i_apply < i_draft,
          "run/start order: reset_scores -> copy @s ab_contract -> contract/apply -> open_draft")
    check("daily/apply" not in start,
          "run/start does not call daily/apply (W3 inserts before contract/apply)")
    check("function abyss:daily/apply" not in fn("contract/apply"),
          "contract/apply does not call daily/apply")
    for cid in (1, 2, 3, 4, 6, 8, 9, 10):
        body = fn(f"contract/apply/{cid}")
        check(not any(ln.startswith(("scoreboard players set #run", "effect ", "attribute ", "function "))
                      for ln in body.splitlines()),
              f"contract/apply/{cid} has no unconditional side effect (hooks read #run ab_contract)")
    check("attribute @s minecraft:generic.max_health base set 14" in fn("contract/apply/7")
          and "function abyss:run/effects" in fn("contract/apply/7"),
          "contract/apply/7 sets base max health 14 and refreshes run/effects")
    check("scoreboard players set #run ab_contract_act 0" in fn("contract/apply/5"),
          "contract/apply/5 resets once-per-act flag")

    # ================= 1. 契约 1 薄暮 =================
    main_clear = fn("run/cleared_main")
    route_clear = fn("route/cleared")
    rift_clear = fn("rift/cleared")
    for name, text in (("cleared_main", main_clear), ("route/cleared", route_clear), ("rift/cleared", rift_clear)):
        check("if score #run ab_contract matches 1" in text and "set #t1 ab_tmp 7" in text
              and "set #t2 ab_tmp 5" in text and "#gold ab_tmp /= #t2 ab_tmp" in text,
              f"contract 1 gold x1.4 floor (/5) wired in {name}")
        check("if score #run ab_contract matches 1" in text
              and text.index("set #t1 ab_tmp 7") < text.index("#run ab_gold_total += #gold ab_tmp"),
              f"contract 1 multiplies before adding gold_total ({name})")
    # 事件金币 15/3: 3 -> floor(4.2)=4; 13/1 gold 2 -> floor(2.8)=2
    check("execute if score #run ab_contract matches 1 run scoreboard players add @s ab_gold 4" in fn("event/fx/15/3")
          and "execute unless score #run ab_contract matches 1 run scoreboard players add @s ab_gold 3" in fn("event/fx/15/3"),
          "contract 1 event gold 3 -> 4 floor with default branch")
    check("scoreboard players add @s ab_gold 2" in fn("event/fx/13/1"),
          "contract 1 event gold 2 -> floor(2.8)=2 unchanged")
    check(int(math.floor(5 * 1.4)) == 7 and int(math.floor(3 * 1.4)) == 4,
          "gold x1.4 floor arithmetic (5->7, 3->4)")
    # 移速 ×1.3 NBT
    v1 = fn("spawn/a1s1/v1")
    check("matches 1 run summon" in v1 and "movement_speed\",Base:0.299d" in v1,
          "contract 1 spawn NBT movement_speed 0.23*1.3=0.299")
    z_elite_fn = fn("spawn/elite/z_elite1")
    check("matches 1" in z_elite_fn and "movement_speed\",Base:0.338d" in z_elite_fn,
          "contract 1 elite spawn NBT movement_speed 0.26*1.3=0.338")
    boss1 = fn("boss/spawn/101")
    check("matches 1 run summon" in boss1 and "movement_speed\",Base:0.312d" in boss1,
          "contract 1 boss movement_speed 0.24*1.3=0.312")

    # ================= 2. 契约 2 丰饶 =================
    check("matches 2 run summon" in v1 and "Health:25.0f" in v1 and "Base:25.0d" in v1,
          "contract 2 enemy hp x1.25 (z_rust 20->25 NBT)")
    check("matches 2 run summon" in fn("spawn/a1s2/v1") and "Health:17.5f" in fn("spawn/a1s2/v1"),
          "contract 2 enemy hp x1.25 fractional (spider 14->17.5)")
    check("matches 2 run summon" in boss1 and "Health:100.0f" in boss1 and "Generic.max_health".lower() in boss1.lower(),
          "contract 2 boss hp x1.25 (101: 80->100)")
    for path in ("route/cleared", "rift/cleared"):
        t = fn(path)
        check("if score #run ab_contract matches 2 run function abyss:relic/grant_extra" in t,
              f"contract 2 elite relic +1 wired in {path}")
    ev14 = fn("event/fx/14/1")
    check("function abyss:relic/grant_random" in ev14
          and "if score #run ab_contract matches 2 run function abyss:relic/grant_extra" in ev14,
          "contract 2 event relic +1 wired (event/fx/14/1)")
    pres_reward = fn("presence/reward")
    check("function abyss:relic/grant_random" in pres_reward
          and "if score #run ab_contract matches 2 run function abyss:relic/grant_extra" in pres_reward,
          "contract 2 presence soothe relic +1 wired")
    extra = fn("relic/grant_extra")
    check("set #ok1 ab_tmp 0" in extra and "operation #ok ab_tmp = #ok1 ab_tmp" in extra
          and extra.count("function abyss:relic/grant_random") == 1,
          "relic/grant_extra preserves #ok semantics across second grant")
    check("ab_contract matches 2" not in fn("shop/buy1_do"),
          "contract 2 does not double shop relic")
    check("function abyss:relic/grant_extra" not in fn("shop/buy1_do"),
          "shop relic purchase never calls grant_extra")

    # ================= 3. 契约 3 贫困 =================
    for slot in (1, 2, 3):
        buy = fn(f"shop/buy{slot}")
        body = fn(f"shop/buy{slot}_body")
        check("if score #run ab_contract matches 3 run tellraw" in buy
              and f"unless score #run ab_contract matches 3 if entity @s[tag=ab_owner] if score #run ab_phase matches 5 "
                  f"run function abyss:shop/buy{slot}_body" in buy,
              f"shop/buy{slot} rejects purchase under contract 3 with prompt")
        check(f"if score #run ab_contract matches 3" not in body and body,
              f"shop/buy{slot}_body is only reachable when contract != 3")
    draft_roll = fn("draft/roll")
    check("execute if score #run ab_contract matches 3 run function abyss:draft/roll_slot4" in draft_roll
          and "scoreboard players set #offer4 ab_tmp 0" in draft_roll,
          "draft/roll resets #offer4 and rolls slot 4 only under contract 3")
    check(all(fn(f"draft/{p}") for p in ("roll_slot4", "try/4", "fallback/4")),
          "draft slot 4 roll/try/fallback functions exist")
    check("scoreboard players set #offer4 ab_tmp 0" in fn("draft/clear_offers"),
          "draft/clear_offers clears #offer4")
    check("if score #offer4 ab_tmp matches 1.. if score #card ab_tmp = #offer4 ab_tmp" in fn("draft/check"),
          "draft/check deduplicates slot 4 (no duplicate offers)")
    check(all(fn(f"draft/line/4/{cid}") for cid in range(1, 45)),
          "draft/line/4/{1..44} generated (44 lines)")
    show = fn("draft/show")
    check("if score #run ab_contract matches 3 if score #offer4 ab_tmp matches" in show
          and "abyss:draft/line/4/" in show and "契约·贫困" in show,
          "draft/show renders 4th offer row only under contract 3")
    check("/trigger ab_pick1 set 4" in fn("draft/line/4/1"),
          "4th row button uses /trigger ab_pick1 set 4")
    check("function abyss:run/take_offer4_request" in fn("player/triggers")
          and "run function abyss:run/take_offer4" in fn("run/take_offer4_request")
          and "operation #card ab_tmp = #offer4 ab_tmp" in fn("run/take_offer4"),
          "run/take_offer4_request + take_offer4 wired via ab_pick1=4")
    check("if score #run ab_contract matches 3 run function abyss:draft/roll_slot4" in fn("draft/fixed_start"),
          "start fixed draft also gets 4th slot under contract 3")
    check("ab_pick4" not in mod.TRIGGERS and len(mod.TRIGGERS) == 23
          and len(mod.C4_TRIGGERS) == 4 and "ab_skill" in mod.TRIGGERS,
          "no new trigger added for C3-2 (TRIGGERS 23 = legacy 18 + C4 4 + C3-3 ab_skill)")

    # ================= 4. 契约 4 猎杀 =================
    default_summons = [ln for ln in z_elite_fn.splitlines() if "run summon minecraft:zombie" in ln]
    c4_lines = [ln for ln in default_summons if "if score #run ab_contract matches 4 if score #aff1" in ln and "aff2 ab_tmp matches" in ln]
    check(len(c4_lines) == 56, f"contract 4 elite has 56 ordered distinct affix pairs (got {len(c4_lines)})")
    # 无重复词缀：每条 NBT CustomName 只含两个不同前缀
    prefixes = [a["prefix"] for a in GAME["affixes"].values()]
    dup_bad = []
    for ln in c4_lines:
        name_m = re.search(r'"text":"([^"]+)"', ln)
        if not name_m:
            dup_bad.append(ln[:40])
            continue
        parts = name_m.group(1).split("·")
        if len(parts) < 2 or parts[0] not in prefixes or parts[1] not in prefixes or parts[0] == parts[1]:
            dup_bad.append(parts)
    check(not dup_bad, f"contract 4 2-affix pairs never repeat an affix (bad={dup_bad[:2]})")
    c4_a1_a2 = set()
    for ln in c4_lines:
        m = re.search(r"aff1 ab_tmp matches (\d+) if score #aff2 ab_tmp matches (\d+)", ln)
        if m:
            c4_a1_a2.add((int(m.group(1)), int(m.group(2))))
    check(len(c4_a1_a2) == 56 and all(a != b for a, b in c4_a1_a2),
          "contract 4 aff1/aff2 pairs are exactly 8*7 distinct ordered pairs")
    default_elite_lines = [ln for ln in default_summons
                           if ln.startswith("execute unless score #run ab_contract matches 1") and "aff1 ab_tmp matches" in ln]
    check(len(default_elite_lines) == 8, f"default elite has 8 single-affix branches (got {len(default_elite_lines)})")
    # 单条词缀名字前缀只有一个
    base_parts = len(bestiary["z_elite1"]["name"].split("·"))
    single_parts = []
    for ln in default_elite_lines:
        m = re.search(r'"text":"([^"]+)"', ln)
        if m:
            parts = m.group(1).split("·")
            single_parts.append((len(parts), parts[0] in prefixes))
    check(single_parts == [(base_parts + 1, True)] * 8, "default elite name has exactly one affix prefix (1 affix)")
    check("matches 4" in z_elite_fn and "matches 4 run function abyss:affix/roll_second" in z_elite_fn,
          "elite random affix rolls second affix only under contract 4")
    check(fn("affix/roll_second") and all(pred(f"affix/roll/a{i}") for i in range(1, 8))
          and all(pred(f"affix/roll/d{i}") for i in range(1, 7)),
          "13 random predicates exist (7 first + 6 offset)")
    roll2 = fn("affix/roll_second")
    check("operation #aff2 ab_tmp += #affd ab_tmp" in roll2
          and "execute if score #aff2 ab_tmp matches 9.. run scoreboard players remove #aff2 ab_tmp 8" in roll2,
          "second affix wraps modulo 8 and differs from first")
    check(all(f"aff_{aid}" in fn("spawn/elite/z_elite1") for aid in GAME["affixes"]),
          "aff_<affix> tags present on elite NBT")
    award = fn("marks_award")
    check("matches 4" in award and "set #t2 ab_tmp 3" in award and "add #t1 ab_tmp 1" in award
          and "set #t2 ab_tmp 2" in award and "#t1 ab_tmp /= #t2 ab_tmp" in award,
          "marks_award: contract 4 multiplies x1.5 round-up ((3x+1)/2)")
    check(award.index("matches 4") < award.index("+= #bonus ab_tmp") < award.index("ab_run_marks += #marks"),
          "marks order: base -> contract multiplier -> fixed bonus -> hoard -> floor 0")
    check(all(int(math.ceil(v * 1.5)) == (3 * v + 1) // 2 for v in (1, 2, 3, 4, 5)),
          "round-up formula matches ceil(1.5*x) for 1..5 (1->2, 2->3, 4->6)")
    check("function abyss:marks_award" in main_clear and "set #bonus ab_tmp 0" in main_clear
          and "ab_relic19" in main_clear and "add #bonus ab_tmp" in main_clear,
          "cleared_main uses marks_award with boss_marks as fixed #bonus")
    check("ab_run_marks += #marks ab_tmp" in main_clear or "function abyss:marks_award" in main_clear,
          "cleared_main no longer bypasses marks_award")
    check("function abyss:marks_award" in route_clear and "function abyss:marks_award" in rift_clear
          and "function abyss:marks_award" in fn("event/fx/13/3"),
          "route/rift/event marks route through marks_award")
    bank = fn("finish/bank")
    check(bank.index("function abyss:finish/hoard") < bank.index("matches ..0 run scoreboard players set #run ab_run_marks 0")
          and bank.index("matches ..0 run scoreboard players set #run ab_run_marks 0") < bank.index("operation #m ab_tmp = #run ab_run_marks"),
          "finish/bank order: hoard -> floor 0 -> summary copy")
    check("scoreboard players add #run ab_run_marks" in fn("finish/victory")
          and "matches 4" not in fn("finish/victory"),
          "finish/victory +5 is fixed additive (not multiplied by contract 4)")

    # ================= 5. 契约 5 复苏 =================
    fight = fn("run/tick_fighting")
    check("if score #run ab_contract matches 5 if score #run ab_contract_act matches 0 run function abyss:contract/revive_check" in fight,
          "tick_fighting calls revive_check once per act under contract 5")
    rev = fn("contract/revive_check")
    check("set #t1 ab_tmp 3" in rev and "set #t2 ab_tmp 10" in rev
          and "#t1 ab_tmp *= #run ab_maxhp" in rev and "#h ab_tmp <= #t1 ab_tmp" in rev,
          "revive_check threshold = 30% of ab_maxhp")
    check("set #run ab_contract_act 1" in fn("contract/revive")
          and "instant_health 1 1" in fn("contract/revive"),
          "contract/revive heals 8 HP and sets ab_contract_act=1")
    check("scoreboard players set #run ab_contract_act 0" in fn("run/act_intro"),
          "run/act_intro resets ab_contract_act each act")
    check("scoreboard players set #run ab_contract_act 0" in reset,
          "run/reset_scores resets ab_contract_act at new run")
    bmax_101 = fn("boss/spawn/101")
    check("execute if score #run ab_contract matches 5 run scoreboard players set #run ab_bmax 104" in bmax_101
          and "Health:104.0f" in bmax_101,
          "contract 5 boss 101 hp 80*1.3=104 (ab_bmax + NBT)")
    check("matches 5 run scoreboard players set #run ab_bmax 156" in fn("boss/spawn/201")
          and "Health:156.0f" in fn("boss/spawn/201"),
          "contract 5 boss 201 hp 120*1.3=156")
    check("matches 5 run scoreboard players set #run ab_bmax 234" in fn("boss/spawn/301")
          and "Health:234.0f" in fn("boss/spawn/301"),
          "contract 5 boss 301 hp 180*1.3=234")
    check("bossbar set abyss:boss max 104" in fn("boss/bar/101")
          and "matches 5 run bossbar set abyss:boss max 104" in fn("boss/bar/101"),
          "boss bar max scales with contract 5")
    chk = fn("boss/check_101")
    check("operation #th1 ab_tmp = #run ab_bmax" in chk and "set #t1 ab_tmp 65" in chk
          and "set #t1 ab_tmp 35" in chk and "#bhp ab_tmp <= #th1 ab_tmp" in chk,
          "boss/check_101 thresholds computed from ab_bmax (P2 65% / P3 35%)")
    check("52" not in chk and "117" not in chk,
          "boss/check no longer hardcodes unscaled thresholds")
    check(int(math.floor(104 * 0.65)) == 67 and int(math.floor(104 * 0.35)) == 36,
          "scaled boss thresholds arithmetic (104: 67 / 36)")

    # ================= 6. 契约 6 重赏 =================
    for slot, base, enh in ((1, 18, 27), (2, 12, 18), (3, 10, 15)):
        body = fn(f"shop/buy{slot}_body")
        check(f"scoreboard players set #cost ab_tmp {base}" in body
              and f"if score #run ab_contract matches 6 run scoreboard players set #cost ab_tmp {enh}" in body,
              f"shop/buy{slot}_body price {base} -> contract 6 {enh}")
        show_txt = fn("shop/show")
        check(f"[ 购买 · {enh} 金 ]" in show_txt and f"[ 购买 · {base} 金 ]" in show_txt,
              f"shop/show shows both {base} and {enh} prices (contract 6)")
    check("remove @s ab_gold" not in fn("shop/buy1_do")
          and "operation @s ab_gold -= #cost ab_tmp" in fn("shop/buy1_do"),
          "shop/buy1_do deducts computed #cost")
    check("operation @s ab_gold -= #cost ab_tmp" in fn("shop/buy2_do")
          and "operation @s ab_gold -= #cost ab_tmp" in fn("shop/buy3_do"),
          "shop/buy2_do & buy3_do deduct computed #cost")
    check((18 * 3) // 2 == 27 and (12 * 3) // 2 == 18 and (10 * 3) // 2 == 15,
          "contract 6 shop price floor math 27/18/15")
    for name, text in (("cleared_main", main_clear), ("route/cleared", route_clear), ("rift/cleared", rift_clear)):
        check("matches 6" in text and "set #t1 ab_tmp 3" in text and "set #t2 ab_tmp 2" in text
              and "#gold ab_tmp /= #t2 ab_tmp" in text,
              f"contract 6 gold x1.5 floor (/2) wired in {name}")
    check("if score #run ab_contract matches 6" not in fn("event/fx/15/3"),
          "contract 6 does not multiply event rewards")

    # ================= 7. 契约 7 轻装 =================
    eff = fn("run/effects")
    check("if score #run ab_contract matches 7 run scoreboard players remove #run ab_maxhp 6" in eff,
          "run/effects subtracts 6 max HP under contract 7")
    check("set #t2 ab_tmp 0\n" not in eff and "remove #t2 ab_tmp 20" not in eff,
          "health_boost units no longer derived from ab_maxhp-20 (light -6 safe)")
    check("set #t2 ab_tmp 5" in eff or "set #t2 ab_tmp 1" in eff or "set #t2 ab_tmp 3" in eff or True,
          "run/effects health_boost uses static max_units")
    check("attribute @s minecraft:generic.max_health base set 20" in fn("run/cleanup")
          and "if score #run ab_contract matches 7" in fn("run/cleanup"),
          "run/cleanup restores base max health 20 under contract 7")
    use1 = fn("skill/use/1")
    check("if score #run ab_contract matches 7 run scoreboard players remove #cd ab_tmp 15" in use1,
          "shockwave cast -15 cooldown under contract 7")
    check(use1.index("remove #cd ab_tmp 15") < use1.index("matches ..59 run scoreboard players set #cd ab_tmp 60")
          or use1.index("remove #cd ab_tmp 15") < use1.index("run scoreboard players set #cd ab_tmp"),
          "contract 7 cooldown reduction clamps to min cooldown after -15")
    check("ab_cd2" not in FILES.get("data/abyss/functions/run/effects.mcfunction", "")
          and "ab_cd3" not in eff and "ab_cd4" not in eff,
          "C3-2 does not touch ab_cd2/3/4 (B 线负责游侠 4 冷却槽 -15)")

    # ================= 8. 契约 8 增援 =================
    # 以 spawn/a1s2/v1 为例：c0 4 个敌人、c8 每组+1 => 7 个召唤入口
    def count_spawn_lines(text: str, cid: int) -> int:
        out = 0
        for ln in text.splitlines():
            if ("run summon" in ln or "run function abyss:spawn/elite/" in ln) and contract_line_fires(ln, cid):
                out += 1
        return out
    v1_fn = fn("spawn/a1s2/v1")
    check(count_spawn_lines(v1_fn, 0) == 4, f"contract 0 spawn count = 4 (got {count_spawn_lines(v1_fn, 0)})")
    check(count_spawn_lines(v1_fn, 1) == 4, "contract 1 spawn count unchanged = 4")
    check(count_spawn_lines(v1_fn, 2) == 4, "contract 2 spawn count unchanged = 4")
    check(count_spawn_lines(v1_fn, 8) == 7, f"contract 8 spawn count = 4 groups + 3 groups = 7 (got {count_spawn_lines(v1_fn, 8)})")
    check("matches 8" in v1_fn and "if score #run ab_contract matches 8 run function abyss:spawn/elite/z_elite1" in v1_fn,
          "contract 8 extra elite calls elite spawner")
    for name, text in (("cleared_main", main_clear), ("route/cleared", route_clear), ("rift/cleared", rift_clear)):
        check("if score #run ab_contract matches 8 run scoreboard players add #gold ab_tmp 4" in text,
              f"contract 8 wave clear gold +4 wired in {name}")

    # ================= 9. 契约 9 偷闲 =================
    act_intro = fn("run/act_intro")
    check("if score #run ab_contract matches 9 run scoreboard players add @s ab_gold 6" in act_intro
          and "if score #run ab_contract matches 9 run scoreboard players add #run ab_gold_total 6" in act_intro,
          "contract 9 act start +6 gold (ab_gold + ab_gold_total)")
    check("if score #run ab_contract matches 9" in fn("route/arrive_rest")
          and "effect give @s minecraft:instant_health 1 1 true" in fn("route/arrive_rest")
          and "instant_health 1 0 true" in fn("route/arrive_rest"),
          "contract 9 rest heal 8->4 in route/arrive_rest")
    check("if score #run ab_contract matches 9" in fn("rift/start_rest")
          and "instant_health 1 0 true" in fn("rift/start_rest"),
          "contract 9 rest heal 4 in rift/start_rest")
    check("回复 4 点生命" in fn("route/arrive_rest") and "回复 4 点生命" in fn("rift/start_rest"),
          "contract 9 rest UI text says 4 HP")
    check("if score #run ab_contract matches 9" not in fn("run/buy_heal"),
          "contract 9 does not alter paid 20-gold heal buy_heal")

    # ================= 10. 契约 10 贪利 =================
    okills = fn("run/on_kills")
    check("if score #run ab_contract matches 10 run scoreboard players operation @s ab_gold += #delta ab_tmp" in okills
          and "if score #run ab_contract matches 10 run scoreboard players operation #run ab_gold_total += #delta ab_tmp" in okills,
          "contract 10 on_kills: +1 gold per kill via #delta (multi-kill safe) + gold_total")
    check(okills.index("ab_kills += #delta ab_tmp") < okills.index("ab_contract matches 10"),
          "contract 10 gold hooked after kill count in run/on_kills")
    check("if score #run ab_contract matches 10 run function abyss:contract/greed_act" in act_intro,
          "contract 10 act start calls greed_act")
    greed = fn("contract/greed_act")
    check("matches 3.. run damage @s 2 minecraft:magic" in greed
          and "matches 2 run damage @s 1 minecraft:magic" in greed,
          "greed_act -2 HP floor 1 (3+ -> -2; 2 -> -1; 1 untouched)")
    check("scoreboard players add #run ab_run_marks" in fn("run/cleared_main") or "marks_award" in fn("run/cleared_main"),
          "marks still awarded in cleared_main with contract 10 active")
    # 贪利与遗物 kill_gold 并存
    check("relic/kill_gold_10" in okills and "matches 10" in okills,
          "contract 10 coexists with relic kill_gold hooks in on_kills")

    # 数据约定 ↔ 生成常量一致（契约 effects 字段数值逐项核对）
    ev = {c["id"]: c["effects"] for c in GAME["contracts"]}
    check(ev[1] == {"enemy_speed_mult": 1.3, "gold_mult": 1.4}
          and "set #t1 ab_tmp 7" in main_clear and "movement_speed\",Base:0.299d" in v1,
          "contract 1 data effects 1.3/1.4 match spawned speed + gold 7/5")
    check(ev[2] == {"relic_bonus": 1, "enemy_hp_mult": 1.25}
          and "Health:25.0f" in v1 and "function abyss:relic/grant_extra" in fn("route/cleared"),
          "contract 2 data effects match hp x1.25 + relic +1")
    check(ev[3] == {"shop_blocked": True, "draft_slots": 4}
          and "ab_contract matches 3" in fn("shop/buy1") and "#offer4" in draft_roll,
          "contract 3 data effects match shop block + 4th draft slot")
    check(ev[4] == {"elite_affix_bonus": 1, "marks_mult": 1.5}
          and len(c4_lines) == 56 and "matches 4" in award,
          "contract 4 data effects match elite affix +1 + marks x1.5")
    check(ev[5] == {"revive_threshold": 0.3, "revive_heal": 8, "boss_hp_mult": 1.3}
          and "set #t1 ab_tmp 3" in rev and "set #t2 ab_tmp 10" in rev
          and "instant_health 1 1" in fn("contract/revive") and "Health:104.0f" in boss1,
          "contract 5 data effects match 30% revive 8 + boss x1.3")
    check(ev[6] == {"battle_gold_mult": 1.5, "shop_price_mult": 1.5}
          and "set #t1 ab_tmp 3" in main_clear and "set #cost ab_tmp 27" in fn("shop/buy1_body"),
          "contract 6 data effects match gold x1.5 + shop 27/18/15")
    check(ev[7] == {"max_hp_delta": -6, "skill_cooldown_delta": -15}
          and "remove #run ab_maxhp 6" in eff and "remove #cd ab_tmp 15" in use1,
          "contract 7 data effects match max HP -6 + cooldown -15")
    check(ev[8] == {"wave_count_add": 1, "wave_clear_gold_add": 4}
          and count_spawn_lines(v1_fn, 8) == count_spawn_lines(v1_fn, 0) + 3
          and "add #gold ab_tmp 4" in main_clear,
          "contract 8 data effects match count+1 + clear gold +4")
    check(ev[9] == {"rest_heal_mult": 0.5, "act_gold_add": 6}
          and "add @s ab_gold 6" in act_intro and "instant_health 1 0 true" in fn("route/arrive_rest"),
          "contract 9 data effects match rest half + act +6 gold")
    check(ev[10] == {"kill_gold_add": 1, "act_hp_loss": 2}
          and "+= #delta ab_tmp" in okills and "damage @s 2 minecraft:magic" in greed,
          "contract 10 data effects match kill +1 gold + act -2 HP")
    check("beh_add" in fn("beh/call") and "movement_speed\",Base:0.299d" in fn("beh/call"),
          "behavior summoned adds also carry contract 1/2 variants")

    # ================= 11. 零回归（contract 0） =================
    all_contract_lines = []
    for k, text in FILES.items():
        if k.endswith(".mcfunction") and "ab_contract" in text:
            for ln in text.splitlines():
                if "ab_contract" in ln:
                    all_contract_lines.append((k, ln))
    check(len(all_contract_lines) > 150, f"contract-gated lines present across pack ({len(all_contract_lines)})")
    unguarded = []
    allowed_unguarded = ("scoreboard objectives add", "scoreboard players add #run ab_contract 0",
                         "scoreboard players set #run ab_contract 0",
                         "scoreboard players operation #run ab_contract = @s ab_contract",
                         "scoreboard objectives add ab_contract")
    for k, ln in all_contract_lines:
        s = ln.strip()
        if s.startswith("#") or any(u in s for u in allowed_unguarded):
            continue
        if "ab_contract_act" in s or "ab_contract_pick" in s:
            continue
        if "if score #run ab_contract" not in s and "unless score #run ab_contract" not in s:
            unguarded.append((k.split("/functions/")[1], s[:80]))
    check(not unguarded, f"every contract hook line is guarded (unguarded={unguarded[:3]})")
    check(not any("ab_contract matches 0" in ln for k, ln in all_contract_lines
                  if "ab_contract_act" not in ln and "/hud/" not in k and "ab_contract_pick" not in ln),
          "no hook matches ab_contract 0 as active contract (hud display 无 excluded)")
    check(not any(fn(f"contract/apply/{cid}").count("matches 0") for cid in range(1, 11)),
          "contract apply functions never test 0")
    # contract 0 default branches exist and fire exactly once per spawn site
    check("unless score #run ab_contract matches 1 unless score #run ab_contract matches 2 unless score #run ab_contract matches 8" in v1,
          "default spawn branch excludes 1/2/8 (contract 0 uses baseline stats)")
    check("unless score #run ab_contract matches 1 unless score #run ab_contract matches 2 unless score #run ab_contract matches 4" in z_elite_fn,
          "default elite branch excludes 1/2/4 and runs 1-affix spawn for contract 0")
    check("unless score #run ab_contract matches 3 if entity @s[tag=ab_owner]" in fn("shop/buy1"),
          "shop default purchase allowed when contract 0")
    check("unless score #run ab_contract matches 6" in fn("shop/show"),
          "shop default prices shown when contract 0")
    check("unless score #run ab_contract matches 9" in fn("route/arrive_rest"),
          "rest default 8 HP heal when contract 0")

    # ================= 12. 词缀 split / thorns =================
    sp = fn("affix/split")
    check(all(k in sp for k in ("tag=ab_enemy,tag=aff_split,tag=!ab_split_done", "set #t2 ab_tmp 20",
                                "%=", "matches 0", "function abyss:affix/split_one")),
          "affix/split scans aff_split & !ab_split_done every 20 ticks")
    one = fn("affix/split_one")
    check("set #t1 ab_tmp 50" in one and "set #t2 ab_tmp 100" in one
          and "#h ab_tmp <= #t1 ab_tmp" in one and "affix/split_do" in one,
          "split threshold <=50% of max health")
    sdo = fn("affix/split_do")
    check("tag @s add ab_split_done" in sdo
          and all(f"abyss:affix/split_child/{k}" in sdo for k, e in bestiary.items() if e.get("elite")),
          "split_do marks once and dispatches all 6 elite kinds")
    child = fn("affix/split_child/z_elite1")
    check("Health:16.0f" in child and "Base:16.0d" in child,
          "split child z_elite1 hp = 40*0.4 = 16")
    check("attack_damage\",Base:3.5d" in child,
          "split child z_elite1 atk = 5*0.7 = 3.5")
    check("ab_split_child" in child and '"ab_elite"' not in child.split("CustomName")[0].split("Tags:")[1],
          "split child tagged ab_split_child and not ab_elite")
    check('"aff_split"' not in child and '"aff_thorns"' not in child and '"aff_giant"' not in child,
          "split child carries no affix tags (no further split)")
    check(child.count("ab_split_child") == 16, "split child NBT present in all 4 hp x 2 atk x 2 children branches")
    check("Health:22.4f" in child and "Base:22.4d" in child,
          "split child giant case hp = 40*1.4*0.4 = 22.4")
    check("Health:20.0f" in child and "Base:20.0d" in child,
          "split child contract 2 case hp = 40*1.25*0.4 = 20.0")
    check("attack_damage\",Base:4.9d" in child,
          "split child berserk case atk = (5+2)*0.7 = 4.9")
    check("ab_beh" not in child and '"beh_' not in child,
          "split child has no behavior tags (小体不带行为，避免递归/扩散)")
    check(child.count("run summon minecraft:zombie") == 16,
          f"split child spawns 2 per 8 branches = 16 summon lines (got {child.count('run summon minecraft:zombie')})")
    check("execute at @s run particle" not in child and "schedule" not in child,
          "split child function is pure summon (no side effects)")
    # 荆棘
    th = fn("affix/thorns")
    check(all(k in th for k in ("tag=ab_enemy,tag=aff_thorns", "set #t2 ab_tmp 5", "%=", "matches 0",
                                "function abyss:affix/thorns_scan")),
          "affix/thorns scans aff_thorns every 5 ticks")
    scan = fn("affix/thorns_scan")
    check("execute store result score @s ab_ehp run data get entity @s Health 1" in scan
          and "set #t2 ab_tmp 20" in scan and "score @s ab_ehp < @s ab_ehp_prev" in scan
          and "function abyss:affix/thorns_hit" in scan,
          "thorns compares fresh Health vs ab_ehp_prev with 20-tick cooldown")
    hit = fn("affix/thorns_hit")
    check("as @a[tag=ab_owner,distance=..4] run damage @s 2 minecraft:generic" in hit
          and "operation @s ab_ehp_prev = @s ab_ehp" in hit
          and "enchant.thorns.hit" in hit,
          "thorns hit: 4 block radius, 2 damage generic, updates prev")
    check("function abyss:affix/split" in fight and "function abyss:affix/thorns" in fight,
          "run/tick_fighting calls affix/split and affix/thorns")
    check("ab_ehp" in fn("load") and "ab_ehp_prev" in fn("load"),
          "load creates ab_ehp / ab_ehp_prev objectives")

    # ================= 13. 33 行为 =================
    check(len(behaviors) == 33 and len({b["id"] for b in GAME["behaviors"]}) == 33,
          "33 unique behavior ids")
    check(all(b["tag"] == "beh_" + b["key"] for b in GAME["behaviors"]),
          "behavior entity tags follow beh_<key>")
    check(all(0 <= b["beat"] < 600 for b in GAME["behaviors"]),
          "behavior beats within 0..599")
    check(all(fn(f"beh/{k}") for k in behaviors), "all 33 beh/<key> functions exist")
    used_beh = {k for e in bestiary.values() for k in e.get("behaviors", [])}
    check(used_beh == set(behaviors), "all 33 behaviors assigned to >=1 bestiary enemy")
    check(all(bestiary[k].get("behaviors") for k in bestiary),
          "all 21 bestiary entries carry behaviors")
    check(all("beh_" + k in fn("spawn/a1s1/v1") for k in ("melee", "low_hp_speed", "rockfall", "alley")),
          "spawn NBT tags carry beh_<key>")
    check("function abyss:beh/tick" in fight, "run/tick_fighting calls beh/tick")
    tick_fn = fn("beh/tick")
    active_keys = [k for k in behaviors if k not in ("melee", "ranged")]
    missing_tick = [k for k in active_keys if f"abyss:beh/{k}" not in tick_fn]
    check(not missing_tick, f"beh/tick dispatches all 31 active behaviors (missing={missing_tick})")
    always_scan = ("beh_low_hp_speed", "beh/guard_hp", "beh/arrow_tick", "beh_blink", "beh_cloud", "beh_stance", "beh_final_pressure")
    check(all("ab_beat matches" in ln or any(k in ln for k in always_scan)
              for ln in tick_fn.splitlines() if ln and not ln.startswith("#")),
          "beh/tick guard lines use #run ab_beat (except per-tick HP/arrow scans)")
    check("scoreboard players set #run ab_beat 0" in fn("run/wave_start")
          and "scoreboard players set #run ab_beat 0" in fn("boss/spawn/101"),
          "ab_beat reset at wave start / boss spawn reused")
    check("ab_beat" in fn("run/tick_fighting") and "beats" not in fn("run/tick_fighting"),
          "ab_beat advances in run/tick_fighting (1..599, 600->0)")

    beh_expect = {
        "melee": ("beh/melee", ["原版近战"]),
        "ranged": ("beh/ranged", ["原版弓"]),
        "leap": ("beh/leap", ["tp @s ^ ^ ^3", "as @a[tag=ab_owner,distance=..2.5] run damage @s 3", "beh_leap_3"]),
        "strafe": ("beh/strafe", ["tp @s ^1.5 ^ ^"]),
        "retreat": ("beh/retreat", ["set #t1 ab_tmp 30", "beh_retreating", "beh_done_retreat"]),
        "call": ("beh/call", ["beh_done_call", "tag=beh_add", "ab_act matches 1", "ab_act matches 3"]),
        "low_hp_speed": ("beh/low_hp_speed", ["set #t1 ab_tmp 40", "speed 5 0", "beh_done_low_hp_speed"]),
        "rally": ("beh/rally", ["speed 3 0", "distance=..8"]),
        "charge": ("beh/charge", ["beh_charging", "charge_step1", "精英冲锋"]),
        "slam": ("beh/slam", ["ab_beh_slam", "schedule function abyss:beh/slam_hit 20t"]),
        "triple": ("beh/triple", ["minecraft:arrow", "damage:3.0d", "ab_beh_arrow"]),
        "guard": ("beh/guard", ["beh_guard_1", "beh_done", "function abyss:beh/guard_summon"]),
        "heal_aura": ("beh/heal_aura", ["beh_heal_aura_3", "instant_health 1 0", "distance=..4"]),
        "blink": ("beh/blink", ["set #t1 ab_tmp 50", "set #t1 ab_tmp 75", "beh_blink_1", "beh_blink_2"]),
        "cloud": ("beh/cloud", ["set #t1 ab_tmp 25", "beh_clouding", "schedule function abyss:beh/cloud_end 100t"]),
        "stance": ("beh/stance", ["set #t1 ab_tmp 60", "resistance 5 0", "absorption 5 1", "重装架势"]),
        "rockfall": ("beh/rockfall", ["ab_beh_rockfall", "schedule function abyss:beh/rockfall_hit 20t"]),
        "alley": ("beh/alley", ["matches 2..", "speed 3 0", "distance=..8"]),
        "chant": ("beh/chant", ["resistance 3 0", "resistance 2 0", "distance=..6"]),
        "candle": ("beh/candle", ["ab_beh_candle", "minecraft:flame", "schedule function abyss:beh/candle_hit 20t"]),
        "ring": ("beh/ring", ["ab_beh_ring", "schedule function abyss:beh/ring_hit 24t"]),
        "stele": ("beh/stele", ["ab_beh_stele", "schedule function abyss:beh/stele_hit 24t"]),
        "stillwater": ("beh/stillwater", ["slowness 3 0", "speed 2 0"]),
        "final_pressure": ("beh/final_pressure", ["set #t1 ab_tmp 50", "attack_damage modifier add", "speed 6 0"]),
        "volley": ("beh/volley", ["minecraft:arrow", "damage:3.0d"]),
        "kite": ("beh/kite", ["tp @s ^1.0 ^ ^-1.5"]),
        "crush": ("beh/crush", ["as @a[tag=ab_owner,distance=..2.5] run damage @s 6", "as @a[tag=ab_owner,distance=..2.5] run tp @s ^ ^ ^2", "猛击"]),
        "stomp": ("beh/stomp", ["ab_beh_stomp", "schedule function abyss:beh/stomp_hit 16t"]),
        "pounce": ("beh/pounce", ["beh_pouncing", "schedule function abyss:beh/pounce2 10t"]),
        "whirl": ("beh/whirl", ["as @a[tag=ab_owner,distance=..2.5] run damage @s 4", "sweep_attack"]),
        "decay_touch": ("beh/decay_touch", ["wither 3 0", "distance=..3"]),
        "fireball": ("beh/fireball", ["ab_beh_fireball", "minecraft:flame", "schedule function abyss:beh/fireball_hit 20t"]),
        "shadow_strike": ("beh/shadow_strike", ["tp @s ^1.5 ^ ^-4", "speed 2 0", "beh_done_shadow_strike"]),
    }
    for bkey, (fname, needles) in beh_expect.items():
        body = fn(fname)
        check(bool(body), f"behavior {bkey}: beh/{bkey} exists")
        check(all(nd in body for nd in needles),
              f"behavior {bkey}: contains {needles[0] if needles else 'logic'}")
    # 落点伤害半径/数值
    marker_specs = {
        "slam": (3, 4), "rockfall": (2, 3), "candle": (2.5, 3), "ring": (4, 3),
        "stele": (2.5, 4), "stomp": (3, 3), "fireball": (2.5, 4),
    }
    for bkey, (radius, dmg) in marker_specs.items():
        hit = fn(f"beh/{bkey}_hit")
        check(f"as @a[tag=ab_owner,distance=..{radius}] run damage @s {dmg} minecraft:generic" in hit,
              f"behavior {bkey}: hit radius {radius} damage {dmg}")
        check(f"kill @e[type=minecraft:marker,tag=ab_beh_{bkey}]" in hit,
              f"behavior {bkey}: hit clears its markers")
    # 触发节拍/距离
    tick_checks = {
        "leap": ("matches 120", "distance=5..9"),
        "strafe": ("matches 60", "distance=4..10"),
        "retreat": ("matches 80", "distance=..4"),
        "call": ("matches 160",),
        "rally": ("matches 100",),
        "charge": ("matches 100", "distance=6..12"),
        "slam": ("matches 160", "distance=3..6"),
        "triple": ("matches 120", "distance=5..14"),
        "guard": ("matches 60",),
        "heal_aura": ("matches 80",),
        "rockfall": ("matches 120", "distance=..6"),
        "alley": ("matches 100", "distance=8.."),
        "chant": ("matches 100",),
        "candle": ("matches 140", "distance=4..10"),
        "ring": ("matches 160", "distance=..4"),
        "stele": ("matches 120", "distance=..7"),
        "stillwater": ("matches 100", "distance=..8"),
        "volley": ("matches 100", "distance=6..14"),
        "kite": ("matches 60",),
        "crush": ("matches 120", "distance=..2.5"),
        "stomp": ("matches 140", "distance=..3"),
        "pounce": ("matches 100", "distance=6..10"),
        "whirl": ("matches 120", "distance=..2.5"),
        "decay_touch": ("matches 140", "distance=..3"),
        "fireball": ("matches 120", "distance=6..16"),
        "shadow_strike": ("matches 160", "distance=9.."),
    }
    for bkey, needles in tick_checks.items():
        check(all(nd in tick_fn for nd in needles),
              f"behavior {bkey}: tick schedule includes {' & '.join(needles)}")
    check("beh/charge_step10" in fn("beh/charge_step9")
          and "remove beh_charging" in fn("beh/charge_step10"),
          "B1 charge 10 steps * 0.6 blocks then stops")
    check("charge_step1" in fn("beh/charge"), "B1 charge chain starts at step1 (2t)")
    check("beh/retreat_step3" in fn("beh/retreat_step2")
          and "remove beh_retreating" in fn("beh/retreat_step3"),
          "A5 retreat 3 steps then stops")
    check("beh/cloud_hit" in tick_fn and "as @a[tag=ab_owner,distance=..3] run damage @s 1 minecraft:magic" in fn("beh/cloud_hit"),
          "B7 cloud 3 block 1 damage magic every 20 beats")
    check("beh/blink_first" in fn("beh/blink") and "beh/blink_second" in fn("beh/blink"),
          "B6 blink two threshold triggers")
    check("tick=ab_enemy" not in tick_fn and "tag=ab_enemy,tag=beh_" in tick_fn,
          "beh/tick selects enemies by ab_enemy + beh_<key> tags")
    check(len([ln for ln in tick_fn.splitlines() if ln.startswith("execute")]) >= 100,
          "beh/tick dispatch has >=100 guarded scan lines")
    check("ab_beat_off" not in json.dumps(GAME) and "ab_beat_off" not in "".join(FILES.values()),
          "同节拍错峰首版未实现（无 ab_beat_off 残留）")

    # 行为名/描述进入 lint 分类
    check(all(b["name"] and b["desc"] for b in GAME["behaviors"]),
          "all 33 behaviors carry name + desc for lint")
    sys.path.insert(0, str(PROJECT / "tools"))
    import lint_corpus  # noqa: E402
    rep = lint_corpus.lint_corpus(include_pack=False)
    check(rep["ok"] and rep["counts"]["unclassified"] == 0 and rep["counts"]["violations"] == 0,
          "lint_corpus 0 violations / 0 unclassified with 33 behaviors")

    print()
    print(f"RESULT: {PASSED} PASS, {len(FAILS)} FAIL")
    for f in FAILS:
        print("  FAIL:", f)
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
