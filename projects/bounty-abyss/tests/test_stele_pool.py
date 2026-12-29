#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B2 营地碑林 · 离线碑池测试（独立脚本，不依赖 pytest）。

运行：python tests/test_stele_pool.py   （PASS/FAIL 行 + RESULT: PASS，退出码 0/1）

覆盖：
  - 契约：87 条 / 60 桶 / 桶名与条数 / id 连续 1..87 按桶顺序 / buckets 映射；
  - 条目：text 非空、len<=30、无 {} 残留、chars==len(text)、lines 规则（独立 oracle）、
    white/fallback、text 全局唯一；
  - 日志：validate_run_log 通过、摘取主材 category/role/priority/slots 与桶一致、
    avoid 由 _is_avoidance 派生、event 选项/真实 effects/label 对账；
  - generate 复核：每条 run_log 亲自跑 generate，fallback=False、white 对桶、
    chosen.lint.ok、chosen 主材与桶一致、generate 源 text 与 chosen 一致；
  - 可达性双证（态长比较 + 抽样）：
      white  W3 是 4 模板最长，抽 3 取最短永不选 W3；W1/W2/W4 由 generate 可达；
      relic  5/24 generate 可达（5 个短名键的 _1）；`_2`/`_many` 的 rl-take 目标文本不可达，
             短名键在「有主语」态会选 rl-take 但产出的是 _1 同文（如实记录）；
      mist   mc-burn 各态都长于 mc-fog，generate 永不选；模板直出；
      campfire cf-warm 仅「矛盾主语」态更短（且句意自相矛盾，本池不采用），模板直出有主语句；
  - relic_many：无「件」、无阿拉伯数字、无「中文数字+件/个」、many_cost_ok、8 条；
  - CLI：--check PASS、--table 87 行、--build 幂等（两次字节相同且等于入库文件）、
         --build --seed 7 可重跑且 --check --seed 7 PASS、负向 --check 非 0 退出；
  - 负向变异：validate_pool 对重复文本/事件日志篡改/many 含件/lines 篡改/witness 篡改/
              桶顺序/white/fallback/chars 均必须 FAIL 且能定位；
  - docs：存在、<=90 行、关键结论与口径齐全。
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
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import stele  # noqa: E402
import stele_pool  # noqa: E402
import textlint  # noqa: E402

POOL_PATH = TOOLS / "stele_pool.json"
GAME_PATH = ROOT / "game.json"
DOCS_PATH = ROOT.parents[1] / "docs" / "research" / "2026-12-29-b2-stele-pool.md"

BASE_SEED = 20261229
EXPECTED_TOTAL = 87
EXPECTED_BUCKETS = 60
MAX_LINE = 16
PUNCT_BREAK = set("。；！？，、")
STATES = ("有主语", "无主语", "矛盾主语", "他者主语")
SHORT_RELICS = {"blood_stone", "echo_bell", "war_banner", "giant_heart", "lucky_coin"}
RELIC_SUFFIX = {"1": "有主语", "2": "无主语", "many": "他者主语"}
RELIC_K = {"1": 1, "2": 2, "many": 3}
PRIORITY = {
    "death": 90,
    "abandon": 100,
    "avoid": 70,
    "boss": 103,
    "relic": 70,
    "shop": 60,
    "elite": 50,
    "rest": 40,
    "fight": 30,
}

POOL = json.loads(POOL_PATH.read_text(encoding="utf-8"))
GAME = json.loads(GAME_PATH.read_text(encoding="utf-8"))
# B2 碑文池覆盖基线 12 事件 / 8 遗物（stele.EVENT_KEYS / stele.RELIC_KEYS）；
# C3 新增事件 13..20 / 遗物 9..20 尚未扩碑文池（stele_pool._enrich_raw 过滤），池契约保持 60 桶 87 条。
_STELE_VIEW = stele_pool._enrich_raw(GAME)
EVENTS = list(_STELE_VIEW["event_keys"])
RELICS = list(_STELE_VIEW["relic_keys"])
NODES = [n["key"] for n in GAME["routes"]["nodes"]]
GAME_EVENTS = {ev["key"]: ev for ev in _STELE_VIEW["events_raw"]}


# ---------------------------------------------------------------------------
# 独立 oracle / 小工具（不复制 stele_pool 的桶逻辑，用于对账）
# ---------------------------------------------------------------------------

def expected_counts(game: dict) -> dict[str, int]:
    """按任务契约与 game.json 独立推导 60 桶 → 条数（插入顺序即 id 顺序）。"""
    counts: dict[str, int] = {"white": 4}
    for n in (1, 2, 3):
        counts[f"death_{n}"] = 2
    for n in (1, 2, 3):
        counts[f"abandon_{n}"] = 2
    counts["boss"] = 3
    covered_events = [ev for ev in game["events"] if ev["key"] in set(stele.EVENT_KEYS)]
    covered_relics = [r for r in game["relics"] if r["key"] in set(stele.RELIC_KEYS)]
    for ev in covered_events:
        counts[f"avoid_{ev['key']}"] = 1
    for ev in covered_events:
        counts[f"event_{ev['key']}"] = 2
    for relic in covered_relics:
        for suffix in ("1", "2", "many"):
            counts[f"relic_{relic['key']}_{suffix}"] = 1
    counts["shop"] = 2
    counts["elite"] = 2
    counts["rest"] = 2
    counts["fight"] = 2
    return counts


def expected_buckets(counts: dict[str, int]) -> dict[str, list[int]]:
    """按 BUCKET_ORDER 语义（插入顺序）把 1..87 连续分配成桶 → id 列表。"""
    out: dict[str, list[int]] = {}
    cur = 1
    for bucket, n in counts.items():
        out[bucket] = list(range(cur, cur + n))
        cur += n
    return out


def parse_bucket(bucket: str) -> dict:
    """bucket 名 → {kind, key, n, suffix}。"""
    if bucket == "white":
        return {"kind": "white", "key": None, "n": None, "suffix": None}
    if bucket.startswith("death_"):
        return {"kind": "death", "key": None, "n": int(bucket.split("_")[1]), "suffix": None}
    if bucket.startswith("abandon_"):
        return {"kind": "abandon", "key": None, "n": int(bucket.split("_")[1]), "suffix": None}
    if bucket == "boss":
        return {"kind": "boss", "key": None, "n": None, "suffix": None}
    if bucket.startswith("avoid_"):
        return {"kind": "avoid", "key": bucket[len("avoid_"):], "n": None, "suffix": None}
    if bucket.startswith("event_"):
        return {"kind": "event", "key": bucket[len("event_"):], "n": None, "suffix": None}
    if bucket.startswith("relic_"):
        rest = bucket[len("relic_"):]
        key, suffix = rest.rsplit("_", 1)
        return {"kind": "relic", "key": key, "n": None, "suffix": suffix}
    if bucket in ("shop", "elite", "rest", "fight"):
        return {"kind": bucket, "key": None, "n": None, "suffix": None}
    raise AssertionError(f"未知 bucket 名: {bucket!r}")


def expected_primary(bucket: str) -> tuple[str | None, dict]:
    """独立推导主材 (category, slots)；white 返回 (None, {})。"""
    info = parse_bucket(bucket)
    kind = info["kind"]
    if kind == "white":
        return None, {}
    if kind == "death":
        # death 由 outcome=defeat + finished_act/stage 派生；主材 slots 为 act+stage（实测 stele.py）
        return "death", {"act": info["n"], "stage": 2}
    if kind == "abandon":
        return "abandon", {"act": info["n"]}
    if kind == "boss":
        return "boss", {"act": 3}
    if kind == "avoid":
        return "avoid", {"at": stele.EVENT_AT[info["key"]]}
    if kind == "event":
        return info["key"], {"act": 1}
    if kind == "relic":
        return "relic", {"r": stele.RELIC_WORLD[info["key"]], "k": RELIC_K[info["suffix"]]}
    return kind, {}


def expected_source(bucket: str, entry: dict) -> str:
    """独立推导 source：默认 generate；4 类明确例外走模板直出。"""
    if bucket == "white":
        return "template" if entry["id"] == 4 else "generate"
    if bucket.startswith("relic_"):
        return "template"  # 24 条 relic 全部按 key 直选模板文本（5 条 generate 可达 + 19 条不可达）
    if bucket == "event_mist_chest" and entry.get("option") == 2:
        return "template"  # mc-burn 生成器不可达
    if bucket == "event_campfire" and entry.get("option") == 1:
        return "template"  # cf-warm 生成器只出矛盾句，不采用
    return "generate"


def oracle_split_lines(text: str) -> list[str] | None:
    """独立实现的换行规则：len<=16 单行；否则在标点后切，两行均 <=16，尽量均衡。"""
    n = len(text)
    if n <= MAX_LINE:
        return [text]
    cuts: list[int] = []
    for i in range(1, n):
        if text[i - 1] in PUNCT_BREAK:
            cuts.append(i)
        if i >= 2 and text[i - 2:i] == "——":
            cuts.append(i)
    best = None
    for j in sorted(set(cuts)):
        left, right = text[:j], text[j:]
        if not left or not right or len(left) > MAX_LINE or len(right) > MAX_LINE:
            continue
        key = (max(len(left), len(right)), abs(len(left) - len(right)), j)
        if best is None or key < best[0]:
            best = (key, [left, right])
    return best[1] if best is not None else None


