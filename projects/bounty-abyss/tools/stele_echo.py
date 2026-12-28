#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B3 措辞回响 · 实词映射表（生成 / 校验 / 查表；独立脚本，纯标准库）。

契约（tools/stele_echo.json）：
  {"schema": 1, "source": "tools/stele_pool.json", "count": 87,
   "words": {"1": null, ..., "87": "……"}}
  - 键恰为 "1".."87"（顺序即 pid 顺序）；
  - 无字碑（pool 中 white=true，即 1..4）→ null；其余 83 条 → 1 个实词；
  - 实词必须是该条 text 的连续子串、2..4 个汉字、无标点/空白/引号/§/'/\\；
  - 禁用泛词（BAN）与纯数量/量词短语；distinct >= 40。

选词口径（详见 docs/research/2026-12-29-b3-echo-words.md）：
  具体物 > 痕迹/结果 > 短动作（短动宾）> 地点/坐标；避免代词/虚词/否定/泛量/纯数量/纯抽象。
  单字核心物（秤/旗/兽/字/柴/钱/火/泉/雾/门/风…）受 2 字下限约束，扩成最短可上墙组合：
    X的Y     商人的秤 / 伏击的旗 / 木刻的兽 / 碑上的字
    数量+名物 四枚钱 / 一根柴 / 一道缝（不是纯数量，落点是具体名物）
    主谓痕迹  泉浅了 / 雾散 / 直起来
  同家族可复用同词：名字×5、旧钱×4、回头/告示×3、relic 8 族 ×3、半路/岩壁/旧纸/石头/尽头×2。

用法：
  python tools/stele_echo.py --table            # pid / 桶 / 词 / 所在行 / 原文（TSV）
  python tools/stele_echo.py --check            # 校验入库 JSON + 规则 + 与 ECHO_WORDS 一致
  python tools/stele_echo.py --build            # 由 ECHO_WORDS 重建 tools/stele_echo.json
  python tools/stele_echo.py --build --output X --input tools/stele_pool.json

退出码：--check 通过 0 / 失败 1；--build 通过 0 / 失败 1；参数或读写错误 2。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = 1
SOURCE = "tools/stele_pool.json"
OUTPUT = "tools/stele_echo.json"
EXPECTED_COUNT = 87
WHITE_PIDS = (1, 2, 3, 4)
MIN_LEN, MAX_LEN = 2, 4
MIN_DISTINCT = 40
HAN_RE = re.compile(r"^[\u4e00-\u9fff]+$")

# 禁用泛词（与 tests/test_stele_echo.py 的 BAN 完全一致；整词或子串均命中，取最长命中项）：
#   代词/指称、否定/判断/情态/泛副词、泛量/量词短语。
# 注意：「数量+具体名物」不在禁用之列（四枚钱 / 一根柴 / 一道缝），禁的是纯数量/纯量词短语。
BAN = (
    # 代词/指称
    "它", "它们", "自己", "谁", "什么", "这个", "那个", "这些", "那些",
    "这里", "那里", "有人", "无人", "我", "你", "他", "她",
    "我们", "你们", "人们", "别的", "其他", "它人",
    # 否定/判断/情态/泛副词
    "没有", "不见", "不", "没", "只是", "已经", "仍然", "还是", "仍旧",
    "忽然", "终于", "记得", "一样",
    # 泛量/量词短语
    "一声", "一块", "一截", "一会儿", "一下", "一些", "一点", "一阵",
    "一角", "半张", "半截", "许多", "很多", "不少",
)

# 纯数量/量词字符集：一个词若全部由这些字组成，即视为纯数量/量词短语（无具体名物落点）。
NUM_CHARS = set("一二三四五六七八九十百千万亿两半几")
MEASURE_CHARS = set("枚根块只面道条张卷寸步层截角份个双对堆群")

# 禁用字符（汉字的补集由 HAN_RE 拦；这里显式列出以便报错定位）
FORBIDDEN_CHARS = "§'\\ \t\n\r\u3000“”‘’「」『』《》〈〉，。、；：？！…—·（）()[]【】{}<>\""

