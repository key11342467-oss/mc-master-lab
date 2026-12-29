"""B10 投词祭坛：读碑掉词 + 祭坛投词改世界（桥 / 水 / 路）。

闭环
----
1. 读碑掉词（`stele/read/{K}` 末尾挂 `word_altar/read/{K}`）：
   * 碑非空时，按 `#st_read ab_stele`（条目号）映射到该碑家族名（`stele.families`
     + `family_for_bucket`）的末字；11 个家族名末字互不相同，构成 11 个「词」。
   * 每块碑（槽位 1..12）只掉一次：首次掉字记 `#worn{K} ab_waltar = 1`（碑名磨损，
     不可再拔）；再次读同一块碑只播报 `worn`，不再掉字。
   * 玩家一次只携一字（`@s ab_waltar` = 1..11，0/未设 = 空手）：手里已有字时读新碑
     不磨损该碑，只播报 `full`。
   * 掉字：`@s ab_waltar = #wa_word`，播报 `gain`（按词渲染），chime。
2. 祭坛投词（`/trigger ab_altar set 1` 或右键奇遇房祭坛 interaction `ab_altar_int`，
   进度 `abyss:altar_offer` → 奖励函数 `word_altar/offer_adv`）：
   * `word_altar/offer`：持字 → `offer_word`；空手 → `empty`。
   * `game.json["word_altar"]["words"]` 是固定表：词 → bridge / water / road；
     同一输入永远给同一结果。
   * 每个效果只在奇遇房固定地块长出一次（`#raised_{effect}`）：首次 → `raise/*`
     （`place template abyss:word_altar/<effect>` + 播报 `raised` + beacon 音效），
     已长出 → `again/*`（只播报 `already`，不重复铺）。无论首次还是重复，投词都
     消耗玩家手里的字（`@s ab_waltar = 0`）。
   * 长出的结构由 `gen_world.py` 生成（`word_altar/{bridge,water,road}.nbt`）。
3. 跨局/重载：
   * `ab_waltar` 是档案 objective（不入 `STATE_OBJECTIVES`，`run/reset_scores` 不清）：
     `@s` 持字、`#worn1..12` 磨损、`#raised_bridge|water|road` 已长出；load 用 add 0
     零初始化假玩家分数。
   * 每局 `run/start` 的 `world/setup` 会重放 10 个房间模板，所以 `world/setup` 之后
     调 `word_altar/apply` 按 `#raised_*` 把已长出的一寸重新 `place template` 回去。
   * `world/setup` 同时重建奇遇房祭坛前的 interaction 命中箱（清旧再召）。

数据：`game.json["word_altar"]`（room / anchor / width / height / effects / words /
messages）；`events[*]` 里的事件池键 `altar` 与本模块无关，故顶层键取名 `word_altar`。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import stele_ingame
import textlint

DEFAULT_ROOT = Path(__file__).resolve().parent.parent
NS = "abyss"
OBJECTIVE = "ab_waltar"
TRIGGER = "ab_altar"
ADVANCEMENT = "abyss:altar_offer"
INTERACTION_TAG = "ab_altar_int"
EFFECTS = ("bridge", "water", "road")
PLOT_SIZE = (5, 3, 3)
SLOT_COUNT = 12
REQUIRED_KEYS = ("room", "anchor", "width", "height", "effects", "words", "messages")
REQUIRED_MESSAGES = ("gain", "worn", "full", "empty", "raised", "already", "help_line")
MESSAGE_PLACEHOLDERS = {
    "gain": ("{word}",),
    "worn": (),
    "full": (),
    "empty": (),
    "raised": ("{word}", "{label}"),
    "already": ("{word}", "{label}"),
    "help_line": (),
}
FORBIDDEN = ("'", '"', "\\", "§", "\n", "\r", "\t",
             "“", "”", "‘", "’", "「", "」", "『", "』")
MAX_MESSAGE_CHARS = 90


class WordAltarConfigError(ValueError):
    """word_altar 配置 / 文案校验失败（build.py 转成 ConfigError）。"""


def _require(cond: bool, message: str) -> None:
    if not cond:
        raise WordAltarConfigError("word_altar config: " + message)


def _J(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _text(value: str, color: str | None = None) -> dict:
    out: dict = {"text": value}
    if color:
        out["color"] = color
    return out


def _fmt(value: float) -> str:
    s = f"{float(value):.4f}".rstrip("0").rstrip(".")
    return s if "." in s else s + ".0"


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_num(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _check_message(value: Any, where: str, placeholders: tuple[str, ...]) -> str:
    _require(isinstance(value, str) and value != "", f"{where} must be a non-empty string")
    _require(value == value.strip(), f"{where} must not have leading/trailing whitespace")
    _require("你" not in value, f"{where} must not contain 你")
    for ch in FORBIDDEN:
        _require(ch not in value, f"{where} has forbidden character {ch!r}")
    _require(len(value) <= MAX_MESSAGE_CHARS,
             f"{where} too long ({len(value)} > {MAX_MESSAGE_CHARS})")
    rest = value
    for ph in placeholders:
        _require(ph in rest, f"{where} must contain {ph}")
        rest = rest.replace(ph, "")
    _require("{" not in rest and "}" not in rest, f"{where} has unexpected brace placeholder")
    report = textlint.lint(value, kind="ui")
    _require(bool(report.get("ok")),
             f"{where} fails textlint (ui): {report.get('violations')}")
    return value


# --------------------------------------------------------------------------- config

def _contiguous_runs(ids: list[int]) -> list[tuple[int, int]]:
    ids = sorted(set(ids))
    if not ids:
        return []
    runs = []
    lo = hi = ids[0]
    for i in ids[1:]:
        if i == hi + 1:
            hi = i
        else:
            runs.append((lo, hi))
            lo = hi = i
    runs.append((lo, hi))
    return runs


def validate_config(game: dict, root: Path | str = DEFAULT_ROOT) -> dict:
    """校验 game.json["word_altar"]，返回生成用上下文（含世界坐标与条目→词表）。"""
    _require(isinstance(game, dict) and "word_altar" in game,
             "game.json missing key: word_altar")
    cfg = game["word_altar"]
    _require(isinstance(cfg, dict), "word_altar must be an object")
    for key in REQUIRED_KEYS:
        _require(key in cfg, f"word_altar missing key: {key}")

    world = game.get("world", {})
    rooms = world.get("rooms", {})
    room_size = world.get("room_size")
    _require(isinstance(room_size, list) and len(room_size) == 3
             and all(_is_int(v) and v > 0 for v in room_size),
             "world.room_size must be three positive ints")
    room = cfg["room"]
    _require(isinstance(room, str) and room in rooms, f"unknown room: {room!r}")
    origin = rooms[room]
    _require(isinstance(origin, list) and len(origin) == 3 and all(_is_int(v) for v in origin),
             f"world.rooms.{room} must be [x, y, z] ints")

    anchor = cfg["anchor"]
    _require(isinstance(anchor, list) and len(anchor) == 3 and all(_is_num(v) for v in anchor),
             "anchor must be [x, y, z] numbers")
    width = cfg["width"]
    height = cfg["height"]
    _require(_is_num(width) and 0.2 <= float(width) <= 6.0, "width must be a number in 0.2..6")
    _require(_is_num(height) and 0.2 <= float(height) <= 6.0, "height must be a number in 0.2..6")

    effects_raw = cfg["effects"]
    _require(isinstance(effects_raw, dict), "effects must be an object")
    _require(set(effects_raw) == set(EFFECTS),
             f"effects keys must be exactly {list(EFFECTS)}, got {sorted(effects_raw)}")
    fx = (PLOT_SIZE[0], PLOT_SIZE[2])
    effects: dict[str, dict] = {}
    boxes = []
    for eff in EFFECTS:
        raw = effects_raw[eff]
        where = f"effects.{eff}"
        _require(isinstance(raw, dict), f"{where} must be an object")
        for key in ("label", "structure", "site"):
            _require(key in raw, f"{where} missing {key}")
        label = raw["label"]
        _require(isinstance(label, str) and 1 <= len(label) <= 4 and label == label.strip(),
                 f"{where}.label must be 1-4 chars")
        for ch in FORBIDDEN + ("你",):
            _require(ch not in label, f"{where}.label has forbidden character {ch!r}")
        report = textlint.lint(label, kind="narrative")
        _require(bool(report.get("ok")),
                 f"{where}.label fails textlint (narrative): {report.get('violations')}")
        structure = raw["structure"]
        _require(structure == f"word_altar/{eff}",
                 f"{where}.structure must be 'word_altar/{eff}'")
        site = raw["site"]
        _require(isinstance(site, list) and len(site) == 3 and all(_is_int(v) for v in site),
                 f"{where}.site must be [x, y, z] ints")
        sx, sy, sz = site
        _require(sy == 1, f"{where}.site y must be 1 (floor-relative first interior layer)")
        _require(0 <= sx and sx + fx[0] <= room_size[0], f"{where}.site x out of room bounds")
        _require(0 <= sz and sz + PLOT_SIZE[2] <= room_size[2], f"{where}.site z out of room bounds")
        _require(sy + PLOT_SIZE[1] <= room_size[1], f"{where}.site y out of room bounds")
        box = (sx, sx + PLOT_SIZE[0], sz, sz + PLOT_SIZE[2])
        for other_eff, obox in boxes:
            _require(box[1] <= obox[0] or obox[1] <= box[0] or box[3] <= obox[2] or obox[3] <= box[2],
                     f"{where}.site overlaps effects.{other_eff}.site")
        boxes.append((eff, box))
        effects[eff] = {
            "label": label,
            "structure": structure,
            "site": [sx, sy, sz],
            "site_world": [origin[0] + sx, origin[1] + sy, origin[2] + sz],
        }

    words_raw = cfg["words"]
    _require(isinstance(words_raw, dict) and words_raw, "words must be a non-empty object")
    families = game.get("stele", {}).get("families", {})
    _require(isinstance(families, dict) and families, "stele.families must be a non-empty object")
    expected_words: set[str] = set()
    for tag, name in families.items():
        _require(isinstance(name, str) and len(name) >= 2,
                 f"stele.families.{tag} must be a string of at least 2 chars")
        expected_words.add(name[-1])
    _require(set(words_raw) == expected_words,
             f"words keys must equal family-name last chars {sorted(expected_words)}, "
             f"got {sorted(words_raw)}")
    for word, eff in words_raw.items():
        _require(isinstance(word, str) and len(word) == 1, f"bad word key {word!r}")
        _require(isinstance(eff, str) and eff in EFFECTS,
                 f"words.{word} must map to one of {list(EFFECTS)}")
    _require(set(words_raw.values()) == set(EFFECTS),
             "words must cover all three effects bridge/water/road")
    # 词编号按 game.json 的插入顺序固定为 1..11（同输入 → 同编号 → 同效果）
    word_to_id = {w: i for i, w in enumerate(words_raw, start=1)}
    id_to_word = {i: w for w, i in word_to_id.items()}
    word_effect = dict(words_raw)

    messages_raw = cfg["messages"]
    _require(isinstance(messages_raw, dict), "messages must be an object")
    _require(set(messages_raw) == set(REQUIRED_MESSAGES),
             f"messages keys must be exactly {list(REQUIRED_MESSAGES)}, got {sorted(messages_raw)}")
    messages: dict[str, str] = {}
    for key in REQUIRED_MESSAGES:
        messages[key] = _check_message(messages_raw[key], f"messages.{key}",
                                       MESSAGE_PLACEHOLDERS[key])
    # 渲染后逐条再过一遍长度 / 禁用词 / textlint（模板占位替换后不能引入违规）
    for word in words_raw:
        _require(len(messages["gain"].format(word=word)) <= MAX_MESSAGE_CHARS,
                 f"messages.gain rendered too long for {word}")
        _require("你" not in messages["gain"].format(word=word),
                 f"messages.gain rendered contains 你 for {word}")
        _require(bool(textlint.lint(messages["gain"].format(word=word), kind="ui").get("ok")),
                 f"messages.gain rendered fails textlint for {word}")
        eff = word_effect[word]
        label = effects[eff]["label"]
        for key in ("raised", "already"):
            rendered = messages[key].format(word=word, label=label)
            _require(len(rendered) <= MAX_MESSAGE_CHARS, f"messages.{key} rendered too long")
            _require(bool(textlint.lint(rendered, kind="ui").get("ok")),
                     f"messages.{key} rendered fails textlint for {word}/{label}")

    # 碑池：条目号 → 家族末字 → 词编号；连续条目号合并成 matches 区间
    pool = stele_ingame.load_pool(game, root)
    entry_word: dict[int, str] = {}
    for entry in pool["entries"]:
        fam_tag = stele_ingame.family_for_bucket(entry["bucket"])
        _require(fam_tag in families, f"pool entry {entry['id']} unknown family tag {fam_tag!r}")
        word = families[fam_tag][-1]
        _require(word in word_effect, f"pool entry {entry['id']} word {word!r} not in words")
        entry_word[int(entry["id"])] = word
    by_word: dict[int, list[int]] = {}
    for eid, word in entry_word.items():
        by_word.setdefault(word_to_id[word], []).append(eid)
    entry_runs: list[tuple[int, int, int]] = []
    for wid in sorted(by_word):
        for lo, hi in _contiguous_runs(by_word[wid]):
            entry_runs.append((lo, hi, wid))
    entry_runs.sort()

    slots = game.get("stele", {}).get("slots", SLOT_COUNT)
    _require(_is_int(slots) and slots == SLOT_COUNT,
             f"stele.slots must be {SLOT_COUNT} (B10 wears slots 1..{SLOT_COUNT})")

    pos = tuple(float(o) + float(a) for o, a in zip(origin, anchor))
    return {
        "ns": game.get("namespace", NS),
        "objective": OBJECTIVE,
        "trigger": TRIGGER,
        "room": room,
        "origin": [int(v) for v in origin],
        "anchor": [float(v) for v in anchor],
        "pos": pos,
        "width": float(width),
        "height": float(height),
        "slots": int(slots),
        "effects": effects,
        "words": word_to_id,
        "id_to_word": id_to_word,
        "word_effect": word_effect,
        "entry_word": entry_word,
        "entry_runs": entry_runs,
        "messages": messages,
    }


# --------------------------------------------------------------------------- functions

def load_lines(game: dict) -> list[str]:
    """load 追加行：假玩家档案分数 add 0 零初始化（/reload 不覆盖磨损与已长出）。"""
    slots = int(game.get("stele", {}).get("slots", SLOT_COUNT))
    lines = ["# B10 投词祭坛：档案分数零初始化（add 0，/reload 不覆盖磨损的碑名与长出的一寸）"]
    for slot in range(1, slots + 1):
        lines.append(f"scoreboard players add #worn{slot} ab_waltar 0")
    for eff in EFFECTS:
        lines.append(f"scoreboard players add #raised_{eff} ab_waltar 0")
    return lines


def _read_map_lines(ctx: dict) -> list[str]:
    lines = [
        "# B10 读碑掉词：按碑条目家族末字的词编号写入 #wa_word（0 未知；11 词来自 stele.families 末字）",
        "scoreboard players set #wa_word ab_waltar 0",
    ]
    for lo, hi, wid in ctx["entry_runs"]:
        rng = f"{lo}" if lo == hi else f"{lo}..{hi}"
        lines.append(
            f"execute if score #st_read ab_stele matches {rng} run "
            f"scoreboard players set #wa_word ab_waltar {wid}")
    return lines


def _read_slot_lines(ctx: dict, slot: int) -> list[str]:
    ns = ctx["ns"]
    return [
        f"# B10 读碑掉词：第 {slot} 碑（由 stele/read/{slot} 在题名之后调用，#st_read 是条目编号）",
        "scoreboard players set #wa_fresh ab_waltar 0",
        f"function {ns}:word_altar/read_map",
        f"execute if score #wa_word ab_waltar matches 1.. if score #worn{slot} ab_waltar matches 1 "
        f"run function {ns}:word_altar/worn",
        f"execute if score #wa_word ab_waltar matches 1.. if score #worn{slot} ab_waltar matches 0 "
        f"if score @s ab_waltar matches 1.. run function {ns}:word_altar/full",
        f"execute if score #wa_word ab_waltar matches 1.. if score #worn{slot} ab_waltar matches 0 "
        f"unless score @s ab_waltar matches 1.. run scoreboard players set #wa_fresh ab_waltar 1",
        f"execute if score #wa_fresh ab_waltar matches 1 run scoreboard players set #worn{slot} ab_waltar 1",
        f"execute if score #wa_fresh ab_waltar matches 1 run function {ns}:word_altar/drop",
    ]


def _word_tellraw_lines(ctx: dict, key: str, color: str, effect: str | None = None) -> list[str]:
    lines = []
    for wid in sorted(ctx["id_to_word"]):
        word = ctx["id_to_word"][wid]
        eff = ctx["word_effect"][word]
        if effect is not None and eff != effect:
            continue
        label = ctx["effects"][eff]["label"]
        msg = ctx["messages"][key].format(word=word, label=label)
        lines.append(
            f"execute if score #wa_word ab_waltar matches {wid} run "
            f"tellraw @s {_J(_text(msg, color))}")
    return lines


def _drop_lines(ctx: dict) -> list[str]:
    lines = [
        "# B10 读碑掉词：把 #wa_word 记到玩家身上（@s ab_waltar = 1..11）并播报",
        "scoreboard players operation @s ab_waltar = #wa_word ab_waltar",
    ]
    for wid in sorted(ctx["id_to_word"]):
        word = ctx["id_to_word"][wid]
        msg = ctx["messages"]["gain"].format(word=word)
        lines.append(
            f"execute if score @s ab_waltar matches {wid} run "
            f"tellraw @s {_J(_text(msg, 'aqua'))}")
    lines.append("playsound minecraft:block.amethyst_block.chime master @s ~ ~ ~ 0.6 1.1")
    return lines


def _worn_lines(ctx: dict) -> list[str]:
    return [
        "# B10 读碑掉词：这块碑已磨损（每槽只掉一次，不可再拔）",
        f"tellraw @s {_J(_text(ctx['messages']['worn'], 'gray'))}",
    ]


def _full_lines(ctx: dict) -> list[str]:
    return [
        "# B10 读碑掉词：手里已有一字（一次只携一字；不磨损这块碑）",
        f"tellraw @s {_J(_text(ctx['messages']['full'], 'yellow'))}",
    ]


def _empty_lines(ctx: dict) -> list[str]:
    return [
        "# B10 祭坛投词：空手",
        f"tellraw @s {_J(_text(ctx['messages']['empty'], 'gray'))}",
    ]


def _offer_lines(ctx: dict) -> list[str]:
    ns = ctx["ns"]
    max_id = max(ctx["id_to_word"])
    # 顺序敏感：offer_word 成功后会清 @s ab_waltar，empty 判定必须放在 offer_word 之前，
    # 否则成功投词后会追加一条空手提示（2026-12-29 B10 实机 E2E 抓到的顺序求值缺陷）。
    return [
        "# B10 祭坛投词入口：/trigger ab_altar set 1 或右键祭坛 interaction（进度 altar_offer）",
        "# 顺序敏感：先判空手（empty），再判持字（offer_word 末尾清 @s ab_waltar）",
        f"execute unless score @s ab_waltar matches 1..{max_id} run function {ns}:word_altar/empty",
        f"execute if score @s ab_waltar matches 1..{max_id} run function {ns}:word_altar/offer_word",
    ]


def _offer_adv_lines(ctx: dict) -> list[str]:
    ns = ctx["ns"]
    return [
        "# B10 祭坛右键进度奖励：投词后撤销进度，便于再次触发",
        f"function {ns}:word_altar/offer",
        f"advancement revoke @s only {ADVANCEMENT}",
    ]


def _offer_word_lines(ctx: dict) -> list[str]:
    ns = ctx["ns"]
    lines = [
        "# B10 祭坛投词：把玩家持字展开到临时 #wa_word，再按固定表分派到桥 / 水 / 路",
        "scoreboard players set #wa_word ab_waltar 0",
    ]
    for wid in sorted(ctx["id_to_word"]):
        lines.append(
            f"execute if score @s ab_waltar matches {wid} run "
            f"scoreboard players set #wa_word ab_waltar {wid}")
    for eff in EFFECTS:
        ids = [wid for wid in sorted(ctx["id_to_word"])
               if ctx["word_effect"][ctx["id_to_word"][wid]] == eff]
        for lo, hi in _contiguous_runs(ids):
            rng = f"{lo}" if lo == hi else f"{lo}..{hi}"
            lines.append(
                f"execute if score #wa_word ab_waltar matches {rng} run "
                f"function {ns}:word_altar/offer/{eff}")
    return lines


def _offer_effect_lines(ctx: dict, effect: str) -> list[str]:
    ns = ctx["ns"]
    label = ctx["effects"][effect]["label"]
    return [
        f"# B10 祭坛投词后果：{label}（已长出只回执；无论首次/重复都消耗持字）",
        f"execute if score #raised_{effect} ab_waltar matches 1 run function {ns}:word_altar/again/{effect}",
        f"execute if score #raised_{effect} ab_waltar matches 0 run function {ns}:word_altar/raise/{effect}",
        "scoreboard players set @s ab_waltar 0",
    ]


def _raise_lines(ctx: dict, effect: str) -> list[str]:
    ns = ctx["ns"]
    label = ctx["effects"][effect]["label"]
    return [
        f"# B10 祭坛长出一寸：{label}（置已长出标记 → 放结构 → 按词播报 raised）",
        f"scoreboard players set #raised_{effect} ab_waltar 1",
        f"function {ns}:word_altar/place/{effect}",
        *_word_tellraw_lines(ctx, "raised", "green", effect),
        "playsound minecraft:block.beacon.activate master @s ~ ~ ~ 0.6 1.2",
    ]


def _again_lines(ctx: dict, effect: str) -> list[str]:
    label = ctx["effects"][effect]["label"]
    return [
        f"# B10 祭坛投词：{label}已有一寸，不再重铺",
        *_word_tellraw_lines(ctx, "already", "gray", effect),
    ]


def _place_lines(ctx: dict, effect: str) -> list[str]:
    info = ctx["effects"][effect]
    wx, wy, wz = info["site_world"]
    sx, sy, sz = info["site"]
    return [
        f"# B10 世界长出一寸：{info['label']}（{info['structure']} @ 奇遇房本地 ({sx}, {sy}, {sz})）",
        f"execute in minecraft:overworld run place template abyss:{info['structure']} {wx} {wy} {wz}",
    ]


def _apply_lines(ctx: dict) -> list[str]:
    ns = ctx["ns"]
    lines = ["# B10 开局复原：world/setup 重放房间后，按已长出标记把桥 / 水 / 路重新放回"]
    for eff in EFFECTS:
        lines.append(
            f"execute if score #raised_{eff} ab_waltar matches 1 run function {ns}:word_altar/place/{eff}")
    return lines


def world_setup_lines(ctx: dict) -> list[str]:
    """world/setup 追加行：清旧祭坛 interaction 后在奇遇房祭坛前召唤新的命中箱。"""
    ax, ay, az = ctx["pos"]
    return [
        "# B10 投词祭坛：奇遇房祭坛前的 interaction 命中箱（右键投词，进度 abyss:altar_offer）",
        f"execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag={INTERACTION_TAG}]",
        f"execute in minecraft:overworld run summon minecraft:interaction "
        f"{_fmt(ax)} {_fmt(ay)} {_fmt(az)} "
        f'{{Tags:["{INTERACTION_TAG}"],width:{_fmt(ctx["width"])}f,height:{_fmt(ctx["height"])}f,response:1b}}',
    ]


def advancement_body() -> dict:
    """右键祭坛 interaction 的进度（单 criterion）；奖励函数投词后撤销自身以便再次触发。"""
    return {
        "criteria": {
            "c": {
                "trigger": "minecraft:player_interacted_with_entity",
                "conditions": {
                    "entity": {
                        "type": "minecraft:interaction",
                        "nbt": f'{{Tags:["{INTERACTION_TAG}"]}}',
                    },
                },
            }
        },
        "rewards": {"function": f"{NS}:word_altar/offer_adv"},
    }


# --------------------------------------------------------------------------- build

def build(pack: Any, game: dict, root: Path | str = DEFAULT_ROOT) -> dict:
    """生成 abyss:word_altar/* 函数与 abyss:altar_offer 进度，挂到 pack 上；返回上下文。"""
    ctx = validate_config(game, root)
    ns = ctx["ns"]
    pack.fn("word_altar/read_map", *_read_map_lines(ctx))
    for slot in range(1, ctx["slots"] + 1):
        pack.fn(f"word_altar/read/{slot}", *_read_slot_lines(ctx, slot))
    pack.fn("word_altar/drop", *_drop_lines(ctx))
    pack.fn("word_altar/worn", *_worn_lines(ctx))
    pack.fn("word_altar/full", *_full_lines(ctx))
    pack.fn("word_altar/empty", *_empty_lines(ctx))
    pack.fn("word_altar/offer", *_offer_lines(ctx))
    pack.fn("word_altar/offer_adv", *_offer_adv_lines(ctx))
    pack.fn("word_altar/offer_word", *_offer_word_lines(ctx))
    for eff in EFFECTS:
        pack.fn(f"word_altar/offer/{eff}", *_offer_effect_lines(ctx, eff))
        pack.fn(f"word_altar/raise/{eff}", *_raise_lines(ctx, eff))
        pack.fn(f"word_altar/again/{eff}", *_again_lines(ctx, eff))
        pack.fn(f"word_altar/place/{eff}", *_place_lines(ctx, eff))
    pack.fn("word_altar/apply", *_apply_lines(ctx))
    pack.data_file("advancements/altar_offer.json", advancement_body())
    return ctx
