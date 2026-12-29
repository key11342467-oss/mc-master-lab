#!/usr/bin/env python3
"""B6 里侧翻面：每间房收下一个词后，在「等」里把里侧翻给你看。

只做一件事（任务板 B6）：B5 确认协议放行后，把该房的里侧效果与里侧浮字放出来。

  * 触发：`abyss:confirm/go/{r}`（B5）里调 `abyss:flip/{r}` + `abyss:flip/text/{r}/{w}`。
  * 效果（`flip/{r}`，每房三类之一，九房各三间）：
      visual  视觉  —— 换旗/换幡 + 额外浮字（fork/shop/boss；fork 不动方块）
      light   灯光  —— 暖光换冷光 / 红灯全灭 / 炭冷（combat_a / rest / elite）
      block   方块  —— 铺面/祭坛换材质（entrance / combat_b / event）
    方块改动用 `fill ... replace` 或 `setblock`；下一局 `run/start` 的 `world/setup` 重放
    房间模板即复位（模板含空气，翻面加上的方块一并清回），不需要单独存旧方块。
  * 浮字（`flip/text/{r}/{w}`，w=1..9 是 B5 归纳词编号）：
    取 `tools/flip_texts.json` 里该房的 1–2 行文案，把 `{word}` 换成对应词簇的簇首单字
    （灯/门/影/火/石/水/字/风/归），在房中央上方 summon `text_display`（tag `ab_flip_txt`）。
    每房 9 个变体 = 9 个函数；`confirm/go/{r}` 按 `#cw{r}` 的值分派到对应变体。
  * 清理：`confirm/reset`（每局开始与 run/cleanup）kill `ab_flip_txt`；方块由下一局
    `world/setup` 重放模板复位。

安全约束（`validate_config` 离线模拟校验，不依赖开服）：
  * 任何翻面都不得动到：触石脚格 y=0、触石本体（verb overlay 格）、滑石 2×2、岔路裂纹格；
    触石/滑石本体被 fill 命中时必须在同一函数里恢复（如 combat_b 的 r 触石）。
  * 不往 y<3 的空气里加方块（不挡路）；浮字/额外浮字落点的格子必须是空气（模板 + 翻面后）。
  * kind 语义：light 只动光源块（旧/新都是发光块）；block 至少动到 y<=1 地面层；
    visual 至少有一处额外浮字或方块改动。
  * 每房改动格数、指令数有上限（见 MAX_*）。

数据：
  game.json["flip"]        配置（文案路径 / 文字样式 / 音效 / 九房 ops + 额外浮字 / 浮字位置）
  tools/flip_texts.json    九房里侧浮字（每房 1–2 行，恰含 1 个 {word}）
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

import gen_world
import textlint
import verb_ingame

DEFAULT_ROOT = Path(__file__).resolve().parent.parent
NS = "abyss"
RUN_ROOMS = ("entrance", "combat_a", "combat_b", "fork", "elite", "rest", "event", "shop", "boss")
KINDS = ("visual", "light", "block")
KIND_COUNTS = {"visual": 3, "light": 3, "block": 3}
FLIP_TAG = "ab_flip_txt"
BLOCK_RE = re.compile(
    r"^(?:minecraft:)?([a-z0-9_]+)(?:\[([a-z0-9_]+=[a-z0-9_]+(?:,[a-z0-9_]+=[a-z0-9_]+)*)\])?$")
SOUND_RE = re.compile(r"^[a-z0-9_]+:[a-z0-9_./]+$")
CJK_PUNCT = set("，。、；：？！——……「」《》（）· ")
FORBIDDEN = ("'", '"', "\\", "§", "\n", "\r", "\t", "{", "}")
TEXT_MIN, TEXT_MAX = 5, 13
TEXT_TOTAL_MAX = 26
EXTRA_MIN, EXTRA_MAX = 2, 12
EXTRA_TOTAL_MAX = 20
# 元词（系统/玩法术语）不得入文案；「里侧」是玩家可见的世界名，允许。
META_WORDS = ("翻面", "确认", "协议", "词簇", "动词", "B5", "B6", "玩家", "触发")
MAX_OPS = 24
MAX_CHANGED = 1400
MAX_EXTRAS = 3
MIN_ANCHOR_DIST = 2.0
MAX_COORD = 26
MAX_Y = 5
STYLE_KEYS = ("colors", "scale", "line_width", "view_range", "line_gap")
EXTRA_STYLE_KEYS = ("color", "scale", "line_width", "view_range", "line_gap")


class FlipConfigError(Exception):
    """flip 配置 / 文案校验失败（build.py 转成 ConfigError）。"""


def _require(cond: bool, message: str) -> None:
    if not cond:
        raise FlipConfigError("flip config: " + message)


def _J(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _fmt(value: float) -> str:
    s = f"{float(value):.4f}".rstrip("0").rstrip(".")
    return s if "." in s else s + ".0"


def _is_air(name: str) -> bool:
    return name in ("air", "cave_air", "void_air")


# --------------------------------------------------------------------------- blocks / states

def _split_full(full: str) -> tuple[str, dict[str, str]]:
    """把 config 里写出的块串（`base[k=v,...]`）拆成 (base, states)。"""
    if "[" not in full:
        return full, {}
    base, rest = full.split("[", 1)
    states = {}
    for pair in rest.rstrip("]").split(","):
        if pair:
            k, v = pair.split("=", 1)
            states[k] = v
    return base, states


def _norm_block(value: Any, where: str) -> dict:
    """校验并规范化块：`glowstone` / `minecraft:glowstone` / `soul_lantern[hanging=true]`。"""
    _require(isinstance(value, str) and value != "", f"{where} must be a block id string")
    m = BLOCK_RE.match(value.strip())
    _require(m is not None, f"{where} invalid block: {value!r}")
    base = m.group(1)
    states: dict[str, str] = {}
    if m.group(2):
        for pair in m.group(2).split(","):
            k, v = pair.split("=", 1)
            states[k] = v
    _require(base in gen_world.ALLOWED_BLOCKS, f"{where} block {base!r} not in gen_world.ALLOWED_BLOCKS")
    _require(base not in gen_world.FORBIDDEN_BLOCKS, f"{where} block {base!r} is forbidden")
    _require(not _is_air(base), f"{where} block may not be air")
    full = base if not states else base + "[" + ",".join(f"{k}={v}" for k, v in sorted(states.items())) + "]"
    return {"base": base, "states": states, "full": full}


def _room_state(room: Any, x: int, y: int, z: int) -> tuple[str, dict[str, str]] | None:
    """模板格状态：(base, states)；空气返回 None。"""
    idx = room._blocks.get((x, y, z))
    if idx is None:
        return None
    name, props = room._palette[idx]
    base = str(name).replace("minecraft:", "")
    if _is_air(base):
        return None
    return base, {str(k): str(v) for k, v in props.items()}


def _state_full(base: str, states: dict[str, str]) -> str:
    if not states:
        return base
    return base + "[" + ",".join(f"{k}={v}" for k, v in sorted(states.items())) + "]"


# --------------------------------------------------------------------------- texts

def load_texts(game: dict, root: Path | str = DEFAULT_ROOT) -> dict:
    _require("flip" in game, "game.json missing flip block")
    flip = game["flip"]
    _require(isinstance(flip, dict), "flip must be an object")
    rel = flip.get("texts")
    _require(isinstance(rel, str) and rel != "" and not Path(rel).is_absolute(),
             "flip.texts 必须是相对项目根的路径")
    root = Path(root).resolve()
    path = (root / rel).resolve()
    _require(path == root or root in path.parents, f"flip.texts 越出项目根：{rel}")
    _require(path.is_file(),
             f"找不到里侧浮字文案：{rel}（核对 tools/flip_texts.json；可用 python tools/flip_ingame.py --check 校验）")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise FlipConfigError(f"里侧浮字文案不是合法 JSON：{rel}: {exc}") from exc
    _require(isinstance(data, dict), "flip_texts must be a JSON object")
    _require(data.get("schema") == 1, "flip_texts.schema must be 1")
    texts = data.get("texts")
    _require(isinstance(texts, dict), "flip_texts.texts must be an object")
    _require(tuple(texts) == RUN_ROOMS,
             f"flip_texts.texts 必须恰好按顺序覆盖 {list(RUN_ROOMS)}")
    return {"data": data, "texts": texts, "path": rel}


def _validate_texts(texts: dict, clusters: list[dict], max_lines: int = 2, lint: bool = True) -> dict:
    """校验九房里侧浮字并渲染 9 个词变体；返回 {room: {"base": [...], "rendered": {w: [...]}}}。"""
    out: dict[str, dict] = {}
    seen_lines: dict[str, str] = {}
    for room in RUN_ROOMS:
        raw = texts.get(room)
        _require(isinstance(raw, list) and 1 <= len(raw) <= max_lines,
                 f"flip_texts.texts.{room} must list 1–{max_lines} lines")
        _require(all(isinstance(ln, str) for ln in raw), f"flip_texts.texts.{room} lines must be strings")
        joined = "".join(raw)
        _require(joined.count("{word}") == 1,
                 f"flip_texts.texts.{room} must contain {{word}} exactly once (got {joined.count('{word}')})")
        _require(joined.count("里侧") == 1,
                 f"flip_texts.texts.{room} must mention 里侧 exactly once (got {joined.count('里侧')})")
        rendered: dict[int, list[str]] = {}
        for c in clusters:
            word = c["word"]
            lines = [ln.replace("{word}", word) for ln in raw]
            for i, ln in enumerate(lines):
                where = f"flip_texts.texts.{room}[{i}] (词={word})"
                _require(ln == ln.strip() and ln != "", f"{where} must be non-empty without edge whitespace")
                _require("  " not in ln, f"{where} must not contain double spaces")
                _require(TEXT_MIN <= len(ln) <= TEXT_MAX,
                         f"{where} length {len(ln)} out of {TEXT_MIN}..{TEXT_MAX}: {ln!r}")
                for ch in ln:
                    _require(ch not in FORBIDDEN, f"{where} has forbidden char {ch!r}")
                    _require((ch in CJK_PUNCT) or ("\u4e00" <= ch <= "\u9fff"),
                             f"{where} has non-CJK char {ch!r}: {ln!r}")
                if lint:
                    res = textlint.lint(ln, "narrative")
                    _require(res["ok"], f"{where} fails textlint: "
                             + "; ".join(f"{v['rule']}@{v.get('span')}" for v in res["violations"][:4]))
            _require(sum(len(ln) for ln in lines) <= TEXT_TOTAL_MAX,
                     f"flip_texts.texts.{room} total length {sum(len(ln) for ln in lines)} > {TEXT_TOTAL_MAX}")
            rendered[c["id"]] = lines
        base = [ln.replace("{word}", "◇") for ln in raw]
        for ln in base:
            _require(ln not in seen_lines, f"flip_texts line duplicates {seen_lines.get(ln)}: {ln!r}")
            seen_lines[ln] = room
        for meta in META_WORDS:
            _require(meta not in joined, f"flip_texts.texts.{room} contains meta word {meta!r}")
        out[room] = {"base": raw, "rendered": rendered}
    _require(len(out) == len(RUN_ROOMS), "flip_texts rooms mismatch")
    return out


# --------------------------------------------------------------------------- helpers

def _protect_cells(game: dict, room: str) -> set[tuple[int, int, int]]:
    """不可被翻面改掉的格子：触石本体与脚格、滑石 2×2、岔路裂纹。"""
    anchors = game["verb"]["anchors"][room]
    prot: set[tuple[int, int, int]] = set()
    # 触石本体（y=1，B4 overlay 格）；脚下 y=0 是普通地面，可随翻面改材质
    for v in ("m", "l", "s", "r"):
        ax, az = anchors[v]
        prot.add((int(ax), 1, int(az)))
    px, pz = anchors["w"]
    for dx in (0, 1):
        for dz in (0, 1):
            prot.add((int(px) + dx, 0, int(pz) + dz))
    if room == "fork":
        for cells in game.get("echo", {}).get("cracks", {}).get("cells", []):
            for cx, cz in cells:
                prot.add((int(cx), 0, int(cz)))
    return prot


def _overlay(game: dict, room: str) -> dict[tuple[int, int, int], str]:
    """B4 动词层在 run 时叠加到模板上的格子（触石本体 + 滑石 2×2），以 full 串表示。"""
    anchors = game["verb"]["anchors"][room]
    verbs = game["verb"]["verbs"]
    out: dict[tuple[int, int, int], str] = {}
    for v in ("m", "l", "s", "r"):
        ax, az = anchors[v]
        blk = _norm_block(verbs[v]["block"], f"verb.verbs.{v}.block")
        out[(int(ax), 1, int(az))] = blk["full"]
    px, pz = anchors["w"]
    wblk = _norm_block(verbs["w"]["block"], "verb.verbs.w.block")
    for dx in (0, 1):
        for dz in (0, 1):
            out[(int(px) + dx, 0, int(pz) + dz)] = wblk["full"]
    return out


def _int_triple(value: Any, where: str) -> tuple[int, int, int]:
    _require(isinstance(value, (list, tuple)) and len(value) == 3
             and all(isinstance(n, int) and not isinstance(n, bool) for n in value),
             f"{where} must be [x, y, z] ints")
    x, y, z = (int(n) for n in value)
    _require(0 <= x <= MAX_COORD and 0 <= z <= MAX_COORD,
             f"{where} x,z ({x},{z}) must be within 0..{MAX_COORD}")
    _require(0 <= y <= MAX_Y, f"{where} y={y} must be within 0..{MAX_Y}")
    return x, y, z


def _float_triple(value: Any, where: str, y_lo: float, y_hi: float) -> tuple[float, float, float]:
    _require(isinstance(value, (list, tuple)) and len(value) == 3
             and all(isinstance(n, (int, float)) and not isinstance(n, bool) for n in value),
             f"{where} must be [x, y, z] numbers")
    x, y, z = (float(n) for n in value)
    _require(1.0 <= x <= 26.0 and 1.0 <= z <= 26.0, f"{where} x,z must be within 1..26")
    _require(y_lo <= y <= y_hi, f"{where} y={y} must be within {y_lo}..{y_hi}")
    return x, y, z


def _check_sound(snd: Any, where: str) -> dict:
    _require(isinstance(snd, dict), f"{where} must be an object")
    for key in ("id", "volume", "pitch"):
        _require(key in snd, f"{where} missing key: {key}")
    _require(isinstance(snd["id"], str) and SOUND_RE.match(snd["id"]) is not None,
             f"{where}.id invalid sound id: {snd['id']!r}")
    _require(isinstance(snd["volume"], (int, float)) and 0.0 < float(snd["volume"]) <= 2.0,
             f"{where}.volume must be 0..2")
    _require(isinstance(snd["pitch"], (int, float)) and 0.5 <= float(snd["pitch"]) <= 2.0,
             f"{where}.pitch must be 0.5..2.0")
    return {"id": snd["id"], "volume": float(snd["volume"]), "pitch": float(snd["pitch"])}


def _check_style(style: Any) -> dict:
    _require(isinstance(style, dict), "flip.style must be an object")
    for key in STYLE_KEYS:
        _require(key in style, f"flip.style missing key: {key}")
    colors = style["colors"]
    _require(isinstance(colors, list) and 1 <= len(colors) <= 2
             and all(isinstance(c, str) and c in verb_ingame.COLORS for c in colors),
             f"flip.style.colors must be 1–2 colors from verb palette; got {colors!r}")
    _require(isinstance(style["scale"], (int, float)) and 0.3 <= float(style["scale"]) <= 1.5,
             "flip.style.scale must be 0.3..1.5")
    _require(isinstance(style["line_width"], int) and 100 <= style["line_width"] <= 400,
             "flip.style.line_width must be 100..400")
    _require(isinstance(style["view_range"], (int, float)) and 6.0 <= float(style["view_range"]) <= 40.0,
             "flip.style.view_range must be 6..40")
    _require(isinstance(style["line_gap"], (int, float)) and 0.25 <= float(style["line_gap"]) <= 0.8,
             "flip.style.line_gap must be 0.25..0.8")
    return {"colors": list(colors), "scale": float(style["scale"]), "line_width": int(style["line_width"]),
            "view_range": float(style["view_range"]), "line_gap": float(style["line_gap"])}


def _check_extra_style(style: Any) -> dict:
    _require(isinstance(style, dict), "flip.extra must be an object")
    for key in EXTRA_STYLE_KEYS:
        _require(key in style, f"flip.extra missing key: {key}")
    _require(isinstance(style["color"], str) and style["color"] in verb_ingame.COLORS,
             f"flip.extra.color invalid: {style['color']!r}")
    _require(isinstance(style["scale"], (int, float)) and 0.3 <= float(style["scale"]) <= 1.5,
             "flip.extra.scale must be 0.3..1.5")
    _require(isinstance(style["line_width"], int) and 100 <= style["line_width"] <= 400,
             "flip.extra.line_width must be 100..400")
    _require(isinstance(style["view_range"], (int, float)) and 6.0 <= float(style["view_range"]) <= 40.0,
             "flip.extra.view_range must be 6..40")
    _require(isinstance(style["line_gap"], (int, float)) and 0.25 <= float(style["line_gap"]) <= 0.8,
             "flip.extra.line_gap must be 0.25..0.8")
    return {"color": style["color"], "scale": float(style["scale"]), "line_width": int(style["line_width"]),
            "view_range": float(style["view_range"]), "line_gap": float(style["line_gap"])}


def _validate_extra_lines(lines: Any, where: str) -> list[str]:
    _require(isinstance(lines, list) and 1 <= len(lines) <= 2, f"{where}.lines must list 1–2 lines")
    out: list[str] = []
    for i, ln in enumerate(lines):
        w = f"{where}.lines[{i}]"
        _require(isinstance(ln, str) and ln != "", f"{w} must be a non-empty string")
        _require(ln == ln.strip() and "  " not in ln, f"{w} must not have edge/double whitespace")
        _require(EXTRA_MIN <= len(ln) <= EXTRA_MAX, f"{w} length {len(ln)} out of {EXTRA_MIN}..{EXTRA_MAX}: {ln!r}")
        for ch in ln:
            _require(ch not in FORBIDDEN, f"{w} has forbidden char {ch!r}")
            _require((ch in CJK_PUNCT) or ("\u4e00" <= ch <= "\u9fff"), f"{w} has non-CJK char {ch!r}: {ln!r}")
        _require("{word}" not in ln, f"{w} must not contain {{word}}")
        for meta in META_WORDS:
            _require(meta not in ln, f"{w} contains meta word {meta!r}")
        res = textlint.lint(ln, "narrative")
        _require(res["ok"], f"{w} fails textlint: "
                 + "; ".join(f"{v['rule']}@{v.get('span')}" for v in res["violations"][:4]))
        out.append(ln)
    _require(sum(len(ln) for ln in out) <= EXTRA_TOTAL_MAX, f"{where} total length > {EXTRA_TOTAL_MAX}")
    return out


# --------------------------------------------------------------------------- config

def validate_config(game: dict, root: Path | str = DEFAULT_ROOT) -> dict:
    _require("flip" in game, "game.json missing flip block")
    flip = game["flip"]
    _require(isinstance(flip, dict), "flip must be an object")
    for key in ("texts", "style", "extra", "sound", "rooms"):
        _require(key in flip, f"flip missing key: {key}")
    ns = str(game.get("namespace", NS))

    style = _check_style(flip["style"])
    extra_style = _check_extra_style(flip["extra"])
    default_sound = _check_sound(flip["sound"], "flip.sound")

    # B5 归纳词（每房 {word} 有 9 个变体）
    import confirm_ingame
    words = confirm_ingame.load_words(game, root)
    clusters = words["clusters"]

    tx = load_texts(game, root)
    texts = _validate_texts(tx["texts"], clusters, max_lines=len(style["colors"]))
    for room in RUN_ROOMS:
        _require(len(tx["texts"][room]) <= len(style["colors"]),
                 f"flip_texts.texts.{room} has {len(tx['texts'][room])} lines but style.colors only {len(style['colors'])}")

    rooms_cfg = flip["rooms"]
    _require(isinstance(rooms_cfg, dict) and tuple(rooms_cfg) == RUN_ROOMS,
             f"flip.rooms 必须恰好按顺序覆盖 {list(RUN_ROOMS)}")
    origins = game["world"]["rooms"]
    anchors = game["verb"]["anchors"]

    kinds: dict[str, str] = {}
    ops_out: dict[str, list[dict]] = {}
    changed_out: dict[str, list[tuple[int, int, int, str, str]]] = {}
    extras_out: dict[str, list[dict]] = {}
    text_pos: dict[str, tuple[float, float, float]] = {}
    sounds: dict[str, dict] = {}

    for room in RUN_ROOMS:
        cfg = rooms_cfg[room]
        _require(isinstance(cfg, dict), f"flip.rooms.{room} must be an object")
        kind = cfg.get("kind")
        _require(kind in KINDS, f"flip.rooms.{room}.kind must be one of {list(KINDS)}")
        kinds[room] = kind
        sounds[room] = _check_sound(cfg["sound"], f"flip.rooms.{room}.sound") if "sound" in cfg else default_sound
        ox, oy, oz = (int(n) for n in origins[room])
        tmpl = gen_world.build_room(room)
        overlay = _overlay(game, room)
        protected = _protect_cells(game, room)

        def init_full(cell: tuple[int, int, int]) -> str | None:
            if cell in overlay:
                return overlay[cell]
            st = _room_state(tmpl, *cell)
            return None if st is None else _state_full(*st)

        # ---- ops（setblock / fill）
        raw_ops = cfg.get("ops", [])
        _require(isinstance(raw_ops, list), f"flip.rooms.{room}.ops must be a list")
        _require(len(raw_ops) <= MAX_OPS, f"flip.rooms.{room}.ops has {len(raw_ops)} ops > {MAX_OPS}")
        ops: list[dict] = []
        for oi, op in enumerate(raw_ops):
            where = f"flip.rooms.{room}.ops[{oi}]"
            _require(isinstance(op, dict), f"{where} must be an object")
            opname = op.get("op")
            if opname == "setblock":
                _require("at" in op and "block" in op, f"{where} setblock needs at + block")
                at = _int_triple(op["at"], f"{where}.at")
                ops.append({"kind": "setblock", "at": at, "block": _norm_block(op["block"], f"{where}.block")})
            elif opname == "fill":
                _require(all(k in op for k in ("from", "to", "block", "replace")),
                         f"{where} fill needs from + to + block + replace")
                a = _int_triple(op["from"], f"{where}.from")
                b = _int_triple(op["to"], f"{where}.to")
                lo = tuple(min(a[i], b[i]) for i in range(3))
                hi = tuple(max(a[i], b[i]) for i in range(3))
                ops.append({"kind": "fill", "from": lo, "to": hi,
                            "block": _norm_block(op["block"], f"{where}.block"),
                            "replace": _norm_block(op["replace"], f"{where}.replace")})
            else:
                raise FlipConfigError(f"flip config: {where}.op must be setblock or fill, got {opname!r}")

        # ---- 模拟：按顺序应用 ops（replace 匹配“当前”状态；初始 = 模板 + B4 overlay）
        state: dict[tuple[int, int, int], str] = {}
        for oi, op in enumerate(ops):
            where = f"flip.rooms.{room}.ops[{oi}]"
            if op["kind"] == "setblock":
                at = op["at"]
                cur = state.get(at, init_full(at))
                _require(cur != op["block"]["full"], f"{where} setblock at {at} is a no-op")
                if cur is None:
                    _require(at[1] >= 3, f"{where} adds block at air cell {at}; only allowed at y>=3")
                state[at] = op["block"]["full"]
            else:
                x0, y0, z0 = op["from"]
                x1, y1, z1 = op["to"]
                filt = op["replace"]
                hits = 0
                for x in range(x0, x1 + 1):
                    for y in range(y0, y1 + 1):
                        for z in range(z0, z1 + 1):
                            c = (x, y, z)
                            cv = state.get(c, init_full(c))
                            if cv is None:
                                continue
                            cbase, cstates = _split_full(cv)
                            if cbase != filt["base"]:
                                continue
                            if filt["states"] and cstates != filt["states"]:
                                continue
                            state[c] = op["block"]["full"]
                            hits += 1
                _require(hits >= 1, f"{where} fill replace {filt['full']!r} matched 0 cells")
        _require(len(state) >= 1 or kind == "visual",
                 f"flip.rooms.{room} must change at least one block (except visual-only rooms)")

        changed: list[tuple[int, int, int, str, str]] = []
        for c in sorted(state):
            iv = init_full(c)
            nv = state[c]
            if iv != nv:
                changed.append((c[0], c[1], c[2], iv if iv is not None else "air", nv))
        _require(len(changed) <= MAX_CHANGED,
                 f"flip.rooms.{room} changes {len(changed)} cells > {MAX_CHANGED}")

        # 保护格：最终状态必须等于初始状态
        for c in sorted(protected):
            iv = init_full(c)
            nv = state.get(c, iv)
            _require(iv == nv, f"flip.rooms.{room} touches protected cell {c}: {iv!r} -> {nv!r}")
        # 空气格：翻面不得在 y<3 的初始空气格里放方块（保护格已覆盖触石/滑石；这里兜底）
        for c, nv in state.items():
            if init_full(c) is None:
                _require(c[1] >= 3, f"flip.rooms.{room} adds block at air cell {c}; only allowed at y>=3")

        # ---- 浮字位置（word text）
        at = cfg.get("text_at")
        tx_, ty_, tz_ = _float_triple(at, f"flip.rooms.{room}.text_at", 3.2, 5.6)
        n_lines = len(tx["texts"][room])
        _require(n_lines <= len(style["colors"]), f"flip.rooms.{room} text lines > colors")
        for i in range(n_lines):
            ly = ty_ - i * style["line_gap"]
            cell = (math.floor(tx_), math.floor(ly), math.floor(tz_))
            _require(init_full(cell) is None and cell not in state,
                     f"flip.rooms.{room}.text_at line {i + 1} cell {cell} is not air")
            _require(3.2 <= ly <= 5.6, f"flip.rooms.{room}.text_at line {i + 1} y={ly:.2f} out of 3.2..5.6")
        for v in ("m", "l", "s", "r"):
            ax, az = anchors[room][v]
            d = math.hypot(tx_ - (int(ax) + 0.5), tz_ - (int(az) + 0.5))
            _require(d >= MIN_ANCHOR_DIST,
                     f"flip.rooms.{room}.text_at too close to verb anchor {v} (d={d:.2f} < {MIN_ANCHOR_DIST})")
        text_pos[room] = (tx_, ty_, tz_)
        word_map = {}
        for i in range(n_lines):
            word_map[i] = (tx_, ty_ - i * style["line_gap"], tz_)

        # ---- 额外浮字（extras）
        raw_extras = cfg.get("extra_texts", [])
        _require(isinstance(raw_extras, list), f"flip.rooms.{room}.extra_texts must be a list")
        _require(len(raw_extras) <= MAX_EXTRAS,
                 f"flip.rooms.{room}.extra_texts has {len(raw_extras)} > {MAX_EXTRAS}")
        extras: list[dict] = []
        for ei, ex in enumerate(raw_extras):
            where = f"flip.rooms.{room}.extra_texts[{ei}]"
            _require(isinstance(ex, dict), f"{where} must be an object")
            _require("pos" in ex and "lines" in ex, f"{where} needs pos + lines")
            ex_pos = _float_triple(ex["pos"], f"{where}.pos", 2.8, 5.6)
            ex_lines = _validate_extra_lines(ex["lines"], where)
            ex_color = ex.get("color", extra_style["color"])
            _require(isinstance(ex_color, str) and ex_color in verb_ingame.COLORS,
                     f"{where}.color invalid: {ex_color!r}")
            for i, _ln in enumerate(ex_lines):
                ly = ex_pos[1] - i * extra_style["line_gap"]
                cell = (math.floor(ex_pos[0]), math.floor(ly), math.floor(ex_pos[2]))
                _require(init_full(cell) is None and cell not in state,
                         f"{where} line {i + 1} cell {cell} is not air")
                _require(2.8 <= ly <= 5.6, f"{where} line {i + 1} y={ly:.2f} out of 2.8..5.6")
                for wi, (wx, wy, wz) in word_map.items():
                    d = math.sqrt((ex_pos[0] - wx) ** 2 + (ly - wy) ** 2 + (ex_pos[2] - wz) ** 2)
                    _require(d >= 0.6, f"{where} line {i + 1} too close to word text line {wi + 1} (d={d:.2f})")
                for v in ("m", "l", "s", "r"):
                    ax, az = anchors[room][v]
                    d = math.hypot(ex_pos[0] - (int(ax) + 0.5), ex_pos[2] - (int(az) + 0.5))
                    _require(d >= MIN_ANCHOR_DIST,
                             f"{where} too close to verb anchor {v} (d={d:.2f} < {MIN_ANCHOR_DIST})")
            extras.append({"pos": ex_pos, "lines": ex_lines, "color": ex_color})
        extras_out[room] = extras

        # ---- kind 语义守卫
        new_bare = {_split_full(c[4])[0] for c in changed}
        orig_bare = {_split_full(c[3])[0] for c in changed}
        lights = gen_world.LIGHT_EMITTERS
        if kind == "light":
            _require(len(changed) >= 1, f"flip.rooms.{room} kind=light must change at least one block")
            _require(all(b in lights for b in orig_bare | new_bare),
                     f"flip.rooms.{room} kind=light must only touch light-emitter blocks: "
                     f"orig={sorted(orig_bare)} new={sorted(new_bare)}")
        elif kind == "block":
            _require(len(changed) >= 1, f"flip.rooms.{room} kind=block must change at least one block")
            _require(any(c[1] <= 1 for c in changed),
                     f"flip.rooms.{room} kind=block should touch floor/ground layer (y<=1)")
            _require(any(b not in lights for b in new_bare),
                     f"flip.rooms.{room} kind=block must place at least one non-light block")
        else:  # visual
            _require(len(changed) + len(extras) >= 1,
                     f"flip.rooms.{room} kind=visual needs at least one extra text or block change")
            _require(len(changed) <= 40, f"flip.rooms.{room} kind=visual changes {len(changed)} cells (>40)")

        # 每房指令数上限（setblock/fill 各 1 条）
        _require(len(ops) <= MAX_OPS, f"flip.rooms.{room} too many ops")
        ops_out[room] = ops
        changed_out[room] = changed

    for k in KINDS:
        _require(sum(1 for v in kinds.values() if v == k) == KIND_COUNTS[k],
                 f"flip.rooms kind distribution must be {KIND_COUNTS}; got {kinds}")

    return {
        "ns": ns,
        "rooms": list(RUN_ROOMS),
        "kinds": kinds,
        "ops": ops_out,
        "changed": changed_out,
        "extras": extras_out,
        "texts": texts,
        "text_pos": text_pos,
        "style": style,
        "extra": extra_style,
        "sounds": sounds,
        "origins": {room: tuple(int(n) for n in origins[room]) for room in RUN_ROOMS},
        "clusters": clusters,
        "words": words["words"],
        "flip_tag": FLIP_TAG,
        "anchors": {room: {v: tuple(int(n) for n in anchors[room][v]) for v in ("m", "l", "s", "r", "w")}
                    for room in RUN_ROOMS},
    }


# --------------------------------------------------------------------------- NBT / functions

def _display_nbt(text_json: str, scale: float, line_width: int, view_range: float, tags: list[str]) -> str:
    tag_s = ",".join(f'"{t}"' for t in tags)
    return (
        "{Tags:[" + tag_s + "],text:" + verb_ingame._q(text_json) +
        ",background:0,alignment:\"center\",billboard:\"center\",line_width:" + str(int(line_width)) +
        ",view_range:" + _fmt(view_range) + "f,shadow:1b,see_through:0b,"
        "transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],"
        "scale:[" + _fmt(scale) + "f," + _fmt(scale) + "f," + _fmt(scale) + "f],"
        "right_rotation:[0.0f,0.0f,0.0f,1.0f]}}"
    )


def _summon(line: str, x: float, y: float, z: float, text_json: str,
            scale: float, line_width: int, view_range: float, tags: list[str]) -> str:
    nbt = _display_nbt(text_json, scale, line_width, view_range, tags)
    return (f"execute in minecraft:overworld run summon minecraft:text_display "
            f"{_fmt(x)} {_fmt(y)} {_fmt(z)} {nbt}")


def _block_cmd(op: dict) -> str:
    if op["kind"] == "setblock":
        x, y, z = op["at"]
        return f"setblock {x} {y} {z} {op['block']['full']}"
    x0, y0, z0 = op["from"]
    x1, y1, z1 = op["to"]
    return f"fill {x0} {y0} {z0} {x1} {y1} {z1} {op['block']['full']} replace {op['replace']['full']}"


def _flip_lines(ctx: dict, room: str, r: int) -> list[str]:
    ox, oy, oz = ctx["origins"][room]
    snd = ctx["sounds"][room]
    kind = ctx["kinds"][room]
    changed = ctx["changed"][room]
    ops = ctx["ops"][room]
    extras = ctx["extras"][room]
    head = (f"# B6 里侧翻面：{room}（{kind}）—— 音效 + {len(ops)} 条方块指令（改 {len(changed)} 格）"
            f" + {len(extras)} 处额外浮字；下一局 world/setup 重放模板复位")
    lines = [
        head,
        f"execute in minecraft:overworld run playsound {snd['id']} master @s ~ ~ ~ "
        f"{_fmt(snd['volume'])} {_fmt(snd['pitch'])}",
    ]
    for op in ops:
        if op["kind"] == "setblock":
            x, y, z = op["at"]
            lines.append(f"execute in minecraft:overworld run setblock {ox + x} {oy + y} {oz + z} {op['block']['full']}")
        else:
            x0, y0, z0 = op["from"]
            x1, y1, z1 = op["to"]
            lines.append(f"execute in minecraft:overworld run fill {ox + x0} {oy + y0} {oz + z0} "
                         f"{ox + x1} {oy + y1} {oz + z1} {op['block']['full']} replace {op['replace']['full']}")
    ex_style = ctx["extra"]
    for ei, ex in enumerate(extras):
        ex_x, ex_y, ex_z = ex["pos"]
        for i, ln in enumerate(ex["lines"]):
            tjson = _J({"text": ln, "color": ex["color"]})
            tags = [FLIP_TAG, f"ab_flip_{room}", f"ab_flip_{room}_x{ei + 1}_{i + 1}"]
            lines.append(_summon(ln, ox + ex_x, oy + ex_y - i * ex_style["line_gap"], oz + ex_z,
                                 tjson, ex_style["scale"], ex_style["line_width"],
                                 ex_style["view_range"], tags))
    return lines


def _text_lines(ctx: dict, room: str, r: int, cid: int) -> list[str]:
    ox, oy, oz = ctx["origins"][room]
    style = ctx["style"]
    tx, ty, tz = ctx["text_pos"][room]
    rendered = ctx["texts"][room]["rendered"][cid]
    word = ctx["words"][cid]
    lines = [f"# B6 里侧浮字：{room}，词={word}（簇 {cid}）—— {len(rendered)} 行，tag {FLIP_TAG}",
             f"# 位置 {_fmt(ox + tx)} {_fmt(oy + ty)} {_fmt(oz + tz)}"]
    for i, ln in enumerate(rendered):
        color = style["colors"][min(i, len(style["colors"]) - 1)]
        tjson = _J({"text": ln, "color": color})
        tags = [FLIP_TAG, f"ab_flip_{room}", f"ab_flip_w{cid}", f"ab_flip_{room}_l{i + 1}"]
        lines.append(_summon(ln, ox + tx, oy + ty - i * style["line_gap"], oz + tz,
                             tjson, style["scale"], style["line_width"], style["view_range"], tags))
    return lines


def build(pack: Any, game: dict, root: Path | str = DEFAULT_ROOT) -> dict:
    """生成 abyss:flip/{r}（r=1..9）与 abyss:flip/text/{r}/{w}（w=1..9）。"""
    ctx = validate_config(game, root)
    for r, room in enumerate(RUN_ROOMS, start=1):
        pack.fn(f"flip/{r}", *_flip_lines(ctx, room, r))
        for cid in range(1, 10):
            pack.fn(f"flip/text/{r}/{cid}", *_text_lines(ctx, room, r, cid))
    return ctx


# --------------------------------------------------------------------------- CLI

def _cli() -> int:
    import argparse

    ap = argparse.ArgumentParser(description="B5/B6 里侧浮字与翻面配置校验")
    ap.add_argument("--check", action="store_true", help="校验 game.json flip + flip_texts.json + 九房模拟")
    ap.add_argument("--root", default=str(DEFAULT_ROOT), help="项目根（默认 tools/..）")
    ap.add_argument("--json", action="store_true", help="输出 JSON 摘要（测试/脚本用）")
    args = ap.parse_args()
    root = Path(args.root).resolve()
    game = json.loads((root / "game.json").read_text(encoding="utf-8"))
    try:
        ctx = validate_config(game, root)
    except FlipConfigError as exc:
        print("FAIL", exc)
        return 1
    if args.json:
        out = {
            "rooms": ctx["rooms"],
            "kinds": ctx["kinds"],
            "changed": {room: [[c[0], c[1], c[2], c[3], c[4]] for c in ctx["changed"][room]]
                        for room in RUN_ROOMS},
            "extras": {room: [{"pos": list(e["pos"]), "lines": e["lines"]} for e in ctx["extras"][room]]
                       for room in RUN_ROOMS},
            "text_pos": {room: list(ctx["text_pos"][room]) for room in RUN_ROOMS},
            "words": ctx["words"],
        }
        print(json.dumps(out, ensure_ascii=False))
        return 0
    print(f"OK flip: {len(ctx['rooms'])} rooms, kinds={ctx['kinds']}")
    for room in RUN_ROOMS:
        pos = ctx["text_pos"][room]
        print(f"  {room:9s} {ctx['kinds'][room]:6s} ops={len(ctx['ops'][room])} "
              f"changed={len(ctx['changed'][room]):4d} extras={len(ctx['extras'][room])} "
              f"text_at=({pos[0]:.2f},{pos[1]:.2f},{pos[2]:.2f}) base={ctx['texts'][room]['base']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
