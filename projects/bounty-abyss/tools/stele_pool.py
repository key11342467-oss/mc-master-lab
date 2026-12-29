#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B2 营地碑林 · 离线碑文池：生成、校验、人审表。

背景：B1 的 `stele.generate(run_log)` 是运行时逐字生成；B2 的 Minecraft 函数做不到，
因此把玩家可能打出的结局离线归成 60 桶 / 87 条短碑文，游戏侧只按事实算桶/条目 id，
石碑文本直接取本池（`tools/stele_pool.json`）。

本模块只 import 复用 `tools/stele.py` 与 `tools/textlint.py`，不修改它们，也不改
`game.json` / `build.py`。事件顺序、遗物顺序、节点 key 全部从 `game.json` 读取；
桶顺序 = `BUCKET_ORDER`（见 `_bucket_order`）。

用法::

    python tools/stele_pool.py --build        # 生成 tools/stele_pool.json（幂等）
    python tools/stele_pool.py --check        # 重校验现有 JSON 全部约束
    python tools/stele_pool.py --table        # 打印 id/bucket/首行/字数，便于人审
    python tools/stele_pool.py --build --seed 123   # 换基础 seed（默认 20261229）

可选的 `--input PATH` / `--output PATH` 只给测试与排查用（默认仓库内路径）。

搜索规则：每条 entry 依次尝试 attempt = 0,1,2,...（上限 MAX_ATTEMPTS=500），
seed = 基础 seed + entry_id*1000 + attempt；采用第一个满足该条全部约束的 seed。
约束：日志静态主材对上桶、generate fallback=False、white 对桶、chosen lint 通过、
text 无 `{}` 残留、lines 规则（≤16 字一行，2 行内切分）、全池 text 唯一、桶专属文本
规则（death/abandon 含「第 N 幕」、boss 含「第三个尽头」、avoid 含落点、event 命中所选
选项的专属图、relic_many 无「件」/无数字计数、white 前 3 条按 W1→W2→W4 定序）。
另加质量过滤（不改变桶/条数）：死亡/弃局/首领/回避/商店/节点桶排除「矛盾主语」态里
与事实冲突的句子（如 death 的「它还在走」、boss 的「它没有走到」、rest 的「它还在火边」）；
事件两条补充语义约束（lost_chest#1 取「旧箱子空了，锁掉在地上。」而非「里面空了」，
dice_gamble#2 取「它输了一把，钱换了主人。」而非「骰子记得那一把的响。」）。

模板直出（`source:"template"`）四处例外，均有实测原因，见 docs：
  1) white 第 4 条 = W3：白碑从 4 模板抽 3 条取 CJK 最短，W3(13 字) 永不被选；
  2) 24 条 relic：generate 只可能产出 15 种文本（含 9 种「X件旧物」），且长名 r 的
     rl-take 恒输给计数句，无法 24 条互异；改用 rl-take 三态模板原文（_1 有主语 /
     _2 无主语 / many 他者主语），其中仅 5 个短名 key 的 _1 是 generate 可达 chosen
     （有主语态 rl-take 最短；echo_bell 与计数句同为 13 字靠 tiebreak）。短名键的
     `_2`/`_many` 在**有主语态**同样会选 rl-take，但产出的是 `_1` 的有主语句（同文，
     非本桶模板）；目标态（无主语/他者主语）与长名键任何态下 rl-take 都不占优；
  3) event_mist_chest 第 2 条（选项 2「点燃迷雾」）= mc-burn：同态下 generic 图
     mc-fog 恒更短，generate 永不选 mc-burn；模板原文语义才与选项一致；
  4) event_campfire 第 1 条（选项 1「烤火」）= cf-warm 有主语：同态下 generic 图
     cf-glow 更短（有主语 10>8 字；无主语 9>8；他者主语 11>8），generate 只在
     矛盾主语态（11<12）选中 cf-warm，产出的是自相矛盾句；该句未被 lint 拦截，
     本池不采用，模板直出有主语句「它多坐了一会儿，火没熄。」。其余 22 条 event
     （10 个事件各 2 条 + mist#1 + campfire#2）均要求命中选项专属图。

每条 entry 在契约字段之外附带审计字段：`source`、`image`、`option`/`branch`（事件）、
`template_id`/`template_state`（模板直出）、`reachable`（是否有 generate 见证 seed
产出逐字相同的 chosen）、`witness`（可达时的见证 seed；generate 条目即自身 seed）、
`reachable_note`（不可达原因）、`seed`、`attempt`、`run_log`。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

TOOLS = Path(__file__).resolve().parent
PROJECT = TOOLS.parent
GAME_PATH = PROJECT / "game.json"
POOL_PATH = TOOLS / "stele_pool.json"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import stele  # noqa: E402
import textlint  # noqa: E402

SCHEMA = 1
DEFAULT_SEED = 20261229
BASE_SEED = DEFAULT_SEED
MAX_ATTEMPTS = 500
MAX_TEXT_LEN = 30
MAX_LINE_LEN = 16
WITNESS_LIMIT = 2000
PUNCT_BREAK = set("。；！？，、")
WHITE_TEMPLATE_INDEX = 2  # 0-based：W3「此处长眠者，路过此地，未留一字。」（第 3 个模板；W4 在 index 3）
RELIC_SUFFIX_K = {"1": 1, "2": 2, "many": 3}
RELIC_TEMPLATE_STATE = {"1": "有主语", "2": "无主语", "many": "他者主语"}
SUBJECT_STATES = ("有主语", "无主语", "矛盾主语", "他者主语")
BOSS_KEYS = ("a1", "a2", "a3")
SHOP_PLAN = {1: ("relic", 18), 2: ("card", 12)}
NODE_BUCKETS = ("fight", "elite", "rest")
EXPECTED_NODE_KEYS = ("fight", "elite", "rest", "event", "shop")

# 每事件 2 条 event_ 条目：(选项序号, 取值分支)。"effects" = 非 chance 选项的 effects；
# "success"/"fail" = chance 选项的真实结果分支。
# 选型：entry1=选项 1、entry2=选项 2；chance 选项尽量取 success（真实可得结果）；
# 特例 dice_gamble：两个选项 success 都映射同一图 dg-six，故第 2 条取选项 2 的 fail，
# 两条分别覆盖「押中 / 押输」；mist_chest 第 2 条走模板 mc-burn（见上）。
EVENT_ENTRY_PLAN = {
    "blood_spring": ((1, "effects"), (2, "effects")),
    "lost_chest": ((1, "success"), (2, "effects")),
    "dice_gamble": ((1, "success"), (2, "fail")),
    "altar": ((1, "effects"), (2, "effects")),
    "wounded": ((1, "effects"), (2, "effects")),
    "mist_chest": ((1, "success"), (2, "effects")),
    "stone_tablet": ((1, "success"), (2, "effects")),
    "bounty_note": ((1, "effects"), (2, "success")),
    "veteran_relic": ((1, "effects"), (2, "effects")),
    "abyss_echo": ((1, "success"), (2, "effects")),
    "thorn_gate": ((1, "effects"), (2, "effects")),
    "campfire": ((1, "effects"), (2, "effects")),
}

# 质量过滤 1：非事件桶禁用「矛盾主语」态里与事实冲突的句子（模板原文见 stele.py）。
# 只剔除矛盾态，各桶仍剩 ≥7 条可用句；不改变桶/条数/契约。
PARADOX_FORBID = {
    "death": ("它还在走", "它还在往前走", "风还在吹"),
    "abandon": ("它还在走", "它还在那条路上", "它已经进去了", "它没有回头"),
    "boss": ("它没有走到", "它没有坐下", "又站在门外", "尽头还在前面",
             "已经坐过了", "还在走"),
    "avoid": ("它还停在那里", "它还在那里", "它已经拿走了", "它还在往前"),
    "shop": ("它什么也没有买", "钱袋没有轻", "它什么也没有拿"),
    "rest": ("它还在火边", "余烬还是冷的", "它没有坐过"),
    "fight": ("它还没有停", "它还在原地", "它们还拦在那里"),
    "elite": ("旗还立着", "埋伏的还在那里", "那道影子还在"),
}

# 质量过滤 2：事件两条的补充语义约束（仅这两条；其余事件保持「专属图 + 无矛盾」即可）。
# any = 至少含一个；none = 不得含。理由见 docs：
#   lost_chest#1：选项 1 成功拿到 15 金 1 印记，明确「旧箱子空了」；排除「里面空了」（像空箱）。
#   dice_gamble#2：选项 2 押输 -5 金，明确「钱换了主人」；排除「骰子记得那一把的响」。
EVENT_TEXT_RULES = {
    ("lost_chest", 1): {"any": ("旧箱子空了",), "none": ("锁还锁着",)},
    ("dice_gamble", 2): {"any": ("钱换了主人", "输了一把")},
}


class PoolError(Exception):
    """池构建/校验失败（非 0 退出）。"""


def ensure(cond: bool, msg: str) -> None:
    if not cond:
        raise PoolError(msg)


# ---------------------------------------------------------------------------
# game.json / 桶结构
# ---------------------------------------------------------------------------

def _enrich_raw(raw: dict[str, Any]) -> dict[str, Any]:
    """把 game.json 原始结构整理成按 key 索引的视图（load_game 与 _coerce_game 共用）。

    B2 碑文池只覆盖基线 12 事件 / 8 遗物（stele.EVENT_KEYS / stele.RELIC_KEYS）：
    C3 新增的事件 13..20 / 遗物 9..20 尚未扩碑文池，这里过滤掉，池契约保持 60 桶 87 条；
    all_event_keys / all_relic_keys 保留完整列表供一致性检查确认基线 key 仍在 game.json 里。
    """
    all_events = raw["events"]
    all_relics = raw["relics"]
    ev_keys = set(stele.EVENT_KEYS)
    rel_keys = set(stele.RELIC_KEYS)
    events_raw = [e for e in all_events if e["key"] in ev_keys]
    relics_raw = [r for r in all_relics if r["key"] in rel_keys]
    nodes_raw = raw["routes"]["nodes"]
    return {
        "raw": raw,
        "events": {e["key"]: e for e in events_raw},
        "events_raw": events_raw,
        "relics": {r["key"]: r for r in relics_raw},
        "relics_raw": relics_raw,
        "all_event_keys": tuple(e["key"] for e in all_events),
        "all_relic_keys": tuple(r["key"] for r in all_relics),
        "nodes_raw": nodes_raw,
        "event_keys": tuple(e["key"] for e in events_raw),
        "relic_keys": tuple(r["key"] for r in relics_raw),
        "node_keys": tuple(n["key"] for n in nodes_raw),
    }