def norm_log(raw: dict) -> dict:
    """stele.validate_run_log 的规范化结果（extract_materials 需要它）。"""
    return stele.validate_run_log(raw)


def primary_material(norm: dict):
    """独立复算 primary：有 abort 取 abort 中 (-priority, order) 最小，否则 cons_all 中最大。"""
    ex = stele.extract_materials(norm)
    aborts = list(ex["aborts"])
    cons = list(ex["cons_all"])
    if aborts:
        return sorted(aborts, key=lambda m: (-m.priority, m.order))[0], aborts, cons
    if cons:
        return sorted(cons, key=lambda m: (-m.priority, m.order))[0], aborts, cons
    return None, aborts, cons


def event_option(key: str, option_no: int) -> dict:
    ev = GAME_EVENTS[key]
    return ev["options"][option_no - 1]


def event_effects(key: str, option_no: int, branch: str) -> dict:
    opt = event_option(key, option_no)
    if "success" in opt and "fail" in opt:
        return opt[branch]
    return opt["effects"]


def game_option_label(key: str, option_no: int) -> str:
    return event_option(key, option_no)["label"]


def count_cjk(text: str) -> int:
    return textlint.count_cjk(text)


# 校验收集：每节返回错误列表，runner 统一打印 PASS/FAIL
def run_section(fn):
    errs: list[str] = []

    def req(cond, msg: str) -> None:
        if not cond:
            errs.append(msg)

    try:
        fn(req)
    except Exception:  # noqa: BLE001 - 测试脚本需要把异常转成 FAIL 项
        errs.append("未捕获异常:\n" + traceback.format_exc(limit=4))
    return errs


SECTIONS = []


def section(fn):
    SECTIONS.append((fn.__name__, fn))
    return fn


# ---------------------------------------------------------------------------
# 1. 契约 / 桶 / game.json 覆盖
# ---------------------------------------------------------------------------
@section
def test_structure_and_buckets(req):
    req(POOL.get("schema") == 1, f"schema 应为 1，实际 {POOL.get('schema')!r}")
    req(POOL.get("seed") == BASE_SEED, f"seed 应为 {BASE_SEED}，实际 {POOL.get('seed')!r}")
    req(POOL.get("count") == EXPECTED_TOTAL, f"count 应为 {EXPECTED_TOTAL}，实际 {POOL.get('count')!r}")
    entries = POOL.get("entries")
    req(isinstance(entries, list), "entries 应为列表")
    req(len(entries) == EXPECTED_TOTAL, f"entries 应有 {EXPECTED_TOTAL} 条，实际 {len(entries)}")

    # game.json 规模与 key
    req(len(GAME["events"]) == 20, f"game.json 事件数应为 20（12 基线 + 8 C3），实际 {len(GAME['events'])}")
    req(len(GAME["relics"]) == 20, f"game.json 遗物数应为 20（8 基线 + 12 C3），实际 {len(GAME['relics'])}")
    req(len(EVENTS) == 12 and len(RELICS) == 8,
        f"碑文池覆盖基线 12 事件 / 8 遗物，实际 {len(EVENTS)}/{len(RELICS)}")
    req(len(GAME["routes"]["nodes"]) == 5, "game.json routes.nodes 应为 5 个节点")
    req(NODES == ["fight", "elite", "rest", "event", "shop"], f"节点顺序异常: {NODES}")
    req(len(set(EVENTS)) == 12 and len(set(RELICS)) == 8, "事件/遗物 key 有重复")
    req(EVENTS == list(stele.EVENT_KEYS), "game.json 事件顺序与 stele.EVENT_KEYS 不一致")
    req(RELICS == list(stele.RELIC_KEYS), "game.json 遗物顺序与 stele.RELIC_KEYS 不一致")

    counts = expected_counts(GAME)
    exp_buckets = expected_buckets(counts)
    exp_order = list(counts)
    req(len(exp_order) == EXPECTED_BUCKETS, f"期望桶数应为 {EXPECTED_BUCKETS}，实际 {len(exp_order)}")
    req(sum(counts.values()) == EXPECTED_TOTAL, "期望条数总和不等于 87")
    req(list(stele_pool.BUCKET_ORDER) == exp_order,
        "stele_pool.BUCKET_ORDER 与独立推导的桶顺序不一致")
    req(list(POOL["buckets"]) == exp_order,
        "json.buckets 键顺序应等于 BUCKET_ORDER/独立推导顺序")
    req(len(POOL["buckets"]) == EXPECTED_BUCKETS,
        f"buckets 应有 {EXPECTED_BUCKETS} 个，实际 {len(POOL['buckets'])}")
    for bucket in exp_order:
        got = POOL["buckets"].get(bucket)
        req(got == exp_buckets[bucket],
            f"桶 {bucket}: 期望 id 列表 {exp_buckets[bucket]}，实际 {got}")

    # entries 按 id 升序、id 连续 1..87、按桶顺序连续
    ids = [e["id"] for e in entries]
    req(ids == list(range(1, EXPECTED_TOTAL + 1)), f"id 应连续 1..87 升序，实际 {ids[:5]}...{ids[-3:]}")
    req([e["bucket"] for e in entries] == [b for b in exp_order for _ in exp_buckets[b]],
        "entries 的 bucket 顺序与 BUCKET_ORDER 不一致（id 未按桶顺序连续）")
    id_bucket = {e["id"]: e["bucket"] for e in entries}
    for bucket, id_list in POOL["buckets"].items():
        for eid in id_list:
            req(id_bucket.get(eid) == bucket,
                f"buckets[{bucket}] 含 id={eid}，但该条 bucket={id_bucket.get(eid)!r}")
    # 覆盖：12 事件 × (avoid 1 + event 2)、8 遗物 × 3、节点 4 类
    for ev in EVENTS:
        req(len(POOL["buckets"].get(f"avoid_{ev}", [])) == 1, f"avoid_{ev} 应 1 条")
        req(len(POOL["buckets"].get(f"event_{ev}", [])) == 2, f"event_{ev} 应 2 条")
    for rk in RELICS:
        for suffix in ("1", "2", "many"):
            req(len(POOL["buckets"].get(f"relic_{rk}_{suffix}", [])) == 1,
                f"relic_{rk}_{suffix} 应 1 条")
    for node in ("shop", "elite", "rest", "fight"):
        req(len(POOL["buckets"].get(node, [])) == 2, f"{node} 应 2 条")
    # validate_game_consistency 失败会抛异常；同时接受原始 game.json 与 load_game() 视图
    req(stele_pool.validate_game_consistency(GAME) is None
        and stele_pool.validate_game_consistency(stele_pool.load_game()) is None,
        "stele_pool.validate_game_consistency 应接受原始 game.json / load_game() 视图且无错误")


# ---------------------------------------------------------------------------
# 2. 条目字段 / 字数 / 行规则 / 唯一性
# ---------------------------------------------------------------------------
@section
def test_entry_fields_and_lines(req):
    entries = POOL["entries"]
    texts = []
    for e in entries:
        tag = f"id={e.get('id')} {e.get('bucket')}"
        for key in ("id", "bucket", "text", "lines", "chars", "white", "fallback"):
            req(key in e, f"{tag}: 缺少契约字段 {key}")
        text = e.get("text")
        req(isinstance(text, str) and len(text) > 0, f"{tag}: text 非空字符串")
        if not isinstance(text, str):
            continue
        texts.append(text)
        req(len(text) <= 30, f"{tag}: 字数应 <=30，实际 len={len(text)} | {text!r}")
        req(8 <= count_cjk(text) <= 40, f"{tag}: CJK 字数应在 8..40，实际 {count_cjk(text)} | {text!r}")
        req("{" not in text and "}" not in text, f"{tag}: text 残留花括号占位符: {text!r}")
        req(re.search(r"[A-Za-z0-9]", text) is None, f"{tag}: text 不应含 ASCII 字母/数字: {text!r}")
        req(e.get("chars") == len(text), f"{tag}: chars 应等于 len(text)={len(text)}，实际 {e.get('chars')!r}")
        req(e.get("white") is (e["bucket"] == "white"),
            f"{tag}: white 应仅 white 桶为 True，实际 {e.get('white')!r}")
        req(e.get("fallback") is False, f"{tag}: fallback 必须为 False，实际 {e.get('fallback')!r}")

        lines = e.get("lines")
        req(isinstance(lines, list) and 1 <= len(lines) <= 2, f"{tag}: lines 应为 1–2 行列表，实际 {lines!r}")
        if isinstance(lines, list):
            req(all(isinstance(line, str) and len(line) > 0 for line in lines),
                f"{tag}: lines 每行应为非空字符串: {lines!r}")
            req(all(len(line) <= MAX_LINE for line in lines),
                f"{tag}: 每行应 <=16 字，实际 {[len(x) for x in lines]} | {lines!r}")
            req("".join(lines) == text, f"{tag}: lines 拼接 != text: {lines!r} vs {text!r}")
            oracle = oracle_split_lines(text)
            req(oracle is not None, f"{tag}: 独立换行 oracle 无合法切分（>16 且无标点可切）: {text!r}")
            req(lines == oracle, f"{tag}: lines 应等于规范切分 {oracle!r}，实际 {lines!r}")
            if len(text) <= MAX_LINE:
                req(len(lines) == 1, f"{tag}: len(text)={len(text)}<=16 应 1 行，实际 {len(lines)} 行")
            else:
                req(len(lines) == 2, f"{tag}: len(text)={len(text)}>16 应 2 行，实际 {len(lines)} 行")

    req(len(texts) == EXPECTED_TOTAL, f"text 条数应为 {EXPECTED_TOTAL}，实际 {len(texts)}")
    req(len(set(texts)) == len(texts),
        f"text 应全局唯一：{len(texts)} 条中有 {len(texts) - len(set(texts))} 条重复")
    dup = [t for t, n in Counter(texts).items() if n > 1]
    req(not dup, f"重复 text: {dup[:3]}")


