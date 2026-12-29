#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""C4 W1 离线验收：图鉴 60 条 / 9 页 / 首见钩子 / ab_codex 触发 / 书架入口 / ab_stele_read。

覆盖：
  1. game.json.codex：cap 60、五类 21/9/20/3/7、60 条字段/desc≤24/glyph 1 码点、
     来源块对齐（bestiary/relics/bosses/events）、elite 恰 6、zone 9 条 ↔ C1 九区/C2 zones、
     9 页分布 8/8/8/6/8/8/4/3/7 覆盖 60、首见印记 92（N5 满开 152）
  2. validate_codex 正向 + 20 项负向（copy.deepcopy 变异必须抛 ConfigError）
  3. 60 个 codex/entry/*（标签/计数/分类/首见印记/N5 +1/名称/tellraw/无内层守卫）
  4. 12 个 codex/room/*（主阶段 9 + route_fight/route_elite/rift，与刷怪表同源；a{act}s3 含 boss）
  5. 9 个 codex/page/*（页头 6 计数、已解锁/未解锁各 1 行、页脚按钮、≤10 行/页、JSON 可解析）
  6. codex/show（首行 revoke）+ advancement codex_open + world/setup 书架 interaction (1862,252,2103)
  7. ab_codex trigger 1..9 → codex/page/N（任意位置、0/其余忽略）
  8. 首见钩子：run/cleared_main 首行 9 行、route/cleared（早于 route/complete）、rift/cleared 末尾、
     finish/victory 3 boss 兜底、relic/obtain/1..20 首行、event/show 7 条首行；模拟器验证幂等与 92/152
  9. ab_stele_read 旁挂：stele/read/1..12 各 +1（ab_sread_K tag 幂等；不改 read 语义；不动碑基）
 10. HUD/hud/codex 读 @s ab_codex_count（0/60..60/60）；持久字段不被 reset/cleanup 触碰

运行：python tests/test_w1_codex.py
"""
from __future__ import annotations

import copy
import importlib.util
import json
import re
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("abyss_build_w1", PROJECT / "tools" / "build.py")
mod = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(mod)
import stele_ingame  # noqa: E402  (sys.path 由 build.py 注入)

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


GAME = mod.load_game()
FILES = mod.build_pack(GAME)
ENTRIES = GAME["codex"]["entries"]
BY_CAT = {c: [e for e in ENTRIES if e["cat"] == c] for c in mod.CODEX_CATEGORIES}
BY_KEY = {(e["cat"], e["key"]): e for e in ENTRIES}
EVENT_BY_KEY = {ev["key"]: ev for ev in GAME["events"]}


def fn(name: str) -> str:
    return FILES.get(f"data/abyss/functions/{name}.mcfunction", "")


def lines_of(name: str) -> list[str]:
    return fn(name).splitlines()


def payloads(text: str) -> list:
    """Parse every `tellraw @s <json>` payload in a function body (any line prefix)."""
    out = []
    for ln in text.splitlines():
        if "tellraw @s " in ln:
            out.append(json.loads(ln.split("tellraw @s ", 1)[1]))
    return out


def expect_error(label: str, mutate) -> None:
    g = copy.deepcopy(GAME)
    mutate(g)
    try:
        mod.validate_codex(g)
    except mod.ConfigError:
        check(True, label)
        return
    except Exception as exc:  # noqa: BLE001
        check(False, f"{label}（抛了非 ConfigError: {type(exc).__name__}: {exc}）")
        return
    check(False, f"{label}（未抛错）")


# ===================================================================== 1. 数据
def section_data() -> None:
    codex = GAME.get("codex", {})
    check(isinstance(codex, dict) and codex.get("cap") == 60, "codex 顶层块存在且 cap == 60")
    check(codex.get("category_order") == ["enemy", "zone", "relic", "boss", "event"],
          "category_order = enemy/zone/relic/boss/event")
    check(isinstance(codex.get("page_groups"), list) and len(codex["page_groups"]) == 4
          and [g.get("cats") for g in codex["page_groups"]]
          == [["enemy", "zone"], ["relic"], ["boss"], ["event"]],
          "page_groups 4 组：敌+区 / 遗物 / 首领 / 事件")
    check(len(ENTRIES) == 60, f"entries 恰 60 条（实际 {len(ENTRIES)}）")
    check([len(BY_CAT[c]) for c in ("enemy", "zone", "relic", "boss", "event")] == [21, 9, 20, 3, 7],
          "五类 21/9/20/3/7")
    keys = [e["key"] for e in ENTRIES]
    check(len(set(keys)) == 60, "60 个 key 不重复")
    check(all(re.fullmatch(r"[a-z0-9_]+", k) for k in keys), "key 均为小写蛇形")
    check(all(all(f in e for f in ("key", "cat", "desc", "source", "glyph", "r")) for e in ENTRIES),
          "每条含 key/cat/desc/source/glyph/r（敌另有 kind）")
    check(all(isinstance(e["desc"], str) and 0 < len(e["desc"]) <= 24 for e in ENTRIES),
          f"desc 全部 1..24 字（最长 {max(len(e['desc']) for e in ENTRIES)}）")
    check(max(len(e["desc"]) for e in ENTRIES) <= 24, "desc 最长 ≤24 字")
    check(all(isinstance(e["glyph"], str) and len(e["glyph"]) == 1 for e in ENTRIES),
          "glyph 全为 1 码点字符")
    check(all(isinstance(e["r"], int) and not isinstance(e["r"], bool) and 0 <= e["r"] <= 255
              for e in ENTRIES), "r 颜色码为 0..255 整数")
    check(all(isinstance(e["source"], str) and e["source"] for e in ENTRIES), "source 全部非空")

    # 来源块
    enemy_keys = {e["key"] for e in BY_CAT["enemy"]}
    check(enemy_keys == set(GAME["bestiary"]), "敌 21 条 key 与 bestiary 全量一致（21 全保留）")
    elites = [e for e in BY_CAT["enemy"] if e["kind"] == "elite"]
    normals = [e for e in BY_CAT["enemy"] if e["kind"] == "normal"]
    expected_elite = {"z_elite1", "ws_elite2", "rav_elite3", "z_elite1b", "ws_elite2b", "rav_elite3b"}
    check(len(elites) == 6 and {e["key"] for e in elites} == expected_elite,
          "elite 恰 6：z_elite1/ws_elite2/rav_elite3/z_elite1b/ws_elite2b/rav_elite3b")
    check(len(normals) == 15 and {e["key"] for e in normals} == set(GAME["bestiary"]) - expected_elite,
          "normal 恰 15 = bestiary 其余")
    check(all(e["kind"] == ("elite" if GAME["bestiary"][e["key"]].get("elite") else "normal")
              for e in BY_CAT["enemy"]), "kind 与 bestiary[*].elite 标记逐条一致")
    check(all(e["source"] in ("叠墙聚落", "肋穹厅堂", "白地碑林") for e in BY_CAT["enemy"]),
          "敌 source 为三幕主题（叠墙聚落/肋穹厅堂/白地碑林）")
    check([e["key"] for e in BY_CAT["relic"]] == [r["key"] for r in GAME["relics"]],
          "遗物 20 条 key 与 relics 顺序一一对应（1..20）")
    check([e["key"] for e in BY_CAT["boss"]] == [b["key"] for b in GAME["bosses"]],
          "首领 3 条 key = ravager_warlord/blaze_king/abyss_lord")
    event_keys = [e["key"] for e in BY_CAT["event"]]
    check(event_keys == ["blood_spring", "bounty_note", "stone_tablet", "abyss_echo",
                         "well_knot", "untended_lamp", "pool_boat"],
          "事件 7 条 = 现有 4(blood_spring/bounty_note/stone_tablet/abyss_echo) + C3 新 3(well_knot/untended_lamp/pool_boat)")
    check(all(k in EVENT_BY_KEY for k in event_keys), "事件 7 条 key 全部存在于 events 实际数据")
    check(not any(EVENT_BY_KEY[k].get("chain_only") for k in event_keys),
          "事件 7 条不含 chain_only 链尾（well_echo/ring_name/stele_back 不进图鉴）")

    # zone 9 条 ↔ C1 九区 / C2 zones 主题
    want_zone_keys = [f"zone_a{a}s{s}" for a in (1, 2, 3) for s in (1, 2, 3)]
    check([e["key"] for e in BY_CAT["zone"]] == want_zone_keys,
          "区 9 条 key = zone_a1s1..zone_a3s3")
    zone_expect = {
        "zone_a1s1": ("叠墙聚落", "垂直聚落", "vertical", "combat_a", "A"),
        "zone_a1s2": ("叠墙聚落", "分叉走廊", "fork", "combat_b", "B"),
        "zone_a1s3": ("叠墙聚落", "叠墙井院", "well", "boss", "C"),
        "zone_a2s1": ("肋穹厅堂", "高耸厅堂", "hall", "combat_a", "A"),
        "zone_a2s2": ("肋穹厅堂", "圆形密室", "circle", "combat_b", "B"),
        "zone_a2s3": ("肋穹厅堂", "碗状空间", "bowl", "boss", "C"),
        "zone_a3s1": ("白地碑林", "龟裂白地", "whitefield", "combat_a", "A"),
        "zone_a3s2": ("白地碑林", "扭曲树林", "forest", "combat_b", "B"),
        "zone_a3s3": ("白地碑林", "停滞水域", "water", "boss", "C"),
    }
    for zkey, (theme, zname, c2key, room, bucket) in zone_expect.items():
        e = BY_KEY[("zone", zkey)]
        act = int(zkey[6])
        check(e["source"] == theme, f"{zkey} source = C2 主题 {theme}")
        check(mod.codex_zone_name(zkey) == zname, f"{zkey} 显示名 = C1 区名 {zname}")
        check(mod.gen_world.ZONE_ZONE_INFO[act][bucket][0] == c2key
              and mod.gen_world.ZONE_ZONE_INFO[act][bucket][1] == zname,
              f"{zkey} 对应 C2 区桶 {bucket}={c2key}/{zname}")
        check(GAME["world"]["zones"]["acts"][str(act)]["rooms"][room]["zone_key"] == c2key
              and GAME["world"]["zones"]["acts"][str(act)]["rooms"][room]["theme_key"]
              == mod.gen_world.ZONE_ACT_KEYS[act],
              f"{zkey} 与 C2 world.zones act{act}/{room} zone_key/theme_key 一致")
        check(mod.codex_zone_info(act, int(zkey[-1])) == (c2key, zname, theme, room),
              f"{zkey} codex_zone_info 映射 = ({c2key}, {zname}, {theme}, {room})")
    check(len({BY_KEY[("zone", k)]["source"] for k in zone_expect}) == 3, "三幕主题各覆盖 3 区")

    # 页分布
    pages = mod.codex_pages(GAME)
    check(len(pages) == 9, f"codex_pages 恰 9 页（实际 {len(pages)}）")
    check([len(p) for p in pages] == [8, 8, 8, 6, 8, 8, 4, 3, 7],
          "页分布 8/8/8/6（敌+区）+ 8/8/4（遗物）+ 3（首领）+ 7（事件）")
    flat = [e["key"] for p in pages for e in p]
    check(len(flat) == 60 and len(set(flat)) == 60 and set(flat) == set(keys),
          "9 页恰好覆盖 60 条各一次")
    check(all(e["cat"] == "enemy" for e in pages[0] + pages[1]),
          "页 1–2 全为敌（8+8）")
    check([e["cat"] for e in pages[2]] == ["enemy"] * 5 + ["zone"] * 3,
          "页 3：5 敌 + 3 区（区条目排在敌+区组末尾）")
    check([e["cat"] for e in pages[3]] == ["zone"] * 6, "页 4：6 区")
    check(all(e["cat"] == "relic" for e in pages[4] + pages[5] + pages[6]),
          "页 5–7 全为遗物（8/8/4）")
    check(all(e["cat"] == "boss" for e in pages[7]) and len(pages[7]) == 3, "页 8：首领 3")
    check(all(e["cat"] == "event" for e in pages[8]) and len(pages[8]) == 7, "页 9：事件 7")
    check(all(len(p) <= 8 for p in pages), "单页 ≤8 条（聊天行 ≤10）")

    # 首见印记 92
    base_sum = sum(mod.codex_entry_base(e) for e in ENTRIES)
    check(base_sum == 92, f"首见印记合计 92（实际 {base_sum}）")
    per_cat = {c: sum(mod.codex_entry_base(e) for e in BY_CAT[c]) for c in mod.CODEX_CATEGORIES}
    check(per_cat == {"enemy": 27, "zone": 9, "relic": 40, "boss": 9, "event": 7},
          f"分类印记：敌+区 36（15×1+6×2+9×1）/ 首领 9 / 遗物 40 / 事件 7 ({per_cat})")
    check(base_sum + len(ENTRIES) == 152, "N5 古碑拓片满开时首见合计 92 + 60 = 152")
    check(sum(mod.codex_entry_base(e) for e in ENTRIES if e["cat"] == "enemy" and e["kind"] == "elite") == 12,
          "6 精英×2 = 12 印记")

    # 正向 validate
    try:
        mod.validate_codex(GAME)
        check(True, "validate_codex(真实 game.json) 通过")
    except Exception as exc:  # noqa: BLE001
        check(False, f"validate_codex(真实 game.json) 通过（异常 {exc}）")
    check(FILES == mod.build_pack(GAME), "build_pack 确定性：两次构建逐字节一致")


# ===================================================================== 1b. 负向校验
def section_negative() -> None:
    expect_error("neg: 缺 codex 块", lambda g: g.pop("codex"))
    expect_error("neg: cap != 60", lambda g: g["codex"].__setitem__("cap", 59))
    expect_error("neg: entries 只有 59 条", lambda g: g["codex"]["entries"].pop())
    expect_error("neg: 重复 key", lambda g: g["codex"]["entries"][1].__setitem__(
        "key", g["codex"]["entries"][0]["key"]))
    expect_error("neg: 类别计数错（relic→event）", lambda g: g["codex"]["entries"][30].__setitem__("cat", "event"))
    expect_error("neg: category_order 顺序错", lambda g: g["codex"].__setitem__(
        "category_order", ["zone", "enemy", "relic", "boss", "event"]))
    expect_error("neg: 敌 key 不在 bestiary", lambda g: g["codex"]["entries"][0].__setitem__("key", "z_nope"))

    def elite_to_normal(g):
        for e in g["codex"]["entries"]:
            if e["key"] == "z_elite1":
                e["kind"] = "normal"
    expect_error("neg: elite 只有 5 条（z_elite1 改 normal）", elite_to_normal)

    def normal_to_elite(g):
        for e in g["codex"]["entries"]:
            if e["key"] == "z_rust":
                e["kind"] = "elite"
    expect_error("neg: elite 有 7 条（z_rust 改 elite）", normal_to_elite)
    expect_error("neg: 缺 enemy.kind", lambda g: g["codex"]["entries"][0].pop("kind"))
    expect_error("neg: 遗物 key 不在 relics", lambda g: g["codex"]["entries"][21].__setitem__("key", "nope_relic"))
    expect_error("neg: 首领 key 不在 bosses", lambda g: next(
        e for e in g["codex"]["entries"] if e["cat"] == "boss").__setitem__("key", "nope_boss"))
    expect_error("neg: 事件 key 不在 events", lambda g: next(
        e for e in g["codex"]["entries"] if e["cat"] == "event").__setitem__("key", "nope_event"))

    def chain_only_event(g):
        for e in g["codex"]["entries"]:
            if e["key"] == "pool_boat":
                e["key"] = "well_echo"
    expect_error("neg: 事件含链尾 well_echo", chain_only_event)
    expect_error("neg: zone key 非九区（zone_a3s4）", lambda g: next(
        e for e in g["codex"]["entries"] if e["key"] == "zone_a3s3").__setitem__("key", "zone_a3s4"))
    expect_error("neg: zone source 非 C2 主题", lambda g: next(
        e for e in g["codex"]["entries"] if e["key"] == "zone_a1s1").__setitem__("source", "白地碑林"))
    expect_error("neg: page_groups 只 3 组", lambda g: g["codex"]["page_groups"].pop())
    expect_error("neg: per_page=9 超 8", lambda g: g["codex"]["page_groups"][0].__setitem__("per_page", 9))
    expect_error("neg: 页数/分布错（遗物 per_page=7）",
                 lambda g: g["codex"]["page_groups"][1].__setitem__("per_page", 7))
    expect_error("neg: page_groups 漏一类（去掉 event）", lambda g: g["codex"]["page_groups"].pop())
    expect_error("neg: desc 超 24 字", lambda g: g["codex"]["entries"][0].__setitem__("desc", "字" * 25))
    expect_error("neg: desc 为空", lambda g: g["codex"]["entries"][0].__setitem__("desc", ""))
    expect_error("neg: glyph 长度 2", lambda g: g["codex"]["entries"][0].__setitem__("glyph", "☠☠"))
    expect_error("neg: r 超 255", lambda g: g["codex"]["entries"][0].__setitem__("r", 300))
    expect_error("neg: 缺 source 字段", lambda g: g["codex"]["entries"][0].pop("source"))

    bad = copy.deepcopy(GAME)
    bad["codex"]["cap"] = 59
    try:
        mod.build_pack(bad)
        check(False, "neg: build_pack 经 validate_config 拦下坏 codex")
    except mod.ConfigError:
        check(True, "neg: build_pack 经 validate_config 拦下坏 codex")


# ===================================================================== 2. 条目函数
def section_entries() -> None:
    check(len([k for k in FILES if "/functions/codex/entry/" in k]) == 60,
          "生成 60 个 codex/entry/* 函数")
    for e in ENTRIES:
        tag = mod.codex_entry_tag(e)
        fname = mod.codex_entry_fn(e)
        body = fn(fname)
        lines = body.splitlines()
        name = mod.codex_entry_name(e, GAME)
        base = mod.codex_entry_base(e)
        obj = mod.CODEX_CAT_OBJECTIVES[e["cat"]]
        check(f"data/abyss/functions/{fname}.mcfunction" in FILES,
              f"{fname}: 函数存在")
        check(f"tag @s add {tag}" in lines, f"{fname}: tag @s add {tag}")
        check("scoreboard players add @s ab_codex_count 1" in lines,
              f"{fname}: ab_codex_count +1")
        check(f"scoreboard players add @s {obj} 1" in lines, f"{fname}: {obj} +1")
        check(f"scoreboard players add @s ab_marks {base}" in lines,
              f"{fname}: 首见 ab_marks +{base}")
        check("execute if entity @s[tag=ab_unlock_5] run scoreboard players add @s ab_marks 1" in lines,
              f"{fname}: N5 古碑拓片 tag 再 +1 ab_marks")
        pays = payloads(body)
        flat_text = "".join(p.get("text", "") for p in pays[0]) if pays and isinstance(pays[0], list) else ""
        check(len(pays) == 1 and name in flat_text and f"首见 +{base}" in flat_text,
              f"{fname}: tellraw 含名称「{name}」与首见 +{base} 印记")
        check(not any(ln.startswith("execute unless entity @s[tag=ab_cx_") for ln in lines),
              f"{fname}: 无内层守卫（调用方 unless entity 守卫）")
    check(all("ab_run_marks" not in fn(mod.codex_entry_fn(e)) for e in ENTRIES),
          "条目函数不写 #run ab_run_marks（首见印记直进 @s ab_marks）")
    check(all("#run" not in fn(mod.codex_entry_fn(e)) for e in ENTRIES),
          "条目函数不触碰 #run 状态")
    check(all(fn(mod.codex_entry_fn(e)).count("ab_unlock_5") == 1 for e in ENTRIES),
          "60 条各 1 行 N5 判定（不多不少）")
    check(sum(mod.codex_entry_base(e) for e in ENTRIES) == 92,
          "60 条函数基础印记合计 = 92")


# ===================================================================== 3. 房间函数
def section_rooms() -> None:
    rooms = sorted(k.split("/functions/")[1][:-11] for k in FILES if "/functions/codex/room/" in k)
    check(rooms == sorted([f"codex/room/a{a}s{s}" for a in (1, 2, 3) for s in (1, 2, 3)]
                          + ["codex/room/route_fight", "codex/room/route_elite", "codex/room/rift"]),
          f"12 个房间函数 = 9 主阶段 + route_fight/route_elite/rift（实际 {len(rooms)}）")

    expected_main = {
        "a1s1": ["z_rust", "sk_rust", "zone_a1s1"],
        "a1s2": ["z_elite1", "h_rust", "sp_rust", "z_elite1b", "z_rust", "sk_rust", "zone_a1s2"],
        "a1s3": ["ravager_warlord", "h_rust", "zone_a1s3"],
        "a2s1": ["b_ember", "sk_stray", "ws_ember", "zone_a2s1"],
        "a2s2": ["ws_elite2", "mag_ember", "vin_ember", "ws_elite2b", "b_ember", "sk_stray", "zone_a2s2"],
        "a2s3": ["blaze_king", "b_ember", "mag_ember", "zone_a2s3"],
        "a3s1": ["pb_abyss", "witch_abyss", "phantom_abyss", "zone_a3s1"],
        "a3s2": ["rav_elite3", "ws_abyss", "h_abyss", "rav_elite3b", "phantom_abyss", "b_abyss", "zone_a3s2"],
        "a3s3": ["abyss_lord", "pb_abyss", "ws_abyss", "zone_a3s3"],
    }
    for room, keys in expected_main.items():
        got = []
        ok_guard = True
        for ln in lines_of(f"codex/room/{room}"):
            if ln.startswith("#"):
                continue
            m = re.fullmatch(r"execute unless entity @s\[tag=(ab_cx_[ezbrv]_.+)\] "
                             r"run function abyss:codex/entry/([ezbrv]_.+)", ln)
            if not m:
                ok_guard = False
                continue
            got.append(m.group(2).split("_", 1)[1])
        check(got == keys, f"codex/room/{room}: 条目与刷怪表同源 {keys}")
        check(ok_guard, f"codex/room/{room}: 每行均为 unless entity @s[tag=...] 守卫调用")
    expected_route_fight = ["z_rust", "sk_rust", "sp_rust", "ws_ember", "b_ember", "sk_stray",
                            "pb_abyss", "phantom_abyss", "b_abyss"]
    expected_route_elite = ["z_elite1", "h_rust", "ws_elite2", "b_ember", "mag_ember",
                            "rav_elite3", "ws_abyss"]
    expected_rift = ["z_rust", "sk_rust", "sp_rust", "ws_ember", "b_ember", "sk_stray",
                     "pb_abyss", "phantom_abyss", "b_abyss", "z_elite1", "h_rust",
                     "ws_elite2", "mag_ember", "rav_elite3", "ws_abyss"]
    for room, keys in (("route_fight", expected_route_fight), ("route_elite", expected_route_elite),
                       ("rift", expected_rift)):
        got = [ln.split("codex/entry/")[1].split("_", 1)[1] for ln in lines_of(f"codex/room/{room}")
               if "run function abyss:codex/entry/" in ln]
        check(got == keys, f"codex/room/{room}: 条目 = {keys}")
        check(not any(re.search(r"codex/entry/z_", ln) for ln in lines_of(f"codex/room/{room}")),
              f"codex/room/{room}: 不含区条目（裂缝/岔路无新区）")
        check(all("unless entity @s[tag=ab_cx_" in ln for ln in lines_of(f"codex/room/{room}")
                  if "run function" in ln),
              f"codex/room/{room}: 全部调用有 unless entity 守卫")
    check([ln for ln in lines_of("codex/room/a1s3") if "codex/entry/b_" in ln]
          == ["execute unless entity @s[tag=ab_cx_b_ravager_warlord] run function abyss:codex/entry/b_ravager_warlord"],
          "a1s3 含 boss 条目 b_ravager_warlord")
    check([ln for ln in lines_of("codex/room/a2s3") if "codex/entry/b_" in ln]
          == ["execute unless entity @s[tag=ab_cx_b_blaze_king] run function abyss:codex/entry/b_blaze_king"],
          "a2s3 含 boss 条目 b_blaze_king")
    check([ln for ln in lines_of("codex/room/a3s3") if "codex/entry/b_" in ln]
          == ["execute unless entity @s[tag=ab_cx_b_abyss_lord] run function abyss:codex/entry/b_abyss_lord"],
          "a3s3 含 boss 条目 b_abyss_lord")
    rosters = mod.codex_room_rosters(GAME)
    check(set(GAME["bestiary"]) <= {k for keys in rosters.values() for k in keys},
          "21 敌全部至少被一个 room roster 覆盖")
    check(set(GAME["bestiary"]) <= {k for k in rosters["a1s1"] + rosters["a1s2"] + rosters["a1s3"]
                                    + rosters["a2s1"] + rosters["a2s2"] + rosters["a2s3"]
                                    + rosters["a3s1"] + rosters["a3s2"] + rosters["a3s3"]},
          "21 敌在主阶段 9 房 roster 即全覆盖")
    main_room_text = "\n".join(fn(f"codex/room/a{a}s{s}") for a in (1, 2, 3) for s in (1, 2, 3))
    check(all(f"codex/entry/z_{z}" in main_room_text for z in
              ("zone_a1s1", "zone_a1s2", "zone_a1s3", "zone_a2s1", "zone_a2s2", "zone_a2s3",
               "zone_a3s1", "zone_a3s2", "zone_a3s3")),
          "9 个 zone 条目分别由 a{act}s{stage} room 解锁")
    for zkey in ("zone_a1s1", "zone_a1s2", "zone_a1s3", "zone_a2s1", "zone_a2s2", "zone_a2s3",
                 "zone_a3s1", "zone_a3s2", "zone_a3s3"):
        room = "a" + zkey[6] + "s" + zkey[8]
        check(fn(f"codex/room/{room}").rstrip().endswith(
            f"execute unless entity @s[tag=ab_cx_z_{zkey}] run function abyss:codex/entry/z_{zkey}"),
            f"codex/room/{room}: 区条目 z_{zkey} 排在末尾")


# ===================================================================== 4. 9 页
def section_pages() -> None:
    pages = mod.codex_pages(GAME)
    for idx, page in enumerate(pages, start=1):
        name = f"codex/page/{idx}"
        body = fn(name)
        lines = body.splitlines()
        check(f"data/abyss/functions/{name}.mcfunction" in FILES,
              f"{name}: 函数存在")
        # 页头
        header = payloads(lines[1])
        objectives = [p["score"]["objective"] for p in header[0] if "score" in p] if header else []
        header_texts = "".join(p.get("text", "") for p in header[0]) if header else ""
        check(objectives == ["ab_codex_count", "ab_codex_e", "ab_codex_z", "ab_codex_b",
                             "ab_codex_r", "ab_codex_v"],
              f"{name}: 页头读 6 个计数 ab_codex_count/e/z/b/r/v")
        check(all(tok in header_texts for tok in ("图鉴", "/60", "敌", "/21", "区", "/9",
                                                   "首领", "/3", "遗物", "/20", "事件", "/7")),
              f"{name}: 页头含 /60 /21 /9 /3 /20 /7 与五类标签")
        # 条目行
        ent_lines = [ln for ln in lines if "tag=ab_cx_" in ln]
        check(len(ent_lines) == len(page) * 2, f"{name}: {len(page)} 条 × 解锁/未解锁 2 行 = {len(page) * 2}")
        ok = True
        for pos, entry in enumerate(page):
            tag = mod.codex_entry_tag(entry)
            dname = mod.codex_entry_name(entry, GAME)
            base = mod.codex_entry_base(entry)
            u_ln = lines[2 + pos * 2]
            l_ln = lines[3 + pos * 2]
            if not u_ln.startswith(f"execute if entity @s[tag={tag}] run tellraw @s "):
                ok = False
                break
            if not l_ln.startswith(f"execute unless entity @s[tag={tag}] run tellraw @s "):
                ok = False
                break
            u_pay = json.loads(u_ln.split("tellraw @s ", 1)[1])
            l_pay = json.loads(l_ln.split("tellraw @s ", 1)[1])
            u_txt = "".join(p.get("text", "") for p in u_pay)
            l_txt = "".join(p.get("text", "") for p in l_pay)
            if not (entry["glyph"] in u_txt and dname in u_txt and entry["desc"] in u_txt
                    and entry["source"] in u_txt and "—" in u_txt):
                ok = False
                break
            if not (entry["glyph"] in l_txt and "？？？" in l_txt and entry["source"] in l_txt
                    and mod.CODEX_CAT_HINTS[entry["cat"]] in l_txt):
                ok = False
                break
        check(ok, f"{name}: {len(page)} 条已解锁/未解锁行文本格式正确（glyph/名称/desc/来源/提示）")
        # 页脚
        footer_ln = lines[-1]
        f_pay = json.loads(footer_ln.split("tellraw @s ", 1)[1])
        f_txt = "".join(p.get("text", "") for p in f_pay)
        click_cmds = [p["clickEvent"]["value"] for p in f_pay if "clickEvent" in p]
        prev_p = 9 if idx == 1 else idx - 1
        next_p = 1 if idx == 9 else idx + 1
        check(click_cmds == [f"/trigger ab_codex set {prev_p}", f"/trigger ab_codex set {next_p}",
                             "/trigger ab_codex set 0"],
              f"{name}: 页脚按钮 上一页={prev_p} 下一页={next_p} 关闭=0（/trigger ab_codex set N）")
        check(all(tok in f_txt for tok in ("[上一页]", f"{idx}/9", "[下一页]", "[关闭]")),
              f"{name}: 页脚含 [上一页] {idx}/9 [下一页] [关闭]")
        check(len(page) + 2 <= 10, f"{name}: 可见行 ≤10（页头 1 + {len(page)} 条 + 页脚 1 = {len(page) + 2}）")
        try:
            pl = payloads(body)
            check(len(pl) == 2 + len(page) * 2,
                  f"{name}: tellraw JSON 可解析且行数 = 页头 1 + 条目 {len(page) * 2} + 页脚 1 = {2 + len(page) * 2}")
        except Exception as exc:  # noqa: BLE001
            check(False, f"{name}: tellraw JSON 可解析（{exc}）")
    check(fn("codex/page/1").splitlines()[2].startswith(
        f"execute if entity @s[tag={mod.codex_entry_tag(ENTRIES[0])}]"), "第 1 页首条 = 第 1 个敌条目")
    check(fn("codex/page/9").splitlines()[0].startswith("# 图鉴第 9/9 页"), "第 9 页注释标明 9/9")


# ===================================================================== 5. show / advancement / 书架
def section_entry_and_interaction() -> None:
    check(lines_of("codex/show") == ["advancement revoke @s only abyss:codex_open",
                                     "function abyss:codex/page/1"],
          "codex/show：首行 revoke abyss:codex_open → 显示第 1 页")
    adv_key = "data/abyss/advancements/codex_open.json"
    check(adv_key in FILES, "advancement codex_open.json 已生成")
    adv = json.loads(FILES[adv_key])
    crit = adv.get("criteria", {})
    c = crit.get("c", {})
    ent = c.get("conditions", {}).get("entity", {})
    check(set(crit) == {"c"} and c.get("trigger") == "minecraft:player_interacted_with_entity",
          "codex_open：单 criterion c，trigger=player_interacted_with_entity")
    check(ent.get("type") == "minecraft:interaction" and ent.get("nbt") == '{Tags:["ab_codex_int"]}',
          'codex_open：entity type=interaction + nbt 精确 Tags:["ab_codex_int"]')
    check(adv.get("rewards", {}).get("function") == "abyss:codex/show",
          "codex_open：rewards.function = abyss:codex/show")
    setup = lines_of("world/setup")
    setup_text = fn("world/setup")
    kills = [ln for ln in setup if "kill @e[type=minecraft:interaction,tag=ab_codex_int]" in ln]
    summons = [ln for ln in setup if "summon minecraft:interaction" in ln and "ab_codex_int" in ln]
    check(len(kills) == 1 and kills[0].startswith("execute in minecraft:overworld run "),
          "world/setup：先按 tag=ab_codex_int kill 旧书架（1 行）")
    check(len(summons) == 1, "world/setup：summon ab_codex_int 恰 1 次")
    s = summons[0] if summons else ""
    check(s.startswith("execute in minecraft:overworld run summon minecraft:interaction 1862.0 252.0 2103.0 "),
          "书架坐标 = 旧 camp 南墙 (1862,252,2103)")
    check('{Tags:["ab_codex_int"],width:1.0f,height:1.0f,response:1b}' in s,
          '书架 interaction NBT：Tags ["ab_codex_int"] + width/height 1.0 + response:1b')
    check(setup.index(kills[0]) < setup.index(s), "world/setup：kill 在 summon 之前（先清后召）")
    check(sum(1 for ln in setup if "run place template abyss:rooms/" in ln) == 10
          and setup_text.count('Tags:["ab_gate"]') == 20,
          "world/setup 旧十房/20 门 marker 不动")
    check(setup_text.count('Tags:["ab_stele_int_') == 12 and setup_text.count('Tags:["ab_altar_int"]') == 1,
          "world/setup 12 碑 interaction 与 B10 祭坛不动")
    # 旧 camp 边界 & 不与 12 碑环/契约祭坛坐标冲突
    ox, oy, oz = GAME["world"]["rooms"]["camp"]
    check(ox <= 1862 <= ox + 26 and oz <= 2103 <= oz + 26 and oy == 251,
          "书架在旧 camp (1856,251,2080) 27×8×27 范围内")
    check("2432.0" not in s and "2432" not in s, "书架不使用 C2 新营地坐标 (2432,251,2432)")
    stele_pts = {(ox + int(p["x"]), oz + int(p["z"])) for p in GAME["stele"]["ring"]}
    check((1862, 2103) not in stele_pts and all(abs(1862 - x) + abs(2103 - z) >= 2 for x, z in stele_pts),
          "书架 (1862,2103) 与 12 碑环位置不重叠")
    check((1862, 2103) not in {(1869, 2103), (1876, 2103), (1869, 2097)},
          "书架不与 W2/W3 三件套/契约祭坛坐标冲突")
    # W3 日晷已并入；W2 两件套（觉醒祭坛/契约祭坛）待 W2 分支合并
    check("ab_daily_int" in "\n".join(setup),
          "world/setup 含 W3 日晷 ab_daily_int（1876,252,2103）")
    check("ab_unlock_int" in "\n".join(setup) and "ab_contract_int" in "\n".join(setup),
          "world/setup 含 W2 两件套 ab_unlock_int（1869,252,2103）/ ab_contract_int（1869,252,2097）")
    adv_files = sorted(k.split("/")[-1] for k in FILES if "/advancements/" in k)
    check("codex_open.json" in adv_files and "altar_offer.json" in adv_files
          and sum(1 for a in adv_files if a.startswith("stele_read_")) == 12
          and sum(1 for a in adv_files if a.startswith("verb_touch_")) == 36,
          "advancements：+codex_open（1），现有 12 碑 + 36 动词 + 祭坛进度保留")


# ===================================================================== 6. ab_codex trigger
def section_trigger() -> None:
    check("ab_codex" in mod.TRIGGERS and len(mod.TRIGGERS) == 23,
          "TRIGGERS 含 ab_codex（23 个，保留既有 18 + C4 4 + C3-3 ab_skill）")
    load = fn("load")
    check("scoreboard objectives add ab_codex trigger" in load, "load 注册 ab_codex trigger objective")
    trig = lines_of("player/triggers")
    dispatch = [ln for ln in trig if "ab_codex" in ln and "run function" in ln]
    check(dispatch == [f"execute if score @s ab_codex matches {n} run function abyss:codex/page/{n}"
                       for n in range(1, 10)],
          "player/triggers：1..9 → codex/page/1..9（恰 9 行）")
    check(not any(re.search(r"ab_codex matches (0|10\.\.|\d{2})", ln) for ln in trig),
          "ab_codex 0/10+ 无 dispatch（忽略并复位）")
    check(all("ab_phase" not in ln and "#run" not in ln and "@s[tag=" not in ln for ln in dispatch),
          "ab_codex 任意位置可看（无阶段/局内/owner 门）")
    i_reset = trig.index("scoreboard players set @s ab_codex 0")
    check(all(trig.index(d) < i_reset for d in dispatch), "dispatch 早于 ab_codex 清零")
    check(sum(1 for ln in trig if ln == "scoreboard players set @s ab_codex 0") == 1
          and sum(1 for ln in trig if ln == "scoreboard players enable @s ab_codex") == 1,
          "ab_codex 恰清零 1 次 + enable 1 次")
    check(all(f"data/abyss/functions/codex/page/{n}.mcfunction" in FILES for n in range(1, 10)),
          "dispatch 目标 codex/page/1..9 全部存在")
    check(fn("codex/show") == "advancement revoke @s only abyss:codex_open\nfunction abyss:codex/page/1\n",
          "codex/show 可作为反复右键入口（revoke 在显示前）")


# ===================================================================== 7. 首见钩子
def section_hooks() -> None:
    def idx_of(lines: list[str], needle: str) -> int:
        return next(i for i, ln in enumerate(lines) if needle in ln)

    # run/cleared_main 首行 9 行
    cm = lines_of("run/cleared_main")
    want_first9 = [f"execute if score #run ab_act matches {a} if score #run ab_stage matches {s} "
                   f"run function abyss:codex/room/a{a}s{s}" for a in (1, 2, 3) for s in (1, 2, 3)]
    check(cm[:9] == want_first9, "run/cleared_main 首 9 行按 ab_act/ab_stage 调 codex/room/a{act}s{stage}")
    check(idx_of(cm, "abyss:codex/room/a3s3") < idx_of(cm, "abyss:run/next_stage")
          and idx_of(cm, "abyss:codex/room/a3s3") < idx_of(cm, "abyss:run/next_act")
          and idx_of(cm, "abyss:codex/room/a3s3") < idx_of(cm, "abyss:run/go_fork"),
          "cleared_main 的图鉴分派早于 next_stage / go_fork / next_act")
    check(idx_of(cm, "abyss:codex/room/a3s3") < idx_of(cm, "scoreboard players set #gold ab_tmp 0"),
          "cleared_main 的图鉴分派早于金币/印记结算（不会先清 stage）")
    check(all("ab_stage" in ln for ln in want_first9) and all("ab_act" in ln for ln in want_first9),
          "cleared_main 9 行均带 ab_act + ab_stage 双条件")

    # route/cleared
    rc = lines_of("route/cleared")
    d1 = "execute if score #run ab_node matches 1 run function abyss:codex/room/route_fight"
    d2 = "execute if score #run ab_node matches 2 run function abyss:codex/room/route_elite"
    check(d1 in rc and d2 in rc, "route/cleared：ab_node 1→route_fight，2→route_elite")
    check(idx_of(rc, "codex/room/route_fight") < idx_of(rc, "codex/room/route_elite")
          < idx_of(rc, "abyss:route/complete"),
          "route/cleared：二分派早于 route/complete（其清 ab_node=0）")
    check("scoreboard players set #run ab_node 0" in fn("route/complete"),
          "route/complete 确实清 ab_node（故分派必须在其前）")

    # rift/cleared
    rl = lines_of("rift/cleared")
    check(rl[-1] == "function abyss:codex/room/rift", "rift/cleared 末尾调 codex/room/rift")
    check(fn("codex/room/rift").count("run function abyss:codex/entry/") == 15,
          "codex/room/rift：fight(9)+elite(7) 去重 = 15 个 bestiary 敌种")

    # finish/victory
    vic = lines_of("finish/victory")
    for b in GAME["bosses"]:
        line = f"execute unless entity @s[tag=ab_cx_b_{b['key']}] run function abyss:codex/entry/b_{b['key']}"
        check(line in vic, f"finish/victory 兜底：{b['key']}")
    check(all(idx_of(vic, f"execute unless entity @s[tag=ab_cx_b_{b['key']}]")
              < idx_of(vic, "abyss:finish/summary") for b in GAME["bosses"]),
          "finish/victory 3 条兜底在 finish/summary 之前")
    check(vic[0] == "scoreboard players set #run ab_daily_win 1"
          and vic[1] == "scoreboard players add #run ab_run_marks 5",
          "finish/victory：W3 每日胜利标记在首行，B10 +5 印记保留为第二行")

    # relic/obtain
    for r in GAME["relics"]:
        f = fn(f"relic/obtain/{r['id']}")
        want = f"execute unless entity @s[tag=ab_cx_r_{r['key']}] run function abyss:codex/entry/r_{r['key']}"
        check(f.splitlines()[0] == want, f"relic/obtain/{r['id']} 首行：{r['key']} 首见守卫")
        check(f.count("codex/entry/") == 1 and f"scoreboard players set #run ab_relic{r['id']} 1" in f
              and "function abyss:run/effects" in f,
              f"relic/obtain/{r['id']}：原有效果行保留且仅 1 条图鉴钩子")
    # event/show
    codex_event_ids = [ev["id"] for ev in GAME["events"] if ev["key"] in mod.CODEX_EVENT_KEYS]
    check(codex_event_ids == [1, 7, 8, 10, 13, 19, 20],
          "图鉴事件 id = 1/7/8/10/13/19/20")
    for ev in GAME["events"]:
        f = fn(f"event/show/{ev['id']}")
        if ev["key"] in mod.CODEX_EVENT_KEYS:
            want = f"execute unless entity @s[tag=ab_cx_v_{ev['key']}] run function abyss:codex/entry/v_{ev['key']}"
            check(f.splitlines()[0] == want and f.count("codex/entry/") == 1,
                  f"event/show/{ev['id']}（{ev['key']}）首行：首见守卫 1 行")
        else:
            check("codex/entry/" not in f, f"event/show/{ev['id']}（{ev['key']}）不挂图鉴钩子")
    check(all(f"event/show/{ev['id']}" in fn("event/show") for ev in GAME["events"]),
          "event/show 仍分派全部 20 条事件（#run ab_event）")
    check(all(f"execute if score #run ab_event matches {ev['id']}" in fn("event/show") for ev in GAME["events"]),
          "event/show 分派条件 #run ab_event 未改")

    # ---- 模拟器：按生成文本执行守卫 + 条目函数（验证幂等 / 92 / 152）
    def run_entry(fname: str, state: dict) -> None:
        body = fn(fname).splitlines()
        for ln in body:
            if ln.startswith("#") or ln.startswith("tellraw "):
                continue
            m = re.fullmatch(r"tag @s add (ab_cx_[ezbrv]_.+)", ln)
            if m:
                state["tags"].add(m.group(1))
                state["entries"] += 1
                continue
            m = re.fullmatch(r"scoreboard players add @s (ab_codex_(?:[ezbrv]|count)|ab_marks) (\d+)", ln)
            if m:
                state[m.group(1)] = state.get(m.group(1), 0) + int(m.group(2))
                continue
            m = re.fullmatch(r"execute if entity @s\[tag=ab_unlock_5\] run "
                             r"scoreboard players add @s ab_marks 1", ln)
            if m:
                if "ab_unlock_5" in state["tags"]:
                    state["ab_marks"] += 1
                continue
            raise AssertionError(f"unexpected entry line in {fname}: {ln}")

    def call_hook_text(text: str, state: dict) -> None:
        for ln in text.splitlines():
            if "run function abyss:codex/entry/" not in ln:
                continue
            m = re.fullmatch(r"execute unless entity @s\[tag=(ab_cx_[ezbrv]_.+)\] "
                             r"run function abyss:codex/entry/(.+)", ln)
            assert m, ln
            if m.group(1) in state["tags"]:
                continue
            run_entry(f"codex/entry/{m.group(2)}", state)

    def fresh(n5: bool = False) -> dict:
        return {"tags": {"ab_unlock_5"} if n5 else set(), "entries": 0,
                "ab_codex_count": 0, "ab_marks": 0}

    # 单房：a1s1 两次 → 幂等
    st = fresh()
    call_hook_text(fn("codex/room/a1s1"), st)
    snap = (st["ab_codex_count"], st["ab_marks"], len(st["tags"]))
    call_hook_text(fn("codex/room/a1s1"), st)
    check(snap == (3, 3, 3) and (st["ab_codex_count"], st["ab_marks"], len(st["tags"])) == snap,
          "模拟：a1s1 清场解锁 2 敌 + 1 区 = 3 条 / +3 印记；重复调用幂等")
    # 全量收集（无 N5）
    st = fresh()
    for a in (1, 2, 3):
        for s in (1, 2, 3):
            call_hook_text(fn(f"codex/room/a{a}s{s}"), st)
    for room in ("route_fight", "route_elite", "rift"):
        call_hook_text(fn(f"codex/room/{room}"), st)
    for r in GAME["relics"]:
        call_hook_text(fn(f"relic/obtain/{r['id']}"), st)
    for eid in codex_event_ids:
        call_hook_text(fn(f"event/show/{eid}"), st)
    call_hook_text(fn("finish/victory"), st)
    check(st["ab_codex_count"] == 60 and len(st["tags"]) == 60 and st["entries"] == 60,
          f"模拟：全路径首见 60 条且每条仅计 1 次（count={st['ab_codex_count']}, entries={st['entries']}）")
    check(st["ab_marks"] == 92, f"模拟：无 N5 首见印记合计 92（实际 {st['ab_marks']}）")
    check((st.get("ab_codex_e"), st.get("ab_codex_z"), st.get("ab_codex_b"),
           st.get("ab_codex_r"), st.get("ab_codex_v")) == (21, 9, 3, 20, 7),
          "模拟：分类计数 ab_codex_e/z/b/r/v = 21/9/3/20/7")
    # 全量重复跑一遍 → 仍 60 / 92
    for a in (1, 2, 3):
        for s in (1, 2, 3):
            call_hook_text(fn(f"codex/room/a{a}s{s}"), st)
    for r in GAME["relics"]:
        call_hook_text(fn(f"relic/obtain/{r['id']}"), st)
    for eid in codex_event_ids:
        call_hook_text(fn(f"event/show/{eid}"), st)
    call_hook_text(fn("finish/victory"), st)
    check(st["ab_codex_count"] == 60 and st["ab_marks"] == 92 and st["entries"] == 60,
          "模拟：全路径重复触发幂等（仍 60 条 / 92 印记）")
    # 有 N5 古碑拓片
    st5 = fresh(n5=True)
    for a in (1, 2, 3):
        for s in (1, 2, 3):
            call_hook_text(fn(f"codex/room/a{a}s{s}"), st5)
    for room in ("route_fight", "route_elite", "rift"):
        call_hook_text(fn(f"codex/room/{room}"), st5)
    for r in GAME["relics"]:
        call_hook_text(fn(f"relic/obtain/{r['id']}"), st5)
    for eid in codex_event_ids:
        call_hook_text(fn(f"event/show/{eid}"), st5)
    call_hook_text(fn("finish/victory"), st5)
    check(st5["ab_codex_count"] == 60 and st5["ab_marks"] == 152,
          f"模拟：持 N5 tag 时首见印记 92+60=152（实际 {st5['ab_marks']}）")
    check("ab_run_marks" not in "\n".join(fn(mod.codex_entry_fn(e)) for e in ENTRIES),
          "图鉴首见印记不进 #run ab_run_marks")


# ===================================================================== 8. ab_stele_read 旁挂
def section_stele_read() -> None:
    for slot in range(1, 13):
        body = lines_of(f"stele/read/{slot}")
        h1 = f"execute unless entity @s[tag=ab_sread_{slot}] run scoreboard players add @s ab_stele_read 1"
        h2 = f"execute unless entity @s[tag=ab_sread_{slot}] run tag @s add ab_sread_{slot}"
        check(body[0].startswith("# 读第") and body[1] == h1 and body[2] == h2
              and body.count(h1) == 1 and body.count(h2) == 1,
              f"stele/read/{slot}：注释后挂 +1 / ab_sread_{slot} tag（各 1 行）")
        body_text = fn(f"stele/read/{slot}")
        check(body_text.count("ab_stele_read") == 1
              and body_text.count(f"ab_sread_{slot}") == 3
              and body_text.count(f"tag @s add ab_sread_{slot}") == 1,
              f"stele/read/{slot}：只挂 1 处 ab_stele_read +1 / ab_sread_{slot} 3 次（2 判定 + 1 tag add）")
        check("scoreboard players set #st_read ab_stele 0" in body
              and f"scoreboard players operation #st_read ab_stele = #st{slot} ab_stele" in body_text
              and body[-1] == "execute if score #st_read ab_stele matches 1.. run function abyss:stele/read_show",
              f"stele/read/{slot}：碑基读碑逻辑与末行 read_show 未改")
        check(f"execute if score @s ab_read matches {slot} run function abyss:stele/read/{slot}"
              in fn("stele/read_request"),
              f"stele/read/{slot}：ab_read {slot} 语义/位置未改")
    all_reads = [k for k, v in FILES.items() if k.endswith(".mcfunction") and "add @s ab_stele_read 1" in v]
    check(len(all_reads) == 12 and all("/stele/read/" in k for k in all_reads),
          "全包仅 12 个 stele/read/* 给 ab_stele_read +1（无重复挂点）")
    all_tags = [k for k, v in FILES.items() if k.endswith(".mcfunction") and "tag @s add ab_sread_" in v]
    check(len(all_tags) == 12 and all("/stele/read/" in k for k in all_tags),
          "全包仅 12 个 stele/read/* 写 ab_sread_K tag（无重复）")
    # 模拟：同一碑读两次只 +1；读 12 碑 → 12
    tags: set[str] = set()
    read_count = 0
    for slot in (1, 1, 2, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 12):
        body = fn(f"stele/read/{slot}")
        if f"execute unless entity @s[tag=ab_sread_{slot}] run scoreboard players add @s ab_stele_read 1" in body \
                and f"ab_sread_{slot}" not in tags:
            read_count += 1
            tags.add(f"ab_sread_{slot}")
    check(read_count == 12 and len(tags) == 12, "模拟：重复读同一碑不重复计数；12 碑各一次 = 12")
    check("ab_stele_read" not in fn("run/reset_scores") and "ab_stele_read" not in fn("run/cleanup")
          and "ab_stele_read" in mod.C4_PERSISTENT_OBJECTIVES,
          "ab_stele_read 持久：不在 reset_scores/cleanup，属 C4 13 持久字段")
    check("scoreboard objectives add ab_stele_read dummy" in fn("load")
          and "execute unless score @s ab_stele_read matches 0.. run scoreboard players add @s ab_stele_read 0"
          in fn("player/tick"),
          "ab_stele_read：load dummy 注册 + player/tick 缺省补 0")


# ===================================================================== 9. HUD / 持久 / 结构
def section_hud_persist_and_structure() -> None:
    hud = lines_of("hud/codex")
    check(len(hud) == 61, f"hud/codex 61 行（0..60；实际 {len(hud)}）")
    check("execute if score @s ab_codex_count matches 0 run scoreboard players set §8图鉴§f0/60 ab_hud 5" in hud
          and "execute if score @s ab_codex_count matches 60.. run scoreboard players set §8图鉴§f60/60 ab_hud 5" in hud,
          "hud/codex 读 @s ab_codex_count：0/60 与 60/60 封顶")
    check(all("ab_codex_count" in ln and "ab_hud 5" in ln for ln in hud),
          "hud/codex 全部 61 行读 ab_codex_count 且 score=5（HUD 第 11 行）")
    check("function abyss:hud/codex" in fn("hud/sidebar_update"),
          "hud/sidebar_update 调用 hud/codex")
    load = fn("load")
    for obj in ("ab_codex_count", "ab_codex_e", "ab_codex_z", "ab_codex_b", "ab_codex_r", "ab_codex_v"):
        check(f"scoreboard objectives add {obj} dummy" in load, f"load 注册 {obj} dummy")
        check(obj not in mod.STATE_OBJECTIVES, f"{obj} 不入 STATE_OBJECTIVES（跨局持久）")
        check(obj not in fn("run/reset_scores") and obj not in fn("run/cleanup"),
              f"{obj} 不被 reset_scores/cleanup 清零")
        check(f"execute unless score @s {obj} matches 0.. run scoreboard players add @s {obj} 0" in fn("player/tick"),
              f"player/tick 缺省补 0：{obj}")
    check(all("ab_codex_count" not in fn(k) for k in ("run/reset_scores", "run/cleanup", "finish/abandon")),
          "ab_codex_count 永不在局终清零路径")
    # 结构护栏
    codex_bodies = {k: v for k, v in FILES.items() if "/functions/codex/" in k}
    check(len(codex_bodies) == 82, f"codex/* 函数 82 个（60+9+12+1；实际 {len(codex_bodies)}）")
    refs = set()
    for v in codex_bodies.values():
        refs.update(re.findall(r"function (abyss:[a-z0-9_/]+)", v))
    missing = sorted(r for r in refs
                     if f"data/abyss/functions/{r.split(':', 1)[1]}.mcfunction" not in FILES)
    check(not missing, f"codex/* 内全部函数引用可解析（缺 {missing[:3]}）")
    bad_json = []
    for k, v in codex_bodies.items():
        for ln in v.splitlines():
            if "tellraw @s " in ln:
                try:
                    json.loads(ln.split("tellraw @s ", 1)[1])
                except Exception:  # noqa: BLE001
                    bad_json.append(k)
    check(not bad_json, f"codex/* 所有 tellraw payload 为合法 JSON（坏 {sorted(set(bad_json))[:3]}）")
    check(all("ab_marks" not in v or "scoreboard players add @s ab_marks" in v
              for v in codex_bodies.values()),
          "codex/* 只以 scoreboard players add @s ab_marks 写印记")
    check(not any("ab_run_marks" in v or "#run" in v for v in codex_bodies.values()),
          "codex/* 不触碰 #run / ab_run_marks")
    # 新 objective 名不与旧集合冲突（未新增 objective，仅核对 codex 计数名在 specs 中）
    spec_names = {n for n, _ in mod.objective_specs(GAME)}
    check({"ab_codex_count", "ab_codex_e", "ab_codex_z", "ab_codex_b", "ab_codex_r",
           "ab_codex_v", "ab_stele_read", "ab_codex"} <= spec_names,
          "codex 相关 objective/trigger 已在 objective_specs 注册（未新增重复名）")
    check(len(mod.objective_specs(GAME)) == len(spec_names) == 210,
          f"objective 名总数 210（192 + C3-3 12 + C3-2 3 + C4 W2 3；实际 {len(spec_names)}）")


def main() -> int:
    section_data()
    section_negative()
    section_entries()
    section_rooms()
    section_pages()
    section_entry_and_interaction()
    section_trigger()
    section_hooks()
    section_stele_read()
    section_hud_persist_and_structure()
    print()
    print(f"RESULT: {PASSED} PASS, {len(FAILS)} FAIL")
    for f in FAILS[:20]:
        print("  FAIL:", f)
    return 0 if not FAILS else 1


if __name__ == "__main__":
    raise SystemExit(main())