def load_game(path: Path | str = GAME_PATH) -> dict[str, Any]:
    """读 game.json；桶顺序、事件/遗物/节点 key 全部以它为准（不硬编码顺序）。"""
    return _enrich_raw(json.loads(Path(path).read_text(encoding="utf-8")))


def _coerce_game(game: dict[str, Any] | None) -> dict[str, Any]:
    """接受 load_game() 视图或 game.json 原始结构（raw），统一成内部视图。"""
    if game is None:
        return _GAME
    if "event_keys" in game:
        return game
    if isinstance(game.get("events"), list) and isinstance(game.get("relics"), list):
        return _enrich_raw(game)
    raise PoolError("game 参数既不是 load_game() 视图，也不是 game.json 原始结构")


def _bucket_order(game: dict[str, Any]) -> list[str]:
    order = ["white"]
    order += [f"death_{n}" for n in (1, 2, 3)]
    order += [f"abandon_{n}" for n in (1, 2, 3)]
    order += ["boss"]
    order += [f"avoid_{k}" for k in game["event_keys"]]
    order += [f"event_{k}" for k in game["event_keys"]]
    for k in game["relic_keys"]:
        order += [f"relic_{k}_1", f"relic_{k}_2", f"relic_{k}_many"]
    order += ["shop", "elite", "rest", "fight"]
    return order


def bucket_size(bucket: str) -> int:
    if bucket == "white":
        return 4
    if bucket == "boss":
        return 3
    if bucket in ("shop", "elite", "rest", "fight"):
        return 2
    if bucket.startswith("avoid_"):
        return 1
    if bucket.startswith("event_"):
        return 2
    if bucket.startswith("relic_"):
        return 1
    if re.fullmatch(r"(death|abandon)_[123]", bucket):
        return 2
    raise PoolError(f"未知桶名: {bucket!r}")


def plan_entries(game: dict[str, Any]) -> list[dict[str, Any]]:
    plan: list[dict[str, Any]] = []
    for bucket in _bucket_order(game):
        for i in range(1, bucket_size(bucket) + 1):
            plan.append({"id": len(plan) + 1, "bucket": bucket, "i": i})
    return plan


def validate_game_consistency(game: dict[str, Any]) -> None:
    """game.json 必须与 stele.py 的 12 事件 / 8 遗物 / 5 节点对得上，且池覆盖完整。

    接受 load_game() 视图或 game.json 原始结构。
    """
    game = _coerce_game(game)
    ev = list(game["event_keys"])
    rel = list(game["relic_keys"])
    all_ev = set(game.get("all_event_keys", ev))
    all_rel = set(game.get("all_relic_keys", rel))
    nodes = list(game["node_keys"])
    ensure(len(ev) == 12 and set(ev) == set(stele.EVENT_KEYS) and set(stele.EVENT_KEYS) <= all_ev,
           f"game.json 事件 key 与 stele.EVENT_KEYS 不一致：{ev} vs {list(stele.EVENT_KEYS)}")
    ensure(len(rel) == 8 and set(rel) == set(stele.RELIC_KEYS) and set(stele.RELIC_KEYS) <= all_rel,
           f"game.json 遗物 key 与 stele.RELIC_KEYS 不一致：{rel} vs {list(stele.RELIC_KEYS)}")
    ensure(len(nodes) == 5 and set(nodes) == set(EXPECTED_NODE_KEYS),
           f"game.json routes.nodes key 应为 {list(EXPECTED_NODE_KEYS)}，实际 {nodes}")
    ensure(set(EVENT_ENTRY_PLAN) == set(ev),
           f"EVENT_ENTRY_PLAN 未覆盖全部事件：缺 {sorted(set(ev) - set(EVENT_ENTRY_PLAN))}，"
           f"多 {sorted(set(EVENT_ENTRY_PLAN) - set(ev))}")
    for key in ev:
        ev_raw = game["events"][key]
        opts = ev_raw["options"]
        ensure(len(opts) == 3, f"事件 {key} 应有 3 个选项，实际 {len(opts)}")
        avoid_event_spec(key, game)  # 回避项由 _is_avoidance/AVOID_LABELS 自动判定，必须唯一
        for k2 in ("event", "avoid"):
            bucket = f"{k2}_{key}"
            ensure(bucket in _bucket_order(game), f"缺桶 {bucket}")
    order = _bucket_order(game)
    ensure(len(order) == 60, f"桶数应为 60，实际 {len(order)}")
    ensure(len(set(order)) == len(order), "BUCKET_ORDER 有重复桶名")
    plan = plan_entries(game)
    ensure(len(plan) == 87, f"条目数应为 87，实际 {len(plan)}")
    ensure([p["id"] for p in plan] == list(range(1, 88)), "条目 id 应为 1..87 连续")
    ensure(len(set(p["bucket"] for p in plan)) == 60, "plan 未覆盖 60 桶")


_GAME = load_game()
EVENT_KEYS = _GAME["event_keys"]
RELIC_KEYS = _GAME["relic_keys"]
NODE_KEYS = _GAME["node_keys"]
BUCKET_ORDER = _bucket_order(_GAME)
BUCKET_SIZES = {b: bucket_size(b) for b in BUCKET_ORDER}
ENTRY_PLAN = plan_entries(_GAME)


# ---------------------------------------------------------------------------
# 桶名解析 / 事件选项读取
# ---------------------------------------------------------------------------

def parse_bucket(bucket: str, game: dict[str, Any] | None = None) -> dict[str, Any]:
    game = _coerce_game(game)
    if bucket == "white":
        return {"kind": "white"}
    m = re.fullmatch(r"(death|abandon)_([123])", bucket)
    if m:
        return {"kind": m.group(1), "act": int(m.group(2))}
    if bucket == "boss":
        return {"kind": "boss"}
    if bucket == "shop":
        return {"kind": "shop"}
    if bucket in NODE_BUCKETS:
        return {"kind": "node", "node": bucket}
    if bucket.startswith("avoid_"):
        key = bucket[len("avoid_"):]
        ensure(key in game["events"], f"未知事件 key: {key!r}（桶 {bucket}）")
        return {"kind": "avoid", "key": key}
    if bucket.startswith("event_"):
        key = bucket[len("event_"):]
        ensure(key in game["events"], f"未知事件 key: {key!r}（桶 {bucket}）")
        return {"kind": "event", "key": key}
    m = re.fullmatch(r"relic_(.+)_(1|2|many)", bucket)
    if m:
        key = m.group(1)
        ensure(key in game["relics"], f"未知遗物 key: {key!r}（桶 {bucket}）")
        return {"kind": "relic", "key": key, "suffix": m.group(2)}
    raise PoolError(f"未知桶名: {bucket!r}")


def avoid_event_spec(key: str, game: dict[str, Any]) -> dict[str, Any]:
    """按 stele._is_avoidance + AVOID_LABELS 自动找事件的回避项（唯一）。"""
    ev = game["events"][key]
    found: list[tuple[int, str]] = []
    for idx, o in enumerate(ev["options"], 1):
        eff = o.get("effects")
        eff = eff if isinstance(eff, dict) else {}
        probe = {"option": idx, "option_label": o.get("label", ""), "effects": eff}
        if not stele._clean_effects(eff) and stele._is_avoidance(probe):
            found.append((idx, o["label"]))
    ensure(len(found) == 1, f"事件 {key} 的回避项应恰好 1 个（按 _is_avoidance 判定），实际 {found}")
    return {"key": key, "option": found[0][0], "option_label": found[0][1], "effects": {}}


def event_branch_effects(option: dict[str, Any], branch: str, tag: str) -> dict[str, Any]:
    if branch == "effects":
        eff = option.get("effects")
        ensure(isinstance(eff, dict) and bool(stele._clean_effects(eff)),
               f"{tag}: 选项 {option.get('label')!r} 的 effects 为空/非对象，不能作为 event 选项")
        return dict(eff)
    ensure(branch in ("success", "fail"), f"{tag}: 未知分支 {branch!r}")
    eff = option.get(branch)
    ensure(isinstance(eff, dict) and stele._clean_effects(eff),
           f"{tag}: 选项 {option.get('label')!r} 缺 {branch} 分支效果")
    inferred = stele._infer_result(stele._clean_effects(eff))
    ensure(inferred == branch,
           f"{tag}: {branch} 分支 effects={eff} 被 _infer_result 判为 {inferred!r}，分支名不符")
    return dict(eff)


def event_entry_spec(key: str, i: int, game: dict[str, Any]) -> dict[str, Any]:
    """event_<key> 第 i 条（1-based）的选项/分支/效果；静态校验用。"""
    ev = game["events"][key]
    opt, branch = EVENT_ENTRY_PLAN[key][i - 1]
    opts = ev["options"]
    ensure(1 <= opt <= len(opts), f"event_{key}#{i}: 选项 {opt} 越界")
    option = opts[opt - 1]
    label = option["label"]
    eff = event_branch_effects(option, branch, f"event_{key}#{i}")
    probe = {"option": opt, "option_label": label, "effects": eff}
    ensure(not stele._is_avoidance(probe), f"event_{key}#{i}: 选项 {opt}（{label}）被判定为回避项，不能进 event 桶")
    ensure(stele._clean_effects(eff), f"event_{key}#{i}: 选项 {opt}（{label}）效果为空")
    return {"key": key, "option": opt, "option_label": label, "branch": branch, "effects": eff}


def event_expected_images(key: str, option: int, branch: str, game: dict[str, Any]) -> list[str]:
    """给定事件/选项/分支，返回应命中的专属图 id 列表（不含 generic），与 stele 的 when 规则一致。"""
    ev = game["events"][key]
    o = ev["options"][option - 1]
    eff = o["effects"] if branch == "effects" else o[branch]
    clean = stele._clean_effects(eff)
    result = stele._infer_result(clean)
    out: list[str] = []
    for im in stele.CATEGORIES[key]["images"]:
        if im.get("generic"):
            continue
        when = im.get("when") or {}
        if when.get("opt") in (None, 0, option) and when.get("result", "any") in ("any", result):
            out.append(im["id"])
    ensure(out, f"{key} 选项 {option}/{branch} 未匹配到任何专属图（effects={eff} result={result}）")
    return out


