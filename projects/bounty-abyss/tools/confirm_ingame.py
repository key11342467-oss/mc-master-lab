#!/usr/bin/env python3
"""B5 确认协议：对着房说一个归纳词，它不应你；下次「等」，房会翻面（里侧）。

只做一件事（任务板 B5）：聊天栏输入归纳词（JSON 词簇）→ 不做任何确认；下次「等」触发该房翻面。

  * 输入：`/trigger ab_word set 1..9`（1 灯 2 门 3 影 4 火 5 石 6 水 7 字 8 风 9 归）。
    值 1..9 是 `tools/confirm_words.json` 里的九簇归纳词编号；簇内近义词归到簇首字。
    **登记成功不给任何回执**（无聊天、无音效、无浮字）——只有 `#cw{r}` 记下这个词。
    越界值（10..）给一句「没听清」提示；不在局内 / 不在房里给一句「不是说话的时候」。
  * 等待：房里滑石上的「等」（B4 的 w）触发 `confirm/on_wait/{r}`：
    若这间房说过词（`#cw{r}` 1..9）、还没翻过（`#fl{r}`=0）、本局翻面数 < 2（`#c_cnt` 0..1），
    就翻面：置 `#fl{r}=1`、`#c_cnt += 1`，调 `abyss:flip/{r}`（里侧效果）+ `flip/text/{r}/{w}`（浮字带上
    该簇的簇首字），然后清 `#cw{r}`，更新侧栏。重复「等」或已翻过的房不再翻。
  * 每局最多翻 2 个（`max_flips`）；`run/start` 的 `confirm/reset` 清空 9 个词 + 9 个翻面旗 + 计数
    并清掉上一局的里侧浮字；`run/cleanup` 也调 `confirm/reset`（里侧浮字不带到营地）。
  * 里侧浮字只由 flip 模块生成（tag `ab_flip_txt`）；侧栏新增一行「里侧 x/2」（分数 2，在「已触」之下）。

记分板（objective `ab_confirm`，档案 objective，load 用 add 0 零初始化）：
  #cw{r}   房 r 说过的词（1..9；0=没说过；翻面后清 0）
  #fl{r}   房 r 本局是否已翻面（0/1）
  #c_cnt   本局已翻面数（0..max_flips）

数据：
  game.json["confirm"]         配置（词表路径 / max_flips / 提示文案）
  tools/confirm_words.json     九簇归纳词（簇首字 + 近义词）
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

# 房序与 verb 一致（r=1..9）。这里只依赖房间名，不 import verb_ingame，避免循环依赖。
RUN_ROOMS = ("entrance", "combat_a", "combat_b", "fork", "elite", "rest", "event", "shop", "boss")
# #run ab_room 取值（gen_world.ROOM_ORDER）→ verb 房序 r
AB_ROOM_TO_R = {1: 1, 2: 2, 3: 3, 4: 5, 5: 6, 6: 7, 7: 8, 8: 4, 9: 9}
NS = "abyss"
OBJECTIVE = "ab_confirm"
TRIGGER = "ab_word"
FLIP_TAG = "ab_flip_txt"
DEFAULT_ROOT = Path(__file__).resolve().parent.parent
FORBIDDEN = ("'", '"', "\\", "§", "\n", "\r", "\t")
CJK_RE = __import__("re").compile(r"^[\u4e00-\u9fff]{1,2}$")
CLUSTER_MIN, CLUSTER_MAX = 8, 20


class ConfirmConfigError(Exception):
    """confirm 配置 / 词簇校验失败（build.py 转成 ConfigError）。"""


def _require(cond: bool, message: str) -> None:
    if not cond:
        raise ConfirmConfigError("confirm config: " + message)


def _J(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _fmt(value: float) -> str:
    s = f"{float(value):.4f}".rstrip("0").rstrip(".")
    return s if "." in s else s + ".0"


def _clean_text(value: Any, where: str) -> str:
    _require(isinstance(value, str) and value != "", f"{where} must be a non-empty string")
    _require(value == value.strip(), f"{where} must not have leading/trailing whitespace")
    for ch in FORBIDDEN:
        _require(ch not in value, f"{where} has forbidden character {ch!r}")
    return value


# --------------------------------------------------------------------------- config

def _load_word_file(game: dict, root: Path | str = DEFAULT_ROOT) -> tuple[dict, Path]:
    _require("confirm" in game, "game.json missing confirm block")
    confirm = game["confirm"]
    _require(isinstance(confirm, dict), "confirm must be an object")
    rel = confirm.get("words")
    _require(isinstance(rel, str) and rel != "" and not Path(rel).is_absolute(),
             "confirm.words 必须是相对项目根的路径")
    root = Path(root).resolve()
    path = (root / rel).resolve()
    _require(path == root or root in path.parents, f"confirm.words 越出项目根：{rel}")
    _require(path.is_file(),
             f"找不到归纳词表：{rel}（核对 tools/confirm_words.json；可用 python tools/confirm_ingame.py --check 校验）")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ConfirmConfigError(f"归纳词表不是合法 JSON：{rel}: {exc}") from exc
    _require(isinstance(data, dict), "confirm_words must be a JSON object")
    return data, path


def words_text(ctx: dict) -> str:
    """「1灯 2门 … 9归」词表串（提示文案用）。"""
    return " ".join(f"{cid}{word}" for cid, word in sorted(ctx["words"].items()))


def load_words(game: dict, root: Path | str = DEFAULT_ROOT) -> dict:
    """校验并返回归纳词表上下文：{words:{id:簇首字}, clusters:[...], count}。"""
    data, path = _load_word_file(game, root)
    _require(data.get("schema") == 1, "confirm_words.schema must be 1")
    clusters = data.get("clusters")
    _require(isinstance(clusters, list), "confirm_words.clusters must be a list")
    count = len(RUN_ROOMS)
    _require(len(clusters) == count, f"confirm_words.clusters 必须恰好 {count} 簇（九房九词）")
    _require(data.get("count") == count, f"confirm_words.count must be {count}")
    ids = [c.get("id") for c in clusters]
    _require(ids == list(range(1, count + 1)), "confirm_words 簇 id 必须为 1..9 顺序")
    seen: dict[str, int] = {}
    out: list[dict] = []
    for c in clusters:
        _require(isinstance(c, dict), f"cluster {c.get('id')} must be an object")
        cid = c["id"]
        word = c.get("word")
        _require(isinstance(word, str) and CJK_RE.fullmatch(word) is not None,
                 f"cluster {cid}.word 必须是 1–2 个汉字")
        _require(len(word) == 1, f"cluster {cid}.word 簇首字必须是单字：{word!r}")
        words = c.get("words")
        _require(isinstance(words, list) and CLUSTER_MIN <= len(words) <= CLUSTER_MAX,
                 f"cluster {cid}.words 必须是 {CLUSTER_MIN}–{CLUSTER_MAX} 个词")
        _require(words[0] == word, f"cluster {cid}.words[0] 必须是簇首字 {word!r}")
        _require(len(words) == len(set(words)), f"cluster {cid}.words 有重复词")
        for w in words:
            _require(isinstance(w, str) and CJK_RE.fullmatch(w) is not None,
                     f"cluster {cid} 词 {w!r} 必须是 1–2 个汉字")
            _require(w not in seen, f"词 {w!r} 同时出现在簇 {seen.get(w)} 与簇 {cid}（词簇必须互斥）")
            seen[w] = cid
        out.append({"id": cid, "word": word, "words": list(words)})
    _require(len(seen) >= 90, f"归纳词表过小：{len(seen)} 词（至少 90）")
    return {"words": {c["id"]: c["word"] for c in out}, "clusters": out,
            "all_words": sorted(seen, key=lambda w: (seen[w], w)), "count": count}


def validate_config(game: dict, root: Path | str = DEFAULT_ROOT) -> dict:
    _require("confirm" in game, "game.json missing confirm block")
    confirm = game["confirm"]
    _require(isinstance(confirm, dict), "confirm must be an object")
    for key in ("words", "max_flips", "messages"):
        _require(key in confirm, f"confirm missing key: {key}")
    max_flips = confirm["max_flips"]
    _require(isinstance(max_flips, int) and not isinstance(max_flips, bool) and 1 <= max_flips <= 4,
             "confirm.max_flips must be an int in 1..4")
    msgs = confirm["messages"]
    _require(isinstance(msgs, dict), "confirm.messages must be an object")
    for key in ("hint", "help_line", "bad_word", "outside"):
        _clean_text(msgs.get(key), f"confirm.messages.{key}")
    words = load_words(game, root)
    rooms = game.get("verb", {}).get("rooms")
    _require(isinstance(rooms, list) and tuple(rooms) == RUN_ROOMS,
             f"confirm 依赖 verb.rooms == {list(RUN_ROOMS)}")
    origins = game.get("world", {}).get("rooms", {})
    for name in RUN_ROOMS:
        _require(name in origins, f"world.rooms missing run room {name}")
    return {
        "ns": str(game.get("namespace", NS)),
        "rooms": list(RUN_ROOMS),
        "words": words["words"],
        "clusters": words["clusters"],
        "max_flips": max_flips,
        "messages": {k: str(msgs[k]) for k in ("hint", "help_line", "bad_word", "outside")},
        "origins": {name: tuple(int(v) for v in origins[name]) for name in RUN_ROOMS},
        "trigger": TRIGGER,
        "objective": OBJECTIVE,
        "flip_tag": FLIP_TAG,
    }


# --------------------------------------------------------------------------- functions

def _record_lines(ctx: dict) -> list[str]:
    """把 @s ab_word（1..9）记到当前房：ab_room → #cw{r}；不产生任何回执。"""
    msg = ctx["messages"]["outside"]
    lines = ["# B5 确认协议：把 @s ab_word 记到当前房（静默；不发消息、不放音效）"]
    for ab in range(1, 10):
        r = AB_ROOM_TO_R[ab]
        lines.append(
            f"execute if score #run ab_room matches {ab} run "
            f"scoreboard players operation #cw{r} ab_confirm = @s ab_word"
        )
    lines.append("execute unless score #run ab_room matches 1..9 run tellraw @s " + _J({"text": msg, "color": "gray"}))
    return lines


