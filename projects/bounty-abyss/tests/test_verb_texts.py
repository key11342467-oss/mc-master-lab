#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B4 空白动词层 · 45 组触石文本离线测试（独立脚本，不依赖 pytest）。

运行：python tests/test_verb_texts.py   （每节 PASS/FAIL + 断言计数 + RESULT: PASS，退出码 0/1）

覆盖：
  - 文件：UTF-8 无 BOM / LF 换行 / 末尾换行 / JSON 可解析；
  - 契约：schema=1、count=45、verbs/rooms 固定顺序、entries 固定顺序
    （room_id 1..9 × m,l,w,s,r）、id 1..45 连续、条目键恰 9 个、每 (room,verb) 恰一条；
  - 字段：first 1–2 行且每行 1–13 字、text == "".join(first)、chars == len(text) ∈ [10,24]、
    repeat 单行 4–10 字、repeat_chars == len(repeat)；
  - 内容：字符集（汉字 + ，。、；：？！—…「」『』·）、无空白/换行/控制字符/ASCII 引号/
    反斜杠/§/阿拉伯数字/英文、视角（首触均含「它」，无「你」「您」）、违禁词、
    房间锚点词（每房至少 3 个落在本房陈设上的词）、repeat 不复述首句；
  - 唯一性：45 首触互异、45 repeat 互异、首触与 repeat 不重合、不与 stele_pool.json
    的 87 条整句 / 91 行（去重 89 行）完全重复（独立 oracle，不借 verb_texts.pool_index）；
  - 模块：verb_texts.check_payload（含池 20 项 / 无池 19 项）、validate_file（23 项）、
    format_check、table_text 与入库文件对账；
  - CLI：--check 退出 0 且 CHECK: PASS (23/23 项)、无参数默认 --check、--json、--table 46 行、
    --check/--table 互斥退出 2、单独 --json 退出 2、缺条目/不存在/坏 JSON/BOM 输入退出 1；
  - 负向变异：32 种篡改逐一使 validate_payload FAIL 且能定位关键词；
  - lint：45 首触 + 45 repeat 经 textlint(kind="narrative") 全 PASS（0 violation / 0 warning），
    并验证 lint 非空转（比喻句必被抓到）；
  - docs：存在、行数/长度、含 45 组全文 + 45 条 repeat + 实测数字 + 自评/限制。