# ---------------------------------------------------------------------------
# 3. run_log 合法性、主材与桶一致、avoid/event 对账
# ---------------------------------------------------------------------------
@section
def test_run_logs_and_primary(req):
    entries = POOL["entries"]
    seen_run_ids = set()
    for e in entries:
        tag = f"id={e['id']} {e['bucket']}"
        bucket = e["bucket"]
        info = parse_bucket(bucket)
        kind = info["kind"]
        idx = POOL["buckets"][bucket].index(e["id"]) + 1
        raw = e.get("run_log")
        req(isinstance(raw, dict), f"{tag}: 缺少 run_log")
        if not isinstance(raw, dict):
            continue
        req(raw.get("run_id") not in seen_run_ids, f"{tag}: run_id 重复: {raw.get('run_id')!r}")
        seen_run_ids.add(raw.get("run_id"))
        req(raw.get("run_id") == f"pool-{bucket}-{idx}",
            f"{tag}: run_id 应为 pool-{bucket}-{idx}，实际 {raw.get('run_id')!r}")
        req(raw.get("prior_steles") in (None, []), f"{tag}: prior_steles 应为空")
        req(raw.get("kills", 0) == 0, f"{tag}: kills 应为 0，实际 {raw.get('kills')!r}")

        try:
            norm = norm_log(raw)
        except Exception as exc:  # noqa: BLE001
            req(False, f"{tag}: validate_run_log 抛错: {exc!r}")
            continue
        req(isinstance(norm, dict), f"{tag}: validate_run_log 未返回 dict")
        req(norm.get("kills") == 0, f"{tag}: 规范化 kills 应为 0，实际 {norm.get('kills')!r}")

        prim, aborts, cons = primary_material(norm)
        exp_cat, exp_slots = expected_primary(bucket)
        if kind == "white":
            req(prim is None and not aborts and not cons, f"{tag}: white 不应有任何材料")
            req(raw.get("outcome") in stele.OUTCOMES and raw.get("outcome") != "defeat",
                f"{tag}: white outcome 应为非败北，实际 {raw.get('outcome')!r}")
            req(raw.get("outcome") == "abandon", f"{tag}: white outcome 按合成规则应为 abandon")
            req(raw.get("finished_act") == 1 and raw.get("finished_stage") == 1,
                f"{tag}: white finished_act/stage 应为 1/1")
            for fld in ("events", "routes", "shop", "relics", "bosses"):
                req(not raw.get(fld), f"{tag}: white 不应有 {fld}")
            req(not raw.get("aborted"), f"{tag}: white 不应有 aborted")
            req(norm.get("aborted") == [], f"{tag}: white 规范化 aborted 应为空")
            continue

        req(prim is not None, f"{tag}: 非白条目应恰有 1 个材料（实际 0）")
        if prim is None:
            continue
        req(len(aborts) + len(cons) == 1,
            f"{tag}: 非白条目应恰有 1 个材料（实际 aborts={len(aborts)}, cons={len(cons)}）")
        req(prim.category == exp_cat, f"{tag}: 主材 category 应为 {exp_cat!r}，实际 {prim.category!r}")
        req(prim.slots == exp_slots, f"{tag}: 主材 slots 应为 {exp_slots!r}，实际 {prim.slots!r}")
        req(prim.order == 0, f"{tag}: 主材 order 应为 0，实际 {prim.order!r}")

        if kind in ("death", "abandon", "avoid"):
            req(prim.role == "abort", f"{tag}: 主材 role 应为 abort，实际 {prim.role!r}")
            req(not cons, f"{tag}: abort 类不应有 consequence 材料，实际 {[m.category for m in cons]}")
            req(prim.priority == PRIORITY[prim.category],
                f"{tag}: 主材 priority 应为 {PRIORITY[prim.category]}，实际 {prim.priority}")
        else:
            req(prim.role == "consequence", f"{tag}: 主材 role 应为 consequence，实际 {prim.role!r}")
            req(not aborts, f"{tag}: 非 abort 类不应有 abort 材料，实际 {[m.category for m in aborts]}")
            if kind == "event":
                req(80 <= prim.priority <= 90, f"{tag}: event priority 应在 80..90，实际 {prim.priority}")
            else:
                req(prim.priority == PRIORITY[prim.category],
                    f"{tag}: 主材 priority 应为 {PRIORITY[prim.category]}，实际 {prim.priority}")

        # 各桶来源字段的硬性约束
        if kind == "death":
            req(raw.get("outcome") == "defeat", f"{tag}: death outcome 应为 defeat，实际 {raw.get('outcome')!r}")
            req(raw.get("finished_act") == info["n"], f"{tag}: finished_act 应为 {info['n']}")
            req(raw.get("finished_stage") == 2, f"{tag}: finished_stage 应为 2，实际 {raw.get('finished_stage')!r}")
            req(not raw.get("aborted"), f"{tag}: death 合成日志不显式写 aborted（由 outcome=defeat 派生）")
            for fld in ("events", "routes", "shop", "relics", "bosses"):
                req(not raw.get(fld), f"{tag}: death 不应有 {fld}")
            req(norm.get("aborted") == [],
                f"{tag}: death 未写 aborted，规范化 aborted 应为空（由 outcome+finished_act/stage 派生），实际 {norm.get('aborted')!r}")
        elif kind == "abandon":
            req(raw.get("outcome") == "abandon", f"{tag}: abandon outcome 应为 abandon，实际 {raw.get('outcome')!r}")
            req(raw.get("finished_act") == info["n"] and raw.get("finished_stage") == 2,
                f"{tag}: abandon finished_act/stage 应为 {info['n']}/2")
            req(raw.get("aborted") == [{"kind": "abandon", "act": info["n"], "stage": 2}],
                f"{tag}: aborted 应为 abandon/act={info['n']}/stage=2，实际 {raw.get('aborted')!r}")
            req(norm.get("aborted") and norm["aborted"][0].get("kind") == "abandon"
                and norm["aborted"][0].get("act") == info["n"],
                f"{tag}: 规范化 aborted 应保留 abandon/act={info['n']}，实际 {norm.get('aborted')!r}")
            for fld in ("events", "routes", "shop", "relics", "bosses"):
                req(not raw.get(fld), f"{tag}: abandon 不应有 {fld}")
        elif kind == "avoid":
            evs = raw.get("events") or []
            req(len(evs) == 1 and evs[0].get("key") == info["key"],
                f"{tag}: avoid 应只有 1 个事件 {info['key']}，实际 {evs!r}")
            req(not raw.get("aborted"), f"{tag}: avoid 不应显式 aborted（由 _is_avoidance 派生）")
            for fld in ("routes", "shop", "relics", "bosses"):
                req(not raw.get(fld), f"{tag}: avoid 不应有 {fld}")
            if evs:
                ev = evs[0]
                gopt = event_option(info["key"], 3)
                req(ev.get("option") == 3, f"{tag}: avoid option 应为 3（game 回避项），实际 {ev.get('option')!r}")
                req(ev.get("effects") == {}, f"{tag}: avoid effects 应为空，实际 {ev.get('effects')!r}")
                req(ev.get("option_label") == gopt["label"],
                    f"{tag}: avoid label 应取 game 选项 3 的 label {gopt['label']!r}，实际 {ev.get('option_label')!r}")
                req("effects" in gopt and gopt["effects"] == {},
                    f"{tag}: game.json 选项 3 应是 effects={{}} 的回避项")
                req(stele._is_avoidance(dict(ev)) is True,
                    f"{tag}: _is_avoidance 应判为 True: {ev!r}")
            req(prim.category == "avoid", f"{tag}: 主材应为 avoid")
        elif kind == "event":
            evs = raw.get("events") or []
            req(len(evs) == 1 and evs[0].get("key") == info["key"],
                f"{tag}: event 应只有 1 个事件 {info['key']}，实际 {evs!r}")
            for fld in ("aborted", "routes", "shop", "relics", "bosses"):
                req(not raw.get(fld), f"{tag}: event 不应有 {fld}")
            if evs:
                ev = evs[0]
                want_opt = 1 if idx == 1 else 2
                req(ev.get("option") == want_opt and ev.get("option") != 3,
                    f"{tag}: event 选项应为选项 {want_opt}（非回避），实际 {ev.get('option')!r}")
                req(ev.get("option_label") == game_option_label(info["key"], want_opt),
                    f"{tag}: option_label 应为 game 选项 {want_opt} 的 label，实际 {ev.get('option_label')!r}")
                # 真实 effects 对账（chance 选项按 branch 取 success/fail，非 chance 取 effects）
                gopt = event_option(info["key"], want_opt)
                branch = e.get("branch")
                if "success" in gopt and "fail" in gopt:
                    req(branch in ("success", "fail"), f"{tag}: chance 选项 branch 应为 success/fail，实际 {branch!r}")
                    want_eff = gopt.get(branch) if branch in ("success", "fail") else None
                else:
                    req(branch == "effects", f"{tag}: 非 chance 选项 branch 应为 effects，实际 {branch!r}")
                    want_eff = gopt.get("effects")
                req(want_eff, f"{tag}: game 选项 {want_opt} 的 effects 不应为空")
                req(ev.get("effects") == want_eff,
                    f"{tag}: 日志 effects 应等于 game 真实分支 effects {want_eff!r}，实际 {ev.get('effects')!r}")
                req(stele._is_avoidance(dict(ev)) is False,
                    f"{tag}: _is_avoidance 应判为 False: {ev!r}")
                req(prim.category == info["key"], f"{tag}: 主材 category 应为 {info['key']!r}，实际 {prim.category!r}")
            req(prim.slots == {"act": 1}, f"{tag}: event 主材 slots 应为 act=1，实际 {prim.slots!r}")
        elif kind == "boss":
            req(raw.get("outcome") == "victory", f"{tag}: boss outcome 应为 victory，实际 {raw.get('outcome')!r}")
            req(raw.get("bosses") == ["a1", "a2", "a3"], f"{tag}: boss 应清完 a1/a2/a3，实际 {raw.get('bosses')!r}")
            req(raw.get("finished_act") == 3, f"{tag}: boss finished_act 应为 3")
            for fld in ("aborted", "events", "routes", "shop", "relics"):
                req(not raw.get(fld), f"{tag}: boss 不应有 {fld}")
            req(prim.category == "boss", f"{tag}: 主材应为 boss（不能是 counts 等），实际 {prim.category!r}")
        elif kind == "relic":
            want_k = RELIC_K[info["suffix"]]
            relics = raw.get("relics") or []
            req(len(relics) == want_k, f"{tag}: relics 应 {want_k} 个，实际 {relics!r}")
            req(relics and relics[-1] == info["key"], f"{tag}: relics 最后一个应为 {info['key']!r}，实际 {relics!r}")
            req(len(set(relics)) == len(relics), f"{tag}: relics 不应重复: {relics!r}")
            for fld in ("aborted", "events", "routes", "shop", "bosses"):
                req(not raw.get(fld), f"{tag}: relic 不应有 {fld}")
            req(prim.category == "relic", f"{tag}: 主材应为 relic，实际 {prim.category!r}")
        elif kind == "shop":
            shop = raw.get("shop") or []
            req(len(shop) == 1, f"{tag}: shop 应有 1 项，实际 {shop!r}")
            if shop:
                req(shop[0].get("item") in stele.SHOP_ITEMS,
                    f"{tag}: shop item 应属 {stele.SHOP_ITEMS}，实际 {shop[0].get('item')!r}")
                req(isinstance(shop[0].get("gold"), int) and shop[0]["gold"] > 0,
                    f"{tag}: shop gold 应为正整数，实际 {shop[0].get('gold')!r}")
            for fld in ("aborted", "events", "routes", "relics", "bosses"):
                req(not raw.get(fld), f"{tag}: shop 不应有 {fld}")
            req(prim.category == "shop", f"{tag}: 主材应为 shop，实际 {prim.category!r}")
        elif kind in ("elite", "rest", "fight"):
            routes = raw.get("routes") or []
            req(routes == [{"act": 1, "node": kind}],
                f"{tag}: routes 应为 [{{'act':1,'node':{kind!r}}}]，实际 {routes!r}")
            for fld in ("aborted", "events", "shop", "relics", "bosses"):
                req(not raw.get(fld), f"{tag}: {kind} 不应有 {fld}")
            req(prim.category == kind, f"{tag}: 主材应为 {kind}，实际 {prim.category!r}")


