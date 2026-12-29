"""B10 投词祭坛 · 离线验收（无服务器）。

覆盖：
  1. 配置校验：word_altar 正例（event 房 / 锚点 / 桥水路三地块 / 11 词表 / 7 条文案）
     + 反例（缺键 / 坏坐标 / 地块越界重叠 / 词表缺漏 / 文案越界、含「你」、引号、
       占位符错误、textlint 违规）
  2. 读碑掉词：stele/read/{K} 挂接 word_altar/read/{K}；条目 → 家族末字 → 词编号
     的确定性（池 87 条全覆盖）；每槽一次磨损、一次携一字、空手才掉字
  3. 祭坛投词：ab_altar 触发 + altar_offer 进度；词 → 桥 / 水 / 路固定映射；
     首次 raise（place template）/ 重复 again；投词消耗持字；apply 复原
  4. 生成器：gen_world 三个 5x3x3 一寸结构 NBT（自检 + 确定性 + 落在奇遇房空地块）
  5. 接线：load 目标/零初始化、player/triggers、run/start、world/setup、lobby/help 第 14 条
  6. 静态护栏 + lint_corpus 分类与全量计数

运行：python tests/test_word_altar_ingame.py
"""

from __future__ import annotations

import copy
import importlib.util
import json
import re
import sys
import tempfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT / "tools"))

import gen_world  # noqa: E402
import lint_corpus  # noqa: E402
import stele_ingame  # noqa: E402
import textlint  # noqa: E402
import word_altar_ingame  # noqa: E402

spec = importlib.util.spec_from_file_location("abyss_build_b10", PROJECT / "tools" / "build.py")
mod = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(mod)

FAILS: list[str] = []
PASSED = 0

EXPECTED_WORDS = {
    "字": "bridge", "遇": "bridge", "遗": "bridge",
    "去": "water", "竟": "water", "歇": "water",
    "章": "road", "取": "road", "物": "road", "伏": "road", "刃": "road",
}
EXPECTED_FUNCTIONS = sorted(
    ["word_altar/read_map", "word_altar/drop", "word_altar/worn", "word_altar/full",
     "word_altar/empty", "word_altar/offer", "word_altar/offer_adv", "word_altar/offer_word",
     "word_altar/apply"]
    + [f"word_altar/read/{s}" for s in range(1, 13)]
    + [f"word_altar/offer/{e}" for e in ("bridge", "water", "road")]
    + [f"word_altar/raise/{e}" for e in ("bridge", "water", "road")]
    + [f"word_altar/again/{e}" for e in ("bridge", "water", "road")]
    + [f"word_altar/place/{e}" for e in ("bridge", "water", "road")]
)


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


def json_after(line: str, marker: str):
    idx = line.index(marker) + len(marker)
    return json.loads(line[idx:])


def jstr(value: str) -> str:
    """紧凑 JSON 文本里转义后的中文串（用于子串断言）。"""
    return json.dumps(value, ensure_ascii=False)


