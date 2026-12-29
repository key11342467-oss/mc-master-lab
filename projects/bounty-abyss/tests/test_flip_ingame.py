"""B6 九区里侧 · 离线验收（无服务器）。

覆盖：
  1. flip 配置正例：3 类 × 3 房（visual / light / block）、ops、changed 格数
  2. **独立模拟**：测试内按 game.json 的 ops 从 gen_world 模板重算 changed，与 flip_ingame 逐格对齐
  3. 不变式：保护格（触石 y=1 / 滑石 2×2 / 岔路裂纹）不动、空气格不增方块、kind 语义（light/block/visual）
  4. 文案：9 房 × 2 行、每房恰 1 个 {word} + 恰 1 个「里侧」、9 词变体渲染、textlint narrative、禁元词
  5. 生成物：9 个 flip/{r}（音效 + ops + 额外浮字）+ 81 个 flip/text/{r}/{w}（词版里侧浮字）
  6. 配置反例 30+：缺键 / 越界 / 非法块 / 保护格 / 空气格 / 零命中 / 无操作 / 文本 / 音效 / 风格 / kind 分布 …
  7. 静态护栏：命令白名单、NBT 括号平衡、JSON 可解析、--check/--json CLI

运行：python tests/test_flip_ingame.py
"""

from __future__ import annotations

import copy
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT / "tools"))

import confirm_ingame  # noqa: E402
import flip_ingame  # noqa: E402
import gen_world  # noqa: E402

spec = importlib.util.spec_from_file_location("abyss_build_b6", PROJECT / "tools" / "build.py")
mod = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(mod)

FAILS: list[str] = []
PASSED = 0
ROOMS = ("entrance", "combat_a", "combat_b", "fork", "elite", "rest", "event", "shop", "boss")
TMP_TEXTS = "tests/_tmp_flip_texts.json"

KINDS = {"entrance": "block", "combat_a": "light", "combat_b": "block", "fork": "visual", "elite": "light",
         "rest": "light", "event": "block", "shop": "visual", "boss": "visual"}
OPS = {"entrance": 1, "combat_a": 16, "combat_b": 5, "fork": 2, "elite": 1, "rest": 10, "event": 3, "shop": 2, "boss": 2}
CHANGED = {"entrance": 133, "combat_a": 16, "combat_b": 1127, "fork": 25, "elite": 8, "rest": 10, "event": 49,
           "shop": 2, "boss": 2}
EXTRAS = {"entrance": 0, "combat_a": 0, "combat_b": 0, "fork": 1, "elite": 0, "rest": 0, "event": 0, "shop": 2, "boss": 1}
WORDS = {1: "灯", 2: "门", 3: "影", 4: "火", 5: "石", 6: "水", 7: "字", 8: "风", 9: "归"}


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
    except Exception as exc:  # noqa: BLE001
        check(True, f"{label} (raised {type(exc).__name__})")
    else:
        check(False, f"{label} (expected a validation error, none raised)")


def balanced(nbt: str) -> bool:
    depth_curly = depth_square = 0
    in_str = False
    for ch in nbt:
        if in_str:
            if ch == "'":
                in_str = False
            continue
        if ch == "'":
            in_str = True
        elif ch == "{":
            depth_curly += 1
        elif ch == "}":
            depth_curly -= 1
        elif ch == "[":
            depth_square += 1
        elif ch == "]":
            depth_square -= 1
        if depth_curly < 0 or depth_square < 0:
            return False
    return depth_curly == 0 and depth_square == 0


def close(a: float, b: float) -> bool:
    return abs(a - b) < 1e-6


def norm_block(s: str) -> str:
    s = s.strip()
    if s.startswith("minecraft:"):
        s = s[len("minecraft:"):]
    if "[" not in s:
        return s
    base, rest = s.split("[", 1)
    states = {}
    for pair in rest.rstrip("]").split(","):
        if pair:
            k, v = pair.split("=", 1)
            states[k] = v
    return base + "[" + ",".join(f"{k}={states[k]}" for k in sorted(states)) + "]"


def split_full(full: str):
    if "[" not in full:
        return full, {}
    base, rest = full.split("[", 1)
    states = {}
    for pair in rest.rstrip("]").split(","):
        if pair:
            k, v = pair.split("=", 1)
            states[k] = v
    return base, states


def display_parts(line: str):
    m = re.match(r"^execute in minecraft:overworld run summon minecraft:text_display (\S+) (\S+) (\S+) (\{.*\})$", line)
    if not m:
        return None
    return float(m.group(1)), float(m.group(2)), float(m.group(3)), m.group(4)


def nbt_tags(nbt: str) -> list[str]:
    m = re.search(r"Tags:\[([^\]]*)\]", nbt)
    return re.findall(r'"([^"]*)"', m.group(1)) if m else []