# ---------------------------------------------------------------------------
# 合成 run_log
# ---------------------------------------------------------------------------

def make_run_log(bucket: str, i: int, seed: int = 0, game: dict[str, Any] | None = None) -> dict[str, Any]:
    """按桶合成一条最小 run_log（除 seed 外与搜索尝试无关；run_id 固定）。"""
    game = _coerce_game(game)
    spec = parse_bucket(bucket, game)
    log: dict[str, Any] = {"run_id": f"pool-{bucket}-{i}", "seed": int(seed)}
    kind = spec["kind"]
    if kind == "white":
        log.update(outcome="abandon", finished_act=1, finished_stage=1)
    elif kind == "death":
        n = spec["act"]
        log.update(outcome="defeat", finished_act=n, finished_stage=2)
    elif kind == "abandon":
        n = spec["act"]
        log.update(outcome="abandon", finished_act=n, finished_stage=2,
                   aborted=[{"kind": "abandon", "act": n, "stage": 2}])
    elif kind == "boss":
        log.update(outcome="victory", finished_act=3, finished_stage=3, bosses=list(BOSS_KEYS))
    elif kind == "avoid":
        av = avoid_event_spec(spec["key"], game)
        log.update(outcome="abandon", finished_act=1, finished_stage=2,
                   events=[{"key": spec["key"], "option": av["option"],
                            "option_label": av["option_label"], "effects": {}}])
    elif kind == "event":
        es = event_entry_spec(spec["key"], i, game)
        log.update(outcome="abandon", finished_act=1, finished_stage=2,
                   events=[{"key": spec["key"], "option": es["option"],
                            "option_label": es["option_label"], "effects": dict(es["effects"])}])
    elif kind == "relic":
        key, suffix = spec["key"], spec["suffix"]
        keys = list(game["relic_keys"])
        pos = keys.index(key)
        nxt = [keys[(pos + 1) % len(keys)], keys[(pos + 2) % len(keys)]]
        if suffix == "1":
            relics = [key]
        elif suffix == "2":
            relics = [nxt[0], key]
        else:
            relics = [nxt[0], nxt[1], key]
        log.update(outcome="abandon", finished_act=1, finished_stage=2, relics=relics)
    elif kind == "shop":
        item, gold = SHOP_PLAN[i]
        log.update(outcome="abandon", finished_act=1, finished_stage=2,
                   shop=[{"item": item, "gold": gold}])
    elif kind == "node":
        log.update(outcome="abandon", finished_act=1, finished_stage=2,
                   routes=[{"act": 1, "node": spec["node"]}])
    else:  # pragma: no cover
        raise PoolError(f"未实现的桶类型: {kind}")
    return log


# ---------------------------------------------------------------------------
# 模板直出（例外）与可达性
# ---------------------------------------------------------------------------

def _find_witness(bucket: str, i: int, text: str, game: dict[str, Any], limit: int = WITNESS_LIMIT) -> int | None:
    """找最小见证 seed：同桶同 run_id 的合成日志在 generate 下 chosen.text 逐字等于 text。"""
    for w in range(limit):
        log = make_run_log(bucket, i, seed=w, game=game)
        res = stele.generate(log, seed=w)
        if not res["fallback"] and res["chosen"]["text"] == text:
            return w
    return None


def _white_template_plan(bucket: str, i: int, game: dict[str, Any]) -> dict[str, Any]:
    text = stele.WHITE_TEMPLATES[WHITE_TEMPLATE_INDEX]["text"]
    lens = [textlint.count_cjk(t["text"]) for t in stele.WHITE_TEMPLATES]
    others = sorted(l for j, l in enumerate(lens) if j != WHITE_TEMPLATE_INDEX)
    # 4 抽 3；W3 被选需在某个含它的 3 抽里不输给另两条 → 需 <= 其余三条中第二小者（可挑最大的两条搭伙）
    reach = lens[WHITE_TEMPLATE_INDEX] <= others[1]
    witness = None
    if reach:
        witness = _find_witness(bucket, i, text, game)
        ensure(witness is not None, f"{bucket}#{i}: 白碑可达性分析为真但未找到见证 seed")
        note = ""
    else:
        note = (f"白碑从 4 模板抽 3 条后取 CJK 最短：W3 {lens[2]} 字，其余 W1/W2/W4 为 "
                f"{lens[0]}/{lens[1]}/{lens[3]} 字；任意含 W3 的 3 抽都含更短模板，generate 永不选 W3")
    return {"kind": "white", "template_id": "white-4", "template_state": None, "image": None,
            "text": text, "reachable": reach, "witness": witness, "reachable_note": note}


def _relic_template_plan(bucket: str, i: int, spec: dict[str, Any], game: dict[str, Any]) -> dict[str, Any]:
    key, suffix = spec["key"], spec["suffix"]
    state = RELIC_TEMPLATE_STATE[suffix]
    k = RELIC_SUFFIX_K[suffix]
    r = stele.RELIC_WORLD[key]
    slots = {"r": r, "k": k}
    text = stele.render_image("relic", "rl-take", state, slots)
    all_lens = {
        st: {im: textlint.count_cjk(stele.render_image("relic", im, st, slots))
             for im in ("rl-take", "rl-count", "rl-empty")}
        for st in SUBJECT_STATES
    }
    lens = all_lens[state]
    reach = lens["rl-take"] <= min(lens["rl-count"], lens["rl-empty"])
    witness = None
    note = ""
    if reach:
        witness = _find_witness(bucket, i, text, game)
        ensure(witness is not None, f"{bucket}#{i}: relic 可达性分析为真但未找到见证 seed")
    else:
        # 其余态里 rl-take 能赢的（仅短名键的有主语态）：产出的是 _1 的有主语句，不是本桶文本
        others_win = [st for st in SUBJECT_STATES
                      if st != state and all_lens[st]["rl-take"] <= min(all_lens[st]["rl-count"], all_lens[st]["rl-empty"])]
        one_text = stele.render_image("relic", "rl-take", "有主语", slots)
        if others_win:
            ensure(state != "有主语", f"{bucket}#{i}: 非有主语态却存在其他获胜态 {others_win}")
            note = (f"目标态「{state}」：rl-take {lens['rl-take']} 字 > 旧物句 {lens['rl-count']}/{lens['rl-empty']} 字，"
                    f"该态 generate 恒选旧物句，不产出本桶模板；"
                    f"其他态（{'、'.join(others_win)}）会选中 rl-take，但产出的是「{one_text}」"
                    f"（与 relic_{key}_1 同文，{all_lens['有主语']['rl-take']} 字），仍不是本桶文本")
        elif state == "有主语":
            rest_lens = "；".join(
                f"{st} {all_lens[st]['rl-take']}>{min(all_lens[st]['rl-count'], all_lens[st]['rl-empty'])}"
                for st in SUBJECT_STATES if st != state)
            note = (f"长名 r 的 rl-take 有主语 {lens['rl-take']} 字 > 计数句 {lens['rl-count']} 字；"
                    f"其余态亦不占优（{rest_lens}），rl-take 在任何态都不会被 generate 选中")
        else:
            note = (f"目标态「{state}」：rl-take {lens['rl-take']} 字 > 旧物句 {lens['rl-count']}/{lens['rl-empty']} 字；"
                    "其余态 rl-take 亦不占优，generate 恒选旧物句，rl-take 从未被选中")
    return {"kind": "relic", "template_id": "rl-take", "template_state": state, "image": "rl-take",
            "text": text, "reachable": reach, "witness": witness, "reachable_note": note}


def _mist_template_plan(bucket: str, i: int, game: dict[str, Any]) -> dict[str, Any]:
    text = stele.render_image("mist_chest", "mc-burn", "无主语", {"act": 1})
    pairs: list[tuple[bool, str]] = []
    for st in SUBJECT_STATES:
        b = textlint.count_cjk(stele.render_image("mist_chest", "mc-burn", st, {"act": 1}))
        f = textlint.count_cjk(stele.render_image("mist_chest", "mc-fog", st, {"act": 1}))
        pairs.append((b <= f, f"{st} {b}>{f}"))
    reach = any(ok for ok, _ in pairs)
    witness = None
    if reach:
        witness = _find_witness(bucket, i, text, game)
        ensure(witness is not None, f"{bucket}#{i}: mc-burn 可达性分析为真但未找到见证 seed")
        note = ""
    else:
        note = ("同态 generic 图 mc-fog 恒更短（" + "；".join(s for _, s in pairs)
                + "），事件类取最短候选，generate 永不选 mc-burn")
    return {"kind": "event", "template_id": "mc-burn", "template_state": "无主语", "image": "mc-burn",
            "text": text, "reachable": reach, "witness": witness, "reachable_note": note}


def _campfire_template_plan(bucket: str, i: int, game: dict[str, Any]) -> dict[str, Any]:
    state = "有主语"
    text = stele.render_image("campfire", "cf-warm", state, {"act": 1})
    pairs: list[tuple[str, int, int]] = []
    for st in SUBJECT_STATES:
        w = textlint.count_cjk(stele.render_image("campfire", "cf-warm", st, {"act": 1}))
        g = textlint.count_cjk(stele.render_image("campfire", "cf-glow", st, {"act": 1}))
        pairs.append((st, w, g))
    w_sub = next(w for st, w, _ in pairs if st == state)
    g_sub = next(g for st, _, g in pairs if st == state)
    witness = None
    reach = False
    if w_sub <= g_sub:
        witness = _find_witness(bucket, i, text, game)
        reach = witness is not None
    if reach:
        note = ""
    else:
        detail = "；".join(f"{st} {w}>{g}" for st, w, g in pairs)
        note = ("与 generic 图 cf-glow 的态长比较：" + detail + "；"
                "generate 唯一会选 cf-warm 的是矛盾主语态，产出的是自相矛盾句"
                "「火没熄。它来过。它没有来过。」，本池不采用该态句；"
                "有主语态下 cf-glow 更短，generate 不会产出有主语句，故模板直出有主语句")
    return {"kind": "event", "template_id": "cf-warm", "template_state": state, "image": "cf-warm",
            "text": text, "reachable": reach, "witness": witness, "reachable_note": note}