# ---------------------------------------------------------------------------
# 4. generate 复核 + 审计字段（source/image/witness/seed/模板元数据）
# ---------------------------------------------------------------------------
@section
def test_generate_and_audit_fields(req):
    entries = POOL["entries"]
    for e in entries:
        tag = f"id={e['id']} {e['bucket']}"
        bucket = e["bucket"]
        info = parse_bucket(bucket)
        kind = info["kind"]
        idx = POOL["buckets"][bucket].index(e["id"]) + 1
        raw = e["run_log"]
        norm = norm_log(raw)
        exp_cat, _ = expected_primary(bucket)
        exp_src = expected_source(bucket, e)

        # 种子公式：seed = 基础 seed + id*1000 + attempt；attempt ∈ 0..499
        req(isinstance(e.get("attempt"), int) and 0 <= e["attempt"] < 500,
            f"{tag}: attempt 应在 0..499，实际 {e.get('attempt')!r}")
        req(e.get("seed") == BASE_SEED + e["id"] * 1000 + e["attempt"],
            f"{tag}: seed 应等于 {BASE_SEED}+{e['id']}*1000+attempt={BASE_SEED + e['id'] * 1000 + e['attempt']}，实际 {e.get('seed')!r}")
        req(raw.get("seed") == e["seed"], f"{tag}: run_log.seed 应等于条目 seed，实际 {raw.get('seed')!r}")

        # 亲自生成（用 run_log 自带 seed；generate 应使用 log['seed']）
        res = stele.generate(norm)
        res2 = stele.generate(norm, seed=e["seed"])
        req(res.get("fallback") is False, f"{tag}: generate 不应 fallback，实际 {res.get('fallback')!r} ({res.get('fallback_reason')!r})")
        req(res2.get("chosen", {}).get("text") == res["chosen"]["text"], f"{tag}: generate 两次结果应一致（确定性）")
        want_white = bucket == "white"
        req(res.get("white") is want_white, f"{tag}: generate.white 应为 {want_white}，实际 {res.get('white')!r}")
        req(res.get("lint", {}).get("ok") is True, f"{tag}: 整碑 lint 应通过")
        ch = res["chosen"]
        req(isinstance(ch, dict), f"{tag}: chosen 不应为空")
        if not isinstance(ch, dict):
            continue
        req(ch.get("lint", {}).get("ok") is True, f"{tag}: chosen lint 应通过: {ch.get('lint', {}).get('violations')!r}")
        req(ch.get("subject_state") in STATES, f"{tag}: chosen.subject_state 异常: {ch.get('subject_state')!r}")
        chosen_mats = ch.get("materials") or []
        req(ch.get("chars") == count_cjk(ch.get("text", "")),
            f"{tag}: chosen.chars 应等于 chosen 文本 CJK 字数 {count_cjk(ch.get('text', ''))}，实际 {ch.get('chars')!r}")
        if exp_cat is None:
            req(chosen_mats == [], f"{tag}: white chosen 不应有材料，实际 {chosen_mats!r}")
        else:
            req(len(chosen_mats) == 1, f"{tag}: chosen 应恰有 1 个主材，实际 {chosen_mats!r}")
            if chosen_mats:
                m = chosen_mats[0]
                req(m.get("category") == exp_cat,
                    f"{tag}: chosen 主材 category 应为 {exp_cat!r}，实际 {m.get('category')!r}")
                req(m.get("role") == ("abort" if kind in ("death", "abandon", "avoid") else "consequence"),
                    f"{tag}: chosen 主材 role 异常: {m.get('role')!r}")
                req("image" in m, f"{tag}: chosen 主材缺少 image")

        # source 审计
        req(e.get("source") == exp_src, f"{tag}: source 应为 {exp_src!r}，实际 {e.get('source')!r}")
        req(e.get("reachable") in (True, False), f"{tag}: reachable 应为 bool，实际 {e.get('reachable')!r}")
        chosen_img = chosen_mats[0].get("image") if chosen_mats else None
        if exp_src == "generate":
            req(e["reachable"] is True, f"{tag}: generate 条目 reachable 应为 True")
            req(e.get("witness") == e["seed"], f"{tag}: generate 条目 witness 应等于 seed（{e['seed']}），实际 {e.get('witness')!r}")
            req(e.get("witness") == BASE_SEED + e["id"] * 1000 + e["attempt"],
                f"{tag}: witness 应等于 seed 公式值")
            req("reachable_note" not in e or not e.get("reachable_note"),
                f"{tag}: generate 条目不应带 reachable_note")
            for k in ("template_id", "template_state"):
                req(k not in e, f"{tag}: generate 条目不应带 {k}")
            req(ch.get("text") == e["text"],
                f"{tag}: generate 条目 text 应等于 chosen：{e['text']!r} vs {ch.get('text')!r}")
            req(ch.get("chars") == count_cjk(e["text"]),
                f"{tag}: generate 条目 chosen.chars 应等于条目文本 CJK 字数 {count_cjk(e['text'])}，实际 {ch.get('chars')!r}")
            req(e.get("image") == chosen_img,
                f"{tag}: generate 条目 image 应等于 chosen 主材 image {chosen_img!r}，实际 {e.get('image')!r}")
        else:
            exp_tpl = expected_template(e)
            req(e.get("template_id") == exp_tpl["template_id"],
                f"{tag}: template_id 应为 {exp_tpl['template_id']!r}，实际 {e.get('template_id')!r}")
            req(e.get("image") == exp_tpl["image"],
                f"{tag}: image 应为 {exp_tpl['image']!r}，实际 {e.get('image')!r}")
            if exp_tpl["template_state"] is None:
                req("template_state" not in e, f"{tag}: 白碑模板不应有 template_state")
            else:
                req(e.get("template_state") == exp_tpl["template_state"],
                    f"{tag}: template_state 应为 {exp_tpl['template_state']!r}，实际 {e.get('template_state')!r}")
            if e["reachable"]:
                req(isinstance(e.get("witness"), int) and 0 <= e["witness"] < 2,
                    f"{tag}: 可达模板条目应有 witness∈{{0,1}}，实际 {e.get('witness')!r}")
                req(not e.get("reachable_note"), f"{tag}: 可达模板条目不应带 reachable_note")
                # 可达 = 存在 witness seed 让 generate 选中该模板；条目 seed 本身不必命中（B1 的 pick_chosen 与我们的过滤不同）
                wlog = copy.deepcopy(raw)
                wlog["seed"] = e["witness"]
                wres = stele.generate(wlog, seed=e["witness"])
                req(wres.get("fallback") is False, f"{tag}: witness={e['witness']} 重放不应 fallback")
                wch = wres["chosen"]
                req(wch.get("text") == e["text"],
                    f"{tag}: witness={e['witness']} 重放应复现条目 text {e['text']!r}，实际 {wch.get('text')!r}")
                wmats = wch.get("materials") or []
                wimg = wmats[0].get("image") if wmats else None
                req(wimg == e.get("image"),
                    f"{tag}: witness 重放的主材 image 应为 {e.get('image')!r}，实际 {wimg!r}")
            else:
                req("witness" not in e, f"{tag}: 不可达模板条目不应有 witness")
                note = e.get("reachable_note")
                req(isinstance(note, str) and len(note) >= 8, f"{tag}: 不可达模板条目应有 reachable_note")
                if isinstance(note, str):
                    if bucket == "white":
                        req("W3" in note, f"{tag}: note 应说明 W3 不可达")
                    elif bucket.startswith("relic_"):
                        if info["suffix"] == "1" and info["key"] not in SHORT_RELICS:
                            req("任何态" in note or "从未" in note,
                                f"{tag}: note 应说明 rl-take 在任何态都不占优")
                        else:
                            req("目标态" in note, f"{tag}: note 应说明目标态更长")
                    elif bucket == "event_mist_chest":
                        req("mc-fog" in note, f"{tag}: note 应提到同态更短的 mc-fog")
                    elif bucket == "event_campfire":
                        req("cf-glow" in note and "矛盾主语" in note,
                            f"{tag}: note 应提到 cf-glow 与矛盾主语态")
                req(ch.get("text") != e["text"],
                    f"{tag}: 不可达模板条目在条目 seed 的 chosen 不应等于条目 text")
                if bucket == "event_mist_chest":
                    req(chosen_img != "mc-burn", f"{tag}: generate 不应选 mc-burn，实际 {chosen_img!r}")
                if bucket == "event_campfire":
                    req(chosen_img != "cf-warm", f"{tag}: 条目 seed 下 generate 不应选 cf-warm，实际 {chosen_img!r}")
                if bucket.startswith("relic_"):
                    if info["key"] in SHORT_RELICS and info["suffix"] in ("2", "many") and chosen_img == "rl-take":
                        # 短名 _2/_many 在「有主语」态会选中 rl-take，产出的恰是 _1 的目标文本（同文，非目标态）
                        one = POOL["entries"][POOL["buckets"][f"relic_{info['key']}_1"][0] - 1]
                        req(ch.get("subject_state") == "有主语",
                            f"{tag}: 短名 {info['suffix']} 选中 rl-take 只应出现在有主语态，实际 {ch.get('subject_state')!r}")
                        req(ch.get("text") == one["text"],
                            f"{tag}: 短名 {info['suffix']} 选中 rl-take 时应与 _1 条目同文 {one['text']!r}，实际 {ch.get('text')!r}")
                    else:
                        req(chosen_img != "rl-take",
                            f"{tag}: 条目 seed 下 generate 不应选 rl-take，实际 {chosen_img!r}")

        # option/branch 字段只应出现在 event_* 桶
        if kind == "event":
            req(e.get("option") in (1, 2), f"{tag}: event 条目应有 option∈{{1,2}}，实际 {e.get('option')!r}")
            req(e.get("option") == (1 if idx == 1 else 2),
                f"{tag}: event 桶第 {idx} 条应对应选项 {1 if idx == 1 else 2}，实际 option={e.get('option')!r}")
            req(e.get("branch") in ("effects", "success", "fail"), f"{tag}: branch 异常: {e.get('branch')!r}")
        else:
            req("option" not in e and "branch" not in e,
                f"{tag}: 非 event 条目不应带 option/branch 字段")

        # 规避项：_is_avoidance 与 label 是自动派生 avoid 的充分条件（已在第 3 节核对 run_log）