# 87 条实词映射（权威表；JSON 由 --build 生成）。
ECHO_WORDS: dict[int, str | None] = {
    # ---- white 无字碑（1-4）：不产生回响
    1: None, 2: None, 3: None, 4: None,
    # ---- death_1..3（5-10）：名字 / 第三幕（幕次坐标）
    5: "名字", 6: "名字", 7: "名字", 8: "名字", 9: "名字", 10: "第三幕",
    # ---- abandon_1..3（11-16）：第一幕 / 回头 / 半路
    11: "第一幕", 12: "回头", 13: "回头", 14: "半路", 15: "回头", 16: "半路",
    # ---- boss（17-19）：第三个尽头；18 取门缝意象「一道缝」
    17: "尽头", 18: "一道缝", 19: "尽头",
    # ---- avoid_*（20-31）：去处的名字；21 用「绕开」点回避题
    20: "泉边", 21: "绕开", 22: "桌前", 23: "祭坛", 24: "岩壁", 25: "痕迹",
    26: "碑前", 27: "告示", 28: "老兵", 29: "深渊", 30: "门前", 31: "火边",
    # ---- event_*（32-55）：每事件 2 条，取各自最具体的小物 / 痕迹
    32: "泉浅了", 33: "旧钱",        # blood_spring
    34: "旧箱子", 35: "箱子",        # lost_chest
    36: "钱堆", 37: "主人",          # dice_gamble
    38: "旧纸", 39: "凹槽",          # altar
    40: "岩壁", 41: "钱袋",          # wounded
    42: "雾散", 43: "印记",          # mist_chest
    44: "碑上的字", 45: "底座",      # stone_tablet
    46: "告示", 47: "告示",          # bounty_note
    48: "徽章", 49: "石头",          # veteran_relic
    50: "低语", 51: "四枚钱",        # abyss_echo
    52: "门后", 53: "荆棘门",        # thorn_gate
    54: "多坐", 55: "旧纸",          # campfire
    # ---- relic_*（56-79）：8 族 × 3 形态同词（同一件遗物，三块碑共用一物）
    56: "暗石", 57: "暗石", 58: "暗石",                  # blood_stone
    59: "吸钱", 60: "吸钱", 61: "吸钱",                  # gold_magnet
    62: "旧铃铛", 63: "旧铃铛", 64: "旧铃铛",            # echo_bell
    65: "残旗", 66: "残旗", 67: "残旗",                  # war_banner
    68: "巨石", 69: "巨石", 70: "巨石",                  # giant_heart
    71: "印章", 72: "印章", 73: "印章",                  # merchant_seal
    74: "旧钱", 75: "旧钱", 76: "旧钱",                  # lucky_coin
    77: "木刻的兽", 78: "木刻的兽", 79: "木刻的兽",      # hunter_totem
    # ---- shop / elite / rest / fight（80-87）
    80: "商人的秤", 81: "柜台",
    82: "伏击的旗", 83: "直起来",
    84: "一根柴", 85: "石头",
    86: "岔路", 87: "铁锈",
}