"""
from __future__ import annotations

import copy
import json
import os
import re
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import textlint  # noqa: E402
import verb_texts  # noqa: E402

JSON_PATH = TOOLS / "verb_texts.json"
POOL_PATH = TOOLS / "stele_pool.json"
# 报告沿用 B1–B3 惯例：仓根 docs/research/（见 tests/test_stele_pool.py 的 DOCS_PATH）
DOCS_PATH = ROOT.parents[1] / "docs" / "research" / "2026-12-29-b4-verb-texts.md"

# 独立 oracle：故意不引用 verb_texts 的常量，防止「用被测代码证明被测代码」
VERBS = [("m", "摸"), ("l", "听"), ("w", "等"), ("s", "说"), ("r", "读")]
VERB_KEYS = [k for k, _ in VERBS]
ROOMS = ["entrance", "combat_a", "combat_b", "fork", "elite", "rest", "event", "shop", "boss"]
ENTRY_KEYS = {"id", "room", "room_id", "verb", "first", "text", "repeat", "chars", "repeat_chars"}
PUNCT = "，。、；：？！—…「」『』·"
ALLOWED_RE = re.compile("^[\u4e00-\u9fff" + re.escape(PUNCT) + "]+$")
ASCII_RE = re.compile(r"[A-Za-z0-9]")
WS_RE = re.compile(r"[\s\x00-\x1f\x7f]")
BANNED_TERMS = [
    "生命", "金币", "印记", "卡牌", "秘卷", "遗物", "商店", "战斗", "关卡", "触发",
    "点数", "等级", "经验", "血量", "伤害", "仇恨", "副本", "任务", "奖励", "装备",
    "技能", "系统", "存档", "读档", "道具", "背包", "属性", "数值",
]
# 房间锚点词：每组文本（首触 + repeat）应至少命中 3 个，证明确实落在这间房的陈设上
ROOM_ANCHORS = {
    "entrance": ["锈", "灯", "北门", "南门", "悬赏"],
    "combat_a": ["矮台", "铜环", "脚步声", "站住", "鞋底"],
    "combat_b": ["方环", "柱子", "别回头", "里面有人吗", "两格"],
    "fork": ["四扇门", "石柱灯", "刻痕", "往哪走", "缝"],
    "elite": ["红灯", "铁笼", "铁链", "伏击", "假名字"],
    "rest": ["营火", "柴火", "灰", "拾薪人", "歇脚石"],
    "event": ["蜡", "烛", "祭坛", "点烛人"],
    "shop": ["钟", "掌柜", "赊账", "草屑"],
    "boss": ["王座", "余烬", "王", "土"],
}

try:
    PAYLOAD = json.loads(JSON_PATH.read_text(encoding="utf-8"))
except Exception:  # noqa: BLE001 - 解析失败时让各节断言自行报 FAIL
    PAYLOAD = None
POOL = json.loads(POOL_PATH.read_text(encoding="utf-8"))
ENTS = PAYLOAD.get("entries") if isinstance(PAYLOAD, dict) and isinstance(PAYLOAD.get("entries"), list) else []
ROOM_OF = {r: [e for e in ENTS if isinstance(e, dict) and e.get("room") == r] for r in ROOMS}


# ---------------------------------------------------------------------------
# 收集器 / 小工具
# ---------------------------------------------------------------------------
def run_section(fn):
    """执行一节；返回 (错误列表, 断言计数)。每节里的 req(cond, msg) 统计断言。"""
    errs: list[str] = []
    counts = {"pass": 0, "fail": 0}

    def req(cond, msg: str) -> None:
        if cond:
            counts["pass"] += 1
        else:
            counts["fail"] += 1
            errs.append(msg)

    try:
        fn(req)
    except Exception:  # noqa: BLE001 - 测试脚本需要把异常转成 FAIL 项
        counts["fail"] += 1
        errs.append("未捕获异常:\n" + traceback.format_exc(limit=4))
    return errs, counts


SECTIONS = []


def section(fn):
    SECTIONS.append((fn.__name__, fn))
    return fn


def _env() -> dict:
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return env


def run_cli(*args: str) -> subprocess.CompletedProcess:
    """以子进程跑 tools/verb_texts.py（cwd=项目根，UTF-8 管道）。"""
    return subprocess.run(
        [sys.executable, str(TOOLS / "verb_texts.py"), *args],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=_env(),
        timeout=90,
    )


# ---------------------------------------------------------------------------
# 1. 文件 + JSON 契约 / 顺序 / 覆盖
# ---------------------------------------------------------------------------
@section
def test_file_and_contract(req):
    raw = JSON_PATH.read_bytes()
    req(not raw.startswith(b"\xef\xbb\xbf"), "verb_texts.json 不应含 UTF-8 BOM")
    req(b"\r" not in raw, "verb_texts.json 应为 LF 换行（不应含 CR）")
    req(raw.endswith(b"\n"), "verb_texts.json 末尾应有换行")
    try:
        raw.decode("utf-8")
        utf8_ok = True
    except UnicodeDecodeError:
        utf8_ok = False
    req(utf8_ok, "verb_texts.json 应为合法 UTF-8")

    req(isinstance(PAYLOAD, dict), "JSON 根节点应为对象")
    if not isinstance(PAYLOAD, dict):
        return
    req(list(PAYLOAD.keys()) == ["schema", "count", "verbs", "rooms", "entries"],
        f"顶层键应恰为契约 5 键（含顺序），实际 {list(PAYLOAD.keys())}")
    req(PAYLOAD.get("schema") == 1, f"schema 应为 1，实际 {PAYLOAD.get('schema')!r}")
    req(PAYLOAD.get("count") == 45, f"count 应为 45，实际 {PAYLOAD.get('count')!r}")
    req(PAYLOAD.get("verbs") == {k: v for k, v in VERBS},
        f"verbs 映射应为 {dict(VERBS)}，实际 {PAYLOAD.get('verbs')!r}")
    req(isinstance(PAYLOAD.get("verbs"), dict) and list(PAYLOAD["verbs"].keys()) == VERB_KEYS,
        "verbs 键序应为 m,l,w,s,r")
    req(PAYLOAD.get("rooms") == ROOMS, f"rooms 应为 9 房固定顺序，实际 {PAYLOAD.get('rooms')!r}")
    req(isinstance(ENTS, list) and len(ENTS) == 45, f"entries 应为 45 条，实际 {len(ENTS)}")
    if len(ENTS) != 45:
        return
    req(all(isinstance(e, dict) for e in ENTS), "entries 每条应为对象")
    if not all(isinstance(e, dict) for e in ENTS):
        return

    for i, e in enumerate(ENTS):
        exp_room_id = i // 5 + 1
        exp_room = ROOMS[i // 5]
        exp_verb = VERB_KEYS[i % 5]
        req(set(e.keys()) == ENTRY_KEYS,
            f"#{i + 1} 键集合应恰为契约 9 键，实际 {sorted(e.keys())}")
        req(e.get("id") == i + 1, f"#{i + 1} id 应为 {i + 1}，实际 {e.get('id')!r}")
        req(e.get("room_id") == exp_room_id,
            f"#{i + 1} room_id 应为 {exp_room_id}，实际 {e.get('room_id')!r}")
        req(e.get("room") == exp_room, f"#{i + 1} room 应为 {exp_room}，实际 {e.get('room')!r}")
        req(e.get("verb") == exp_verb, f"#{i + 1} verb 应为 {exp_verb}，实际 {e.get('verb')!r}")

    pairs = [(e.get("room"), e.get("verb")) for e in ENTS]
    req(len(pairs) == 45 and len(set(pairs)) == 45, "45 个 (room, verb) 应互不重复")
    req(set(pairs) == {(r, v) for r in ROOMS for v in VERB_KEYS},
        "每房 5 个动词应各恰一条（45 触点全覆盖）")
    for r in ROOMS:
        req(len(ROOM_OF[r]) == 5 and sorted(e.get("verb") for e in ROOM_OF[r]) == sorted(VERB_KEYS),
            f"{r} 应恰有 5 条且动词为 m,l,w,s,r，实际 {[e.get('verb') for e in ROOM_OF[r]]}")


# ---------------------------------------------------------------------------
# 2. 文本字段口径 + 字符集 + 视角 + 违禁词 + repeat 不复述首句
# ---------------------------------------------------------------------------
@section
def test_text_fields(req):
    if len(ENTS) != 45 or not all(isinstance(e, dict) for e in ENTS):
        req(False, "entries 结构异常，无法校验字段")
        return
    for i, e in enumerate(ENTS):
        tag = f"#{i + 1}({e.get('room')}/{e.get('verb')})"
        first = e.get("first")
        text = e.get("text")
        repeat = e.get("repeat")

        # --- first：1–2 行 / 每行 1–13 字 / 每行有汉字
        first_ok = (
            isinstance(first, list)
            and 1 <= len(first) <= 2
            and all(isinstance(x, str) and x for x in first)
        )
        req(first_ok, f"{tag} first 应为 1–2 行非空字符串数组，实际 {first!r}")
        lines = first if first_ok else []
        req(all(1 <= len(ln) <= 13 for ln in lines),
            f"{tag} 每行应 1–13 字，实际行宽 {[len(x) for x in lines]}")
        req(all(re.search(r"[\u4e00-\u9fff]", ln) for ln in lines),
            f"{tag} 每行应至少含 1 个汉字，实际 {lines!r}")

        # --- text / chars
        req(isinstance(text, str) and bool(text), f"{tag} text 应为非空字符串，实际 {text!r}")
        if isinstance(text, str) and lines:
            req(text == "".join(lines), f"{tag} text 应等于 ''.join(first)")
        req(isinstance(text, str) and e.get("chars") == len(text),
            f"{tag} chars 应等于 len(text)，实际 chars={e.get('chars')!r}")
        req(isinstance(text, str) and 10 <= len(text) <= 24,
            f"{tag} 首触应 10–24 字，实际 {len(text) if isinstance(text, str) else '?'}")

        # --- repeat：单行 4–10 字 / repeat_chars
        req(isinstance(repeat, str) and 4 <= len(repeat) <= 10,
            f"{tag} repeat 应 4–10 字，实际 {repeat!r}")
        req(isinstance(repeat, str) and "\n" not in repeat and "\r" not in repeat,
            f"{tag} repeat 应为单行，实际 {repeat!r}")
        req(isinstance(repeat, str) and e.get("repeat_chars") == len(repeat),
            f"{tag} repeat_chars 应等于 len(repeat)，实际 {e.get('repeat_chars')!r}")

        # --- 字符集 / 空白 / ASCII / 禁符
        blobs = ([text] if isinstance(text, str) else []) + \
                ([repeat] if isinstance(repeat, str) else []) + lines
        for blob in blobs:
            req(bool(ALLOWED_RE.match(blob)),
                f"{tag} 含汉字/允许中文标点之外的字符: {blob!r}")
            req(not WS_RE.search(blob) and blob == blob.strip(),
                f"{tag} 含空白/换行/控制字符或首尾空格: {blob!r}")
            req(not ASCII_RE.search(blob),
                f"{tag} 不应含阿拉伯数字或英文字母: {blob!r}")
            req("§" not in blob and "\\" not in blob,
                f"{tag} 不应含 § 或反斜杠: {blob!r}")
            req('"' not in blob and "'" not in blob and "`" not in blob,
                f"{tag} 不应含 ASCII 引号/反引号: {blob!r}")

        # --- 视角：首触用「它」，全表无「你」「您」
        req(isinstance(text, str) and "它" in text, f"{tag} 首触应以「它」指代玩家，实际 {text!r}")
        req(all("你" not in b and "您" not in b for b in blobs),
            f"{tag} 不应出现「你」「您」，实际 {blobs!r}")

        # --- 违禁词
        hits = [w for w in BANNED_TERMS if any(w in b for b in blobs)]
        req(not hits, f"{tag} 命中违禁词 {hits}")

        # --- repeat 不复述首句：不在自身首触里，也不等于同房任一其他首触
        if isinstance(repeat, str):
            req(repeat not in text if isinstance(text, str) else True,
                f"{tag} repeat 不应复述自身首触: {repeat!r}")
            room_firsts = [x.get("text") for x in ROOM_OF.get(e.get("room"), [])
                           if isinstance(x.get("text"), str)]
            req(all(repeat != f for f in room_firsts),
                f"{tag} repeat 不应与同房首触同句: {repeat!r}")


# ---------------------------------------------------------------------------
# 3. 房间锚点（每房 5 组文本至少落在 3 个本房陈设词上）
# ---------------------------------------------------------------------------
@section
def test_room_anchors(req):
    for room in ROOMS:
        blob = "".join(
            (e.get("text") if isinstance(e.get("text"), str) else "")
            + (e.get("repeat") if isinstance(e.get("repeat"), str) else "")
            for e in ROOM_OF.get(room, [])
        )
        hits = [w for w in ROOM_ANCHORS[room] if w in blob]
        req(len(hits) >= 3,
            f"{room} 的 5 组文本应至少命中 3 个房间锚点词，实际命中 {hits}（锚点表 {ROOM_ANCHORS[room]}）")
    req(len(ROOM_ANCHORS) == 9 and set(ROOM_ANCHORS) == set(ROOMS), "锚点表应覆盖 9 房")


# ---------------------------------------------------------------------------
# 4. 唯一性 + 碑池撞句（独立 oracle）
# ---------------------------------------------------------------------------
@section
def test_uniqueness_and_pool(req):
    firsts = [e.get("text") for e in ENTS if isinstance(e.get("text"), str)]
    repeats = [e.get("repeat") for e in ENTS if isinstance(e.get("repeat"), str)]
    first_lines = [ln for e in ENTS if isinstance(e.get("first"), list)
                   for ln in e["first"] if isinstance(ln, str)]
    req(len(firsts) == 45 and len(set(firsts)) == 45, "45 条首触应互不相同")
    req(len(repeats) == 45 and len(set(repeats)) == 45, "45 条 repeat 应互不相同")
    req(not (set(firsts) & set(repeats)), "首触与 repeat 不应有同句")
    req(len(set(first_lines)) < len(first_lines),
        "首触行有重复是允许的（同触石同一姿势），但完整首触必须唯一；本断言仅记录行重复情况") \
        if False else None  # 说明：行级重复（如「它贴着石面听，」）不视为违规，不作断言

    # 独立读取碑池：87 条整句 + 91 行（其中 4 条为双行）
    pool_raw = json.loads(POOL_PATH.read_text(encoding="utf-8"))
    pool_entries = pool_raw.get("entries", [])
    pool_texts = [e["text"] for e in pool_entries if isinstance(e.get("text"), str)]
    pool_lines = [ln for e in pool_entries if isinstance(e.get("lines"), list)
                  for ln in e["lines"] if isinstance(ln, str)]
    req(len(pool_entries) == 87, f"碑池应为 87 条，实际 {len(pool_entries)}")
    req(len(pool_texts) == 87, f"碑池整句应 87 条，实际 {len(pool_texts)}")
    req(len(pool_lines) == 91, f"碑池单行应 91 行（含 2 处行级重复），实际 {len(pool_lines)}")
    req(len(set(pool_lines)) == 89, f"碑池单行去重后应 89 行，实际 {len(set(pool_lines))}")

    hit_first = sorted(set(firsts) & set(pool_texts))
    hit_rep = sorted(set(repeats) & set(pool_texts))
    hit_rep_line = sorted(set(repeats) & set(pool_lines))
    hit_first_line = sorted(set(first_lines) & set(pool_lines))
    hit_first_text_in_lines = sorted(set(firsts) & set(pool_lines))
    hit_rep_in_texts = sorted(set(repeats) & set(pool_texts))
    req(not hit_first, f"首触整句不得与碑池整句重复: {hit_first}")
    req(not hit_rep, f"repeat 不得与碑池整句重复: {hit_rep}")
    req(not hit_rep_line, f"repeat 不得与碑池单行重复: {hit_rep_line}")
    req(not hit_first_line, f"首触单行不得与碑池单行重复: {hit_first_line}")
    req(not hit_first_text_in_lines, f"首触整句不得与碑池单行重复: {hit_first_text_in_lines}")
    req(not hit_rep_in_texts, f"repeat 不得与碑池整句重复（复核）: {hit_rep_in_texts}")


# ---------------------------------------------------------------------------
# 5. 模块接口：check_payload / validate_file / format_check / table_text
# ---------------------------------------------------------------------------
@section
def test_module_validator(req):
    ok, items = verb_texts.check_payload(PAYLOAD, pool=POOL)
    req(ok is True, f"check_payload(PAYLOAD, POOL) 应为 True，失败项: {[(l, d) for l, o, d in items if not o]}")
    req(len(items) == 20, f"validate_payload（含池）应 20 项，实际 {len(items)}")
    req(all(o for _, o, _ in items), "含池校验各项应全 ok")
    labels = [l for l, _, _ in items]
    req(len(labels) == len(set(labels)), f"校验项 label 不应重复: {labels}")
    req("池撞句" in labels, "含池时应出现「池撞句」项")

    ok2, items2 = verb_texts.check_payload(PAYLOAD)
    req(ok2 is True, "不带池 check_payload 应为 True")
    req(len(items2) == 19, f"validate_payload（无池）应 19 项，实际 {len(items2)}")
    req("池撞句" not in [l for l, _, _ in items2], "不带池时不应有「池撞句」项")
    req(all(o for _, o, _ in items2), "不带池校验各项应全 ok")

    file_items = verb_texts.validate_file(JSON_PATH, POOL_PATH)
    req(len(file_items) == 23, f"validate_file 应 23 项，实际 {len(file_items)}")
    req(all(o for _, o, _ in file_items),
        f"validate_file 应全 ok，失败项: {[(l, d) for l, o, d in file_items if not o]}")
    file_labels = [l for l, _, _ in file_items]
    for lab in ("文件编码/换行", "JSON 解析", "池文件", "池撞句", "首触口径", "repeat 口径", "视角", "违禁词"):
        req(lab in file_labels, f"validate_file 应含校验项 {lab!r}")

    dmap = {l: d for l, _, d in file_items}
    req("15–23" in dmap.get("首触口径", ""),
        f"首触口径 detail 应含实测 15–23，实际 {dmap.get('首触口径')!r}")
    req("5–10" in dmap.get("repeat 口径", ""),
        f"repeat 口径 detail 应含实测 5–10，实际 {dmap.get('repeat 口径')!r}")
    # validator 的池索引是去重集合：87 条整句 / 89 行（原始 91 行，其中 2 处行级重复）
    req("87" in dmap.get("池撞句", "") and "89" in dmap.get("池撞句", ""),
        f"池撞句 detail 应含 87/89（去重行），实际 {dmap.get('池撞句')!r}")
    req("87" in dmap.get("池文件", "") and "89" in dmap.get("池文件", ""),
        f"池文件 detail 应含 87/89（去重行），实际 {dmap.get('池文件')!r}")
    req("23/23" in verb_texts.format_check(file_items),
        f"format_check 末尾应含 CHECK: PASS (23/23 项)，实际 {verb_texts.format_check(file_items).splitlines()[-1]!r}")

    t = verb_texts.table_text(PAYLOAD)
    tlines = t.splitlines()
    req(len(tlines) == 46, f"table_text 应为表头 + 45 行，实际 {len(tlines)}")
    req(tlines[0].split("\t") == ["id", "room", "verb", "chars", "repeat_chars", "first", "repeat"],
        f"table_text 表头不符: {tlines[0]!r}")
    e0, e44 = ENTS[0], ENTS[44]
    row1 = tlines[1].split("\t")
    req(row1[:5] == ["1", "entrance", "m(摸)", str(e0["chars"]), str(e0["repeat_chars"])],
        f"table_text 首行前 5 列不符: {row1[:5]!r}")
    req(row1[5] == " / ".join(e0["first"]) and row1[6] == e0["repeat"],
        f"table_text 首行文本列不符: {row1[5:]!r}")
    row45 = tlines[45].split("\t")
    req(row45[:3] == ["45", "boss", "r(读)"], f"table_text 末行应为 45/boss/r(读)，实际 {row45[:3]!r}")
    req(all(len(ln.split("\t")) == 7 for ln in tlines[1:]), "table_text 每个数据行应 7 列")


# ---------------------------------------------------------------------------
# 6. CLI：--check / --json / --table / 参数错误 / 负向输入
# ---------------------------------------------------------------------------
@section
def test_cli(req):
    r = run_cli("--check")
    req(r.returncode == 0, f"--check 应退出 0，实际 {r.returncode}；stderr={r.stderr[:300]!r}")
    req("CHECK: PASS (23/23 项)" in r.stdout,
        f"--check 输出应含 CHECK: PASS (23/23 项)，实际末尾: {r.stdout[-240:]!r}")
    for lab in ("[ok] 文件编码/换行", "[ok] 池撞句", "[ok] 视角", "[ok] 违禁词", "[ok] 首触口径"):
        req(lab in r.stdout, f"--check 输出应含 {lab!r}")

    r0 = run_cli()
    req(r0.returncode == 0 and "CHECK: PASS (23/23 项)" in r0.stdout,
        f"无参数应默认 --check 且退出 0，实际 {r0.returncode}")

    rj = run_cli("--check", "--json")
    req(rj.returncode == 0, f"--check --json 应退出 0，实际 {rj.returncode}")
    try:
        data = json.loads(rj.stdout)
    except Exception:  # noqa: BLE001
        data = None
        req(False, f"--json 输出应为合法 JSON: {rj.stdout[:200]!r}")
    if isinstance(data, dict):
        req(data.get("ok") is True and data.get("passed") == 23 and data.get("total") == 23,
            f"--json 应 ok=True/passed=23/total=23，实际 {data.get('ok')}/{data.get('passed')}/{data.get('total')}")
        req(isinstance(data.get("items"), list) and len(data["items"]) == 23,
            f"--json items 应 23 项，实际 {len(data.get('items', []))}")
        req({it.get("label") for it in data.get("items", [])} >= {"文件编码/换行", "池撞句", "违禁词", "视角"},
            "--json items 应含关键项 label")
        req(data.get("input", "").endswith("tools/verb_texts.json"),
            f"--json input 应为相对路径 tools/verb_texts.json，实际 {data.get('input')!r}")

    rt = run_cli("--table")
    req(rt.returncode == 0, f"--table 应退出 0，实际 {rt.returncode}")
    tl = rt.stdout.splitlines()
    req(len(tl) == 46, f"--table 应为 46 行（表头 + 45），实际 {len(tl)}")
    req(tl[0] == "id\troom\tverb\tchars\trepeat_chars\tfirst\trepeat",
        f"--table 表头不符: {tl[0]!r}")
    req(all(len(ln.split("\t")) == 7 for ln in tl[1:]), "--table 每行应 7 列")
    req([ln.split("\t")[0] for ln in tl[1:]] == [str(i) for i in range(1, 46)],
        "--table 数据行 id 应依次为 1..45")
    req(tl[1].split("\t")[1] == "entrance" and tl[45].split("\t")[1] == "boss",
        "--table 首行应为 entrance、末行应为 boss")

    rb = run_cli("--check", "--table")
    req(rb.returncode == 2, f"--check 与 --table 互斥应退出 2，实际 {rb.returncode}")
    rj2 = run_cli("--json")
    req(rj2.returncode == 2, f"单独 --json 应报参数错误退出 2，实际 {rj2.returncode}")

    with tempfile.TemporaryDirectory(prefix="b4_verb_") as td:
        tdir = Path(td)

        # 缺条目（并同步 count=44）：count 口径 / 触点覆盖 / id 连续必须 FAIL
        bad = copy.deepcopy(PAYLOAD)
        bad["entries"] = bad["entries"][:-1]
        bad["count"] = len(bad["entries"])
        bad_path = tdir / "bad.json"
        bad_path.write_text(json.dumps(bad, ensure_ascii=False, indent=2) + "\n",
                            encoding="utf-8", newline="\n")
        rn = run_cli("--check", "--input", str(bad_path))
        req(rn.returncode == 1, f"缺条目 --check 应退出 1，实际 {rn.returncode}")
        req("CHECK: FAIL" in rn.stdout and "[FAIL] count 口径" in rn.stdout,
            f"缺条目输出应含 CHECK: FAIL 与 [FAIL] count 口径，实际末尾: {rn.stdout[-260:]!r}")
        req("[FAIL] 触点覆盖" in rn.stdout and "[FAIL] id 连续" in rn.stdout,
            "缺条目输出应含 [FAIL] 触点覆盖 与 [FAIL] id 连续")

        # 不存在的输入
        rmiss = run_cli("--check", "--input", str(tdir / "nope.json"))
        req(rmiss.returncode == 1, f"输入不存在应退出 1，实际 {rmiss.returncode}")
        req("CHECK: FAIL" in rmiss.stdout and "文件读取" in rmiss.stdout,
            f"输入不存在应报 CHECK: FAIL + 文件读取，实际末尾: {rmiss.stdout[-200:]!r}")

        # 坏 JSON
        junk = tdir / "junk.json"
        junk.write_text("{not json\n", encoding="utf-8", newline="\n")
        rjunk = run_cli("--check", "--input", str(junk))
        req(rjunk.returncode == 1 and "JSON 解析" in rjunk.stdout and "CHECK: FAIL" in rjunk.stdout,
            f"坏 JSON 应退出 1 并报 JSON 解析，实际 {rjunk.returncode}: {rjunk.stdout[-200:]!r}")

        # 带 BOM 的输入（内容合法）
        bom = tdir / "bom.json"
        bom.write_bytes(b"\xef\xbb\xbf" + JSON_PATH.read_bytes())
        rbom = run_cli("--check", "--input", str(bom))
        req(rbom.returncode == 1, f"带 BOM 输入应退出 1，实际 {rbom.returncode}")
        req("[FAIL] 文件编码/换行" in rbom.stdout and "BOM" in rbom.stdout,
            f"带 BOM 输入应报 [FAIL] 文件编码/换行 + BOM，实际末尾: {rbom.stdout[-240:]!r}")

        # --table 对不存在的输入：stderr 报错、退出 1
        rtm = run_cli("--table", "--input", str(tdir / "nope.json"))
        req(rtm.returncode == 1 and "无法读取" in rtm.stderr,
            f"--table 输入不存在应退出 1 且 stderr 报无法读取，实际 {rtm.returncode}: {rtm.stderr[:160]!r}")


# ---------------------------------------------------------------------------
# 7. 负向变异：validate_payload 必须 FAIL 且能定位
# ---------------------------------------------------------------------------
@section
def test_negative_mutations(req):
    ok0, items0 = verb_texts.check_payload(PAYLOAD, pool=POOL)
    req(ok0 is True and all(o for _, o, _ in items0), "基线：未变异 payload 应全 ok")

    def mutate(label: str, fn, keyword: str, pool=None):
        m = copy.deepcopy(PAYLOAD)
        fn(m)
        ok, items = verb_texts.check_payload(m, pool=pool)
        blob = "\n".join(f"{lab} — {det}" for lab, _, det in items)
        req(ok is False, f"变异[{label}] 应使校验 FAIL")
        req(keyword in blob, f"变异[{label}] 失败明细应含 {keyword!r}，实际前 400 字: {blob[:400]!r}")

    def fix0(m):
        """把 #1 的 first/text/chars 同步改掉（用于只测某一项口径的变异）。"""
        e = m["entries"][0]
        e["text"] = "".join(e["first"])
        e["chars"] = len(e["text"])

    # --- 顶层 / 顺序 / 覆盖
    mutate("顶层多键", lambda m: m.__setitem__("extra", 1), "顶层键")
    mutate("schema 改 2", lambda m: m.__setitem__("schema", 2), "schema 版本")
    mutate("count 改 44", lambda m: m.__setitem__("count", 44), "count 口径")
    mutate("verbs 顺序打乱", lambda m: m.__setitem__("verbs", {k: dict(VERBS)[k] for k in ["l", "m", "w", "s", "r"]}), "动词映射")
    mutate("rooms 顺序对调", lambda m: m.__setitem__("rooms", [ROOMS[1], ROOMS[0]] + ROOMS[2:]), "房间顺序")
    mutate("条目 #2/#3 对调", lambda m: m["entries"].__setitem__(slice(1, 3), [m["entries"][2], m["entries"][1]]), "顺序定位")
    mutate("删末条且 count=44", lambda m: (m["entries"].pop(), m.__setitem__("count", 44)), "触点覆盖")
    mutate("id 改 0", lambda m: m["entries"][0].__setitem__("id", 0), "id 连续")
    mutate("条目多键", lambda m: m["entries"][0].__setitem__("x", 1), "条目键")
    mutate("room/room_id 挪房", lambda m: (m["entries"][0].__setitem__("room", "combat_a"), m["entries"][0].__setitem__("room_id", 2)), "触点覆盖")
    mutate("entries 非数组", lambda m: m.__setitem__("entries", "x"), "entries 列表")
    mutate("条目非对象", lambda m: m["entries"].__setitem__(0, "x"), "条目结构")

    # --- 首触口径
    mutate("首触行超 13 字", lambda m: (m["entries"][0].__setitem__("first", ["它摸到石面上一层薄锈和一点别的，", "搓掉后底下还是凉的。"]), fix0(m)), "首触结构")
    mutate("首触 3 行", lambda m: m["entries"][0].__setitem__("first", ["它摸到石面上一层薄锈，", "搓掉后", "底下还是凉的。"]), "首触结构")
    mutate("首触过短 6 字", lambda m: (m["entries"][0].__setitem__("first", ["它摸到石面。"]), fix0(m)), "首触口径")
    mutate("chars 与 len 不一致", lambda m: m["entries"][0].__setitem__("chars", m["entries"][0]["chars"] + 1), "chars=")
    mutate("text 与拼接不一致", lambda m: m["entries"][0].__setitem__("text", "它摸到石面上一层薄锈，搓掉后底下还是凉的。x"), "首触口径")

    # --- repeat 口径
    mutate("repeat 过短 3 字", lambda m: (m["entries"][0].__setitem__("repeat", "凉的。"), m["entries"][0].__setitem__("repeat_chars", 3)), "repeat 口径")
    mutate("repeat 过长 11 字", lambda m: (m["entries"][0].__setitem__("repeat", "这回真的没有搓掉它呀。"), m["entries"][0].__setitem__("repeat_chars", 11)), "repeat 口径")
    mutate("repeat_chars 不一致", lambda m: m["entries"][0].__setitem__("repeat_chars", 4), "repeat 口径")

    # --- 字符集 / 空白
    mutate("首触含阿拉伯数字", lambda m: (m["entries"][0].__setitem__("first", ["它摸到石面上一层薄锈，3", "搓掉后底下还是凉的。"]), fix0(m)), "U+0033")
    mutate("repeat 含 ASCII 引号", lambda m: (m["entries"][0].__setitem__("repeat", '这回"没搓。'), m["entries"][0].__setitem__("repeat_chars", 6)), "U+0022")
    mutate("repeat 含 §", lambda m: (m["entries"][0].__setitem__("repeat", "这回没搓§。"), m["entries"][0].__setitem__("repeat_chars", 6)), "U+00A7")
    mutate("首触尾随空格", lambda m: (m["entries"][0].__setitem__("first", ["它摸到石面上一层薄锈， ", "搓掉后底下还是凉的。"]), fix0(m)), "U+0020")
    mutate("首触含换行", lambda m: (m["entries"][0].__setitem__("first", ["它摸到石面上一层薄锈，\n", "搓掉后底下还是凉的。"]), fix0(m)), "U+000A")

    # --- 视角 / 违禁词
    mutate("首触用「你」", lambda m: (m["entries"][0].__setitem__("first", ["你摸到石面上一层薄锈，", "搓掉后底下还是凉的。"]), fix0(m)), "「你」")
    mutate("首触未用「它」", lambda m: (m["entries"][0].__setitem__("first", ["石面上有一层薄锈，", "搓掉后底下还是凉的。"]), fix0(m)), "未用「它」")
    mutate("首触含「金币」", lambda m: (m["entries"][0].__setitem__("first", ["它摸到石面上一层薄锈，", "金币底下还是凉的。"]), fix0(m)), "金币")

    # --- 唯一性
    def dup_first(m):
        src, dst = m["entries"][1], m["entries"][0]
        dst["first"], dst["text"], dst["chars"] = list(src["first"]), src["text"], src["chars"]
    mutate("重复首触", dup_first, "首触唯一")

    def dup_repeat(m):
        src, dst = m["entries"][1], m["entries"][0]
        dst["repeat"], dst["repeat_chars"] = src["repeat"], src["repeat_chars"]
    mutate("重复 repeat", dup_repeat, "repeat 唯一")

    # --- 池撞句（合成池：把 #1 首触整句/首行当作碑池已有）
    def pool_collision(_m):
        return None
    synth_pool = {
        "entries": [
            {"text": PAYLOAD["entries"][0]["text"], "lines": [PAYLOAD["entries"][0]["first"][0]]},
            {"text": PAYLOAD["entries"][1]["repeat"], "lines": [PAYLOAD["entries"][1]["repeat"]]},
        ]
    }
    mutate("首触整句撞池", pool_collision, "撞池", pool=synth_pool)
    mutate("repeat 撞池", pool_collision, "repeat 撞池整句", pool=synth_pool)