def _save_lines(ctx: dict) -> list[str]:
    """局内登记、局外提示（「不是说话的时候」）。"""
    msg = ctx["messages"]["outside"]
    return [
        "# B5 确认协议 save：局内（ab_phase 1..7）静默登记；局外只提示",
        f"execute if score #run ab_phase matches 1..7 run function {ctx['ns']}:confirm/record",
        "execute unless score #run ab_phase matches 1..7 run tellraw @s " + _J({"text": msg, "color": "gray"}),
    ]


def _bad_lines(ctx: dict) -> list[str]:
    msg = ctx["messages"]["bad_word"]
    return [
        "# B5 确认协议：越界词（10..）只提示，不登记",
        "tellraw @s " + _J({"text": msg, "color": "gray"}),
    ]


def _on_wait_lines(ctx: dict, r: int) -> list[str]:
    """等 → 翻面判定入口（由 verb/touch/{r}/w 末尾调用）。"""
    cap = int(ctx["max_flips"])
    return [
        f"# B5 确认协议：{RUN_ROOMS[r - 1]} 的「等」是否翻面（有词 1..9 / 未翻 / 额度 {cap}）",
        f"execute if score #run ab_phase matches 1..7 if score #fl{r} ab_confirm matches 0 "
        f"if score #c_cnt ab_confirm matches ..{cap - 1} if score #cw{r} ab_confirm matches 1..9 "
        f"run function {ctx['ns']}:confirm/go/{r}",
    ]


