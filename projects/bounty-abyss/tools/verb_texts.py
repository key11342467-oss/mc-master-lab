#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B4 空白动词层 · 45 组触石文本的加载 / 校验 / 查表（纯标准库，无第三方依赖）。

用法（在 projects/bounty-abyss/ 下）：
  python tools/verb_texts.py --check                  # 校验 tools/verb_texts.json，通过退出 0，失败退出 1
  python tools/verb_texts.py --table                  # 打印 45 行 TSV（id / room / verb / 字数 / 首触 / repeat）
  python tools/verb_texts.py --check --json           # 机器可读校验结果
  python tools/verb_texts.py --check --input X.json --pool Y.json   # 指定被校文件 / 碑池
  不带参数时默认 --check。

JSON 契约（接线代码按此读取，键名不可改）：
  {
    "schema": 1,
    "count": 45,
    "verbs": {"m": "摸", "l": "听", "w": "等", "s": "说", "r": "读"},
    "rooms": ["entrance", "combat_a", "combat_b", "fork", "elite",
              "rest", "event", "shop", "boss"],
    "entries": [
      {"id": 1, "room": "entrance", "room_id": 1, "verb": "m",
       "first": ["…", "…"], "text": "……", "repeat": "……",
       "chars": 12, "repeat_chars": 5}
    ]
  }
  - entries 顺序固定：room_id 1..9 × 动词顺序 m,l,w,s,r；id 1..45 连续。
  - first 1–2 行、每行 1–13 字；text == "".join(first)；chars == len(text) ∈ [10, 24]。
  - repeat 单行 4–10 字；repeat_chars == len(repeat)。
  - 字符集：汉字 + 中文标点（，。、；：？！—…「」『』·）；禁 ASCII 引号 / 反斜杠 / § /
    换行 / 空白 / 控制字符；不用阿拉伯数字、英文、游戏术语。
  - 每 (room, verb) 恰一条；45 条首触互不相同；45 条 repeat 互不相同；首触与 repeat
    不重合；不与 tools/stele_pool.json 的整句（87 条）或单行（91 行，去重 89）完全重复。
  - 视角：首触必含「它」；全表不含「你」「您」。
  - 文风（禁比喻、顿悟、议论、陈词等）由 tools/textlint.py --kind narrative 另校，
    本模块只查契约与「违禁词」名单。

模块接口：
  load_json(path) -> dict
  validate_payload(payload, pool=None) -> list[tuple[str, bool, str]]
  check_payload(payload, pool=None) -> tuple[bool, list[tuple[str, bool, str]]]
  validate_file(input_path, pool_path=None) -> list[tuple[str, bool, str]]
  format_check(items) -> str
  table_text(payload) -> str
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INPUT = ROOT / "tools" / "verb_texts.json"
DEFAULT_POOL = ROOT / "tools" / "stele_pool.json"

SCHEMA = 1
COUNT = 45
# 动词顺序即 entries 的快慢轴：m 摸 / l 听 / w 等 / s 说 / r 读
VERBS: list[tuple[str, str]] = [
    ("m", "摸"),
    ("l", "听"),
    ("w", "等"),
    ("s", "说"),
    ("r", "读"),
]
VERB_MAP = dict(VERBS)
VERB_ORDER = [k for k, _ in VERBS]
# 房间顺序即 room_id 1..9；注意它不是 ab_room 的编号（ab_room 取 gen_world.ROOM_ORDER 索引，
# fork=8/elite=4/rest=5/event=6/shop=7；verb_ingame._ab_room_of 负责映射）
ROOMS: list[str] = [
    "entrance",
    "combat_a",
    "combat_b",
    "fork",
    "elite",
    "rest",
    "event",
    "shop",
    "boss",
]

TOP_KEYS = ["schema", "count", "verbs", "rooms", "entries"]
ENTRY_KEYS = [
    "id",
    "room",
    "room_id",
    "verb",
    "first",
    "text",
    "repeat",
    "chars",
    "repeat_chars",
]

FIRST_LINES_MIN, FIRST_LINES_MAX = 1, 2
LINE_MIN, LINE_MAX = 1, 13
TEXT_MIN, TEXT_MAX = 10, 24
REPEAT_MIN, REPEAT_MAX = 4, 10