# ---------------------------------------------------------------------------
# 8. 文风 lint：45 首触 + 45 repeat 全过（textlint --kind narrative）
# ---------------------------------------------------------------------------
@section
def test_lint(req):
    first_ok = 0
    first_bad: list[str] = []
    for e in ENTS:
        res = textlint.lint(e.get("text", ""), kind="narrative")
        if res.get("ok") and not res.get("violations") and not res.get("warnings"):
            first_ok += 1
        else:
            first_bad.append(f"#{e.get('id')}: {res.get('violations')} / {res.get('warnings')}")
    req(first_ok == 45, f"45 条首触 textlint(narrative) 应全过，实际 {first_ok}/45；失败: {first_bad[:5]}")

    rep_ok = 0
    rep_bad: list[str] = []
    for e in ENTS:
        res = textlint.lint(e.get("repeat", ""), kind="narrative")
        if res.get("ok") and not res.get("violations") and not res.get("warnings"):
            rep_ok += 1
        else:
            rep_bad.append(f"#{e.get('id')}: {res.get('violations')} / {res.get('warnings')}")
    req(rep_ok == 45, f"45 条 repeat textlint(narrative) 应全过，实际 {rep_ok}/45；失败: {rep_bad[:5]}")

    # lint 非空转：比喻句（好像）必须被抓到
    bad = textlint.lint("它摸到石面，好像摸到一块冰。", kind="narrative")
    req(bad.get("ok") is False and len(bad.get("violations", [])) >= 1,
        f"textlint 应对比喻句报 violation（证明 lint 非空转），实际 {bad}")

    # CLI 单条：--stdin --kind narrative --json
    first_text = ENTS[0]["text"] if ENTS else "它摸到石面上一层薄锈，搓掉后底下还是凉的。"
    r = subprocess.run(
        [sys.executable, str(TOOLS / "textlint.py"), "--stdin", "--kind", "narrative", "--json"],
        input=first_text, capture_output=True, text=True, encoding="utf-8", errors="replace",
        env=_env(), timeout=60,
    )
    req(r.returncode == 0, f"textlint CLI 对首条应退出 0，实际 {r.returncode}: {r.stdout[:200]!r}")
    try:
        j = json.loads(r.stdout)
    except Exception:  # noqa: BLE001
        j = None
    req(isinstance(j, dict) and j.get("ok") is True and j.get("violations") == [] and j.get("warnings") == [],
        f"textlint CLI JSON 应为 ok 且 0 violation / 0 warning，实际 {j}")


