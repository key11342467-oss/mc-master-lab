"""B4 动词层 · 离线验收（无服务器）。

覆盖：
  1. 配置校验：正例 + 30+ 个反例（verb 块 / 锚点 / 文本 / textlint / 与碑池重复）
  2. abyss:verb/* 生成物：45 个 touch、9 个 pad、tick / request / reset / cleanup / hint / hud/verb、touch_adv、36 个单 criterion 进度
  3. 触石 / 滑石 / 浮字 / 首触文本 / 命中箱的坐标、NBT、数量（world/setup 追加 193 行）
  4. 接线：run/start 顺序、run/cleanup、tick、load、player/triggers、help、HUD、目标 ab_vflag、build.py 源码守卫
  5. 静态护栏：命令白名单、无 data modify/merge、无 >=、NBT 括号平衡、JSON 可解析、函数引用可解析

运行：python tests/test_verb_ingame.py
"""

from __future__ import annotations

import copy
import importlib.util
import json
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT / "tools"))

import stele_ingame  # noqa: E402
import verb_ingame  # noqa: E402

spec = importlib.util.spec_from_file_location("abyss_build_b4", PROJECT / "tools" / "build.py")
mod = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(mod)

FAILS: list[str] = []
PASSED = 0

ROOMS = ("entrance", "combat_a", "combat_b", "fork", "elite", "rest", "event", "shop", "boss")
VERB_KEYS = ("m", "l", "s", "r", "w")
CLICK_KEYS = ("m", "l", "s", "r")
TRIGGER_ORDER = (("m", 1), ("l", 2), ("w", 3), ("s", 4), ("r", 5))
TMP_TEXTS_NAME = "tests/_tmp_verb_texts.json"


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


def balanced(nbt: str) -> bool:
    """NBT 大括号/方括号平衡（单引号内文本不参与）。"""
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


def tellraw_json(line: str) -> dict | list:
    marker = "tellraw @s "
    idx = line.index(marker) + len(marker)
    return json.loads(line[idx:])


def nbt_tags(nbt: str) -> list[str]:
    m = re.search(r"Tags:\[([^\]]*)\]", nbt)
    if not m:
        return []
    return re.findall(r'"([^"]*)"', m.group(1))


def display_parts(line: str):
    """解析 execute ... run summon minecraft:text_display x y z {nbt} → (x, y, z, nbt) 或 None。"""
    m = re.match(
        r"^execute if score #v_first ab_vflag matches 1 run summon minecraft:text_display "
        r"(-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?) (\{.*\})$",
        line,
    )
    if not m:
        return None
    return float(m.group(1)), float(m.group(2)), float(m.group(3)), m.group(4)


def close(a: float, b: float) -> bool:
    return abs(a - b) < 1e-6