def expected_template(entry: dict) -> dict:
    bucket = entry["bucket"]
    if bucket == "white":
        return {"template_id": "white-4", "image": None, "template_state": None}
    if bucket.startswith("relic_"):
        key, suffix = bucket[len("relic_"):].rsplit("_", 1)
        return {"template_id": "rl-take", "image": "rl-take", "template_state": RELIC_SUFFIX[suffix]}
    if bucket == "event_mist_chest":
        return {"template_id": "mc-burn", "image": "mc-burn", "template_state": "无主语"}
    if bucket == "event_campfire":
        return {"template_id": "cf-warm", "image": "cf-warm", "template_state": "有主语"}
    raise AssertionError(f"非模板桶: {bucket}")


# ---------------------------------------------------------------------------
# 5. 可达性双证：态长比较 + 抽样 / witness 重放
# ---------------------------------------------------------------------------
@section
def test_reachability_double_proof(req):
    entries = {e["id"]: e for e in POOL["entries"]}
    bucket_ids = POOL["buckets"]

    def entry_of(bucket: str, idx: int = 1) -> dict:
        return entries[bucket_ids[bucket][idx - 1]]

    # ---- 5.1 white：W3 最长，抽 3 取最短永不选 W3；W1/W2/W4 可达 ----
    w_entries = [entries[i] for i in bucket_ids["white"]]
    w_texts = [e["text"] for e in w_entries]
    req(len(set(w_texts)) == 4, f"白碑 4 条应互不相同：{w_texts!r}")
    w3 = w_entries[3]["text"]
    req(w_entries[3]["source"] == "template" and w_entries[3]["reachable"] is False,
        "W3 条目应为不可达模板直出")
    req(w3 == "此处长眠者，路过此地，未留一字。", f"W3 应为第 4 个白碑模板，实际 {w3!r}")
    req(count_cjk(w3) > max(count_cjk(t) for t in w_texts[:3]),
        f"W3 应严格长于其余白碑（CJK {count_cjk(w3)} vs {[count_cjk(t) for t in w_texts[:3]]}）")
    # 抽样用 W3 条目自己的 run_log（任何 white 日志都无材料/白碑路径相同）
    w_log = norm_log(entry_of("white", 4)["run_log"])
    white_sample = Counter()
    for seed in range(60):
        ch = stele.generate(w_log, seed=seed)["chosen"]
        white_sample[ch["text"]] += 1
    req(set(white_sample) == set(w_texts[:3]),
        f"白碑抽样 60 应只出现 W1/W2/W4，实际 {dict(white_sample)!r}")
    req(w3 not in white_sample, "W3 不应被 generate 选中")
    for idx in (1, 2, 3):
        e = w_entries[idx - 1]
        req(e["source"] == "generate" and e["reachable"] is True, f"白碑 W{idx} 应为 generate 可达")
        req(e.get("witness") == e["seed"], f"白碑 id={e['id']} witness 应等于 seed")
        # generate 条目：用条目自己的 run_log（seed=witness）重放
        log = norm_log(e["run_log"])
        res = stele.generate(log, seed=e["witness"])
        req(res["chosen"]["text"] == e["text"], f"白碑 id={e['id']} 重放应复现 text: {res['chosen']['text']!r} vs {e['text']!r}")
        req(res["white"] is True, f"白碑 id={e['id']} 重放应 white=True")

    # ---- 5.2 relic：5/24 generate 可达；态长 lens + 40 种子抽样 ----
    for key in RELICS:
        one = entry_of(f"relic_{key}_1")
        one_text = one["text"]
        req(one["source"] == "template", f"relic_{key}_1 应模板直出")
        for suffix in ("1", "2", "many"):
            bucket = f"relic_{key}_{suffix}"
            e = entry_of(bucket)
            exp_reach = (suffix == "1" and key in SHORT_RELICS)
            req(e["reachable"] is exp_reach,
                f"{bucket}: reachable 应为 {exp_reach}（5 个短名键的 _1 才可达），实际 {e['reachable']!r}")
            req(e["template_state"] == RELIC_SUFFIX[suffix],
                f"{bucket}: template_state 应为 {RELIC_SUFFIX[suffix]!r}，实际 {e['template_state']!r}")
            req(e["image"] == "rl-take", f"{bucket}: image 应为 rl-take")
            if exp_reach:
                req(e["witness"] in (0, 1), f"{bucket}: witness 应为 0/1，实际 {e.get('witness')!r}")
                wlog = norm_log(stele_pool.make_run_log(bucket, 1, e["witness"]))
                res = stele.generate(wlog, seed=e["witness"])
                ch = res["chosen"]
                req(res["fallback"] is False, f"{bucket}: witness 重放不应 fallback")
                req(ch["text"] == e["text"], f"{bucket}: witness={e['witness']} 重放应复现模板文本，实际 {ch['text']!r}")
                req(ch["materials"][0]["image"] == "rl-take", f"{bucket}: witness 重放应选 rl-take")
                req(ch["subject_state"] == "有主语", f"{bucket}: witness 重放应为有主语态，实际 {ch['subject_state']!r}")
            else:
                req("witness" not in e, f"{bucket}: 不可达条目不应有 witness")
                req("reachable_note" in e, f"{bucket}: 不可达条目应有 reachable_note")

            # 态长 lens：三张 rl 图在 4 个主语态下渲染后的 CJK 字数，rl-take 入最短集当且仅当 短名键 + 有主语态
            r = stele.RELIC_WORLD[key]
            slots = {"r": r, "k": 1}
            lens = {}
            for st in STATES:
                vals = {img: count_cjk(stele.render_image("relic", img, st, slots))
                        for img in ("rl-take", "rl-count", "rl-empty")}
                lens[st] = vals
                winners = {img for img, v in vals.items() if v == min(vals.values())}
                want_take_in_min = (key in SHORT_RELICS and st == "有主语")
                req(("rl-take" in winners) == want_take_in_min,
                    f"{bucket} 态长 lens[{st}]: rl-take 入最短集应为 {want_take_in_min}，"
                    f"实为 {sorted(winners)}（长度 {vals}）")
            ts = RELIC_SUFFIX[suffix]
            take_cjk = lens[ts]["rl-take"]
            other_min = min(lens[ts]["rl-count"], lens[ts]["rl-empty"])
            if exp_reach:
                req(take_cjk <= other_min,
                    f"{bucket}: 目标态 {ts} rl-take 应不长于旧物句（{take_cjk} vs {other_min}）")
            else:
                req(take_cjk > other_min,
                    f"{bucket}: 目标态 {ts} rl-take 应长于旧物句（{take_cjk} vs {other_min}），才会被 generate 丢弃")

            # 40 种子抽样：目标文本绝不出现；rl-take 只可能在有主语态、且短名键才出现
            log = norm_log(stele_pool.make_run_log(bucket, 1, 0))
            seen_take = False
            for seed in range(40):
                ch = stele.generate(log, seed=seed)["chosen"]
                img = ch["materials"][0]["image"]
                st = ch["subject_state"]
                tx = ch["text"]
                if img == "rl-take":
                    seen_take = True
                    req(st == "有主语", f"{bucket}: 抽样 seed={seed} rl-take 只应出现在有主语态，实际 {st!r}")
                    if suffix == "1":
                        req(tx == e["text"], f"{bucket}: 抽样 seed={seed} 有主语 rl-take 应等于 _1 文本")
                    else:
                        req(key in SHORT_RELICS, f"{bucket}: 长名键不应出现 rl-take")
                        req(tx == one_text,
                            f"{bucket}: 抽样 seed={seed} 短名 _2/_many 的 rl-take 应产出 _1 同文 {one_text!r}，实际 {tx!r}")
                else:
                    # 非 rl-take（或可达 _1 的有主语 rl-take）时，目标模板文本不得出现
                    req(tx != e["text"], f"{bucket}: 抽样 seed={seed} 不应出现目标文本 {e['text']!r}")
            if key in SHORT_RELICS:
                req(seen_take, f"{bucket}: 短名键抽样 40 应至少一次选中 rl-take（有主语态）")
            else:
                req(not seen_take, f"{bucket}: 长名键抽样 40 不应选中 rl-take")

    # ---- 5.3 mist_chest：mc-burn 各态都更长；40 种子恒选 mc-fog ----
    mist = entry_of("event_mist_chest", 2)
    req(mist["source"] == "template" and mist["reachable"] is False,
        "event_mist_chest 第 2 条应为不可达模板直出（mc-burn）")
    req(mist["text"] == "雾散了，灰烬里多了一枚印记。", f"mc-burn 文本异常: {mist['text']!r}")
    slots = {"act": 1}
    for st in STATES:
        burn = count_cjk(stele.render_image("mist_chest", "mc-burn", st, slots))
        fog = count_cjk(stele.render_image("mist_chest", "mc-fog", st, slots))
        req(burn > fog, f"mist lens[{st}]: mc-burn({burn}) 应长于 mc-fog({fog})")
    mlog = norm_log(stele_pool.make_run_log("event_mist_chest", 2, 0))
    mist_imgs = Counter()
    mist_texts = Counter()
    for seed in range(40):
        ch = stele.generate(mlog, seed=seed)["chosen"]
        mist_imgs[ch["materials"][0]["image"]] += 1
        mist_texts[ch["text"]] += 1
    req(set(mist_imgs) == {"mc-fog"}, f"mist 抽样 40 应恒选 mc-fog，实际 {dict(mist_imgs)!r}")
    req(mist["text"] not in mist_texts, "mc-burn 文本不应在抽样中出现")
    req("雾散了" not in "".join(mist_texts), f"mist 抽样不应出现 mc-burn 句，实际 {dict(mist_texts)!r}")

    # ---- 5.4 campfire：cf-warm 仅矛盾主语态更短且句意矛盾；模板直出有主语句 ----
    cf = entry_of("event_campfire", 1)
    req(cf["source"] == "template" and cf["reachable"] is False,
        "event_campfire 第 1 条应为不可达模板直出（cf-warm 有主语）")
    req(cf["text"] == "它多坐了一会儿，火没熄。", f"cf-warm 有主语文本异常: {cf['text']!r}")
    for st in STATES:
        warm = count_cjk(stele.render_image("campfire", "cf-warm", st, slots))
        glow = count_cjk(stele.render_image("campfire", "cf-glow", st, slots))
        if st == "矛盾主语":
            req(warm < glow, f"campfire lens[{st}]: 应 warm<glow，实际 {warm} vs {glow}")
        else:
            req(warm > glow, f"campfire lens[{st}]: 应 warm>glow，实际 {warm} vs {glow}")
    clog = norm_log(stele_pool.make_run_log("event_campfire", 1, 0))
    warm_states = Counter()
    chosen_texts = Counter()
    warm_chosen = 0
    for seed in range(60):
        ch = stele.generate(clog, seed=seed)["chosen"]
        img = ch["materials"][0]["image"]
        st = ch["subject_state"]
        chosen_texts[ch["text"]] += 1
        if img == "cf-warm":
            warm_chosen += 1
            warm_states[st] += 1
            req(st == "矛盾主语", f"campfire 抽样 seed={seed}: cf-warm 只应出现在矛盾主语态，实际 {st!r}")
            req(ch["text"] == "火没熄。它来过。它没有来过。",
                f"campfire 抽样 seed={seed}: 矛盾主语态应产出自相矛盾句，实际 {ch['text']!r}")
        else:
            req(img == "cf-glow", f"campfire 抽样 seed={seed}: 只应选 cf-glow/cf-warm，实际 {img!r}")
            req(st != "矛盾主语", f"campfire 抽样 seed={seed}: 矛盾主语态应选 cf-warm，实际 {img!r}")
    req(warm_chosen > 0, "campfire 抽样 60 应至少一次命中矛盾主语 cf-warm（证明确实存在该路径）")
    req(set(warm_states) == {"矛盾主语"}, f"campfire: cf-warm 只应在矛盾主语态，实际 {dict(warm_states)!r}")
    req(cf["text"] not in chosen_texts, "campfire 模板有主语句不应被 generate 选中")
    req("火没熄。它来过。它没有来过。" in chosen_texts,
        "campfire 抽样应出现矛盾主语句（用于证明模板直出的必要性）")
    req(any("火亮着" in t for t in chosen_texts), "campfire 抽样应出现 cf-glow 句")
    req(len(chosen_texts) >= 3, f"campfire 抽样应覆盖多态文本，实际 {dict(chosen_texts)!r}")

    # campfire 第 2 条（generate 可达）：witness 重放应复现 opt2 的 cf-pack 文本
    cf2 = entry_of("event_campfire", 2)
    req(cf2["source"] == "generate" and cf2["image"] == "cf-pack",
        f"campfire 第 2 条应为 generate 可达的 cf-pack，实际 {cf2['source']}/{cf2.get('image')}")
    log2 = norm_log(stele_pool.make_run_log("event_campfire", 2, cf2["witness"]))
    ch2 = stele.generate(log2, seed=cf2["witness"])["chosen"]
    req(ch2["text"] == cf2["text"], f"campfire 第 2 条 witness 重放应复现 {cf2['text']!r}，实际 {ch2['text']!r}")


