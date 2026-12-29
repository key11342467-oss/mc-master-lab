#!/usr/bin/env python3
"""C4 W4 离线断言：侧栏 HUD 14 行 + C4 公共注册（只测 HUD / 注册，不含 codex/unlock/daily 逻辑）。
W3 更新（2026-12-29）：ab_daily 已接线 daily/show(1)/daily/start(2)，本文件同步放宽该 trigger 的 dispatch 断言；
其余 3 个 C4 trigger（codex/unlock/contract_pick）仍待 W1/W2。

Run:  python projects/bounty-abyss/tests/test_c4_systems.py
"""
from __future__ import annotations

import importlib.util
import re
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
    files = mod.build_pack(game)
    fn = lambda name: files.get(f"data/abyss/functions/{name}.mcfunction", "")
    keys = sorted(k for k in files if k.startswith("data/abyss/functions/hud/")
                  and "/hud/guide/" not in k and k.endswith(".mcfunction"))
    check(len(keys) == 15, f"hud/* = 15 functions (14 rows + sidebar_update; got {len(keys)})")
    check(all('"' not in fn(f"hud/{n}") for n in
              ("stage", "hp", "gold", "marks", "runmarks", "deck", "relics", "stele",
               "contract", "daily", "codex", "kills", "verb", "confirm", "sidebar_update")),
          "hud/* 不含引号（1.20.1 假名裸名）")

    hud_fns = ["stage", "hp", "gold", "marks", "runmarks", "deck", "relics", "stele",
               "contract", "daily", "codex", "kills", "verb", "confirm"]
    upd = fn("hud/sidebar_update").splitlines()
    check([ln.split("abyss:")[1] for ln in upd if ln.startswith("function abyss:hud/")] ==
          [f"hud/{n}" for n in hud_fns],
          "sidebar_update 调用序 15 函数：stage..codex -> kills -> verb -> confirm")
    check("function abyss:hud/sidebar_update" in fn("run/tick_hud")
          and "function abyss:hud/sidebar_update" in fn("run/start"),
          "sidebar_update wired in run/tick_hud and run/start")
    check("scoreboard players set #hud2 ab_tmp 0" in upd
          and sum(1 for ln in upd if "scoreboard players add #hud ab_tmp 1" in ln) == 20,
          "sidebar_update: #hud2 清零 + #run ab_relic1..20 累加 20 行")

    counts = {"stage": 9, "hp": 81, "gold": 201, "marks": 101, "runmarks": 101, "deck": 26,
              "relics": 21, "stele": 13, "contract": 11, "daily": 17, "codex": 61,
              "kills": 101, "verb": 6, "confirm": 3}
    scores = {"stage": 15, "hp": 14, "gold": 13, "marks": 12, "runmarks": 11, "deck": 10,
              "relics": 9, "stele": 8, "contract": 7, "daily": 6, "codex": 5,
              "kills": 4, "verb": 3, "confirm": 2}
    all_names = []
    bad = []
    for name in hud_fns:
        rows = [ln for ln in fn(f"hud/{name}").splitlines() if "scoreboard players set" in ln and "ab_hud" in ln]
        names = [m.group(1) for ln in rows for m in [re.search(r"scoreboard players set (\S+) ab_hud (\d+)$", ln)] if m]
        scs = {m.group(2) for ln in rows for m in [re.search(r"scoreboard players set (\S+) ab_hud (\d+)$", ln)] if m}
        if len(rows) != counts[name] or scs != {str(scores[name])} or len(names) != len(rows):
            bad.append(f"{name}: rows={len(rows)} scores={sorted(scs)}")
        all_names += names
    check(not bad, f"14 行假名数/分值逐行匹配 §5.2 ({bad[:3]})")
    check(len(all_names) == 752 and len(set(all_names)) == 752
          and all(n and " " not in n and "\t" not in n and '"' not in n and "\\" not in n for n in all_names),
          f"假名实测总数 752 且全部裸名无空格/引号/反斜杠 (got {len(all_names)}, unique {len(set(all_names))})")

    samples = {
        "runmarks": ["§d本局§f+0", "§d本局§f+100+"],
        "deck": ["§e秘卷§f0", "§e秘卷§f25+"],
        "relics": ["§9遗物§f0/20", "§9遗物§f20/20"],
        "stele": ["§5碑词§f0§7/12", "§5碑词§f12§7/12"],
        "contract": ["§6契约§f无", "§6契约§f贪利"],
        "daily": ["§b每日§f未开启", "§b每日§f轻盈·迟滞"],
        "codex": ["§8图鉴§f0/60", "§8图鉴§f60/60"],
    }
    miss = [f"{k}:{w}" for k, ws in samples.items() for w in ws
            if f"scoreboard players set {w} ab_hud " not in fn(f"hud/{k}")]
    check(not miss, f"0 / 满值样例齐全 ({miss[:3]})")
    check("印记" not in fn("hud/runmarks"), "本局行不出现「印记」二字（bot 正则安全）")

    names = mod.hud_contract_names(game)
    check([names[i] for i in range(1, 11)] ==
          ["薄暮", "丰饶", "贫困", "猎杀", "复苏", "重赏", "轻装", "增援", "偷闲", "贪利"],
          "契约 2 字名表（PR-0 §4.1 冻结）")
    saved_contract = dict(mod.CONTRACT_NAMES)
    try:
        mod.CONTRACT_NAMES.clear()
        g2 = {**game, "contracts": [{"id": 1, "name": ""}, {"id": 2, "name": "测试"}]}
        n2 = mod.hud_contract_names(g2)
        check(n2[1] == "契约1" and n2[2] == "测试" and n2[3] == "契约3",
              "契约名缺失回退 契约{c}；C3 contracts 数据优先")
    finally:
        mod.CONTRACT_NAMES.clear()
        mod.CONTRACT_NAMES.update(saved_contract)
    boons, burdens = mod.hud_daily_names(game)
    check([boons[i] for i in range(1, 5)] == ["金穗", "丰碑", "轻盈", "先手"]
          and [burdens[i] for i in range(1, 5)] == ["枯水", "荒芜", "孤勇", "迟滞"],
          "每日 4×4 利/弊 2 字名表")
    db = fn("hud/daily")
    check(all(f"§b每日§f{boons[p]}·{burdens[n]} ab_hud 6" in db for p in range(1, 5) for n in range(1, 5))
          and sum(1 for ln in db.splitlines()
                  if ln.startswith("execute if score #run ab_daily_on matches 1 ")) == 16
          and "execute unless score #run ab_daily_on matches 1 run scoreboard players set §b每日§f未开启 ab_hud 6" in db,
          "每日行 4×4=16 组合假名 + 未开启 1 行")

    # ---- C4 公共注册（§6.1 / §6.3） ----
    check(mod.C4_RUN_OBJECTIVES == ["ab_daily_on", "ab_daily_win", "ab_daily_c", "ab_daily_p",
                                    "ab_daily_n", "ab_free_reroll", "ab_revive_used"],
          "C4 7 个 run 状态名冻结")
    check(mod.C4_PERSISTENT_OBJECTIVES == [
        "ab_codex_count", "ab_codex_e", "ab_codex_z", "ab_codex_b", "ab_codex_r", "ab_codex_v",
        "ab_stele_read", "ab_unlock_mask",
        "ab_daily_best", "ab_daily_bestd", "ab_daily_today", "ab_daily_day", "ab_daily_clear"],
        "C4 13 个玩家持久字段名冻结（含 ab_codex_z / ab_unlock_mask / ab_daily_bestd）")
    check(mod.C4_DAILY_GLOBAL_OBJECTIVES == ["ab_day", "ab_daily_pending"],
          "#daily 全局 objective：ab_day / ab_daily_pending")
    check(mod.C4_TRIGGERS == ["ab_codex", "ab_unlock", "ab_daily", "ab_contract_pick"]
          and len(mod.TRIGGERS) == 23 and "ab_skill" in mod.TRIGGERS
          and "ab_class" not in mod.TRIGGERS,
          "TRIGGERS 23（18 + 4 C4 + C3-3 ab_skill；ab_class 不是 trigger）")
    check(all(t in mod.STATE_OBJECTIVES for t in mod.C4_RUN_OBJECTIVES)
          and not (set(mod.C4_PERSISTENT_OBJECTIVES) & set(mod.STATE_OBJECTIVES))
          and "ab_contract" in mod.STATE_OBJECTIVES,
          "7 run 状态 + 临时 C3 接口 ab_contract 入 STATE_OBJECTIVES；13 持久字段不入")

    spec_names = {n for n, _ in mod.objective_specs(game)}
    c4_names = (set(mod.C4_RUN_OBJECTIVES) | set(mod.C4_PERSISTENT_OBJECTIVES)
                | set(mod.C4_DAILY_GLOBAL_OBJECTIVES) | set(mod.C4_TRIGGERS))
    relic_extra = {f"ab_relic{i}" for i in range(9, 21)}
    check(c4_names <= spec_names and relic_extra <= spec_names and {"ab_contract", "ab_relic1", "ab_relic20"} <= spec_names,
          "objective_specs 注册 C4 26 名 + ab_relic9..20 + ab_contract")
    check(all(re.fullmatch(r"[a-z0-9_]{1,16}", n) for n in spec_names),
          f"全部 objective 名 [a-z0-9_]{{1,16}} ({len(spec_names)} 个)")
    old_candidates = {
        "ab_marks", "ab_gold", "ab_vita", "ab_class", "ab_deaths", "ab_bought1", "ab_owned",
        "ab_stele", "ab_head", "ab_last_stele", "ab_waltar", "ab_soothe", "ab_altar", "ab_word",
        "ab_read", "ab_verb",
    }
    check(c4_names.isdisjoint(old_candidates)
          and not (set(mod.C4_PERSISTENT_OBJECTIVES) & {"ab_stele", "ab_waltar", "ab_marks"}),
          "C4 新名与既有 ab_* 档案/触发器不相交")

    load = fn("load")
    check(all(f"scoreboard objectives add {n} dummy" in load for n in
              (set(mod.C4_PERSISTENT_OBJECTIVES) | set(mod.C4_DAILY_GLOBAL_OBJECTIVES)))
          and "scoreboard objectives add ab_contract dummy" in load
          and all(f"scoreboard objectives add {t} trigger" in load for t in mod.C4_TRIGGERS),
          "load 注册 13 持久 dummy + 2 #daily dummy + ab_contract + 4 trigger")
    check("scoreboard players add #daily ab_day 0" in load
          and "scoreboard players add #daily ab_daily_pending 0" in load
          and not re.search(r"scoreboard players set #daily ab_day", load),
          "load 只 `add #daily ab_day 0`，不写默认日期")
    check(all(f"scoreboard players add #run {o} 0" in load for o in mod.C4_RUN_OBJECTIVES),
          "load add 0 初始化 7 个 run 状态")

    ptick_lines = fn("player/tick").splitlines()
    want_p = [f"execute unless score @s {o} matches 0.. run scoreboard players add @s {o} 0"
              for o in mod.C4_PERSISTENT_OBJECTIVES]
    check(all(ptick_lines.count(ln) == 1 for ln in want_p) and len(want_p) == 13,
          "player/tick 追加 13 行持久字段缺省补 0（§6.3 的 12 行为补列前旧数）")
    check(set(mod.C3_INTERFACE_PERSISTENT_OBJECTIVES) == {"ab_ct_offer1", "ab_ct_offer2", "ab_ct_offer3"}
          and set(mod.C3_INTERFACE_PERSISTENT_OBJECTIVES) <= spec_names
          and not (set(mod.C3_INTERFACE_PERSISTENT_OBJECTIVES) & set(mod.STATE_OBJECTIVES))
          and all(f"execute unless score @s {o} matches 0.. run scoreboard players add @s {o} 0" in ptick_lines
                  for o in mod.C3_INTERFACE_PERSISTENT_OBJECTIVES),
          "C4 W2：C3 候选槽 ab_ct_offer1..3 注册 dummy + player/tick 补 0，不入 STATE_OBJECTIVES")

    reset = fn("run/reset_scores")
    check(all(f"scoreboard players set #run {o} 0" in reset
              for o in mod.C4_RUN_OBJECTIVES + ["ab_contract"])
          and all(p not in reset for p in mod.C4_PERSISTENT_OBJECTIVES)
          and all(p not in fn("run/cleanup") for p in mod.C4_PERSISTENT_OBJECTIVES),
          "reset_scores 清 7 run 状态 + #run ab_contract；持久 13 字段不被 reset_scores/cleanup 触碰")

    trig = fn("player/triggers")
    check(all((f"scoreboard players set @s {t} 0" if t != "ab_contract_pick"
               else "scoreboard players set @s ab_contract_pick -1") in trig
              and f"scoreboard players enable @s {t}" in trig for t in mod.C4_TRIGGERS),
          "player/triggers 复位并 enable 4 个 C4 trigger（ab_contract_pick 复位 -1；0=清除合法值）")
    check(all(f"execute if score @s ab_codex matches {n} run function abyss:codex/page/{n}" in trig
              for n in range(1, 10))
          and "execute if score @s ab_daily matches 1 run function abyss:daily/show" in trig
          and "execute if score @s ab_daily matches 2 run function abyss:daily/start" in trig
          and "execute if score @s ab_unlock matches 1..8 run function abyss:unlock/buy" in trig
          and "execute if score @s ab_unlock matches 9 run function abyss:unlock/show" in trig
          and "execute if score @s ab_contract_pick matches 0..13 run function abyss:contract/pick" in trig,
          "player/triggers 四件套已全部接线：ab_codex 1..9→codex/page/N；ab_daily 1/2→daily/show|start；ab_unlock 1..8→unlock/buy、9→unlock/show；ab_contract_pick 0..13→contract/pick")

    print(f"RESULT: {'PASS' if not FAILS else f'FAIL ({len(FAILS)})'}")
    return 0 if not FAILS else 1


if __name__ == "__main__":
    raise SystemExit(main())
