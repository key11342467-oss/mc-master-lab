#!/usr/bin/env python3
"""Offline invariant tests for C2 (卷三 31 zone templates + 3 themes + layout/forceload).

Run:  python projects/bounty-abyss/tests/test_gen_world.py

Covers:
  * canonical 31 = camp 1 + 3 acts x 10 rooms; exact C1 nine-zone dimensions;
    three distinct theme palettes; open-top vs closed shells;
  * playable contract (centre / 8 spawns / boss spawn/pocket / 3x3 gates /
    touchstone + slipstone + stele anchors) and static source water;
  * determinism (write_zones byte-identical), NBT round-trip, --check CLI;
  * three-act world layout & forceload inventory (31 regions, 200 zone chunks,
    legacy 44 chunks, combined 244 <= 256, no overlaps), game.json sync;
  * pack wiring: world/zones_* functions, old world/setup 291 lines and legacy
    runtime untouched (compat layer for old e2e);
  * negative mutations caught by the self-check / world validation.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
TOOLS = PROJECT / "tools"
sys.path.insert(0, str(TOOLS))
import gen_world as gw  # noqa: E402

spec = importlib.util.spec_from_file_location("abyss_build_c2", TOOLS / "build.py")
mod = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(mod)

GAME = json.loads((PROJECT / "game.json").read_text(encoding="utf-8"))
FAILS: list[str] = []


def check(cond: bool, label: str) -> None:
    print(("PASS: " if cond else "FAIL: ") + label)
    if not cond:
        FAILS.append(label)


C1_SIZES = {
    (1, "A"): (27, 16, 27), (1, "B"): (35, 7, 35), (1, "C"): (25, 18, 25),
    (2, "A"): (21, 18, 41), (2, "B"): (31, 13, 31), (2, "C"): (31, 11, 31),
    (3, "A"): (41, 5, 41), (3, "B"): (35, 14, 35), (3, "C"): (37, 7, 37),
}
OPEN_TOP_EXPECTED = {
    "camp", "act1/combat_c", "act1/elite", "act1/boss",
    "act2/combat_c", "act2/elite", "act2/boss",
    "act3/entrance", "act3/combat_a", "act3/rest", "act3/fork",
    "act3/combat_b", "act3/event", "act3/shop", "act3/combat_c",
    "act3/elite", "act3/boss",
}


def main() -> int:
    t0 = time.time()
    # ------------------------------------------------------------------ 1. manifest
    expected_ids = ["camp"] + [f"act{a}/{r}" for a in (1, 2, 3) for r in gw.ZONE_ROOMS]
    check(list(gw.ZONE_TEMPLATES) == expected_ids and len(gw.ZONE_TEMPLATES) == 31
          and len(set(gw.ZONE_TEMPLATES)) == 31,
          "31 canonical templates = camp + 3 acts x 10 rooms (unique)")
    check(len(gw.ROOM_ORDER) == 10 and gw.ROOM_SIZE == (27, 8, 27)
          and len(GAME["world"]["rooms"]) == 10,
          "legacy 10-room runtime contract (ROOM_ORDER / ROOM_SIZE / world.rooms) untouched")
    zone_meta = GAME["world"]["zones"]
    check(zone_meta == gw.zone_world_config(),
          "game.json world.zones == gen_world.zone_world_config()")
    check(zone_meta["runtime_wired"] is False and zone_meta["staging"]["runtime_wired"] is False,
          "new zones staging is offline/not wired into legacy runtime")
    check(zone_meta["camp"]["template"] == "abyss:zones/camp"
          and list(zone_meta["acts"]) == ["1", "2", "3"]
          and all(sorted(zone_meta["acts"][str(a)]["rooms"]) == sorted(gw.ZONE_ROOMS) for a in (1, 2, 3)),
          "world.zones has camp + 3 acts x 10 rooms")

    # ------------------------------------------------------------------ 2. templates
    hashes: dict[str, str] = {}
    sizes_seen: dict[str, tuple[int, int, int]] = {}
    theme_counts: dict[int, dict[str, int]] = {1: {}, 2: {}, 3: {}}
    top_layers: dict[str, int] = {}
    water_templates: list[str] = []
    contract_bad: list[str] = []
    signature_bad: list[str] = []
    for tid in gw.ZONE_TEMPLATES:
        sp = gw.zone_spec(tid)
        size = tuple(sp["size"])
        sizes_seen[tid] = size
        room = gw.build_zone_template(tid)
        probs = gw.verify_zone_template(tid, room)
        if probs:
            check(False, f"zone {tid}: self-check PASS (got {len(probs)} problems: {probs[:2]})")
            continue
        data = room.to_gzip()
        hashes[tid] = hashlib.sha256(data).hexdigest()
        # determinism: fresh rebuild identical bytes
        if gw.build_zone_template(tid).to_gzip() != data:
            check(False, f"zone {tid}: deterministic rebuild bytes")
        # C1 dimensions / themes / open-top
        if sp["act"]:
            want = C1_SIZES[(sp["act"], gw.ZONE_ROOM_ZONE[sp["room"]])]
            if size != want:
                contract_bad.append(f"{tid}: size {size} != {want}")
            if sp["theme"] != gw.ZONE_ACT_NAMES[sp["act"]]:
                contract_bad.append(f"{tid}: theme {sp['theme']}")
        if sp["open_top"] != (tid in OPEN_TOP_EXPECTED):
            contract_bad.append(f"{tid}: open_top {sp['open_top']}")
        sx, sy, sz = size
        cx, cz = sx // 2, sz // 2
        top_air = sum(1 for x in range(sx) for z in range(sz)
                      if gw._state(room, x, sy - 1, z)[0] == "air")
        top_layers[tid] = top_air
        if sp["open_top"] and (top_air < (sx * sz) // 2 or gw._state(room, cx, sy - 1, cz)[0] != "air"):
            contract_bad.append(f"{tid}: open-top top layer too solid/centre blocked")
        if not sp["open_top"] and (top_air != 0 or gw._state(room, cx, sy - 2, cz)[0] == "air"):
            contract_bad.append(f"{tid}: closed room roof/ceiling has air")
        # playable marker contract (independent sample)
        contract = gw.zone_contract(tid)
        if contract["center"] != [cx, 1, cz]:
            contract_bad.append(f"{tid}: centre {contract['center']}")
        if len(contract["spawn_points"]) != 8:
            contract_bad.append(f"{tid}: spawn count {len(contract['spawn_points'])}")
        if contract["boss_spawn"] != [cx, 1, cz + 7]:
            contract_bad.append(f"{tid}: boss_spawn {contract['boss_spawn']}")
        if set(contract["touchstones"]) != {"m", "l", "s", "r"}:
            contract_bad.append(f"{tid}: touchstone keys")
        if len(contract["slipstone"]["cells"]) != 4:
            contract_bad.append(f"{tid}: slipstone cells")
        if len(contract["stele_anchors"]) != (12 if tid == "camp" else 1):
            contract_bad.append(f"{tid}: stele anchors count")
        for x, y, z in gw.zone_playable_cells(tid):
            if gw._state(room, x, y, z)[0] != "air":
                contract_bad.append(f"{tid}: reserved {(x, y, z)} not air")
                break
        for x, z in gw.zone_slip_cells(sp):
            if gw._state(room, x, 0, z)[0] != "mossy_stone_bricks":
                contract_bad.append(f"{tid}: slip floor {(x, 0, z)}")
                break
        # gates: 3x3 iron bars on the border plane + lintel emitter
        for side in sp["gates"]:
            if side in ("n", "s"):
                z = 0 if side == "n" else sz - 1
                cells = [(x, y, z) for x in range(cx - 1, cx + 2) for y in (1, 2, 3)]
                lv = gw._state(room, cx, 4, z)
            else:
                x = 0 if side == "w" else sx - 1
                cells = [(x, y, z) for z in range(cz - 1, cz + 2) for y in (1, 2, 3)]
                lv = gw._state(room, x, 4, cz)
            if any(gw._state(room, *c)[0] != "iron_bars" for c in cells):
                contract_bad.append(f"{tid}: gate {side} bars")
            if gw._emission(*lv) <= 0:
                contract_bad.append(f"{tid}: gate {side} lintel lamp")
        # palette signature & theme distinctness
        counts = gw._block_counts(room)
        for block, need in gw.zone_signature_blocks(tid).items():
            if counts.get(block, 0) < need:
                signature_bad.append(f"{tid}: {block} {counts.get(block, 0)} < {need}")
        if sp["act"]:
            for block in gw.ZONE_THEME_BLOCKS[sp["act"]]:
                theme_counts[sp["act"]][block] = theme_counts[sp["act"]].get(block, 0) + counts.get(block, 0)
        # water projection and static check
        water = counts.get("water", 0)
        if water:
            water_templates.append(tid)
            if tid not in gw.ZONE_WATER_TEMPLATES:
                contract_bad.append(f"{tid}: water outside declared templates")
            for (x, y, z), sid in room._blocks.items():
                short, props = room._palette[sid]
                short = short.split(":", 1)[1]
                if short == "water":
                    if props.get("level") != "0" or gw._state(room, x, y - 1, z)[0] == "air":
                        contract_bad.append(f"{tid}: bad water source at {(x, y, z)}")
                        break
                    if any(gw._state(room, x + dx, y, z + dz)[0] == "air"
                           for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                        contract_bad.append(f"{tid}: water has air neighbour at {(x, y, z)}")
                        break
    check(not contract_bad, f"31 templates: sizes/themes/open-top/markers/water contract ({contract_bad[:3]})")
    check(not signature_bad, f"31 templates: theme + zone signatures present ({signature_bad[:3]})")
    check(len(hashes) == 31 and len(set(hashes.values())) == 31,
          f"31 templates unique bytes/hashes (got {len(hashes)} hashes / {len(set(hashes.values()))} unique)")
    check(sorted(water_templates) == sorted(gw.ZONE_WATER_TEMPLATES),
          f"water only in 井院 + 停滞水域 templates ({len(water_templates)} templates)")
    check(all(len(sizes_seen[t]) == 3 for t in gw.ZONE_TEMPLATES)
          and len({sizes_seen[t] for t in gw.ZONE_TEMPLATES if t != "camp"}) == 9,
          "9 distinct C1 zone dimensions across 30 act templates (camp has its own)")
    # three themes must differ in signature blocks and all occur
    check(set(gw.ZONE_THEME_BLOCKS[1]) != set(gw.ZONE_THEME_BLOCKS[2])
          and set(gw.ZONE_THEME_BLOCKS[2]) != set(gw.ZONE_THEME_BLOCKS[3])
          and set(gw.ZONE_THEME_BLOCKS[1]) != set(gw.ZONE_THEME_BLOCKS[3]),
          "three act themes have distinct signature block sets")
    check(all(all(theme_counts[a].get(b, 0) > 0 for b in gw.ZONE_THEME_BLOCKS[a]) for a in (1, 2, 3)),
          "all three theme signature sets occur in their act templates")
    check(sum(1 for t in gw.ZONE_TEMPLATES if gw.zone_spec(t)["open_top"]) == 17
          and sum(1 for t in gw.ZONE_TEMPLATES if not gw.zone_spec(t)["open_top"]) == 14,
          "17 open-top templates (camp/well/bowl/act3) + 14 closed templates")

    # ------------------------------------------------------------------ 3. write_zones determinism
    with tempfile.TemporaryDirectory(prefix="ab-c2-zones-") as td:
        td_path = Path(td)
        t_w = time.time()
        written = gw.write_zones(td_path)
        elapsed_w = time.time() - t_w
        files = sorted(p.relative_to(td_path).as_posix() for p in td_path.rglob("*.nbt"))
        want_files = sorted(f"{t}.nbt" for t in gw.ZONE_TEMPLATES)
        check(len(written) == 31 and files == want_files,
              f"write_zones writes exactly 31 NBT with canonical ids ({len(files)} files, {elapsed_w:.1f}s)")
        check(all(written[t] == (td_path / f"{t}.nbt").stat().st_size for t in gw.ZONE_TEMPLATES),
              "write_zones sizes match files")
        # negative: mutate one gate bar -> verify must fail
        bad_room = gw.build_zone_template("act1/entrance")
        sx, sy, sz = gw.zone_spec("act1/entrance")["size"]
        cx, cz = sx // 2, sz // 2
        bad_room.set_block(cx, 1, 0, "air")
        check(bool(gw.verify_zone_template("act1/entrance", bad_room)),
              "negative: missing gate bar is caught by verify_zone_template")
        bad_room2 = gw.build_zone_template("act3/combat_c")
        sp2 = gw.zone_spec("act3/combat_c")
        bad_room2.set_block(9, 1, 9, "air")  # water interior -> air neighbour leak
        check(bool(gw.verify_zone_template("act3/combat_c", bad_room2)),
              "negative: breached static pool is caught by verify_zone_template")

    # ------------------------------------------------------------------ 4. layout / forceload
    check(zone_meta["forceload_chunks_total"] == 200
          and zone_meta["camp"]["chunks"] == 4
          and [zone_meta["acts"][str(a)]["forceload_chunks"] for a in (1, 2, 3)] == [60, 46, 90]
          and zone_meta["legacy_compat"]["legacy_forceload_chunks"] == 44
          and zone_meta["legacy_compat"]["combined_forceload_chunks"] == 244
          and zone_meta["forceload_limit_per_dim"] == 256 and 244 <= 256,
          "forceload inventory: 31 regions / 200 zone chunks + 44 legacy = 244 <= 256")
    check(len(zone_meta["forceload_regions"]) == 31,
          "31 per-room forceload regions (camp + 30 act rooms)")
    all_chunks: set[tuple[int, int]] = set()
    zone_boxes: list[tuple[str, int, int, int, int]] = []
    layout_bad: list[str] = []
    for label, entry in [("camp", zone_meta["camp"])] + [
            (f"act{a}.{r}", zone_meta["acts"][str(a)]["rooms"][r])
            for a in (1, 2, 3) for r in gw.ZONE_ROOMS]:
        ox, oy, oz = entry["origin"]
        sx, _sy, sz = entry["size"]
        if ox % 16 or oz % 16 or oy != 251:
            layout_bad.append(f"{label}: origin {entry['origin']} not chunk-aligned/floor_y")
        if entry["template"] != f"abyss:zones/{label.replace('.', '/')}":
            layout_bad.append(f"{label}: template {entry['template']}")
        x1, z1, x2, z2 = entry["forceload"]
        w = (x2 - x1) // 16 + 1
        d = (z2 - z1) // 16 + 1
        if entry["chunks"] != w * d:
            layout_bad.append(f"{label}: chunks {entry['chunks']} != {w}x{d}")
        if x2 < ox + sx - 1 or z2 < oz + sz - 1:
            layout_bad.append(f"{label}: forceload box too small")
        for cx_ in range(x1 // 16, x2 // 16 + 1):
            for cz_ in range(z1 // 16, z2 // 16 + 1):
                if (cx_, cz_) in all_chunks:
                    layout_bad.append(f"{label}: duplicate chunk {(cx_, cz_)}")
                all_chunks.add((cx_, cz_))
        zone_boxes.append((label, ox, ox + sx, oz, oz + sz))
    for i, a in enumerate(zone_boxes):
        for b in zone_boxes[i + 1:]:
            if a[1] < b[2] and b[1] < a[2] and a[3] < b[4] and b[3] < a[4]:
                layout_bad.append(f"zones {a[0]} and {b[0]} overlap")
    legacy_boxes = []
    for name, (ox, oy, oz) in GAME["world"]["rooms"].items():
        legacy_boxes.append((name, ox, ox + 27, oz, oz + 27))
    for zb in zone_boxes:
        for lb in legacy_boxes:
            if zb[1] < lb[2] and lb[1] < zb[2] and zb[3] < lb[4] and lb[3] < zb[4]:
                layout_bad.append(f"zone {zb[0]} overlaps legacy {lb[0]}")
    check(not layout_bad, f"31 zones + legacy 10 rooms: chunk-aligned, no overlap, exact chunks ({layout_bad[:3]})")
    check(len(all_chunks) == 200 and zone_meta["forceload_regions"] == [
        e["forceload"] for e in [zone_meta["camp"]] + [
            zone_meta["acts"][str(a)]["rooms"][r] for a in (1, 2, 3) for r in gw.ZONE_ROOMS]],
        "unique zone chunks == 200 and forceload_regions list matches room boxes")
    # negative: stale world.zones rejected
    stale = json.loads(json.dumps(GAME["world"]))
    stale["zones"]["camp"]["origin"][0] += 16
    check(bool(gw.validate_world_config(stale)), "negative: stale/shifted world.zones rejected")

    # ------------------------------------------------------------------ 5. pack wiring
    files = mod.build_pack(GAME)
    funcs = sorted(k for k in files if k.endswith(".mcfunction"))
    check(len(funcs) == 1453 and len(files) == 1683,
          f"build_pack: 1453 functions / 1683 files "
          f"(1453 funcs + 172 preds + 55 adv + 3 meta; got {len(funcs)}/{len(files)})")
    fn = lambda name: files.get(f"data/abyss/functions/{name}.mcfunction", "")
    zones_setup = fn("world/zones_setup")
    zones_fl = fn("world/zones_forceload")
    zones_cleanup = fn("world/zones_cleanup")
    check(sum(1 for ln in zones_setup.splitlines()
              if "run place template abyss:zones/" in ln) == 31,
          "world/zones_setup places all 31 canonical templates")
    check(zones_setup.count("summon minecraft:marker") == 64
          and zones_setup.count('Tags:["ab_zone_gate"]') == 64,
          "world/zones_setup summons 64 zone gate markers (64 doorways)")
    check("forceload add" in zones_fl and sum(1 for ln in zones_fl.splitlines()
          if "forceload add" in ln) == 31,
          "world/zones_forceload has 31 forceload regions")
    fl_sum = 0
    for ln in zones_fl.splitlines():
        if "forceload add" not in ln:
            continue
        parts = ln.split("forceload add ", 1)[1].split()
        x1, z1, x2, z2 = (int(v) for v in parts)
        fl_sum += ((x2 - x1) // 16 + 1) * ((z2 - z1) // 16 + 1)
    check(fl_sum == 200, f"world/zones_forceload region chunks sum to 200 (got {fl_sum})")
    check("forceload remove" in zones_cleanup and sum(1 for ln in zones_cleanup.splitlines()
          if "forceload remove" in ln) == 31 and "ab_zone_gate" in zones_cleanup,
          "world/zones_cleanup removes 31 regions + zone gate markers")
    act_counts_ok = True
    for a in (1, 2, 3):
        body = fn(f"world/zones_act/{a}")
        places = [ln for ln in body.splitlines() if "run place template abyss:zones/" in ln]
        if len(places) != 10 or not all(f"abyss:zones/act{a}/" in ln for ln in places):
            act_counts_ok = False
    check(act_counts_ok, "world/zones_act/1..3 each place that act's 10 templates only")
    sync = fn("world/zones_sync_act")
    check(all(f"ab_act matches {a}" in sync and f"world/zones_act/{a}" in sync for a in (1, 2, 3)),
          "world/zones_sync_act dispatches #run ab_act 1/2/3 -> zones_act/N")
    # compat: legacy functions untouched in structure/count
    old_setup = fn("world/setup")
    check(len(old_setup.splitlines()) == 308
          and sum(1 for ln in old_setup.splitlines()
                  if "run place template abyss:rooms/" in ln) == 10
          and old_setup.count('Tags:["ab_gate"]') == 20,
          "legacy world/setup: 308 lines (291 + 5 C3-3 class-select + 3 C4 W1 codex + 3 C4 W3 daily + 6 C4 W2 ritual altars) / 10 rooms / 20 ab_gate markers")
    load = fn("load")
    check(sum(1 for ln in load.splitlines() if "forceload add" in ln) == 11
          and "abyss:zones/" not in load and "zones_setup" not in load,
          "legacy load unchanged: only arena + 10 room forceloads, no zone functions")
    check("abyss:zones/" not in fn("run/start") and "zones_sync_act" not in fn("run/start")
          and "zones_sync_act" not in fn("run/next_act"),
          "legacy run/start + run/next_act do NOT call new zones staging (old e2e compat)")
    check("gen_world.write_zones(out_dir / \"data\" / NS / \"structures\" / \"zones\")"
          in (TOOLS / "build.py").read_text(encoding="utf-8"),
          "build.py write_pack writes zones templates")
    check("word_altar/apply" in fn("run/start") and "word_altar/offer" in fn("word_altar/offer"),
          "B10 word_altar wiring still present")

    # ------------------------------------------------------------------ 6. CLI --check
    env = dict(**__import__("os").environ)
    env["PYTHONUTF8"] = "1"
    t_c = time.time()
    proc = subprocess.run([sys.executable, "-X", "utf8", str(TOOLS / "gen_world.py"), "--check"],
                          cwd=str(PROJECT.parent.parent), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=180, check=False)
    out = proc.stdout + proc.stderr
    check(proc.returncode == 0 and "CHECK: 10/10 rooms OK" in out
          and "CHECK: 31/31 zone templates OK" in out
          and "CHECK: 3/3 word-altar templates OK" in out
          and "WORLD-CONFIG: 10 legacy rooms + 31 zones" in out,
          f"gen_world.py --check exits 0 and reports 10/10 + 31/31 + 3/3 + world config ({time.time()-t_c:.1f}s)")
    check("ZONE act3/boss: OK" in out and "ZONE act1/entrance: OK" in out
          and "ZONE camp: OK" in out,
          "--check prints per-template OK lines across camp/act1/act3")

    print(f"\nC2: 31 zone templates | 31 unique hashes | write_zones {elapsed_w:.1f}s | total {time.time()-t0:.1f}s")
    print("RESULT:", "PASS" if not FAILS else f"FAIL ({len(FAILS)})")
    return 0 if not FAILS else 1


if __name__ == "__main__":
    raise SystemExit(main())