def template_plan(bucket: str, i: int, game: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """模板直出条目计划；非模板条目返回 None。可达性用「态长比较」解析判定，可达者搜见证 seed。"""
    game = _coerce_game(game)
    spec = parse_bucket(bucket, game)
    if spec["kind"] == "white" and i == 4:
        return _white_template_plan(bucket, i, game)
    if spec["kind"] == "relic":
        return _relic_template_plan(bucket, i, spec, game)
    if spec["kind"] == "event" and spec["key"] == "mist_chest" and i == 2:
        return _mist_template_plan(bucket, i, game)
    if spec["kind"] == "event" and spec["key"] == "campfire" and i == 1:
        return _campfire_template_plan(bucket, i, game)
    return None


def _validate_template_plan(bucket: str, i: int, plan: dict[str, Any], game: dict[str, Any]) -> None:
    """检查模板直出计划与桶/游戏数据一致（防止 game.json 变更后静默失配）。"""
    spec = parse_bucket(bucket, game)
    kind = spec["kind"]
    if kind == "white":
        ensure(plan["text"] == stele.WHITE_TEMPLATES[WHITE_TEMPLATE_INDEX]["text"], "白碑模板原文不符")
    elif kind == "relic":
        ensure(plan["image"] == "rl-take", "relic 模板图应为 rl-take")
        ensure(RELIC_TEMPLATE_STATE[spec["suffix"]] == plan["template_state"],
               f"{bucket}#{i}: 模板主语态应为 {RELIC_TEMPLATE_STATE[spec['suffix']]}")
        free_ids = [im["id"] for im in stele.CATEGORIES["relic"]["images"]]
        ensure("rl-take" in free_ids, "relic 分类缺 rl-take 图")
    elif kind == "event" and spec["key"] == "mist_chest":
        es = event_entry_spec("mist_chest", 2, game)
        imgs = event_expected_images("mist_chest", es["option"], es["branch"], game)
        ensure(plan["image"] in imgs, f"{bucket}#{i}: 模板图 {plan['image']} 不在选项专属图 {imgs} 中")
        ensure(plan["text"] == stele.render_image("mist_chest", "mc-burn", "无主语", {"act": 1}),
               "mc-burn 模板原文不符")
    elif kind == "event" and spec["key"] == "campfire":
        es = event_entry_spec("campfire", 1, game)
        imgs = event_expected_images("campfire", es["option"], es["branch"], game)
        ensure(plan["image"] in imgs, f"{bucket}#{i}: 模板图 {plan['image']} 不在选项专属图 {imgs} 中")
        ensure(plan["text"] == stele.render_image("campfire", "cf-warm", "有主语", {"act": 1}),
               "cf-warm 模板原文不符")
    else:  # pragma: no cover
        raise PoolError(f"{bucket}#{i}: 未登记的模板直出条目")


# ---------------------------------------------------------------------------
# 文本规则
# ---------------------------------------------------------------------------

def split_lines(text: str) -> list[str] | None:
    """显示换行：len<=16 → 1 行；否则在标点（。；！？，、——）后选切点，使两行都 ≤16、
    且尽量均衡（先最小化较长行，再最小化两行差，再取更早切点）；无合法切点返回 None。"""
    n = len(text)
    if n <= MAX_LINE_LEN:
        return [text]
    cuts: list[int] = []
    idx = 0
    while idx < n:
        ch = text[idx]
        if ch in PUNCT_BREAK:
            if 0 < idx + 1 < n:
                cuts.append(idx + 1)
        elif ch == "—" and idx + 1 < n and text[idx + 1] == "—":
            if 0 < idx + 2 < n:
                cuts.append(idx + 2)
            idx += 1
        idx += 1
    best: tuple[tuple[int, int, int], list[str]] | None = None
    for j in sorted(set(cuts)):
        left, right = text[:j], text[j:]
        if len(left) > MAX_LINE_LEN or len(right) > MAX_LINE_LEN:
            continue
        key = (max(len(left), len(right)), abs(len(left) - len(right)), j)
        if best is None or key < best[0]:
            best = (key, [left, right])
    return best[1] if best is not None else None


def many_cost_ok(text: str) -> bool:
    """relic_many：不得出现「件」、阿拉伯数字、中文数字+件/个（如「三件」「两个」）。"""
    if "件" in text:
        return False
    if re.search(r"\d", text):
        return False
    if re.search(r"[零一二两三四五六七八九十百千]+(?:件|个)", text):
        return False
    return True


def _white_generated_targets() -> list[str]:
    return [t["text"] for idx, t in enumerate(stele.WHITE_TEMPLATES) if idx != WHITE_TEMPLATE_INDEX]


WHITE_GENERATED_TEXTS = _white_generated_targets()  # [W1, W2, W4]，与 white 前 3 条 id 对齐


# ---------------------------------------------------------------------------
# 静态日志校验（与 seed 无关）
# ---------------------------------------------------------------------------

def _primary_of(mats: dict[str, Any]):
    if mats["aborts"]:
        return min(mats["aborts"], key=lambda m: (-m.priority, m.order)), "abort"
    if mats["cons_all"]:
        return max(mats["cons_all"], key=lambda m: (m.priority, m.order)), "consequence"
    return None, None


def static_check(bucket: str, i: int, run_log: dict[str, Any], game: dict[str, Any] | None = None) -> dict[str, Any]:
    """校验一条合成日志的静态事实（主材/桶对齐），返回规范化日志与材料。"""
    game = _coerce_game(game)
    tag = f"{bucket}#{i}"
    spec = parse_bucket(bucket, game)
    try:
        norm = stele.validate_run_log(run_log)
    except Exception as ex:
        raise PoolError(f"{tag}: run_log 校验失败：{ex}") from ex
    ensure(norm["run_id"] == f"pool-{bucket}-{i}", f"{tag}: run_id 应为 pool-{bucket}-{i}，实际 {norm['run_id']!r}")
    mats = stele.extract_materials(norm)
    allm = mats["aborts"] + mats["cons_all"]
    for m in allm:
        ensure(m.category != "unknown" and not m.untranslatable,
               f"{tag}: 混入未知/不可译材料 category={m.category} tag={m.tag}")
    primary, role = _primary_of(mats)
    kind = spec["kind"]

    def need(cond: bool, msg: str) -> None:
        ensure(cond, f"{tag}: {msg}")

    if kind == "white":
        need(not mats["aborts"] and not mats["cons_all"],
             f"白碑日志不得含任何材料（aborts={len(mats['aborts'])}, cons={len(mats['cons_all'])}）")
        need(norm["outcome"] != "defeat", f"白碑日志 outcome 不能是 defeat（实际 {norm['outcome']}）")
    elif kind in ("death", "abandon"):
        need(len(mats["aborts"]) == 1 and not mats["cons_all"],
             f"应只有 1 个中止材料（aborts={len(mats['aborts'])}, cons={len(mats['cons_all'])}）")
        need(primary is not None and primary.category == kind and primary.role == "abort",
             f"主材应为 {kind}/abort，实际 {getattr(primary, 'category', None)}/{getattr(primary, 'role', None)}")
        need(primary.slots.get("act") == spec["act"],
             f"主材 act 应为 {spec['act']}，实际 {primary.slots.get('act')!r}")
        need(norm["outcome"] == ("defeat" if kind == "death" else "abandon"),
             f"outcome 应为 {'defeat' if kind == 'death' else 'abandon'}，实际 {norm['outcome']!r}")
    elif kind == "boss":
        need(not mats["aborts"] and len(mats["cons_all"]) == 1,
             f"应只有 1 个 boss 后果（aborts={len(mats['aborts'])}, cons={len(mats['cons_all'])}）")
        need(primary is not None and primary.category == "boss" and primary.role == "consequence",
             f"主材应为 boss/consequence，实际 {getattr(primary, 'category', None)}/{getattr(primary, 'role', None)}")
        need(primary.slots.get("act") == 3, f"boss 主材 act 应为 3，实际 {primary.slots.get('act')!r}")
        need(norm["outcome"] == "victory", f"boss 日志 outcome 应为 victory，实际 {norm['outcome']!r}")
    elif kind == "avoid":
        at = stele.EVENT_AT[spec["key"]]
        need(not mats["cons_all"] and len(mats["aborts"]) == 1,
             f"回避日志应只有 1 个中止材料（aborts={len(mats['aborts'])}, cons={len(mats['cons_all'])}）")
        need(primary is not None and primary.category == "avoid" and primary.role == "abort",
             f"主材应为 avoid/abort，实际 {getattr(primary, 'category', None)}/{getattr(primary, 'role', None)}")
        need(primary.slots.get("at") == at,
             f"avoid 主材落点应为 {at!r}（EVENT_AT[{spec['key']}]），实际 {primary.slots.get('at')!r}")
        need(norm["outcome"] == "abandon", f"avoid 日志 outcome 应为 abandon，实际 {norm['outcome']!r}")
    elif kind == "event":
        key = spec["key"]
        need(not mats["aborts"] and len(mats["cons_all"]) == 1,
             f"事件日志应只有 1 个后果材料（aborts={len(mats['aborts'])}, cons={len(mats['cons_all'])}）")
        need(primary is not None and primary.category == key and primary.role == "consequence",
             f"主材应为 {key}/consequence，实际 {getattr(primary, 'category', None)}/{getattr(primary, 'role', None)}")
        need(primary.slots.get("act") == 1, f"event 主材 act 应为 1，实际 {primary.slots.get('act')!r}")
        need(norm["outcome"] == "abandon", f"event 日志 outcome 应为 abandon，实际 {norm['outcome']!r}")
    elif kind == "relic":
        key, suffix = spec["key"], spec["suffix"]
        k = RELIC_SUFFIX_K[suffix]
        world = stele.RELIC_WORLD[key]
        need(not mats["aborts"] and len(mats["cons_all"]) == 1,
             f"遗物日志应只有 1 个后果材料（aborts={len(mats['aborts'])}, cons={len(mats['cons_all'])}）")
        need(primary is not None and primary.category == "relic" and primary.role == "consequence",
             f"主材应为 relic/consequence，实际 {getattr(primary, 'category', None)}/{getattr(primary, 'role', None)}")
        need(primary.slots.get("r") == world,
             f"relic r 应为 {world!r}，实际 {primary.slots.get('r')!r}")
        need(primary.slots.get("k") == k, f"relic k 应为 {k}，实际 {primary.slots.get('k')!r}")
        need(norm["outcome"] == "abandon", f"relic 日志 outcome 应为 abandon，实际 {norm['outcome']!r}")
    elif kind == "shop":
        need(not mats["aborts"] and len(mats["cons_all"]) == 1,
             f"商店日志应只有 1 个后果材料（aborts={len(mats['aborts'])}, cons={len(mats['cons_all'])}）")
        need(primary is not None and primary.category == "shop" and primary.role == "consequence",
             f"主材应为 shop/consequence，实际 {getattr(primary, 'category', None)}/{getattr(primary, 'role', None)}")
        need(norm["outcome"] == "abandon", f"shop 日志 outcome 应为 abandon，实际 {norm['outcome']!r}")
    elif kind == "node":
        node = spec["node"]
        need(not mats["aborts"] and len(mats["cons_all"]) == 1,
             f"节点日志应只有 1 个后果材料（aborts={len(mats['aborts'])}, cons={len(mats['cons_all'])}）")
        need(primary is not None and primary.category == node and primary.role == "consequence",
             f"主材应为 {node}/consequence，实际 {getattr(primary, 'category', None)}/{getattr(primary, 'role', None)}")
        need(norm["outcome"] == "abandon", f"节点日志 outcome 应为 abandon，实际 {norm['outcome']!r}")
    else:  # pragma: no cover
        raise PoolError(f"{tag}: 未实现的桶类型 {kind}")
    return {"norm": norm, "mats": mats, "primary": primary, "role": role, "white": kind == "white"}


def candidate_reject_reason(
    bucket: str, i: int, text: str | None, image: str | None,
    *, used: set[str], template: dict[str, Any] | None, target: str | None,
    game: dict[str, Any],
) -> str | None:
    """给定候选文本/图（已通过 generate fallback/white/chosen-lint 检查），返回不合格原因；合格返回 None。"""
    spec = parse_bucket(bucket, game)
    kind = spec["kind"]
    if not isinstance(text, str) or not text:
        return "empty"
    if target is not None and text != target:
        return "target"
    if "{" in text or "}" in text:
        return "brace"
    if len(text) > MAX_TEXT_LEN:
        return "too_long"
    if not textlint.lint(text)["ok"]:
        return "lint"
    lines = split_lines(text)
    if lines is None:
        return "lines_unsplit"
    if "".join(lines) != text:
        return "lines_join"
    if len(lines) != (1 if len(text) <= MAX_LINE_LEN else 2):
        return "lines_count"
    if any(len(x) > MAX_LINE_LEN for x in lines):
        return "line_too_long"
    if text in used:
        return "duplicate"
    forbid_key = spec["node"] if kind == "node" else kind
    forbid = PARADOX_FORBID.get(forbid_key)
    if forbid and any(p in text for p in forbid):
        return "paradox"
    if kind == "white":
        if template is None:
            if text not in WHITE_GENERATED_TEXTS:
                return "white_target"
        elif text != stele.WHITE_TEMPLATES[WHITE_TEMPLATE_INDEX]["text"]:
            return "white_template"
    elif kind in ("death", "abandon"):
        if ("第" + stele.cn_num(spec["act"]) + "幕") not in text:
            return "act_keyword"
    elif kind == "boss":
        if "第三个尽头" not in text:
            return "boss_keyword"
    elif kind == "avoid":
        if stele.EVENT_AT[spec["key"]] not in text:
            return "avoid_at"
    elif kind == "event":
        rule = EVENT_TEXT_RULES.get((spec["key"], i))
        if rule is not None:
            if not any(p in text for p in rule.get("any", ())):
                return "event_text"
            if any(p in text for p in rule.get("none", ())):
                return "event_text"
        es = event_entry_spec(spec["key"], i, game)
        imgs = event_expected_images(spec["key"], es["option"], es["branch"], game)
        if image not in imgs:
            return "event_image"
    elif kind == "relic":
        r = stele.RELIC_WORLD[spec["key"]]
        if r not in text:
            return "relic_r"
        if spec["suffix"] == "many" and not many_cost_ok(text):
            return "many_cost"
    return None


# ---------------------------------------------------------------------------
# 构建
# ---------------------------------------------------------------------------

def build_pool(seed: int = DEFAULT_SEED, game: dict[str, Any] | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
    """确定性构建 60 桶 / 87 条池；任何约束不满足抛 PoolError。"""
    game = _coerce_game(game) if game is not None else load_game()
    validate_game_consistency(game)
    seed = int(seed)
    plan = plan_entries(game)
    used: set[str] = set()
    entries: list[dict[str, Any]] = []
    stats: dict[str, Any] = {
        "seed": seed,
        "attempts_total": 0,
        "attempts_per_bucket": {},
        "fallback_attempts": 0,
        "fallback_reasons": Counter(),
        "reject_reasons": Counter(),
        "template_entries": 0,
        "generated_entries": 0,
        "reachable": 0,
        "unreachable": 0,
        "witness_seeds": {},
    }
    for item in plan:
        eid, bucket, i = item["id"], item["bucket"], item["i"]
        tag = f"{bucket}#{i}"
        template = template_plan(bucket, i, game)
        if template is not None:
            _validate_template_plan(bucket, i, template, game)
        base_log = make_run_log(bucket, i, seed=0, game=game)
        static = static_check(bucket, i, base_log, game)
        if template is not None:
            target = template["text"]
            source = "template"
            image = template["image"]
        else:
            source = "generate"
            target = WHITE_GENERATED_TEXTS[i - 1] if bucket == "white" else None
            image = None
        found: dict[str, Any] | None = None
        attempts = 0
        for attempt in range(MAX_ATTEMPTS):
            s = seed + eid * 1000 + attempt
            log = make_run_log(bucket, i, seed=s, game=game)
            res = stele.generate(log, seed=s)
            attempts += 1
            if res["fallback"]:
                stats["fallback_attempts"] += 1
                stats["fallback_reasons"][res["fallback_reason"]] += 1
                continue
            if res["white"] != (bucket == "white"):
                stats["reject_reasons"]["white_flag"] += 1
                continue
            if not res["chosen"]["lint"]["ok"]:
                stats["reject_reasons"]["chosen_lint"] += 1
                continue
            if template is not None:
                text = template["text"]
                cand_image = template["image"]
            else:
                chosen = res["chosen"]
                text = chosen["text"]
                cand_image = chosen["materials"][0]["image"] if chosen["materials"] else None
            reason = candidate_reject_reason(
                bucket, i, text, cand_image, used=used, template=template,
                target=target, game=game,
            )
            if reason is not None:
                stats["reject_reasons"][reason] += 1
                continue
            # 接受：重算 lines / 可达性 / 见证
            lines = split_lines(text)
            ensure(lines is not None, f"{tag}: 内部错误：已通过行规则却切不出 lines")
            if template is not None:
                reachable = bool(template["reachable"])
                witness = template["witness"] if reachable else None
                note = template["reachable_note"]
                if reachable:
                    ensure(witness is not None, f"{tag}: 模板可达条目缺见证 seed")
                    wlog = dict(log)
                    wlog["seed"] = int(witness)
                    wres = stele.generate(wlog, seed=int(witness))
                    ensure(not wres["fallback"] and wres["chosen"]["text"] == text,
                           f"{tag}: 见证 seed={witness} 未产出模板文本")
                    stats["witness_seeds"][eid] = int(witness)
            else:
                reachable = True
                witness = s
                note = ""
            entry: dict[str, Any] = {
                "id": eid,
                "bucket": bucket,
                "text": text,
                "lines": lines,
                "chars": len(text),
                "white": bucket == "white",
                "fallback": False,
                "source": source,
                "image": cand_image,
            }
            if bucket.startswith("event_"):
                es = event_entry_spec(parse_bucket(bucket, game)["key"], i, game)
                entry["option"] = es["option"]
                entry["branch"] = es["branch"]
            if template is not None:
                entry["template_id"] = template["template_id"]
                if template["template_state"] is not None:
                    entry["template_state"] = template["template_state"]
            entry["reachable"] = reachable
            if reachable:
                entry["witness"] = int(witness)
            else:
                entry["reachable_note"] = note
            entry["seed"] = s
            entry["attempt"] = attempt
            entry["run_log"] = log
            found = entry
            break
        if found is None:
            raise PoolError(
                f"{tag}: {MAX_ATTEMPTS} 次尝试内未找到满足全部约束的 seed；"
                f"fallback={stats['fallback_attempts']}，拒绝统计={dict(stats['reject_reasons'])}"
            )
        entries.append(found)
        used.add(found["text"])
        stats["attempts_total"] += attempts
        stats["attempts_per_bucket"][bucket] = stats["attempts_per_bucket"].get(bucket, 0) + attempts
        if template is not None:
            stats["template_entries"] += 1
        else:
            stats["generated_entries"] += 1
        stats["reachable" if found["reachable"] else "unreachable"] += 1

    buckets: dict[str, list[int]] = {b: [] for b in BUCKET_ORDER}
    for e in entries:
        buckets[e["bucket"]].append(e["id"])
    doc = {
        "schema": SCHEMA,
        "seed": seed,
        "count": len(entries),
        "entries": entries,
        "buckets": buckets,
    }
    return doc, stats


def dump_pool(doc: dict[str, Any]) -> str:
    return json.dumps(doc, ensure_ascii=False, indent=2) + "\n"


def build_report(doc: dict[str, Any], stats: dict[str, Any]) -> list[str]:
    """--build 末尾统计：每桶条数、lint 统计、搜索尝试次数。"""
    lines: list[str] = []
    counts = " ".join(f"{b}={len(doc['buckets'][b])}" for b in BUCKET_ORDER)
    lines.append(f"[counts] {doc['count']} 条 / {len(doc['buckets'])} 桶: {counts}")
    retries = {b: a for b, a in stats["attempts_per_bucket"].items()
               if a > len(doc["buckets"][b])}
    retry_txt = " ".join(f"{b}={a}" for b, a in retries.items()) or "(none)"
    most = max(doc["entries"], key=lambda e: e["attempt"])
    lines.append(
        f"[attempts] total={stats['attempts_total']} (seed={doc['seed']}, 公式=seed+id*1000+attempt)；"
        f"重试桶(桶总尝试>条数)={retry_txt}；单条最多尝试={most['attempt'] + 1}(id={most['id']} {most['bucket']})；"
        f"fallback 尝试={stats['fallback_attempts']}；模板直出条目={stats['template_entries']}"
    )
    if stats["reject_reasons"]:
        lines.append("[reject] " + " ".join(f"{k}={v}" for k, v in sorted(stats["reject_reasons"].items())))
    if stats["fallback_reasons"]:
        lines.append("[fallback_reasons] " + " ".join(f"{k}={v}" for k, v in sorted(stats["fallback_reasons"].items())))
    lint_ok = 0
    violations = 0
    warnings = 0
    cjk: list[int] = []
    lens: list[int] = []
    one = two = 0
    for e in doc["entries"]:
        lint = textlint.lint(e["text"])
        lint_ok += 1 if lint["ok"] else 0
        violations += len(lint["violations"])
        warnings += len(lint["warnings"])
        cjk.append(textlint.count_cjk(e["text"]))
        lens.append(len(e["text"]))
        if len(e["lines"]) == 1:
            one += 1
        else:
            two += 1
    lines.append(
        f"[lint] {lint_ok}/{doc['count']} ok, violations={violations}, warnings={warnings}; "
        f"CJK 字数 {min(cjk)}..{max(cjk)}; len(text) {min(lens)}..{max(lens)}; 单行={one} 双行={two}"
    )
    lines.append(
        f"[source] generate={stats['generated_entries']} template={stats['template_entries']}; "
        f"reachable: true={stats['reachable']} false={stats['unreachable']} "
        f"(relic 可达 5/24，见 docs)"
    )
    return lines


# ---------------------------------------------------------------------------
# 校验（--check）
# ---------------------------------------------------------------------------

def _check_structure(doc: dict[str, Any], game: dict[str, Any], seed: int, errs: list[str]) -> None:
    if not isinstance(doc, dict):
        errs.append("顶层必须是 JSON 对象")
        return
    if doc.get("schema") != SCHEMA:
        errs.append(f"schema 应为 {SCHEMA}，实际 {doc.get('schema')!r}")
    if doc.get("seed") != seed:
        errs.append(f"seed 应为 {seed}，实际 {doc.get('seed')!r}（可用 --seed 指定）")
    if doc.get("count") != 87:
        errs.append(f"count 应为 87，实际 {doc.get('count')!r}")
    entries = doc.get("entries")
    buckets = doc.get("buckets")
    if not isinstance(entries, list):
        errs.append("entries 必须是数组")
        return
    if not isinstance(buckets, dict):
        errs.append("buckets 必须是对象")
        return
    if len(entries) != 87:
        errs.append(f"entries 应为 87 条，实际 {len(entries)}")
    if list(buckets.keys()) != BUCKET_ORDER:
        errs.append(f"buckets 键顺序应等于 BUCKET_ORDER（60 桶），实际 {len(buckets)} 桶")
    plan = plan_entries(game)
    expected_buckets: dict[str, list[int]] = {b: [] for b in BUCKET_ORDER}
    for p in plan:
        expected_buckets[p["bucket"]].append(p["id"])
    for b, ids in expected_buckets.items():
        got = buckets.get(b)
        if got != ids:
            errs.append(f"buckets[{b!r}] 应为 {ids}，实际 {got!r}")
    for idx, p in enumerate(plan[:len(entries)]):
        e = entries[idx]
        if not isinstance(e, dict):
            errs.append(f"entries[{idx}] 不是对象")
            continue
        if e.get("id") != p["id"]:
            errs.append(f"entries[{idx}].id 应为 {p['id']}，实际 {e.get('id')!r}")
        if e.get("bucket") != p["bucket"]:
            errs.append(f"entries[{idx}].bucket 应为 {p['bucket']!r}，实际 {e.get('bucket')!r}")


def _check_fields(doc: dict[str, Any], game: dict[str, Any], seed: int, errs: list[str]) -> None:
    entries = doc["entries"]
    seen: set[str] = set()
    for p, e in zip(plan_entries(game), entries):
        if not isinstance(e, dict):
            continue
        eid, bucket, i = p["id"], p["bucket"], p["i"]
        tag = f"id={eid} {bucket}#{i}"
        for k in ("id", "bucket", "text", "lines", "chars", "white", "fallback", "source",
                  "image", "reachable", "seed", "attempt", "run_log"):
            if k not in e:
                errs.append(f"{tag}: 缺字段 {k}")
        text = e.get("text")
        if not isinstance(text, str) or not text:
            errs.append(f"{tag}: text 非空字符串")
            continue
        if "{" in text or "}" in text:
            errs.append(f"{tag}: text 残留花括号: {text!r}")
        if len(text) > MAX_TEXT_LEN:
            errs.append(f"{tag}: len(text)={len(text)} > {MAX_TEXT_LEN}")
        if e.get("chars") != len(text):
            errs.append(f"{tag}: chars 应等于 len(text)={len(text)}，实际 {e.get('chars')!r}")
        if e.get("white") is not (bucket == "white"):
            errs.append(f"{tag}: white 应仅 white 桶为 true，实际 {e.get('white')!r}")
        if e.get("fallback") is not False:
            errs.append(f"{tag}: fallback 必须为 false，实际 {e.get('fallback')!r}")
        lines = e.get("lines")
        canon = split_lines(text)
        if not isinstance(lines, list) or not all(isinstance(x, str) for x in lines):
            errs.append(f"{tag}: lines 必须是字符串数组")
        elif canon is None:
            errs.append(f"{tag}: 该 text 无法在每行≤{MAX_LINE_LEN} 字内按标点切分: {text!r}")
        else:
            if lines != canon:
                errs.append(f"{tag}: lines 应等于规范切分 {canon!r}，实际 {lines!r}")
            if "".join(lines) != text:
                errs.append(f"{tag}: lines 拼接 != text")
            if len(lines) != (1 if len(text) <= MAX_LINE_LEN else 2):
                errs.append(f"{tag}: 行数应为 {1 if len(text) <= MAX_LINE_LEN else 2}，实际 {len(lines)}")
            if any(len(x) > MAX_LINE_LEN for x in lines):
                errs.append(f"{tag}: 存在超过 {MAX_LINE_LEN} 字的行: {[len(x) for x in lines]}")
        if not isinstance(e.get("seed"), int) or not isinstance(e.get("attempt"), int):
            errs.append(f"{tag}: seed/attempt 必须是整数")
        else:
            if e["seed"] != seed + eid * 1000 + e["attempt"]:
                errs.append(f"{tag}: seed 应等于 {seed}+{eid}*1000+attempt={seed + eid * 1000 + e['attempt']}，实际 {e['seed']}")
            if not (0 <= e["attempt"] < MAX_ATTEMPTS):
                errs.append(f"{tag}: attempt 应在 0..{MAX_ATTEMPTS - 1}，实际 {e['attempt']}")
        if text in seen:
            errs.append(f"{tag}: text 与其他条目重复: {text!r}")
        seen.add(text)
    if len(seen) != 87:
        errs.append(f"全池唯一 text 应为 87 条，实际 {len(seen)}")


def _check_lint_and_many(doc: dict[str, Any], game: dict[str, Any], seed: int, errs: list[str]) -> None:
    entries = doc["entries"]
    ban_ok = 0
    for p, e in zip(plan_entries(game), entries):
        if not isinstance(e, dict) or not isinstance(e.get("text"), str):
            continue
        tag = f"id={p['id']} {p['bucket']}"
        lint = textlint.lint(e["text"])
        if not lint["ok"]:
            errs.append(f"{tag}: lint 未过: {lint['violations']}")
        if lint["chars"] != len(e["text"]):
            pass  # 契约 chars=len(text)，与 lint 的 CJK 计数不同，不比较
        spec = parse_bucket(p["bucket"], game)
        forbid = PARADOX_FORBID.get(spec["node"] if spec["kind"] == "node" else spec["kind"])
        if forbid:
            hit = [q for q in forbid if q in e["text"]]
            if hit:
                errs.append(f"{tag}: 命中矛盾态禁用句 {hit}: {e['text']!r}")
        if spec["kind"] == "event":
            rule = EVENT_TEXT_RULES.get((spec["key"], p["i"]))
            if rule is not None:
                if not any(q in e["text"] for q in rule.get("any", ())):
                    errs.append(f"{tag}: 未命中事件语义规则 any={rule.get('any')}: {e['text']!r}")
                hit = [q for q in rule.get("none", ()) if q in e["text"]]
                if hit:
                    errs.append(f"{tag}: 命中事件禁用子串 {hit}: {e['text']!r}")
        if spec["kind"] == "relic":
            r = stele.RELIC_WORLD[spec["key"]]
            if r not in e["text"]:
                errs.append(f"{tag}: relic 文本未出现 {r!r}: {e['text']!r}")
            if spec["suffix"] == "many":
                if not many_cost_ok(e["text"]):
                    errs.append(f"{tag}: many 文本违反无「件」/无计数: {e['text']!r}")
                else:
                    ban_ok += 1
    if ban_ok != 8:
        errs.append(f"relic_many 合规条数应为 8，实际 {ban_ok}")


def _check_run_logs(doc: dict[str, Any], game: dict[str, Any], seed: int, errs: list[str]) -> None:
    entries = doc["entries"]
    for p, e in zip(plan_entries(game), entries):
        if not isinstance(e, dict):
            continue
        eid, bucket, i = p["id"], p["bucket"], p["i"]
        tag = f"id={eid} {bucket}#{i}"
        run_log = e.get("run_log")
        if not isinstance(run_log, dict):
            errs.append(f"{tag}: run_log 必须是对象")
            continue
        spec = parse_bucket(bucket, game)
        if e.get("seed") != run_log.get("seed"):
            errs.append(f"{tag}: entry.seed 应等于 run_log.seed")
        expected_log = make_run_log(bucket, i, seed=int(e.get("seed", 0)), game=game)
        if run_log != expected_log:
            errs.append(f"{tag}: run_log 与合成模板不一致（期望 {json.dumps(expected_log, ensure_ascii=False)}）")
        try:
            static = static_check(bucket, i, run_log, game)
        except PoolError as ex:
            errs.append(str(ex))
            continue
        try:
            res = stele.generate(run_log, seed=int(e.get("seed", 0)))
        except Exception as ex:
            errs.append(f"{tag}: generate 抛错: {ex}")
            continue
        if res["fallback"]:
            errs.append(f"{tag}: generate fallback={res['fallback_reason']}")
            continue
        if res["white"] is not (bucket == "white"):
            errs.append(f"{tag}: generate.white={res['white']} 与桶不符")
        if not res["chosen"]["lint"]["ok"]:
            errs.append(f"{tag}: generate chosen lint 未过")
        plan_t = template_plan(bucket, i, game)
        if plan_t is not None:
            _validate_template_plan(bucket, i, plan_t, game)
        if e.get("source") == "template":
            if plan_t is None:
                errs.append(f"{tag}: source=template 但该条不在模板直出清单")
                continue
            if e.get("text") != plan_t["text"]:
                errs.append(f"{tag}: 模板文本不符（期望 {plan_t['text']!r}）")
            if e.get("image") != plan_t["image"]:
                errs.append(f"{tag}: 模板 image 应为 {plan_t['image']!r}，实际 {e.get('image')!r}")
            if e.get("template_id") != plan_t["template_id"]:
                errs.append(f"{tag}: template_id 应为 {plan_t['template_id']!r}")
            if plan_t["template_state"] is None:
                if "template_state" in e:
                    errs.append(f"{tag}: 该模板条目不应有 template_state")
            elif e.get("template_state") != plan_t["template_state"]:
                errs.append(f"{tag}: template_state 应为 {plan_t['template_state']!r}")
            if e.get("reachable") is not plan_t["reachable"]:
                errs.append(f"{tag}: reachable 应为 {plan_t['reachable']}，实际 {e.get('reachable')!r}")
            if plan_t["reachable"]:
                if e.get("witness") != plan_t["witness"]:
                    errs.append(f"{tag}: witness 应为 {plan_t['witness']!r}，实际 {e.get('witness')!r}")
                if "reachable_note" in e:
                    errs.append(f"{tag}: 可达条目不应带 reachable_note")
            else:
                if "witness" in e:
                    errs.append(f"{tag}: 不可达条目不应带 witness")
                if e.get("reachable_note") != plan_t["reachable_note"]:
                    errs.append(f"{tag}: reachable_note 与实测原因不一致")
        elif e.get("source") == "generate":
            if plan_t is not None:
                errs.append(f"{tag}: 该条应走模板直出（source=template）")
                continue
            if res["chosen"]["text"] != e.get("text"):
                errs.append(f"{tag}: text 与 generate chosen 不一致（期望 {res['chosen']['text']!r}）")
            img = res["chosen"]["materials"][0]["image"] if res["chosen"]["materials"] else None
            if e.get("image") != img:
                errs.append(f"{tag}: image 应为 chosen 图 {img!r}，实际 {e.get('image')!r}")
            if "template_id" in e or "template_state" in e:
                errs.append(f"{tag}: generate 条目不应带 template_id/template_state")
            if e.get("reachable") is not True:
                errs.append(f"{tag}: generate 条目 reachable 应为 true")
            if e.get("witness") != e.get("seed"):
                errs.append(f"{tag}: generate 条目 witness 应等于自身 seed")
            if "reachable_note" in e:
                errs.append(f"{tag}: generate 条目不应带 reachable_note")
        else:
            errs.append(f"{tag}: source 必须是 generate|template，实际 {e.get('source')!r}")
        # 事件条目的 option/branch/效果 与 game.json 对账
        if spec["kind"] == "event":
            es = event_entry_spec(spec["key"], i, game)
            if e.get("option") != es["option"]:
                errs.append(f"{tag}: option 应为 {es['option']}，实际 {e.get('option')!r}")
            if e.get("branch") != es["branch"]:
                errs.append(f"{tag}: branch 应为 {es['branch']!r}，实际 {e.get('branch')!r}")
            imgs = event_expected_images(spec["key"], es["option"], es["branch"], game)
            if e.get("image") not in imgs:
                errs.append(f"{tag}: image={e.get('image')!r} 不在选项专属图 {imgs} 中")
            if plan_t is not None:
                if e.get("image") != plan_t["image"]:
                    errs.append(f"{tag}: 模板 image 应为 {plan_t['image']!r}")
        # 可达性见证重放：generate 条目（含 5 条可达 relic 模板）用 witness seed 重放
        if e.get("reachable") is True:
            w = e.get("witness")
            if not isinstance(w, int):
                errs.append(f"{tag}: 可达条目缺整数 witness")
            else:
                wlog = dict(run_log)
                wlog["seed"] = w
                wres = stele.generate(wlog, seed=w)
                if wres["fallback"] or wres["chosen"]["text"] != e.get("text"):
                    got = None if wres["fallback"] else wres["chosen"]["text"]
                    errs.append(f"{tag}: 见证 seed={w} 重放失败（chosen={got!r}）")
                if template_plan(bucket, i, game) is not None:
                    wstatic = static_check(bucket, i, wlog, game)
                    if wstatic["primary"] is None or wstatic["primary"].category != bucket_primary_category(bucket, game):
                        errs.append(f"{tag}: 见证 seed={w} 的 generate+extract 主材与桶不符")


def bucket_primary_category(bucket: str, game: dict[str, Any]) -> str:
    spec = parse_bucket(bucket, game)
    kind = spec["kind"]
    if kind == "white":
        return "white"
    if kind == "relic":
        return "relic"
    if kind in ("death", "abandon", "boss", "avoid", "event", "shop"):
        return {"avoid": "avoid", "event": spec.get("key", ""), "boss": "boss"}.get(kind, kind)
    if kind == "node":
        return spec["node"]
    raise PoolError(f"未知 kind: {kind}")


def _check_rebuild(doc: dict[str, Any], game: dict[str, Any], seed: int, errs: list[str]) -> None:
    try:
        rebuilt, _stats = build_pool(seed, game)
    except PoolError as ex:
        errs.append(f"确定性重建失败: {ex}")
        return
    if doc.get("schema") != rebuilt["schema"]:
        errs.append("重建对照: schema 不一致")
    if doc.get("seed") != rebuilt["seed"]:
        errs.append(f"重建对照: seed 应为 {rebuilt['seed']}，实际 {doc.get('seed')!r}")
    if doc.get("count") != rebuilt["count"]:
        errs.append(f"重建对照: count 应为 {rebuilt['count']}，实际 {doc.get('count')!r}")
    if doc.get("buckets") != rebuilt["buckets"]:
        errs.append("重建对照: buckets 与确定性重建不一致")
    de = doc.get("entries")
    re_ = rebuilt["entries"]
    if not isinstance(de, list) or len(de) != len(re_):
        errs.append(f"重建对照: entries 数量应为 {len(re_)}")
        return
    for a, b in zip(de, re_):
        if a != b:
            diff = []
            if isinstance(a, dict):
                for k in sorted(set(a) | set(b)):
                    if a.get(k) != b.get(k):
                        diff.append(k)
            errs.append(f"重建对照: id={b['id']} {b['bucket']} 字段不一致: {diff}")
            if len(errs) > 12:
                errs.append("重建对照: 其余差异从略")
                break


REACH_SAMPLES = {"white": 60, "relic": 16, "mist": 24, "campfire": 40}


def _chosen_image(res: dict[str, Any]) -> str | None:
    mats = res["chosen"].get("materials", [])
    return mats[0]["image"] if mats else None


def _sample_chosen(run_log: dict[str, Any], n: int) -> list[dict[str, Any]]:
    """同一条日志换 seed = 0..n-1 重放（只动 seed，run_id 不变），返回 generate 结果列表。"""
    out: list[dict[str, Any]] = []
    for s in range(n):
        wlog = dict(run_log)
        wlog["seed"] = s
        out.append(stele.generate(wlog, seed=s))
    return out


def _check_reachability(doc: dict[str, Any], game: dict[str, Any], seed: int, errs: list[str]) -> None:
    """不可达模板条目的双重验证：同态态长比较（理论）+ 逐 seed 抽样（实测）。

    可达模板条目（5 条短名 `_1`）已由 `_check_run_logs` 的 witness 重放覆盖；这里只查
    `reachable=False` 的条目，确认「generate 永远产不出该条模板文本」不是一句空话：

    - white：W3 恒长于其余三模板（4 抽 3 取最短）→ 抽样永不选 W3；
    - relic：目标态 rl-take 更长；其余态 rl-take 占优的只允许是短名 `_2`/`_many` 的
      有主语态，且文本必等于 `relic_<key>_1`（同文，非本桶）；长名键任何态都不占优；
      抽样：不产本桶模板；选中 rl-take 时只能是上述 `_1` 同文情形；
    - mist_chest#2：mc-burn 全态长于 mc-fog → 抽样永不选 mc-burn；
    - campfire#1：有主语态 cf-warm 长于 cf-glow；cf-warm 只在矛盾主语态被选，产出矛盾句
      「火没熄。它来过。它没有来过。」（本池不采用）→ 抽样永不产本桶文本；选中
      cf-warm 时只能是矛盾主语态 + 矛盾句。
    """
    by_bucket = {e["bucket"]: e for e in doc.get("entries", []) if isinstance(e, dict) and "bucket" in e}
    for e in doc.get("entries", []):
        if not isinstance(e, dict) or e.get("source") != "template" or e.get("reachable") is not False:
            continue
        bucket = e.get("bucket", "?")
        tag = f"id={e.get('id')} {bucket}"
        run_log = e.get("run_log")
        if not isinstance(run_log, dict):
            continue  # 字段检查已报
        try:
            spec = parse_bucket(bucket, game)
        except PoolError as ex:
            errs.append(f"{tag}: 无法解析桶: {ex}")
            continue
        kind = spec["kind"]
        if kind == "white":
            texts = [t["text"] for t in stele.WHITE_TEMPLATES]
            lens = [textlint.count_cjk(t) for t in texts]
            w3 = lens[WHITE_TEMPLATE_INDEX]
            if not (w3 > max(l for j, l in enumerate(lens) if j != WHITE_TEMPLATE_INDEX)):
                errs.append(f"{tag}: W3 {w3} 字未严格长于其余模板 {lens}，按抽样逻辑应存在可达路径")
            expected = {texts[j] for j in range(len(texts)) if j != WHITE_TEMPLATE_INDEX}
            for s, res in enumerate(_sample_chosen(run_log, REACH_SAMPLES["white"])):
                if res["fallback"]:
                    errs.append(f"{tag}: 抽样 seed={s} fallback=True")
                    break
                chosen = res["chosen"]["text"]
                if chosen == e.get("text") or chosen not in expected:
                    errs.append(f"{tag}: 抽样 seed={s} 选中 {chosen!r}，与「W3 恒不选」矛盾")
                    break
        elif kind == "relic":
            key, suffix = spec["key"], spec["suffix"]
            state = e.get("template_state")
            if state not in SUBJECT_STATES:
                errs.append(f"{tag}: template_state={state!r} 非法")
                continue
            slots = {"r": stele.RELIC_WORLD[key], "k": RELIC_SUFFIX_K[suffix]}
            all_lens = {
                st: {im: textlint.count_cjk(stele.render_image("relic", im, st, slots))
                     for im in ("rl-take", "rl-count", "rl-empty")}
                for st in SUBJECT_STATES
            }
            tgt = all_lens[state]
            if not (tgt["rl-take"] > min(tgt["rl-count"], tgt["rl-empty"])):
                errs.append(f"{tag}: 目标态「{state}」rl-take {tgt['rl-take']} 未长于旧物句 "
                            f"{tgt['rl-count']}/{tgt['rl-empty']}，理论上可达")
            one_text = by_bucket.get(f"relic_{key}_1", {}).get("text")
            for st in SUBJECT_STATES:
                if st == state:
                    continue
                if all_lens[st]["rl-take"] <= min(all_lens[st]["rl-count"], all_lens[st]["rl-empty"]):
                    rt = stele.render_image("relic", "rl-take", st, slots)
                    if not (st == "有主语" and suffix != "1" and rt == one_text):
                        errs.append(f"{tag}: 其他态「{st}」rl-take 占优但产出 {rt!r} 不是 relic_{key}_1 文本，"
                                    "「不可达」结论需复核")
            for s, res in enumerate(_sample_chosen(run_log, REACH_SAMPLES["relic"])):
                if res["fallback"]:
                    errs.append(f"{tag}: 抽样 seed={s} fallback=True")
                    break
                chosen = res["chosen"]
                if chosen["text"] == e.get("text"):
                    errs.append(f"{tag}: 抽样 seed={s} 产出本桶模板文本，理论上不可达")
                    break
                if _chosen_image(res) == "rl-take":
                    # 只有短名 `_2`/`_many` 在「有主语」态会选 rl-take，且文本必等于 `_1` 的有主语句
                    if not (chosen["subject_state"] == "有主语" and suffix != "1" and chosen["text"] == one_text):
                        errs.append(f"{tag}: 抽样 seed={s} 选中 rl-take 但 state={chosen['subject_state']} "
                                    f"text={chosen['text']!r}，不符合「仅短名 _1 有主语句」")
                        break
        elif kind == "event" and spec["key"] == "mist_chest":
            for st in SUBJECT_STATES:
                b = textlint.count_cjk(stele.render_image("mist_chest", "mc-burn", st, {"act": 1}))
                f = textlint.count_cjk(stele.render_image("mist_chest", "mc-fog", st, {"act": 1}))
                if b <= f:
                    errs.append(f"{tag}: 态「{st}」mc-burn {b} 字未长于 mc-fog {f} 字，理论上可达")
            for s, res in enumerate(_sample_chosen(run_log, REACH_SAMPLES["mist"])):
                if res["fallback"]:
                    errs.append(f"{tag}: 抽样 seed={s} fallback=True")
                    break
                if _chosen_image(res) == "mc-burn" or res["chosen"]["text"] == e.get("text"):
                    errs.append(f"{tag}: 抽样 seed={s} 选中 mc-burn/模板文本，与「永不选」矛盾: "
                                f"{res['chosen']['text']!r}")
                    break
        elif kind == "event" and spec["key"] == "campfire":
            target = e.get("template_state")
            if target != "有主语":
                errs.append(f"{tag}: campfire 模板态应为「有主语」，实际 {target!r}")
                continue
            warm = {st: stele.render_image("campfire", "cf-warm", st, {"act": 1}) for st in SUBJECT_STATES}
            glow = {st: stele.render_image("campfire", "cf-glow", st, {"act": 1}) for st in SUBJECT_STATES}
            if not (textlint.count_cjk(warm[target]) > textlint.count_cjk(glow[target])):
                errs.append(f"{tag}: 有主语态 cf-warm 未长于 cf-glow（"
                            f"{textlint.count_cjk(warm[target])} vs {textlint.count_cjk(glow[target])}），理论上可达")
            paradox = warm["矛盾主语"]
            for s, res in enumerate(_sample_chosen(run_log, REACH_SAMPLES["campfire"])):
                if res["fallback"]:
                    errs.append(f"{tag}: 抽样 seed={s} fallback=True")
                    break
                chosen = res["chosen"]
                if chosen["text"] == e.get("text"):
                    errs.append(f"{tag}: 抽样 seed={s} 产出本桶模板文本，理论上不可达")
                    break
                if _chosen_image(res) == "cf-warm":
                    if not (chosen["subject_state"] == "矛盾主语" and chosen["text"] == paradox):
                        errs.append(f"{tag}: 抽样 seed={s} 选中 cf-warm 但 state={chosen['subject_state']} "
                                    f"text={chosen['text']!r}，不符合「仅矛盾主语态/仅矛盾句」")
                        break
        else:
            errs.append(f"{tag}: 未知的不可达模板来源 kind={kind}")


def validate_pool(doc: Any, game: dict[str, Any], seed: int) -> tuple[bool, list[tuple[str, list[str]]]]:
    """重校验现有 JSON 全部约束；返回 (ok, [(检查项, 错误列表)])。"""
    game = _coerce_game(game)
    if not isinstance(doc, dict) or not isinstance(doc.get("entries"), list) or not isinstance(doc.get("buckets"), dict):
        return False, [("顶层结构", ["顶层必须是 {schema, seed, count, entries[], buckets{}}"])]
    checks: list[tuple[str, list[str]]] = []
    for name, fn in (
        ("结构与桶映射/id 顺序", _check_structure),
        ("条目字段/chars/lines/唯一", _check_fields),
        ("lint/relic_many/遗物 r", _check_lint_and_many),
        ("run_log+generate+主材+模板+可达性", _check_run_logs),
        ("不可达模板可达性（态长比较+抽样）", _check_reachability),
        ("确定性重建 == 文件", _check_rebuild),
    ):
        errs: list[str] = []
        try:
            fn(doc, game, seed, errs)
        except Exception as ex:  # 校验器自身不应崩；崩了也算 FAIL
            errs.append(f"校验异常 {type(ex).__name__}: {ex}")
        checks.append((name, errs))
    ok = all(not errs for _, errs in checks)
    return ok, checks


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _print_table(doc: dict[str, Any]) -> None:
    entries = doc["entries"]
    print(f"{'id':>3}  {'bucket':<24}  {'src':<3}  {'R':<1}  {'chars':>5}  first_line")
    print("-" * 88)
    for e in entries:
        src = "tpl" if e.get("source") == "template" else "gen"
        reach = "Y" if e.get("reachable") else "N"
        first = e["lines"][0] if e.get("lines") else e.get("text", "")
        print(f"{e['id']:>3}  {e['bucket']:<24}  {src:<3}  {reach:<1}  {e['chars']:>5}  {first}")


def _cmd_build(args: argparse.Namespace) -> int:
    seed = DEFAULT_SEED if args.seed is None else args.seed
    out = Path(args.output) if args.output else POOL_PATH
    game = load_game()
    try:
        doc, stats = build_pool(seed, game)
    except PoolError as ex:
        print(f"BUILD: FAIL — {ex}", file=sys.stderr)
        return 1
    text = dump_pool(doc)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8", newline="\n")
    for line in build_report(doc, stats):
        print(line)
    print(f"BUILD: OK — wrote {out} ({len(text.encode('utf-8'))} bytes, 60 buckets / {doc['count']} entries, seed={seed})")
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    seed = DEFAULT_SEED if args.seed is None else args.seed
    path = Path(args.input) if args.input else POOL_PATH
    game = load_game()
    if not path.exists():
        print(f"CHECK: FAIL — 找不到 {path}", file=sys.stderr)
        return 1
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except Exception as ex:
        print(f"CHECK: FAIL — JSON 解析失败: {ex}", file=sys.stderr)
        return 1
    try:
        validate_game_consistency(game)
    except PoolError as ex:
        print(f"CHECK: FAIL — game.json 与 stele.py 不一致: {ex}", file=sys.stderr)
        return 1
    ok, checks = validate_pool(doc, game, seed)
    for name, errs in checks:
        if not errs:
            print(f"[ok] {name}")
        else:
            print(f"[FAIL] {name} ({len(errs)} 项)")
            for msg in errs[:8]:
                print(f"       - {msg}")
            if len(errs) > 8:
                print(f"       - …其余 {len(errs) - 8} 项从略")
    if ok:
        print(f"CHECK: PASS — {path}（87 条 / 60 桶，seed={seed}，全部约束通过）")
        return 0
    bad = sum(1 for _, errs in checks if errs)
    print(f"CHECK: FAIL — {bad} 类检查未通过（{path}，seed={seed}）")
    return 1


def _cmd_table(args: argparse.Namespace) -> int:
    path = Path(args.input) if args.input else POOL_PATH
    if not path.exists():
        print(f"TABLE: FAIL — 找不到 {path}", file=sys.stderr)
        return 1
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except Exception as ex:
        print(f"TABLE: FAIL — JSON 解析失败: {ex}", file=sys.stderr)
        return 1
    _print_table(doc)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="B2 营地碑林离线碑文池：--build 生成、--check 校验、--table 人审表",
        epilog="默认 seed=20261229；--input/--output 仅供测试与排查。",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--build", action="store_true", help="生成 tools/stele_pool.json")
    mode.add_argument("--check", action="store_true", help="重校验现有 JSON 全部约束")
    mode.add_argument("--table", action="store_true", help="打印 id/bucket/首行/字数")
    parser.add_argument("--seed", type=int, default=None, help=f"基础 seed（默认 {DEFAULT_SEED}）")
    parser.add_argument("--input", default=None, help="校验/查表用的 JSON 路径（默认 tools/stele_pool.json）")
    parser.add_argument("--output", default=None, help="构建输出路径（默认 tools/stele_pool.json）")
    args = parser.parse_args(argv)
    if args.build:
        return _cmd_build(args)
    if args.check:
        return _cmd_check(args)
    if args.table:
        return _cmd_table(args)
    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
