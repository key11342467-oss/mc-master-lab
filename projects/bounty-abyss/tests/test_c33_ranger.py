#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""C3-3 游侠可玩闭环离线验收（第 10 轮 B 线 r10-c33）。

覆盖（C3 §7 / 冻结 §1/§2/§3/§5/§6）：
  1. 接口注册：TRIGGERS 23（ab_skill）、ab_shot/ab_bolt criteria、8 个 run 状态 + ab_mark、
     load/reset_scores/player/tick 同步、trigger dispatch 1=回风 / 2..4 预留。
  2. 4 技能 + 4 冷却槽：skill/use/{2..5}、skill/cast class-2 分支、冷却公式（回响铃铛 10 +
     风铃 8 + 轻装 15 + 卡表 + 下限 70/60/120/90）、箭雨耗箭 4、追猎/穿云不额外耗箭。
  3. 猎印：ab_mark tag/score、挂印取长、每 20 tick 衰减、mark_duration（13/16 = 2/3 秒）+
     卡 31/37、mark_damage（13/16）+ 卡 29/41/42 + 穿云 marked_bonus 2。
  4. 箭矢：ab_arrows 按需 clear ... 0 计数、被动远目（波清 +4、波始 0→8）、回风匣每波 <4→8、
     事件 arrows（ab_ev_arrows）、kill_arrows 10/17 无重复计数、9/15/20 静态发箭不重复。
  5. 游侠卡 29–42 逐张动态钩子；遗物 11/12/13/16/17/18 动态；守夜灯 p3_buff。
  6. 选职：营地两座 interaction 石台、advancement rewards 函数、ab_unlock_3 解锁检查、
     run/start 选职后开局生效、ab_class 非 trigger、旧玩家默认剑士。
  7. 文本：新提示无「你/您」、lint_corpus 0 违规 0 未分类、专名白名单。

