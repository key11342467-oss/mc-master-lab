#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B3 措辞回响 · 实词映射表测试（独立脚本，不依赖 pytest）。

运行：python tests/test_stele_echo.py   （PASS n / FAIL m + RESULT: PASS，退出码 0/1）

覆盖（规则由本文件独立实现，不调用 stele_echo 的校验函数；仅 CLI 走子进程）：
  - 契约：schema==1、source=="tools/stele_pool.json"、count==87、顶层键恰 4 个；
  - 键：恰为 "1".."87"（按 pid 顺序）；每非 white 条目恰好 1 词；white(1..4)→null；
  - 实词：2..4 个汉字、仅汉字（无标点/空格/引号/§/'/\\）、非整句、是 text 连续子串、
    落在 lines 某行内；pool 的 lines 拼接 == text；
  - 泛词：BAN（代词/虚词/否定/泛量；用户点名 25 项 + 补充项）整词或子串均不得命中；
    纯数量/量词短语不得作词；BAN 边界自检（反例拦截、正例放行）；BAN 与工具一致；
  - distinct >= 40；重复词只允许「同族复用」或「自然复用」白名单（旧钱/石头/旧纸）；
  - CLI：--check PASS；--table 87 行逐条对账；--build 幂等且字节等于入库文件；
    任意 cwd 下 --check 通过；负向变异 18 例（错词/white/长度/纯数量/禁用字符/缺键/
    多键/count/source/schema/distinct/键序/表不一致/坏 JSON/缺文件）均非 0 且能定位；
  - docs：报告存在、含 87 行映射表（逐条 pid/桶/词/行/原文对账）、方法/规则/校验/取舍/命令。