# ---------------------------------------------------------------------------
# 9. 报告：存在、含 45 组全文 / repeat / 实测数字 / 自评 / 限制
# ---------------------------------------------------------------------------
@section
def test_docs(req):
    req(DOCS_PATH.exists(), f"报告不存在: {DOCS_PATH}")
    if not DOCS_PATH.exists():
        return
    doc = DOCS_PATH.read_text(encoding="utf-8")
    lines = doc.splitlines()
    req(1 <= len(lines) <= 240, f"报告行数应在 1–240，实际 {len(lines)} 行")
    req(len(doc) >= 4000, f"报告内容应 ≥4000 字，实际 {len(doc)} 字")
    req("依据来源" in doc and "成功判据" in doc, "报告应写明 依据来源 + 成功判据")
    req("自评" in doc and "限制" in doc, "报告应含 自评 与 限制")
    req("未验证" in doc or "未实机" in doc, "报告应如实标注未验证项")

    required = [
        "45 组", "90 条", "23/23", "45/45", "9/9", "CHECK: PASS",
        "textlint.py", "--kind narrative", "tools/verb_texts.py --check", "tests/test_verb_texts.py",
        "87", "89", "91", "15–23", "5–10", "0 violation", "0 warning",
        "名字", "王座", "余烬", "触石", "repeat",
    ]
    for kw in required:
        req(kw in doc, f"报告应包含关键内容 {kw!r}")
    for room in ROOMS:
        req(room in doc, f"报告应包含房间名 {room!r}")
    for e in ENTS:
        req(e.get("text", "") in doc, f"报告应含 #{e.get('id')} 首触全文: {e.get('text')!r}")
        req(e.get("repeat", "") in doc, f"报告应含 #{e.get('id')} repeat 全文: {e.get('repeat')!r}")