def main() -> int:
    game = mod.load_game()
    ns = game["namespace"]
    cfg = game["word_altar"]
    pool = stele_ingame.load_pool(game, PROJECT)
    families = game["stele"]["families"]
    event_origin = game["world"]["rooms"]["event"]
    words = cfg["words"]
    messages = cfg["messages"]
    labels = {e: cfg["effects"][e]["label"] for e in ("bridge", "water", "road")}

    def full(rel: str) -> str:
        return files[f"data/{ns}/functions/{rel}.mcfunction"]

    def fl(rel: str) -> list[str]:
        return full(rel).splitlines()

    # ===================================================================== 1. 正例
    ctx = word_altar_ingame.validate_config(game)
    check(isinstance(ctx, dict), "validate_config returns context")
    check(ctx["room"] == "event" and ctx["room"] in game["world"]["rooms"],
          "room = event (exists in world.rooms)")
    check(ctx["pos"] == (2057.0, 252.0, 1949.5), f"altar world position = origin + anchor {ctx['pos']}")
    check(ctx["width"] == 1.8 and ctx["height"] == 2.8, "interaction size = 1.8 x 2.8")
    check([ctx["effects"][e]["label"] for e in ("bridge", "water", "road")] == ["桥", "水", "路"],
          "effect labels: 桥 / 水 / 路")
    check(ctx["effects"]["bridge"]["site_world"] == [2063, 252, 1946]
          and ctx["effects"]["water"]["site_world"] == [2063, 252, 1949]
          and ctx["effects"]["road"]["site_world"] == [2063, 252, 1952],
          "three one-inch sites anchored in the event room (15/1/10, 15/1/13, 15/1/16)")
    check(ctx["words"] == {w: i for i, w in enumerate(EXPECTED_WORDS, start=1)},
          "word ids 1..11 follow game.json order")
    check(ctx["word_effect"] == EXPECTED_WORDS, "word -> effect table is the fixed B10 table")
    check(ctx["id_to_word"] == {i: w for w, i in ctx["words"].items()}, "id_to_word is inverse of words")
    check(set(ctx["entry_word"]) == {e["id"] for e in pool["entries"]} and len(ctx["entry_word"]) == 87,
          "all 87 stele pool entries get a deterministic word")
    ok = True
    for e in pool["entries"]:
        fam = families[stele_ingame.family_for_bucket(e["bucket"])]
        if ctx["entry_word"][e["id"]] != fam[-1]:
            ok = False
            break
    check(ok, "entry word = last char of its stele family name (无字→字 ... 交刃→刃)")
    check(sorted(ctx["entry_runs"], key=lambda r: r[0])[0][0] == 1
          and sorted(ctx["entry_runs"], key=lambda r: r[0])[-1][1] == 87,
          "entry_runs cover pool entry ids 1..87")
    check(word_altar_ingame.validate_config(game) == ctx, "validate_config is deterministic")
    check(word_altar_ingame.OBJECTIVE == "ab_waltar" and len("ab_waltar") <= 16,
          "objective ab_waltar fits 16-char limit")
    check(word_altar_ingame.TRIGGER == "ab_altar" and len("ab_altar") <= 16,
          "trigger ab_altar fits 16-char limit")

    # ===================================================================== 2. 反例
    def bad(label: str, mutate) -> None:
        g = copy.deepcopy(game)
        mutate(g)
        expect_raise(label, lambda: word_altar_ingame.validate_config(g))

    bad("word_altar block missing", lambda g: g.pop("word_altar"))
    bad("word_altar not an object", lambda g: g.__setitem__("word_altar", []))
    for key in word_altar_ingame.REQUIRED_KEYS:
        bad(f"word_altar missing {key}", lambda g, k=key: g["word_altar"].pop(k))
    bad("unknown room", lambda g: g["word_altar"].__setitem__("room", "camp2"))
    bad("anchor wrong length", lambda g: g["word_altar"].__setitem__("anchor", [9.0, 1.0]))
    bad("anchor non-numeric", lambda g: g["word_altar"].__setitem__("anchor", [9.0, "1", 13.5]))
    bad("anchor bool", lambda g: g["word_altar"].__setitem__("anchor", [9.0, True, 13.5]))
    bad("width 0", lambda g: g["word_altar"].__setitem__("width", 0))
    bad("width too big", lambda g: g["word_altar"].__setitem__("width", 9))
    bad("height bool", lambda g: g["word_altar"].__setitem__("height", True))
    bad("effects not object", lambda g: g["word_altar"].__setitem__("effects", []))
    bad("effects missing water", lambda g: g["word_altar"]["effects"].pop("water"))
    bad("effects extra sea", lambda g: g["word_altar"]["effects"].__setitem__(
        "sea", copy.deepcopy(g["word_altar"]["effects"]["water"])))
    for key in ("label", "structure", "site"):
        bad(f"effect missing {key}", lambda g, k=key: g["word_altar"]["effects"]["bridge"].pop(k))
    bad("label empty", lambda g: g["word_altar"]["effects"]["bridge"].__setitem__("label", ""))
    bad("label too long", lambda g: g["word_altar"]["effects"]["bridge"].__setitem__("label", "长桥长桥长"))
    bad("label contains 你", lambda g: g["word_altar"]["effects"]["bridge"].__setitem__("label", "你"))
    bad("label has single quote", lambda g: g["word_altar"]["effects"]["bridge"].__setitem__("label", "桥'"))
    bad("label fails textlint narrative (metaphor)", lambda g: g["word_altar"]["effects"]["bridge"].__setitem__("label", "像桥"))
    bad("bad structure id", lambda g: g["word_altar"]["effects"]["bridge"].__setitem__(
        "structure", "word_altar/other"))
    bad("site wrong length", lambda g: g["word_altar"]["effects"]["bridge"].__setitem__("site", [15, 1]))
    bad("site non-int", lambda g: g["word_altar"]["effects"]["bridge"].__setitem__("site", [15, 1.0, 10]))
    bad("site y != 1", lambda g: g["word_altar"]["effects"]["bridge"].__setitem__("site", [15, 2, 10]))
    bad("site x out of bounds", lambda g: g["word_altar"]["effects"]["bridge"].__setitem__("site", [24, 1, 10]))
    bad("site z out of bounds", lambda g: g["word_altar"]["effects"]["bridge"].__setitem__("site", [15, 1, 25]))
    bad("sites overlap", lambda g: g["word_altar"]["effects"]["bridge"].__setitem__("site", [15, 1, 13]))
    bad("words not object", lambda g: g["word_altar"].__setitem__("words", []))
    bad("words empty", lambda g: g["word_altar"].__setitem__("words", {}))
    bad("words missing 字", lambda g: g["word_altar"]["words"].pop("字"))
    bad("words extra 雨", lambda g: g["word_altar"]["words"].__setitem__("雨", "water"))
    bad("word maps to unknown effect", lambda g: g["word_altar"]["words"].__setitem__("字", "sea"))
    bad("words do not cover road", lambda g: [g["word_altar"]["words"].__setitem__(w, "bridge")
                                              for w in ("章", "取", "物", "伏", "刃")])
    bad("families last char mismatch", lambda g: g["stele"]["families"].__setitem__("white", "白碑"))
    bad("stele slots != 12", lambda g: g["stele"].__setitem__("slots", 8))
    bad("messages not object", lambda g: g["word_altar"].__setitem__("messages", []))
    for key in word_altar_ingame.REQUIRED_MESSAGES:
        bad(f"message missing {key}", lambda g, k=key: g["word_altar"]["messages"].pop(k))
    bad("message extra key", lambda g: g["word_altar"]["messages"].__setitem__("extra", "多余"))
    for key in word_altar_ingame.REQUIRED_MESSAGES:
        bad(f"message {key} empty", lambda g, k=key: g["word_altar"]["messages"].__setitem__(k, ""))
        bad(f"message {key} whitespace", lambda g, k=key: g["word_altar"]["messages"].__setitem__(k, " 文 "))
    bad("gain missing {word}", lambda g: g["word_altar"]["messages"].__setitem__("gain", "碑名磨掉末字。"))
    bad("raised missing {word}", lambda g: g["word_altar"]["messages"].__setitem__("raised", "祭坛收下，{label}长出一寸。"))
    bad("raised missing {label}", lambda g: g["word_altar"]["messages"].__setitem__("raised", "祭坛收下{word}，长出一寸。"))
    bad("worn has unexpected {foo}", lambda g: g["word_altar"]["messages"].__setitem__("worn", "这块碑磨掉一字，{foo}。"))
    bad("message too long (91 chars)", lambda g: g["word_altar"]["messages"].__setitem__("worn", "长" * 91))
    bad("message contains 你", lambda g: g["word_altar"]["messages"].__setitem__("worn", "这块碑已磨掉一字，你别再读。"))
    bad("message contains Chinese quote", lambda g: g["word_altar"]["messages"].__setitem__("worn", "碑名磨掉“字”。"))
    bad("message contains corner quote", lambda g: g["word_altar"]["messages"].__setitem__("worn", "碑名磨掉「字」。"))
    bad("message contains newline", lambda g: g["word_altar"]["messages"].__setitem__("worn", "第一行\n第二行"))
    bad("message contains single quote", lambda g: g["word_altar"]["messages"].__setitem__("worn", "碑名磨掉'字'。"))
    bad("message fails textlint ui (metaphor)", lambda g: g["word_altar"]["messages"].__setitem__("worn", "祭坛像在等。"))
    bad("message fails textlint ui (not_x_is_y)", lambda g: g["word_altar"]["messages"].__setitem__("worn", "不是桥，是路。"))
    bad("message fails textlint ui (explanation)", lambda g: g["word_altar"]["messages"].__setitem__("worn", "因为碑空了。"))
    bad("message fails textlint ui (epiphany)", lambda g: g["word_altar"]["messages"].__setitem__("worn", "它忽然懂了。"))
    bad("help_line > 90", lambda g: g["word_altar"]["messages"].__setitem__("help_line", "说" * 91))
    # build.validate_config 也应把坏 word_altar 包成 ConfigError
    g = copy.deepcopy(game)
    g["word_altar"]["messages"]["worn"] = "你来了。"
    expect_raise("build.validate_config rejects bad word_altar", lambda: mod.validate_config(g))

    # ===================================================================== 3. 生成物
    files = mod.build_pack(game)
    files2 = mod.build_pack(game)
    check(files == files2, "build_pack is deterministic (two builds byte-identical)")
    fn_files = sorted(k for k in files if f"data/{ns}/functions/" in k)
    wa_files = sorted(k for k in files if f"data/{ns}/functions/word_altar/" in k)
    expected_files = [f"data/{ns}/functions/{name}.mcfunction" for name in EXPECTED_FUNCTIONS]
    check(wa_files == expected_files, f"abyss:word_altar/* = 33 functions exactly (got {len(wa_files)})")
    check(len(fn_files) == 1136, f"pack has 1136 abyss functions (956 + 140 C3-1 + 6 HUD + 23 P3 + 11 C4 W3 daily; got {len(fn_files)})")
    check(len(files) == 1348, f"pack has 1348 files (1083 + 224 C3-1 + 6 HUD + 23 P3 + 11 funcs + 1 advancement; got {len(files)})")

    # --- 进度：altar_offer
    adv = json.loads(files[f"data/{ns}/advancements/altar_offer.json"])
    crit = adv.get("criteria", {})
    c = crit.get("c", {})
    ent = c.get("conditions", {}).get("entity", {})
    check(set(crit) == {"c"}
          and c.get("trigger") == "minecraft:player_interacted_with_entity"
          and ent.get("type") == "minecraft:interaction"
          and "ab_altar_int" in str(ent.get("nbt", "")) and "Tags" in str(ent.get("nbt", ""))
          and adv.get("rewards", {}).get("function") == f"{ns}:word_altar/offer_adv",
          "altar_offer advancement: interact with ab_altar_int interaction -> word_altar/offer_adv")

    # --- 读碑挂接：stele/read/{K}
    for slot in range(1, 13):
        text = full(f"stele/read/{slot}")
        lines = text.splitlines()
        hook = f"execute if score #st_read ab_stele matches 1.. run function {ns}:word_altar/read/{slot}"
        check(hook in lines, f"stele/read/{slot}: calls word_altar/read/{slot}")
        check(lines[-1] == "execute if score #st_read ab_stele matches 1.. run function abyss:stele/read_show",
              f"stele/read/{slot}: still ends with read_show (B2 contract kept)")
        check(lines.index(hook) < len(lines) - 1, f"stele/read/{slot}: hook runs before read_show")

    # --- 条目 → 词编号映射（逐条展开生成行，独立核对）
    read_map = fl("word_altar/read_map")
    check(read_map[1] == "scoreboard players set #wa_word ab_waltar 0",
          "read_map: resets #wa_word to 0 first")
    range_re = re.compile(
        r"^execute if score #st_read ab_stele matches (\d+)(?:\.\.(\d+))? run "
        r"scoreboard players set #wa_word ab_waltar (\d+)$")
    mapped: dict[int, int] = {}
    ok = True
    for ln in read_map[2:]:
        m = range_re.match(ln)
        if not m:
            ok = False
            break
        lo = int(m.group(1))
        hi = int(m.group(2)) if m.group(2) else lo
        wid = int(m.group(3))
        for eid in range(lo, hi + 1):
            if eid in mapped:
                ok = False
            mapped[eid] = wid
    check(ok, "read_map: every line has the expected execute/scoreboard shape")
    check(set(mapped) == set(range(1, 88)), "read_map: covers entry ids 1..87 exactly once")
    check(all(mapped[e["id"]] == ctx["words"][ctx["entry_word"][e["id"]]] for e in pool["entries"]),
          "read_map: entry id -> family last char -> word id matches config")
    check(len(read_map) - 2 <= 11, f"read_map: contiguous runs compress the map to {len(read_map) - 2} lines")

    # --- 读碑掉词：read/{slot}（每槽一次磨损 / 手中有字不掉 / 空手才掉）
    for slot in range(1, 13):
        lines = fl(f"word_altar/read/{slot}")
        check("scoreboard players set #wa_fresh ab_waltar 0" in lines
              and f"function {ns}:word_altar/read_map" in lines,
              f"word_altar/read/{slot}: resets fresh flag and maps entry -> word")
        check(f"execute if score #wa_word ab_waltar matches 1.. if score #worn{slot} ab_waltar matches 1 "
              f"run function {ns}:word_altar/worn" in lines,
              f"word_altar/read/{slot}: worn slot -> worn (no second drop)")
        check(f"execute if score #wa_word ab_waltar matches 1.. if score #worn{slot} ab_waltar matches 0 "
              f"if score @s ab_waltar matches 1.. run function {ns}:word_altar/full" in lines,
              f"word_altar/read/{slot}: fresh slot but hand already holds a word -> full")
        check(f"execute if score #wa_word ab_waltar matches 1.. if score #worn{slot} ab_waltar matches 0 "
              f"unless score @s ab_waltar matches 1.. run scoreboard players set #wa_fresh ab_waltar 1" in lines,
              f"word_altar/read/{slot}: fresh slot + empty hand -> fresh=1")
        check(f"execute if score #wa_fresh ab_waltar matches 1 run scoreboard players set #worn{slot} ab_waltar 1" in lines,
              f"word_altar/read/{slot}: fresh -> marks slot {slot} worn")
        check(f"execute if score #wa_fresh ab_waltar matches 1 run function {ns}:word_altar/drop" in lines,
              f"word_altar/read/{slot}: fresh -> drop word")
        check(lines.index(f"execute if score #wa_fresh ab_waltar matches 1 run scoreboard players set #worn{slot} ab_waltar 1")
              < lines.index(f"execute if score #wa_fresh ab_waltar matches 1 run function {ns}:word_altar/drop"),
              f"word_altar/read/{slot}: wear is marked before drop")

    drop = fl("word_altar/drop")
    check(drop[1] == "scoreboard players operation @s ab_waltar = #wa_word ab_waltar",
          "drop: writes #wa_word into @s ab_waltar")
    for word, wid in ctx["words"].items():
        rendered = messages["gain"].format(word=word)
        want = (f"execute if score @s ab_waltar matches {wid} run tellraw @s "
                + json.dumps({"text": rendered, "color": "aqua"}, ensure_ascii=False, separators=(",", ":")))
        check(want in drop, f"drop: word id {wid} ({word}) announces gain message")
    check(any("playsound minecraft:block.amethyst_block.chime" in ln for ln in drop),
          "drop: plays amethyst chime")
    check(not any(messages["gain"].format(word="你") in ln for ln in drop), "drop: no 你 in output")

    check(json_after(fl("word_altar/worn")[1], "tellraw @s ")["text"] == messages["worn"],
          "worn: prints worn message")
    check(json_after(fl("word_altar/full")[1], "tellraw @s ")["text"] == messages["full"],
          "full: prints full message")
    check(json_after(fl("word_altar/empty")[1], "tellraw @s ")["text"] == messages["empty"],
          "empty: prints empty message")

    # --- 祭坛投词入口
    offer = fl("word_altar/offer")
    offer_if = f"execute if score @s ab_waltar matches 1..11 run function {ns}:word_altar/offer_word"
    offer_unless = f"execute unless score @s ab_waltar matches 1..11 run function {ns}:word_altar/empty"
    check(offer_if in offer, "offer: held word 1..11 -> offer_word")
    check(offer_unless in offer, "offer: empty/unset hand -> empty")
    # 回归（2026-12-29 实机 E2E）：offer_word 成功会清 @s ab_waltar；empty 判定必须在其之前，
    # 否则成功后追加空手提示。见 docs/research/2026-12-29-b10-word-altar-e2e.md。
    check(offer.index(offer_unless) < offer.index(offer_if),
          "offer: empty check precedes offer_word (success must not append empty message)")
    offer_adv = fl("word_altar/offer_adv")
    check(offer_adv[1] == f"function {ns}:word_altar/offer"
          and offer_adv[2] == f"advancement revoke @s only {word_altar_ingame.ADVANCEMENT}",
          "offer_adv: offers then revokes abyss:altar_offer")

    offer_word = fl("word_altar/offer_word")
    check(offer_word[1] == "scoreboard players set #wa_word ab_waltar 0",
          "offer_word: clears #wa_word before dispatch")
    for word, wid in ctx["words"].items():
        check(f"execute if score @s ab_waltar matches {wid} run scoreboard players set #wa_word ab_waltar {wid}" in offer_word,
              f"offer_word: copies held word id {wid} ({word})")
    dispatch: dict[int, str] = {}
    drx = re.compile(
        r"^execute if score #wa_word ab_waltar matches (\d+)(?:\.\.(\d+))? run "
        r"function abyss:word_altar/offer/(bridge|water|road)$")
    ok = True
    for ln in offer_word[2 + len(ctx["words"]):]:
        m = drx.match(ln)
        if not m:
            ok = False
            break
        lo = int(m.group(1))
        hi = int(m.group(2)) if m.group(2) else lo
        for wid in range(lo, hi + 1):
            dispatch[wid] = m.group(3)
    check(ok, "offer_word: effect dispatch lines have the expected shape")
    check(set(dispatch) == set(ctx["words"].values()),
          "offer_word: every word id dispatches to exactly one effect")
    check(all(dispatch[wid] == EXPECTED_WORDS[word] for word, wid in ctx["words"].items()),
          "offer_word: deterministic word -> bridge/water/road dispatch")

    for eff in ("bridge", "water", "road"):
        label = labels[eff]
        lines = fl(f"word_altar/offer/{eff}")
        check(f"execute if score #raised_{eff} ab_waltar matches 1 run function {ns}:word_altar/again/{eff}" in lines,
              f"offer/{eff}: already raised -> again/{eff}")
        check(f"execute if score #raised_{eff} ab_waltar matches 0 run function {ns}:word_altar/raise/{eff}" in lines,
              f"offer/{eff}: not raised -> raise/{eff}")
        check(lines[-1] == "scoreboard players set @s ab_waltar 0",
              f"offer/{eff}: always consumes the held word")
        raise_lines = fl(f"word_altar/raise/{eff}")
        check(f"scoreboard players set #raised_{eff} ab_waltar 1" in raise_lines,
              f"raise/{eff}: sets #raised_{eff}=1")
        place_call = f"function {ns}:word_altar/place/{eff}"
        check(place_call in raise_lines, f"raise/{eff}: calls place/{eff}")
        check(any("playsound minecraft:block.beacon.activate" in ln for ln in raise_lines),
              f"raise/{eff}: plays beacon activate")
        again_lines = fl(f"word_altar/again/{eff}")
        check(not any("place template" in ln or f"place/{eff}" in ln for ln in again_lines),
              f"again/{eff}: never re-places the template")
        for word, wid in ctx["words"].items():
            if EXPECTED_WORDS[word] != eff:
                continue
            msg = messages["raised"].format(word=word, label=label)
            want = (f"execute if score #wa_word ab_waltar matches {wid} run tellraw @s "
                    + json.dumps({"text": msg, "color": "green"}, ensure_ascii=False, separators=(",", ":")))
            check(want in raise_lines, f"raise/{eff}: word {word} -> raised message")
            msg2 = messages["already"].format(word=word, label=label)
            want2 = (f"execute if score #wa_word ab_waltar matches {wid} run tellraw @s "
                     + json.dumps({"text": msg2, "color": "gray"}, ensure_ascii=False, separators=(",", ":")))
            check(want2 in again_lines, f"again/{eff}: word {word} -> already message")

        place_lines = fl(f"word_altar/place/{eff}")
        wx, wy, wz = ctx["effects"][eff]["site_world"]
        cmd = f"execute in minecraft:overworld run place template abyss:word_altar/{eff} {wx} {wy} {wz}"
        check(cmd in place_lines, f"place/{eff}: places abyss:word_altar/{eff} at {wx} {wy} {wz}")
        check(sum(1 for ln in place_lines if ln.startswith("execute ")) == 1,
              f"place/{eff}: exactly one placement command")

    apply_lines = fl("word_altar/apply")
    for eff in ("bridge", "water", "road"):
        check(f"execute if score #raised_{eff} ab_waltar matches 1 run function {ns}:word_altar/place/{eff}" in apply_lines,
              f"apply: re-places {eff} only when raised")
    check(not any("tellraw" in ln for ln in apply_lines), "apply: silent (no chat spam on run start)")

    # ===================================================================== 4. 接线
    loadf = fl("load")
    check("scoreboard objectives add ab_waltar dummy" in loadf, "load adds dummy objective ab_waltar")
    check("scoreboard objectives add ab_altar trigger" in loadf, "load adds trigger objective ab_altar")
    for slot in range(1, 13):
        check(f"scoreboard players add #worn{slot} ab_waltar 0" in loadf,
              f"load zero-inits #worn{slot} with add 0 (reload-safe)")
    for eff in ("bridge", "water", "road"):
        check(f"scoreboard players add #raised_{eff} ab_waltar 0" in loadf,
              f"load zero-inits #raised_{eff} with add 0 (reload-safe)")

    trig = fl("player/triggers")
    check(f"execute if score @s ab_altar matches 1.. run function {ns}:word_altar/offer" in trig,
          "player/triggers routes ab_altar 1.. -> word_altar/offer")
    check("scoreboard players set @s ab_altar 0" in trig and "scoreboard players enable @s ab_altar" in trig,
          "player/triggers resets and re-enables ab_altar")
    check(trig.index(f"execute if score @s ab_altar matches 1.. run function {ns}:word_altar/offer")
          < trig.index("scoreboard players set @s ab_altar 0"),
          "player/triggers dispatches ab_altar before resetting it")
    check(sum(1 for ln in trig if "enable @s ab_altar" in ln) == 1,
          "player/triggers enables ab_altar exactly once")

    start = fl("run/start")
    check("function abyss:word_altar/apply" in start, "run/start calls word_altar/apply")
    setup_i = next((i for i, ln in enumerate(start) if "function abyss:world/setup" in ln), -1)
    check(0 <= setup_i < start.index("function abyss:word_altar/apply"),
          "run/start: word_altar/apply runs after world/setup re-places rooms")
    check(start.index("function abyss:echo/apply") < start.index("function abyss:word_altar/apply"),
          "run/start: word_altar/apply runs after echo/apply")
    reset = fl("run/reset_scores")
    check(not any("ab_waltar" in ln for ln in reset), "run/reset_scores does not clear archive ab_waltar")

    setup = fl("world/setup")
    check("execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_altar_int]" in setup,
          "world/setup kills old altar interaction first")
    summon_ln = [ln for ln in setup if "summon minecraft:interaction" in ln and "ab_altar_int" in ln]
    check(len(summon_ln) == 1, "world/setup summons exactly one altar interaction")
    if summon_ln:
        ln = summon_ln[0]
        check("2057.0 252.0 1949.5" in ln, "altar interaction summons at (2057.0, 252.0, 1949.5)")
        check('Tags:["ab_altar_int"]' in ln and "width:1.8f" in ln and "height:2.8f" in ln
              and "response:1b" in ln, "altar interaction NBT (tag/size/response)")
        check(ln.count("{") == ln.count("}"), "altar interaction NBT braces balanced")

    helpf = fl("lobby/help")
    help_line = messages["help_line"]
    check(any("14. " in ln and help_line in ln for ln in helpf),
          "lobby/help: rule 14 = word_altar.messages.help_line")
    l13 = [ln for ln in helpf if "13. " in ln]
    l14 = [ln for ln in helpf if "14. " in ln]
    check(bool(l13) and bool(l14) and helpf.index(l14[0]) > helpf.index(l13[0]),
          "lobby/help: rule 14 follows rule 13")

    src = (PROJECT / "tools" / "build.py").read_text(encoding="utf-8")
    guards = {
        "import word_altar_ingame": "import word_altar_ingame" in src,
        "TRIGGERS includes ab_altar": '"ab_soothe", "ab_altar"]' in src,
        "WORD_ALTAR_ARCHIVE_OBJECTIVES": 'WORD_ALTAR_ARCHIVE_OBJECTIVES = ["ab_waltar"]' in src,
        "objective_specs includes WORD_ALTAR_ARCHIVE_OBJECTIVES": "+ WORD_ALTAR_ARCHIVE_OBJECTIVES)" in src,
        "validate_config required key word_altar": '"presence", "word_altar")' in src,
        "validate_config calls validate_config": "word_altar_ingame.validate_config(game, ROOT)" in src,
        "build_word_altar defined + called": "def build_word_altar" in src and "self.build_word_altar()" in src,
        "build_word_altar stores ctx": "self.word_altar_ctx = word_altar_ingame.build(self.pack, self.game)" in src,
        "load wiring": "*word_altar_ingame.load_lines(self.game)" in src,
        "player/triggers wiring": 'elif t == "ab_altar":' in src
                                  and "execute if score @s ab_altar matches 1.. run function abyss:word_altar/offer" in src,
        "run/start wiring": '"function abyss:word_altar/apply"' in src,
        "world/setup wiring": "word_altar_ingame.world_setup_lines(self.word_altar_ctx)" in src,
        "help wiring": 'self.game["word_altar"]["messages"]["help_line"]' in src,
        "write_pack writes word_altar structures": 'gen_world.write_word_altar(out_dir / "data" / NS / "structures" / "word_altar")' in src,
    }
    for key, ok in guards.items():
        check(ok, f"build.py: {key}")
    stele_src = (PROJECT / "tools" / "stele_ingame.py").read_text(encoding="utf-8")
    check('run function abyss:word_altar/read/{slot}' in stele_src,
          "stele_ingame.py: read/{slot} calls word_altar/read/{slot} hook")
    lc_src = (PROJECT / "tools" / "lint_corpus.py").read_text(encoding="utf-8")
    check(r"word_altar\.effects\.[^.]+\.label" in lc_src and r"word_altar\.messages\.[^.]+" in lc_src,
          "lint_corpus.py: word_altar label/messages classification rules registered")

    # ===================================================================== 5. 结构（gen_world）
    check(gen_world.WORD_ALTAR_EFFECTS == ("bridge", "water", "road")
          and tuple(gen_world.WORD_ALTAR_SIZE) == word_altar_ingame.PLOT_SIZE == (5, 3, 3),
          "gen_world word-altar effects/size match word_altar_ingame.PLOT_SIZE (5,3,3)")
    tmp = Path(tempfile.mkdtemp(prefix="abyss-b10-struct-"))
    try:
        written = gen_world.write_word_altar(tmp)
        check(sorted(written) == ["bridge", "road", "water"],
              "gen_world.write_word_altar writes exactly bridge/road/water")
        for eff in ("bridge", "water", "road"):
            s = gen_world.build_word_altar(eff)
            check(gen_world.verify_word_altar(eff, s) == [], f"structure {eff}: self-check passes")
            check(gen_world.build_word_altar(eff).to_gzip() == s.to_gzip(),
                  f"structure {eff}: deterministic bytes")
            path = tmp / f"{eff}.nbt"
            check(path.is_file() and path.read_bytes() == s.to_gzip(),
                  f"structure {eff}: written .nbt equals fresh build")
            name_read, root, raw = gen_world.read_nbt_file(path)
            check(name_read == "" and root.type == 10 and raw == s.to_nbt(),
                  f"structure {eff}: NBT round-trip")
            fields = root.value
            size = [v.value for v in fields["size"].value[1]]
            check(size == [5, 3, 3], f"structure {eff}: template size = [5, 3, 3]")
            counts: dict[str, int] = {}
            palette = fields["palette"].value[1]
            names = []
            for p in palette:
                names.append(p.value["Name"].value.split(":", 1)[1])
            for b in fields["blocks"].value[1]:
                idx = b.value["state"].value
                counts[names[idx]] = counts.get(names[idx], 0) + 1
            for short, minimum in gen_world.WORD_ALTAR_LANDMARK[eff].items():
                check(counts.get(short, 0) >= minimum,
                      f"structure {eff}: {short} count {counts.get(short, 0)} >= {minimum}")
            check(set(counts) <= gen_world.WORD_ALTAR_BLOCKS,
                  f"structure {eff}: palette within WORD_ALTAR_BLOCKS ({sorted(counts)})")
            check(sum(counts.values()) == 45, f"structure {eff}: 45 explicit cells (air included)")
    finally:
        for p in tmp.glob("*"):
            p.unlink()
        tmp.rmdir()

    check(gen_world.WORD_ALTAR_BLOCKS <= (gen_world.ALLOWED_BLOCKS | {"water", "dirt_path"}),
          "WORD_ALTAR_BLOCKS = event palette + water/dirt_path (all 1.20.1)")

    # 三个一寸地块必须落在奇遇房模板的 air 格上（不覆盖祭坛 / 蜡烛 / 神龛 / 立柱）
    event_room = gen_world.build_event()
    for eff in ("bridge", "water", "road"):
        sx, sy, sz = ctx["effects"][eff]["site"]
        bad_cells = []
        for dx in range(gen_world.WORD_ALTAR_SIZE[0]):
            for dy in range(gen_world.WORD_ALTAR_SIZE[1]):
                for dz in range(gen_world.WORD_ALTAR_SIZE[2]):
                    sid = event_room._blocks.get((sx + dx, sy + dy, sz + dz))
                    if sid is None:
                        continue
                    name = event_room._palette[sid][0]
                    if name != "minecraft:air":
                        bad_cells.append((sx + dx, sy + dy, sz + dz, name))
        check(not bad_cells, f"site {eff}: 5x3x3 volume in event room template is all air")
    # 生涯文件：仓库内 pack 已由 build.py 写入 3 个一寸结构
    for eff in ("bridge", "water", "road"):
        pack_nbt = PROJECT / "pack" / "data" / "abyss" / "structures" / "word_altar" / f"{eff}.nbt"
        check(pack_nbt.is_file() and pack_nbt.read_bytes() == gen_world.build_word_altar(eff).to_gzip(),
              f"pack/data/abyss/structures/word_altar/{eff}.nbt present and fresh")

    # ===================================================================== 6. 离线行为模拟
    # 用 ctx + 生成物语义做一次小模型走查：读碑 -> 携字 -> 投词 -> 长出 -> 重开复原
    try:
        hand = None
        worn = {s: False for s in range(1, 13)}
        raised = {"bridge": False, "water": False, "road": False}
        events: list[str] = []
        entry_ids = [e["id"] for e in pool["entries"]]
        rec = {}

        def read(slot: int, eid: int) -> str:
            nonlocal hand
            wid = mapped[eid]
            assert wid == ctx["words"][ctx["entry_word"][eid]]
            if worn[slot]:
                return "worn"
            if hand is not None:
                return "full"
            worn[slot] = True
            hand = wid
            rec.setdefault(eid, wid)
            return "drop"

        def offer() -> str:
            nonlocal hand
            if hand is None:
                return "empty"
            wid = hand
            eff = dispatch[wid]
            hand = None
            if raised[eff]:
                return f"again/{eff}"
            raised[eff] = True
            return f"raise/{eff}"

        # 同一块碑：首读掉字、再读磨损；同一条目在 12 个槽位都掉同一个词
        check(read(1, entry_ids[0]) == "drop" and hand == rec[entry_ids[0]], "sim: first read drops one word")
        check(read(1, entry_ids[0]) == "worn" and hand == rec[entry_ids[0]], "sim: re-read same slot is worn (no extra word)")
        check(offer() == "raise/bridge" and hand is None,
              "sim: offering 字 raises bridge and consumes the held word")
        check(read(1, entry_ids[0]) == "worn", "sim: worn slot stays worn after offering")
        # 每一条目在任意槽位映射同一个词
        ok = all(mapped[eid] == ctx["words"][ctx["entry_word"][eid]] for eid in entry_ids)
        check(ok, "sim: 87 entries map deterministically regardless of slot")
        # 携一字时读新碑不掉字也不磨损
        check(read(2, entry_ids[1]) == "drop" and hand is not None, "sim: new slot drops")
        check(read(3, entry_ids[2]) == "full" and not worn[3] and hand == rec[entry_ids[1]],
              "sim: holding a word -> full, new stele stays unworn")
        check(offer() == "again/bridge" and hand is None,
              "sim: second 字 offering only repeats bridge (no re-place)")
        water_eid = next(e["id"] for e in pool["entries"] if ctx["entry_word"][e["id"]] == "去")
        check(read(4, water_eid) == "drop" and hand == ctx["words"]["去"],
              "sim: water-family stele drops 去")
        check(offer() == "raise/water" and hand is None,
              "sim: 去 raises water and consumes")
        # 逐个词走完三效果，重复投同类只回执（was 在投词前取，避免 offer 自己改了 raised）
        for word, wid in ctx["words"].items():
            eff = EXPECTED_WORDS[word]
            was = raised[eff]
            hand = wid
            res = offer()
            want = f"again/{eff}" if was else f"raise/{eff}"
            check(res == want, f"sim: word {word} ({ctx['word_effect'][word]}) -> {want}")
        check(raised == {"bridge": True, "water": True, "road": True},
              "sim: all three effects reachable from the 11 words")
        # 模拟开局 apply：world/setup 重放房间后 apply 按 raised 重新放回 3 块
        applied = [eff for eff in ("bridge", "water", "road")
                   if f"execute if score #raised_{eff} ab_waltar matches 1 run function {ns}:word_altar/place/{eff}" in apply_lines]
        check(applied == ["bridge", "water", "road"], "sim: apply restores all raised one-inch plots")
    except AssertionError as exc:
        check(False, f"sim: assertion failed ({exc})")

    # ===================================================================== 7. 静态护栏
    wa_all = [f"data/{ns}/functions/{name}.mcfunction" for name in EXPECTED_FUNCTIONS]
    allowed_start = ("scoreboard players ", "execute ", "tellraw ", "playsound ", "function ",
                     "advancement ", "#")
    bad_lines: list[str] = []
    bad_refs: list[str] = []
    obj_names: set[str] = set()
    parsed = 0
    for rel in wa_all:
        for ln in files[rel].splitlines():
            if ln.startswith("#") or not ln.strip():
                continue
            if not ln.startswith(allowed_start):
                bad_lines.append(f"{rel}: not whitelisted: {ln[:80]}")
            if "data modify" in ln or "merge" in ln or ">=" in ln or "<=" in ln:
                bad_lines.append(f"{rel}: forbidden construct: {ln[:80]}")
            for ref in re.findall(r"function abyss:([a-z0-9_/]+)", ln):
                if f"data/{ns}/functions/{ref}.mcfunction" not in files:
                    bad_refs.append(f"{rel} -> abyss:{ref}")
            if "tellraw @s " in ln:
                body = json_after(ln, "tellraw @s ")
                parsed += 1
                if "你" in body.get("text", ""):
                    bad_lines.append(f"{rel}: tellraw contains 你: {ln[:80]}")
                for q in ("“", "”", "「", "」"):
                    if q in body.get("text", ""):
                        bad_lines.append(f"{rel}: tellraw contains Chinese quote: {ln[:80]}")
                if len(body.get("text", "")) > 90:
                    bad_lines.append(f"{rel}: tellraw > 90 chars: {ln[:80]}")
            if ln.startswith("tellraw @s "):
                try:
                    json_after(ln, "tellraw @s ")
                except Exception as exc:  # noqa: BLE001
                    bad_lines.append(f"{rel}: bad JSON: {exc}")
            for m in re.finditer(r"players (?:set|add|remove|operation|reset|enable) [^ ]+ (\w+)", ln):
                obj_names.add(m.group(1))
            for m in re.finditer(r"score (?:#run|@s|#ok|#st_read|#wa_\w+|#worn\d+|#raised_\w+|#raised) (\w+)", ln):
                if m.group(1) == "matches":
                    continue
                obj_names.add(m.group(1))
    check(not bad_lines, f"word_altar functions use only whitelisted commands / valid JSON / safe text "
                         f"({len(bad_lines)} bad)")
    for bl in bad_lines[:10]:
        print("  [bad]", bl)
    check(not bad_refs, f"every word_altar function reference resolves ({len(bad_refs)} unresolved)")
    for br in bad_refs[:10]:
        print("  [bad-ref]", br)
    check(parsed >= 22, f"word_altar tellraw JSON lines all parse ({parsed} lines)")
    check(obj_names <= {"ab_waltar", "ab_stele"}, f"word_altar functions only touch known objectives {sorted(obj_names)}")
    check({"ab_waltar", "ab_stele"} <= obj_names, "both ab_waltar and ab_stele are written/read")
    all_wa_text = "\n".join(ln for rel in wa_all for ln in files[rel].splitlines()
                            if not ln.startswith("#"))
    check("ab_altar" not in all_wa_text, "no stray trigger score writes inside generated word_altar functions")
    check(all("place template" not in files[rel] for rel in wa_all
              if "/place/" not in rel), "place template only appears in place/* functions")

    # ===================================================================== 8. lint_corpus
    def cls(path: str) -> str | None:
        return lint_corpus.classify_game_path(path)

    check(cls("word_altar.effects.bridge.label") == "narrative", "lint: effects.*.label -> narrative")
    check(all(cls(f"word_altar.effects.{e}.label") == "narrative" for e in ("bridge", "water", "road")),
          "lint: all three effect labels -> narrative")
    for key in word_altar_ingame.REQUIRED_MESSAGES:
        check(cls(f"word_altar.messages.{key}") == "ui", f"lint: messages.{key} -> ui")
    check(cls("word_altar.room") is None and cls("word_altar.width") is None
          and cls("word_altar.anchor[0]") is None, "lint: non-text word_altar fields are not classified")
    # 文案不变量：无你 / 无引号 / ≤90 字 / 对应档位 textlint 通过
    check(all("你" not in m for m in messages.values()), "all B10 messages avoid 你")
    check(all(not any(q in m for q in ("“", "”", "‘", "’", "「", "」", "『", "』"))
              for m in messages.values()), "all B10 messages avoid Chinese quotes")
    check(all(len(m) <= 90 for m in messages.values()), "all B10 message templates <= 90 chars")
    check(all(len(messages[k].format(word=w, label=labels[EXPECTED_WORDS[w]])) <= 90
              for w in EXPECTED_WORDS for k in ("raised", "already")),
          "all rendered raised/already messages <= 90 chars")
    check(all(bool(textlint.lint(messages[k], kind="ui").get("ok")) for k in word_altar_ingame.REQUIRED_MESSAGES),
          "all B10 messages pass textlint ui")
    check(all(bool(textlint.lint(labels[e], kind="narrative").get("ok")) for e in labels),
          "all B10 labels pass textlint narrative")

    report = lint_corpus.lint_corpus()
    counts = report["counts"]
    check(report["ok"], f"lint_corpus full report ok (problems={counts['problems']})")
    check(report["sources"]["game.json"]["unclassified"] == 0,
          "lint_corpus: game.json word_altar texts all classified")
    check(report["sources"]["game.json"]["narrative"] == 379 and report["sources"]["game.json"]["ui"] == 226,
          f"lint_corpus: game.json narrative=379 ui=226 "
          f"(got {report['sources']['game.json']['narrative']}/{report['sources']['game.json']['ui']})")
    check(counts["texts"] == 1272 and counts["narrative"] == 873 and counts["ui"] == 312
          and counts["stele"] == 87 and counts["unclassified"] == 0,
          f"lint_corpus counts: texts=1272 narrative=873 ui=312 stele=87 unclassified=0 "
          f"(got {counts['texts']}/{counts['narrative']}/{counts['ui']}/{counts['stele']}/"
          f"{counts['unclassified']})")
    check(counts["pack_files"] == 1136, f"lint_corpus pack_files = 1136 (956 + 140 C3-1 + 6 HUD + 23 P3 + 11 C4 W3 daily; got {counts['pack_files']})")
    check(counts["pack_components"] == 1675, f"lint_corpus pack_components = 1675 (got {counts['pack_components']})")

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