# 允许的中文标点（与契约一致：，。、；：？！—…「」『』·）
PUNCT = set("，。、；：？！—…「」『』·")

# 违禁词：游戏术语 / 系统腔（文风规则另见 textlint --kind narrative）
GAME_TERMS = [
    "生命", "金币", "印记", "卡牌", "秘卷", "遗物", "商店", "战斗", "关卡", "触发",
    "点数", "等级", "经验", "血量", "伤害", "仇恨", "背包", "道具", "装备", "技能",
    "副本", "任务", "奖励", "界面", "系统", "存档", "读档", "刷新", "属性", "数值",
]
VIEW_BANNED = ("你", "您")


# ---------------------------------------------------------------------------
# 读取
# ---------------------------------------------------------------------------

def load_json(path: str | Path) -> dict:
    """按 UTF-8 读取 JSON 文件（不吞错：读不到 / 解析失败按 OSError / ValueError 抛给调用方）。"""
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8"))


def _rel(path: str | Path) -> str:
    """路径尽量显示为相对项目内的 posix 形式，便于日志稳定。"""
    p = Path(path)
    try:
        return p.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(p)


# ---------------------------------------------------------------------------
# 小工具
# ---------------------------------------------------------------------------

def is_cjk(ch: str) -> bool:
    """基本区汉字（U+4E00–U+9FFF）；本表 90 条只用基本区。"""
    return "\u4e00" <= ch <= "\u9fff"


def _tag(entry: dict) -> str:
    return f"#{entry.get('id', '?')}({entry.get('room', '?')}/{entry.get('verb', '?')})"


def _summ(errs: list[str], limit: int = 5) -> str:
    if not errs:
        return ""
    body = "；".join(errs[:limit])
    if len(errs) > limit:
        body += f"；…另有 {len(errs) - limit} 处"
    return body