# ---------------------------------------------------------------------------
# runner
# ---------------------------------------------------------------------------
def main() -> int:
    print("=" * 78)
    print("B4 空白动词层 · 45 组触石文本离线测试")
    print(f"文本: {JSON_PATH} | 池: {POOL_PATH}")
    print(f"报告: {DOCS_PATH}")
    print("=" * 78)
    passed = failed = 0
    ap = af = 0
    for name, fn in SECTIONS:
        errs, counts = run_section(fn)
        ap += counts["pass"]
        af += counts["fail"]
        if errs:
            failed += 1
            print(f"[FAIL] {name} — 断言 {counts['pass']} 过 / {counts['fail']} 挂")
            for err in errs[:12]:
                for line in str(err).rstrip().splitlines():
                    print(f"       - {line}")
            if len(errs) > 12:
                print(f"       ... 另有 {len(errs) - 12} 项")
        else:
            passed += 1
            print(f"[PASS] {name} — 断言 {counts['pass']} 过 / 0 挂")
    total = passed + failed
    total_asserts = ap + af
    print("-" * 78)
    if failed:
        print(f"RESULT: FAIL ({passed}/{total} 节通过，{ap}/{total_asserts} 条断言通过，{af} 条失败)")
        return 1
    print(f"RESULT: PASS ({passed}/{total} 节通过，{total_asserts}/{total_asserts} 条断言通过)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