# ---------------------------------------------------------------------------
# 6. relic_many 约束：无「件」、无数字、8 条、lint 仍过
# ---------------------------------------------------------------------------
@section
def test_relic_many_and_source_audit(req):
    entries = POOL["entries"]
    many = [e for e in entries if parse_bucket(e["bucket"])["kind"] == "relic" and e["bucket"].endswith("_many")]
    req(len(many) == 8, f"relic_*_many 应有 8 条，实际 {len(many)}")
    req(len({e["bucket"] for e in many}) == 8, "8 个 relic_*_many 桶应各 1 条")
    for e in many:
        tag = f"id={e['id']} {e['bucket']}"
        text = e["text"]
        req("件" not in text, f"{tag}: many 文本不得含「件」: {text!r}")
        req(re.search(r"\d", text) is None, f"{tag}: many 文本不得含阿拉伯数字: {text!r}")
        req(re.search(r"[零一二两三四五六七八九十百千]+(?:件|个)", text) is None,
            f"{tag}: many 文本不得含「中文数字+件/个」: {text!r}")
        req(stele_pool.many_cost_ok(text) is True, f"{tag}: many_cost_ok 应为 True")
        req(textlint.lint(text)["ok"] is True, f"{tag}: many 文本 lint 应通过: {textlint.lint(text)['violations']!r}")
        req(e["source"] == "template", f"{tag}: many 应模板直出")
        req(e["image"] == "rl-take" and e["template_id"] == "rl-take", f"{tag}: many 应取 rl-take 模板")
        req(e["template_state"] == "他者主语", f"{tag}: many template_state 应为 他者主语，实际 {e.get('template_state')!r}")
        req(e["reachable"] is False, f"{tag}: many 应 reachable=False（生成器不可达）")
        req("reachable_note" in e, f"{tag}: many 应有 reachable_note")
        req(e["chars"] == len(text), f"{tag}: chars 应等于 len(text)")
        # 8 条 many 文本应彼此不同（全局唯一已保证，这里直接再确认）
        req(stele.RELIC_WORLD[parse_bucket(e["bucket"])["key"]] in text,
            f"{tag}: many 文本应含 r 世界名 {stele.RELIC_WORLD[parse_bucket(e['bucket'])['key']]!r}: {text!r}")
    req(len({e["text"] for e in many}) == 8, "8 条 many 文本应互不相同")
    # 24 条 relic 的 source 分布：全部模板直出（5 可达 + 19 不可达）
    relic_entries = [e for e in entries if parse_bucket(e["bucket"])["kind"] == "relic"]
    req(len(relic_entries) == 24, f"relic 条目应 24 条，实际 {len(relic_entries)}")
    req(all(e["source"] == "template" for e in relic_entries), "24 条 relic 应全部 source=template")
    reach = sorted((parse_bucket(e["bucket"])["key"], parse_bucket(e["bucket"])["suffix"])
                   for e in relic_entries if e["reachable"])
    req(reach == sorted((k, "1") for k in SHORT_RELICS),
        f"relic 可达集应为 5 个短名键的 _1，实际 {reach!r}")
    req(sum(1 for e in relic_entries if not e["reachable"]) == 19, "relic 不可达应为 19 条")
    # 全池 source 分布（4 类模板例外）：generate 60 / template 27
    src = Counter(e["source"] for e in entries)
    req(dict(src) == {"generate": 60, "template": 27},
        f"source 分布应为 generate=60 / template=27（4 类模板例外），实际 {dict(src)!r}")
    tpl_ids = sorted(e["id"] for e in entries if e["source"] == "template")
    exp_tpl_ids = sorted([4] + [e["id"] for e in relic_entries] + [43, 54])
    req(tpl_ids == exp_tpl_ids,
        f"模板直出条目应为 id 4 + 24 relic + 43(mc-burn) + 54(cf-warm)，实际 {tpl_ids!r}")
    req(sum(1 for e in entries if e["reachable"]) == 65,
        "reachable=True 应为 65 条（60 generate + 5 relic），实际 "
        f"{sum(1 for e in entries if e['reachable'])}")
    req(sum(1 for e in entries if not e["reachable"]) == 22,
        "reachable=False 应为 22 条（19 relic + W3 + mc-burn + cf-warm）")