def text_json(nbt: str):
    m = re.search(r"text:'(\{.*?\})',background:", nbt)
    return json.loads(m.group(1)) if m else None


def main() -> int:
    game = mod.load_game()
    ns = game["namespace"]
    cfg = game["flip"]
    raw_texts = json.loads((PROJECT / cfg["texts"]).read_text(encoding="utf-8"))
    origins = {room: tuple(int(v) for v in game["world"]["rooms"][room]) for room in ROOMS}
    words = confirm_ingame.load_words(game, PROJECT)["words"]

    def fl(files: dict, rel: str) -> list[str]:
        return files[f"data/{ns}/functions/{rel}.mcfunction"].splitlines()

    # ===================================================================== 1. 正例
    ctx = flip_ingame.validate_config(game, PROJECT)
    check(isinstance(ctx, dict) and ctx["ns"] == ns, "validate_config returns context")
    check(tuple(ctx["rooms"]) == ROOMS, "rooms = 9 run rooms in order")
    check(ctx["kinds"] == KINDS, f"kinds = 3 visual / 3 light / 3 block ({ctx['kinds']})")
    check({r: len(ctx["ops"][r]) for r in ROOMS} == OPS, f"ops per room match ({ {r: len(ctx['ops'][r]) for r in ROOMS} })")
    check({r: len(ctx["changed"][r]) for r in ROOMS} == CHANGED,
          f"changed cells per room match ({ {r: len(ctx['changed'][r]) for r in ROOMS} })")
    check({r: len(ctx["extras"][r]) for r in ROOMS} == EXTRAS, "extra text blocks per room match")
    TEXT_AT = {r: ((13.5, 4.35, 16.5) if r in ("rest", "shop") else (13.5, 4.35, 13.5)) for r in ROOMS}
    check(all(ctx["text_pos"][r] == TEXT_AT[r] for r in ROOMS),
          "text_at: rest/shop moved to z=16.5 (clear of B4 w-touch text at center), others center (13.5, 4.35, 13.5)")
    st = ctx["style"]
    check(st["colors"] == ["gold", "yellow"] and close(st["scale"], 0.92) and st["line_width"] == 200
          and close(st["view_range"], 24.0) and close(st["line_gap"], 0.30), f"style = {st}")
    ex = ctx["extra"]
    check(ex["color"] == "aqua" and close(ex["scale"], 1.1) and ex["line_width"] == 200
          and close(ex["view_range"], 24.0) and close(ex["line_gap"], 0.32), f"extra style = {ex}")
    check(all(ctx["sounds"][r] == {"id": "minecraft:block.beacon.power_select", "volume": 0.8, "pitch": 1.4}
              for r in ROOMS), "sound = beacon.power_select 0.8/1.4 for every room")
    check(flip_ingame.validate_config(game, PROJECT) == ctx, "validate_config is deterministic")
    check(ctx["words"] == WORDS, "words = 1灯 2门 3影 4火 5石 6水 7字 8风 9归")
    check(tuple(ctx["origins"]) == ROOMS and all(ctx["origins"][r] == origins[r] for r in ROOMS), "origins mirror world.rooms")

    # ---- 文案（flip_texts.json）
    check(raw_texts.get("schema") == 1 and tuple(raw_texts["texts"]) == ROOMS, "flip_texts: schema 1, 9 rooms in order")
    text_ok = True
    for room in ROOMS:
        raw = raw_texts["texts"][room]
        joined = "".join(raw)
        if not (len(raw) == 2 and joined.count("{word}") == 1 and joined.count("里侧") == 1):
            text_ok = False
            print(f"  [bad flip text] {room}: {raw}")
        for cid in range(1, 10):
            want = [ln.replace("{word}", WORDS[cid]) for ln in raw]
            if ctx["texts"][room]["rendered"][cid] != want:
                text_ok = False
            if not any(WORDS[cid] in ln for ln in want) or "◇" in "".join(want):
                text_ok = False
    check(text_ok, "every room: 2 lines, exactly one {word} + one 里侧; all 9 word variants rendered in ctx")
    bases = [ln for room in ROOMS for ln in ctx["texts"][room]["base"]]
    check(len(bases) == 18 and len(set(bases)) == 18, "18 base lines, all unique")

    # ===================================================================== 2. 独立模拟 + 不变式
    def overlay(room: str):
        anchors = game["verb"]["anchors"][room]
        verbs = game["verb"]["verbs"]
        out = {}
        for v in ("m", "l", "s", "r"):
            ax, az = anchors[v]
            out[(int(ax), 1, int(az))] = norm_block(verbs[v]["block"])
        px, pz = anchors["w"]
        wb = norm_block(verbs["w"]["block"])
        for dx in (0, 1):
            for dz in (0, 1):
                out[(int(px) + dx, 0, int(pz) + dz)] = wb
        return out

    def protect(room: str):
        anchors = game["verb"]["anchors"][room]
        prot = {(int(anchors[v][0]), 1, int(anchors[v][1])) for v in ("m", "l", "s", "r")}
        px, pz = anchors["w"]
        prot |= {(int(px) + dx, 0, int(pz) + dz) for dx in (0, 1) for dz in (0, 1)}
        if room == "fork":
            for group in game["echo"]["cracks"]["cells"]:
                for cx, cz in group:
                    prot.add((int(cx), 0, int(cz)))
        return prot

    def simulate(room: str):
        """按 game.json 的 ops 从 gen_world 模板独立重算最终状态。"""
        tmpl = gen_world.build_room(room)
        ov = overlay(room)

        def init(cell):
            if cell in ov:
                return ov[cell]
            idx = tmpl._blocks.get(cell)
            if idx is None:
                return None
            name, props = tmpl._palette[idx]
            base = str(name).replace("minecraft:", "")
            if base in ("air", "cave_air", "void_air"):
                return None
            states = {str(k): str(v) for k, v in props.items()}
            return base if not states else base + "[" + ",".join(f"{k}={states[k]}" for k in sorted(states)) + "]"

        state = {}
        for op in cfg["rooms"][room].get("ops", []):
            if op["op"] == "setblock":
                at = tuple(op["at"])
                cur = state.get(at, init(at))
                assert cur != norm_block(op["block"]), f"test sim: no-op setblock {room} {at}"
                state[at] = norm_block(op["block"])
            else:
                lo = tuple(min(op["from"][i], op["to"][i]) for i in range(3))
                hi = tuple(max(op["from"][i], op["to"][i]) for i in range(3))
                bfull, rfull = norm_block(op["block"]), norm_block(op["replace"])
                rbase, rstates = split_full(rfull)
                for x in range(lo[0], hi[0] + 1):
                    for y in range(lo[1], hi[1] + 1):
                        for z in range(lo[2], hi[2] + 1):
                            c = (x, y, z)
                            cv = state.get(c, init(c))
                            if cv is None:
                                continue
                            cbase, cstates = split_full(cv)
                            if cbase != rbase or (rstates and cstates != rstates):
                                continue
                            state[c] = bfull
        changed = []
        for c in sorted(state):
            iv = init(c)
            nv = state[c]
            if iv != nv:
                changed.append((c[0], c[1], c[2], iv if iv is not None else "air", nv))
        return changed, state, init

    sim_ok = True
    inv_ok = True
    air_ok = True
    for room in ROOMS:
        changed, state, init = simulate(room)
        if changed != ctx["changed"][room]:
            sim_ok = False
            print(f"  [sim mismatch] {room}: sim={len(changed)} vs ctx={len(ctx['changed'][room])}")
        prot = protect(room)
        ch_cells = {(c[0], c[1], c[2]) for c in changed}
        if prot & ch_cells:
            inv_ok = False
            print(f"  [protected changed] {room}: {sorted(prot & ch_cells)[:4]}")
        if any(c[3] == "air" for c in changed):
            inv_ok = False
            print(f"  [added blocks from air] {room}")
        # 真空气格 / 保护格最终状态检查
        for c in prot:
            iv = init(c)
            if state.get(c, iv) != iv:
                inv_ok = False
        # 显示浮字的格子
        ta = game["flip"]["rooms"][room]["text_at"]
        cells = [(int(ta[0] // 1), int((ta[1] - i * 0.30) // 1), int(ta[2] // 1)) for i in range(2)]
        for e in cfg["rooms"][room].get("extra_texts", []):
            for i in range(len(e["lines"])):
                ly = e["pos"][1] - i * 0.32
                cells.append((int(e["pos"][0] // 1), int(ly // 1), int(e["pos"][2] // 1)))
        for c in cells:
            if init(c) is not None or c in state:
                air_ok = False
                print(f"  [display cell not air] {room} {c}")
        # kind 语义
        lights = gen_world.LIGHT_EMITTERS
        new_bases = {split_full(c[4])[0] for c in changed}
        orig_bases = {split_full(c[3])[0] for c in changed}
        if KINDS[room] == "light":
            if not (orig_bases | new_bases) <= set(lights):
                inv_ok = False
                print(f"  [light kind bad blocks] {room}: {(orig_bases | new_bases) - set(lights)}")
        elif KINDS[room] == "block":
            if not (any(c[1] <= 1 for c in changed) and any(b not in lights for b in new_bases)):
                inv_ok = False
                print(f"  [block kind invariant] {room}")
    check(sim_ok, "independent simulation (template + overlay + ops) reproduces flip_ingame changed cells for all 9 rooms")
    check(inv_ok, "invariants: protected cells unchanged, no blocks added from air, kind semantics (light/block)")
    check(air_ok, "all word-text and extra-text anchor cells are air in template and stay air after flip")

    # 与 B4「等」触字（w 锚 + (1,0,1)；y 4.85/4.32；rest/shop 的 w 锚在中心）保持 ≥2 格净距：
    # rest/shop 翻面浮字移到 z=16.5，避免站上滑石时两组字重叠（B5 世界勘查发现，2026-12-29）。
    w_guard = []
    for room in ROOMS:
        tp = ctx["text_pos"][room]
        wx, wz = game["verb"]["anchors"][room]["w"]
        for wy in (4.85, 4.32):
            d = ((tp[0] - (wx + 1)) ** 2 + (tp[1] - wy) ** 2 + (tp[2] - (wz + 1)) ** 2) ** 0.5
            if d < 2.0:
                w_guard.append((room, wy, round(d, 2)))
    check(not w_guard, f"flip text clears B4 w-touch text (w anchor + 1, y 4.85/4.32) by >=2.0 blocks ({w_guard})")

    # ===================================================================== 3. 生成物
    files = mod.build_pack(game)
    files2 = mod.build_pack(game)
    check(files == files2, "build_pack is deterministic (two builds byte-identical)")
    flip_files = sorted(k for k in files if "/functions/flip/" in k)
    check(len(flip_files) == 90 and sum(1 for k in flip_files if "/flip/text/" in k) == 81,
          f"abyss:flip/* = 90 functions (9 flip + 81 flip/text), got {len(flip_files)}")
    check(len(files) == 1348, f"pack has 1348 files (1083 + 224 C3-1 + 6 HUD + 23 P3 + 11 funcs + 1 advancement; got {len(files)})")

    total_displays = 0
    fn_ok = True
    for r, room in enumerate(ROOMS, start=1):
        ox, oy, oz = origins[room]
        tx, ty, tz = ctx["text_pos"][room]
        kind = KINDS[room]
        ops = ctx["ops"][room]
        extras = ctx["extras"][room]
        ls = fl(files, f"flip/{r}")
        want_len = 1 + 1 + len(ops) + sum(len(e["lines"]) for e in extras)
        if len(ls) != want_len:
            fn_ok = False
            print(f"  [flip/{r} len] {len(ls)} != {want_len}")
        if not (ls[0].startswith(f"# B6 里侧翻面：{room}（{kind}）") and f"{len(ops)} 条方块指令" in ls[0]
                and f"改 {len(ctx['changed'][room])} 格" in ls[0] and f"{len(extras)} 处额外浮字" in ls[0]):
            fn_ok = False
            print(f"  [flip/{r} head] {ls[0]}")
        if ls[1] != "execute in minecraft:overworld run playsound minecraft:block.beacon.power_select master @s ~ ~ ~ 0.8 1.4":
            fn_ok = False
            print(f"  [flip/{r} sound] {ls[1]}")
        idx = 2
        for op in ops:
            if op["kind"] == "setblock":
                x, y, z = op["at"]
                want = f"execute in minecraft:overworld run setblock {ox + x} {oy + y} {oz + z} {op['block']['full']}"
            else:
                (x0, y0, z0), (x1, y1, z1) = op["from"], op["to"]
                want = (f"execute in minecraft:overworld run fill {ox + x0} {oy + y0} {oz + z0} "
                        f"{ox + x1} {oy + y1} {oz + z1} {op['block']['full']} replace {op['replace']['full']}")
            if ls[idx] != want:
                fn_ok = False
                print(f"  [flip/{r} op] {ls[idx][:110]} != {want[:110]}")
            idx += 1
        for ei, e in enumerate(extras):
            ex_x, ex_y, ex_z = e["pos"]
            for i, ln in enumerate(e["lines"]):
                parts = display_parts(ls[idx])
                idx += 1
                total_displays += 1
                if parts is None:
                    fn_ok = False
                    print(f"  [flip/{r} extra unparsable] {ls[idx - 1][:100]}")
                    continue
                x, y, z, nbt = parts
                want_y = oy + ex_y - i * 0.32
                tags = nbt_tags(nbt)
                if not (close(x, ox + ex_x) and close(y, want_y) and close(z, oz + ex_z) and balanced(nbt)
                        and tags == ["ab_flip_txt", f"ab_flip_{room}", f"ab_flip_{room}_x{ei + 1}_{i + 1}"]
                        and text_json(nbt) == {"text": ln, "color": e["color"]}
                        and "scale:[1.1f,1.1f,1.1f]" in nbt and "line_width:200" in nbt and "view_range:24.0f" in nbt
                        and "background:0," in nbt and 'billboard:"center"' in nbt and "see_through:0b" in nbt and "shadow:1b" in nbt):
                    fn_ok = False
                    print(f"  [flip/{r} extra] bad extra display ei={ei} i={i}")
        if idx != len(ls):
            fn_ok = False
            print(f"  [flip/{r}] trailing lines: {len(ls) - idx}")

        rendered = ctx["texts"][room]["rendered"]
        for cid in range(1, 10):
            tls = fl(files, f"flip/text/{r}/{cid}")
            if not (len(tls) == 2 + len(rendered[cid]) and tls[0].startswith(f"# B6 里侧浮字：{room}，词={WORDS[cid]}")
                    and f"簇 {cid}" in tls[0] and "ab_flip_txt" in tls[0]):
                fn_ok = False
                print(f"  [flip/text/{r}/{cid} head] {tls[0] if tls else 'EMPTY'}")
            for i, ln in enumerate(rendered[cid]):
                parts = display_parts(tls[2 + i])
                total_displays += 1
                if parts is None:
                    fn_ok = False
                    continue
                x, y, z, nbt = parts
                want_y = oy + ty - i * 0.30
                color = st["colors"][min(i, len(st["colors"]) - 1)]
                tags = nbt_tags(nbt)
                if not (close(x, ox + tx) and close(y, want_y) and close(z, oz + tz) and balanced(nbt)
                        and tags == ["ab_flip_txt", f"ab_flip_{room}", f"ab_flip_w{cid}", f"ab_flip_{room}_l{i + 1}"]
                        and text_json(nbt) == {"text": ln, "color": color}
                        and "scale:[0.92f,0.92f,0.92f]" in nbt and "line_width:200" in nbt and "view_range:24.0f" in nbt
                        and "background:0," in nbt and 'billboard:"center"' in nbt and "see_through:0b" in nbt and "shadow:1b" in nbt):
                    fn_ok = False
                    print(f"  [flip/text/{r}/{cid}] bad display line {i}")

    check(fn_ok, "all 9 flip/{r} + 81 flip/text/{r}/{w} functions match config (ops order, sound, tags, JSON, NBT, positions)")
    check(total_displays == 166, f"flip creates 166 text_display summons (162 word + 4 extra; got {total_displays})")

    # 词版浮字覆盖全部 9 词，且互不相同
    per_room_variants = {room: {tuple(ctx["texts"][room]["rendered"][c]) for c in range(1, 10)} for room in ROOMS}
    check(all(len(v) == 9 for v in per_room_variants.values()), "every room has 9 distinct word variants")
    check(all(any(WORDS[c] in "".join(ctx["texts"][room]["rendered"][c]) for room in ROOMS) for c in range(1, 10)),
          "every cluster head word appears in its rendered variant for every room")

    # 额外浮字内容（B6 三句）
    extra_flat = {room: [ln for e in ctx["extras"][room] for ln in e["lines"]] for room in ROOMS}
    check(extra_flat["fork"] == ["四面都换了边"] and extra_flat["shop"] == ["货换了颜色", "价签没换"]
          and extra_flat["boss"] == ["王座背过身去"], f"extra text lines match ({ {k: v for k, v in extra_flat.items() if v} })")

    # ===================================================================== 4. 反例
    # 数据驱动的格子：岔路地面（非裂纹/非滑石，y=0 实心）、岔路 y=4 空气格、入口/商店 y=4..5 实心格
    AIR = ("air", "cave_air", "void_air")

    def _bn(room, cell):
        idx = room._blocks.get(cell)
        return str(room._palette[idx][0]).replace("minecraft:", "") if idx is not None else "air"

    fork_room = gen_world.build_room("fork")
    fork_prot = {(int(cx), 0, int(cz)) for group in game["echo"]["cracks"]["cells"] for cx, cz in group}
    fork_prot |= {(12, 0, 20), (12, 0, 21), (13, 0, 20), (13, 0, 21)}
    fork_floor = next((x, z) for x in range(2, 25) for z in range(2, 25)
                      if (x, 0, z) not in fork_prot and _bn(fork_room, (x, 0, z)) not in AIR + ("gold_block",))
    fork_air = next((x, y, z) for y in (4, 5) for x in range(2, 25) for z in range(2, 25)
                    if (x, y, z) not in ((13, 4, 13), (13, 3, 13)) and _bn(fork_room, (x, y, z)) in AIR)
    ent_room = gen_world.build_room("entrance")
    ent_solid = next((x, y, z) for y in (4, 5) for x in range(2, 25) for z in range(2, 25)
                     if _bn(ent_room, (x, y, z)) not in AIR)
    shop_room = gen_world.build_room("shop")
    shop_solid = next((x, y, z) for y in (4, 5) for x in range(2, 25) for z in range(2, 25)
                      if _bn(shop_room, (x, y, z)) not in AIR)
    check(fork_floor[0] >= 2 and fork_air[1] in (4, 5) and ent_solid[1] in (4, 5),
          f"data-driven test cells found (fork_floor={fork_floor}, fork_air={fork_air}, ent_solid={ent_solid})")

    def bad(label: str, mutate) -> None:
        g = copy.deepcopy(game)
        mutate(g)
        expect_raise(label, lambda: flip_ingame.validate_config(g, PROJECT))

    bad("flip block missing", lambda g: g.pop("flip"))
    for key in ("texts", "style", "extra", "sound", "rooms"):
        bad(f"flip.{key} missing", lambda g, k=key: g["flip"].pop(k))
    bad("flip.texts path escapes project root", lambda g: g["flip"].__setitem__("texts", "../outside.json"))
    bad("flip.texts missing file", lambda g: g["flip"].__setitem__("texts", "tools/nope_flip.json"))
    bad("flip.rooms missing a room", lambda g: g["flip"]["rooms"].pop("boss"))
    bad("flip.rooms order swapped", lambda g: g["flip"]["rooms"].__setitem__("rooms", {k: g["flip"]["rooms"][k] for k in reversed(ROOMS)}))
    bad("kind unknown", lambda g: g["flip"]["rooms"]["fork"].__setitem__("kind", "sound"))
    bad("kind distribution 4/3/2 (fork made a block room)", lambda g: (
        g["flip"]["rooms"]["fork"].__setitem__("kind", "block"),
        g["flip"]["rooms"]["fork"].__setitem__("ops", [{"op": "setblock", "at": [fork_floor[0], 0, fork_floor[1]], "block": "gold_block"}])))
    bad("block kind with only air-layer changes (fork y=4..5 only)", lambda g: (
        g["flip"]["rooms"]["fork"].__setitem__("kind", "block"),
        g["flip"]["rooms"]["fork"].__setitem__("ops", [{"op": "setblock", "at": list(fork_air), "block": "gold_block"}])))
    bad("block kind with only light blocks (fork floor -> glowstone)", lambda g: (
        g["flip"]["rooms"]["fork"].__setitem__("kind", "block"),
        g["flip"]["rooms"]["fork"].__setitem__("ops", [{"op": "setblock", "at": [fork_floor[0], 0, fork_floor[1]], "block": "glowstone"}])))
    bad("visual kind with 133 changed cells (entrance made visual)", lambda g: g["flip"]["rooms"]["entrance"].__setitem__("kind", "visual"))
    bad("visual kind with no change and no extra (fork stripped)", lambda g: (
        g["flip"]["rooms"]["fork"].__setitem__("extra_texts", []),
        g["flip"]["rooms"]["fork"].__setitem__("ops", [])))
    bad("light kind with non-light block (entrance made light)", lambda g: g["flip"]["rooms"]["entrance"].__setitem__("kind", "light"))
    bad("light kind with non-light replacement (rest campfire→stone)", lambda g: g["flip"]["rooms"]["rest"]["ops"].__setitem__(
        0, {"op": "setblock", "at": [7, 1, 8], "block": "stone"}))
    bad("setblock no-op (entrance: set a gold cell to oxidized_copper after fill)", lambda g: g["flip"]["rooms"]["entrance"]["ops"].append(
        {"op": "setblock", "at": [13, 0, 13], "block": "oxidized_copper"}))
    bad("setblock at air cell y<3", lambda g: g["flip"]["rooms"]["entrance"]["ops"].append(
        {"op": "setblock", "at": [13, 1, 13], "block": "gold_block"}))
    bad("setblock out of room bounds (x=27)", lambda g: g["flip"]["rooms"]["entrance"]["ops"].append(
        {"op": "setblock", "at": [27, 0, 0], "block": "gold_block"}))
    bad("setblock above y=5", lambda g: g["flip"]["rooms"]["entrance"]["ops"].append(
        {"op": "setblock", "at": [0, 6, 0], "block": "gold_block"}))
    bad("block not in ALLOWED_BLOCKS (diamond_block)", lambda g: g["flip"]["rooms"]["entrance"]["ops"].append(
        {"op": "setblock", "at": [0, 0, 0], "block": "diamond_block"}))
    bad("block is air", lambda g: g["flip"]["rooms"]["entrance"]["ops"].append(
        {"op": "setblock", "at": [0, 0, 0], "block": "air"}))
    bad("fill replace matched 0 cells", lambda g: g["flip"]["rooms"]["fork"].__setitem__("kind", "block") or g["flip"]["rooms"]["fork"].__setitem__(
        "ops", [{"op": "fill", "from": [0, 0, 0], "to": [2, 0, 2], "block": "gold_block", "replace": "deepslate_tiles"}]))
    bad("fill missing replace", lambda g: g["flip"]["rooms"]["entrance"]["ops"].append(
        {"op": "fill", "from": [0, 0, 0], "to": [1, 0, 1], "block": "gold_block"}))
    bad("unknown op kind", lambda g: g["flip"]["rooms"]["entrance"]["ops"].append({"op": "clone", "at": [0, 0, 0]}))
    bad("protected touchstone overwritten (m touchstone -> lodestone)", lambda g: g["flip"]["rooms"]["entrance"]["ops"].append(
        {"op": "setblock", "at": [3, 1, 3], "block": "lodestone"}))
    bad("protected pad cell overwritten (pad -> gold_block)", lambda g: g["flip"]["rooms"]["rest"]["ops"].append(
        {"op": "setblock", "at": [12, 0, 20], "block": "gold_block"}))
    bad("ops over MAX_OPS=24", lambda g: g["flip"]["rooms"]["fork"].__setitem__("ops", [
        {"op": "setblock", "at": [x, 4, z], "block": "gold_block"} for x in range(2, 7) for z in range(2, 7)]))
    bad("sound id missing namespace", lambda g: g["flip"].__setitem__("sound", {"id": "beep", "volume": 0.8, "pitch": 1.4}))
    bad("sound volume out of range", lambda g: g["flip"].__setitem__("sound", {"id": "minecraft:block.beacon.power_select", "volume": 5.0, "pitch": 1.4}))
    bad("sound pitch out of range", lambda g: g["flip"].__setitem__("sound", {"id": "minecraft:block.beacon.power_select", "volume": 0.8, "pitch": 0.1}))
    bad("style color invalid", lambda g: g["flip"]["style"].__setitem__("colors", ["gold", "chartreuse"]))
    bad("style needs 1-2 colors (3 given)", lambda g: g["flip"]["style"].__setitem__("colors", ["gold", "yellow", "aqua"]))
    bad("style scale out of range", lambda g: g["flip"]["style"].__setitem__("scale", 3.0))
    bad("style line_width out of range", lambda g: g["flip"]["style"].__setitem__("line_width", 5))
    bad("style line_gap too big", lambda g: g["flip"]["style"].__setitem__("line_gap", 0.9))
    bad("extra color invalid", lambda g: g["flip"]["extra"].__setitem__("color", "pink"))
    bad("text_at on a solid cell", lambda g: g["flip"]["rooms"]["entrance"].__setitem__(
        "text_at", [ent_solid[0] + 0.5, ent_solid[1] + 0.35, ent_solid[2] + 0.5]))
    bad("text_at too close to verb anchor", lambda g: g["flip"]["rooms"]["entrance"].__setitem__("text_at", [3.5, 4.35, 4.5]))
    bad("extra text too close to word text", lambda g: g["flip"]["rooms"]["shop"]["extra_texts"].append(
        {"pos": [13.5, 4.35, 16.5], "lines": ["太近了"]}))
    bad("extra text cell not air", lambda g: g["flip"]["rooms"]["shop"]["extra_texts"].append(
        {"pos": [shop_solid[0] + 0.5, shop_solid[1] + 0.35, shop_solid[2] + 0.5], "lines": ["压住了"]}))
    bad("more than MAX_EXTRAS=3", lambda g: g["flip"]["rooms"]["shop"].__setitem__("extra_texts", [
        {"pos": [8.5, 3.25, 10.5], "lines": ["一"]}, {"pos": [10.5, 3.25, 10.5], "lines": ["二"]},
        {"pos": [16.5, 3.25, 10.5], "lines": ["三"]}, {"pos": [18.5, 3.25, 10.5], "lines": ["四"]}]))
    bad("extra line too short", lambda g: g["flip"]["rooms"]["fork"]["extra_texts"][0].__setitem__("lines", ["短"]))
    bad("extra line has forbidden char", lambda g: g["flip"]["rooms"]["fork"]["extra_texts"][0].__setitem__("lines", ['四面都"换"边']))

    # 文案反例（临时 flip_texts 文件）
    base_texts = copy.deepcopy(raw_texts)
    tmp = PROJECT / TMP_TEXTS

    def with_texts(label: str, mutate) -> None:
        data = copy.deepcopy(base_texts)
        mutate(data)
        tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        g = copy.deepcopy(game)
        g["flip"]["texts"] = TMP_TEXTS
        try:
            expect_raise(label, lambda: flip_ingame.validate_config(g, PROJECT))
        finally:
            if tmp.exists():
                tmp.unlink()

    with_texts("texts: missing room", lambda d: d["texts"].pop("boss"))
    with_texts("texts: extra room", lambda d: d["texts"].__setitem__("lobby", ["多余的一行"]))
    with_texts("texts: 3 lines (colors=2)", lambda d: d["texts"]["fork"].append("第三行"))
    with_texts("texts: no {word}", lambda d: d["texts"]["fork"].__setitem__(1, "在正中。"))
    with_texts("texts: two {word}", lambda d: d["texts"]["fork"].__setitem__(1, "「{word}」在正中{word}。"))
    with_texts("texts: line too short", lambda d: d["texts"]["fork"].__setitem__(0, "里侧"))
    with_texts("texts: line too long", lambda d: d["texts"]["fork"].__setitem__(0, "它把「{word}」搁在很远很远很远的金块上。"))
    with_texts("texts: forbidden double quote", lambda d: d["texts"]["fork"].__setitem__(1, '「{word}」在"正中"。'))
    with_texts("texts: meta word 翻面", lambda d: d["texts"]["fork"].__setitem__(1, "「{word}」在正中翻面。"))
    with_texts("texts: duplicate line across rooms", lambda d: d["texts"]["entrance"].__setitem__(0, d["texts"]["fork"][0]))
    with_texts("texts: non-CJK char", lambda d: d["texts"]["fork"].__setitem__(1, "「{word}」in正中。"))
    with_texts("texts: no 里侧 marker", lambda d: (d["texts"]["fork"].__setitem__(0, "四面都换了边"), d["texts"]["fork"].__setitem__(1, "「{word}」在正中。")))
    with_texts("texts: two 里侧 markers", lambda d: d["texts"]["fork"].__setitem__(1, "里侧的「{word}」在正中。"))
    with_texts("texts: textlint violation (metaphor 像)", lambda d: d["texts"]["fork"].__setitem__(1, "「{word}」像一只鸟。"))

    # ===================================================================== 5. 静态护栏 + CLI
    flip_all = [k for k in files if "/functions/flip/" in k]
    cmds = []
    for k in flip_all:
        for ln in files[k].splitlines():
            if not ln or ln.startswith("#"):
                continue
            m = re.match(r"^execute in minecraft:overworld run (\S+) ", ln)
            cmds.append(m.group(1) if m else "UNPARSED")
    check(set(cmds) <= {"setblock", "fill", "playsound", "summon"}, f"flip functions use only setblock/fill/playsound/summon (got {sorted(set(cmds))})")
    check(all(">=" not in ln for k in flip_all for ln in files[k].splitlines()), "no '>=' range syntax in flip functions")
    check(all(("setblock " in ln or "fill " in ln or "playsound " in ln or "summon " in ln) for k in flip_all
              for ln in files[k].splitlines() if ln and not ln.startswith("#")), "every flip command line has a known payload")
    bad_refs = []
    for k in flip_all:
        for m in re.finditer(r"function ([a-z0-9_]+:[a-z0-9_/]+)", files[k]):
            bad_refs.append(m.group(1))
    check(not bad_refs, f"flip functions reference no external functions ({bad_refs[:3]})")

    src = (PROJECT / "tools" / "build.py").read_text(encoding="utf-8")
    check("import flip_ingame" in src and "flip_ingame.FlipConfigError" in src,
          "build.py imports flip_ingame / FlipConfigError")
    check("self.build_flip()" in src and "def build_flip" in src, "build.py: build_flip defined and called")
    check("self.build_confirm()" in src and "self.build_flip()" in src
          and src.index("self.build_confirm()") < src.index("self.build_flip()"), "build_all calls build_confirm before build_flip")
    check('"flip"' in src.split("for key in (")[0] or '"flip"' in src, "build.py config keys include flip")
    for blk in ("oxidized_copper", "sea_lantern", "soul_lantern", "soul_campfire", "deepslate_bricks", "deepslate_tiles",
                "chiseled_deepslate", "polished_deepslate", "polished_blackstone", "gilded_blackstone", "white_banner",
                "red_banner", "amethyst_block"):
        if blk not in gen_world.ALLOWED_BLOCKS:
            check(False, f"gen_world.ALLOWED_BLOCKS includes {blk}")
            break
    else:
        check(True, "gen_world.ALLOWED_BLOCKS includes all flip blocks")
    check("soul_campfire" in gen_world.LIGHT_EMITTERS and "redstone_lamp" in gen_world.LIGHT_EMITTERS
          and "soul_lantern" in gen_world.LIGHT_EMITTERS, "gen_world.LIGHT_EMITTERS covers soul_campfire / redstone_lamp / soul_lantern")

    proc = subprocess.run([sys.executable, str(PROJECT / "tools" / "flip_ingame.py"), "--check"],
                          cwd=str(PROJECT), capture_output=True, text=True, encoding="utf-8")
    check(proc.returncode == 0 and "OK flip: 9 rooms" in proc.stdout, f"flip_ingame.py --check exits 0 ({proc.returncode})")
    proc = subprocess.run([sys.executable, str(PROJECT / "tools" / "flip_ingame.py"), "--json"],
                          cwd=str(PROJECT), capture_output=True, text=True, encoding="utf-8")
    try:
        j = json.loads(proc.stdout)
        cli_ok = proc.returncode == 0 and j["kinds"] == KINDS and j["words"] == {str(k): v for k, v in WORDS.items()}
    except Exception:
        cli_ok = False
    check(cli_ok, "flip_ingame.py --json emits parseable summary with kinds + words")

    print()
    print(f"RESULT: {PASSED} PASS, {len(FAILS)} FAIL")
    for f in FAILS:
        print("  FAIL:", f)
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
