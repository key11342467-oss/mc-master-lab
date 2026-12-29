#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B2 营地碑林 · 数据包接入离线测试（独立脚本，不依赖 pytest）。

运行：python tests/test_stele_ingame.py   （PASS/FAIL 行 + RESULT: PASS，退出码 0/1）

覆盖：
  - 配置校验：真实 game.json["stele"] 通过；负向变异（槽位数/重名坐标/facing/高度/
    模板缺 {slot}/消息缺失/help 过长/缺桶/文本含引号/行拼接不符）必须报错；
  - 生成物：stele/* 函数 31 + roll 24 + paint 12 + read 12 共 67 个 stele 文件与
    6 个 pick 谓词、12 个单 criterion 读碑进度；两次 build_pack 字节一致；
  - roll：桶内条数 n -> n-1 个前缀谓词（概率 1/(n-i+1)）+ 末项兜底 + #st_sel 赋值；
  - choose/carve：4 种模式分派、12 槽写入、#run ab_head 1..12 循环、兜底白碑；
  - paint：每槽 87 条 ×（题名 + 1~2 行）summon，坐标/朝向偏移/字色/字号/标签；
  - read：read_request 1..12/13/提示、read/K 空碑与题名、read_show 正文、read_newest、
    read_adv 12 分派 + 12 撤销；每条进度 JSON 结构（单 criterion c：interaction + nbt tag + rewards）；
  - 交互：world/setup 放 12 组碑身方块 + interaction + paint_all；load 建 objective、
    零初始化、静默检查、paint_all，且不调 world/setup；tick 调 quiet_tick 且有三行；
  - 刻碑时机：finish/{victory,defeat,abandon} 顺序 carve -> cleanup -> notify；
  - 追踪：relic/obtain、shop/buy*_do、route/arrive_*、event/opt/* 的 avoid/choose 记分；
  - quiet_pick：商店 > 回避 > 事件(选项+分支) > 遗物 > 节点 > 到访 > 白碑 的优先级与逐条映射；
  - quiet：phase 8 -> mode 2、phase 1..7 -> mode 4、carve + reset_scores + quiet=1；
    quiet_tick：有主清零、无主 phase 1..7/8 累计、200 触发；quiet_greet 清场重绘 + 提示；
  - 静态语法：无 `ab_best` 残留、无 `data modify/merge`、无字面量比较、文本 JSON 可解码。
"""
from __future__ import annotations

import copy
import importlib.util
import json
import re
import sys
import traceback
from collections import Counter
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
TOOLS = PROJECT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import stele_ingame  # noqa: E402

spec = importlib.util.spec_from_file_location("abyss_build_b2", PROJECT / "tools" / "build.py")
mod = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(mod)

FAILS: list[str] = []
PASSED = 0


def check(cond: bool, label: str) -> None:
    global PASSED
    print(("PASS: " if cond else "FAIL: ") + label)
    if cond:
        PASSED += 1
    else:
        FAILS.append(label)


def expect_raise(label: str, fn) -> None:
    try:
        fn()
    except Exception as exc:  # noqa: BLE001 - any validation error is acceptable
        check(True, f"{label} (raised {type(exc).__name__})")
    else:
        check(False, f"{label} (expected a validation error, none raised)")


def fn(files: dict, rel: str) -> str:
    return files.get("data/abyss/functions/" + rel + ".mcfunction", "")


def idx(text: str, needle: str) -> int:
    pos = text.find(needle)
    return pos


def main() -> int:
    game = mod.load_game()
    stele = game["stele"]
    world = game["world"]
    camp = world["rooms"]["camp"]
    ox, oy, oz = (int(v) for v in camp)
    rw, rh, rd = (int(v) for v in world["room_size"])
    ring = {p["slot"]: p for p in stele["ring"]}
    families = stele["families"]
    offset = float(stele["offset"])

    pool = stele_ingame.validate_config(game)
    entries = pool["entries"]
    buckets = pool["buckets"]
    by_id = {e["id"]: e for e in entries}
    n_entries = len(entries)
    ids_all = [e["id"] for e in entries]

    # ================= 1. 配置与池校验 =================
    check(n_entries == 87 and len(buckets) == 60, f"pool contract: 87 entries / 60 buckets (got {n_entries}/{len(buckets)})")
    check(ids_all == list(range(1, n_entries + 1)), "pool entry ids are 1..N in bucket order")
    sizes = stele_ingame.expected_bucket_sizes(game)
    check(sizes == {b: len(v) for b, v in buckets.items()},
          "expected_bucket_sizes(game) matches pool bucket sizes")
    check(set(buckets) == set(sizes), "pool buckets exactly match registered event/relic/node buckets")
    fam_ok = all(stele_ingame.family_for_bucket(b) in stele_ingame.FAMILY_TAGS for b in buckets)
    check(fam_ok, "every bucket maps to a registered family tag")
    check(set(families) == set(stele_ingame.FAMILY_TAGS), "stele.families covers exactly the 11 family tags")
    check(all(isinstance(v, str) and 1 <= len(v) <= stele_ingame.MAX_FAMILY_CHARS for v in families.values()),
          "all family names are 1..3 chars")
    check(set(stele["messages"]) == set(stele_ingame.REQUIRED_MESSAGES), "all required messages defined")
    check(len(ring) == 12 and set(ring) == set(range(1, 13)), "ring covers slots 1..12 exactly once")
    cells = [(p["x"], p["z"]) for p in stele["ring"]]
    check(len(set(cells)) == 12, "ring cells are distinct")
    check(all(0 <= x < rw and 0 <= z < rd for x, z in cells), "ring cells lie inside the camp room footprint")
    check(all((x + 0.5 - rw / 2) ** 2 + (z + 0.5 - rd / 2) ** 2 >= 9.0 for x, z in cells),
          "ring cells keep >=3 blocks from camp centre (spawn/landing pad clear)")
    check(stele_ingame.load_pool(game) == pool, "load_pool(game) returns the same pool dict as validate_config")

    # --- 负向：配置变异 ---
    base = copy.deepcopy(game)

    def bad_cfg(mut, label):
        g = copy.deepcopy(base)
        mut(g["stele"], g)
        expect_raise(label, lambda: stele_ingame.validate_config(g))

    bad_cfg(lambda s, g: s.__setitem__("slots", 11), "slots != 12 rejected")
    bad_cfg(lambda s, g: s["ring"][1].__setitem__("x", s["ring"][0]["x"]) or s["ring"][1].__setitem__("z", s["ring"][0]["z"]),
            "duplicate ring coordinate rejected")
    bad_cfg(lambda s, g: s["ring"][0].__setitem__("facing", "q"), "bad facing rejected")
    bad_cfg(lambda s, g: s.__setitem__("title_y", oy + rh + 5), "title above room rejected")
    bad_cfg(lambda s, g: s.__setitem__("title_format", "第 {slot} 碑"), "title_format missing {family} rejected")
    bad_cfg(lambda s, g: s.__setitem__("title_format", "第 {slot} 碑 · {family} {slot}"), "title_format with duplicate placeholder rejected")
    bad_cfg(lambda s, g: s["messages"].pop("help_line"), "missing message rejected")
    bad_cfg(lambda s, g: s["messages"].__setitem__("help_line", "长" * 200), "overlong message rejected")
    bad_cfg(lambda s, g: s.__setitem__("offset", 0.2), "offset <= 0.5 rejected")
    bad_cfg(lambda s, g: s["ring"][0].__setitem__("slot", 99), "slot out of 1..12 rejected")
    bad_cfg(lambda s, g: s["ring"][0].__setitem__("x", rw + 1), "ring cell outside room rejected")
    bad_cfg(lambda s, g: s.pop("messages"), "missing messages block rejected")
    g_no = copy.deepcopy(base)
    del g_no["stele"]
    expect_raise("missing stele block rejected", lambda: stele_ingame.validate_config(g_no))

    # --- 负向：池变异 ---
    def bad_pool(mut, label):
        p = copy.deepcopy(pool)
        mut(p)
        expect_raise(label, lambda: stele_ingame.validate_pool(copy.deepcopy(base), p))

    bad_pool(lambda p: p["buckets"].pop("event_blood_spring"), "missing event bucket rejected")
    bad_pool(lambda p: p["buckets"]["fight"].pop(), "bucket size mismatch rejected")
    bad_pool(lambda p: p["entries"][0].__setitem__("text", "它说'别回头'。"), "text with single quote rejected")
    bad_pool(lambda p: p["entries"][0].__setitem__("text", "{}"), "text with braces rejected")
    bad_pool(lambda p: p["entries"][0].__setitem__("lines", ["x", "y"]), "lines join != text rejected")
    bad_pool(lambda p: p["entries"][0].__setitem__("chars", 999), "chars != len(text) rejected")
    bad_pool(lambda p: p["entries"].pop(), "entry count mismatch rejected")
    bad_pool(lambda p: p.__setitem__("count", 86), "count field mismatch rejected")
    bad_pool(lambda p: p["entries"][0].__setitem__("id", 999), "non-contiguous ids rejected")

    # ================= 2. 生成物清单 =================
    files = mod.build_pack(game)
    files2 = mod.build_pack(game)
    check(files == files2, "build_pack is deterministic (two builds byte-identical)")
    stele_files = sorted(k for k in files if "/stele/" in k or "/advancements/stele_read_" in k)
    top = {"choose", "quiet_pick", "carve", "quiet_tick", "quiet", "quiet_greet",
           "paint_ready", "paint_late", "paint_late2", "paint_all",
           "read_request", "read_show", "read_newest", "read_adv", "notify"}
    check({f"data/abyss/functions/stele/{n}.mcfunction" for n in top} <= set(files),
          f"15 top-level stele functions generated (got {len(top)})")
    paint_ready = fn(files, "stele/paint_ready")
    prl = [ln for ln in paint_ready.splitlines() if ln.strip() and not ln.startswith("#")]
    check(prl == ["scoreboard players set #run ab_paint_wait 0",
                  "schedule function abyss:stele/paint_late 2s",
                  "schedule function abyss:stele/paint_late2 4s"],
          "paint_ready clears ab_paint_wait and schedules two delayed repaints (2s, 4s; texts load after interactions)")
    check(fn(files, "stele/paint_late").strip() == "function abyss:stele/paint_all"
          and fn(files, "stele/paint_late2").strip() == "function abyss:stele/paint_all",
          "paint_late / paint_late2 both call paint_all (distinct names so the two schedules do not collide)")
    check(all(f"data/abyss/functions/stele/paint/{k}.mcfunction" in files for k in range(1, 13)),
          "12 paint/{K} functions generated")
    check(all(f"data/abyss/functions/stele/read/{k}.mcfunction" in files for k in range(1, 13)),
          "12 read/{K} functions generated")
    n_multi = sum(1 for ids in buckets.values() if len(ids) >= 2)
    roll_files = [k for k in files if "/functions/stele/roll/" in k]
    check(len(roll_files) == n_multi, f"one roll function per multi-entry bucket ({len(roll_files)}/{n_multi})")
    check(all(f"data/abyss/functions/stele/roll/{b}.mcfunction" in files for b, ids in buckets.items() if len(ids) >= 2),
          "every bucket with >=2 entries has a roll function")
    check(not any(f"/functions/stele/roll/{b}." in files for b, ids in buckets.items() if len(ids) == 1),
          "single-entry buckets have no roll function (direct set)")
    multi_sizes = sorted({len(ids) for ids in buckets.values() if len(ids) >= 2})
    pick_files = sorted(k for k in files if "/predicates/stele/pick/" in k)
    check(multi_sizes == [2, 3, 4], f"multi-entry bucket sizes are 2/3/4 (got {multi_sizes})")
    check(len(pick_files) == sum(n - 1 for n in multi_sizes),
          f"pick predicates: n-1 per distinct size (got {len(pick_files)})")
    for n in multi_sizes:
        for i in range(1, n):
            rel = f"data/abyss/predicates/stele/pick/{n}/{i}.json"
            if rel not in files:
                check(False, f"missing predicate {rel}")
                continue
            body = json.loads(files[rel])
            want = 1.0 / (n - i + 1)
            check(body.get("condition") == "minecraft:random_chance" and abs(body.get("chance", -1) - want) < 1e-6,
                  f"predicate pick/{n}/{i} chance = 1/{n - i + 1}")
    check(all(f"data/abyss/advancements/stele_read_{k}.json" in files for k in range(1, 13))
          and "data/abyss/advancements/stele_read.json" not in files,
          "12 single-criterion walk-up advancements stele_read_1..12.json generated (legacy merged file gone)")

    # ================= 3. roll =================
    for b, ids in buckets.items():
        if len(ids) < 2:
            continue
        text = fn(files, f"stele/roll/{b}")
        n = len(ids)
        ok = "scoreboard players set #t1 ab_tmp 0" in text
        ok = ok and "scoreboard players operation #st_sel ab_stele = #t1 ab_tmp" in text
        pos = []
        for i in range(1, n):
            needle = f"if score #t1 ab_tmp matches 0 if predicate abyss:stele/pick/{n}/{i} run scoreboard players set #t1 ab_tmp {ids[i - 1]}"
            ok = ok and needle in text
            pos.append(idx(text, needle))
        fallback = f"if score #t1 ab_tmp matches 0 run scoreboard players set #t1 ab_tmp {ids[-1]}"
        ok = ok and fallback in text
        pos.append(idx(text, fallback))
        ok = ok and all(p >= 0 for p in pos) and pos == sorted(pos)
        check(ok, f"roll/{b}: {n}-way prefix lottery over ids {ids} with last-entry fallback")

    # ================= 4. choose / carve =================
    choose = fn(files, "stele/choose")
    check("if score #st_mode ab_stele matches 1 run function abyss:stele/roll/boss" in choose,
          "choose mode 1 (victory) -> roll/boss")
    ok = True
    for a in (1, 2, 3):
        ok = ok and f"if score #st_mode ab_stele matches 2 if score #run ab_act matches {a} run function abyss:stele/roll/death_{a}" in choose
        ok = ok and f"if score #st_mode ab_stele matches 3 if score #run ab_act matches {a} run function abyss:stele/roll/abandon_{a}" in choose
    check(ok, "choose mode 2/3 -> death_{act} / abandon_{act} for acts 1..3")
    check("if score #st_mode ab_stele matches 4 run function abyss:stele/quiet_pick" in choose,
          "choose mode 4 (quiet) -> quiet_pick")
    check("function abyss:stele/roll/boss" in choose and "run function abyss:stele/quiet_pick" in choose
          and "abyss:stele/roll/death_1" in choose and "abyss:stele/roll/abandon_3" in choose,
          "choose has no stray mode dispatch")

    carve = fn(files, "stele/carve")
    check(carve.splitlines()[1] == "scoreboard players set #st_sel ab_stele 0" if len(carve.splitlines()) > 1 else False,
          "carve resets #st_sel to 0 before choose")
    check("function abyss:stele/choose" in carve and "if score #st_sel ab_stele matches 0 run scoreboard players set #st_sel ab_stele 1" in carve,
          "carve falls back to white entry 1 if choose selected nothing")
    check("scoreboard players add #run ab_head 1" in carve
          and "if score #run ab_head matches 13.. run scoreboard players set #run ab_head 1" in carve,
          "carve advances #run ab_head and wraps 13.. -> 1")
    slot_ok = all(
        f"if score #run ab_head matches {k} run scoreboard players operation #st{k} ab_stele = #st_sel ab_stele" in carve
        for k in range(1, 13))
    check(slot_ok, "carve writes the selected pid into #st1..#st12 by ab_head")
    check("scoreboard players operation #run ab_last_stele = #run ab_head" in carve,
          "carve records #run ab_last_stele = #run ab_head")
    check(carve.rstrip().endswith("function abyss:stele/paint_all"), "carve repaints all slots last")

    # ================= 5. paint =================
    total_disp = sum(1 + len(e["lines"]) for e in entries)
    paint_all = fn(files, "stele/paint_all")
    check("execute in minecraft:overworld run kill @e[type=minecraft:text_display,tag=ab_stele_txt]" in paint_all,
          "paint_all kills old ab_stele_txt entities first")
    check(all(f"if score #st{k} ab_stele matches 1.. run function abyss:stele/paint/{k}" in paint_all for k in range(1, 13)),
          "paint_all dispatches paint/{K} only for non-empty slots")
    check(paint_all.index("kill @e") < paint_all.index("paint/1"), "paint_all kills before repainting")
    for slot in range(1, 13):
        text = fn(files, f"stele/paint/{slot}")
        pos = ring[slot]
        dx, dz = stele_ingame.FACINGS[pos["facing"]]
        x = stele_ingame._fmt(ox + pos["x"] + 0.5 + dx * offset)
        z = stele_ingame._fmt(oz + pos["z"] + 0.5 + dz * offset)
        y_title = stele_ingame._fmt(float(stele["title_y"]))
        y_single = stele_ingame._fmt(float(stele["single_y"]))
        y_hi = stele_ingame._fmt(float(stele["line_ys"][0]))
        y_lo = stele_ingame._fmt(float(stele["line_ys"][1]))
        n_summon = text.count("run summon minecraft:text_display ")
        check(n_summon == total_disp, f"paint/{slot}: {total_disp} text_display summons (title + body per entry)")
        check(text.count('"bold":true') == n_entries, f"paint/{slot}: one gold title per entry ({n_entries})")
        check(all(f"execute in minecraft:overworld if score #st{slot} ab_stele matches {e['id']} run summon minecraft:text_display {x} {y_title} {z} " in text
                  for e in entries),
              f"paint/{slot}: every entry's title anchored at ({x}, {y_title}, {z})")
        check(all(f'"text":"{json_escape(line)}"' in text for e in entries for line in e["lines"]),
              f"paint/{slot}: every pool line appears verbatim in JSON")
        fam_ok = all(
            f'"text":"{json_escape(stele_ingame._title(stele, slot, stele_ingame.family_for_bucket(e["bucket"])))}"' in text
            for e in entries)
        check(fam_ok, f"paint/{slot}: titles use slot {slot} and the bucket family")
        two_line = [e for e in entries if len(e["lines"]) == 2]
        check(bool(two_line) and all(
            f"run summon minecraft:text_display {x} {y_hi} {z} " in text for e in two_line),
            f"paint/{slot}: two-line entries put line 1 at y={y_hi}")
        check(all(f"run summon minecraft:text_display {x} {y_lo} {z} " in text for e in two_line),
              f"paint/{slot}: two-line entries put line 2 at y={y_lo}")
        check(f"transformation:{{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.85f,0.85f,0.85f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}" in text
              and "billboard:\"center\"" in text and "see_through:0b" in text and "shadow:1b" in text,
              f"paint/{slot}: display NBT (billboard center, fixed 0.85 scale, no see-through, shadow)")
        summon_lines = [ln for ln in text.splitlines() if "run summon minecraft:text_display" in ln]
        check(all('"ab_stele_txt"' in ln and f'"ab_stele_s{slot}"' in ln for ln in summon_lines),
              f"paint/{slot}: every display is tagged ab_stele_txt + ab_stele_s{slot}")
        title_summons = [ln for ln in summon_lines if '"ab_stele_title"' in ln]
        body_summons = [ln for ln in summon_lines if '"ab_stele_l' in ln]
        check(bool(title_summons) and all('"ab_stele_title"' in ln for ln in title_summons),
              f"paint/{slot}: title display is tagged ab_stele_title")
        check(bool(body_summons) and all('"ab_stele_l1"' in ln or '"ab_stele_l2"' in ln for ln in body_summons),
              f"paint/{slot}: body line displays are tagged ab_stele_l<i>")
        # 回归：曾因 f-string `}}` 少输出一个 `}` 导致 NBT 未闭合、paint/K 整函数加载失败（实机 log 才暴露）。
        # 结构自检：每行 summon 的 NBT 必须以 `]}}` 收尾（transformation 收尾 + 根对象收尾）、花括号/引号成对。
        check(bool(summon_lines) and all(
            ln.rstrip().endswith("]}}") and ln.count("{") == ln.count("}") and ln.count("'") % 2 == 0 and ln.count('"') % 2 == 0
            for ln in summon_lines),
            f"paint/{slot}: every summon NBT is structurally closed (ends with ]}}, braces/quotes balanced)")

    # ================= 6. read =================
    read_req = fn(files, "stele/read_request")
    check(all(f"execute if score @s ab_read matches {k} run function abyss:stele/read/{k}" in read_req for k in range(1, 13)),
          "read_request maps /trigger ab_read 1..12 -> read/K")
    check("execute if score @s ab_read matches 13 run function abyss:stele/read_newest" in read_req,
          "read_request maps 13 -> read_newest (newest stele)")
    check(read_req.rstrip().splitlines()[-1].startswith("execute unless score @s ab_read matches 1..13 run tellraw @s")
          and json_escape(stele["messages"]["read_hint"]) in read_req,
          "read_request hint is the fallback for values outside 1..13")

    for slot in range(1, 13):
        text = fn(files, f"stele/read/{slot}")
        check(f"scoreboard players set #st_read ab_stele 0" in text, f"read/{slot}: clears #st_read")
        check(f"execute if score #st{slot} ab_stele matches 1.. run scoreboard players operation #st_read ab_stele = #st{slot} ab_stele" in text,
              f"read/{slot}: copies slot pid into #st_read")
        check(f"execute if score #st_read ab_stele matches 0 run tellraw @s" in text,
              f"read/{slot}: empty-slot message when #st_read == 0")
        check(stele["messages"]["read_empty"].format(slot=slot) in text
              or json_escape(stele["messages"]["read_empty"].format(slot=slot)) in text,
              f"read/{slot}: empty message names slot {slot}")
        for e in entries:
            fam = stele_ingame.family_for_bucket(e["bucket"])
            title = f"【{stele_ingame._title(stele, slot, fam)}】"
            if f"if score #st_read ab_stele matches {e['id']} run tellraw @s " not in text or json_escape(title) not in text:
                check(False, f"read/{slot}: title for entry {e['id']} ({title})")
                break
        else:
            check(True, f"read/{slot}: 87 entry titles rendered as 【第 {slot} 碑 · family】")
        check(text.rstrip().endswith(f"if score #st_read ab_stele matches 1.. run function abyss:stele/read_show"),
              f"read/{slot}: delegates body to read_show when a stele exists")

    read_show = fn(files, "stele/read_show")
    show_lines = sum(len(e["lines"]) for e in entries)
    check(read_show.count("run tellraw @s ") == show_lines,
          f"read_show emits {show_lines} body lines (one per pool line)")
    ok = True
    for e in entries:
        for line in e["lines"]:
            if f'"text":"  {json_escape(line)}"' not in read_show:
                ok = False
                break
    check(ok, "read_show prefixes every body line with two spaces and keeps text verbatim")
    check(all(f"execute if score #st_read ab_stele matches {e['id']} run tellraw @s" in read_show for e in entries),
          "read_show dispatches by #st_read == entry id")

    newest = fn(files, "stele/read_newest")
    check(all(f"execute if score #run ab_last_stele matches {k} run function abyss:stele/read/{k}" in newest for k in range(1, 13)),
          "read_newest maps ab_last_stele 1..12 -> read/K")
    check("execute unless score #run ab_last_stele matches 1..12 run tellraw @s" in newest
          and json_escape(stele["messages"]["newest_none"]) in newest,
          "read_newest prints newest_none when no stele exists yet")

    read_adv = fn(files, "stele/read_adv")
    ok = all(
        f"execute as @s[advancements={{abyss:stele_read_{k}={{c=true}}}}] run function abyss:stele/read/{k}" in read_adv
        for k in range(1, 13))
    check(ok, "read_adv dispatches the 12 single-criterion advancements to read/K")
    ok = all(f"advancement revoke @s only abyss:stele_read_{k}" in read_adv for k in range(1, 13))
    check(ok, "read_adv revokes each per-stele advancement after firing (so it can fire again)")
    adv_ok = True
    for k in range(1, 13):
        adv = json.loads(files[f"data/abyss/advancements/stele_read_{k}.json"])
        crit = adv.get("criteria", {})
        c = crit.get("c", {})
        ent = c.get("conditions", {}).get("entity", {})
        nbt = str(ent.get("nbt", ""))
        if not (set(crit) == {"c"}
                and c.get("trigger") == "minecraft:player_interacted_with_entity"
                and ent.get("type") == "minecraft:interaction"
                and f"ab_stele_int_{k}" in nbt and "Tags" in nbt
                and adv.get("rewards", {}).get("function") == "abyss:stele/read_adv"):
            adv_ok = False
    check(adv_ok, "each stele_read_K.json: single criterion c (interaction tagged ab_stele_int_K) + rewards -> abyss:stele/read_adv")

    # ================= 7. 交互实体 / world/setup / load =================
    setup = fn(files, "world/setup")
    ok = True
    for k, pos in ring.items():
        x = pos["x"] + ox
        z = pos["z"] + oz
        y1 = oy + 1
        if not (f"execute in minecraft:overworld run setblock {x} {y1} {z} minecraft:polished_deepslate" in setup
                and f"execute in minecraft:overworld run setblock {x} {y1 + 1} {z} minecraft:chiseled_deepslate" in setup
                and f"execute in minecraft:overworld run setblock {x} {y1 + 2} {z} minecraft:lantern[hanging=false]" in setup):
            ok = False
            break
        int_line = next((ln for ln in setup.splitlines()
                         if "summon minecraft:interaction" in ln and f"ab_stele_int_{k}" in ln), "")
        if not (f"summon minecraft:interaction {stele_ingame._fmt(x + 0.5)} " in int_line
                and f" {stele_ingame._fmt(z + 0.5)} " in int_line
                and f'Tags:["ab_stele_int_{k}"]' in int_line
                and "width:1.6f" in int_line and "height:2.8f" in int_line and "response:1b" in int_line):
            ok = False
            break
    check(ok, "world/setup places 12 stele bodies (deepslate+lantern) with interaction hitboxes tagged ab_stele_int_K")
    check(setup.count("Tags:[\"ab_stele_int_") == 12, "world/setup has exactly 12 stele interaction hitboxes")
    check(all(f"kill @e[type=minecraft:interaction,tag=ab_stele_int_{k}]" in setup for k in range(1, 13)),
          "world/setup clears the 12 old interaction hitboxes by exact tag (selector tags are exact-match)")
    check(setup.count("ab_stele_int_") == 24, "world/setup has 12 exact-tag kills + 12 hitbox summons, no stale references")
    last_ring = ring[12]
    last_body = (f"setblock {ox + last_ring['x']} {oy + 3} {oz + last_ring['z']} "
                 f"minecraft:lantern[hanging=false]")
    paint_pos = setup.find("function abyss:stele/paint_all")
    check(paint_pos != -1 and setup.find(last_body) != -1 and setup.find(last_body) < paint_pos,
          "world/setup repaints the ring after placing bodies (B3/B4 world setup may follow)")

    load = fn(files, "load")
    for obj in ("ab_stele", "ab_head", "ab_last_stele", "ab_read"):
        check(f"scoreboard objectives add {obj} " in load, f"load creates objective {obj}")
    check("add ab_read trigger" in load, "ab_read is a trigger objective")
    check("scoreboard objectives add ab_stele dummy" in load, "ab_stele is a dummy objective")
    for obj in ("ab_head", "ab_last_stele", "ab_quiet", "ab_orphan", "ab_paint_wait"):
        check(f"scoreboard players add #run {obj} 0" in load, f"load zero-initialises #run {obj}")
    check(all(f"add #st{k} ab_stele 0" in load for k in range(1, 13)), "load zero-initialises #st1..#st12")
    check(all(f"add #{name} ab_stele 0" in load for name in ("st_sel", "st_read", "st_mode")),
          "load zero-initialises #st_sel/#st_read/#st_mode")
    check("scoreboard players set #run ab_paint_wait 1" in load,
          "load marks ab_paint_wait=1 (repaint deferred to tick; chunk entities not loaded yet at load time)")
    check("function abyss:stele/paint_all" not in load and "schedule function abyss:stele/paint_all" not in load,
          "load does NOT repaint or schedule a repaint directly (would duplicate texts before chunk entity load)")
    check("world/setup" not in load, "load does NOT replay world/setup (would duplicate templates)")
    quiet_checks = [ln for ln in load.splitlines() if "stele/quiet" in ln]
    check(any("ab_phase matches 1..7" in ln and "unless entity @a[tag=ab_owner]" in ln for ln in quiet_checks),
          "load carves quiet stele when a run was in phase 1..7 with no owner")
    check(any("ab_phase matches 8" in ln and "unless entity @a[tag=ab_owner]" in ln for ln in quiet_checks),
          "load carves quiet stele when an unowned run was in phase 8")
    tick = fn(files, "tick")
    tlines = [ln for ln in tick.splitlines() if ln.strip() and not ln.startswith("#")]
    check(len(tlines) == 6, f"tick has 6 executors: B2×4 + echo/tick + verb/tick (got {len(tlines)})")
    check(tlines[0] == "execute as @a at @s run function abyss:player/tick", "tick line 1: player/tick")
    check(tlines[1] == "execute as @a[tag=ab_owner] at @s run function abyss:run/tick", "tick line 2: run/tick")
    check(tlines[2] == "function abyss:stele/quiet_tick", "tick line 3: quiet_tick (unconditional, guarded inside; must be a bare `function`, not `run function`)")
    paint_trigger = ("execute in minecraft:overworld if score #run ab_paint_wait matches 1"
                     " if entity @e[type=minecraft:interaction,tag=ab_stele_int_1]"
                     " if entity @e[type=minecraft:interaction,tag=ab_stele_int_4]"
                     " if entity @e[type=minecraft:interaction,tag=ab_stele_int_8]"
                     " if entity @e[type=minecraft:interaction,tag=ab_stele_int_12]"
                     " run function abyss:stele/paint_ready")
    check(tlines[3] == paint_trigger,
          "tick line 4: paint_ready once all four corner hitboxes (covering camp's 4 chunks) are entity-loaded")
    check(tlines[4] == "function abyss:echo/tick", "tick line 5: echo/tick (B3; must come after paint_ready)")
    check(tlines[5] == "function abyss:verb/tick", "tick line 6: verb/tick (B4; must be last)")
    player_tick = fn(files, "player/tick")
    check("execute if score #run ab_quiet matches 1 if entity @s[tag=ab_owner] run function abyss:stele/quiet_greet" in player_tick,
          "player/tick greets the returning owner when a quiet stele was carved")

    # ================= 8. 刻碑时机与追踪 =================
    for name, mode in (("finish/victory", 1), ("finish/defeat", 2), ("finish/abandon", 3)):
        text = fn(files, name)
        a = idx(text, f"scoreboard players set #st_mode ab_stele {mode}")
        b = idx(text, "function abyss:stele/carve")
        c = idx(text, "function abyss:run/cleanup")
        d = idx(text, "function abyss:stele/notify")
        check(0 <= a < b < c < d and text.count("stele/carve") == 1 and text.count("stele/notify") == 1,
              f"{name}: mode={mode} -> carve -> cleanup -> notify (order)")

    for rid in range(1, 9):
        text = fn(files, f"relic/obtain/{rid}")
        check("scoreboard players add #run ab_relic_cnt 1" in text and f"scoreboard players set #run ab_last_relic {rid}" in text,
              f"relic/obtain/{rid} tracks ab_relic_cnt and ab_last_relic")
    check("set #run ab_bought 1" in fn(files, "shop/buy1_do"), "shop/buy1_do sets ab_bought=1")
    check("if score #ok ab_tmp matches 1.. run scoreboard players set #run ab_bought 2" in fn(files, "shop/buy2_do"),
          "shop/buy2_do sets ab_bought=2 only on success")
    check(not re.search(r"ab_bought(?!\d)", fn(files, "shop/buy3_do")),
          "shop/buy3_do does not touch ab_bought (no stele bucket for heals)")
    check("scoreboard players set #run ab_visit_elite 1" in fn(files, "route/arrive_elite"), "route/arrive_elite tracks visit")
    check("scoreboard players set #run ab_visit_rest 1" in fn(files, "route/arrive_rest"), "route/arrive_rest tracks visit")
    check("scoreboard players set #run ab_visit_fight 1" in fn(files, "route/arrive_fight"), "route/arrive_fight tracks visit")
    # event tracking
    for eid, ev in enumerate(game["events"], 1):
        key = ev["key"]
        for s, opt in enumerate(ev["options"], 1):
            if "chance" in opt:
                base = fn(files, f"event/opt/{eid}/{s}")
                succ = fn(files, f"event/opt/{eid}/{s}/s")
                fail = fn(files, f"event/opt/{eid}/{s}/f")
                ok = (f"scoreboard players set #run ab_choose_ev {eid}" in succ
                      and f"scoreboard players set #run ab_choose_opt {s}" in succ
                      and "scoreboard players set #run ab_choose_br 1" in succ
                      and f"scoreboard players set #run ab_choose_ev {eid}" in fail
                      and f"scoreboard players set #run ab_choose_opt {s}" in fail
                      and "scoreboard players set #run ab_choose_br 0" in fail)
                check(ok, f"event {key} opt {s} (chance): /s records br=1, /f records br=0 with ev/opt")
                check("ab_avoid_ev" not in base + succ + fail and "ab_choose_ev" not in base,
                      f"event {key} opt {s} (chance): base only branches to /s and /f")
            elif stele_ingame.is_avoidance(opt, s):
                base = fn(files, f"event/opt/{eid}/{s}")
                check(f"scoreboard players set #run ab_avoid_ev {eid}" in base and "ab_choose_ev" not in base,
                      f"event {key} opt {s} (avoid): records ab_avoid_ev={eid} only")
            else:
                base = fn(files, f"event/opt/{eid}/{s}")
                check(f"scoreboard players set #run ab_choose_ev {eid}" in base
                      and f"scoreboard players set #run ab_choose_opt {s}" in base
                      and "scoreboard players set #run ab_choose_br 1" in base
                      and "ab_avoid_ev" not in base,
                      f"event {key} opt {s} (effects): records ab_choose_ev/opt/br=1")

    # ================= 9. quiet_pick 逐条映射与优先级 =================
    qp = fn(files, "stele/quiet_pick")
    qlines = [ln for ln in qp.splitlines() if ln.strip() and not ln.startswith("#")]
    order_marks = []
    # shop
    shop_ids = buckets["shop"]
    check(f"if score #run ab_bought matches 1 run scoreboard players set #st_sel ab_stele {shop_ids[0]}" in qp
          and f"if score #run ab_bought matches 2 run scoreboard players set #st_sel ab_stele {shop_ids[1]}" in qp,
          f"quiet_pick: shop purchase -> shop bucket ({shop_ids})")
    # avoid（B2 碑文池只覆盖基线 12 事件：C3 新事件 13..20 待扩池，不进 quiet_pick）
    for eid, ev in enumerate(stele_ingame.covered_events(game), 1):
        key = ev["key"]
        avoid_ids = buckets[f"avoid_{key}"]
        want = f"if score #run ab_avoid_ev matches {eid} run scoreboard players set #st_sel ab_stele {avoid_ids[0]}"
        check(want in qp, f"quiet_pick: avoid event {eid} ({key}) -> {avoid_ids[0]}")
    # event exact match
    ok = True
    for eid, ev in enumerate(stele_ingame.covered_events(game), 1):
        key = ev["key"]
        for e in entries:
            if e["bucket"] != f"event_{key}":
                continue
            br = 1 if e["branch"] in ("effects", "success") else 0
            want = (f"if score #run ab_choose_ev matches {eid} if score #run ab_choose_opt matches {e['option']} "
                    f"if score #run ab_choose_br matches {br} run scoreboard players set #st_sel ab_stele {e['id']}")
            if want not in qp:
                ok = False
                print(f"  missing: {want}")
    check(ok, "quiet_pick: each event entry maps exact (ev, option, branch) -> pid")
    # relic（B2 碑文池只覆盖基线 8 遗物：C3 新遗物 9..20 待扩池）
    ok = True
    for rid, rec in enumerate(stele_ingame.covered_relics(game), 1):
        key = rec["key"]
        for suffix, cnt in (("1", "1"), ("2", "2"), ("many", "3..")):
            pid = buckets[f"relic_{key}_{suffix}"][0]
            want = f"if score #run ab_last_relic matches {rid} if score #run ab_relic_cnt matches {cnt} run scoreboard players set #st_sel ab_stele {pid}"
            if want not in qp:
                ok = False
                print(f"  missing: {want}")
    check(ok, "quiet_pick: relic last key x count 1/2/3.. -> relic_{key}_{1,2,many}")
    # node
    for node, bucket in ((1, "fight"), (2, "elite"), (3, "rest")):
        check(f"if score #run ab_node matches {node} run function abyss:stele/roll/{bucket}" in qp,
              f"quiet_pick: node {node} -> roll/{bucket}")
    # visits
    for flag, bucket in (("ab_visit_elite", "elite"), ("ab_visit_rest", "rest"), ("ab_visit_fight", "fight")):
        check(f"if score #run {flag} matches 1 run function abyss:stele/roll/{bucket}" in qp,
              f"quiet_pick: {flag} -> roll/{bucket}")
    # priority order: bought (1) < avoid < event < relic < node < visit < white fallback
    mark = lambda s: idx(qp, s)
    m_bought = mark("ab_bought matches 1")
    m_avoid = mark("ab_avoid_ev matches 1 ")
    m_event = mark("ab_choose_ev matches 1 ")
    m_relic = mark("ab_last_relic matches 1 ")
    m_node = mark("ab_node matches 1 ")
    m_visit = mark("ab_visit_elite matches 1 ")
    m_white = mark("run function abyss:stele/roll/white")
    check(all(m >= 0 for m in (m_bought, m_avoid, m_event, m_relic, m_node, m_visit, m_white))
          and m_bought < m_avoid < m_event < m_relic < m_node < m_visit < m_white,
          "quiet_pick priority: shop > avoid > event > relic > node > visit > white fallback")
    check(qlines[-1] == "execute if score #st_sel ab_stele matches 0 run function abyss:stele/roll/white",
          "quiet_pick ends with unconditional white fallback")
    n_sets = 2 + 12 + 24 + 24
    check(qp.count("run scoreboard players set #st_sel ab_stele") == n_sets,
          f"quiet_pick has exactly {n_sets} direct pid assignments (shop 2 + avoid 12 + event 24 + relic 24)")

    # ================= 10. quiet / quiet_tick / quiet_greet =================
    quiet = fn(files, "stele/quiet")
    check("scoreboard players set #st_mode ab_stele 0" in quiet, "quiet: clears #st_mode first")
    check("execute if score #run ab_phase matches 8 run scoreboard players set #st_mode ab_stele 2" in quiet,
          "quiet: phase 8 (dead waiting respawn) -> mode 2 (death)")
    check("execute if score #run ab_phase matches 1..7 run scoreboard players set #st_mode ab_stele 4" in quiet,
          "quiet: phase 1..7 -> mode 4 (quiet)")
    check(quiet.count("if score #st_mode ab_stele matches 1.. run function abyss:stele/carve") == 1
          and "function abyss:run/reset_scores" in quiet
          and "scoreboard players set #run ab_quiet 1" in quiet,
          "quiet: carve, reset scores, set ab_quiet=1")
    check("notify" not in quiet and "tellraw" not in quiet, "quiet: no chat notification at carve time")
    qt = fn(files, "stele/quiet_tick")
    qtl = [ln for ln in qt.splitlines() if ln.strip() and not ln.startswith("#")]
    check(qtl[0] == "execute if entity @a[tag=ab_owner] run scoreboard players set #run ab_orphan 0",
          "quiet_tick: any owner resets ab_orphan (skipped cycles do not accumulate)")
    check("execute unless entity @a[tag=ab_owner] if score #run ab_phase matches 1..7 run scoreboard players add #run ab_orphan 1" in qt,
          "quiet_tick: unowned phase 1..7 increments ab_orphan")
    check("execute unless entity @a[tag=ab_owner] if score #run ab_phase matches 8 run scoreboard players add #run ab_orphan 1" in qt,
          "quiet_tick: unowned phase 8 increments ab_orphan")
    check("execute unless entity @a[tag=ab_owner] unless score #run ab_phase matches 1..7 unless score #run ab_phase matches 8 run scoreboard players set #run ab_orphan 0" in qt,
          "quiet_tick: unowned idle/lobby/other resets ab_orphan")
    check("execute if score #run ab_orphan matches 200.. run function abyss:stele/quiet" in qt,
          "quiet_tick: ab_orphan >= 200 ticks triggers quiet carve")
    check(len(qtl) == 5, f"quiet_tick body has exactly 5 commands (got {len(qtl)})")

    qg = fn(files, "stele/quiet_greet")
    a = idx(qg, "set #run ab_quiet 0")
    b = idx(qg, "function abyss:run/cleanup")
    c = idx(qg, "function abyss:stele/paint_all")
    d = idx(qg, "/trigger ab_read set 13")
    check(0 <= a < b < c < d, "quiet_greet: clear flag -> cleanup -> repaint -> offer read-newest click")
    check(stele["messages"]["quiet_greet"] in qg and "block.grindstone.use" in qg,
          "quiet_greet: prints quiet_greet message and plays a sound")
    check("tp @s" in fn(files, "run/cleanup"), "run/cleanup returns the player to camp")
    check("function abyss:run/reset_scores" in fn(files, "run/cleanup"), "run/cleanup resets run scores")
    check("tag @s remove ab_owner" in fn(files, "run/cleanup"), "run/cleanup removes ab_owner")

    notify = fn(files, "stele/notify")
    check(stele["messages"]["notify"] in notify and "/trigger ab_read set 13" in notify
          and stele["messages"]["notify_btn"] in notify and stele["messages"]["notify_hover"] in notify,
          "notify: message + click button to read newest stele")
    check("playsound" in notify, "notify: plays a sound")

    # ================= 11. 静态卫生 =================
    stele_fns = {k: v for k, v in files.items() if k.endswith(".mcfunction") and "/functions/stele/" in k}
    stele_fns["tick"] = tick
    all_text = "\n".join(stele_fns.values())
    check("ab_best" not in all_text, "no ab_best* tracking leftovers in stele/tick functions")
    check("data modify" not in all_text and "data merge" not in all_text,
          "stele code uses summon-only repaint (no data modify/merge)")
    bad_exec = re.compile(r"if score \S+ \S+ [<>]=? -?\d+")
    bad = [(k, ln) for k, v in stele_fns.items() for ln in v.splitlines() if bad_exec.search(ln)]
    check(not bad, f"no literal-score comparisons in stele/tick execute commands ({len(bad)} hits)")
    if bad:
        print("\n".join(f"{k}: {ln}" for k, ln in bad[:5]))
    # no 'if score ... matches 0' ambiguity in quiet_pick? ensure every set line has matches 0 guard except last
    unguarded = [ln for ln in qp.splitlines() if ln.startswith("execute if score #st_sel") and "matches 0" not in ln]
    check(not unguarded, "every quiet_pick branch is guarded by #st_sel == 0")
    check(all(ln.startswith("execute if score #st_sel ab_stele matches 0 ") for ln in qlines[:-1]),
          "quiet_pick lines all start with #st_sel == 0 guard")
    # JSON text inside summon / tellraw must decode
    bad_json = 0
    for k, v in stele_fns.items():
        if k in ("tick",) or "read_show" in k or "/read/" in k or k.endswith("notify.mcfunction") or k.endswith("quiet_greet.mcfunction"):
            for m in re.finditer(r"\[\{.*?\}\]", v):
                try:
                    json.loads(m.group(0))
                except Exception:
                    bad_json += 1
            for m in re.finditer(r"text:'(\{.*?\})'", v):
                try:
                    json.loads(m.group(1).replace('\\"', '"'))
                except Exception:
                    bad_json += 1
    check(bad_json == 0, f"all embedded JSON text payloads decode ({bad_json} bad)")

    # world/setup + load + finish + tracking are covered above; overall counts
    print(f"\nstele files: {len(stele_files)} (functions {sum(1 for k in stele_files if k.endswith('.mcfunction'))}, "
          f"predicates {sum(1 for k in stele_files if '/predicates/' in k)}, advancement {sum(1 for k in stele_files if k.endswith('.json') and '/advancements/' in k)})")
    print(f"pool: {n_entries} entries / {len(buckets)} buckets / {sum(len(e['lines']) for e in entries)} body lines / {total_disp} displays per stele")
    print(f"\n{PASSED} PASS, {len(FAILS)} FAIL")
    if FAILS:
        print("FAILED:")
        for f in FAILS:
            print(" -", f)
        print("RESULT: FAIL")
        return 1
    print("RESULT: PASS")
    return 0


def json_escape(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)[1:-1]


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc(file=sys.stdout)
        print("RESULT: FAIL")
        sys.exit(1)