def _go_lines(ctx: dict, r: int) -> list[str]:
    """翻面：置旗标、计额度、调里侧效果与词版浮字、清词、更新侧栏。"""
    ns = ctx["ns"]
    lines = [
        f"# B5 确认协议：翻面 {RUN_ROOMS[r - 1]}（额度 -1、词被收下后清空）",
        f"scoreboard players set #fl{r} ab_confirm 1",
        "scoreboard players add #c_cnt ab_confirm 1",
        f"function {ns}:flip/{r}",
    ]
    for w in range(1, 10):
        lines.append(
            f"execute if score #cw{r} ab_confirm matches {w} run function {ns}:flip/text/{r}/{w}"
        )
    lines += [
        f"scoreboard players set #cw{r} ab_confirm 0",
        f"function {ns}:hud/sidebar_update",
    ]
    return lines


def _reset_lines(ctx: dict) -> list[str]:
    lines = ["# B5 确认协议 reset（run/start 与 run/cleanup 调用）：清 9 词、9 翻面旗、额度、上一局里侧浮字"]
    lines.append("scoreboard players set #c_cnt ab_confirm 0")
    for r in range(1, 10):
        lines.append(f"scoreboard players set #cw{r} ab_confirm 0")
        lines.append(f"scoreboard players set #fl{r} ab_confirm 0")
    lines.append(f"execute in minecraft:overworld run kill @e[type=minecraft:text_display,tag={FLIP_TAG}]")
    return lines


