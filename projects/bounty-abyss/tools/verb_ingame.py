"""B4 动词层：九间房 × 五块触石（摸 / 听 / 等 / 说 / 读）。

只做一件事（任务板 B4）：让「世界有可触的层」——每间房五处可触，触了才有字。

  m 摸  纹石        minecraft:chiseled_deepslate          （白色）
  l 听  回音石      minecraft:amethyst_block              （水色）
  w 等  滑石        minecraft:mossy_stone_bricks          （黄色；站上去等 50 tick）
  s 说  低语石      minecraft:lodestone                   （淡紫）
  r 读  刻字石      minecraft:chiseled_polished_blackstone（绿色）

设计：
  * 每间房（9 个运行房间，营地不算）四角各一块触石 + 一块 2×2 滑石地面；
    触石本体是方块（不可右键交互，不抢交互），上面浮着单字灰标签；
    旁边/上方有一个 interaction 命中箱（只带一个精确 tag `ab_verb_{v}_{r}`，
    因为 1.20.1 advancement 的 nbt 列表是严格匹配）。
  * 右键 → 36 个单 criterion 的 advancement `abyss:verb_touch_{v}_{r}` → rewards.function
    `abyss:verb/touch_adv` → 按命中的 (房, 触) 调 `verb/touch/{r}/{v}`，随后撤销该进度以便再次触发。
  （1.20.1 的 rewards.function 只在 advancement 全部 criteria 完成时执行；若单个 advancement 带
  36 条 criteria，右键只完成 1 条 → 奖励函数永不触发。探针实测后拆成 36 个。）
    `/trigger ab_verb set 1..5` 是兜底（1 摸 2 听 3 等 4 说 5 读），走 `verb/request`。
  * 首触：在该触点上方 summon 1–2 行 text_display（`ab_verb_txt`），音效 + 更新侧栏；
    重复触：只给聊天栏一句短变体（灰色）+ 轻音效；滑石（等）由 `verb/tick` 判定站位。
  * 侧栏 ab_hud 新增一行「已触 x/5」：当前房间 5 层里触过几层（显示在「连杀」之下）。
  * 每局开始（run/start）清空 45 个旗标 + 9 个计数 + 首触文本；世界里的浮字与触石由
    `world/setup` 重建；`run/cleanup` 清掉首触文本。

记分板（objective `ab_vflag`，档案 objective，load 用 add 0 零初始化）：
  #v{r}{v}  房间 r 的 v 层是否已触（45 个 0/1）
  #v{r}c    房间 r 已触层数（9 个 0..5）
  #v_first / #v_wait / #v_onpad / #v_show  运行时计数器（每局 verb/reset 清零）

数据：
  game.json["verb"]        配置（房间顺序 / 触石定义 / 锚点 / 样式 / 提示文案）
  tools/verb_texts.json    45 条文本（每房每触：首触 1–2 行 + 重复短变体）
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import gen_world
import stele_ingame
import textlint

DEFAULT_ROOT = Path(__file__).resolve().parent.parent
NS = "abyss"
VERB_KEYS = ("m", "l", "s", "r", "w")
# 四个「点一下」的触石：m l s r；w（等）是 2×2 滑石地面，走位置判定
CLICK_KEYS = ("m", "l", "s", "r")
VERB_TRIGGER = {"m": 1, "l": 2, "w": 3, "s": 4, "r": 5}
# r=1..9 是 verb.rooms 的顺序；物理房间、interaction、浮字、flags 都按这个 r 编号。
RUN_ROOMS = ("entrance", "combat_a", "combat_b", "fork", "elite", "rest", "event", "shop", "boss")
LABEL_TAG = "ab_verb_label"
TEXT_TAG = "ab_verb_txt"
ADV_PREFIX = "abyss:verb_touch_"


def adv_id(v: str, r: int) -> str:
    """(触, 房) → 该触石专属的单 criterion advancement id（奖励函数只在整条进度完成时跑）。"""
    return f"{ADV_PREFIX}{v}_{r}"
COLORS = {
    "black", "dark_blue", "dark_green", "dark_aqua", "dark_red", "dark_purple",
    "gold", "gray", "dark_gray", "blue", "green", "aqua", "red",
    "light_purple", "yellow", "white",
}
BLOCK_RE = re.compile(r"^[a-z_]+:[a-z_]+$")
FORBIDDEN = ("'", '"', "\\", "§", "\n", "\r", "\t")
FIRST_MIN, FIRST_MAX = 10, 24
LINE_MAX = 13
REPEAT_MIN, REPEAT_MAX = 4, 10


class VerbConfigError(Exception):
    """verb 配置 / 文本校验失败（build.py 转成 ConfigError）。"""


def _require(cond: bool, message: str) -> None:
    if not cond:
        raise VerbConfigError("verb config: " + message)


def _J(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _q(value: str) -> str:
    """SNBT 单引号字符串（文本不含单引号/反斜杠，由校验保证）。"""
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


def _fmt(value: float) -> str:
    s = f"{float(value):.4f}".rstrip("0").rstrip(".")
    return s if "." in s else s + ".0"


def _float_literal(value: float) -> str:
    s = f"{float(value):.2f}".rstrip("0").rstrip(".")
    return s if "." in s else s + ".0"


def _clean_text(value: Any, where: str) -> str:
    _require(isinstance(value, str) and value != "", f"{where} must be a non-empty string")
    _require(value == value.strip(), f"{where} must not have leading/trailing whitespace")
    for ch in FORBIDDEN:
        _require(ch not in value, f"{where} has forbidden character {ch!r}")
    return value


# --------------------------------------------------------------------------- config

def load_texts(game: dict, root: Path | str = DEFAULT_ROOT) -> dict:
    verb = game["verb"]
    root = Path(root).resolve()
    rel = verb["texts"]
    _require(isinstance(rel, str) and rel != "" and not Path(rel).is_absolute(),
             "verb.texts 必须是相对项目根的路径")
    path = (root / rel).resolve()
    _require(path == root or root in path.parents, f"verb.texts 越出项目根：{rel}")
    _require(path.is_file(), f"找不到动词层文本：{rel}（核对 tools/verb_texts.json；可用 python tools/verb_texts.py --check 校验）")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise VerbConfigError(f"动词层文本不是合法 JSON：{rel}: {exc}") from exc
    _require(isinstance(data, dict), "verb_texts must be a JSON object")
    return data


def _room_block(room: Any, x: int, y: int, z: int) -> str:
    idx = room._blocks.get((x, y, z))
    if idx is None:
        return "air"
    return str(room._palette[idx][0]).replace("minecraft:", "")


def _is_air(name: str) -> bool:
    return name in ("air", "cave_air", "void_air")


def _validate_anchors(game: dict, ctx: dict) -> None:
    """锚点与滑石地面必须落在模板里的空位（用 gen_world 的房间结构校验，避免盖住家具）。"""
    for name in RUN_ROOMS:
        room = gen_world.build_room(name)
        r = ctx["room_index"][name]
        anchors = ctx["anchors"][name]
        used: dict[tuple[int, int], str] = {}
        for v in CLICK_KEYS:
            ax, az = anchors[v]
            _require(2 <= ax <= 24 and 2 <= az <= 24,
                     f"verb.anchors.{name}.{v} ({ax},{az}) 必须在房间内部 2..24")
            _require((ax, az) not in used, f"verb.anchors.{name}.{v} 与 {used.get((ax, az))} 重叠")
            used[(ax, az)] = v
            for y in (1, 2, 3, 4, 5):
                blk = _room_block(room, ax, y, az)
                _require(_is_air(blk),
                         f"verb.anchors.{name}.{v} 的触石位 ({ax},{y},{az}) 被 {blk} 占用")
        px, pz = anchors["w"]
        _require(1 <= px <= 23 and 1 <= pz <= 23,
                 f"verb.anchors.{name}.w ({px},{pz}) 是 2×2 地面左上角，必须在 1..23")
        for dx in (0, 1):
            for dz in (0, 1):
                cx, cz = px + dx, pz + dz
                _require((cx, cz) not in used, f"verb.anchors.{name}.w 覆盖了触石位 ({cx},{cz})")
                used[(cx, cz)] = "w"
                _require(_is_air(_room_block(room, cx, 1, cz)),
                         f"verb.anchors.{name}.w 的滑石位 ({cx},1,{cz}) 被 {_room_block(room, cx, 1, cz)} 占用")
                _require(_is_air(_room_block(room, cx, 2, cz)),
                         f"verb.anchors.{name}.w 的滑石位 ({cx},2,{cz}) 被 {_room_block(room, cx, 2, cz)} 占用")
                _require(not _is_air(_room_block(room, cx, 0, cz)),
                         f"verb.anchors.{name}.w 的滑石位 ({cx},0,{cz}) 没有地板")
        # 房间编号只用于代码可读性；确保 1..9
        _require(r == RUN_ROOMS.index(name) + 1, f"room index mismatch for {name}")


def validate_config(game: dict, root: Path | str = DEFAULT_ROOT) -> dict:
    _require("verb" in game, "game.json missing verb block")
    verb = game["verb"]
    _require(isinstance(verb, dict), "verb must be an object")
    for key in ("texts", "rooms", "verbs", "anchors", "labels", "text", "pad", "messages"):
        _require(key in verb, f"verb missing key: {key}")
    ns = str(game.get("namespace", NS))

    mirrors = game["world"]["rooms"]
    rooms = verb["rooms"]
    _require(isinstance(rooms, list) and tuple(rooms) == RUN_ROOMS,
             f"verb.rooms must be exactly {list(RUN_ROOMS)}")
    for name in RUN_ROOMS:
        _require(name in mirrors, f"world.rooms missing run room {name}")

    # ---- 五种触石
    verbs = verb["verbs"]
    _require(isinstance(verbs, dict) and tuple(sorted(verbs)) == tuple(sorted(VERB_KEYS)),
             f"verb.verbs must define exactly {list(VERB_KEYS)}")
    for v in VERB_KEYS:
        cfg = verbs[v]
        _require(isinstance(cfg, dict), f"verb.verbs.{v} must be an object")
        for key in ("label", "name", "block", "color"):
            _require(key in cfg, f"verb.verbs.{v} missing key: {key}")
        _require(isinstance(cfg["label"], str) and len(cfg["label"]) == 1 and "\u4e00" <= cfg["label"] <= "\u9fff",
                 f"verb.verbs.{v}.label must be a single CJK char")
        _require(isinstance(cfg["name"], str) and 2 <= len(cfg["name"]) <= 6 and not any(c in cfg["name"] for c in FORBIDDEN),
                 f"verb.verbs.{v}.name must be 2-6 chars without forbidden chars")
        _require(isinstance(cfg["block"], str) and bool(BLOCK_RE.match(cfg["block"])),
                 f"verb.verbs.{v}.block invalid: {cfg['block']!r}")
        _require(cfg["color"] in COLORS, f"verb.verbs.{v}.color invalid: {cfg['color']!r}")

    # ---- 锚点
    anchors = verb["anchors"]
    _require(isinstance(anchors, dict) and set(anchors) == set(RUN_ROOMS),
             "verb.anchors must have exactly the 9 run rooms")
    parsed: dict[str, dict[str, tuple[int, int]]] = {}
    for name in RUN_ROOMS:
        row = anchors[name]
        _require(isinstance(row, dict) and set(row) == set(VERB_KEYS),
                 f"verb.anchors.{name} must define exactly {list(VERB_KEYS)}")
        parsed[name] = {}
        for v in VERB_KEYS:
            cell = row[v]
            _require(isinstance(cell, (list, tuple)) and len(cell) == 2
                     and all(isinstance(n, int) and not isinstance(n, bool) for n in cell),
                     f"verb.anchors.{name}.{v} must be [x, z] ints")
            parsed[name][v] = (int(cell[0]), int(cell[1]))

    # ---- 浮字 / 首触文本 / 滑石
    labels = verb["labels"]
    _require(isinstance(labels, dict), "verb.labels must be an object")
    for key in ("y", "scale", "color", "line_width", "view_range"):
        _require(key in labels, f"verb.labels missing key: {key}")
    _require(isinstance(labels["y"], (int, float)) and not isinstance(labels["y"], bool)
             and 2.5 <= float(labels["y"]) <= 5.0, "verb.labels.y must be 2.5..5.0")
    _require(isinstance(labels["scale"], (int, float)) and not isinstance(labels["scale"], bool)
             and 0.3 <= float(labels["scale"]) <= 1.5, "verb.labels.scale must be 0.3..1.5")
    _require(labels["color"] in COLORS, f"verb.labels.color invalid: {labels['color']!r}")
    _require(isinstance(labels["line_width"], int) and 40 <= labels["line_width"] <= 400,
             "verb.labels.line_width must be 40..400")
    _require(isinstance(labels["view_range"], (int, float)) and not isinstance(labels["view_range"], bool)
             and 0.2 <= float(labels["view_range"]) <= 3.0, "verb.labels.view_range must be 0.2..3.0")

    tstyle = verb["text"]
    _require(isinstance(tstyle, dict), "verb.text must be an object")
    for key in ("y", "y2", "y3", "scale", "line_width", "view_range"):
        _require(key in tstyle, f"verb.text missing key: {key}")
    for key in ("y", "y2", "y3"):
        _require(isinstance(tstyle[key], (int, float)) and not isinstance(tstyle[key], bool)
                 and 3.0 <= float(tstyle[key]) <= 5.5, f"verb.text.{key} must be 3.0..5.5")
    _require(float(tstyle["y"]) > float(labels["y"]) + 0.4, "verb.text.y must sit above the label")
    _require(isinstance(tstyle["scale"], (int, float)) and not isinstance(tstyle["scale"], bool)
             and 0.5 <= float(tstyle["scale"]) <= 1.5, "verb.text.scale must be 0.5..1.5")
    _require(isinstance(tstyle["line_width"], int) and 80 <= tstyle["line_width"] <= 400,
             "verb.text.line_width must be 80..400")
    _require(isinstance(tstyle["view_range"], (int, float)) and not isinstance(tstyle["view_range"], bool)
             and 0.2 <= float(tstyle["view_range"]) <= 3.0, "verb.text.view_range must be 0.2..3.0")

    pad = verb["pad"]
    _require(isinstance(pad, dict), "verb.pad must be an object")
    for key in ("wait_ticks", "repeat_ticks"):
        _require(key in pad and isinstance(pad[key], int) and not isinstance(pad[key], bool)
                 and 1 <= pad[key] <= 600, f"verb.pad.{key} must be an int 1..600")
    _require(pad["repeat_ticks"] > pad["wait_ticks"], "verb.pad.repeat_ticks must exceed wait_ticks")

    # ---- 文案
    msg = verb["messages"]
    _require(isinstance(msg, dict), "verb.messages must be an object")
    for key in ("hint", "trigger_hint", "outside", "help_line"):
        _require(key in msg, f"verb.messages missing key: {key}")
        _clean_text(msg[key], f"verb.messages.{key}")
    for key in ("hint", "trigger_hint", "outside", "help_line"):
        _require(4 <= len(msg[key]) <= 90, f"verb.messages.{key} must be 4-90 chars")

    # ---- 文本（45 条：9 房 × 5 触）
    data = load_texts(game, root)
    _require(data.get("schema") == 1, "verb_texts schema must be 1")
    _require(data.get("count") == 45 and isinstance(data.get("entries"), list) and len(data["entries"]) == 45,
             "verb_texts must contain exactly 45 entries")
    if "rooms" in data:
        _require(list(data["rooms"]) == list(RUN_ROOMS), "verb_texts.rooms must match verb.rooms")
    if "verbs" in data:
        _require(isinstance(data["verbs"], dict), "verb_texts.verbs must be an object")
        for v in VERB_KEYS:
            _require(data["verbs"].get(v) == verbs[v]["label"],
                     f"verb_texts.verbs.{v} must equal game label {verbs[v]['label']!r}")

    try:
        pool = stele_ingame.load_pool(game, root)
    except stele_ingame.SteleConfigError as exc:
        raise VerbConfigError(str(exc)) from exc
    pool_texts = {str(e["text"]) for e in pool.get("entries", [])}

    entries: dict[tuple[str, str], dict] = {}
    ids: set[int] = set()
    first_seen: dict[str, str] = {}
    repeat_seen: dict[str, str] = {}
    for i, entry in enumerate(data["entries"]):
        where = f"verb_texts.entries[{i}]"
        _require(isinstance(entry, dict), f"{where} must be an object")
        for key in ("id", "room", "verb", "first", "text", "repeat"):
            _require(key in entry, f"{where} missing key: {key}")
        eid = entry["id"]
        _require(isinstance(eid, int) and not isinstance(eid, bool) and 1 <= eid <= 45,
                 f"{where}.id must be an int 1..45")
        _require(eid not in ids, f"{where}.id duplicate {eid}")
        ids.add(eid)
        room, v = entry["room"], entry["verb"]
        _require(room in RUN_ROOMS, f"{where}.room unknown: {room!r}")
        _require(v in VERB_KEYS, f"{where}.verb unknown: {v!r}")
        _require((room, v) not in entries, f"{where}: duplicate ({room},{v})")
        if "room_id" in entry:
            _require(entry["room_id"] == RUN_ROOMS.index(room) + 1, f"{where}.room_id mismatch")

        first = entry["first"]
        _require(isinstance(first, list) and 1 <= len(first) <= 2, f"{where}.first must be 1-2 lines")
        for j, line in enumerate(first):
            _clean_text(line, f"{where}.first[{j}]")
            _require(len(line) <= LINE_MAX, f"{where}.first[{j}] longer than {LINE_MAX} chars: {line!r}")
        text = _clean_text(entry["text"], f"{where}.text")
        _require(text == "".join(first), f"{where}.text must equal the joined first lines")
        _require(FIRST_MIN <= len(text) <= FIRST_MAX,
                 f"{where}.text must be {FIRST_MIN}-{FIRST_MAX} chars, got {len(text)}")
        _require(text not in first_seen,
                 f"{where}.text duplicates {first_seen.get(text)}: {text!r}")
        first_seen[text] = f"{room}/{v}"
        _require(text not in pool_texts, f"{where}.text duplicates a stele pool line: {text!r}")
        if "chars" in entry:
            _require(entry["chars"] == len(text), f"{where}.chars must equal len(text)")

        repeat = _clean_text(entry["repeat"], f"{where}.repeat")
        _require(REPEAT_MIN <= len(repeat) <= REPEAT_MAX,
                 f"{where}.repeat must be {REPEAT_MIN}-{REPEAT_MAX} chars, got {len(repeat)}")
        _require(repeat not in repeat_seen,
                 f"{where}.repeat duplicates {repeat_seen.get(repeat)}: {repeat!r}")
        repeat_seen[repeat] = f"{room}/{v}"
        _require(repeat not in pool_texts, f"{where}.repeat duplicates a stele pool line: {repeat!r}")
        if "repeat_chars" in entry:
            _require(entry["repeat_chars"] == len(repeat), f"{where}.repeat_chars must equal len(repeat)")

        for kind, value, label in (("narrative", text, "text"), ("narrative", repeat, "repeat")):
            res = textlint.lint(value, kind)
            _require(res["ok"],
                     f"{where}.{label} fails textlint: "
                     + "; ".join(f"{v['rule']}@{v.get('span')}" for v in res["violations"][:4]))
        entries[(room, v)] = {"first": list(first), "text": text, "repeat": repeat, "id": eid}

    expected = {(r, v) for r in RUN_ROOMS for v in VERB_KEYS}
    _require(set(entries) == expected, "verb_texts must cover every (room, verb) exactly once")
    _require(ids == set(range(1, 46)), "verb_texts.ids must be exactly 1..45")

    ctx = {
        "ns": ns,
        "rooms": list(RUN_ROOMS),
        "room_index": {name: i for i, name in enumerate(RUN_ROOMS, start=1)},
        "origins": {name: tuple(int(n) for n in mirror) for name, mirror in mirrors.items()},
        "anchors": parsed,
        "verbs": verbs,
        "texts": entries,
        "labels": labels,
        "text_style": tstyle,
        "pad": pad,
        "messages": msg,
    }
    _validate_anchors(game, ctx)
    return ctx


# --------------------------------------------------------------------------- NBT

def _display_nbt(text_json: str, scale: float, line_width: int, view_range: float,
                 tags: list[str]) -> str:
    scale_s = _float_literal(scale)
    tag_s = ",".join(f'"{t}"' for t in tags)
    return (
        '{Tags:[' + tag_s + '],text:' + _q(text_json) +
        ',background:0,alignment:"center",billboard:"center",line_width:' + str(int(line_width)) +
        ',view_range:' + _float_literal(view_range) + 'f,shadow:1b,see_through:0b,'
        'transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],'
        # 注意：f-string 里 `}}` 只输出一个 `}`；NBT 需要 `]}}`（transformation 收尾 + 根收尾）→ 源码写 4 个
        f'scale:[{scale_s}f,{scale_s}f,{scale_s}f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}}}'
    )


def _interaction_nbt(tag: str) -> str:
    return f'{{Tags:["{tag}"],width:1.1f,height:2.0f,response:1b}}'


# --------------------------------------------------------------------------- geometry

def _anchor_world(ctx: dict, room: str, v: str) -> tuple[float, float, float]:
    ox, oy, oz = ctx["origins"][room]
    ax, az = ctx["anchors"][room][v]
    return (ox + ax + 0.5, oy + 1.0, oz + az + 0.5)


def _pad_world(ctx: dict, room: str) -> tuple[float, float, float]:
    """滑石 2×2 左上角对应的世界坐标（x0, floor_y, z0）+ 中心 x/z。"""
    ox, oy, oz = ctx["origins"][room]
    px, pz = ctx["anchors"][room]["w"]
    return (ox + px + 0.0, oy + 1.0, oz + pz + 0.0)


def _pad_center(ctx: dict, room: str) -> tuple[float, float, float]:
    ox, oy, oz = ctx["origins"][room]
    px, pz = ctx["anchors"][room]["w"]
    return (ox + px + 1.0, oy + 1.0, oz + pz + 1.0)


def _label_pos(ctx: dict, room: str, v: str) -> tuple[float, float, float]:
    _, oy, _ = ctx["origins"][room]
    y = float(ctx["labels"]["y"])
    if v == "w":
        cx, _, cz = _pad_center(ctx, room)
        return (cx, oy + y, cz)
    ax, _, az = _anchor_world(ctx, room, v)
    return (ax, oy + y, az)


def _text_pos(ctx: dict, room: str, v: str, line_no: int, n_lines: int) -> tuple[float, float, float]:
    """首触文本位置：1 行居中；2 行时第 1 行在上、第 2 行在下。"""
    tstyle = ctx["text_style"]
    _, oy, _ = ctx["origins"][room]
    if v == "w":
        cx, _, cz = _pad_center(ctx, room)
        x, z = cx, cz
    else:
        x, _, z = _anchor_world(ctx, room, v)
    if n_lines == 1:
        y = float(tstyle["y"])
    elif line_no == 0:
        y = float(tstyle["y2"])
    else:
        y = float(tstyle["y3"])
    return (x, oy + y, z)


# --------------------------------------------------------------------------- function bodies

def load_lines() -> list[str]:
    """load 零初始化：档案分数用 add 0（/reload 不覆盖已有旗标）。"""
    out: list[str] = []
    for r in range(1, 10):
        for v in VERB_KEYS:
            out.append(f"scoreboard players add #v{r}{v} ab_vflag 0")
        out.append(f"scoreboard players add #v{r}c ab_vflag 0")
    for holder in ("#v_first", "#v_wait", "#v_onpad", "#v_show"):
        out.append(f"scoreboard players add {holder} ab_vflag 0")
    return out


def advancement_body(ns: str, r: int, v: str) -> dict:
    """单个 (房 r, 触 v) 触石的单 criterion 进度；奖励统一走 verb/touch_adv 分派。"""
    return {
        "criteria": {
            "c": {
                "trigger": "minecraft:player_interacted_with_entity",
                "conditions": {
                    "entity": {
                        "type": "minecraft:interaction",
                        "nbt": f'{{Tags:["ab_verb_{v}_{r}"]}}',
                    },
                },
            }
        },
        "rewards": {"function": f"{ns}:verb/touch_adv"},
    }


def _touch_adv_lines(ctx: dict) -> list[str]:
    ns = ctx["ns"]
    lines = ["# 右键触石 interaction 的进度奖励：36 个单 criterion 进度各自完成后按 (房, 触) 调 touch，再撤销该进度以便再次触发"]
    for r in range(1, 10):
        for v in CLICK_KEYS:
            aid = adv_id(v, r)
            lines.append(
                f"execute as @s[advancements={{{aid}={{c=true}}}}] run function {ns}:verb/touch/{r}/{v}"
            )
    for r in range(1, 10):
        for v in CLICK_KEYS:
            lines.append(f"advancement revoke @s only {adv_id(v, r)}")
    return lines


def _ab_room_of(r: int) -> int:
    """verb.rooms 序号 r（1..9）→ `#run ab_room` 的数值（gen_world.ROOM_ORDER 索引）。

    RUN_ROOMS 的顺序（fork 第 4、elite 第 5、rest 第 6、event 第 7、shop 第 8）与
    ab_room 的取值（fork=8、elite=4、rest=5、event=6、shop=7）不同；HUD 与
    /trigger 兜底按 ab_room 分派，必须走这个映射，不能拿 r 直接比 ab_room。
    物理交互点、浮字、interaction 标签、arg 旗标仍全部按 r 编号。
    """
    return gen_world.ROOM_ORDER.index(RUN_ROOMS[r - 1])


def _touch_lines(ctx: dict, r: int, v: str) -> list[str]:
    """一个触点的触达逻辑：首触出字 + 音效 + 侧栏；重复触只给短句 + 轻音效。"""
    ns = ctx["ns"]
    room = RUN_ROOMS[r - 1]
    verb = ctx["verbs"][v]
    entry = ctx["texts"][(room, v)]
    first = entry["first"]
    text_cfg = ctx["text_style"]
    lines = [
        f"# {room} · {verb['label']}（{verb['name']}）：首触出字，重复触只给短句",
        "scoreboard players set #v_first ab_vflag 0",
        f"execute if score #v{r}{v} ab_vflag matches 0 run scoreboard players set #v_first ab_vflag 1",
        f"execute if score #v_first ab_vflag matches 1 run scoreboard players set #v{r}{v} ab_vflag 1",
        f"execute if score #v_first ab_vflag matches 1 run scoreboard players add #v{r}c ab_vflag 1",
    ]
    tags = [TEXT_TAG, f"ab_verb_{v}_{r}", "ab_verb_l1"]
    for i, line in enumerate(first):
        x, y, z = _text_pos(ctx, room, v, i, len(first))
        tjson = _J({"text": line, "color": verb["color"]})
        nbt = _display_nbt(tjson, float(text_cfg["scale"]), int(text_cfg["line_width"]),
                           float(text_cfg["view_range"]),
                           tags if i == 0 else [TEXT_TAG, f"ab_verb_{v}_{r}", "ab_verb_l2"])
        lines.append(
            f"execute if score #v_first ab_vflag matches 1 run summon minecraft:text_display "
            f"{_fmt(x)} {_fmt(y)} {_fmt(z)} {nbt}"
        )
    lines += [
        "execute if score #v_first ab_vflag matches 1 run "
        "playsound minecraft:block.amethyst_block.chime master @s ~ ~ ~ 0.5 1.2",
        "execute if score #v_first ab_vflag matches 0 run "
        + "tellraw @s " + _J({"text": entry["repeat"], "color": "gray"}),
        "execute if score #v_first ab_vflag matches 0 run "
        "playsound minecraft:block.amethyst_block.resonate master @s ~ ~ ~ 0.3 1.1",
        f"execute if score #v_first ab_vflag matches 1 run function {ns}:hud/sidebar_update",
    ]
    if v == "w":
        # B5 确认协议：等（触/重复触/站滑石）之后判定该房是否翻面（说过词 / 未翻 / 额度内才翻）
        lines.append(f"function {ns}:confirm/on_wait/{r}")
    return lines


def _pad_lines(ctx: dict, r: int) -> list[str]:
    """滑石：站上去累计 50 tick 首触；之后再站 80 tick 给一次短句。"""
    wait = int(ctx["pad"]["wait_ticks"])
    repeat = int(ctx["pad"]["repeat_ticks"])
    return [
        f"# {RUN_ROOMS[r - 1]} · 等（滑石）：站 {wait} tick 首触；之后每 {repeat} tick 重复触一次",
        "scoreboard players set #v_onpad ab_vflag 1",
        "scoreboard players add #v_wait ab_vflag 1",
        f"execute if score #v{r}w ab_vflag matches 0 if score #v_wait ab_vflag matches {wait}.. run scoreboard players set #v_wait ab_vflag 0",
        f"execute if score #v{r}w ab_vflag matches 1 if score #v_wait ab_vflag matches {repeat}.. run scoreboard players set #v_wait ab_vflag 0",
        f"execute if score #v_wait ab_vflag matches 0 run function {ctx['ns']}:verb/touch/{r}/w",
    ]


def _tick_lines(ctx: dict) -> list[str]:
    lines = ["# B4 动词层：滑石站位检测（站上去才累计；离开清零）", "scoreboard players set #v_onpad ab_vflag 0"]
    for r in range(1, 10):
        room = RUN_ROOMS[r - 1]
        x, y, z = _pad_world(ctx, room)
        lines.append(
            # dx/dz 取 2.0：刚好覆盖 2×2 滑石（含右/下边缘 0.1 格容差）
            f"execute as @a[tag=ab_owner] at @s if entity @s[x={_fmt(x)},y={_fmt(y)},z={_fmt(z)},dx=2.0,dy=2.0,dz=2.0] "
            f"run function {ctx['ns']}:verb/pad/{r}"
        )
    lines.append("execute if score #v_onpad ab_vflag matches 0 run scoreboard players set #v_wait ab_vflag 0")
    return lines


def _request_lines(ctx: dict) -> list[str]:
    """兜底 /trigger ab_verb set 1..5（1 摸 2 听 3 等 4 说 5 读）。"""
    ns = ctx["ns"]
    msg = ctx["messages"]
    lines = ["# B4 动词层兜底：/trigger ab_verb set 1..5（1 摸 2 听 3 等 4 说 5 读）"]
    for r in range(1, 10):
        for v in ("m", "l", "w", "s", "r"):
            n = VERB_TRIGGER[v]
            lines.append(
                f"execute if score #run ab_phase matches 1..6 if score #run ab_room matches {_ab_room_of(r)} "
                f"if score @s ab_verb matches {n} run function {ns}:verb/touch/{r}/{v}"
            )
    lines += [
        "execute if score #run ab_phase matches 1..6 if score @s ab_verb matches 6.. run tellraw @s "
        + _J({"text": msg["trigger_hint"], "color": "yellow"}),
        "execute unless score #run ab_phase matches 1..6 run tellraw @s "
        + _J({"text": msg["outside"], "color": "gray"}),
    ]
    return lines


def _reset_lines(ctx: dict) -> list[str]:
    lines = ["# B4 动词层 reset（run/start 在 reset_scores 之后调用）：清旗标 / 计数 / 首触文本"]
    for r in range(1, 10):
        for v in VERB_KEYS:
            lines.append(f"scoreboard players set #v{r}{v} ab_vflag 0")
        lines.append(f"scoreboard players set #v{r}c ab_vflag 0")
    for holder in ("#v_first", "#v_wait", "#v_onpad", "#v_show"):
        lines.append(f"scoreboard players set {holder} ab_vflag 0")
    lines.append(f"execute in minecraft:overworld run kill @e[type=minecraft:text_display,tag={TEXT_TAG}]")
    return lines


def _cleanup_lines() -> list[str]:
    return [
        "# B4 动词层清场：首触文本（触石本体/浮字/命中箱由 world/setup 重建）",
        f"execute in minecraft:overworld run kill @e[type=minecraft:text_display,tag={TEXT_TAG}]",
    ]


def _hint_lines(ctx: dict) -> list[str]:
    msg = ctx["messages"]
    return [
        "# B4 动词层开场提示（run/start 末尾）",
        "tellraw @s " + _J([{"text": "◆ ", "color": "gold"}, {"text": msg["hint"], "color": "aqua"}]),
    ]


def _hud_verb_lines(ctx: dict) -> list[str]:
    lines = ["# B4 动词层侧栏行：当前房间已触层数（分数 3，在「连杀」之下）"]
    lines.append("scoreboard players set #v_show ab_vflag 0")
    for r in range(1, 10):
        lines.append(
            f"execute if score #run ab_room matches {_ab_room_of(r)} run "
            f"scoreboard players operation #v_show ab_vflag = #v{r}c ab_vflag"
        )
    for c in range(0, 6):
        lines.append(
            f"execute if score #run ab_phase matches 1..6 if score #v_show ab_vflag matches {c} run "
            f"scoreboard players set §8已触§f{c}§8/5 ab_hud 3"
        )
    return lines


def world_setup_lines(game: dict) -> list[str]:
    """world/setup 追加行：触石本体 + 滑石地面 + 45 个浮字 + 36 个 interaction 命中箱。"""
    ctx = validate_config(game)
    rooms = ctx["rooms"]
    verbs = ctx["verbs"]
    labels = ctx["labels"]
    lines = [
        "# B4 动词层：9 间房 × 5 触（4 触石 + 1 滑石地面）、45 个单字浮字、36 个命中箱",
        "# 命中箱只带一个精确 tag（advancement nbt 严格匹配），旧箱按 36 个精确 tag 逐个清除（每箱一个单 criterion 进度）",
    ]
    for r in range(1, 10):
        for v in CLICK_KEYS:
            lines.append(
                f"execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_verb_{v}_{r}]"
            )
    lines += [
        f"execute in minecraft:overworld run kill @e[type=minecraft:text_display,tag={LABEL_TAG}]",
        f"execute in minecraft:overworld run kill @e[type=minecraft:text_display,tag={TEXT_TAG}]",
    ]
    for r in range(1, 10):
        room = rooms[r - 1]
        ox, oy, oz = ctx["origins"][room]
        for v in CLICK_KEYS:
            ax, az = ctx["anchors"][room][v]
            wx, wz = ox + ax, oz + az
            lines.append(
                f"execute in minecraft:overworld run setblock {wx} {oy + 1} {wz} {verbs[v]['block']}"
            )
        px, pz = ctx["anchors"][room]["w"]
        for dx in (0, 1):
            for dz in (0, 1):
                lines.append(
                    f"execute in minecraft:overworld run setblock {ox + px + dx} {oy} {oz + pz + dz} "
                    f"{verbs['w']['block']}"
                )
    for r in range(1, 10):
        room = rooms[r - 1]
        for v in CLICK_KEYS:
            x, y, z = _anchor_world(ctx, room, v)
            lines.append(
                f"execute in minecraft:overworld run summon minecraft:interaction {_fmt(x)} {_fmt(y)} {_fmt(z)} "
                + _interaction_nbt(f"ab_verb_{v}_{r}")
            )
    for r in range(1, 10):
        room = rooms[r - 1]
        for v in CLICK_KEYS:
            x, y, z = _label_pos(ctx, room, v)
            tjson = _J({"text": verbs[v]["label"], "color": labels["color"]})
            nbt = _display_nbt(tjson, float(labels["scale"]), int(labels["line_width"]),
                               float(labels["view_range"]), [LABEL_TAG, f"ab_verb_{v}_{r}"])
            lines.append(
                f"execute in minecraft:overworld run summon minecraft:text_display {_fmt(x)} {_fmt(y)} {_fmt(z)} {nbt}"
            )
        x, y, z = _label_pos(ctx, room, "w")
        tjson = _J({"text": verbs["w"]["label"], "color": labels["color"]})
        nbt = _display_nbt(tjson, float(labels["scale"]), int(labels["line_width"]),
                           float(labels["view_range"]), [LABEL_TAG, f"ab_verb_w_{r}"])
        lines.append(
            f"execute in minecraft:overworld run summon minecraft:text_display {_fmt(x)} {_fmt(y)} {_fmt(z)} {nbt}"
        )
    return lines


def build(pack: Any, game: dict, root: Path | str = DEFAULT_ROOT) -> dict:
    """生成 abyss:verb/* 与 abyss:hud/verb 函数、动词层进度，并挂到 pack 上。"""
    ctx = validate_config(game, root)
    ns = ctx["ns"]
    pack.fn("verb/touch_adv", *_touch_adv_lines(ctx))
    for r in range(1, 10):
        for v in VERB_KEYS:
            pack.fn(f"verb/touch/{r}/{v}", *_touch_lines(ctx, r, v))
        pack.fn(f"verb/pad/{r}", *_pad_lines(ctx, r))
    pack.fn("verb/tick", *_tick_lines(ctx))
    pack.fn("verb/request", *_request_lines(ctx))
    pack.fn("verb/reset", *_reset_lines(ctx))
    pack.fn("verb/cleanup", *_cleanup_lines())
    pack.fn("verb/hint", *_hint_lines(ctx))
    pack.fn("hud/verb", *_hud_verb_lines(ctx))
    for r in range(1, 10):
        for v in CLICK_KEYS:
            pack.data_file(f"advancements/verb_touch_{v}_{r}.json", advancement_body(ns, r, v))
    return ctx