# ---------------------------------------------------------------------------
# 小工具
# ---------------------------------------------------------------------------
def load_json(path: Path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def entry_map(pool) -> dict[int, dict]:
    """pool.entries → {id: entry}；结构异常时抛 ValueError。"""
    entries = pool.get("entries") if isinstance(pool, dict) else None
    if not isinstance(entries, list):
        raise ValueError("pool.entries 缺失或不是数组")
    by_id: dict[int, dict] = {}
    for e in entries:
        if not isinstance(e, dict):
            raise ValueError(f"pool 条目不是对象: {e!r}")
        pid = e.get("id")
        if not isinstance(pid, int) or isinstance(pid, bool):
            raise ValueError(f"pool 条目 id 非法: {pid!r}")
        if pid in by_id:
            raise ValueError(f"pool 条目 id 重复: {pid}")
        by_id[pid] = e
    return by_id


def is_white(entry: dict) -> bool:
    return bool(entry.get("white")) or entry.get("bucket") == "white"


def is_pure_quantity(word: str) -> bool:
    """整词只由数字/量词字符组成 → 纯数量/量词短语（无具体名物落点）。"""
    return bool(word) and all(ch in NUM_CHARS or ch in MEASURE_CHARS for ch in word)


def banned_hit(word: str) -> str | None:
    """返回命中的 BAN 项：整词或子串均命中，取最长命中项；未命中返回 None。"""
    hits = [b for b in BAN if b in word]
    return max(hits, key=len) if hits else None


def word_errors(word, entry: dict) -> list[str]:
    """单个实词的独立规则校验（不查表一致性），返回违规说明列表。"""
    errs: list[str] = []
    if not isinstance(word, str):
        return [f"非字符串: {word!r}"]
    if not (MIN_LEN <= len(word) <= MAX_LEN):
        errs.append(f"长度 {len(word)}，应 {MIN_LEN}..{MAX_LEN}")
    if not HAN_RE.match(word):
        errs.append("含非汉字字符")
    for ch in FORBIDDEN_CHARS:
        if ch in word:
            errs.append(f"含禁用字符 {ch!r}")
            break
    hit = banned_hit(word)
    if hit is not None:
        errs.append(f"命中泛词 BAN {hit!r}")
    if is_pure_quantity(word):
        errs.append("纯数量/量词短语")
    text = entry.get("text")
    if not isinstance(text, str) or word not in text:
        errs.append("不是 text 的连续子串")
    lines = entry.get("lines")
    if not isinstance(lines, list) or not any(isinstance(ln, str) and word in ln for ln in lines):
        errs.append("未落在任一 lines 行内")
    return errs


def word_lines(word: str, entry: dict) -> list[int]:
    """词在 lines 中出现的行号（1-based）。"""
    lines = entry.get("lines") or []
    return [i + 1 for i, ln in enumerate(lines) if isinstance(ln, str) and word in ln]


def build_payload(pool: dict, table: dict[int, str | None] | None = None) -> dict:
    table = ECHO_WORDS if table is None else table
    words = {str(pid): table.get(pid) for pid in range(1, EXPECTED_COUNT + 1)}
    return {"schema": SCHEMA, "source": SOURCE, "count": EXPECTED_COUNT, "words": words}


# ---------------------------------------------------------------------------
# 校验
# ---------------------------------------------------------------------------
def check_payload(pool: dict, payload, table: dict[int, str | None] | None = None):
    """校验映射 JSON；返回 [(label, ok, detail), ...]。全部 ok 即合法。"""
    table = ECHO_WORDS if table is None else table
    out: list[tuple[str, bool, str]] = []

    def add(label: str, ok: bool, detail: str = "") -> None:
        out.append((label, bool(ok), detail))

    if not isinstance(payload, dict):
        add("映射为 JSON 对象", False, f"实际类型 {type(payload).__name__}")
        return out
    add("映射为 JSON 对象", True)

    want_keys = {"schema", "source", "count", "words"}
    extra = sorted(set(payload) - want_keys)
    missing = sorted(want_keys - set(payload))
    add("顶层键恰为 schema / source / count / words", not extra and not missing,
        f"多出 {extra}，缺少 {missing}" if (extra or missing) else "")

    schema = payload.get("schema")
    add(f"schema == {SCHEMA}", schema == SCHEMA and not isinstance(schema, bool), f"实际 {schema!r}")
    add(f"source == {SOURCE}", payload.get("source") == SOURCE, f"实际 {payload.get('source')!r}")

    # ---- 池自身（映射的对照物）
    by_id: dict[int, dict] = {}
    pool_errs: list[str] = []
    entries = pool.get("entries") if isinstance(pool, dict) else None
    if not isinstance(entries, list):
        pool_errs.append("entries 缺失或不是数组")
    else:
        for e in entries:
            if not isinstance(e, dict):
                pool_errs.append(f"条目非对象: {e!r}")
                continue
            pid = e.get("id")
            if not isinstance(pid, int) or isinstance(pid, bool):
                pool_errs.append(f"id 非法: {pid!r}")
                continue
            if pid in by_id:
                pool_errs.append(f"id 重复: {pid}")
            by_id[pid] = e
        if sorted(by_id) != list(range(1, EXPECTED_COUNT + 1)) or len(entries) != EXPECTED_COUNT:
            pool_errs.append(f"id 应恰为 1..{EXPECTED_COUNT}，实际 {len(entries)} 条")
        if pool.get("count") != EXPECTED_COUNT:
            pool_errs.append(f"pool.count={pool.get('count')!r} != {EXPECTED_COUNT}")
        for pid, e in sorted(by_id.items()):
            text, lines = e.get("text"), e.get("lines")
            if not isinstance(text, str) or not text:
                pool_errs.append(f"pid {pid}: text 为空")
            elif not isinstance(lines, list) or not lines or "".join(str(x) for x in lines) != text:
                pool_errs.append(f"pid {pid}: lines 拼接 != text")
        whites = {pid for pid, e in by_id.items() if is_white(e)}
        if whites != set(WHITE_PIDS):
            pool_errs.append(f"white pids 应为 {list(WHITE_PIDS)}，实际 {sorted(whites)}")
    add(f"池：{EXPECTED_COUNT} 条 / id 1..{EXPECTED_COUNT} / white={list(WHITE_PIDS)} / lines 拼接一致",
        not pool_errs, "；".join(pool_errs[:6]))
    if pool_errs:
        return out

    # ---- words 结构与键
    words = payload.get("words")
    if not isinstance(words, dict):
        add("words 为对象", False, f"实际类型 {type(words).__name__}")
        return out
    add("words 为对象", True)

    add(f"count == {EXPECTED_COUNT} == len(pool.entries)",
        payload.get("count") == EXPECTED_COUNT and len(by_id) == EXPECTED_COUNT,
        f"count={payload.get('count')!r} / entries={len(by_id)}")

    expected_keys = [str(pid) for pid in range(1, EXPECTED_COUNT + 1)]
    keys = list(words.keys())
    key_detail = ""
    if keys != expected_keys:
        miss = [k for k in expected_keys if k not in words]
        extra_k = [k for k in keys if k not in set(expected_keys)]
        order_ok = [k for k in keys if k in set(expected_keys)] == [k for k in expected_keys if k in set(keys)]
        key_detail = f"缺失 {miss[:5]}，多余 {extra_k[:5]}，顺序一致={order_ok}"
    add(f'words 键恰为 "1".."{EXPECTED_COUNT}"（按 pid 顺序）', keys == expected_keys, key_detail)

    white_pids = {pid for pid, e in by_id.items() if is_white(e)}
    nonwhite = [pid for pid in sorted(by_id) if pid not in white_pids]
    type_errs: list[str] = []
    null_pids = {int(k) for k, v in words.items() if v is None and str(k).isdigit()}
    if null_pids != white_pids:
        type_errs.append(f"null 的 pid 应恰为 {sorted(white_pids)}，实际 {sorted(null_pids)}")
    for pid in sorted(by_id):
        key = str(pid)
        if key not in words:
            type_errs.append(f"pid {pid}: 缺键")
            continue
        v = words[key]
        if pid in white_pids:
            if v is not None:
                type_errs.append(f"pid {pid}: white 应为 null，实际 {v!r}")
        elif not isinstance(v, str):
            type_errs.append(f"pid {pid}: 非 white 应为字符串，实际 {v!r}")
    add("white → null；非 white → 字符串（每非 white 条目恰好 1 词）", not type_errs, "；".join(type_errs[:8]))

    # ---- 实词逐条规则
    rule_errs: list[str] = []
    for pid in nonwhite:
        w = words.get(str(pid))
        if not isinstance(w, str):
            continue  # 类型问题已报
        for msg in word_errors(w, by_id[pid]):
            rule_errs.append(f"pid {pid} {w!r}: {msg}")
    add("实词：2..4 汉字 / 无标点空白引号§'\\ / 非泛词 / 非纯数量 / text 连续子串 / 落在某行",
        not rule_errs, "；".join(rule_errs[:8]))

    # ---- distinct
    values = [words[str(pid)] for pid in nonwhite if isinstance(words.get(str(pid)), str)]
    distinct = sorted(set(values))
    add(f"distinct >= {MIN_DISTINCT}", len(distinct) >= MIN_DISTINCT,
        f"distinct={len(distinct)} / 非 white {len(values)} 条" + (f"，仅 {len(distinct)} 个不同词" if len(distinct) < MIN_DISTINCT else ""))

    # ---- 与 ECHO_WORDS 一致
    table_errs: list[str] = []
    if len(table) != EXPECTED_COUNT:
        table_errs.append(f"ECHO_WORDS 应 {EXPECTED_COUNT} 键，实际 {len(table)}")
    for pid in range(1, EXPECTED_COUNT + 1):
        want = table.get(pid)
        got = words.get(str(pid), "<缺键>")
        if want != got:
            table_errs.append(f"pid {pid}: 表 {want!r} ≠ 文件 {got!r}")
    add("词表与 ECHO_WORDS 一致（--build 可重建）", not table_errs,
        ("；".join(table_errs[:8]) + "（请重跑 --build）") if table_errs else "")

    return out


# ---------------------------------------------------------------------------
# 动作
# ---------------------------------------------------------------------------
def table_text(pool: dict, table: dict[int, str | None] | None = None) -> str:
    table = ECHO_WORDS if table is None else table
    by_id = entry_map(pool)
    rows = ["pid\tbucket\tword\tline\ttext"]
    for pid in range(1, EXPECTED_COUNT + 1):
        e = by_id.get(pid, {})
        w = table.get(pid)
        text = str(e.get("text", "")).replace("\n", "／")
        if w is None:
            rows.append(f"{pid}\t{e.get('bucket', '')}\tnull\t—\t{text}")
        else:
            lines = ",".join(str(n) for n in word_lines(w, e)) or "?"
            rows.append(f"{pid}\t{e.get('bucket', '')}\t{w}\t{lines}\t{text}")
    return "\n".join(rows)


def _rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def do_build(pool: dict, out_path: Path) -> int:
    payload = build_payload(pool)
    checks = check_payload(pool, payload)
    errs = [(label, detail) for label, ok, detail in checks if not ok]
    if errs:
        print("BUILD: FAIL")
        for label, detail in errs:
            print(f"  [FAIL] {label}" + (f"：{detail}" if detail else ""))
        return 1
    out_path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    out_path.write_text(text, encoding="utf-8", newline="\n")
    values = [v for v in payload["words"].values() if isinstance(v, str)]
    print(f"BUILD: OK ({EXPECTED_COUNT} 条：{EXPECTED_COUNT - len(values)} null / {len(values)} str / distinct {len(set(values))}) -> {_rel(out_path)}")
    return 0


def do_check(pool: dict, in_path: Path, out_path: Path) -> int:
    print(f"映射: {_rel(out_path)} | 池: {_rel(in_path)}")
    if not out_path.exists():
        print(f"  [FAIL] 映射文件不存在: {out_path}")
        print("CHECK: FAIL (0/1 项)")
        return 1
    try:
        payload = load_json(out_path)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"  [FAIL] 映射 JSON 不可读: {exc}")
        print("CHECK: FAIL (0/1 项)")
        return 1
    checks = check_payload(pool, payload)
    bad = 0
    for label, ok, detail in checks:
        if ok:
            print(f"  [ok] {label}" + (f"（{detail}）" if detail else ""))
        else:
            bad += 1
            print(f"  [FAIL] {label}" + (f"：{detail}" if detail else ""))
    if bad:
        print(f"CHECK: FAIL ({len(checks) - bad}/{len(checks)} 项)")
        return 1
    print(f"CHECK: PASS ({len(checks)}/{len(checks)} 项)")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="B3 措辞回响 · 实词映射表（生成 / 校验 / 查表）")
    ap.add_argument("--build", action="store_true", help="由 ECHO_WORDS 重建映射 JSON")
    ap.add_argument("--check", action="store_true", help="校验映射 JSON（默认动作）")
    ap.add_argument("--table", action="store_true", help="打印 87 条映射表（TSV；text 中 ／ 表示换行）")
    ap.add_argument("--input", default=None, help=f"碑池路径（默认 {SOURCE}）")
    ap.add_argument("--output", default=None, help=f"映射输出/校验路径（默认 {OUTPUT}）")
    args = ap.parse_args(argv)
    if sum(bool(x) for x in (args.build, args.check, args.table)) > 1:
        print("ERROR: --build / --check / --table 只能三选一", file=sys.stderr)
        return 2

    in_path = Path(args.input) if args.input else ROOT / SOURCE
    out_path = Path(args.output) if args.output else ROOT / OUTPUT
    try:
        pool = load_json(in_path)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: 无法读取碑池 {in_path}: {exc}", file=sys.stderr)
        return 2

    if args.build:
        return do_build(pool, out_path)
    if args.table:
        print(table_text(pool))
        return 0
    return do_check(pool, in_path, out_path)


if __name__ == "__main__":
    sys.exit(main())