def _hint_lines(ctx: dict) -> list[str]:
    msg = ctx["messages"]["hint"]
    return [
        "# B5 确认协议开场提示（run/start 末尾，紧接 verb/hint）",
        "tellraw @s " + _J([{"text": "◆ ", "color": "gold"}, {"text": msg, "color": "aqua"}]),
    ]


def _hud_lines(ctx: dict) -> list[str]:
    """侧栏「里侧 x/2」：分数 2（在「已触」之下）；只在局内显示。"""
    cap = int(ctx["max_flips"])
    lines = ["# B5 确认协议侧栏行：本局已翻面数（分数 2，在「已触」之下）"]
    for c in range(0, cap + 1):
        lines.append(
            f"execute if score #run ab_phase matches 1..7 if score #c_cnt ab_confirm matches {c} run "
            f"scoreboard players set §8里侧§f{c}§8/{cap} ab_hud 2"
        )
    return lines


def load_lines() -> list[str]:
    """load 用 add 0 零初始化（/reload 不覆盖进行中的词与翻面状态）。"""
    lines = []
    for r in range(1, 10):
        lines.append(f"scoreboard players add #cw{r} ab_confirm 0")
        lines.append(f"scoreboard players add #fl{r} ab_confirm 0")
    lines.append("scoreboard players add #c_cnt ab_confirm 0")
    return lines


def build(pack: Any, game: dict, root: Path | str = DEFAULT_ROOT) -> dict:
    """生成 abyss:confirm/* 与 abyss:hud/confirm；翻面函数由 flip_ingame 生成。"""
    ctx = validate_config(game, root)
    ns = ctx["ns"]
    pack.fn("confirm/save", *_save_lines(ctx))
    pack.fn("confirm/record", *_record_lines(ctx))
    pack.fn("confirm/bad", *_bad_lines(ctx))
    for r in range(1, 10):
        pack.fn(f"confirm/on_wait/{r}", *_on_wait_lines(ctx, r))
        pack.fn(f"confirm/go/{r}", *_go_lines(ctx, r))
    pack.fn("confirm/reset", *_reset_lines(ctx))
    pack.fn("confirm/hint", *_hint_lines(ctx))
    pack.fn("hud/confirm", *_hud_lines(ctx))
    return ctx