def main() -> int:
    game = mod.load_game()
    ns = game["namespace"]
    verb = game["verb"]
    world_rooms = game["world"]["rooms"]
    world_y = int(game["world"]["floor_y"])
    labels = verb["labels"]
    tstyle = verb["text"]
    pad = verb["pad"]
    msg = verb["messages"]
    base_texts = json.loads((PROJECT / verb["texts"]).read_text(encoding="utf-8"))

    def org(room: str):
        ox, oy, oz = world_rooms[room]
        assert int(oy) == world_y
        return int(ox), int(oy), int(oz)

    def full(rel: str) -> str:
        return files[f"data/{ns}/functions/{rel}.mcfunction"]

    def fl(rel: str) -> list[str]:
        return full(rel).splitlines()

    # ===================================================================== 1. 正例
    ctx = verb_ingame.validate_config(game, PROJECT)
    check(isinstance(ctx, dict), "validate_config returns context")
    check(tuple(ctx["rooms"]) == ROOMS, "rooms are the 9 run rooms in order")
    check(len(ctx["texts"]) == 45, "45 texts cover 9 rooms x 5 verbs")
    check(all((r, v) in ctx["texts"] for r in ROOMS for v in VERB_KEYS), "every (room, verb) has a text")
    firsts = {k: e["first"] for k, e in ctx["texts"].items()}
    two_line = sum(1 for f in firsts.values() if len(f) == 2)
    check(two_line >= 8, f"at least 8 first-touch texts are two-line ({two_line}; delivered: all 45 two-line)")
    check(all(12 <= len(e["text"]) <= 24 for e in ctx["texts"].values()), "first-touch texts are 12-24 chars")
    check(all(4 <= len(e["repeat"]) <= 10 for e in ctx["texts"].values()), "repeat lines are 4-10 chars")
    check(all(15 <= len(e["text"]) <= 23 for e in ctx["texts"].values()), "first-touch texts are 15-23 chars")
    check(len({e["text"] for e in ctx["texts"].values()}) == 45, "45 first-touch texts are unique")
    check(len({e["repeat"] for e in ctx["texts"].values()}) == 45, "45 repeat lines are unique")
    from collections import Counter as _Counter

    _prefixes = _Counter(f[0][:2] for f in firsts.values())
    check(len(_prefixes) >= 12 and max(_prefixes.values()) <= 8,
          f"first-touch lines open with varied 2-char verbs ({len(_prefixes)} kinds, max repeat {max(_prefixes.values())})")
    check(verb_ingame.validate_config(game, PROJECT) == ctx, "validate_config is deterministic")
    check((PROJECT / verb["texts"]).is_file(), "tools/verb_texts.json exists")

    # ===================================================================== 2. 反例
    def bad(label: str, mutate) -> None:
        g = copy.deepcopy(game)
        mutate(g)
        expect_raise(label, lambda: verb_ingame.validate_config(g, PROJECT))

    bad("verb block missing", lambda g: g.pop("verb"))
    bad("texts path missing", lambda g: g["verb"].__setitem__("texts", "tools/nope_verb_texts.json"))
    bad("texts path escapes project root", lambda g: g["verb"].__setitem__("texts", "../outside.json"))
    bad("rooms list wrong", lambda g: g["verb"].__setitem__("rooms", ["entrance"]))
    bad("verb missing", lambda g: g["verb"]["verbs"].pop("w"))
    bad("verb label not single CJK char", lambda g: g["verb"]["verbs"]["m"].__setitem__("label", "摸吧"))
    bad("verb color invalid", lambda g: g["verb"]["verbs"]["m"].__setitem__("color", "pink"))
    bad("verb block id missing prefix", lambda g: g["verb"]["verbs"]["m"].__setitem__("block", "chiseled_deepslate"))
    bad("anchor out of interior", lambda g: g["verb"]["anchors"]["entrance"].__setitem__("m", [0, 3]))
    bad("anchor overlaps another verb", lambda g: g["verb"]["anchors"]["entrance"].__setitem__("l", [3, 3]))
    bad("pad overlaps a touch anchor", lambda g: g["verb"]["anchors"]["entrance"].__setitem__("w", [3, 2]))
    bad("anchor lands on a pillar", lambda g: g["verb"]["anchors"]["entrance"].__setitem__("m", [6, 6]))
    bad("anchor room missing", lambda g: g["verb"]["anchors"].pop("entrance"))
    bad("anchor verb missing", lambda g: g["verb"]["anchors"]["entrance"].pop("w"))
    bad("label y out of range", lambda g: g["verb"]["labels"].__setitem__("y", 1.0))
    bad("text y sits below label", lambda g: g["verb"]["text"].__setitem__("y", 3.2))
    bad("pad repeat not above wait", lambda g: g["verb"]["pad"].__setitem__("repeat_ticks", 40))
    bad("pad wait not positive", lambda g: g["verb"]["pad"].__setitem__("wait_ticks", 0))
    bad("message missing", lambda g: g["verb"]["messages"].pop("hint"))
    bad("message too short", lambda g: g["verb"]["messages"].__setitem__("hint", "短"))

    def with_texts(label: str, mutate) -> None:
        data = copy.deepcopy(base_texts)
        mutate(data)
        tmp = PROJECT / TMP_TEXTS_NAME
        tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        g = copy.deepcopy(game)
        g["verb"]["texts"] = TMP_TEXTS_NAME
        try:
            expect_raise(label, lambda: verb_ingame.validate_config(g, PROJECT))
        finally:
            tmp.unlink(missing_ok=True)

    def set_first(data, idx: int, lines):
        e = data["entries"][idx]
        e["first"] = list(lines)
        e["text"] = "".join(lines)
        e["chars"] = len(e["text"])

    with_texts("first line longer than 13 chars", lambda d: set_first(d, 0, ["它" * 14]))
    with_texts("first touch with 3 lines", lambda d: set_first(d, 0, ["它摸到石头。", "第二句。", "第三句。"]))
    with_texts("first touch with 0 lines", lambda d: set_first(d, 0, []))
    with_texts("first touch too short", lambda d: set_first(d, 0, ["短句。"]))
    with_texts("first touch too long", lambda d: set_first(d, 0, ["它" * 13, "它" * 13]))
    with_texts("text with forbidden game term", lambda d: set_first(d, 0, ["它摸到提示。"]))
    with_texts("text with double quote", lambda d: set_first(d, 0, ['它摸到"石"。']))
    with_texts("text not equal to joined lines", lambda d: d["entries"][0].__setitem__("text", d["entries"][0]["text"] + "。"))
    with_texts("chars mismatch", lambda d: d["entries"][0].__setitem__("chars", d["entries"][0]["chars"] + 1))
    with_texts("repeat too short", lambda d: d["entries"][0].__setitem__("repeat", "没"))
    with_texts("repeat too long", lambda d: d["entries"][0].__setitem__("repeat", "它" * 11))
    with_texts("repeat with forbidden game term", lambda d: d["entries"][0].__setitem__("repeat", "它给了提示。"))
    with_texts("repeat_chars mismatch", lambda d: d["entries"][0].__setitem__("repeat_chars", 99))
    with_texts("duplicate first-touch text", lambda d: set_first(d, 1, d["entries"][0]["first"]))
    with_texts("duplicate repeat line", lambda d: d["entries"][1].__setitem__("repeat", d["entries"][0]["repeat"]))
    with_texts("first-touch text duplicates a stele pool line",
               lambda d: set_first(d, 0, ["它押中了六点，", "钱堆高了一截。"]))
    with_texts("repeat duplicates a stele pool line",
               lambda d: d["entries"][0].__setitem__("repeat", "风记得那股铁锈味。"))
    with_texts("one entry missing (count 44)", lambda d: d["entries"].pop())
    with_texts("duplicate id", lambda d: d["entries"][1].__setitem__("id", 1))
    with_texts("entry room unknown", lambda d: d["entries"][0].__setitem__("room", "camp"))
    with_texts("entry verb unknown", lambda d: d["entries"][0].__setitem__("verb", "x"))
    with_texts("schema not 1", lambda d: d.__setitem__("schema", 2))
    with_texts("count field wrong", lambda d: d.__setitem__("count", 44))
    with_texts("room_id mismatch", lambda d: d["entries"][0].__setitem__("room_id", 2))
    with_texts("verbs label map mismatch", lambda d: d["verbs"].__setitem__("m", "拿"))

    # 反例：pool 文件缺失也要报 VerbConfigError（不是裸异常）
    def missing_pool() -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "tools").mkdir()
            (root / "tools" / "verb_texts.json").write_bytes((PROJECT / verb["texts"]).read_bytes())
            g = copy.deepcopy(game)
            g["verb"]["texts"] = "tools/verb_texts.json"
            verb_ingame.validate_config(g, root)

    expect_raise("stele pool missing in root", missing_pool)

    # ===================================================================== 3. 结构计数
    files = mod.build_pack(game)
    files2 = mod.build_pack(game)
    check(files == files2, "build_pack is deterministic (two builds byte-identical)")
    fn_files = sorted(k for k in files if f"data/{ns}/functions/" in k)
    verb_files = sorted(k for k in files if f"data/{ns}/functions/verb/" in k)
    check(len(fn_files) == 1453, f"pack has 1453 abyss functions (956 + 140 C3-1 + 6 HUD + 23 P3 + 64 C3-3 + 82 C4 W1 + 151 C3-2 + 11 C4 W3 + 20 C4 W2; got {len(fn_files)})")
    check(len(files) == 1683, f"pack has 1683 files (1453 funcs + 172 preds + 55 adv + 3 meta; got {len(files)})")
    check(len(verb_files) == 60, f"abyss:verb/* has 60 functions ({len(verb_files)})")
    expected_verb = ["touch_adv", "tick", "request", "reset", "cleanup", "hint"]
    expected_verb += [f"touch/{r}/{v}" for r in range(1, 10) for v in VERB_KEYS]
    expected_verb += [f"pad/{r}" for r in range(1, 10)]
    check(verb_files == [f"data/{ns}/functions/verb/{n}.mcfunction" for n in sorted(expected_verb)],
          "verb/ holds exactly 45 touch + 9 pad + 6 top-level functions")
    check(f"data/{ns}/functions/hud/verb.mcfunction" in files, "hud/verb is generated")
    adv_ids = [f"verb_touch_{v}_{r}" for r in range(1, 10) for v in CLICK_KEYS]
    check(all(f"data/{ns}/advancements/{a}.json" in files for a in adv_ids),
          "advancements: 36 single-criterion files verb_touch_{v}_{r}.json (9 rooms x 4 click verbs)")
    check(f"data/{ns}/advancements/verb_touch.json" not in files,
          "legacy merged advancement verb_touch.json (36 criteria) is no longer generated")

    # 每个 (触, 房) 一条单 criterion 进度：1.20.1 rewards.function 只在整条进度完成时执行
    ok_crit = True
    for r in range(1, 10):
        for v in CLICK_KEYS:
            a = json.loads(files[f"data/{ns}/advancements/verb_touch_{v}_{r}.json"])
            crit = a.get("criteria", {})
            c = crit.get("c", {})
            if not (set(crit) == {"c"}
                    and c.get("trigger") == "minecraft:player_interacted_with_entity"
                    and c.get("conditions", {}).get("entity", {}).get("type") == "minecraft:interaction"
                    and c.get("conditions", {}).get("entity", {}).get("nbt") == f'{{Tags:["ab_verb_{v}_{r}"]}}'
                    and a.get("rewards") == {"function": f"{ns}:verb/touch_adv"}):
                ok_crit = False
    check(ok_crit, "each verb_touch_{v}_{r}.json: single criterion c on interaction tag ab_verb_{v}_{r}, reward -> abyss:verb/touch_adv")

    # touch_adv：36 分派 + 36 撤销（顺序：先全部 dispatch 再全部 revoke）
    ta = fl("verb/touch_adv")
    exp_ta = [
        f"execute as @s[advancements={{{ns}:verb_touch_{v}_{r}={{c=true}}}}] run function {ns}:verb/touch/{r}/{v}"
        for r in range(1, 10)
        for v in CLICK_KEYS
    ]
    exp_rev = [
        f"advancement revoke @s only {ns}:verb_touch_{v}_{r}"
        for r in range(1, 10)
        for v in CLICK_KEYS
    ]
    check(len(ta) == 1 + 36 + 36 and ta[1:37] == exp_ta,
          f"touch_adv dispatches (room, click verb) to touch/{{r}}/{{v}} via per-criterion advancements ({len(ta)} lines)")
    check(ta[37:] == exp_rev, "touch_adv revokes the 36 per-criterion advancements so each can fire again")

    # ===================================================================== 4. 九房 × 五触
    total_displays = 0
    ok_geom = True
    ok_meta = True
    for r in range(1, 10):
        room = ROOMS[r - 1]
        ox, oy, oz = org(room)
        anchors = verb["anchors"][room]
        px, pz = anchors["w"]
        for v in VERB_KEYS:
            ls = fl(f"verb/touch/{r}/{v}")
            entry = ctx["texts"][(room, v)]
            first = entry["first"]
            ok_meta &= (
                ls[0].startswith(f"# {room} · ")
                and ls[1] == "scoreboard players set #v_first ab_vflag 0"
                and ls[2] == f"execute if score #v{r}{v} ab_vflag matches 0 run scoreboard players set #v_first ab_vflag 1"
                and ls[3] == f"execute if score #v_first ab_vflag matches 1 run scoreboard players set #v{r}{v} ab_vflag 1"
                and ls[4] == f"execute if score #v_first ab_vflag matches 1 run scoreboard players add #v{r}c ab_vflag 1"
                and len(ls) == 9 + len(first) + (1 if v == "w" else 0)
            )
            if len(ls) != 9 + len(first) + (1 if v == "w" else 0):
                ok_meta = False
                continue
            # 展示实体
            ax, az = anchors[v]
            if v == "w":
                ex, ez = ox + px + 1.0, oz + pz + 1.0
            else:
                ex, ez = ox + ax + 0.5, oz + az + 0.5
            for i, line in enumerate(ls[5:5 + len(first)]):
                parts = display_parts(line)
                total_displays += 1
                if parts is None:
                    ok_geom = False
                    print(f"  [bad display] touch/{r}/{v}[{i}]: {line[:90]}")
                    continue
                x, y, z, nbt = parts
                if len(first) == 1:
                    ey = oy + float(tstyle["y"])
                elif i == 0:
                    ey = oy + float(tstyle["y2"])
                else:
                    ey = oy + float(tstyle["y3"])
                if not (close(x, ex) and close(y, ey) and close(z, ez) and balanced(nbt)):
                    ok_geom = False
                    print(f"  [bad pos/nbt] touch/{r}/{v}[{i}]: ({x},{y},{z}) expected ({ex},{ey},{ez})")
                tm = re.search(r"text:'(\{.*?\})',background:", nbt)
                tjson = json.loads(tm.group(1)) if tm else None
                sc = re.search(r"scale:\[([0-9.]+)f,", nbt)
                lw = re.search(r"line_width:(\d+)", nbt)
                vr = re.search(r"view_range:([0-9.]+)f", nbt)
                ok_meta &= (
                    nbt_tags(nbt) == ["ab_verb_txt", f"ab_verb_{v}_{r}", f"ab_verb_l{i + 1}"]
                    and tjson == {"text": first[i], "color": verb["verbs"][v]["color"]}
                    and sc is not None and close(float(sc.group(1)), float(tstyle["scale"]))
                    and lw is not None and int(lw.group(1)) == int(tstyle["line_width"])
                    and vr is not None and close(float(vr.group(1)), float(tstyle["view_range"]))
                    and "background:0," in nbt and "billboard:\"center\"" in nbt
                    and "see_through:0b" in nbt and "shadow:1b" in nbt
                )
            tail = ls[5 + len(first):]
            exp_tail = [
                "execute if score #v_first ab_vflag matches 1 run playsound minecraft:block.amethyst_block.chime master @s ~ ~ ~ 0.5 1.2",
                f"execute if score #v_first ab_vflag matches 0 run tellraw @s " + json.dumps({"text": entry["repeat"], "color": "gray"}, ensure_ascii=False, separators=(",", ":")),
                "execute if score #v_first ab_vflag matches 0 run playsound minecraft:block.amethyst_block.resonate master @s ~ ~ ~ 0.3 1.1",
                f"execute if score #v_first ab_vflag matches 1 run function {ns}:hud/sidebar_update",
            ]
            if v == "w":
                # B5 确认协议：等之后判定是否翻面
                exp_tail.append(f"function {ns}:confirm/on_wait/{r}")
            if tail != exp_tail:
                ok_meta = False
                print(f"  [bad tail] touch/{r}/{v}: {tail}")
    check(ok_metal := ok_meta, "all 45 touch functions: header + first-touch flag/count + repeat branch")
    check(ok_geom, "all first-touch text_display positions match anchors (1-line y=4.55, 2-line y=4.85/4.32)")
    check(total_displays == 45 + two_line, f"first-touch displays = 45 + {two_line} extra lines ({total_displays})")

    # pad
    ok_pad = True
    for r in range(1, 10):
        ls = fl(f"verb/pad/{r}")
        exp = [
            None,
            "scoreboard players set #v_onpad ab_vflag 1",
            "scoreboard players add #v_wait ab_vflag 1",
            f"execute if score #v{r}w ab_vflag matches 0 if score #v_wait ab_vflag matches {pad['wait_ticks']}.. run scoreboard players set #v_wait ab_vflag 0",
            f"execute if score #v{r}w ab_vflag matches 1 if score #v_wait ab_vflag matches {pad['repeat_ticks']}.. run scoreboard players set #v_wait ab_vflag 0",
            f"execute if score #v_wait ab_vflag matches 0 run function {ns}:verb/touch/{r}/w",
        ]
        if len(ls) != 6 or not ls[0].startswith("# ") or ls[1:] != exp[1:]:
            ok_pad = False
            print(f"  [bad pad] {r}: {ls}")
    check(ok_pad, "9 pad functions: wait 50 ticks first touch, every 80 ticks repeat, leave resets")

    # tick
    tick = fl("verb/tick")
    exp_tick = ["# B4 动词层：滑石站位检测（站上去才累计；离开清零）", "scoreboard players set #v_onpad ab_vflag 0"]
    for r in range(1, 10):
        room = ROOMS[r - 1]
        ox, oy, oz = org(room)
        px, pz = verb["anchors"][room]["w"]
        exp_tick.append(
            f"execute as @a[tag=ab_owner] at @s if entity @s[x={ox + px:.1f},y={oy + 1:.1f},z={oz + pz:.1f},dx=2.0,dy=2.0,dz=2.0] "
            f"run function {ns}:verb/pad/{r}"
        )
    exp_tick.append("execute if score #v_onpad ab_vflag matches 0 run scoreboard players set #v_wait ab_vflag 0")
    check(tick == exp_tick, "verb/tick: owner-only pad selectors for 9 rooms, off-pad resets wait")

    # ab_room 映射：verb.rooms 序号 r ≠ ab_room 值（gen_world.ROOM_ORDER 索引）
    check([verb_ingame._ab_room_of(r) for r in range(1, 10)] == [1, 2, 3, 8, 4, 5, 6, 7, 9],
          "_ab_room_of: fork→8, elite→4, rest→5, event→6, shop→7 (verb.rooms r ≠ ab_room)")

    # request
    req = fl("verb/request")
    ok_req = len(req) == 48 and req[0].startswith("# ")
    for r in range(1, 10):
        for j, (v, n) in enumerate(TRIGGER_ORDER):
            exp = (
                f"execute if score #run ab_phase matches 1..7 if score #run ab_room matches {verb_ingame._ab_room_of(r)} "
                f"if score @s ab_verb matches {n} run function {ns}:verb/touch/{r}/{v}"
            )
            if req[1 + (r - 1) * 5 + j] != exp:
                ok_req = False
                print(f"  [bad request] {r}/{v}: {req[1 + (r - 1) * 5 + j]}")
    ok_req &= req[-2] == (
        "execute if score #run ab_phase matches 1..7 if score @s ab_verb matches 6.. run tellraw @s "
        + json.dumps({"text": msg["trigger_hint"], "color": "yellow"}, ensure_ascii=False, separators=(",", ":"))
    )
    ok_req &= req[-1] == (
        "execute unless score #run ab_phase matches 1..7 run tellraw @s "
        + json.dumps({"text": msg["outside"], "color": "gray"}, ensure_ascii=False, separators=(",", ":"))
    )
    check(ok_req, "verb/request maps /trigger ab_verb 1..5 to 摸/听/等/说/读 for the current room, with hints")

    # reset
    rs = fl("verb/reset")
    exp_rs = ["# B4 动词层 reset（run/start 在 reset_scores 之后调用）：清旗标 / 计数 / 首触文本"]
    for r in range(1, 10):
        for v in ("m", "l", "s", "r", "w"):
            exp_rs.append(f"scoreboard players set #v{r}{v} ab_vflag 0")
        exp_rs.append(f"scoreboard players set #v{r}c ab_vflag 0")
    for h in ("#v_first", "#v_wait", "#v_onpad", "#v_show"):
        exp_rs.append(f"scoreboard players set {h} ab_vflag 0")
    exp_rs.append(f"execute in minecraft:overworld run kill @e[type=minecraft:text_display,tag=ab_verb_txt]")
    check(rs == exp_rs, f"verb/reset clears 45 flags + 9 counts + 4 runtime holders + first-touch displays ({len(rs)} lines)")

    # cleanup / hint
    check(fl("verb/cleanup")[1] == f"execute in minecraft:overworld run kill @e[type=minecraft:text_display,tag=ab_verb_txt]",
          "verb/cleanup removes first-touch displays")
    hint = fl("verb/hint")
    check(len(hint) == 2 and hint[1] == "tellraw @s " + json.dumps(
        [{"text": "◆ ", "color": "gold"}, {"text": msg["hint"], "color": "aqua"}],
        ensure_ascii=False, separators=(",", ":")), "verb/hint prints the once-per-run intro line")
    check(tellraw_json(hint[1]) == [{"text": "◆ ", "color": "gold"}, {"text": msg["hint"], "color": "aqua"}],
          "verb/hint tellraw JSON parses back")

    # hud/verb
    hv = fl("hud/verb")
    exp_hv = ["# B4 动词层侧栏行：当前房间已触层数（分数 3，在「连杀」之下）", "scoreboard players set #v_show ab_vflag 0"]
    for r in range(1, 10):
        exp_hv.append(f"execute if score #run ab_room matches {verb_ingame._ab_room_of(r)} run scoreboard players operation #v_show ab_vflag = #v{r}c ab_vflag")
    exp_hv.append("execute if score #run ab_phase matches 1..7 if score #v_show ab_vflag matches 0 run scoreboard players set §8已触§f0§8/5 ab_hud 3")
    for c in range(1, 6):
        exp_hv.append(f"execute if score #run ab_phase matches 1..7 if score #v_show ab_vflag matches {c} run scoreboard players set §8已触§f{c}§8/5 ab_hud 3")
    check(hv == exp_hv, "hud/verb shows 已触 x/5 for the current room (in-run only)")

    # ===================================================================== 5. world/setup
    ws = fl("world/setup")
    vlines = verb_ingame.world_setup_lines(game)
    check(len(ws) == 308, f"world/setup has 308 lines (291 + 5 C3-3 class-select + 3 C4 W1 codex + 3 C4 W3 daily + 6 C4 W2 ritual altars; got {len(ws)})")
    check(len(vlines) == 193, f"verb contributes 193 world/setup lines ({len(vlines)})")
    # 其后追加 B10 word-altar (3) + C4 W1 codex (3) + C4 W3 daily (3) + C4 W2 unlock/contract altars (6) = 15 行
    check(ws[-15 - len(vlines):-15] == vlines,
          "verb world lines are appended right before B10 word-altar (3) + W1 codex (3) + W3 daily (3) + W2 altars (6) setup lines")

    from collections import Counter

    kinds = Counter()
    for ln in vlines:
        if ln.startswith("#"):
            kinds["comment"] += 1
        elif "kill" in ln:
            kinds["kill"] += 1
        elif "setblock" in ln:
            kinds["setblock"] += 1
        elif "minecraft:interaction" in ln:
            kinds["interaction"] += 1
        elif "minecraft:text_display" in ln:
            kinds["label"] += 1
        else:
            kinds["other"] += 1
    check(dict(kinds) == {"comment": 2, "kill": 38, "setblock": 72, "interaction": 36, "label": 45},
          f"verb world lines: 2 comments, 38 kills, 72 setblocks, 36 hitboxes, 45 labels ({dict(kinds)})")

    vset = set(vlines)
    exp_kill = {f"execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_{v}_{r}]"
                for r in range(1, 10) for v in CLICK_KEYS}
    exp_kill |= {f"execute in minecraft:overworld run kill @e[type=minecraft:text_display,tag=ab_verb_label]",
                 f"execute in minecraft:overworld run kill @e[type=minecraft:text_display,tag=ab_verb_txt]"}
    check(exp_kill <= vset, "world/setup kills old hitboxes by 36 exact tags + label/txt displays")

    exp_blocks = set()
    exp_int = set()
    exp_labels = {}
    for r in range(1, 10):
        room = ROOMS[r - 1]
        ox, oy, oz = org(room)
        anchors = verb["anchors"][room]
        for v in CLICK_KEYS:
            ax, az = anchors[v]
            exp_blocks.add(f"execute in minecraft:overworld run setblock {ox + ax} {oy + 1} {oz + az} {verb['verbs'][v]['block']}")
            exp_int.add(
                f"execute in minecraft:overworld run summon minecraft:interaction {ox + ax + 0.5:.1f} {oy + 1:.1f} {oz + az + 0.5:.1f} "
                f'{{Tags:["ab_verb_{v}_{r}"],width:1.1f,height:2.0f,response:1b}}'
            )
            exp_labels[(r, v)] = (ox + ax + 0.5, oy + float(labels["y"]), oz + az + 0.5)
        px, pz = anchors["w"]
        for dx in (0, 1):
            for dz in (0, 1):
                exp_blocks.add(f"execute in minecraft:overworld run setblock {ox + px + dx} {oy} {oz + pz + dz} {verb['verbs']['w']['block']}")
        exp_labels[(r, "w")] = (ox + px + 1.0, oy + float(labels["y"]), oz + pz + 1.0)
    check(exp_blocks <= vset and sum(1 for ln in vlines if "setblock" in ln) == 72,
          "72 setblocks: 36 touch stones at y=252 + 36 pad blocks (2x2) at y=251")
    check(exp_int <= vset and sum(1 for ln in vlines if "summon minecraft:interaction" in ln) == 36,
          "36 interactions at touch stones, exact single-tag NBT (width 1.1, height 2.0, response 1b)")

    label_lines = [ln for ln in vlines if "ab_verb_label" in ln and "summon" in ln]
    ok_label = len(label_lines) == 45
    seen = set()
    for ln in label_lines:
        m = re.match(
            r"^execute in minecraft:overworld run summon minecraft:text_display "
            r"(-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?) (\{.*\})$", ln)
        if not m:
            ok_label = False
            continue
        x, y, z, nbt = float(m.group(1)), float(m.group(2)), float(m.group(3)), m.group(4)
        tags = nbt_tags(nbt)
        if len(tags) != 2 or tags[0] != "ab_verb_label" or not tags[1].startswith("ab_verb_"):
            ok_label = False
            continue
        _ab, _verb, v, rs = tags[1].split("_")
        rr = int(rs)
        seen.add((rr, v))
        ex, ey, ez = exp_labels.get((rr, v), (None, None, None))
        tm = re.search(r"text:'(\{.*?\})',background:", nbt)
        tjson = json.loads(tm.group(1)) if tm else None
        sc = re.search(r"scale:\[([0-9.]+)f,", nbt)
        lw = re.search(r"line_width:(\d+)", nbt)
        if not (ex is not None and close(x, ex) and close(y, ey) and close(z, ez) and balanced(nbt)
                and tjson == {"text": verb["verbs"][v]["label"], "color": labels["color"]}
                and sc is not None and close(float(sc.group(1)), float(labels["scale"]))
                and lw is not None and int(lw.group(1)) == int(labels["line_width"])):
            ok_label = False
            print(f"  [bad label] {tags[1]}: ({x},{y},{z}) vs ({ex},{ey},{ez}) {tjson}")
    check(ok_label and seen == {(r, v) for r in range(1, 10) for v in VERB_KEYS},
          "45 single-char labels ('摸/听/说/读/等') sit above their anchors (gray, 0.55, line_width 100)")

    # ===================================================================== 6. 接线
    start = fl("run/start")
    idx = lambda name: next(i for i, ln in enumerate(start) if ln == name)
    try:
        order = [idx("execute in minecraft:overworld run function abyss:world/setup"),
                 idx("function abyss:run/reset_scores"), idx("function abyss:verb/reset"),
                 idx("function abyss:echo/apply")]
        check(order == sorted(order) and len(set(order)) == 4,
              "run/start order: world/setup -> reset_scores -> verb/reset -> echo/apply")
    except StopIteration:
        check(False, "run/start order: world/setup -> reset_scores -> verb/reset -> echo/apply")
    try:
        check(idx("function abyss:run/open_draft") < idx("function abyss:verb/hint")
              < idx("playsound minecraft:block.beacon.activate master @s ~ ~ ~ 0.6 1.3"),
              "run/start calls verb/hint after open_draft, before the start sound")
    except StopIteration:
        check(False, "run/start calls verb/hint after open_draft, before the start sound")

    cleanup = fl("run/cleanup")
    ci = next(i for i, ln in enumerate(cleanup) if "tag=ab_verb" in ln) if any("tag=ab_verb" in ln for ln in cleanup) else -1
    check("function abyss:verb/cleanup" in cleanup
          and cleanup.index("function abyss:verb/cleanup") > next(i for i, ln in enumerate(cleanup) if "kill @e[type=item" in ln)
          and cleanup.index("function abyss:verb/cleanup") < next(i for i, ln in enumerate(cleanup) if ln.startswith("bossbar set abyss:boss players")),
          "run/cleanup clears first-touch displays after item sweep, before HUD reset")

    tickf = fl("tick")
    check(tickf[-2:] == ["function abyss:echo/tick", "function abyss:verb/tick"], "tick ends with echo/tick then verb/tick")

    loadf = fl("load")
    check("scoreboard objectives add ab_vflag dummy" in loadf, "load adds dummy objective ab_vflag")
    check("scoreboard objectives add ab_verb trigger" in loadf, "load adds trigger objective ab_verb")
    missing = [ln for ln in verb_ingame.load_lines() if ln not in loadf]
    check(not missing and len(verb_ingame.load_lines()) == 58,
          f"load zero-inits 45 flags + 9 counts + 4 holders with add 0 ({len(missing)} missing)")
    check(any("ab_echo" in ln for ln in loadf) or any("ab_echo_pid" in ln for ln in loadf),
          "load still carries B3 echo zero-init (no regression)")

    trig = fl("player/triggers")
    check(f"execute if score @s ab_verb matches 1.. run function {ns}:verb/request" in trig,
          "player/triggers dispatches ab_verb to verb/request")
    check("scoreboard players enable @s ab_verb" in trig and "scoreboard players set @s ab_verb 0" in trig,
          "player/triggers enables and resets ab_verb")

    helpf = fl("lobby/help")
    help_verb = [ln for ln in helpf if msg["help_line"] in ln]
    check(len(help_verb) == 1 and '"color":"aqua"' in help_verb[0], "help line 12 explains the five touchpoints (aqua)")
    check(any("11. 营地环着十二块碑" in ln for ln in helpf), "help still lists the B2 stele line (no regression)")

    upd = fl("hud/sidebar_update")
    check(upd[-1] == f"function {ns}:hud/confirm" and upd[-2] == f"function {ns}:hud/verb"
          and upd[-3] == f"function {ns}:hud/kills",
          "hud/sidebar_update calls hud/verb then hud/confirm after kills, last")

    # build.py source guards
    src = (PROJECT / "tools" / "build.py").read_text(encoding="utf-8")
    guards = {
        "import verb_ingame": "import verb_ingame" in src,
        "TRIGGERS includes ab_verb": '"ab_read", "ab_verb",' in src and '"ab_word", "ab_soothe", "ab_altar"]' in src,
        "VERB_ARCHIVE_OBJECTIVES": 'VERB_ARCHIVE_OBJECTIVES = ["ab_vflag"]' in src,
        "objective list includes VERB_ARCHIVE_OBJECTIVES": "+ VERB_ARCHIVE_OBJECTIVES" in src,
        "top-level keys include verb": '"shop", "stele", "echo", "verb", "confirm", "flip",' in src and '"presence", "word_altar", "codex")' in src,
        "validate_config try verb": "verb_ingame.validate_config(game, ROOT)" in src,
        "build_verb defined + called": "def build_verb" in src and "self.build_verb()" in src,
        "build_load calls verb load_lines": "verb_ingame.load_lines()" in src,
        "build_world appends verb world lines": "verb_ingame.world_setup_lines(self.game)" in src,
        "verb wiring lines": all(s in src for s in (
            '"function abyss:verb/tick"', '"function abyss:verb/cleanup"', '"function abyss:verb/hint"',
            '"function abyss:verb/reset"', '"function abyss:hud/verb"',
            'elif t == "ab_verb":', "execute if score @s ab_verb matches 1.. run function abyss:verb/request",
        )),
    }
    for k, ok in guards.items():
        check(ok, f"build.py: {k}")

    # ===================================================================== 7. 静态护栏
    verb_all = verb_files + [f"data/{ns}/functions/hud/verb.mcfunction"]
    allowed_start = ("scoreboard players ", "execute ", "tellraw ", "playsound ", "function ", "advancement revoke ", "#")
    bad_lines: list[str] = []
    bad_refs: list[str] = []
    for rel in verb_all:
        for ln in files[rel].splitlines():
            if ln.startswith("#") or not ln.strip():
                continue
            if not ln.startswith(allowed_start):
                bad_lines.append(f"{rel}: {ln[:80]}")
            if "data modify" in ln or "merge" in ln or ">=" in ln or "<=" in ln:
                bad_lines.append(f"{rel}: forbidden construct: {ln[:80]}")
            for ref in re.findall(r"function abyss:([a-z0-9_/]+)", ln):
                if f"data/{ns}/functions/{ref}.mcfunction" not in files:
                    bad_refs.append(f"{rel} -> abyss:{ref}")
            if "tellraw @s " in ln:
                try:
                    tellraw_json(ln)
                except Exception as exc:  # noqa: BLE001
                    bad_lines.append(f"{rel}: bad tellraw JSON: {exc}")
            if "summon minecraft:text_display" in ln:
                nbt = ln[ln.index("{"):]
                if not balanced(nbt):
                    bad_lines.append(f"{rel}: unbalanced NBT: {ln[:60]}")
    check(not bad_lines, f"verb functions use only whitelisted commands / JSON / balanced NBT ({len(bad_lines)} bad)")
    for bl in bad_lines[:8]:
        print("  [bad]", bl)
    check(not bad_refs, f"every function reference resolves ({len(bad_refs)} unresolved)")
    for br in bad_refs[:8]:
        print("  [ref]", br)

    # 分数只落 ab_vflag / ab_hud / ab_room / ab_phase 等既有 objective；无字面量比较
    obj_names = {}
    for rel in verb_all:
        for ln in files[rel].splitlines():
            if ln.startswith("#"):
                continue
            for m in re.finditer(r"players (?:set|add|operation|reset) [^ ]+ ([a-z_]+)", ln):
                obj_names.setdefault(m.group(1), 0)
                obj_names[m.group(1)] += 1
            for m in re.finditer(r"score [^ ]+ ([a-z_]+)", ln):
                obj_names.setdefault(m.group(1), 0)
                obj_names[m.group(1)] += 1
    check(set(obj_names) <= {"ab_vflag", "ab_hud", "ab_room", "ab_phase", "ab_verb"},
          f"verb functions only touch known objectives ({sorted(obj_names)})")

    # help / load 的 JSON 也可解析
    try:
        for ln in help_verb:
            tellraw_json(ln)
        check(True, "help line tellraw JSON parses")
    except Exception as exc:  # noqa: BLE001
        check(False, f"help line tellraw JSON parses ({exc})")

    # 触石方块与 gen_world 房间模板不撞家具（validate_config 已逐格检查；这里做一次端到端抽查）
    import gen_world

    ok_spot = True
    for r in range(1, 10):
        room = ROOMS[r - 1]
        tpl = gen_world.build_room(room)
        anchors = verb["anchors"][room]
        for v in CLICK_KEYS:
            ax, az = anchors[v]
            for y in (1, 2, 3, 4, 5):
                idxv = tpl._blocks.get((ax, y, az))
                blk = "air" if idxv is None else str(tpl._palette[idxv][0]).replace("minecraft:", "")
                ok_spot &= blk in ("air", "cave_air", "void_air")
        px, pz = anchors["w"]
        for dx in (0, 1):
            for dz in (0, 1):
                idxv = tpl._blocks.get((px + dx, 0, pz + dz))
                blk = "air" if idxv is None else str(tpl._palette[idxv][0]).replace("minecraft:", "")
                ok_spot &= blk not in ("air", "cave_air", "void_air")
    check(ok_spot, "all 36 touch stones sit in air, all pad footprints have solid floor (gen_world check)")

    # ===================================================================== 结果
    print()
    if FAILS:
        print(f"RESULT: {PASSED} PASS, {len(FAILS)} FAIL")
        for f in FAILS:
            print("  FAIL:", f)
        return 1
    print(f"RESULT: {PASSED} PASS, 0 FAIL")
    return 0


if __name__ == "__main__":
    sys.exit(main())