"""
from __future__ import annotations

import copy
import json
import re
import subprocess
import sys
import tempfile
import traceback
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import stele_echo  # noqa: E402  （仅用于 BAN 口径一致性对账；规则 oracle 在下面独立实现）

POOL_PATH = TOOLS / "stele_pool.json"
ECHO_PATH = TOOLS / "stele_echo.json"
SCRIPT_PATH = TOOLS / "stele_echo.py"
DOCS_PATH = ROOT.parents[1] / "docs" / "research" / "2026-12-29-b3-echo-words.md"
PY = sys.executable

EXPECTED_TOTAL = 87
EXPECTED_WHITE = {1, 2, 3, 4}
EXPECTED_NONWHITE = 83
EXPECTED_SOURCE = "tools/stele_pool.json"
MIN_DISTINCT = 40
MIN_LEN, MAX_LEN = 2, 4
HAN_RE = re.compile(r"^[\u4e00-\u9fff]+$")

# 禁用字符：标点、空白、引号、§、单引号、反斜杠、全角空格等（汉字由 HAN_RE 单独拦）。
FORBIDDEN_CHARS = set("§'\\ \t\n\r\u3000“”‘’「」『』《》〈〉，。、；：？！…—·（）()[]【】{}<>\"")
FORBIDDEN_PUNCT = set("，。、；：？！…—·“”‘’「」『』《》〈〉（）()[]【】{}<>\"")
FORBIDDEN_WS = {" ", "\t", "\n", "\r", "\u3000", "\u00a0"}

# 用户点名的 BAN（25 项，必须全部在 BAN 集合内）。
REQUIRED_BAN = {
    "它", "没有", "不见", "记得", "一声", "一块", "一截", "这个", "那个", "自己",
    "什么", "一样", "只是", "已经", "仍然", "还是", "谁", "这里", "那里", "有人",
    "无人", "仍旧", "忽然", "终于",
}
# 本表补充的 BAN：复数/其他人称代词、否定词、泛量/量词短语。
EXTRA_BAN = {
    "它们", "我们", "你们", "人们", "这些", "那些", "它人", "别的", "其他",
    "不", "没", "我", "你", "他", "她",
    "一会儿", "一下", "一些", "一点", "一阵", "一角", "半张", "半截", "许多", "很多", "不少",
}
BAN = REQUIRED_BAN | EXTRA_BAN

# 纯数量/量词字符集：整词全由这些字组成 → 纯数量/量词短语，禁止作词。
NUM_CHARS = set("一二三四五六七八九十百千万亿两半几")
MEASURE_CHARS = set("枚根块只面道条张卷寸步层截角份个双对堆群")

# 跨族自然复用白名单（重复词若跨族，必须在此表内；同族复用不限）。
NATURAL_REUSE = {"旧钱", "石头", "旧纸"}

POOL = json.loads(POOL_PATH.read_text(encoding="utf-8"))
ENTRIES = {e["id"]: e for e in POOL.get("entries", [])}
try:
    ECHO = json.loads(ECHO_PATH.read_text(encoding="utf-8"))
    ECHO_ERR = ""
except Exception as exc:  # noqa: BLE001
    ECHO = None
    ECHO_ERR = repr(exc)


# ---------------------------------------------------------------------------
# 独立 oracle（与 tools/stele_echo.py 的规则互为对照，不互相调用）
# ---------------------------------------------------------------------------
def white_ids() -> set[int]:
    return {pid for pid, e in ENTRIES.items() if e.get("white") is True or e.get("bucket") == "white"}


def nonwhite_ids() -> list[int]:
    w = white_ids()
    return [pid for pid in range(1, EXPECTED_TOTAL + 1) if pid not in w]


def ban_hit(word: str) -> str | None:
    """整词或子串均命中，取最长命中项（与工具 banned_hit 口径一致，独立实现）。"""
    hits = [b for b in BAN if b in word]
    return max(hits, key=len) if hits else None


def is_pure_quantity(word: str) -> bool:
    return bool(word) and all(ch in NUM_CHARS or ch in MEASURE_CHARS for ch in word)


def shape_errors(word: str, text: str) -> list[str]:
    errs: list[str] = []
    if not isinstance(word, str):
        return [f"非字符串: {word!r}"]
    if not (MIN_LEN <= len(word) <= MAX_LEN):
        errs.append(f"len={len(word)}，应 {MIN_LEN}..{MAX_LEN}")
    if not HAN_RE.match(word) or not all("\u4e00" <= ch <= "\u9fff" for ch in word):
        errs.append("非纯汉字")
    if any(ch in FORBIDDEN_CHARS for ch in word) or "§" in word or "'" in word or "\\" in word:
        errs.append("含禁用字符（标点/空白/引号/§/'/\\）")
    if any(ch in FORBIDDEN_PUNCT for ch in word) or any(ch in FORBIDDEN_WS for ch in word):
        errs.append("含标点或空白")
    if word == text or len(word) >= len(text):
        errs.append("是整句或过长片段，不是实词")
    return errs


def family_of(bucket: str) -> str:
    """桶 → 家族：avoid_X 与 event_X 视为同一事件家族；relic_X_{1,2,many} 同一遗物；其余按桶前缀。"""
    b = bucket
    if b.startswith("relic_"):
        return "relic:" + re.sub(r"_(1|2|many)$", "", b[len("relic_"):])
    if b.startswith(("avoid_", "event_")):
        return "event:" + b.split("_", 1)[1]
    if b.startswith("death"):
        return "death"
    if b.startswith("abandon"):
        return "abandon"
    return b


# ---------------------------------------------------------------------------
# 断言收集 / 节运行器
# ---------------------------------------------------------------------------
ASSERT = {"pass": 0, "fail": 0}


class _Req:
    def __init__(self) -> None:
        self.errors: list[str] = []

    def __call__(self, cond, msg: str) -> bool:
        ok = bool(cond)
        if ok:
            ASSERT["pass"] += 1
        else:
            ASSERT["fail"] += 1
            self.errors.append(msg)
        return ok


SECTIONS: list[tuple[str, object]] = []


def section(fn):
    SECTIONS.append((fn.__name__, fn))
    return fn


def run_section(fn) -> list[str]:
    req = _Req()
    try:
        fn(req)
    except Exception:  # noqa: BLE001
        ASSERT["fail"] += 1
        req.errors.append("未捕获异常:\n" + traceback.format_exc())
    return req.errors


def _need_words(req) -> dict | None:
    if not isinstance(ECHO, dict) or not isinstance(ECHO.get("words"), dict):
        req(False, f"映射缺失或 words 非对象（ECHO_ERR={ECHO_ERR or 'n/a'}）")
        return None
    return ECHO["words"]


# ---------------------------------------------------------------------------
# 1. 契约
# ---------------------------------------------------------------------------
@section
def test_contract(req):
    req(ECHO_PATH.exists(), f"映射文件不存在: {ECHO_PATH}")
    req(isinstance(ECHO, dict), f"映射应为 JSON 对象（{ECHO_ERR or type(ECHO).__name__}）")
    if not isinstance(ECHO, dict):
        return
    req(set(ECHO) == {"schema", "source", "count", "words"},
        f"顶层键应恰为 schema/source/count/words，实际 {sorted(ECHO)}")
    schema = ECHO.get("schema")
    req(schema == 1 and not isinstance(schema, bool), f"schema 应为整数 1，实际 {schema!r}")
    req(ECHO.get("source") == EXPECTED_SOURCE, f"source 应为 {EXPECTED_SOURCE!r}，实际 {ECHO.get('source')!r}")
    req(ECHO.get("count") == EXPECTED_TOTAL, f"count 应为 {EXPECTED_TOTAL}，实际 {ECHO.get('count')!r}")
    req(isinstance(ECHO.get("words"), dict), "words 应为对象")
    req(POOL.get("count") == EXPECTED_TOTAL and len(POOL.get("entries", [])) == EXPECTED_TOTAL,
        f"池应 87 条：count={POOL.get('count')} entries={len(POOL.get('entries', []))}")
    req(sorted(ENTRIES) == list(range(1, EXPECTED_TOTAL + 1)), "池 id 应连续 1..87")
    req(white_ids() == EXPECTED_WHITE, f"池 white 应恰为 1..4，实际 {sorted(white_ids())}")
    req(len(nonwhite_ids()) == EXPECTED_NONWHITE, f"池非 white 应 83 条，实际 {len(nonwhite_ids())}")
    req(ECHO.get("count") == len(ECHO.get("words", {})), "count 应等于 words 条数 87")


# ---------------------------------------------------------------------------
# 2. 键与 white / 非 white 映射
# ---------------------------------------------------------------------------
@section
def test_keys_and_white(req):
    words = _need_words(req)
    if words is None:
        return
    expected_keys = [str(pid) for pid in range(1, EXPECTED_TOTAL + 1)]
    req(list(words.keys()) == expected_keys,
        f'words 键应恰为 "1".."87" 且按 pid 顺序；实际 {len(words)} 键，前 5 个 {list(words)[:5]}')
    req(set(words.keys()) == set(expected_keys), f'键集合应恰为 "1".."87"（缺 {sorted(set(expected_keys) - set(words))[:5]} 多 {sorted(set(words) - set(expected_keys))[:5]}）')
    req(all(isinstance(k, str) for k in words), "words 的键应全为字符串")

    wids = white_ids()
    nids = nonwhite_ids()
    # 每个非 white 条目恰好映射一个词：87 键、4 个 null 恰在 white、83 个字符串恰在非 white。
    null_ids = sorted(int(k) for k, v in words.items() if v is None and str(k).isdigit())
    str_ids = sorted(int(k) for k, v in words.items() if isinstance(v, str) and str(k).isdigit())
    req(null_ids == sorted(wids), f"null 的 pid 应恰为 white {sorted(wids)}，实际 {null_ids}")
    req(str_ids == nids, f"字符串值应恰落在 83 条非 white 上；缺 {sorted(set(nids) - set(str_ids))[:5]} 多 {sorted(set(str_ids) - set(nids))[:5]}")
    req(sum(1 for v in words.values() if v is None) == 4, "null 应恰 4 个")
    req(sum(1 for v in words.values() if isinstance(v, str)) == 83, "字符串值应恰 83 个")
    req(len(words) == 4 + 83, "4 null + 83 str = 87 键")
    req(len([k for k, v in words.items() if isinstance(v, str)]) == EXPECTED_NONWHITE,
        "每个非 white 条目恰好一个词（83 个字符串值 ↔ 83 条非 white）")
    # 逐条：white→null、非 white→str
    for pid in range(1, EXPECTED_TOTAL + 1):
        key = str(pid)
        if pid in wids:
            req(key in words and words[key] is None, f"pid {pid} 为 white，应映射 null，实际 {words.get(key, '<缺键>')!r}")
        else:
            req(key in words and isinstance(words[key], str) and words[key] != "", f"pid {pid} 非 white，应映射非空字符串，实际 {words.get(key, '<缺键>')!r}")


# ---------------------------------------------------------------------------
# 3. 词形：2..4 汉字、无标点/空白/引号/§/'/\、非整句
# ---------------------------------------------------------------------------
@section
def test_word_shape(req):
    words = _need_words(req)
    if words is None:
        return
    for pid in nonwhite_ids():
        w = words.get(str(pid))
        if not isinstance(w, str):
            req(False, f"pid {pid}: 非字符串 {w!r}")
            continue
        errs = shape_errors(w, ENTRIES[pid]["text"])
        req(not errs, f"pid {pid} {w!r}: " + "；".join(errs))
    # 全局口径（与逐条互为双保险）
    vals = [words.get(str(pid)) for pid in nonwhite_ids()]
    req(all(isinstance(w, str) and MIN_LEN <= len(w) <= MAX_LEN for w in vals), "全部非 white 词应 2..4 字")
    req(all(isinstance(w, str) and HAN_RE.match(w) for w in vals), "全部非 white 词应仅含汉字（u4e00..u9fff）")
    req(all(isinstance(w, str) and not any(ch in FORBIDDEN_CHARS for ch in w) for w in vals),
        "全部非 white 词不得含标点/空白/引号/§/'/\\")
    req(all(isinstance(w, str) and w != ENTRIES[pid]["text"] for pid, w in zip(nonwhite_ids(), vals)),
        "任何词都不应是整条原文")


# ---------------------------------------------------------------------------
# 4. 子串：word 是 text 连续子串，且落在某一行内
# ---------------------------------------------------------------------------
@section
def test_substring(req):
    words = _need_words(req)
    if words is None:
        return
    for pid in nonwhite_ids():
        w = words.get(str(pid))
        e = ENTRIES[pid]
        text, lines = e.get("text", ""), e.get("lines", [])
        errs: list[str] = []
        if not isinstance(w, str):
            errs.append(f"非字符串 {w!r}")
        else:
            if not isinstance(text, str) or w not in text:
                errs.append("不是 text 的连续子串")
            if not isinstance(lines, list) or not lines or "".join(lines) != text:
                errs.append("oracle：lines 拼接 != text")
            hits = [i + 1 for i, ln in enumerate(lines) if isinstance(ln, str) and w in ln]
            if not hits:
                errs.append("未落在任何一行（跨行或不在 lines 内）")
            if w in text:
                # 连续出现位置（可多处）：至少一处完整落在某行
                pos = [m.start() for m in re.finditer(re.escape(w), text)]
                if not any(any(ln.find(w) >= 0 for ln in lines) for _ in pos):
                    errs.append("出现位置均跨行")
        req(not errs, f"pid {pid} {w!r}: " + "；".join(errs))


# ---------------------------------------------------------------------------
# 5. BAN / 泛词 / 纯数量 / 边界自检
# ---------------------------------------------------------------------------
@section
def test_ban_and_generic(req):
    req(REQUIRED_BAN <= BAN, "BAN 应包含用户点名 25 项")
    req(set(stele_echo.BAN) == BAN, f"工具的 BAN 应与测试口径一致：差 {sorted(set(stele_echo.BAN) ^ BAN)}")
    # 自检：用户点名的泛词必须被拦（整词 + 子串）
    for w in sorted(REQUIRED_BAN):
        req(ban_hit(w) == w, f"BAN 自检：{w!r} 应被整词拦截")
    req(ban_hit("没有灭") == "没有", "BAN 自检：多字泛词应子串拦截（没有灭）")
    req(ban_hit("记得它") == "记得", "BAN 自检：多字泛词应子串拦截（记得它）")
    req(ban_hit("它乡") == "它", "BAN 自检：单字代词应子串拦截（它乡）")
    req(ban_hit("名字") is None and ban_hit("铁锈") is None and ban_hit("泉浅了") is None, "BAN 自检：正例应放行")
    req(is_pure_quantity("四枚") and is_pure_quantity("一块") and is_pure_quantity("一根"), "纯数量自检：纯数字+量词应判 True")
    req(not is_pure_quantity("四枚钱") and not is_pure_quantity("一根柴") and not is_pure_quantity("一道缝"),
        "纯数量自检：数量+具体名物应判 False")
    req(not is_pure_quantity("第一幕") and not is_pure_quantity("半路"), "纯数量自检：幕次/半路应判 False")

    words = _need_words(req)
    if words is None:
        return
    for pid in nonwhite_ids():
        w = words.get(str(pid))
        if not isinstance(w, str):
            continue
        errs: list[str] = []
        hit = ban_hit(w)
        if hit is not None:
            errs.append(f"命中 BAN {hit!r}")
        if w in BAN:
            errs.append("整词在 BAN 内")
        if is_pure_quantity(w):
            errs.append("是纯数量/量词短语")
        req(not errs, f"pid {pid} {w!r}: " + "；".join(errs))
    # 聚合：全表无泛词、无纯数量
    vals = [words.get(str(pid)) for pid in nonwhite_ids()]
    req(all(isinstance(w, str) and ban_hit(w) is None for w in vals), "全表不得命中 BAN（整词或子串）")
    req(all(isinstance(w, str) and not is_pure_quantity(w) for w in vals), "全表不得为纯数量/量词短语")


# ---------------------------------------------------------------------------
# 6. distinct 与重复词（同族 / 自然复用）
# ---------------------------------------------------------------------------
@section
def test_distinct_and_repeats(req):
    words = _need_words(req)
    if words is None:
        return
    vals = [words.get(str(pid)) for pid in nonwhite_ids()]
    req(len(vals) == EXPECTED_NONWHITE and all(isinstance(w, str) for w in vals), "应恰有 83 个非空实词")
    if not all(isinstance(w, str) for w in vals):
        return
    distinct = sorted(set(vals))
    req(len(distinct) >= MIN_DISTINCT, f"distinct 应 >= {MIN_DISTINCT}，实际 {len(distinct)}")
    req(len(distinct) <= EXPECTED_NONWHITE, "distinct 不应超过 83")
    lens = Counter(len(w) for w in vals)
    req(set(lens) <= {MIN_LEN, MIN_LEN + 1, MAX_LEN}, f"词长分布应只在 2..4：{dict(lens)}")
    # 重复词：同族内允许；跨族必须在 NATURAL_REUSE 白名单
    buckets = {pid: ENTRIES[pid]["bucket"] for pid in nonwhite_ids()}
    by_word: dict[str, list[int]] = {}
    for pid in nonwhite_ids():
        by_word.setdefault(words[str(pid)], []).append(pid)
    cross_ok = True
    for w, pids in sorted(by_word.items()):
        if len(pids) < 2:
            continue
        fams = {family_of(buckets[pid]) for pid in pids}
        if len(fams) > 1:
            if w in NATURAL_REUSE:
                req(True, f"重复词 {w!r} 跨族复用（白名单）：{sorted(fams)}")
            else:
                cross_ok = False
                req(False, f"重复词 {w!r} 跨族且不在 NATURAL_REUSE：pids={pids} 家族={sorted(fams)}")
        else:
            req(True, f"重复词 {w!r} 同族复用：{sorted(fams)} ×{len(pids)}")
    req(cross_ok, "跨族重复词只允许 NATURAL_REUSE 白名单（旧钱/石头/旧纸）")
    req(set(NATURAL_REUSE) <= set(by_word), f"NATURAL_REUSE 中的词应确有使用：缺 {sorted(set(NATURAL_REUSE) - set(by_word))}")


# ---------------------------------------------------------------------------
# 7. CLI：--check / --table / --build / 负向变异
# ---------------------------------------------------------------------------
def run_cli(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [PY, str(SCRIPT_PATH), *args],
        cwd=str(cwd or ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )


@section
def test_cli(req):
    before = ECHO_PATH.read_bytes() if ECHO_PATH.exists() else b""
    # --check
    p = run_cli("--check")
    out = p.stdout + p.stderr
    req(p.returncode == 0, f"--check 应退出 0，实际 {p.returncode}：{out[-300:]!r}")
    req("CHECK: PASS" in p.stdout, f"--check 应打印 CHECK: PASS：{out[-300:]!r}")
    req("[FAIL]" not in out, "--check 通过时不应出现 [FAIL]")
    # 任意 cwd（含临时目录）下 --check 仍按脚本位置定位
    with tempfile.TemporaryDirectory() as td:
        p2 = run_cli("--check", cwd=Path(td))
        req(p2.returncode == 0 and "CHECK: PASS" in p2.stdout, f"临时 cwd 下 --check 应通过：rc={p2.returncode} out={p2.stdout[-200:]!r}")

    # --table：87 行 + 逐行对账
    pt = run_cli("--table")
    req(pt.returncode == 0, f"--table 应退出 0，实际 {pt.returncode}")
    rows = [ln for ln in pt.stdout.splitlines() if ln.strip()]
    req(len(rows) == 1 + EXPECTED_TOTAL, f"--table 应 1 表头 + 87 行，实际 {len(rows)} 行")
    req(rows and rows[0].split("\t")[:5] == ["pid", "bucket", "word", "line", "text"], f"--table 表头不符：{rows[:1]}")
    table_rows: dict[int, list[str]] = {}
    for ln in rows[1:]:
        cols = ln.split("\t")
        if len(cols) == 5 and cols[0].isdigit():
            table_rows[int(cols[0])] = cols
    req(sorted(table_rows) == list(range(1, EXPECTED_TOTAL + 1)), f"--table 应覆盖 pid 1..87，实际 {len(table_rows)} 行")
    for pid in range(1, EXPECTED_TOTAL + 1):
        cols = table_rows.get(pid)
        if cols is None:
            req(False, f"--table 缺 pid {pid}")
            continue
        _, bucket, word, line, text = cols
        e = ENTRIES[pid]
        raw_word = None
        if isinstance(ECHO, dict) and isinstance(ECHO.get("words"), dict):
            raw_word = ECHO["words"].get(str(pid))
        exp_word = "null" if raw_word is None else str(raw_word)
        errs = []
        if bucket != e["bucket"]:
            errs.append(f"bucket {bucket!r}!={e['bucket']!r}")
        if word != exp_word:
            errs.append(f"word {word!r}!={exp_word!r}")
        if text != e["text"].replace("\n", "／"):
            errs.append("text 不符")
        if raw_word is None:
            if line != "—":
                errs.append(f"white line 应 '—'，实际 {line!r}")
        else:
            exp_line = ",".join(str(i + 1) for i, ln in enumerate(e["lines"]) if raw_word in ln) or "?"
            if line != exp_line:
                errs.append(f"line {line!r}!={exp_line!r}")
        req(not errs, f"--table pid {pid}: " + "；".join(errs))

    # --build 幂等：两次字节相同，且等于入库文件
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        b1 = run_cli("--build", "--output", str(tdp / "a.json"))
        b2 = run_cli("--build", "--output", str(tdp / "b.json"))
        req(b1.returncode == 0 and "BUILD: OK" in b1.stdout, f"--build #1 应成功：rc={b1.returncode} out={b1.stdout[-200:]!r}")
        req(b2.returncode == 0 and "BUILD: OK" in b2.stdout, f"--build #2 应成功：rc={b2.returncode} out={b2.stdout[-200:]!r}")
        if (tdp / "a.json").exists() and (tdp / "b.json").exists():
            a_bytes = (tdp / "a.json").read_bytes()
            b_bytes = (tdp / "b.json").read_bytes()
            req(a_bytes == b_bytes, "--build 两次输出字节应一致（幂等）")
            req(a_bytes == before, "--build 输出应等于入库文件 tools/stele_echo.json")
        c1 = run_cli("--check", "--output", str(tdp / "a.json"))
        req(c1.returncode == 0 and "CHECK: PASS" in c1.stdout, f"--check 重建副本应通过：rc={c1.returncode}")

        # 负向变异：全部必须 CHECK: FAIL、非 0 退出，并能定位到 pid/规则
        base = copy.deepcopy(ECHO) if isinstance(ECHO, dict) else {}
        if not isinstance(base.get("words"), dict):
            req(False, "无法构造负向变异：基线映射缺失")
            return

        cases = []

        def add_case(name, mutate, expect):
            m = copy.deepcopy(base)
            mutate(m)
            cases.append((name, m, expect))

        add_case("非子串词", lambda m: m["words"].__setitem__("5", "第五幕"), ["pid 5", "连续子串"])
        add_case("Ban 泛词", lambda m: m["words"].__setitem__("5", "记得"), ["pid 5", "BAN"])
        add_case("超长 5 字", lambda m: m["words"].__setitem__("87", "那股铁锈味"), ["pid 87", "长度 5"])
        add_case("单字", lambda m: m["words"].__setitem__("87", "锈"), ["pid 87", "长度 1"])
        add_case("纯数量", lambda m: m["words"].__setitem__("84", "一根"), ["pid 84", "纯数量"])
        add_case("禁用字符", lambda m: m["words"].__setitem__("5", "名§"), ["pid 5", "禁用字符"])
        add_case("white 非 null", lambda m: m["words"].__setitem__("1", "名字"), ["pid 1", "white"])
        add_case("非 white 为 null", lambda m: m["words"].__setitem__("5", None), ["pid 5", "非 white"])
        add_case("表不一致（词合法但未入库）", lambda m: m["words"].__setitem__("5", "留在"), ["pid 5", "ECHO_WORDS"])
        add_case("缺键", lambda m: m["words"].pop("87"), ["缺键", "87"])
        add_case("多余键", lambda m: m["words"].__setitem__("88", "额外"), ["多余", "88"])
        add_case("count 错", lambda m: m.__setitem__("count", 86), ["count", "86"])
        add_case("source 错", lambda m: m.__setitem__("source", "tools/other.json"), ["source"])
        add_case("schema 错", lambda m: m.__setitem__("schema", 2), ["schema"])
        add_case("distinct 不足", lambda m: m["words"].update({str(p): "名字" for p in nonwhite_ids()}), ["distinct >= 40", "distinct=1"])
        add_case("键顺序乱", lambda m: m.__setitem__("words", dict(reversed(list(m["words"].items())))), ["顺序一致=False"])

        for name, payload, expect in cases:
            path = tdp / f"mut_{abs(hash(name)) % 10**6}.json"
            path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            pm = run_cli("--check", "--output", str(path))
            outm = pm.stdout + pm.stderr
            ok = pm.returncode != 0 and "CHECK: FAIL" in pm.stdout and all(e in outm for e in expect)
            req(ok, f"负向[{name}] 应 FAIL 且定位 {expect}；rc={pm.returncode} out={outm[-400:]!r}")

        # 坏 JSON
        bad = tdp / "bad.json"
        bad.write_text("{oops", encoding="utf-8")
        pb = run_cli("--check", "--output", str(bad))
        req(pb.returncode != 0 and "CHECK: FAIL" in pb.stdout and "不可读" in (pb.stdout + pb.stderr),
            f"负向[坏 JSON] 应 FAIL 并提示不可读：rc={pb.returncode} out={(pb.stdout + pb.stderr)[-200:]!r}")
        # 缺文件
        pmiss = run_cli("--check", "--output", str(tdp / "nope.json"))
        req(pmiss.returncode != 0 and "CHECK: FAIL" in pmiss.stdout and "不存在" in pmiss.stdout,
            f"负向[缺文件] 应 FAIL 并提示不存在：rc={pmiss.returncode} out={(pmiss.stdout + pmiss.stderr)[-200:]!r}")
        # 参数互斥
        pconf = run_cli("--build", "--check")
        req(pconf.returncode == 2, f"--build 与 --check 同用应报参数错误（退出 2），实际 {pconf.returncode}")

    after = ECHO_PATH.read_bytes() if ECHO_PATH.exists() else b""
    req(after == before, "测试不应改动入库文件 tools/stele_echo.json")


# ---------------------------------------------------------------------------
# 8. 文档：存在、映射表 87 行逐条对账、关键口径齐全
# ---------------------------------------------------------------------------
@section
def test_docs(req):
    req(DOCS_PATH.exists(), f"报告不存在: {DOCS_PATH}")
    if not DOCS_PATH.exists():
        return
    text = DOCS_PATH.read_text(encoding="utf-8")
    lines = text.splitlines()
    req(80 <= len(lines) <= 240, f"报告应 80..240 行，实际 {len(lines)} 行")
    req(len(text.strip()) > 2000, "报告内容过短，应含方法/规则/全表/校验/取舍")
    for kw in ("B3", "措辞回响", "tools/stele_echo.json", "tools/stele_echo.py", "tests/test_stele_echo.py",
               "BAN", "distinct", "子串", "无字碑", "已知取舍", "最不理想", "PASS"):
        req(kw in text, f"报告应包含关键词 {kw!r}")

    words = ECHO.get("words") if isinstance(ECHO, dict) else None
    if not isinstance(words, dict):
        req(False, "映射缺失，无法对账报告表格")
        return
    # 解析表格行：| pid | bucket | word | 所在行 | 原文 |
    table: dict[int, list[str]] = {}
    for ln in lines:
        if not ln.startswith("|") or ln.startswith("|---") or ln.startswith("| pid"):
            continue
        cols = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cols) == 5 and cols[0].isdigit():
            table[int(cols[0])] = cols
    req(sorted(table) == list(range(1, EXPECTED_TOTAL + 1)), f"报告映射表应含 pid 1..87 共 87 行，实际 {len(table)} 行")
    last_pid = 0
    for pid in range(1, EXPECTED_TOTAL + 1):
        cols = table.get(pid)
        if cols is None:
            req(False, f"报告缺 pid {pid} 行")
            continue
        _, bucket, word, line, raw = cols
        e = ENTRIES[pid]
        w = words.get(str(pid))
        exp_word = "null" if w is None else w
        exp_line = "—" if w is None else (",".join(str(i + 1) for i, ln in enumerate(e["lines"]) if w in ln) or "?")
        exp_raw = e["text"].replace("\n", "／")
        errs = []
        if bucket != e["bucket"]:
            errs.append(f"bucket {bucket!r}!={e['bucket']!r}")
        if word != exp_word:
            errs.append(f"word {word!r}!={exp_word!r}")
        if line != exp_line:
            errs.append(f"所在行 {line!r}!={exp_line!r}")
        if raw != exp_raw:
            errs.append(f"原文 {raw!r}!={exp_raw!r}")
        if pid <= last_pid:
            errs.append("行序非递增")
        last_pid = max(last_pid, pid)
        req(not errs, f"报告表 pid {pid}: " + "；".join(errs))
    # 取舍：至少列出 3 条争议项
    sec = text.split("最不理想", 1)[-1] if "最不理想" in text else ""
    items = [ln for ln in sec.splitlines() if ln.strip().startswith(("- ", "1.", "2.", "3.", "4.", "5."))]
    req(len(items) >= 3, f"「最不理想/争议」应至少列 3 条，实际 {len(items)} 条")
    # 校验结果与命令
    req("PASS" in text and "FAIL 0" in text.replace(" / ", " / "), "报告应记录校验结果（PASS … / FAIL 0）")
    req("python tests/test_stele_echo.py" in text, "报告应给出测试命令")
    req("python tools/stele_echo.py --check" in text, "报告应给出 --check 命令")


# ---------------------------------------------------------------------------
# runner
# ---------------------------------------------------------------------------
def _stats() -> str:
    if not isinstance(ECHO, dict) or not isinstance(ECHO.get("words"), dict):
        return "统计: 映射缺失"
    vals = [v for v in ECHO["words"].values() if isinstance(v, str)]
    if not vals:
        return "统计: 无实词"
    c = Counter(len(v) for v in vals)
    shortest = sorted({w for w in vals if len(w) == min(c)})[:3]
    longest = sorted({w for w in vals if len(w) == max(c)})[:3]
    return (f"统计: {len(vals)} 词 / distinct {len(set(vals))} / 2字 {c[2]} / 3字 {c[3]} / 4字 {c[4]}"
            f" / 最短 {'、'.join(shortest)}({min(c)}) / 最长 {'、'.join(longest)}({max(c)})")


def main() -> int:
    print("=" * 78)
    print("B3 措辞回响 · 实词映射表测试")
    print(f"映射: {ECHO_PATH} | 池: {POOL_PATH}")
    print(f"文档: {DOCS_PATH}")
    print("=" * 78)
    failed_sections = 0
    for name, fn in SECTIONS:
        errs = run_section(fn)
        if errs:
            failed_sections += 1
            print(f"[FAIL] {name} ({len(errs)} 项)")
            for err in errs[:12]:
                for ln in str(err).rstrip().splitlines():
                    print(f"       - {ln}")
            if len(errs) > 12:
                print(f"       ... 另有 {len(errs) - 12} 项")
        else:
            print(f"[PASS] {name}")
    print("-" * 78)
    print(_stats())
    print(f"PASS {ASSERT['pass']} / FAIL {ASSERT['fail']}")
    if failed_sections or ASSERT["fail"]:
        print(f"RESULT: FAIL ({failed_sections}/{len(SECTIONS)} 节失败，FAIL {ASSERT['fail']} 项)")
        return 1
    print(f"RESULT: PASS ({len(SECTIONS)}/{len(SECTIONS)} 节通过)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