def _dups(values: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for v in values:
        if v in seen and v not in out:
            out.append(v)
        seen.add(v)
    return out


def pool_index(pool: dict | None) -> tuple[set[str], set[str]]:
    """返回 (整句集合, 单行集合)；池结构异常时返回空集合，由调用方报错。"""
    texts: set[str] = set()
    lines: set[str] = set()
    if not isinstance(pool, dict) or not isinstance(pool.get("entries"), list):
        return texts, lines
    for e in pool["entries"]:
        if not isinstance(e, dict):
            continue
        if isinstance(e.get("text"), str):
            texts.add(e["text"])
        for ln in e.get("lines", []) if isinstance(e.get("lines"), list) else []:
            if isinstance(ln, str):
                lines.add(ln)
    return texts, lines


# ---------------------------------------------------------------------------
# 契约校验
# ---------------------------------------------------------------------------

def validate_payload(payload: dict, pool: dict | None = None) -> list[tuple[str, bool, str]]:
    """校验 verb_texts.json 的契约与内容约束。

    返回 [(label, ok, detail), ...]；detail 在通过时也写明口径/统计，失败时给出定位。
    pool 传入 tools/stele_pool.json 对象时追加「池撞句」检查；None 时跳过该项。
    """
    items: list[tuple[str, bool, str]] = []

    def add(label: str, ok: bool, detail: str = "") -> bool:
        items.append((label, bool(ok), detail))
        return bool(ok)

    if not isinstance(payload, dict):
        add("顶层结构", False, f"根节点应为 JSON 对象，实际为 {type(payload).__name__}")
        return items

    # --- 顶层字段
    missing = [k for k in TOP_KEYS if k not in payload]
    extra = [k for k in payload if k not in TOP_KEYS]
    add(
        "顶层键",
        not missing and not extra,
        "schema/count/verbs/rooms/entries 齐全，无多余键" if not missing and not extra
        else f"缺={missing} 多={extra}",
    )

    add("schema 版本", payload.get("schema") == SCHEMA,
        f"schema={payload.get('schema')!r}，应为 {SCHEMA}")

    verbs = payload.get("verbs")
    verbs_ok = isinstance(verbs, dict) and list(verbs.items()) == VERBS
    add("动词映射", verbs_ok,
        "m=摸 l=听 w=等 s=说 r=读（键序 m,l,w,s,r）" if verbs_ok
        else f"实际={verbs!r}，应为 {dict(VERBS)!r}")

    rooms = payload.get("rooms")
    rooms_ok = rooms == ROOMS
    add("房间顺序", rooms_ok, "9 房：entrance→boss" if rooms_ok else f"实际={rooms!r}")

    entries = payload.get("entries")
    if not isinstance(entries, list):
        add("entries 列表", False, f"entries 应为数组，实际为 {type(entries).__name__}")
        return items

    expected_count = len(ROOMS) * len(VERBS)
    add("count 口径", payload.get("count") == expected_count and len(entries) == expected_count,
        f"count={payload.get('count')!r}，entries={len(entries)}，应均为 {expected_count}")

    non_dict = [i + 1 for i, e in enumerate(entries) if not isinstance(e, dict)]
    if non_dict:
        add("条目结构", False, f"以下条目不是对象: {non_dict[:10]}")
        return items

    # --- 条目键 / 顺序 / 定位 / 覆盖
    key_errs = []
    for i, e in enumerate(entries, 1):
        if set(e) != set(ENTRY_KEYS):
            key_errs.append(f"#{i} 键={sorted(e)}")
    add("条目键", not key_errs,
        f"每条恰含 {len(ENTRY_KEYS)} 键" if not key_errs else _summ(key_errs))

    ids = [e.get("id") for e in entries]
    ids_ok = all(type(x) is int for x in ids) and ids == list(range(1, expected_count + 1))
    add("id 连续", ids_ok, "1..45 连续" if ids_ok else f"实际={ids}")

    pos_errs = []
    for i, e in enumerate(entries):
        exp_room_id = i // len(VERBS) + 1
        exp_room = ROOMS[i // len(VERBS)]
        exp_verb = VERB_ORDER[i % len(VERBS)]
        for key, exp in (("room_id", exp_room_id), ("room", exp_room), ("verb", exp_verb)):
            if e.get(key) != exp:
                pos_errs.append(f"#{i + 1} {key}={e.get(key)!r}≠{exp!r}")
    add("顺序定位", not pos_errs,
        "id → room_id/room/verb 一一对应（1..9 × m,l,w,s,r）" if not pos_errs else _summ(pos_errs))

    pairs = [(e.get("room"), e.get("verb")) for e in entries]
    expected_pairs = [(r, v) for r in ROOMS for v in VERB_ORDER]
    pair_dups = _dups([f"{r}/{v}" for r, v in pairs])
    pair_missing = [f"{r}/{v}" for r, v in expected_pairs if (r, v) not in pairs]
    cov_ok = not pair_dups and not pair_missing and len(pairs) == len(expected_pairs)
    add("触点覆盖", cov_ok,
        "45 个 (room, verb) 全覆盖、无重复" if cov_ok
        else f"重复={pair_dups} 缺失={pair_missing}")

    # --- 首触：行数 / 行宽 / 拼接 / 字数
    shape_errs, line_errs, join_errs, char_errs = [], [], [], []
    text_len_min, text_len_max = 10 ** 9, 0
    for e in entries:
        tag = _tag(e)
        first = e.get("first")
        if not isinstance(first, list) or not (FIRST_LINES_MIN <= len(first) <= FIRST_LINES_MAX) \
                or not all(isinstance(x, str) and x for x in first):
            shape_errs.append(f"{tag} first={first!r}")
            continue
        for ln in first:
            if not (LINE_MIN <= len(ln) <= LINE_MAX):
                line_errs.append(f"{tag} 行宽={len(ln)}: {ln!r}")
        text = e.get("text")
        if not isinstance(text, str):
            join_errs.append(f"{tag} text 非字符串")
            continue
        if text != "".join(first):
            join_errs.append(f"{tag} text≠''.join(first)")
        chars = e.get("chars")
        if type(chars) is not int or chars != len(text):
            char_errs.append(f"{tag} chars={chars!r} len(text)={len(text)}")
        if not (TEXT_MIN <= len(text) <= TEXT_MAX):
            char_errs.append(f"{tag} 首触 {len(text)} 字，越界 {TEXT_MIN}–{TEXT_MAX}: {text}")
        text_len_min = min(text_len_min, len(text))
        text_len_max = max(text_len_max, len(text))
    add("首触结构", not shape_errs and not line_errs,
        "first 为 1–2 行、每行 1–13 字" if not shape_errs and not line_errs
        else _summ(shape_errs + line_errs))
    add("首触口径", not join_errs and not char_errs,
        f"text=''.join(first)，chars=len(text)，45 条均在 {TEXT_MIN}–{TEXT_MAX} 字（实测 {text_len_min}–{text_len_max}）"
        if not join_errs and not char_errs else _summ(join_errs + char_errs))

    # --- repeat：单行 / 4–10 字 / 计数
    rep_errs = []
    rep_len_min, rep_len_max = 10 ** 9, 0
    for e in entries:
        tag = _tag(e)
        repeat = e.get("repeat")
        rc = e.get("repeat_chars")
        if not isinstance(repeat, str) or not repeat:
            rep_errs.append(f"{tag} repeat={repeat!r}")
            continue
        if "\n" in repeat or "\r" in repeat:
            rep_errs.append(f"{tag} repeat 含换行")
        if not (REPEAT_MIN <= len(repeat) <= REPEAT_MAX):
            rep_errs.append(f"{tag} repeat {len(repeat)} 字，越界 {REPEAT_MIN}–{REPEAT_MAX}: {repeat}")
        if type(rc) is not int or rc != len(repeat):
            rep_errs.append(f"{tag} repeat_chars={rc!r} len(repeat)={len(repeat)}")
        rep_len_min = min(rep_len_min, len(repeat))
        rep_len_max = max(rep_len_max, len(repeat))
    add("repeat 口径", not rep_errs,
        f"单行 4–10 字，repeat_chars=len(repeat)（实测 {rep_len_min}–{rep_len_max}）"
        if not rep_errs else _summ(rep_errs))

    # --- 字符集 / 空白
    space_errs, cs_errs = [], []
    for e in entries:
        tag = _tag(e)
        chunks: list[str] = []
        if isinstance(e.get("first"), list):
            chunks += [x for x in e["first"] if isinstance(x, str)]
        for key in ("text", "repeat"):
            if isinstance(e.get(key), str):
                chunks.append(e[key])
        blob = "".join(chunks)
        seen_bad: list[str] = []
        for ch in blob:
            if ch.isspace() or ord(ch) < 32 or ord(ch) == 127:
                space_errs.append(f"{tag} 含空白/换行/控制字符 U+{ord(ch):04X}")
                break
        for ch in blob:
            if ch.isspace() or ord(ch) < 32 or ord(ch) == 127:
                continue
            if not (is_cjk(ch) or ch in PUNCT) and ch not in seen_bad:
                seen_bad.append(ch)
        if seen_bad:
            cs_errs.append(f"{tag} 非汉字/非允许标点: " + " ".join(f"{c!r}(U+{ord(c):04X})" for c in seen_bad))
    add("无空白/控制字符", not space_errs,
        "无空格、换行、制表符、控制字符" if not space_errs else _summ(space_errs))
    add("字符集", not cs_errs,
        "仅汉字 + 中文标点（，。、；：？！—…「」『』·）" if not cs_errs else _summ(cs_errs))

    # --- 视角 / 违禁词
    view_errs = []
    for e in entries:
        tag = _tag(e)
        text = e.get("text") if isinstance(e.get("text"), str) else ""
        repeat = e.get("repeat") if isinstance(e.get("repeat"), str) else ""
        if "它" not in text:
            view_errs.append(f"{tag} 首触未用「它」")
        for bad in VIEW_BANNED:
            if bad in text or bad in repeat:
                view_errs.append(f"{tag} 出现「{bad}」")
    add("视角", not view_errs,
        "45 条首触均以「它」指代玩家；全表无「你」「您」" if not view_errs else _summ(view_errs))

    term_errs = []
    for e in entries:
        tag = _tag(e)
        blob = f"{e.get('text', '')}{e.get('repeat', '')}"
        hits = [w for w in GAME_TERMS if w in blob]
        if hits:
            term_errs.append(f"{tag} 违禁词 {hits}")
    add("违禁词", not term_errs,
        f"0 命中（清单 {len(GAME_TERMS)} 词：生命/金币/印记/卡牌/秘卷/遗物/商店/战斗/关卡/触发/点数/等级/经验…）"
        if not term_errs else _summ(term_errs))

    # --- 唯一性
    firsts = [e["text"] for e in entries if isinstance(e.get("text"), str)]
    reps = [e["repeat"] for e in entries if isinstance(e.get("repeat"), str)]
    d_first = _dups(firsts)
    d_rep = _dups(reps)
    add("首触唯一", not d_first,
        f"{len(firsts)} 条首触互不相同" if not d_first else f"重复: {d_first}")
    add("repeat 唯一", not d_rep,
        f"{len(reps)} 条 repeat 互不相同" if not d_rep else f"重复: {d_rep}")
    overlap = sorted(set(firsts) & set(reps))
    add("首触/repeat 不重合", not overlap,
        "首触与 repeat 无同句" if not overlap else f"重合: {overlap}")

    # --- 池撞句（可选）
    if pool is not None:
        p_texts, p_lines = pool_index(pool)
        if not p_texts and not p_lines:
            add("池撞句", False, "stele_pool 结构不可读（缺 entries/text/lines）")
        else:
            hits = []
            for e in entries:
                tag = _tag(e)
                text, repeat, first = e.get("text"), e.get("repeat"), e.get("first")
                if isinstance(text, str) and text in p_texts:
                    hits.append(f"{tag} 首触整句撞池: {text}")
                if isinstance(repeat, str) and repeat in p_texts:
                    hits.append(f"{tag} repeat 撞池整句: {repeat}")
                if isinstance(repeat, str) and repeat in p_lines:
                    hits.append(f"{tag} repeat 撞池单行: {repeat}")
                if isinstance(first, list):
                    for ln in first:
                        if isinstance(ln, str) and ln in p_lines:
                            hits.append(f"{tag} 首触单行撞池: {ln}")
            add("池撞句", not hits,
                f"对照碑池 {len(p_texts)} 条整句 / {len(p_lines)} 行，0 完全重复"
                if not hits else _summ(hits))

    return items


def check_payload(payload: dict, pool: dict | None = None) -> tuple[bool, list[tuple[str, bool, str]]]:
    """validate_payload 的 (ok, items) 形式，便于测试与脚本调用。"""
    items = validate_payload(payload, pool=pool)
    return all(ok for _, ok, _ in items), items


def validate_file(input_path: str | Path, pool_path: str | Path | None = None) -> list[tuple[str, bool, str]]:
    """对入库文件做整链校验：字节编码/BOM/换行 → JSON 解析 → 契约 → 池撞句。"""
    items: list[tuple[str, bool, str]] = []
    path = Path(input_path)
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return [("文件读取", False, f"{_rel(path)}: {exc}")]

    fmt_errs = []
    if raw.startswith(b"\xef\xbb\xbf"):
        fmt_errs.append("含 UTF-8 BOM")
    if b"\r" in raw:
        fmt_errs.append("含 CR（要求 LF 换行）")
    text: str | None = None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        fmt_errs.append(f"非合法 UTF-8: {exc}")
    if text is not None and not text.endswith("\n"):
        fmt_errs.append("文件末尾缺换行")
    items.append(("文件编码/换行", not fmt_errs,
                  "UTF-8 无 BOM · LF · 末尾换行" if not fmt_errs else "；".join(fmt_errs)))
    if text is None:
        return items

    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        items.append(("JSON 解析", False, f"{_rel(path)}: {exc}"))
        return items
    items.append(("JSON 解析", True, f"{_rel(path)}：{len(raw)} 字节 / {len(text.splitlines())} 行"))

    pool = None
    if pool_path is not None:
        try:
            pool = load_json(pool_path)
        except (OSError, ValueError) as exc:
            items.append(("池文件", False, f"无法读取/解析 {_rel(pool_path)}: {exc}"))
        else:
            n_texts, n_lines = pool_index(pool)
            items.append(("池文件", bool(n_texts and n_lines),
                          f"{_rel(pool_path)}：{len(n_texts)} 条整句 / {len(n_lines)} 行"
                          if n_texts and n_lines else f"{_rel(pool_path)}：结构不可读"))

    items.extend(validate_payload(payload, pool=pool))
    return items


# ---------------------------------------------------------------------------
# 输出
# ---------------------------------------------------------------------------

def format_check(items: list[tuple[str, bool, str]]) -> str:
    """逐项 [ok]/[FAIL] + 末尾 CHECK 行。"""
    out = []
    for label, ok, detail in items:
        mark = "ok" if ok else "FAIL"
        out.append(f"[{mark}] {label}" + (f" — {detail}" if detail else ""))
    passed = sum(1 for _, ok, _ in items if ok)
    total = len(items)
    out.append(f"CHECK: {'PASS' if passed == total else 'FAIL'} ({passed}/{total} 项)")
    return "\n".join(out)


def table_text(payload: dict) -> str:
    """45 行 TSV：id / room / verb / chars / repeat_chars / first（行间用 ' / '）/ repeat。"""
    entries = payload.get("entries", []) if isinstance(payload, dict) else []
    out = ["id\troom\tverb\tchars\trepeat_chars\tfirst\trepeat"]
    for e in entries:
        if not isinstance(e, dict):
            continue
        first = e.get("first", [])
        first_s = " / ".join(first) if isinstance(first, list) else str(first)
        verb = str(e.get("verb", ""))
        verb_s = f"{verb}({VERB_MAP[verb]})" if verb in VERB_MAP else verb
        out.append("\t".join([
            str(e.get("id", "")),
            str(e.get("room", "")),
            verb_s,
            str(e.get("chars", "")),
            str(e.get("repeat_chars", "")),
            first_s,
            str(e.get("repeat", "")),
        ]))
    return "\n".join(out)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="verb_texts.py",
        description="B4 空白动词层：校验/查表 tools/verb_texts.json（默认 --check）。",
    )
    ap.add_argument("--check", action="store_true", help="校验契约与内容约束（默认动作）；通过退出 0，失败退出 1")
    ap.add_argument("--table", action="store_true", help="打印 45 行 TSV 文本表")
    ap.add_argument("--json", action="store_true", help="配合 --check：输出 JSON 结果")
    ap.add_argument("--input", default=str(DEFAULT_INPUT), help=f"被校 JSON（默认 {_rel(DEFAULT_INPUT)}）")
    ap.add_argument("--pool", default=str(DEFAULT_POOL), help=f"碑池 JSON，用于池撞句（默认 {_rel(DEFAULT_POOL)}）")
    return ap


def main(argv: list[str] | None = None) -> int:
    ap = _build_parser()
    args = ap.parse_args(argv)
    if args.check and args.table:
        ap.error("--check 与 --table 只能选一个")
    if args.json and not args.check:
        ap.error("--json 只能配合 --check 使用")
    action = "table" if args.table else "check"

    input_path = Path(args.input)
    if action == "table":
        try:
            payload = load_json(input_path)
        except (OSError, ValueError) as exc:
            print(f"ERROR: 无法读取 {_rel(input_path)}: {exc}", file=sys.stderr)
            return 1
        print(table_text(payload))
        return 0

    pool_path = Path(args.pool) if args.pool else None
    items = validate_file(input_path, pool_path)
    ok = all(o for _, o, _ in items)
    if args.json:
        passed = sum(1 for _, o, _ in items if o)
        print(json.dumps({
            "ok": ok,
            "passed": passed,
            "total": len(items),
            "input": _rel(input_path),
            "pool": _rel(pool_path) if pool_path else None,
            "items": [{"label": l, "ok": o, "detail": d} for l, o, d in items],
        }, ensure_ascii=False, indent=2))
    else:
        print("B4 空白动词层 · verb_texts 校验")
        print(f"输入: {_rel(input_path)} | 池: {_rel(pool_path) if pool_path else '（跳过）'}")
        print("-" * 72)
        print(format_check(items))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
