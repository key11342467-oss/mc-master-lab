# -*- coding: utf-8 -*-
"""《鲸落》数据包静态校验（不启服务器）：
JSON 合法性、load/tick 标签引用、function/predicate/advancement 引用可解析、
计分板目标在 load 中声明、mcfunction 无 BOM/CRLF/空行。
运行：python -X utf8 projects/whalefall/tests/test_pack_static.py
"""
from __future__ import annotations

import importlib.util
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
PACK = ROOT / "projects" / "whalefall" / "pack"
_spec = importlib.util.spec_from_file_location("wf_build", ROOT / "projects" / "whalefall" / "tools" / "build.py")
wfbuild = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(wfbuild)

FAILS: list[str] = []
PASSES = 0


def ok(cond: bool, msg: str) -> None:
    global PASSES
    if cond:
        PASSES += 1
        print(f"[PASS] {msg}")
    else:
        FAILS.append(msg)
        print(f"[FAIL] {msg}")


def all_files() -> list[pathlib.Path]:
    return [p for p in PACK.rglob("*") if p.is_file()]


def main() -> int:
    files = all_files()
    mcmeta = json.loads((PACK / "pack.mcmeta").read_text(encoding="utf-8"))
    ok(mcmeta.get("pack", {}).get("pack_format") == 15, "pack.mcmeta pack_format=15（1.20.1）")

    # JSON 全部可解析
    jsons = [p for p in files if p.suffix == ".json"]
    bad_json = []
    for p in jsons:
        try:
            json.loads(p.read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            bad_json.append(f"{p}: {e}")
    ok(not bad_json, f"{len(jsons)} 个 JSON 均可解析" + (f"：{bad_json[:2]}" if bad_json else ""))

    # 函数与标签
    funcs: dict[str, pathlib.Path] = {}
    predicates: set[str] = set()
    advancements: set[str] = set()
    data_dir = (PACK / "data").resolve()
    for p in files:
        if data_dir not in p.resolve().parents:
            continue
        rel = p.resolve().relative_to(data_dir).as_posix()
        m = re.match(r"([^/]+)/functions/(.+)\.mcfunction$", rel)
        if m:
            funcs[f"{m.group(1)}:{m.group(2)}"] = p
        m = re.match(r"([^/]+)/predicates/(.+)\.json$", rel)
        if m:
            predicates.add(f"{m.group(1)}:{m.group(2)}")
        m = re.match(r"([^/]+)/advancements/(.+)\.json$", rel)
        if m:
            advancements.add(f"{m.group(1)}:{m.group(2)}")

    for tag_name in ("load", "tick"):
        tag = json.loads((PACK / f"data/minecraft/tags/functions/{tag_name}.json").read_text(encoding="utf-8"))
        refs = tag.get("values", [])
        ok(bool(refs), f"minecraft:{tag_name} 标签非空")
        for r in refs:
            name = r.lstrip("#") if isinstance(r, str) else r.get("id", "").lstrip("#")
            if r.startswith("#") if isinstance(r, str) else False:
                continue
            ok(name in funcs, f"minecraft:{tag_name} 引用存在：{r}")

    # 逐文件扫描引用 & 格式
    fn_re = re.compile(r"\bfunction\s+(#?)([a-z0-9_.-]+):([a-z0-9_./-]+)")
    pred_re = re.compile(r"\b(?:if|unless) predicate\s+([a-z0-9_.-]+):([a-z0-9_./-]+)")
    adv_re = re.compile(r"\badvancement grant \S+ \S+\s+([a-z0-9_.-]+):([a-z0-9_./-]+)")
    bad_refs: list[str] = []
    bad_fmt: list[str] = []
    for name, p in funcs.items():
        raw = p.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            bad_fmt.append(f"{name}: BOM")
        text = raw.decode("utf-8")
        if "\r" in text:
            bad_fmt.append(f"{name}: CRLF")
        if not text.strip():
            bad_fmt.append(f"{name}: 空")
        for m in fn_re.finditer(text):
            if m.group(1) == "#":
                continue
            ref = f"{m.group(2)}:{m.group(3)}"
            if ref not in funcs:
                bad_refs.append(f"{name} -> function {ref}")
        for m in pred_re.finditer(text):
            ref = f"{m.group(1)}:{m.group(2)}"
            if ref not in predicates:
                bad_refs.append(f"{name} -> predicate {ref}")
        for m in adv_re.finditer(text):
            ref = f"{m.group(1)}:{m.group(2)}"
            if ref not in advancements:
                bad_refs.append(f"{name} -> advancement {ref}")
    ok(not bad_refs, f"函数/谓词/进度引用全部可解析（{len(funcs)} 函数、{len(predicates)} 谓词、{len(advancements)} 进度）"
       + (f"：{bad_refs[:3]}" if bad_refs else ""))
    ok(not bad_fmt, "mcfunction 无 BOM/CRLF/空文件" + (f"：{bad_fmt[:3]}" if bad_fmt else ""))

    # 计分板目标声明
    load_text = funcs["wf:load"].read_text(encoding="utf-8")
    defined = set(re.findall(r"scoreboard objectives add (\S+)", load_text))
    obj_re = [
        re.compile(r"scoreboard players (?:set|add|remove|enable|get|reset) \S+ (\S+)"),
        re.compile(r"scoreboard players operation \S+ (\S+) \S+ \S+ (\S+)"),
        re.compile(r"score \S+ (\S+)"),
        re.compile(r"scoreboard objectives (?:setdisplay \S+) (\S+)"),
    ]
    used: set[str] = set()
    for p in funcs.values():
        for line in p.read_text(encoding="utf-8").splitlines():
            for rx in obj_re[:3]:
                for m in rx.finditer(line):
                    for g in m.groups():
                        if g.startswith("wf_"):
                            used.add(g)
    missing_obj = sorted(used - defined)
    ok(bool(defined) and not missing_obj, f"计分板目标全部在 load 声明（声明 {len(defined)} 个、用到 {len(used)} 个）"
       + (f"，缺：{missing_obj}" if missing_obj else ""))

    # 计分板显示（侧边栏）目标存在
    all_text = "\n".join(p.read_text(encoding="utf-8") for p in funcs.values())
    disp = re.findall(r"scoreboard objectives (?:setdisplay \S+|modify \S+ displayName) (\S+)", all_text)
    unknown_disp = [d for d in disp if d not in defined]
    ok(not unknown_disp, "setdisplay/modify 引用的目标均已声明" + (f"：{unknown_disp}" if unknown_disp else ""))

    # tellraw 分数组件 / clickEvent /trigger 引用的目标必须声明
    score_objs = set(re.findall(r'"objective"\s*:\s*"([^"]+)"', all_text))
    trigger_objs = set(re.findall(r"/trigger\s+([a-z0-9_]+)", all_text))
    unknown_refs = sorted((score_objs | trigger_objs) - defined)
    ok(
        not unknown_refs and bool(score_objs) and bool(trigger_objs),
        f"tellraw score / clickEvent /trigger 引用目标均已声明（{len(score_objs)} 个 score 目标、{len(trigger_objs)} 个 trigger）"
        + (f"，未声明：{unknown_refs}" if unknown_refs else ""),
    )

    # 原版箱子表覆盖：原池保留 + 末尾追加一张残片池（概率/rolls/NBT 与 build.SHARD_TABLES 一致）
    loot_dir = PACK / "data" / "minecraft" / "loot_tables" / "chests"
    vanilla_dir = ROOT / "projects" / "whalefall" / "vanilla" / "loot_tables" / "chests"
    loot_problems: list[str] = []
    for table_name, chance in wfbuild.SHARD_TABLES.items():
        lp, vp = loot_dir / f"{table_name}.json", vanilla_dir / f"{table_name}.json"
        if not lp.exists() or not vp.exists():
            loot_problems.append(f"{table_name}: 缺文件")
            continue
        cur = json.loads(lp.read_text(encoding="utf-8"))
        van = json.loads(vp.read_text(encoding="utf-8"))
        cur_pools, van_pools = cur.get("pools", []), van.get("pools", [])
        if cur_pools[: len(van_pools)] != van_pools:
            loot_problems.append(f"{table_name}: 原版 pools 未原样保留")
        extra = cur_pools[len(van_pools):]
        if len(extra) != 1:
            loot_problems.append(f"{table_name}: 追加池数量={len(extra)}")
            continue
        pool = extra[0]
        entries = [
            e for e in pool.get("entries", [])
            if e.get("name") == "minecraft:prismarine_crystals"
            and any(
                fn.get("function") == "minecraft:set_nbt" and fn.get("tag") == wfbuild.SHARD_TAG
                for fn in e.get("functions", [])
            )
        ]
        if len(entries) != 1:
            loot_problems.append(f"{table_name}: 残片条目={len(entries)}")
        conds = [c for c in pool.get("conditions", []) if c.get("condition") == "minecraft:random_chance"]
        if not conds or abs(float(conds[0].get("chance", -1)) - chance) > 1e-9:
            loot_problems.append(f"{table_name}: chance={conds[0].get('chance') if conds else None} 期望 {chance}")
        if pool.get("rolls") != 1:
            loot_problems.append(f"{table_name}: rolls={pool.get('rolls')}")
    ok(
        not loot_problems and len(wfbuild.SHARD_TABLES) == 4,
        f"{len(wfbuild.SHARD_TABLES)} 张原版箱子表：原版池保留 + 追加残片池（概率/rolls/NBT 与 build.SHARD_TABLES 一致）"
        + (f"：{loot_problems[:3]}" if loot_problems else ""),
    )

    # 0.3 潮痕材质包门禁：三件物品的 CustomModelData 必须一致，旧残片仍可计数（匹配串不带 CMD）
    cmd_problems: list[str] = []
    cmds = (wfbuild.SHARD_CMD, wfbuild.HORN_CMD, wfbuild.HEART_CMD)
    if cmds != (101, 102, 103):
        cmd_problems.append(f"CMD 常量={cmds}")
    request_text = funcs["wf:forge/request"].read_text(encoding="utf-8")
    do_text = funcs["wf:forge/do"].read_text(encoding="utf-8")
    win_text = funcs["wf:boss/win"].read_text(encoding="utf-8")
    if "CustomModelData" in request_text:
        cmd_problems.append("forge/request 的计数/消耗命令带了 CMD，会漏掉 0.2 旧残片")
    if f"run clear @s {wfbuild.SHARD_MATCH} 0" not in request_text:
        cmd_problems.append("forge/request 未用 SHARD_MATCH 计数")
    if f"clear @s {wfbuild.SHARD_MATCH} 4" not in do_text:
        cmd_problems.append("forge/do 未用 SHARD_MATCH 消耗")
    for label, text, cmd, item_key in (
        ("forge/do", do_text, wfbuild.HORN_CMD, "minecraft:goat_horn"),
        ("boss/win", win_text, wfbuild.HEART_CMD, "minecraft:heart_of_the_sea"),
    ):
        if f"give @s {item_key}" not in text or f"CustomModelData:{cmd}" not in text:
            cmd_problems.append(f"{label}: 发放命令缺 CustomModelData:{cmd}")
    ok(
        not cmd_problems,
        "潮痕 CMD：残片 101 / 号角 102 / 鲸灵之心 103 写入数据包；锻造计数兼容旧残片"
        + (f"：{cmd_problems}" if cmd_problems else ""),
    )

    # 新岸落点清理：spreadplayers 会贴到草丛/花/雪层上，脚头两格必须是空气，否则下一次落潮会被“请站在开阔处”拒绝
    after_lines = funcs["wf:ritual/after_respawn"].read_text(encoding="utf-8").splitlines()
    spread_idx = next((i for i, line in enumerate(after_lines) if "spreadplayers" in line), -1)
    clear_line = "execute at @s run fill ~ ~ ~ ~ ~1 ~ air"
    clear_idx = after_lines.index(clear_line) if clear_line in after_lines else -1
    spawn_idx = next((i for i, line in enumerate(after_lines) if "spawnpoint @s ~ ~ ~" in line), -1)
    ok(
        spread_idx >= 0 and spawn_idx >= 0 and spread_idx < clear_idx < spawn_idx,
        "新岸落点清理：after_respawn 在 spreadplayers 之后、spawnpoint 之前把脚/头两格清成空气",
    )

    print(f"\nRESULT: {'PASS' if not FAILS else 'FAIL'}  {PASSES} passed, {len(FAILS)} failed")
    return 0 if not FAILS else 1


if __name__ == "__main__":
    sys.exit(main())