# ---------------------------------------------------------------------------
# 7. CLI：--check / --table / --build 幂等 / --seed 7 / 负向退出码
# ---------------------------------------------------------------------------
def run_cli(args: list[str]) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    return subprocess.run(
        [sys.executable, "tools/stele_pool.py", *args],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
    )


@section
def test_cli(req):
    # 7.1 --check（默认路径）
    r = run_cli(["--check"])
    req(r.returncode == 0, f"--check 应退出码 0，实际 {r.returncode}\nstdout:\n{r.stdout}\nstderr:\n{r.stderr}")
    req("CHECK: PASS" in r.stdout, f"--check 输出应含 CHECK: PASS，实际:\n{r.stdout}")
    req(r.stdout.count("[ok]") == 6, f"--check 应打印 6 个 [ok] 检查，实际 {r.stdout.count('[ok]')}\n{r.stdout}")
    req("87 条 / 60 桶" in r.stdout, f"--check 应打印 87 条 / 60 桶，实际:\n{r.stdout}")
    req("seed=20261229" in r.stdout, f"--check 应打印 seed=20261229，实际:\n{r.stdout}")

    # 7.2 --table
    r = run_cli(["--table"])
    req(r.returncode == 0, f"--table 应退出码 0，实际 {r.returncode}\n{r.stderr}")
    rows = [line for line in r.stdout.splitlines() if re.match(r"^\s*\d+\s+\S+\s+(gen|tpl)\s+[YN]\s+\d+\s+", line)]
    req(len(rows) == EXPECTED_TOTAL, f"--table 应有 87 行，实际 {len(rows)}\n{r.stdout[:600]}")
    req("event_blood_spring" in r.stdout and "此处长眠者，只是路过。" in r.stdout,
        "--table 应输出桶名与首行文本")
    req(any("relic_blood_stone_many" in line and "tpl" in line and " N " in line for line in rows),
        "--table 应标出模板直出且不可达的条目")

    # 7.3 --build 幂等：同 seed 跑两次字节一致，且等于入库文件
    with tempfile.TemporaryDirectory(prefix="stele_pool_test_") as td:
        tmp = Path(td)
        a, b = tmp / "a.json", tmp / "b.json"
        ra = run_cli(["--build", "--seed", str(BASE_SEED), "--output", str(a)])
        rb = run_cli(["--build", "--seed", str(BASE_SEED), "--output", str(b)])
        req(ra.returncode == 0, f"--build 应退出码 0，实际 {ra.returncode}\nstdout:\n{ra.stdout}\nstderr:\n{ra.stderr}")
        req(rb.returncode == 0, f"第二次 --build 应退出码 0，实际 {rb.returncode}\n{rb.stderr}")
        req("BUILD: OK" in ra.stdout, f"--build 输出应含 BUILD: OK，实际:\n{ra.stdout}")
        # 末行含输出路径（a.json vs b.json），统计行必须逐字一致；BUILD: OK 单独核
        req(ra.stdout.splitlines()[:-1] == rb.stdout.splitlines()[:-1],
            "同 seed 两次 --build 的统计输出应完全一致（确定性；末行含输出路径故单独比）")
        req(ra.stdout.splitlines()[-1].startswith("BUILD: OK") and rb.stdout.splitlines()[-1].startswith("BUILD: OK"),
            f"两次 --build 末行都应以 BUILD: OK 开头，实际 {ra.stdout.splitlines()[-1:]!r} / {rb.stdout.splitlines()[-1:]!r}")
        req(a.read_bytes() == b.read_bytes(), "同 seed 两次 --build 输出字节应完全一致（幂等）")
        # 入库文件可能被 Windows 检出转成 CRLF（core.autocrlf），比较时统一行尾：
        # --build 产物自身是 LF；入库文本内容必须与重建产物逐字节一致（去掉环境行尾差异）。
        req(a.read_bytes() == POOL_PATH.read_bytes().replace(b"\r\n", b"\n"),
            "同 seed --build 输出字节应与入库 tools/stele_pool.json 一致（可复现；忽略检出 CRLF）")
        req(json.loads(a.read_text(encoding="utf-8")) == POOL, "重建 JSON 应与入库内容相等")
        # 重建产物自身可过 --check
        rc = run_cli(["--check", "--input", str(a)])
        req(rc.returncode == 0, f"对重建产物 --check 应 PASS，实际 {rc.returncode}\n{rc.stdout}")
        req("CHECK: PASS" in rc.stdout, "重建产物 --check 应输出 CHECK: PASS")

        # 7.4 换 seed：--seed 7 可重建（87 条 / 60 桶）且 --check --seed 7 PASS
        s7 = tmp / "seed7.json"
        r7 = run_cli(["--build", "--seed", "7", "--output", str(s7)])
        req(r7.returncode == 0, f"--build --seed 7 应退出码 0，实际 {r7.returncode}\n{r7.stdout}\n{r7.stderr}")
        doc7 = json.loads(s7.read_text(encoding="utf-8"))
        req(doc7.get("seed") == 7, f"seed 7 产物 seed 应为 7，实际 {doc7.get('seed')!r}")
        req(doc7.get("count") == EXPECTED_TOTAL and len(doc7.get("entries", [])) == EXPECTED_TOTAL,
            "seed 7 产物应 87 条")
        req(list(doc7.get("buckets", {})) == list(POOL["buckets"]), "seed 7 产物应仍覆盖 60 桶同顺序")
        req(doc7 != POOL, "seed 7 产物应与默认 seed 产物不同（不同随机态）")
        rc7 = run_cli(["--check", "--seed", "7", "--input", str(s7)])
        req(rc7.returncode == 0, f"--check --seed 7 应 PASS，实际 {rc7.returncode}\n{rc7.stdout}\n{rc7.stderr}")
        req("CHECK: PASS" in rc7.stdout, "--check --seed 7 输出应含 CHECK: PASS")

        # 7.5 负向：重复文本：--check 必须非 0 退出且定位到重复
        bad = copy.deepcopy(POOL)
        src_e = bad["entries"][0]
        dst_e = bad["entries"][1]
        dst_e["text"] = src_e["text"]
        dst_e["chars"] = len(src_e["text"])
        dst_e["lines"] = src_e["lines"]
        bad_path = tmp / "bad_dup.json"
        bad_path.write_text(json.dumps(bad, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        rbad = run_cli(["--check", "--input", str(bad_path)])
        req(rbad.returncode != 0, "--check 对重复文本应非 0 退出")
        req("CHECK: FAIL" in rbad.stdout, f"--check 负向应输出 CHECK: FAIL:\n{rbad.stdout}")
        req("[FAIL]" in rbad.stdout, "--check 负向应输出 [FAIL] 行")
        req("重复" in rbad.stdout, f"--check 负向应指出 text 重复:\n{rbad.stdout}")


# ---------------------------------------------------------------------------
# 8. 负向变异：validate_pool 必须 FAIL 且能定位
# ---------------------------------------------------------------------------
@section
def test_negative_mutations(req):
    ok, checks = stele_pool.validate_pool(POOL, GAME, BASE_SEED)
    req(ok is True, "基线：validate_pool(POOL) 应为 True")
    req(all(not errs for _, errs in checks), "基线：全部检查项应无错误")

    def mutate(label: str, fn, keyword: str):
        m = copy.deepcopy(POOL)
        fn(m)
        ok2, checks2 = stele_pool.validate_pool(m, GAME, BASE_SEED)
        all_errs = "\n".join(err for _, errs in checks2 for err in errs)
        req(ok2 is False, f"变异[{label}] 应使 validate_pool 返回 False")
        req(keyword in all_errs,
            f"变异[{label}] 的错误应包含关键词 {keyword!r}，实际错误:\n{all_errs[:1200]}")

    # 8.1 重复 text（同步 chars/lines，避免只报字段错）
    def m_dup(m):
        src = m["entries"][0]
        dst = m["entries"][1]
        dst["text"] = src["text"]
        dst["chars"] = len(src["text"])
        dst["lines"] = list(src["lines"])
    mutate("重复文本", m_dup, "重复")

    # 8.2 篡改事件日志：去掉 events → run_log 与合成模板不一致 / 主材消失
    def m_event(m):
        m["entries"][31]["run_log"]["events"] = []
    mutate("事件日志清空", m_event, "run_log")

    # 8.3 relic_many 出现「三件」→ many 约束必须报错（同步 chars/lines，保证先命中 many 规则）
    def m_many(m):
        e = m["entries"][57]
        e["text"] = "拿走一块暗石的地方，记得它。三件。"
        e["chars"] = len(e["text"])
        e["lines"] = stele_pool.split_lines(e["text"])
    mutate("many 含三件", m_many, "many 文本违反")

    # 8.4 lines 篡改：11 字文本硬拆两行
    def m_lines(m):
        m["entries"][0]["lines"] = ["此处长眠者，", "只是路过。"]
    mutate("lines 篡改", m_lines, "lines")

    # 8.5 witness 篡改：可达 relic 的见证 seed 改成 7 → 重放失败
    def m_witness(m):
        m["entries"][55]["witness"] = 7
    mutate("witness 篡改", m_witness, "witness")

    # 8.6 buckets 顺序反转 → 桶顺序/映射失败
    def m_order(m):
        m["buckets"] = dict(reversed(list(m["buckets"].items())))
    mutate("buckets 顺序反转", m_order, "键顺序")

    # 8.7 white 标志篡改
    def m_white(m):
        m["entries"][0]["white"] = False
    mutate("white 标志篡改", m_white, "white")

    # 8.8 fallback 篡改
    def m_fallback(m):
        m["entries"][0]["fallback"] = True
    mutate("fallback 篡改", m_fallback, "fallback")

    # 8.9 chars 篡改
    def m_chars(m):
        m["entries"][0]["chars"] = m["entries"][0]["chars"] + 1
    mutate("chars 篡改", m_chars, "chars")

    # 8.10 不可达模板写成 reachable：witness 缺失 → 可达性/模板校验失败
    def m_reach(m):
        e = m["entries"][58]  # relic_blood_stone_many，不可达
        e["reachable"] = True
        e.pop("reachable_note", None)
        e["witness"] = 0
    mutate("不可达伪标可达", m_reach, "witness")


# ---------------------------------------------------------------------------
# 9. 文档：存在、<=90 行、关键口径齐全
# ---------------------------------------------------------------------------
@section
def test_docs(req):
    req(DOCS_PATH.exists(), f"docs 不存在: {DOCS_PATH}")
    if not DOCS_PATH.exists():
        return
    text = DOCS_PATH.read_text(encoding="utf-8")
    lines = text.splitlines()
    req(1 <= len(lines) <= 90, f"docs 应 <=90 行，实际 {len(lines)} 行")
    req(len(text.strip()) > 800, "docs 内容过短，应包含设计/统计/抽样/限制/命令")
    required = [
        "5/24", "19/24", "直接按 key", "模板直出", "generate()", "mc-burn", "cf-warm",
        "tests/test_stele_pool.py", "tools/stele_pool.py --build", "--check",
        "white", "relic", "最不合适",
    ]
    for kw in required:
        req(kw in text, f"docs 应包含关键内容 {kw!r}")
    req("reachable:false" in text or "reachable=false" in text.lower() or "reachable` 为 `false" in text or "`reachable:false`" in text, 
        "docs 应解释 reachable:false 的含义")
    req("游戏" in text and "generate" in text, "docs 应说明「游戏直选」与「generate 可达」两层")


# ---------------------------------------------------------------------------
# runner
# ---------------------------------------------------------------------------
def main() -> int:
    print("=" * 78)
    print("B2 营地碑林 · 离线碑池测试")
    print(f"池: {POOL_PATH} | 游戏: {GAME_PATH} | 文档: {DOCS_PATH}")
    print("=" * 78)
    passed = 0
    failed = 0
    for name, fn in SECTIONS:
        errs = run_section(fn)
        if errs:
            failed += 1
            print(f"[FAIL] {name} ({len(errs)} 项)")
            for err in errs[:12]:
                for line in str(err).rstrip().splitlines():
                    print(f"       - {line}")
            if len(errs) > 12:
                print(f"       ... 另有 {len(errs) - 12} 项")
        else:
            passed += 1
            print(f"[PASS] {name}")
    print("-" * 78)
    total = passed + failed
    if failed:
        print(f"RESULT: FAIL ({passed}/{total} 节通过，{failed} 节失败)")
        return 1
    print(f"RESULT: PASS ({passed}/{total} 节通过)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