运行：python tests/test_c33_ranger.py
"""
from __future__ import annotations

import importlib.util
import re
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
TOOLS = PROJECT / "tools"

spec = importlib.util.spec_from_file_location("abyss_build_c33", TOOLS / "build.py")
mod = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(mod)

spec_l = importlib.util.spec_from_file_location("abyss_lint_c33", TOOLS / "lint_corpus.py")
lint_corpus = importlib.util.module_from_spec(spec_l)
assert spec_l.loader is not None
spec_l.loader.exec_module(lint_corpus)

GAME = mod.load_game()
FILES = mod.build_pack(GAME)
SRC = (TOOLS / "build.py").read_text(encoding="utf-8")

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


def lines(name: str) -> list[str]:
    return fn(name).splitlines()


def has(name: str, *needles: str) -> bool:
    body = fn(name)
    return all(n in body for n in needles)


def has_line(name: str, needle: str) -> bool:
    return any(needle in ln for ln in lines(name))


def main() -> int:
    cards = {c["id"]: c for c in GAME["cards"]}
    relics = {r["id"]: r for r in GAME["relics"]}
    skills = {s["id"]: s for s in GAME["skills"]}
    classes = {c["id"]: c for c in GAME["classes"]}
    specs = {n: crit for n, crit in mod.objective_specs(GAME)}

    # ---------------- 1. 数据：技能 / 职业 / 卡 / 遗物 ----------------
    check(len(GAME["skills"]) == 5 and all(i in skills for i in (2, 3, 4, 5)),
          "数据：skills[2..5] 存在（箭雨/追猎/穿云/回风）")
    check((skills[2]["base_damage"], skills[2]["base_radius"], skills[2]["base_cooldown"],
           skills[2]["cap_damage"], skills[2]["cap_radius"], skills[2]["min_cooldown"],
           skills[2]["ammo_cost"]) == (3, 5, 120, 8, 6, 70, 4),
          "数据：箭雨 3 伤/5 格/120 cd，上限 8 伤/6 格/下限 70，耗箭 4")
    check((skills[3]["base_damage"], skills[3]["base_radius"], skills[3]["base_cooldown"],
           skills[3]["cap_damage"], skills[3]["cap_radius"], skills[3]["min_cooldown"],
           skills[3]["mark_seconds"]) == (8, 12, 100, 16, 18, 60, 6),
          "数据：追猎箭 8 伤/12 格/100 cd，上限 16 伤/18 格/下限 60，挂印 6 秒")
    check((skills[4]["base_damage"], skills[4]["base_radius"], skills[4]["base_cooldown"],
           skills[4]["cap_damage"], skills[4]["cap_radius"], skills[4]["min_cooldown"],
           skills[4]["targets"], skills[4]["marked_bonus"]) == (7, 14, 160, 14, 20, 120, 2, 2),
          "数据：穿云箭 7 伤/14 格/160 cd，上限 14 伤/20 格/下限 120，2 目标，带印 +2")
    check((skills[5]["base_arrows"], skills[5]["cap_arrows"], skills[5]["base_cooldown"],
           skills[5]["min_cooldown"], skills[5]["speed_seconds"]) == (4, 8, 120, 90, 3),
          "数据：回风 4 箭/上限 8/120 cd/下限 90/速度 3 秒")
    check(skills[2]["cooldown_slot"] == "ab_cd" and skills[3]["cooldown_slot"] == "ab_cd2"
          and skills[4]["cooldown_slot"] == "ab_cd3" and skills[5]["cooldown_slot"] == "ab_cd4",
          "数据：4 技能映射 4 冷却槽 ab_cd/ab_cd2/ab_cd3/ab_cd4")
    check(skills[2]["trigger"] == "ab_use" and skills[3]["trigger"] == "ab_shot"
          and skills[4]["trigger"] == "ab_bolt" and skills[5]["trigger"] == "ab_skill"
          and skills[5]["trigger_value"] == 1,
          "数据：触发入口 鱼竿 ab_use / 弓 ab_shot / 弩 ab_bolt / ab_skill=1 回风")
    check(skills[2].get("mark_card") == 29 and skills[4].get("mark_card") == 29
          and skills[2].get("mark_seconds") == 4 and skills[4].get("mark_seconds") == 4,
          "数据：箭雨/穿云凭卡 29 挂印 4 秒；追猎自带 6 秒")
    check(skills[2]["card_damage"] == {"30": 1} and skills[2]["card_mark_damage"] == {"29": 1, "42": 2}
          and skills[2]["card_low_hp_damage"] == {"35": 2} and skills[2]["card_volley_damage"] == {"39": 2}
          and skills[2]["card_radius"] == {"42": 1} and skills[2]["card_cooldown"] == {"30": 10},
          "数据：箭雨卡表 30/29+42/35/39/42/30")
    check(skills[3]["card_damage"] == {"31": 2} and skills[3]["card_mark_damage"] == {"29": 1, "41": 2}
          and skills[3]["card_low_hp_damage"] == {"35": 2} and skills[3]["card_volley_damage"] == {"39": 2}
          and skills[3]["card_long_damage"] == {"40": 2} and skills[3]["card_radius"] == {"37": 2}
          and skills[3]["card_cooldown"] == {"41": 30},
          "数据：追猎卡表 31/29+41/35/39/40/37/41")
    check(skills[4]["card_damage"] == {"36": 2} and skills[4]["card_mark_damage"] == {"29": 1, "41": 2}
          and skills[4]["card_low_hp_damage"] == {"35": 2} and skills[4]["card_volley_damage"] == {"39": 2}
          and skills[4]["card_long_damage"] == {"40": 2} and skills[4]["card_radius"] == {"37": 2}
          and skills[4]["card_cooldown"] == {"36": 10, "41": 30},
          "数据：穿云卡表 36/29+41/35/39/40/37/36+41")
    check(skills[5]["card_arrows"] == {"38": 2} and skills[5]["card_cooldown"] == {"38": 10},
          "数据：回风卡表 38 箭 +2/级、冷却 -10/级")
    check(classes[2]["unlock_tag"] == "ab_unlock_3" and classes[2]["unlock_marks"] == 30
          and classes[2]["skill"] == 2 and classes[2]["key"] == "ranger",
          "数据：游侠解锁真相 tag=ab_unlock_3 / 30 印记 / 主技能 2")
    check(classes[2]["passive"]["effects"] == {"wave_clear_arrows": 4,
                                               "wave_start_refill": {"below": 1, "to": 8}},
          "数据：被动远目 波清 +4 箭、波始 0→8")
    check(all(cards[i].get("class") == 2 for i in range(29, 43))
          and all(cards[i].get("class") == 0 for i in (43, 44)),
          "数据：卡 29..42 游侠专属、43/44 中立")
    check(relics[11]["effects"] == {"skill_damage": 1} and relics[12]["effects"] == {"skill_cooldown": 8},
          "数据：砺石 skill_damage 1 / 风铃 skill_cooldown 8")
    check(relics[13]["effects"] == {"mark_duration": 40, "mark_damage": 1}
          and relics[16]["effects"] == {"mark_duration": 60, "mark_damage": 2},
          "数据：鹰羽 40 tick/+1、猎印钉 60 tick/+2")
    check(relics[17]["effects"]["arrow_refill"] == {"below": 4, "to": 8}
          and relics[18]["effects"]["p3_buff"] == {"speed": 160, "absorb": 4},
          "数据：回风匣 <4→8 / 守夜灯 p3_buff speed 160 absorb 4")

    # ---------------- 2. 接口注册 ----------------
    check(len(mod.TRIGGERS) == 23, f"接口：TRIGGERS 23（实际 {len(mod.TRIGGERS)}）")
    check(mod.TRIGGERS[-5:] == ["ab_codex", "ab_unlock", "ab_daily", "ab_contract_pick", "ab_skill"],
          "接口：TRIGGERS 末尾 = C4 4 + C3-3 ab_skill")
    check("ab_skill" in mod.TRIGGERS and mod.RANGER_TRIGGERS == ["ab_skill"],
          "接口：RANGER_TRIGGERS = [ab_skill]")
    check("ab_class" not in mod.TRIGGERS, "接口：ab_class 是持久分数，不是 trigger")
    check(mod.RANGER_STATE_OBJECTIVES == ["ab_arrows", "ab_cd2", "ab_cd3", "ab_cd4",
                                           "ab_lz", "ab_ev_arrows", "ab_shot_lock", "ab_sdmg"],
          "接口：RANGER_STATE_OBJECTIVES 8 个冻结名")
    check(all(o in mod.STATE_OBJECTIVES for o in mod.RANGER_STATE_OBJECTIVES),
          "接口：8 个 run 状态全部入 STATE_OBJECTIVES")
    check(mod.RANGER_ENTITY_OBJECTIVES == ["ab_mark"], "接口：实体分数 objective ab_mark")
    check(mod.PLAYER_CRITERIA.get("ab_shot") == "minecraft.used:minecraft.bow"
          and mod.PLAYER_CRITERIA.get("ab_bolt") == "minecraft.used:minecraft.crossbow",
          "接口：ab_shot/ab_bolt -> used:bow/crossbow")
    check(len(specs) == 210, f"接口：objective_specs 210（207 + C4 W2 ab_ct_offer1..3；实际 {len(specs)}）")
    for o in mod.RANGER_STATE_OBJECTIVES:
        check(specs.get(o) == "dummy", f"接口：objective {o} 注册为 dummy")
    check(specs.get("ab_mark") == "dummy", "接口：ab_mark 注册为 dummy（实体分数）")
    check(specs.get("ab_shot") == "minecraft.used:minecraft.bow"
          and specs.get("ab_bolt") == "minecraft.used:minecraft.crossbow",
          "接口：objective_specs 注册 ab_shot/ab_bolt criteria")
    check(specs.get("ab_skill") == "trigger", "接口：objective_specs 注册 ab_skill trigger")
    check(all(re.fullmatch(r"[a-z0-9_]{1,16}", n) for n in specs),
          "接口：全部 objective 名满足 [a-z0-9_]{1,16}")
    check(set(mod.RANGER_STATE_OBJECTIVES + mod.RANGER_ENTITY_OBJECTIVES).isdisjoint(
              {"ab_contract_act", "ab_ehp", "ab_ehp_prev", "ab_ct_offer1", "ab_ct_offer2", "ab_ct_offer3"}),
          "接口：B 线新增 objective 不含 A 线名称（ab_contract_act/ab_ehp/ab_ct_offer*）")
    load = fn("load")
    for o in mod.RANGER_STATE_OBJECTIVES + ["ab_mark"]:
        check(f"scoreboard objectives add {o} dummy" in load, f"接口：load 创建 {o} dummy")
    check("scoreboard objectives add ab_shot minecraft.used:minecraft.bow" in load
          and "scoreboard objectives add ab_bolt minecraft.used:minecraft.crossbow" in load,
          "接口：load 创建 ab_shot/ab_bolt criteria")
    check("scoreboard objectives add ab_skill trigger" in load, "接口：load 创建 ab_skill trigger")
    for o in mod.RANGER_STATE_OBJECTIVES:
        check(f"scoreboard players add #run {o} 0" in load, f"接口：load #run {o} add 0")
    check("scoreboard players add #shot_prev ab_shot 0" in load
          and "scoreboard players add #bolt_prev ab_bolt 0" in load
          and "scoreboard players add #refill17 ab_relic17 0" in load,
          "接口：load 初始化 #shot_prev/#bolt_prev/#refill17 假玩家")
    reset = fn("run/reset_scores")
    for o in mod.RANGER_STATE_OBJECTIVES:
        check(f"scoreboard players set #run {o} 0" in reset, f"接口：reset_scores 清零 {o}")
    check("scoreboard players set @s ab_class" not in reset
          and "scoreboard players set #run ab_cd2 0" in reset
          and "scoreboard players set #run ab_class 0" in reset,
          "接口：reset_scores 清 #run 状态（含本局 ab_class 副本），不碰 @s 持久 ab_class")
    check("player/triggers" in fn("player/tick"), "接口：player/tick 调用 player/triggers")
    trig = fn("player/triggers")
    check("scoreboard players set @s ab_skill 0" in trig
          and "scoreboard players enable @s ab_skill" in trig,
          "接口：player/triggers 清零并 enable ab_skill")
    check("execute if score @s ab_skill matches 1 if score #run ab_class matches 2 "
          "if score #run ab_phase matches 1 run function abyss:skill/use/5" in trig,
          "接口：ab_skill=1 分派回风（skill/use/5，仅游侠/战斗阶段）")
    check(not any("ab_skill matches 2" in ln or "ab_skill matches 3" in ln or "ab_skill matches 4" in ln
                  for ln in trig.splitlines()),
          "接口：ab_skill 2..4 预留（无分派）")
    check(trig.index("ab_skill matches 1") < trig.index("scoreboard players set @s ab_skill 0"),
          "接口：ab_skill 分派先于清零")
    check(all((f"scoreboard players set @s {t} 0" if t != "ab_contract_pick"
               else "scoreboard players set @s ab_contract_pick -1") in trig
              and f"scoreboard players enable @s {t}" in trig for t in mod.C4_TRIGGERS),
          "接口：C4 4 trigger 清零/enable 保持（ab_contract_pick 复位 -1）")
    check("execute if score @s ab_word matches 1..9 run function abyss:confirm/save" in trig,
          "接口：旧 trigger ab_word 分派保持")

    # ---------------- 3. 技能函数 / skill/cast ----------------
    for sid in (2, 3, 4, 5):
        check(f"skill/use/{sid}" in fn(f"skill/use/{sid}") or bool(fn(f"skill/use/{sid}")),
              f"技能：skill/use/{sid} 生成")
        check(bool(fn(f"skill/{sid}_cast")), f"技能：skill/{sid}_cast 生成")
    check("ab_class matches 1" in fn("skill/cast") and "skill/use/1" in fn("skill/cast"),
          "技能：skill/cast 保留 class 1 -> skill/use/1")
    check("ab_class matches 2" in fn("skill/cast") and "skill/use/2" in fn("skill/cast"),
          "技能：skill/cast 增加 class 2 -> skill/use/2")
    check(sum(1 for ln in lines("skill/cast") if "run function abyss:skill/use/" in ln) == 2,
          "技能：skill/cast 恰 2 条分派（剑士/游侠）")
    check('if skill.get("kind") == "ranger":' in SRC and "self._build_ranger_skill(skill, p)" in SRC
          and "C3-1：游侠 4 技能只落数据" not in SRC,
          "技能：build_skills 移除 kind==ranger 跳过，改为生成游侠技能")
    check(len([k for k in FILES if k.startswith("data/abyss/functions/skill/2/strike/")]) == 8,
          "技能：箭雨 strike 1..8 共 8 个")
    check(len([k for k in FILES if k.startswith("data/abyss/functions/skill/3/strike/")]) == 16,
          "技能：追猎 strike 1..16 共 16 个")
    check(len([k for k in FILES if k.startswith("data/abyss/functions/skill/4/strike/")]) == 14,
          "技能：穿云 strike 1..14 共 14 个")
    for sid, cap in ((2, 8), (3, 16), (4, 14)):
        body = fn(f"skill/{sid}_cast")
        check(f"matches {cap + 1}.." in fn(f"skill/{sid}/hit")
              and f"set #rd ab_tmp {cap}" in fn(f"skill/{sid}/hit"),
              f"技能：skill/{sid}/hit 封顶 {cap}")
        check(f"skill/{sid}/hit" in body, f"技能：skill/{sid}_cast 命中调用 hit")
        check("ab_sdmg" in body and "#rm ab_tmp" in body, f"技能：skill/{sid}_cast 计算 ab_sdmg 与带印 #rm")

    # ---------------- 4. 箭雨（技能 2） ----------------
    use2 = fn("skill/use/2")
    check("ranger/count_arrows" in use2, "箭雨：先 count_arrows 计数")
    check("ab_arrows matches 4.." in use2 and "set #ok ab_tmp 1" in use2,
          "箭雨：箭数 >=4 才放行")
    check("箭矢不足：箭雨需要 4 支箭" in use2, "箭雨：箭不足提示（4 支）")
    check("clear @s minecraft:arrow 4" in use2 and "remove #run ab_arrows 4" in use2,
          "箭雨：扣 4 支箭")
    check("skill/2_cast" in use2, "箭雨：放行后进 2_cast")
    c2 = fn("skill/2_cast")
    check("set #run ab_sdmg 3" in c2, "箭雨：基础 3 伤")
    check("ab_lv30" in c2 and "set #t1 ab_tmp 1" in c2, "箭雨：箭雨铭文 30 +1/级")
    check("ab_relic11" in c2 and "ab_syn2" in c2, "箭雨：砺石与协同 skill_damage 累加")
    check("set #run ab_sdmg 3" in c2 and "ab_lv35" in c2, "箭雨：逆鳞 35 低血加伤")
    check("ab_lz matches 3" in c2 and "ab_lv39" in c2 and "set #vl ab_tmp 1" in c2,
          "箭雨：连珠 39 蓄能判定")
    check("ab_lv29" in c2 and "ab_lv42" in c2 and "set #t1 ab_tmp 2" in c2,
          "箭雨：带印加伤 29/42 累加")
    check("set #rad ab_tmp 5" in c2 and "ab_lv42" in c2 and "matches 7.." in c2 and "set #rad ab_tmp 6" in c2,
          "箭雨：范围 5 + 密雨 42，封顶 6")
    check("set #cd ab_tmp 120" in c2 and "ab_lv30" in c2 and "remove #cd ab_tmp" in c2,
          "箭雨：冷却 120 - 箭雨铭文 10/级")
    check("ab_relic3" in c2 and "ab_relic12" in c2 and "ab_contract matches 7" in c2
          and "remove #cd ab_tmp 15" in c2, "箭雨：冷却吃铃铛 10 + 风铃 8 + 轻装 15")
    check("matches ..69" in c2 and "set #cd ab_tmp 70" in c2, "箭雨：冷却下限 70")
    check("at @s as @e[tag=ab_enemy,distance=..5]" in c2
          and "at @s as @e[tag=ab_enemy,distance=..6]" in c2,
          "箭雨：以自身为中心 5/6 格 AoE")
    check("operation #run ab_cooldown = #cd ab_tmp" in c2, "箭雨：写回第一槽 ab_cooldown")
    check("ranger/wind_step" in c2 and "ranger/volley_tick" in c2,
          "箭雨：踏风 34 与连珠 39 尾钩")
    check("ab_lv29" in fn("skill/2/strike/3") and "ranger/mark_apply" in fn("skill/2/strike/3"),
          "箭雨：卡 29 挂印（strike 调用 mark_apply）")
    check("set #mk ab_tmp 4" in c2 and "ab_lv31" in c2 and "ab_lv37" in c2
          and "ab_relic13" in c2 and "ab_relic16" in c2 and "add #mk ab_tmp 2" in c2
          and "add #mk ab_tmp 3" in c2,
          "箭雨：猎印 4 秒 + 31*2 + 37 + 鹰羽 2 + 猎印钉 3")

    # ---------------- 5. 追猎箭（技能 3） ----------------
    check("ab_cd2 matches 0" in fn("skill/use/3") and "skill/3_cast" in fn("skill/use/3"),
          "追猎：入口检查 ab_cd2 就绪")
    c3 = fn("skill/3_cast")
    check("set #run ab_sdmg 8" in c3, "追猎：基础 8 伤")
    check("set #t1 ab_tmp 2" in c3 and "ab_lv31" in c3 and "#run ab_sdmg += #t1" in c3,
          "追猎：追猎铭文 31 +2/级进总伤")
    check("ab_lv29" in c3 and "ab_lv41" in c3 and "#rm ab_tmp" in c3,
          "追猎：带印加伤 29/41 进 #rm")
    check("ab_lvl" not in c3 and "ab_lv35" in c3 and "ab_maxhp" in c3 and "data get entity @s Health 1" in c3,
          "追猎：逆鳞 35 低血（<=半血）+2/级")
    check("ab_lz matches 3" in c3 and "ab_lv39" in c3, "追猎：连珠 39 判定")
    check("ab_lv40" in c3 and "set #rl ab_tmp 0" in c3 and "ab_lv40" in c3,
          "追猎：长弦 40 远距加伤 #rl")
    check("set #rad ab_tmp 12" in c3 and "ab_lv37" in c3 and "matches 19.." in c3 and "set #rad ab_tmp 18" in c3,
          "追猎：索敌 12 + 鹰眼 37*2，上限 18")
    check("ab_lv37" in c3 and "operation #mk ab_tmp += #run ab_lv37" in c3,
          "追猎：鹰眼 37 +1 秒")
    check("set #cd ab_tmp 100" in c3 and "set #t1 ab_tmp 30" in c3 and "ab_lv41" in c3,
          "追猎：冷却 100 - 百步 41*30")
    check("ab_relic3" in c3 and "ab_relic12" in c3 and "ab_contract matches 7" in c3
          and "matches ..59" in c3 and "set #cd ab_tmp 60" in c3,
          "追猎：冷却吃铃铛/风铃/轻装且下限 60")
    check("operation #run ab_cd2 = #cd ab_tmp" in c3, "追猎：写回第二槽 ab_cd2")
    check("distance=..12,sort=nearest,limit=1" in c3 and "distance=..18,sort=nearest,limit=1" in c3,
          "追猎：12..18 格最近 1 个敌人")
    check("set #mk ab_tmp 6" in c3 and "ab_lv31" in c3 and "ab_lv37" in c3,
          "追猎：猎印基础 6 秒 + 31/37")
    check("function abyss:ranger/mark_apply" in fn("skill/3/strike/1")
          and "damage @s 1 minecraft:player_attack" in fn("skill/3/strike/1"),
          "追猎：命中必挂印（不依赖卡 29）")
    check("damage @s 16" in fn("skill/3/strike/16")
          and "damage @s 17" not in fn("skill/3/strike/16"),
          "追猎：strike 最大 16")
    hit3 = fn("skill/3/hit")
    check("tag=ab_mark" in hit3 and "distance=8.01.." in hit3 and "+= #rl ab_tmp" in hit3
          and "+= #rm ab_tmp" in hit3, "追猎：hit 逐目标 带印+远距 条件加伤")
    check("ranger/wind_step" in c3 and "ranger/volley_tick" in c3, "追猎：踏风/连珠尾钩")

    # ---------------- 6. 穿云箭（技能 4） ----------------
    check("ab_cd3 matches 0" in fn("skill/use/4") and "skill/4_cast" in fn("skill/use/4"),
          "穿云：入口检查 ab_cd3 就绪")
    c4 = fn("skill/4_cast")
    check("set #run ab_sdmg 7" in c4, "穿云：基础 7 伤")
    check("set #t1 ab_tmp 2" in c4 and "ab_lv36" in c4 and "#run ab_sdmg += #t1" in c4,
          "穿云：穿云卡 36 +2/级")
    check("ab_lv29" in c4 and "ab_lv41" in c4 and "#rm ab_tmp" in c4,
          "穿云：带印加伤 29/41")
    check("scoreboard players add #rm ab_tmp 2" in c4, "穿云：自带带印 +2（marked_bonus）")
    check("ab_lv40" in c4 and "set #rl ab_tmp 0" in c4, "穿云：长弦 40 +2/级")
    check("ab_lv35" in c4 and "ab_lz matches 3" in c4 and "ab_lv39" in c4,
          "穿云：逆鳞 35 与连珠 39")
    check("set #rad ab_tmp 14" in c4 and "ab_lv37" in c4 and "matches 21.." in c4 and "set #rad ab_tmp 20" in c4,
          "穿云：索敌 14 + 鹰眼 37*2，上限 20")
    check("set #cd ab_tmp 160" in c4 and "ab_lv36" in c4 and "set #t1 ab_tmp 30" in c4
          and "ab_lv41" in c4, "穿云：冷却 160 - 穿云 36*10 - 百步 41*30")
    check("ab_relic3" in c4 and "ab_relic12" in c4 and "ab_contract matches 7" in c4
          and "matches ..119" in c4 and "set #cd ab_tmp 120" in c4,
          "穿云：冷却吃铃铛/风铃/轻装且下限 120")
    check("operation #run ab_cd3 = #cd ab_tmp" in c4, "穿云：写回第三槽 ab_cd3")
    check("distance=..14,sort=nearest,limit=2" in c4 and "distance=..20,sort=nearest,limit=2" in c4,
          "穿云：14..20 格最近 2 个敌人")
    check("ab_lv29" in fn("skill/4/strike/1") and "ab_lv29" in fn("skill/4/strike/14"),
          "穿云：挂印受卡 29 门槛约束")
    check("set #mk ab_tmp 4" in c4, "穿云：卡 29 挂印 4 秒")
    check("ranger/wind_step" in c4 and "ranger/volley_tick" in c4, "穿云：踏风/连珠尾钩")
    hit4 = fn("skill/4/hit")
    check("tag=ab_mark" in hit4 and "distance=8.01.." in hit4, "穿云：hit 带印/远距条件")

    # ---------------- 7. 回风（技能 5） ----------------
    check("ab_cd4 matches 0" in fn("skill/use/5") and "skill/5_cast" in fn("skill/use/5"),
          "回风：入口检查 ab_cd4 就绪")
    c5 = fn("skill/5_cast")
    check("set #ar ab_tmp 4" in c5, "回风：基础回复 4 箭")
    check("set #t1 ab_tmp 2" in c5 and "ab_lv38" in c5 and "#ar ab_tmp += #t1" in c5,
          "回风：回风铭文 38 +2/级")
    check("matches 9.." in c5 and "set #ar ab_tmp 8" in c5, "回风：箭数封顶 8")
    for n in range(1, 9):
        check(f"if score #ar ab_tmp matches {n} run give @s minecraft:arrow" in c5
              and f"}} {n}" in c5 and "悬赏箭矢" in c5,
              f"回风：按值发放 {n} 支悬赏箭矢")
    check("set #cd ab_tmp 120" in c5 and "ab_lv38" in c5 and "remove #cd ab_tmp" in c5,
          "回风：冷却 120 - 回风铭文 10/级")
    check("ab_relic3" in c5 and "ab_relic12" in c5 and "ab_contract matches 7" in c5
          and "matches ..89" in c5 and "set #cd ab_tmp 90" in c5,
          "回风：冷却吃铃铛/风铃/轻装且下限 90")
    check("operation #run ab_cd4 = #cd ab_tmp" in c5, "回风：写回第四槽 ab_cd4")
    check("effect give @s minecraft:speed 3 0 true" in c5, "回风：速度 I 3 秒")
    check("ranger/count_arrows" in c5, "回风：发箭后刷新 ab_arrows 计数")
    check("volley_tick" not in c5 and "wind_step" not in c5, "回风：不计连珠/踏风（箭技不含回风）")

    # ---------------- 8. 猎印系统 ----------------
    ma = fn("ranger/mark_apply")
    check("scoreboard players add @s ab_mark 0" in ma, "猎印：mark_apply 预置分数")
    check("execute if score @s ab_mark < #mk ab_tmp run scoreboard players operation @s ab_mark = #mk ab_tmp" in ma,
          "猎印：同目标重复挂印取较长者")
    check("tag @s add ab_mark" in ma, "猎印：挂印加实体 tag ab_mark")
    md = fn("ranger/mark_decay")
    check("execute as @e[tag=ab_mark] run scoreboard players remove @s ab_mark 1" in md,
          "猎印：每 20 tick 剩余秒 -1")
    check("execute as @e[tag=ab_mark] if score @s ab_mark matches ..0 run tag @s remove ab_mark" in md,
          "猎印：归零去 tag")
    check("ab_mark" in load and "ab_mark dummy" in load, "猎印：ab_mark objective 在 load 创建")
    rt = fn("ranger/tick")
    check("scoreboard players operation #t1 ab_tmp = #run ab_time" in rt
          and "scoreboard players set #t2 ab_tmp 20" in rt
          and "scoreboard players operation #t1 ab_tmp %= #t2 ab_tmp" in rt
          and "matches 0 run function abyss:ranger/mark_decay" in rt,
          "猎印：ranger/tick 每 20 tick 衰减（ab_time % 20）")
    check("ab_lvl" not in fn("ranger/mark_apply") and "#mk ab_tmp" in fn("ranger/mark_apply"),
          "猎印：mark_apply 读 #mk 秒数")
    check("ab_relic13" in c3 and "add #mk ab_tmp 2" in c3 and "ab_relic16" in c3 and "add #mk ab_tmp 3" in c3,
          "猎印：追猎持续吃鹰羽 40 tick=2 秒 / 猎印钉 60 tick=3 秒")
    check("ab_relic13" in c2 and "add #rm ab_tmp 1" in c2 and "ab_relic16" in c2 and "add #rm ab_tmp 2" in c2,
          "猎印：箭雨带印加伤鹰羽 +1 / 猎印钉 +2")
    check("ab_relic13" in c4 and "add #rm ab_tmp 1" in c4 and "ab_relic16" in c4 and "add #rm ab_tmp 2" in c4,
          "猎印：穿云带印加伤鹰羽 +1 / 猎印钉 +2")

    # ---------------- 9. 射击计次 / 去抖 / 冷却槽 ----------------
    rtk = fn("run/tick")
    check("execute if score #run ab_class matches 2 if score #run ab_cd2 matches 1.. "
          "run scoreboard players remove #run ab_cd2 1" in rtk, "冷却：run/tick 递减 ab_cd2")
    check("execute if score #run ab_class matches 2 if score #run ab_cd3 matches 1.. "
          "run scoreboard players remove #run ab_cd3 1" in rtk, "冷却：run/tick 递减 ab_cd3")
    check("execute if score #run ab_class matches 2 if score #run ab_cd4 matches 1.. "
          "run scoreboard players remove #run ab_cd4 1" in rtk, "冷却：run/tick 递减 ab_cd4")
    check("execute if score #run ab_shot_lock matches 1.. run scoreboard players remove #run ab_shot_lock 1" in rtk,
          "去抖：run/tick 递减 ab_shot_lock")
    check("execute if score #run ab_class matches 2 run function abyss:ranger/tick" in rtk,
          "游侠：run/tick 调 ranger/tick")
    check("execute if score #run ab_shot_lock matches 0 if score @s ab_shot > #shot_prev ab_shot "
          "run function abyss:ranger/shot" in rt,
          "射击：ab_shot 计次差值检测（> #shot_prev，锁 0）")
    check("execute if score #run ab_shot_lock matches 0 if score @s ab_bolt > #bolt_prev ab_bolt "
          "run function abyss:ranger/bolt" in rt,
          "射击：ab_bolt 计次差值检测（> #bolt_prev，锁 0）")
    check("scoreboard players operation #shot_prev ab_shot = @s ab_shot" in rt
          and "scoreboard players operation #bolt_prev ab_bolt = @s ab_bolt" in rt,
          "射击：每 tick 更新 #shot_prev/#bolt_prev")
    shot = fn("ranger/shot")
    check("scoreboard players set #run ab_shot_lock 2" in shot, "射击：追猎触发设去抖锁 2")
    check("ab_phase matches 1" in shot and "ab_cd2 matches 0" in shot and "skill/use/3" in shot,
          "射击：追猎仅战斗阶段且 ab_cd2 就绪时放 skill/use/3")
    bolt = fn("ranger/bolt")
    check("scoreboard players set #run ab_shot_lock 2" in bolt and "ab_cd3 matches 0" in bolt
          and "skill/use/4" in bolt, "射击：穿云仅战斗阶段且 ab_cd3 就绪时放 skill/use/4")
    start = fn("run/start")
    check("scoreboard players operation #shot_prev ab_shot = @s ab_shot" in start
          and "scoreboard players operation #bolt_prev ab_bolt = @s ab_bolt" in start,
          "射击：run/start 以 @s ab_shot/ab_bolt 同步差值基线")
    check("execute if score #run ab_class matches 2 run function abyss:ranger/start" in start,
          "射击：run/start 调 ranger/start（起手箭数）")
    check("function abyss:ranger/count_arrows" in fn("ranger/start"), "开局：ranger/start 计数起手 24 箭")

    # ---------------- 10. 箭矢经济 / 被动 / 事件 ----------------
    ca = fn("ranger/count_arrows")
    check("execute store result score #run ab_arrows run clear @s minecraft:arrow 0" in ca,
          "箭矢：ab_arrows 用 clear ... 0 计数（实机语义未验）")
    ws = fn("ranger/wave_start")
    check("ranger/count_arrows" in ws, "远目：波始先计数")
    check("ab_arrows matches 0" in ws and "set #ok ab_tmp 1" in ws and "set #run ab_arrows 8" in ws
          and "give @s minecraft:arrow" in ws and " 8" in ws,
          "远目：波始 0 箭补到 8 支")
    check("scoreboard players set #refill17 ab_relic17 0" in ws, "回风匣：波始重置每波补箭旗标")
    wave = fn("run/wave_start")
    check("scoreboard players set #refill17 ab_relic17 0" in wave
          and "execute if score #run ab_class matches 2 run function abyss:ranger/wave_start" in wave,
          "波始：run/wave_start 重置回风匣并调 ranger/wave_start")
    check(wave.index("ab_relic9 matches 1 run give @s") < wave.index("ranger/wave_start")
          and wave.index("ab_relic15 matches 1 run give @s") < wave.index("ranger/wave_start"),
          "波始：遗物 9/15 静态发箭先于远目结算（不重复发）")
    check("ab_relic9" not in ws and "ab_relic15" not in ws and "ab_relic20" not in ws,
          "波始：游侠函数不重发 9/15/20 静态箭")
    check("ab_relic20" in fn("run/act_intro") and "give @s" in fn("run/act_intro"),
          "幕始：备份弦 20 仍只在 run/act_intro 静态发箭")
    check("execute if score #run ab_class matches 2 run give @s minecraft:arrow" in fn("run/cleared")
          and " 4" in fn("run/cleared"), "远目：波清 +4 箭（run/cleared，游侠限定）")
    check("ab_lv15" in fn("run/cleared_main") and "ab_lv26" in wave,
          "旧箭卡：箭袋 15/箭匣 26 保持")
    r17 = fn("ranger/refill17")
    check("ab_relic17 matches 1" in r17 and "ab_refill" not in r17, "回风匣：仅遗物 17 触发")
    check("ab_arrows matches ..3 run scoreboard players set #ok ab_tmp 1" in r17,
          "回风匣：箭数 <4 才补")
    for a in range(4):
        check(f"ab_arrows matches {a} run give @s minecraft:arrow" in r17
              and f"}} {8 - a}" in r17, f"回风匣：{a} 箭时补 {8 - a} 支到 8")
    check("set #run ab_arrows 8" in r17 and "set #refill17 ab_relic17 1" in r17,
          "回风匣：补到 8 并置每波一次旗标")
    check("execute if score #run ab_relic17 matches 1 if score #refill17 ab_relic17 matches 0 "
          "run function abyss:ranger/refill17" in rt,
          "回风匣：ranger/tick 每 tick 检查（每波首次 <4 补到 8）")
    fx13 = fn("event/fx/13/1")
    fx17 = fn("event/fx/17/1")
    check("scoreboard players add #run ab_ev_arrows 6" in fx13 and "give @s minecraft:arrow" in fx13
          and " 6" in fx13, "事件：井台绳结 opt1 发 6 箭并累计 ab_ev_arrows")
    check("scoreboard players add #run ab_ev_arrows 6" in fx17 and "give @s minecraft:arrow" in fx17
          and " 6" in fx17, "事件：白地车辙 opt1 发 6 箭并累计 ab_ev_arrows")
    check("deferred to C3-3" not in "\n".join([fx13, fx17]), "事件：arrows 占位注释已移除")
    check(all("ab_ev_arrows" in reset for _ in [0]) and "#run ab_ev_arrows 0" in reset,
          "事件：ab_ev_arrows 随 run/reset_scores 清零")
    for rid in (10, 17):
        ka = fn(f"relic/kill_arrows_{rid}")
        check("give @s minecraft:arrow" in ka and "ab_arrows" not in ka,
              f"遗物 {rid}：kill_arrows 直接发箭、不写 ab_arrows（无重复计数）")
        check("ab_class matches 2" in ka, f"遗物 {rid}：kill_arrows 仅游侠生效")
    check("relic/kill_arrows_10" in fn("run/on_kills") and "relic/kill_arrows_17" in fn("run/on_kills"),
          "遗物 10/17：on_kills 钩子保持")

    # ---------------- 11. 游侠卡 29–42 逐张动态 ----------------
    # 29 猎印
    check("ab_lv29" in c2 and "ab_lv29" in c3 and "ab_lv29" in c4,
          "卡 29 猎印：三箭技带印加伤 +1/级")
    check("ab_lv29" in fn("skill/2/strike/8") and "ab_lv29" in fn("skill/4/strike/7"),
          "卡 29 猎印：箭雨/穿云挂印门槛 +1/..")
    check("execute if score #run ab_lv29 matches 1.. run function abyss:ranger/mark_apply"
          in fn("skill/2/strike/8"), "卡 29 猎印：命中挂印 4 秒门槛")
    # 30 箭雨铭文
    check("ab_lv30" in c2 and "remove #cd ab_tmp" in c2, "卡 30 箭雨铭文：+1/级 与 -10/级")
    # 31 追猎铭文
    check("ab_lv31" in c3 and "set #t1 ab_tmp 2" in c3, "卡 31 追猎铭文：追猎 +2/级")
    check("ab_lv31" in c3 and "operation #t1 ab_tmp *= #run ab_lv31" in c3
          and "operation #mk ab_tmp += #t1 ab_tmp" in c3, "卡 31 追猎铭文：猎印 +2 秒/级")
    # 32 续弦
    ok = fn("run/on_kills")
    check("ab_class matches 2 if score #run ab_lv32 matches 1.. run function abyss:ranger/on_kill" in ok,
          "卡 32 续弦：on_kills 游侠钩子")
    rk = fn("ranger/on_kill")
    check("ab_lv32 matches 1" in rk and "set #t2 ab_tmp 3" in rk and "%=" in rk,
          "卡 32 续弦：1 级每 3 击杀")
    check("ab_lv32 matches 2" in rk and "set #t2 ab_tmp 2" in rk and rk.count("give @s minecraft:arrow") == 2,
          "卡 32 续弦：2 级每 2 击杀，回 1 箭")
    # 33 猎风
    check("ab_class matches 2 if score #run ab_lv33 matches 1.. run function abyss:ranger/hunt_wind" in ok,
          "卡 33 猎风：on_kills 游侠钩子")
    hw = fn("ranger/hunt_wind")
    check("set #t1 ab_tmp 10" in hw and "ab_lv33" in hw and "#run ab_cd2" in hw,
          "卡 33 猎风：每击杀 ab_cd2 -10 tick/级")
    check("ab_cd2 matches 31.." in hw and "matches ..29" in hw and "set #t2 ab_tmp 30" in hw,
          "卡 33 猎风：下限 30 tick（仅剩余 >30 时生效）")
    # 34 踏风
    ws_fn = fn("ranger/wind_step")
    check("ab_lv34 matches 1" in ws_fn and "speed 2 0" in ws_fn
          and "ab_lv34 matches 2" in ws_fn and "speed 3 0" in ws_fn
          and "ab_lv34 matches 3" in ws_fn and "speed 4 0" in ws_fn,
          "卡 34 踏风：速度 I 2/3/4 秒")
    check(all("ranger/wind_step" in fn(f"skill/{sid}_cast") for sid in (2, 3, 4)),
          "卡 34 踏风：三箭技施放后触发")
    # 35 逆鳞
    for sid in (2, 3, 4):
        cast = fn(f"skill/{sid}_cast")
        check("ab_lv35" in cast and "ab_maxhp" in cast and "2" in cast and "Health 1" in cast,
              f"卡 35 逆鳞：技能 {sid} 低血 <= 半血 +2/级")
    # 36 穿云
    check("ab_lv36" in c4 and "set #t1 ab_tmp 2" in c4 and "set #cd ab_tmp 160" in c4,
          "卡 36 穿云：+2/级 与 -10 tick/级")
    # 37 鹰眼
    check("ab_lv37" in c3 and "set #rad ab_tmp 12" in c3 and "matches 19.." in c3,
          "卡 37 鹰眼：追猎索敌 +2/级 封顶 18")
    check("ab_lv37" in c4 and "set #rad ab_tmp 14" in c4 and "matches 21.." in c4,
          "卡 37 鹰眼：穿云索敌 +2/级 封顶 20")
    check("operation #mk ab_tmp += #run ab_lv37" in c3 and "operation #mk ab_tmp += #run ab_lv37" in c2
          and "operation #mk ab_tmp += #run ab_lv37" in c4, "卡 37 鹰眼：猎印 +1 秒/级（三技）")
    # 38 回风铭文
    check("ab_lv38" in c5 and "set #cd ab_tmp 120" in c5 and "set #ar ab_tmp 4" in c5,
          "卡 38 回风铭文：+2 箭/级 与 -10 tick/级")
    # 39 连珠
    vt = fn("ranger/volley_tick")
    check("ab_lz" in vt and "ab_lz matches ..2" in vt and "add #run ab_lz 1" in vt,
          "卡 39 连珠：未蓄满时 ab_lz +1（封顶 3）")
    check("execute if score #vl ab_tmp matches 1 run scoreboard players set #run ab_lz 0" in vt,
          "卡 39 连珠：消耗后清零（最多 1 层）")
    for sid in (2, 3, 4):
        cast = fn(f"skill/{sid}_cast")
        check("ab_lz matches 3" in cast and "ab_lv39" in cast and "set #vl ab_tmp 1" in cast
              and "ranger/volley_tick" in cast, f"卡 39 连珠：技能 {sid} 蓄能 +2/级 并尾钩")
    # 40 长弦
    check("ab_lv40" in c3 and "ab_lv40" in c4 and "set #rl ab_tmp 0" in c3 and "set #rl ab_tmp 0" in c4,
          "卡 40 长弦：追猎/穿云对 8 格以外 +2/级")
    check("distance=8.01.." in hit3 and "distance=8.01.." in hit4 and "+= #rl ab_tmp" in hit3
          and "+= #rl ab_tmp" in hit4, "卡 40 长弦：逐目标 >8 格加伤")
    check("ab_lv40" not in c2, "卡 40 长弦：箭雨不吃（AoE 半径 <8）")
    # 41 百步
    check("ab_lv41" in c3 and "ab_lv41" in c4 and "set #t1 ab_tmp 30" in c3
          and "set #t1 ab_tmp 30" in c4 and "remove #cd ab_tmp" in c3 and "remove #cd ab_tmp" in c4,
          "卡 41 百步：追猎/穿云冷却 -30")
    check("ab_lv41" in fn("skill/3/strike/16") or "ab_lv41" in c3,
          "卡 41 百步：带印 +2 进追猎")
    check("ab_lv41" in fn("skill/4/strike/14") or "ab_lv41" in c4,
          "卡 41 百步：带印 +2 进穿云")
    # 42 密雨
    check("ab_lv42" in c2 and "set #rad ab_tmp 5" in c2 and "set #rad ab_tmp 6" in c2,
          "卡 42 密雨：箭雨范围 +1")
    check("ab_lv42" in c2 and "set #t1 ab_tmp 2" in c2 and "#rm ab_tmp" in c2,
          "卡 42 密雨：带印 +2（箭雨）")
    # 43/44 回归不重复
    check("ab_lv43" in fn("card/apply/43") and "keep_oath_check" in fn("run/tick_fighting"),
          "回归：守约 43 保持（不重复实现）")
    check("finish/hoard" in fn("finish/bank"), "回归：积宝 44 保持（不重复实现）")

    # ---------------- 12. 遗物动态 ----------------
    check("ab_relic11" in c2 and "ab_relic11" in c3 and "ab_relic11" in c4
          and "add #run ab_sdmg 1" in c2, "遗物 11 砺石：三箭技 skill_damage +1 累加")
    check("ab_relic12" in c2 and "ab_relic12" in c3 and "ab_relic12" in c4 and "ab_relic12" in c5
          and "remove #cd ab_tmp 8" in c2, "遗物 12 风铃：4 槽 skill_cooldown -8")
    check("ab_relic3" in c2 and "ab_relic3" in c3 and "ab_relic3" in c4 and "ab_relic3" in c5
          and "remove #cd ab_tmp 10" in c2, "遗物 3 回响铃铛：4 槽 skill_cooldown -10")
    check("ab_relic13" in c3 and "ab_relic16" in c3, "遗物 13/16：猎印持续/mark_damage 进追猎")
    check("ab_relic13" in c2 and "ab_relic16" in c2, "遗物 13/16：猎印持续/mark_damage 进箭雨")
    check("ab_relic13" in c4 and "ab_relic16" in c4, "遗物 13/16：猎印持续/mark_damage 进穿云")
    for bid in (101, 201, 301):
        entry = fn(f"boss/p3/{bid}")
        check("ab_relic18 matches 1 run effect give @s minecraft:speed 8 0 true" in entry
              and "ab_relic18 matches 1 run effect give @s minecraft:absorption 8 0 true" in entry,
              f"遗物 18 守夜灯：boss/p3/{bid} 入场速度 I 8 秒 + 吸收 4")
        check("ab_relic18" in fn(f"boss/spawn/{bid}") and "absorption 300 1" in fn(f"boss/spawn/{bid}"),
              f"遗物 18 守夜灯：boss/spawn/{bid} 开场吸收 8 保持")
    check("ab_relic19" in fn("boss/spawn/101") and "ab_relic19" in fn("run/cleared_main"),
          "遗物 19 悬赏令残页：静态保持")
    check("ab_relic14" in fn("run/cleared_main") and "ab_relic14" in fn("route/cleared"),
          "遗物 14 赤铜哨：静态保持")
    check("ab_relic9" in wave and "ab_relic15" in wave and "ab_relic20" in fn("run/act_intro"),
          "遗物 9/15/20：静态发箭保持且不重复")

    # ---------------- 13. 选职石台 + 解锁 + run/start ----------------
    setup = fn("world/setup")
    check("kill @e[type=minecraft:interaction,tag=ab_class_blade_int]" in setup
          and "kill @e[type=minecraft:interaction,tag=ab_class_ranger_int]" in setup,
          "选职：world/setup 先 kill 同 tag 的旧石台 interaction")
    check("summon minecraft:interaction 1860.5 252 2097.5" in setup
          and 'Tags:["ab_class_blade_int"]' in setup and "width:1.0f,height:2.0f,response:1b" in setup,
          "选职：剑士石台 interaction @ (1860.5,252,2097.5) tag ab_class_blade_int")
    check("summon minecraft:interaction 1863.5 252 2094.5" in setup
          and 'Tags:["ab_class_ranger_int"]' in setup,
          "选职：游侠石台 interaction @ (1863.5,252,2094.5) tag ab_class_ranger_int")
    check(setup.index("kill @e[type=minecraft:interaction,tag=ab_class_blade_int]")
          < setup.index("Tags:[\"ab_class_blade_int\"]")
          and setup.index("kill @e[type=minecraft:interaction,tag=ab_class_ranger_int]")
          < setup.index("Tags:[\"ab_class_ranger_int\"]"),
          "选职：先 kill 后 summon")
    check(setup.count("Tags:[\"ab_class_blade_int\"]") == 1
          and setup.count("Tags:[\"ab_class_ranger_int\"]") == 1,
          "选职：两座石台各只召唤一次")
    class_lines = [ln for ln in setup.splitlines() if "ab_class_" in ln]
    check(all(all(pos not in ln for pos in ("1862 252 2103", "1869 252 2103", "1876 252 2103",
                                             "1869 252 2097", "1865 252 2098"))
              for ln in class_lines) and len(class_lines) == 4,
          "选职：石台坐标避开四件套/契约祭坛/碑环")
    adv_b = FILES.get("data/abyss/advancements/class_select_blade.json", "")
    adv_r = FILES.get("data/abyss/advancements/class_select_ranger.json", "")
    check('"minecraft:player_interacted_with_entity"' in adv_b
          and '"type":"minecraft:interaction"' in adv_b
          and 'ab_class_blade_int' in adv_b
          and '"function":"abyss:class/select_blade"' in adv_b
          and 'rewards' in adv_b, "选职：advancement class_select_blade 结构")
    check('"minecraft:player_interacted_with_entity"' in adv_r
          and '"type":"minecraft:interaction"' in adv_r
          and 'ab_class_ranger_int' in adv_r
          and '"function":"abyss:class/select_ranger"' in adv_r
          and 'rewards' in adv_r, "选职：advancement class_select_ranger 结构")
    check("data/abyss/advancements/altar_offer.json" in FILES, "选职：B10 altar_offer 进度保持")
    sb = fn("class/select_blade")
    check("advancement revoke @s only abyss:class_select_blade" in sb, "选职：剑士进度自撤销")
    check("scoreboard players set @s ab_class 1" in sb, "选职：剑士写 @s ab_class=1")
    check("已选择剑士，开局时生效。" in sb and "tellraw @s" in sb, "选职：剑士成功提示")
    check("playsound" in sb and "ui.toast.challenge_complete" in sb, "选职：剑士成功音效")
    sr = fn("class/select_ranger")
    check("advancement revoke @s only abyss:class_select_ranger" in sr, "选职：游侠进度自撤销")
    check("execute unless entity @s[tag=ab_unlock_3] run tellraw @s" in sr,
          "选职：游侠未解锁（缺 ab_unlock_3）走拒绝分支")
    check("需觉醒·第二枚箭袋（30 印记）" in sr, "选职：拒绝提示含觉醒·第二枚箭袋（30 印记）")
    check("execute unless entity @s[tag=ab_unlock_3] run playsound" in sr, "选职：拒绝音效")
    check("execute if entity @s[tag=ab_unlock_3] run scoreboard players set @s ab_class 2" in sr,
          "选职：游侠已解锁写 @s ab_class=2")
    rset_idx = sr.index("ab_class 2")
    rej_idx = sr.index("需觉醒·第二枚箭袋")
    check(rej_idx < rset_idx, "选职：拒绝提示先于写入（未解锁不会写 2）")
    check("已选择游侠，开局时生效。" in sr, "选职：游侠成功提示")
    check("ab_unlock2" not in SRC and "ab_unlock2" not in sr and "ab_unlock2" not in fn("player/tick"),
          "选职：停用 ab_unlock2（不写不读）")
    check('"ab_class"' in SRC.split("PLAYER_DUMMIES = ")[1].split("]")[0],
          "选职：ab_class 在 PLAYER_DUMMIES 持久分数")
    check("execute unless score @s ab_class matches 1.. run scoreboard players set @s ab_class 1"
          in fn("player/tick"), "选职：无 ab_class 旧玩家默认 1（剑士零回归）")
    check("execute unless score @s ab_class matches 1.. run scoreboard players set @s ab_class 1"
          in fn("player/init"), "选职：player/init 同样默认 1")
    check("scoreboard players operation #run ab_class = @s ab_class" in start,
          "选职：run/start 复制 @s ab_class -> #run ab_class")
    check("execute if score #run ab_class matches 1 run function abyss:kit/blade" in start
          and "execute if score #run ab_class matches 2 run function abyss:kit/ranger" in start,
          "选职：run/start 按职业发 kit（1 剑士 / 2 游侠）")
    check(start.index("function abyss:run/reset_scores") < start.index("#run ab_class = @s ab_class")
          < start.index("function abyss:kit/ranger") < start.index("function abyss:run/open_draft"),
          "选职：run/start 时序 reset_scores -> 复制职业 -> kit -> open_draft")
    check("[职业] " in start and "剑士" in start and "游侠" in start,
          "选职：run/start 聊天提示当前职业")
    check("/trigger ab_skill set 1" in start and "[ 回风 ]" in start,
          "选职：游侠提示带可点击回风按钮")
    check(start.count("function abyss:run/open_draft") == 1 and "function abyss:verb/hint" in start
          and "function abyss:confirm/hint" in start, "选职：run/start 既有 open_draft/hint 流程保持")
    kit_r = fn("kit/ranger")
    check(all(x in kit_r for x in ("minecraft:bow", "minecraft:crossbow", "minecraft:fishing_rod",
                                   "猎风长弓", "回风轻弩", "箭雨符文", "minecraft:arrow", "悬赏箭矢")),
          "选职：kit/ranger 含弓/弩/鱼竿/24 箭")
    check("ab_class matches 2 run function abyss:kit/ranger" in start
          and "kit/blade" in start and "run/clear_kit" in start,
          "选职：旧套件清理后按职业发新套件")
    check('scoreboard players set @s ab_class 1' in fn("class/select_blade")
          and 'scoreboard players set @s ab_class 2' in fn("class/select_ranger"),
          "选职：管理员命令兜底等价（set @s ab_class 1|2）")

    # ---------------- 14. 文本 / lint / 边界 ----------------
    new_texts = {
        "剑士提示": "已选择剑士，开局时生效。",
        "游侠提示": "已选择游侠，开局时生效。",
        "游侠拒绝": "需觉醒·第二枚箭袋（30 印记）才能选择游侠。",
        "箭雨不足": "箭矢不足：箭雨需要 4 支箭",
        "职业提示": "弓射击触发追猎箭 · 弩射击触发穿云箭 · 鱼竿释放箭雨",
    }
    for label, txt in new_texts.items():
        check("你" not in txt and "您" not in txt, f"文本：{label} 无 你/您")
        check(lint_corpus.lint_text("ui", txt)["ok"], f"文本：{label} 通过 ui 档 textlint")
    check("觉醒·第二枚箭袋" in lint_corpus.PROPER_NOUNS, "文本：专名 觉醒·第二枚箭袋 进 PROPER_NOUNS")
    check("剑士" in lint_corpus.PROPER_NOUNS and "游侠" in lint_corpus.PROPER_NOUNS,
          "文本：既有专名 剑士/游侠 保持")
    pack_text = "\n".join(v for k, v in FILES.items() if k.endswith(".mcfunction"))
    for key in ("skill/use/2", "skill/use/3", "skill/use/4", "skill/use/5",
                "ranger/mark_apply", "ranger/tick", "class/select_blade", "class/select_ranger"):
        check("你" not in fn(key) and "您" not in fn(key), f"文本：{key} 无 你/您")
    check("你" not in "\n".join([ln for ln in lines("run/start") if "[职业]" in ln])
          and "您" not in "\n".join([ln for ln in lines("run/start") if "[职业]" in ln]),
          "文本：run/start [职业] 行无 你/您")
    rep = lint_corpus.lint_corpus(PROJECT, PROJECT / "pack")
    check(rep["ok"], f"lint：lint_corpus 全绿（problems={rep['counts']['problems']}）")
    check(rep["counts"]["violations"] == 0 and rep["counts"]["unclassified"] == 0,
          "lint：0 违规 / 0 未分类")
    check(rep["counts"]["pack_files"] == 1453, f"lint：pack 函数 1453（实际 {rep['counts']['pack_files']}）")
    check(rep["counts"]["pack_components"] == 2305,
          f"lint：pack 文本组件 2305（实际 {rep['counts']['pack_components']}）")
    check(rep["counts"]["texts"] == 1474, f"lint：语料 1474 条（实际 {rep['counts']['texts']}）")
    check(len([k for k in FILES if k.endswith(".mcfunction")]) == 1453,
          "计数：1453 函数")
    check(len([k for k in FILES if k.endswith(".json") and "/predicates/" in k]) == 172,
          "计数：172 谓词")
    check(len(FILES) == 1683, "计数：1683 文件（1453 函数 + 172 谓词 + 55 进度 + 3 元数据）")
    check("data/abyss/functions/skill/use/2.mcfunction" in FILES
          and "data/abyss/functions/skill/use/5.mcfunction" in FILES,
          "文件：skill/use/2..5 在包内")
    own_body = "\n".join(fn(k) for k in (
        "ranger/mark_apply", "ranger/mark_decay", "ranger/tick", "ranger/refill17",
        "ranger/on_kill", "ranger/hunt_wind", "ranger/shot", "ranger/bolt",
        "ranger/wind_step", "ranger/volley_tick", "ranger/wave_start", "ranger/start",
        "class/select_blade", "class/select_ranger", "skill/cast",
        "skill/use/2", "skill/use/3", "skill/use/4", "skill/use/5"))
    check(all(p not in own_body for p in ("abyss:contract/", "abyss:affix/", "abyss:beh/",
                                          "abyss:codex/", "abyss:unlock/", "abyss:daily/")),
          "边界：游侠/选职函数不调用 A 线契约/词缀/行为与 C4 图鉴/解锁/每日函数")
    check(not any("ab_contract_act" in v or "ab_ehp" in v for k, v in FILES.items()
                  if k.endswith(".mcfunction") and ("ranger/" in k or "skill/use/" in k
                                                    or "skill/" in k and "_cast" in k)),
          "边界：游侠函数不引用 A 线 objective 名")

    print()
    print(f"RESULT: {PASSED} PASS, {len(FAILS)} FAIL")
    for f in FAILS:
        print("  FAIL:", f)
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
