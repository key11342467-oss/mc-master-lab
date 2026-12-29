#!/usr/bin/env python3
"""C4 W2 离线断言：营地解锁树 8 节点 + 觉醒祭坛 + 契约祭坛。

覆盖：
1. game.json.unlock：8 节点冻结名/位值/成本（合计 500）/前置/门槛/效果/effect_text；validate_unlock 负向；
2. 持久化：@s ab_unlock_mask + tag ab_unlock_1..8 双写，不进 STATE、reset/cleanup/finish 不清；
3. 觉醒祭坛：interaction（ab_unlock_int）+ advancement（abyss:unlock_open）+ unlock/show（≤12 行）+ buy/buy_do 门槛与报缺；
4. 契约祭坛：interaction（ab_contract_int）+ advancement（abyss:contract_open）+ contract/show|offer_roll|pick|chosen；
   候选日期哈希确定性、0/1..3/4..13 值域、契约 6–10 的 tag=ab_unlock_7 门；
5. 钩子：run/start(unlock/apply N1/N4/N5)、run/cleared_main(N2)、run/reroll_request/reroll_free(N4)、
   run/tick_fighting+revive_check/revive(N6)、N7 交接（不碰 daily/*）、N8 降级（待 C5，不造 BGM）；
6. 触发/进度/坐标/world/setup 幂等；7. lint 分类/专名/全量语料 0 违规 0 未分类。

运行：python tests/test_c4_unlock.py   （打印 PASS/FAIL 行 + RESULT，退出码 0/1）
"""
from __future__ import annotations

import copy
import importlib.util
import json
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
TOOLS = PROJECT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

spec = importlib.util.spec_from_file_location("abyss_build", TOOLS / "build.py")
mod = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(mod)
import lint_corpus  # noqa: E402
import gen_world  # noqa: E402

FAILS: list[str] = []
PASSED = 0


def check(cond: bool, label: str) -> None:
    global PASSED
    if cond:
        PASSED += 1
        print("PASS: " + label)
    else:
        FAILS.append(label)
        print("FAIL: " + label)


GAME = mod.load_game()
FILES = mod.build_pack(GAME)


def fn(name: str) -> str:
    return FILES.get(f"data/abyss/functions/{name}.mcfunction", "")


def fl(name: str) -> list[str]:
    return [ln for ln in fn(name).splitlines() if ln.strip()]


def expect_error(label: str, mutate) -> None:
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


def main() -> int:
    unlock = GAME["unlock"]
    nodes = unlock["nodes"]
    by_id = {n["id"]: n for n in nodes}
    contracts = {c["id"]: c for c in GAME["contracts"]}

    # ---------------- 1. 数据：8 节点 / 位值 / 成本 / 前置 / 门槛 / 效果 ---------------- #
    check("unlock" in GAME and isinstance(unlock, dict), "game.json 新增顶层 unlock 块")
    check(unlock.get("version") == 1 and unlock.get("currency") == "ab_marks"
          and unlock.get("mask_max") == 255, "unlock 元数据：version=1 / currency=ab_marks / mask_max=255")
    check(isinstance(nodes, list) and len(nodes) == 8 and [n["id"] for n in nodes] == list(range(1, 9)),
          "8 节点且 id 连续 1..8")
    expected_names = ["启程", "拾荒手", "第二枚箭袋", "旧牌匣", "古碑拓片", "复燃之羽", "日晷", "回声室"]
    check([n["name"] for n in nodes] == expected_names, "节点命名冻结：N1..N8 名称逐一匹配")
    check(len({n["name"] for n in nodes}) == 8, "节点名称不重复")
    expected_costs = [0, 15, 30, 50, 70, 90, 110, 135]
    check([n["cost"] for n in nodes] == expected_costs, "节点成本 0/15/30/50/70/90/110/135")
    check(sum(n["cost"] for n in nodes) == 500, "节点总耗 500 印记")
    bits = [mod.unlock_bit(i) for i in range(1, 9)]
    check(bits == [1, 2, 4, 8, 16, 32, 64, 128], "位值 2^(n-1)：N1=1..N8=128（N3=4）")
    check(mod.unlock_mask(range(1, 9)) == 255, "满解锁掩码 = 255")
    check(mod.unlock_mask([1, 3]) == 5 and mod.unlock_mask([2, 4, 5]) == 2 + 8 + 16,
          "掩码公式：已解锁节点位值之和")
    expected_requires = {1: [], 2: [], 3: [], 4: [], 5: [2], 6: [4], 7: [5], 8: [6]}
    check({n["id"]: n["requires"] for n in nodes} == expected_requires,
          "前置：N5←N2 / N6←N4 / N7←N5 / N8←N6，其余无前置")
    expected_gates = {
        1: [], 2: [], 3: [], 4: [],
        5: [{"stat": "ab_stele_read", "min": 8}],
        6: [],
        7: [{"stat": "ab_codex_count", "min": 20}],
        8: [{"stat": "ab_codex_count", "min": 30}],
    }
    check({n["id"]: n["gates"] for n in nodes} == expected_gates,
          "非印记门槛：N5 已读碑≥8 / N7 图鉴≥20 / N8 图鉴≥30")
    expected_effects = ["start_gold+4", "stage_gold+2", "class_ranger", "free_reroll",
                        "start_card+codex_bonus", "revive_25",
                        "daily_win_plus3+contracts_6_10", "bgm_hidden"]
    check([n["effect"] for n in nodes] == expected_effects, "effect 白名单与 8 节点一一对应")
    check(all(isinstance(n["effect_text"], str) and n["effect_text"] for n in nodes),
          "每节点 effect_text 非空")
    check(by_id[1]["effect_text"] == "每局起始金币 +4"
          and by_id[2]["effect_text"] == "每阶段结算金币 +2"
          and by_id[4]["effect_text"] == "每局首次重抽免费"
          and "随机秘卷" in by_id[5]["effect_text"]
          and "吸收 II 6 秒" in by_id[6]["effect_text"]
          and "契约 6–10" in by_id[7]["effect_text"]
          and "留声机" in by_id[8]["effect_text"],
          "effect_text 与设计 §3.2 冻结文案一致")
    check(mod.validate_unlock(GAME) is None, "validate_unlock 真实数据通过")
    check(all(contracts[i].get("requires_tag") == "ab_unlock_7" and contracts[i].get("unlock_marks") == 0
              for i in range(6, 11)), "契约 6–10 保持 requires_tag=ab_unlock_7 + unlock_marks=0（零改字段）")
    check(all(not contracts[i].get("requires_tag") for i in range(1, 6)),
          "契约 1–5 无 requires_tag（默认解锁）")

    # validate_unlock / validate_config 负向
    expect_error("缺 unlock 块被拒", lambda g: g.pop("unlock"))
    expect_error("节点数 7 被拒", lambda g: g["unlock"]["nodes"].pop())
    expect_error("节点名改写被拒", lambda g: g["unlock"]["nodes"][0].__setitem__("name", "出发"))
    expect_error("节点重名被拒", lambda g: g["unlock"]["nodes"][1].__setitem__("name", "启程"))
    expect_error("id 顺序错被拒", lambda g: g["unlock"]["nodes"][1].__setitem__("id", 9))
    expect_error("总成本 != 500 被拒", lambda g: g["unlock"]["nodes"][1].__setitem__("cost", 16))
    expect_error("负成本被拒", lambda g: g["unlock"]["nodes"][0].__setitem__("cost", -1))
    expect_error("前置引用未来节点被拒", lambda g: g["unlock"]["nodes"][4].__setitem__("requires", [7]))
    expect_error("前置引用自身被拒", lambda g: g["unlock"]["nodes"][4].__setitem__("requires", [5]))
    expect_error("前置重复被拒", lambda g: g["unlock"]["nodes"][4].__setitem__("requires", [2, 2]))
    expect_error("未知门槛 stat 被拒", lambda g: g["unlock"]["nodes"][4].__setitem__("gates", [{"stat": "ab_unknown", "min": 1}]))
    expect_error("门槛 min 越界被拒", lambda g: g["unlock"]["nodes"][4].__setitem__("gates", [{"stat": "ab_stele_read", "min": 99}]))
    expect_error("effect 不在白名单被拒", lambda g: g["unlock"]["nodes"][0].__setitem__("effect", "free_lunch"))
    expect_error("mask_max != 255 被拒", lambda g: g["unlock"].__setitem__("mask_max", 127))
    expect_error("currency 非 ab_marks 被拒", lambda g: g["unlock"].__setitem__("currency", "gold"))
    expect_error("version != 1 被拒", lambda g: g["unlock"].__setitem__("version", 2))
    expect_error("空 effect_text 被拒", lambda g: g["unlock"]["nodes"][0].__setitem__("effect_text", ""))
    expect_error("契约 requires_tag 指向不存在节点被拒",
                 lambda g: next(c for c in g["contracts"] if c["id"] == 6).__setitem__("requires_tag", "ab_unlock_9"))
    expect_error("契约 unlock_marks != 0 被拒",
                 lambda g: next(c for c in g["contracts"] if c["id"] == 6).__setitem__("unlock_marks", 10))
    check(mod.contract_offer_ids(20000101, 5) == mod.contract_offer_ids(20000101, 5),
          "contract_offer_ids 确定性（同输入同输出）")
    check(all(mod.contract_offer_ids(d, 5) == mod.contract_offer_ids(d, 5) for d in (20261229, 20270107, 20260101)),
          "contract_offer_ids 多日期确定")
    for cap in (5, 10):
        ok = True
        for day in range(20261201, 20261240):
            ids = mod.contract_offer_ids(day, cap)
            if len(set(ids)) != 3 or not all(1 <= x <= cap for x in ids):
                ok = False
                break
        check(ok, f"contract_offer_ids cap={cap}: 3 槽不重复且落在 1..{cap}")

    # ---------------- 2. 持久化 / 注册 ---------------- #
    check("ab_unlock_mask" in mod.C4_PERSISTENT_OBJECTIVES
          and "ab_unlock_mask" not in mod.STATE_OBJECTIVES,
          "ab_unlock_mask 注册为 @s 持久（不在 STATE_OBJECTIVES）")
    check("execute unless score @s ab_unlock_mask matches 0.. run scoreboard players add @s ab_unlock_mask 0" in fl("player/tick"),
          "player/tick 已有 1 行 ab_unlock_mask 缺省补 0")
    load = fn("load")
    check("scoreboard objectives add ab_unlock_mask dummy" in load
          and "scoreboard objectives add ab_unlock trigger" in load
          and "scoreboard objectives add ab_contract_pick trigger" in load,
          "load 注册 ab_unlock_mask dummy 与 ab_unlock / ab_contract_pick trigger")
    check(all(o in mod.C3_INTERFACE_PERSISTENT_OBJECTIVES for o in ("ab_ct_offer1", "ab_ct_offer2", "ab_ct_offer3"))
          and all(f"scoreboard objectives add {o} dummy" in load for o in mod.C3_INTERFACE_PERSISTENT_OBJECTIVES)
          and not (set(mod.C3_INTERFACE_PERSISTENT_OBJECTIVES) & set(mod.STATE_OBJECTIVES)),
          "ab_ct_offer1..3 由 W2 注册 dummy（C3 持久候选槽），不入 STATE_OBJECTIVES")
    ptick = fn("player/tick")
    check(all(ptick.count(f"execute unless score @s {o} matches 0.. run scoreboard players add @s {o} 0") == 1
              for o in mod.C3_INTERFACE_PERSISTENT_OBJECTIVES),
          "player/tick 为 ab_ct_offer1..3 各补 0 一次")
    reset = fn("run/reset_scores")
    cleanup = fn("run/cleanup")
    finish_all = "\n".join(fn(f"finish/{n}") for n in ("bank", "victory", "defeat", "abandon", "summary"))
    check("ab_unlock_mask" not in reset and "ab_ct_offer" not in reset
          and "ab_unlock_mask" not in cleanup and "ab_ct_offer" not in cleanup
          and "ab_unlock_mask" not in finish_all and "ab_ct_offer" not in finish_all,
          "ab_unlock_mask / ab_ct_offer1..3 不被 reset_scores / cleanup / finish/* 清理")
    check(re.search(r"scoreboard players set #run ab_contract 0", reset) is not None
          and "@s ab_contract" not in reset and "@s ab_contract" not in cleanup
          and "@s ab_contract" not in finish_all,
          "@s ab_contract 持久：reset_scores 只清 #run ab_contract；cleanup/finish 不碰玩家契约（可清 #run 状态）")
    check(all("remove ab_unlock" not in v for v in FILES.values()),
          "全部生成物无 tag/分数 remove ab_unlock（节点永久）")
    check(all("ab_unlock_mask" not in fn(f) for f in ("finish/victory", "finish/defeat", "finish/abandon")),
          "finish/* 不回退已花印记/解锁")

    # ---------------- 3. 触发 dispatch ---------------- #
    trig = fl("player/triggers")
    trig_txt = "\n".join(trig)
    check("execute if score @s ab_unlock matches 1..8 run function abyss:unlock/buy" in trig_txt
          and "execute if score @s ab_unlock matches 9 run function abyss:unlock/show" in trig_txt,
          "ab_unlock dispatch：1..8→unlock/buy；9→unlock/show")
    check("execute if score @s ab_contract_pick matches 0..13 run function abyss:contract/pick" in trig_txt,
          "ab_contract_pick dispatch：0..13→contract/pick")
    check("scoreboard players set @s ab_unlock 0" in trig_txt
          and "scoreboard players e" + "nable @s ab_unlock" in trig_txt
          and "scoreboard players set @s ab_contract_pick -1" in trig_txt
          and "scoreboard players enable @s ab_contract_pick" in trig_txt,
          "trigger 复位：ab_unlock 0；ab_contract_pick -1（避免 0 清除值每 tick 误触发）并 enable")
    check(trig_txt.index("ab_unlock matches 1..8 run function") < trig_txt.index("scoreboard players set @s ab_unlock 0")
          and trig_txt.index("ab_contract_pick matches 0..13 run function") < trig_txt.index("scoreboard players set @s ab_contract_pick -1"),
          "dispatch 均发生在对应 trigger 复位之前")
    check(trig.count("scoreboard players enable @s ab_unlock") == 1
          and trig.count("scoreboard players enable @s ab_contract_pick") == 1,
          "两个 trigger 各 enable 恰好一次")
    check("scoreboard players set @s ab_contract_pick -1" in fn("player/init"),
          "player/init 首次进服也把 ab_contract_pick 置 -1（避免 0 值误触发清除）")
    check(not any(re.search(r"@s ab_unlock .*run function", ln) and "matches 0" in ln for ln in trig),
          "ab_unlock 无 0 值 dispatch（0/其余忽略）")
    check(len(mod.TRIGGERS) == 23 and set(mod.C4_TRIGGERS) == {"ab_codex", "ab_unlock", "ab_daily", "ab_contract_pick"}
          and "ab_skill" in mod.TRIGGERS,
          "TRIGGERS 23（C4 4 + C3-3 ab_skill；本线不新增 trigger）")

    # ---------------- 4. 觉醒祭坛：interaction / advancement / show ---------------- #
    setup = fn("world/setup")
    kill_u = "execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_unlock_int]"
    summon_u = ('execute in minecraft:overworld run summon minecraft:interaction 1869.0 252.0 2103.0 '
                '{Tags:["ab_unlock_int"],width:1.8f,height:2.8f,response:1b}')
    check(kill_u in setup and summon_u in setup, "world/setup 觉醒祭坛先 kill 同 tag 再 summon 于 (1869,252,2103)")
    check(setup.index(kill_u) < setup.index(summon_u), "觉醒祭坛 kill 在 summon 之前（幂等）")
    adv_u = json.loads(FILES.get("data/abyss/advancements/unlock_open.json", "{}") or "{}")
    crit_u = adv_u.get("criteria", {}).get("c", {})
    check(crit_u.get("trigger") == "minecraft:player_interacted_with_entity"
          and crit_u.get("conditions", {}).get("entity", {}).get("type") == "minecraft:interaction"
          and 'Tags:["ab_unlock_int"]' in crit_u.get("conditions", {}).get("entity", {}).get("nbt", ""),
          "abyss:unlock_open advancement：右键 interaction tag=ab_unlock_int")
    check(adv_u.get("rewards", {}).get("function") == "abyss:unlock/show",
          "abyss:unlock_open rewards → abyss:unlock/show")
    show = fl("unlock/show")
    check(show[0] == "advancement revoke @s only abyss:unlock_open",
          "unlock/show 首行 revoke abyss:unlock_open（可重复触发）")
    check(len(show) <= 12, f"unlock/show ≤12 行（实际 {len(show)}）")
    check(any("ab_marks" in ln and "ab_tmp" in ln and "#uc" in ln and "/8" in ln for ln in show),
          "unlock/show 页头含累计印记 / 已觉醒 c/8")
    check([ln for ln in show if ln.startswith("function abyss:unlock/line/")] ==
          [f"function abyss:unlock/line/{i}" for i in range(1, 9)],
          "unlock/show 逐节点调用 unlock/line/1..8")
    check(sum(1 for ln in show if ln.startswith("tellraw @s")) == 2 and "unlock/count" in show[1],
          "unlock/show 聊天输出行 = 页头 + 8 节点 + 页脚（10 行 ≤12）")
    count_fn = fl("unlock/count")
    check(count_fn[0] == "scoreboard players set #uc ab_tmp 0"
          and all(f"execute if entity @s[tag=ab_unlock_{i}] run scoreboard players add #uc ab_tmp 1" in count_fn
                  for i in range(1, 9)) and len(count_fn) == 9,
          "unlock/count 按 ab_unlock_1..8 统计已觉醒数")
    for i in range(1, 9):
        name = by_id[i]["name"]
        etext = by_id[i]["effect_text"]
        row = fl(f"unlock/line/{i}")
        unlocked = next((ln for ln in row if f"tag=ab_unlock_{i}]" in ln and "tellraw @s" in ln and "[✓]" in ln), "")
        unlockable = next((ln for ln in row if f"unless entity @s[tag=ab_unlock_{i}] if score #ok ab_tmp matches 1" in ln), "")
        locked = next((ln for ln in row if f"unless entity @s[tag=ab_unlock_{i}] if score #ok ab_tmp matches 0" in ln), "")
        check(f"N{i} {name}" in unlocked and etext in unlocked,
              f"unlock/line/{i} 已觉醒行：N{i} {name} + 效果文案")
        check(f"[解锁]" in unlockable and f"/trigger ab_unlock set {i}" in unlockable
              and f"clickEvent" in unlockable,
              f"unlock/line/{i} 可解锁行：[解锁] click → /trigger ab_unlock set {i}")
        check("需 " in locked and f"需 {by_id[i]['cost']} 印记" in locked
              and f"if score @s ab_marks matches {by_id[i]['cost']}.." in "\n".join(row),
              f"unlock/line/{i} 门槛/成本文案与条件：需 {by_id[i]['cost']} 印记")
    check("需先觉醒 N2 拾荒手" in fn("unlock/line/5") and "需 碑词8" in fn("unlock/line/5")
          and "if entity @s[tag=ab_unlock_2]" in fn("unlock/line/5") and "ab_stele_read matches 8.." in fn("unlock/line/5"),
          "unlock/line/5 前置 N2 + 已读碑≥8 显示/条件")
    check("需先觉醒 N4 旧牌匣" in fn("unlock/line/6"), "unlock/line/6 前置 N4 旧牌匣")
    check("需先觉醒 N5 古碑拓片" in fn("unlock/line/7") and "需 图鉴20" in fn("unlock/line/7")
          and "ab_codex_count matches 20.." in fn("unlock/line/7"), "unlock/line/7 前置 N5 + 图鉴≥20")
    check("需先觉醒 N6 复燃之羽" in fn("unlock/line/8") and "需 图鉴30" in fn("unlock/line/8")
          and "ab_codex_count matches 30.." in fn("unlock/line/8"), "unlock/line/8 前置 N6 + 图鉴≥30")
    check("待 C5" in fn("unlock/line/8") and "待 C5" in fn("unlock/buy_do"),
          "N8 回声室页面/buy_do 正常状态 + 标「待 C5」")
    check("待 C5" not in fn("unlock/line/1") and "待 C5" not in fn("unlock/line/7"),
          "N1/N7 不标待 C5")

    # ---------------- 5. unlock/buy + buy_do ---------------- #
    buy = fl("unlock/buy")
    buy_txt = "\n".join(buy)
    check("scoreboard players operation #t ab_tmp = @s ab_unlock" in buy_txt,
          "unlock/buy 读取 trigger 值到 #t")
    check("只能回到营地·觉醒祭坛解锁。" in buy_txt
          and "if entity @s[tag=ab_owner]" in buy_txt
          and "unless score #run ab_phase matches 0" in buy_txt,
          "unlock/buy 门：非挑战者 + #run ab_phase 0，否则提示回营地")
    for i in range(1, 9):
        name = by_id[i]["name"]
        cost = by_id[i]["cost"]
        success = next((ln for ln in buy if f"if score #t ab_tmp matches {i} " in ln
                        and ln.rstrip().endswith("run function abyss:unlock/buy_do")), "")
        ok = (success != "" and "if entity @s[tag=!ab_owner]" in success
              and "if score #run ab_phase matches 0" in success
              and f"unless entity @s[tag=ab_unlock_{i}]" in success
              and f"if score @s ab_marks matches {cost}.." in success)
        for r in by_id[i]["requires"]:
            ok = ok and f"if entity @s[tag=ab_unlock_{r}]" in success
        for g in by_id[i]["gates"]:
            ok = ok and f"if score @s {g['stat']} matches {g['min']}.." in success
        check(ok, f"unlock/buy N{i} 成功条件齐全（门/未解锁/前置/门槛/印记≥{cost}）→ buy_do")
        check(f"N{i} {name} 已觉醒。" in buy_txt, f"unlock/buy N{i} 已解锁报「已觉醒」")
        if cost > 0:
            check(f"if score @s ab_marks matches ..{cost - 1}" in buy_txt
                  and f"印记不足，需 {cost} 印记，当前 " in buy_txt,
                  f"unlock/buy N{i} 印记不足报具体数值（需 {cost} / 当前）")
        else:
            check(f"印记不足，需 {cost} 印记" not in buy_txt, "unlock/buy N1（成本 0）无印记不足分支")
    check("需要先觉醒 N2 拾荒手。" in buy_txt and "unless entity @s[tag=ab_unlock_2]" in buy_txt,
          "unlock/buy N5 缺前置报「需要先觉醒 N2 拾荒手」")
    check("需要先觉醒 N4 旧牌匣。" in buy_txt and "需要先觉醒 N5 古碑拓片。" in buy_txt
          and "需要先觉醒 N6 复燃之羽。" in buy_txt,
          "unlock/buy N6/N7/N8 缺前置各报具体节点")
    check("需 碑词8，当前 " in buy_txt and '{"score":{"name":"@s","objective":"ab_stele_read"}}' in buy_txt,
          "unlock/buy N5 门槛不足报「需 碑词8，当前 {@s ab_stele_read}」")
    check("需 图鉴20，当前 " in buy_txt and "需 图鉴30，当前 " in buy_txt
          and '{"score":{"name":"@s","objective":"ab_codex_count"}}' in buy_txt,
          "unlock/buy N7/N8 门槛不足报图鉴 20/30 与当前值")
    for cid, need in ((5, "if score @s ab_stele_read matches 8.."),
                      (7, "if score @s ab_codex_count matches 20.."),
                      (8, "if score @s ab_codex_count matches 30..")):
        cond = [ln for ln in buy if f"ab_marks matches ..{by_id[cid]['cost'] - 1}" in ln]
        check(bool(cond) and need in cond[0], f"unlock/buy N{cid} 印记不足分支已叠加门槛条件 {need}")

    do = fl("unlock/buy_do")
    do_txt = "\n".join(do)
    for i in range(1, 9):
        bit = 1 << (i - 1)
        cost = by_id[i]["cost"]
        ok = (f"execute if score #t ab_tmp matches {i} run scoreboard players add @s ab_unlock_mask {bit}" in do
              and f"execute if score #t ab_tmp matches {i} run tag @s add ab_unlock_{i}" in do
              and f"[觉醒]" in do_txt and f"N{i} {by_id[i]['name']}" in do_txt)
        if cost > 0:
            ok = ok and f"execute if score #t ab_tmp matches {i} run scoreboard players remove @s ab_marks {cost}" in do
        else:
            ok = ok and not any(ln.startswith(f"execute if score #t ab_tmp matches {i} run scoreboard players remove")
                                for ln in do)
        check(ok, f"unlock/buy_do N{i} 扣 {cost} 印记 + 掩码位值 {bit} + tag ab_unlock_{i} 双写 + 回执")
    check("playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.8 1.2" in do
          and do[-1] == "function abyss:unlock/show",
          "unlock/buy_do 成功音效 + 刷新 unlock/show")
    check("待 C5" in "\n".join(ln for ln in do if "matches 8 run tellraw" in ln),
          "unlock/buy_do N8 回执含「待 C5」")
    check("ab_unlock2" not in "\n".join(FILES.values()) and "ab_unlock2" not in json.dumps(GAME, ensure_ascii=False),
          "ab_unlock2 零出现（N3 唯一真相 tag=ab_unlock_3，位值 4）")
    check("ab_unlock_3" in do_txt and "ab_unlock_mask 4" in do_txt,
          "N3 双写 tag ab_unlock_3 + mask 4")

    # ---------------- 6. unlock/apply + 钩子 N1/N2/N4/N5/N6 ---------------- #
    start = fl("run/start")
    start_txt = "\n".join(start)
    i_gold0 = next((i for i, ln in enumerate(start) if ln == "scoreboard players set @s ab_gold 0"), -1)
    i_apply = next((i for i, ln in enumerate(start) if ln == "function abyss:unlock/apply"), -1)
    i_draft = next((i for i, ln in enumerate(start) if ln == "function abyss:run/open_draft"), -1)
    check(0 <= i_gold0 < i_apply < i_draft,
          "run/start：unlock/apply 在 @s ab_gold 0 之后、run/open_draft 之前")
    check("function abyss:daily/apply" in start and "function abyss:contract/apply" in start
          and start.index("function abyss:daily/apply") < start.index("function abyss:contract/apply") < i_apply < i_draft,
          "run/start 合并顺序：daily/apply → contract/apply → unlock/apply → run/open_draft")
    apply = fl("unlock/apply")
    apply_txt = "\n".join(apply)
    check("execute if entity @s[tag=ab_unlock_1] run scoreboard players add @s ab_gold 4" in apply,
          "N1 启程：每局起始金币 +4（tag=ab_unlock_1 门）")
    check("execute if entity @s[tag=ab_unlock_4] run scoreboard players set #run ab_free_reroll 1" in apply,
          "N4 旧牌匣：unlock/apply 置 #run ab_free_reroll 1（tag 门）")
    check("execute if entity @s[tag=ab_unlock_5] run function abyss:reward/card_random" in apply,
          "N5 古碑拓片：开局额外 1 张随机秘卷（reward/card_random，open_draft 前）")
    i_a1 = next((i for i, ln in enumerate(apply) if "ab_gold 4" in ln), -1)
    i_a4 = next((i for i, ln in enumerate(apply) if "ab_free_reroll 1" in ln), -1)
    i_a5 = next((i for i, ln in enumerate(apply) if "reward/card_random" in ln), -1)
    check(0 <= i_a1 < i_a4 < i_a5, "unlock/apply 行序：N1 金币 → N4 免费标记 → N5 随机秘卷")
    check(all(ln.startswith("#") or ln.startswith("execute if entity @s[tag=") for ln in apply),
          "unlock/apply 每一条效果都被 tag 门包住（无无条件发放）")
    check(apply[-1].startswith("#") and "N2/N3/N6/N7/N8" in apply[-1],
          "unlock/apply 注释标明 N2/N3/N6/N7/N8 各自钩子归属")
    rc = fn("reward/card_random")
    check("reward/card_try" in rc and "draft/clear_offers" in rc
          and "draft/apply" in fn("reward/try_offer1") and "draft/picked" in fn("reward/try_offer1"),
          "reward/card_random 直接入牌组（draft/apply + picked），不进入选牌")

    cleared = fl("run/cleared_main")
    n2_line = "execute if entity @s[tag=ab_unlock_2] run scoreboard players add #gold ab_tmp 2"
    check(n2_line in cleared, "run/cleared_main 含 N2 拾荒手：#gold += 2（tag=ab_unlock_2）")
    i_n2 = cleared.index(n2_line)
    i_floor = max(i for i, ln in enumerate(cleared) if ln == "execute if score #gold ab_tmp matches ..0 run scoreboard players set #gold ab_tmp 0")
    i_book = next(i for i, ln in enumerate(cleared) if ln == "scoreboard players operation @s ab_gold += #gold ab_tmp")
    check(i_floor < i_n2 < i_book, "N2 +2 在金币结算（下限 0）之后、@s ab_gold 入账（daily 倍率前）之前")
    check(cleared.count(n2_line) == 1, "N2 行唯一（含 Boss 阶段共用 cleared_main）")

    rer = fl("run/reroll_request")
    rer_txt = "\n".join(rer)
    check("execute if entity @s[tag=ab_unlock_4] if score #run ab_free_reroll matches 1 "
          "run scoreboard players set #t2 ab_tmp 1" in rer_txt,
          "run/reroll_request N4 免费分支：tag=ab_unlock_4 + #run ab_free_reroll 1 → #t2=1")
    check("if score #t2 ab_tmp matches 1 run function abyss:run/reroll_free" in rer_txt,
          "reroll_request 免费分支调用 run/reroll_free")
    check("if score #t2 ab_tmp matches 0 if score @s ab_gold < #t1 ab_tmp" in rer_txt
          and "if score #t2 ab_tmp matches 0 if score @s ab_gold >= #t1 ab_tmp run function abyss:run/reroll_do" in rer_txt,
          "reroll_request 付费分支以 #t2=0 守卫（同 tick 不双触发）")
    free = fn("run/reroll_free")
    check("scoreboard players set #run ab_free_reroll 0" in free and "ab_gold" not in free
          and "draft/roll" in free and "draft/show" in free,
          "run/reroll_free 清标记、不扣金币、重抽并刷新")
    check("scoreboard players operation @s ab_gold -= #t1 ab_tmp" in fn("run/reroll_do"),
          "run/reroll_do 付费路径保留（原价 5 扣减）")

    fight = fl("run/tick_fighting")
    n6_line = ("execute if entity @s[tag=ab_unlock_6] if score #run ab_revive_used matches 0 "
               "run function abyss:run/revive_check")
    check(n6_line in fight, "run/tick_fighting 含 N6 复燃之羽触发行（tag=ab_unlock_6 + ab_revive_used 0）")
    check("revive_check" in fn("run/tick_fighting") and "phoenix_check" in fn("run/tick_fighting")
          and "keep_oath_check" in fn("run/tick_fighting"),
          "N6 与不死鸟/守约独立并存")
    rvc = fl("run/revive_check")
    check("scoreboard players set #t2 ab_tmp 4" in rvc
          and "scoreboard players operation #t1 ab_tmp *= #run ab_maxhp" in rvc
          and "scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp" in rvc,
          "revive_check 阈值 = ab_maxhp / 4（≤25%）")
    check(any("if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run function abyss:run/revive" in ln
              for ln in rvc), "revive_check 1≤生命≤25% 上限时触发 revive")
    rv = fl("run/revive")
    check(rv[0] == "scoreboard players set #run ab_revive_used 1" and "ab_revive_used" in mod.STATE_OBJECTIVES,
          "revive 置 #run ab_revive_used 1（每局一次；入 STATE reset_scores 清零）")
    check("effect give @s minecraft:instant_health 1 1 true" in rv
          and "effect give @s minecraft:absorption 6 1 true" in rv
          and "resistance" not in "\n".join(rv),
          "revive 回 8 生命（instant_health amp1）+ 吸收 II 6 秒，无额外抗性")
    check("playsound minecraft:item.totem.use" in "\n".join(rv)
          and "particle minecraft:totem_of_undying" in "\n".join(rv)
          and "复燃之羽燃起" in "\n".join(rv),
          "revive 粒子和音效 + 动作栏提示")
    check("ab_revive_used" not in fn("run/act_intro"),
          "ab_revive_used 不在 run/act_intro 重置（每局一次而非每幕一次）")
    check("ab_revive_used" not in reset.replace("scoreboard players set #run ab_revive_used 0", ""),
          "reset_scores 仅随 STATE 清零 ab_revive_used")

    # ---------------- 7. 契约祭坛：interaction / advancement / show / offer / pick ---------------- #
    kill_c = "execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_contract_int]"
    summon_c = ('execute in minecraft:overworld run summon minecraft:interaction 1869.0 252.0 2097.0 '
                '{Tags:["ab_contract_int"],width:1.8f,height:2.8f,response:1b}')
    check(kill_c in setup and summon_c in setup and setup.index(kill_c) < setup.index(summon_c),
          "world/setup 契约祭坛先 kill 同 tag 再 summon 于 (1869,252,2097)")
    check(kill_u in setup and summon_u in setup, "world/setup 两座祭坛命中箱均先清后召")
    # 坐标避让：12 碑 cx/cz 与阵营石台；旧 camp 范围
    stele_cells = [(1856 + slot["x"], 2080 + slot["z"]) for slot in GAME["stele"]["ring"]]
    altars = [(1869, 2103), (1869, 2097), (1869.0, 2103.0), (1869.0, 2097.0)]
    check(all(min(max(abs(ax - sx), abs(az - sz)) for sx, sz in stele_cells) >= 2 for ax, az in altars[:2]),
          "两座祭坛坐标与 12 碑格点 Chebyshev 距离 ≥2（不重叠）")
    check(all(1856 <= x <= 1882 and 2080 <= z <= 2106 for x, z in altars[:2]),
          "两座祭坛落在旧 camp 室内范围 x1856..1882 z2080..2106（未用 C2 新营地）")
    check(all((x, z) not in {(1860, 2097), (1863, 2094)} for x, z in altars[:2]),
          "契约祭坛避开选职石台 (1860.5,252,2097.5)/(1863.5,252,2094.5) 格点")
    camp = gen_world.build_camp()

    def camp_block(lx: int, ly: int, lz: int) -> str:
        cell = camp._blocks.get((lx, ly, lz))
        entry = camp._palette[cell] if isinstance(cell, int) else cell
        return entry[0] if isinstance(entry, tuple) else str(entry)

    air_ok = True
    for wx, wz in altars[:2]:
        lx, lz = int(wx) - 1856, int(wz) - 2080
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                for dy in (1, 2, 3):  # 世界 y=252..254（interaction 脚点 y=252 起 2.8 高）
                    if camp_block(lx + dx, dy, lz + dz) != "minecraft:air":
                        air_ok = False
    check(air_ok, "旧 camp 模板两座祭坛 3×3×3 范围均为空气（离线碰撞初核）")
    adv_c = json.loads(FILES.get("data/abyss/advancements/contract_open.json", "{}") or "{}")
    crit_c = adv_c.get("criteria", {}).get("c", {})
    check(crit_c.get("trigger") == "minecraft:player_interacted_with_entity"
          and crit_c.get("conditions", {}).get("entity", {}).get("type") == "minecraft:interaction"
          and 'Tags:["ab_contract_int"]' in crit_c.get("conditions", {}).get("entity", {}).get("nbt", "")
          and adv_c.get("rewards", {}).get("function") == "abyss:contract/show",
          "abyss:contract_open advancement：右键 interaction tag=ab_contract_int → contract/show")
    check("advancements/unlock_open.json" in "\n".join(FILES.keys())
          and "advancements/contract_open.json" in "\n".join(FILES.keys()),
          "两个新 advancement 数据文件存在")

    cshow = fl("contract/show")
    cshow_txt = "\n".join(cshow)
    check(cshow[0] == "advancement revoke @s only abyss:contract_open",
          "contract/show 首行 revoke abyss:contract_open（可重复触发）")
    check("execute unless score @s ab_ct_offer1 matches 1..10 unless score @s ab_ct_offer2 matches 1..10 "
          "unless score @s ab_ct_offer3 matches 1..10 run function abyss:contract/offer_roll" in cshow,
          "contract/show 三候选全空时自足生成候选（offer_roll）")
    check("当前契约：" in cshow_txt and '"text":"无"' in cshow_txt,
          "contract/show 显示当前契约（无/1..10）")
    for cid in range(1, 11):
        c = contracts[cid]
        check(f"execute if score @s ab_contract matches {cid} run tellraw @s" in cshow_txt
              and c["name"] in cshow_txt and c["rule"] in cshow_txt,
              f"contract/show 当前契约行 {cid} {c['name']} 含名称与规则")
    for t in (1, 2, 3):
        check(f"/trigger ab_contract_pick set {t}" in cshow_txt
              and f"[选 {t}]" in cshow_txt
              and sum(1 for ln in cshow if f"if score @s ab_ct_offer{t} matches" in ln and "tellraw" in ln) >= 10,
              f"contract/show 候选 {t} 行含 [选 {t}] click → /trigger ab_contract_pick set {t}")
    check('"text":"空"' in cshow_txt, "contract/show 候选空槽显示「空」")
    for cid in range(1, 11):
        check(f"/trigger ab_contract_pick set {cid + 3}" in cshow_txt
              and any(f"if score @s ab_ct_offer{t} matches {cid}" in ln for ln in cshow for t in (1, 2, 3)),
              f"contract/show 含契约 {cid} 候选/直选 click set {cid + 3}")
    check(all(f"if score @s ab_ct_offer1 matches {cid} unless entity @s[tag=ab_unlock_7]" in cshow_txt
              for cid in range(6, 11)),
          "contract/show 契约 6–10 未解锁（无 tag ab_unlock_7）显示未解锁且无 click")
    check("未解锁（需觉醒日晷 N7）" in cshow_txt, "contract/show 6–10 未解锁说明文案")
    check(all(f"if score @s ab_ct_offer1 matches {cid} if entity @s[tag=ab_unlock_7]" in cshow_txt
              for cid in range(6, 11)),
          "contract/show 契约 6–10 在 tag=ab_unlock_7 时可选")

    roll = fl("contract/offer_roll")
    roll_txt = "\n".join(roll)
    check("scoreboard players set #t1 ab_tmp 5" in roll
          and "execute if entity @s[tag=ab_unlock_7] run scoreboard players set #t1 ab_tmp 10" in roll,
          "offer_roll 池上限：默认 5，tag=ab_unlock_7 时 10")
    check("scoreboard players set #t2 ab_tmp 20261229" in roll
          and "execute if score #daily ab_day matches 20000101..29991231 run scoreboard players operation #t2 ab_tmp = #daily ab_day" in roll,
          "offer_roll 日期源：#daily ab_day 优先，未注入回退 20261229")
    check("scoreboard players operation #t3 ab_tmp %= #t1 ab_tmp" in roll
          and roll_txt.count("scoreboard players add #t2 ab_tmp ") == 3
          and roll_txt.count("if score #t2 ab_tmp > #t1 ab_tmp run scoreboard players operation #t2 ab_tmp -= #t1 ab_tmp") == 2,
          "offer_roll 模运算 + 三槽 +1/+2/+3 回绕")
    check(all(f"scoreboard players operation @s ab_ct_offer{t} = #t2 ab_tmp" in roll for t in (1, 2, 3)),
          "offer_roll 写入 @s ab_ct_offer1..3 三个不重复槽")
    check(mod.contract_offer_ids(20261229, 5) == (5, 1, 2)
          and mod.contract_offer_ids(20261229, 10) == (10, 1, 2),
          "offer 公式样例：回退日 20261229 → cap5=(5,1,2) / cap10=(10,1,2)")
    check(mod.contract_offer_ids(20270107, 5) == (3, 4, 5)
          and mod.contract_offer_ids(20270107, 10) == (8, 9, 10),
          "offer 公式样例：e2e 固定日 20270107 → cap5=(3,4,5) / cap10=(8,9,10)")
    check(mod.contract_offer_ids(0, 5) == mod.contract_offer_ids(20261229, 5)
          and mod.contract_offer_ids(123, 10) == mod.contract_offer_ids(20261229, 10),
          "offer 公式：非法日期回退 20261229")

    pick = fl("contract/pick")
    pick_txt = "\n".join(pick)
    check("execute if score @s ab_contract_pick matches 0 run scoreboard players set @s ab_contract 0" in pick
          and "execute if score @s ab_contract_pick matches 0 run function abyss:contract/show" in pick,
          "contract/pick 0：清 @s ab_contract=0 + 回执 + contract/show 刷新")
    check("已清除当前契约。" in pick_txt, "contract/pick 0 回执文案")
    for t in (1, 2, 3):
        check(f"execute if score @s ab_contract_pick matches {t} unless score @s ab_ct_offer{t} matches 1..10 run tellraw" in pick_txt
              and f"候选 {t} 为空" in pick_txt,
              f"contract/pick {t}：空候选拒绝并提示")
        ok = True
        for cid in range(1, 11):
            want = (f"execute if score @s ab_contract_pick matches {t} if score @s ab_ct_offer{t} matches {cid}"
                    + (f" if entity @s[tag=ab_unlock_7]" if cid > 5 else ""))
            if f"{want} run scoreboard players set @s ab_contract {cid}" not in pick \
                    or f"{want} run function abyss:contract/chosen" not in pick:
                ok = False
        check(ok, f"contract/pick 候选 {t}：1..5 直接写 @s ab_contract；6..10 需 tag=ab_unlock_7")
        check(all(f"execute if score @s ab_contract_pick matches {t} if score @s ab_ct_offer{t} matches {cid} "
                  f"unless entity @s[tag=ab_unlock_7] run tellraw" in pick_txt for cid in range(6, 11)),
              f"contract/pick 候选 {t}：6–10 未解锁被拒并提示")
    ok_direct = True
    for cid in range(1, 11):
        val = cid + 3
        gate = " if entity @s[tag=ab_unlock_7]" if cid > 5 else ""
        if f"execute if score @s ab_contract_pick matches {val}{gate} run scoreboard players set @s ab_contract {cid}" not in pick:
            ok_direct = False
        if f"execute if score @s ab_contract_pick matches {val}{gate} run function abyss:contract/chosen" not in pick:
            ok_direct = False
    check(ok_direct, "contract/pick 降级直选 4..13 → 契约 1..10（6–10 带 tag=ab_unlock_7 门）")
    check(all(f"execute if score @s ab_contract_pick matches {cid + 3} unless entity @s[tag=ab_unlock_7] run tellraw" in pick_txt
              for cid in range(6, 11)),
          "contract/pick 直选 6–10 未解锁被拒并提示")
    check("未解锁：需觉醒日晷 N7。" in pick_txt, "contract/pick 契约 6–10 未解锁文案含「需觉醒日晷 N7」")
    check(all(contracts[cid]["name"] in pick_txt for cid in range(6, 11)),
          "contract/pick 拒绝提示点出契约名（6–10）")
    check("ab_ct_offer1" in pick_txt and "ab_ct_offer2" in pick_txt and "ab_ct_offer3" in pick_txt,
          "contract/pick 校验并读取 @s ab_ct_offer1..3")

    chosen = fl("contract/chosen")
    check(all(f"execute if score @s ab_contract matches {cid} run tellraw @s" in "\n".join(chosen)
              for cid in range(1, 11)), "contract/chosen 为 1..10 各生成落盘回执")
    check(all(contracts[cid]["name"] in "\n".join(chosen) and contracts[cid]["rule"] in "\n".join(chosen)
              for cid in range(1, 11)), "contract/chosen 回执含契约名与规则（读数据）")
    check("function abyss:contract/show" in chosen and "playsound" in "\n".join(chosen),
          "contract/chosen 音效 + 刷新 contract/show")
    check("data/abyss/functions/contract/apply.mcfunction" in FILES, "contract/apply 已并入（C3-2 实现）")

    # ---------------- 8. N7 交接 / N8 降级 / 边界 ---------------- #
    check(any(k.startswith("data/abyss/functions/daily/") for k in FILES),
          "daily/* 已并入（C4 W3 每日深渊）")
    check(any(k.startswith("data/abyss/functions/codex/") for k in FILES),
          "codex/* 已并入（C4 W1 图鉴）")
    check(any(k.startswith("data/abyss/functions/affix/") for k in FILES),
          "affix/* 已并入（C3-2 词缀）")
    check("ab_unlock_5" not in fn("stele/read_request") and "ab_stele_read" not in fn("stele/read_request"),
          "N5 门槛只读 ab_stele_read；stele/read 的 +1 归 W1")
    check("ab_unlock_7" in cshow_txt and "ab_unlock_7" in pick_txt and "ab_unlock_7" in roll_txt,
          "N7 tag=ab_unlock_7 同时控契约 6–10 的显示/选择/候选池")
    check("bgm" not in "\n".join(fl("unlock/apply")) and "playsound bounty_abyss:bgm" not in fn("unlock/buy_do"),
          "N8 不造 BGM/隐藏曲目播放（待 C5 降级）")
    check("ab_skill" in mod.TRIGGERS and "ab_shot" in mod.PLAYER_CRITERIA,
          "C3-3 游侠对象已并入（ab_skill / ab_shot）")

    # ---------------- 9. lint 分类 / 专名 / 全量语料 ---------------- #
    check(lint_corpus.classify_game_path("unlock.nodes[0].name") == "ui"
          and lint_corpus.classify_game_path("unlock.nodes[0].effect_text") == "ui",
          "lint 分类：unlock.nodes[*].(name|effect_text) → ui")
    bad_ui = [n["name"] for n in nodes if not lint_corpus.lint_text("ui", n["name"])["ok"]]
    bad_ui += [n["effect_text"] for n in nodes if not lint_corpus.lint_text("ui", n["effect_text"])["ok"]]
    check(not bad_ui, f"8 节点名称/效果文案全部过 ui 档 lint（违规 {bad_ui[:2]}）")
    check(len(lint_corpus.PROPER_NOUNS) == 76 and len(set(lint_corpus.PROPER_NOUNS)) == 76,
          "PROPER_NOUNS 76 项（74 + C4 W1 垂直聚落 + C3-3 觉醒·第二枚箭袋）且无重复")
    for c in GAME["contracts"]:
        check(lint_corpus.lint_text("ui", c["rule"])["ok"], f"契约 {c['id']} {c['name']} 规则过 ui 档 lint")
    rep = lint_corpus.lint_corpus(PROJECT, pack_root=PROJECT / "pack")
    cnt = rep["counts"]
    check(rep["ok"] and cnt["violations"] == 0 and cnt["unclassified"] == 0,
          f"lint_corpus 全量（含 pack）0 违规 0 未分类（problems={cnt['problems']}）")
    check(cnt["texts"] == 1474 and cnt["ui"] == 361 and cnt["narrative"] == 1026 and cnt["stele"] == 87,
          f"lint 语料计数：texts=1474 (stele=87 narrative=1026 ui=361)（实际 {cnt['texts']}）")
    check(cnt["pack_files"] == 1453 and cnt["pack_components"] == 2305 and cnt["pack_occurrences"] == 8253,
          f"lint pack 计数：files=1453 components=2305 occurrences=8253（实际 {cnt['pack_files']}/{cnt['pack_components']}/{cnt['pack_occurrences']}）")
    pack_text = "\n".join(v for k, v in FILES.items() if k.endswith(".mcfunction"))
    check(all(f"ab_unlock_{i}" in pack_text for i in range(1, 9)), "生成包含 8 个永久 tag 判定")
    check(all(n["name"] in pack_text and n["effect_text"] in pack_text for n in nodes),
          "生成包展示 8 节点名称与效果文案（读 game.json.unlock）")
    check(all(contracts[cid]["name"] in pack_text and contracts[cid]["rule"] in pack_text for cid in range(1, 11)),
          "生成包展示契约 1..10 名称与规则（读 game.json.contracts）")

    print()
    print(f"RESULT: {PASSED} PASS, {len(FAILS)} FAIL")
    for f in FAILS:
        print("  FAIL:", f)
    return 0 if not FAILS else 1


if __name__ == "__main__":
    raise SystemExit(main())
