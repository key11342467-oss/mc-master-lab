#!/usr/bin/env python3
"""C4 W3 每日深渊离线专测（≥80 PASS）。

覆盖：daily 数据/校验、哈希 7 样例 + 连续 30 天、daily/ensure 懒重置与回退、apply pending、
on_stage 词缀、show 文案/按钮/行数、start 四门、record 分数公式/同分不覆盖/首胜 +5→+8/
弃局记分（含 scoreboard 迷你解释器对生成命令实测）、summary、gold_mod 顺序与倍率、
丰碑/荒芜顺序、孤勇、trigger dispatch、interaction/advancement、admin/set_day allow-list、
cleanup 只清 pending、持久字段不被清、lint 分类与专名。

Run:  python projects/bounty-abyss/tests/test_c4_daily.py
"""
from __future__ import annotations

import copy
import importlib.util
import json
import re
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
TOOLS = PROJECT / "tools"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


mod = _load("abyss_build_daily", TOOLS / "build.py")
lint_corpus = _load("abyss_lint_daily", TOOLS / "lint_corpus.py")
e2e = _load("abyss_e2e_daily", TOOLS / "e2e_v4.py")

FAILS: list[str] = []
PASSED = 0


def check(cond: bool, label: str) -> None:
    global PASSED
    print(("PASS: " if cond else "FAIL: ") + label)
    if cond:
        PASSED += 1
    else:
        FAILS.append(label)


def expect_raise(label: str, fn) -> None:
    try:
        fn()
    except Exception:  # noqa: BLE001
        check(True, label)
    else:
        check(False, label)


# --------------------------------------------------------------------------- scoreboard mini-interpreter

def _num(x) -> int:
    return int(x)


class SB:
    """极简 scoreboard 解释器：只覆盖 daily 生成函数用到的命令/条件（1.20.1 语义）。"""

    def __init__(self, init: dict[str, int] | None = None, tags: set[str] | None = None):
        self.s: dict[str, int] = {}
        for k, v in (init or {}).items():
            self.s[k] = int(v)
        self.tags = set(tags or ())

    def get(self, holder: str, obj: str) -> int:
        return self.s.get(f"{holder} {obj}", 0)

    def set(self, holder: str, obj: str, val: int) -> None:
        self.s[f"{holder} {obj}"] = int(val)

    def _matches(self, val: int, rng: str) -> bool:
        if ".." in rng:
            lo, hi = rng.split("..", 1)
            ok = True
            if lo:
                ok = ok and val >= int(lo)
            if hi:
                ok = ok and val <= int(hi)
            return ok
        return val == int(rng)

    def _guard(self, expr: str) -> bool:
        pos, n = 0, len(expr)
        pats = (
            re.compile(r"\s*(if|unless)\s+score\s+(\S+)\s+(\S+)\s+matches\s+(\S+)"),
            re.compile(r"\s*(if|unless)\s+score\s+(\S+)\s+(\S+)\s+(<=|>=|=|>|<)\s+(\S+)\s+(\S+)"),
            re.compile(r"\s*(if|unless)\s+entity\s+@s\[tag=(!?)([^\]]+)\]"),
        )
        while pos < n:
            if expr[pos:].strip() == "":
                break
            m = pats[0].match(expr, pos)
            if m:
                kind, h, o, rng = m.group(1), m.group(2), m.group(3), m.group(4)
                res = self._matches(self.get(h, o), rng)
                if (kind == "if") != res:
                    return False
                pos = m.end()
                continue
            m = pats[1].match(expr, pos)
            if m:
                kind, h1, o1, op, h2, o2 = m.groups()
                a, b = self.get(h1, o1), self.get(h2, o2)
                res = {"<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b, "=": a == b}[op]
                if (kind == "if") != res:
                    return False
                pos = m.end()
                continue
            m = pats[2].match(expr, pos)
            if m:
                kind, neg, tag = m.groups()
                res = (tag in self.tags) != (neg == "!")
                if (kind == "if") != res:
                    return False
                pos = m.end()
                continue
            raise AssertionError(f"unsupported guard: {expr!r} at {pos}")
        return True

    def _exec(self, cmd: str) -> None:
        m = re.fullmatch(r"scoreboard players set (\S+) (\S+) (-?\d+)", cmd)
        if m:
            self.set(m.group(1), m.group(2), int(m.group(3)))
            return
        m = re.fullmatch(r"scoreboard players (add|remove) (\S+) (\S+) (-?\d+)", cmd)
        if m:
            cur = self.get(m.group(2), m.group(3))
            cur += int(m.group(4)) if m.group(1) == "add" else -int(m.group(4))
            self.set(m.group(2), m.group(3), cur)
            return
        m = re.fullmatch(r"scoreboard players operation (\S+) (\S+) (=|\+=|-=|\*=|/=|%=) (\S+) (\S+)", cmd)
        if m:
            h1, o1, op, h2, o2 = m.groups()
            a, b = self.get(h1, o1), self.get(h2, o2)
            if op == "=":
                r = b
            elif op == "+=":
                r = a + b
            elif op == "-=":
                r = a - b
            elif op == "*=":
                r = a * b
            elif op == "/=":
                r = int(a / b)  # Java/Minecraft 截断
            else:
                r = a - int(a / b) * b
            self.set(h1, o1, r)
            return
        raise AssertionError(f"unsupported command: {cmd!r}")

    def run(self, lines: list[str], skip_func: bool = True) -> None:
        for line in lines:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("function "):
                if skip_func:
                    continue
                raise AssertionError("unexpected function call")
            if line.startswith("execute "):
                expr, cmd = line[len("execute "):].rsplit(" run ", 1)
                if not self._guard(expr):
                    continue
                if cmd.startswith("function "):
                    continue
            else:
                cmd = line
            self._exec(cmd)


# --------------------------------------------------------------------------- fixture

game = mod.load_game()
daily = game["daily"]
files = mod.build_pack(game)
FN = lambda name: files.get(f"data/abyss/functions/{name}.mcfunction", "")
L = lambda name: FN(name).splitlines()

boons = sorted(daily["boons"], key=lambda r: r["id"])
burdens = sorted(daily["burdens"], key=lambda r: r["id"])
boon_name = {r["id"]: r["name"] for r in boons}
burden_name = {r["id"]: r["name"] for r in burdens}

# =========================================================================== 1. 数据
check(daily["version"] == 1 and daily["fallback_day"] == 20261229,
      "daily.version=1 / fallback_day=20261229")
check(daily["hash"] == {"day_mod": 9973, "contract_div": 100, "boon_div": 1000, "burden_div": 10000},
      "daily.hash 公式常量 9973/100/1000/10000")
check([b["id"] for b in boons] == [1, 2, 3, 4]
      and [b["name"] for b in boons] == ["金穗", "丰碑", "轻盈", "先手"],
      "boons 1..4 = 金穗/丰碑/轻盈/先手")
check([b["kind"] for b in boons] == ["gold_mul", "stage_marks", "stage_effect", "stage_card"],
      "boons kind 顺序 gold_mul/stage_marks/stage_effect/stage_card")
check(boons[0]["num"] == 13 and boons[0]["den"] == 10 and boons[1]["value"] == 1
      and boons[2]["effect"] == "speed" and boons[2]["seconds"] == 60 and boons[2]["amp"] == 1
      and boons[3]["count"] == 1,
      "boons 精确数值：金穗 13/10、丰碑 +1、轻盈 speed 60s amp1、先手 1 张")
check([b["id"] for b in burdens] == [1, 2, 3, 4]
      and [b["name"] for b in burdens] == ["枯水", "荒芜", "孤勇", "迟滞"],
      "burdens 1..4 = 枯水/荒芜/孤勇/迟滞")
check([b["kind"] for b in burdens] == ["gold_mul", "stage_marks", "reroll_cost", "stage_effect"],
      "burdens kind 顺序 gold_mul/stage_marks/reroll_cost/stage_effect")
check(burdens[0]["num"] == 7 and burdens[0]["den"] == 10 and burdens[1]["value"] == -1
      and burdens[2]["value"] == 2 and burdens[3]["effect"] == "slowness"
      and burdens[3]["seconds"] == 30 and burdens[3]["amp"] == 0,
      "burdens 精确数值：枯水 7/10、荒芜 -1、孤勇 +2、迟滞 slowness 30s amp0")
check(daily["first_win"] == {"marks": 5, "marks_n7": 8},
      "first_win marks=5 / marks_n7=8")
check(daily["score"] == {"act": 300, "stage": 100, "kill": 10, "gold_div": 2, "mark": 20, "win": 500},
      "score 系数 300/100/10/2/20/500")
check(daily["contracts_ref"] == "contracts" and len(game["contracts"]) == 10,
      "contracts_ref 指向 C3 10 条契约")
check(all(b["name"] == f"{b['name']}" and len(b["name"]) == 2 for b in boons + burdens),
      "每日 8 个名称均为 2 字")

# validate_daily 正/负向
mod.validate_daily(game)
check(True, "validate_daily 真数据通过")
for label, mutate in (
    ("弹掉 daily 块", lambda g: g.pop("daily")),
    ("boons 数量 != 4", lambda g: g["daily"]["boons"].pop()),
    ("boons 非法 kind", lambda g: g["daily"]["boons"][0].__setitem__("kind", "heal")),
    ("hash day_mod 被篡改", lambda g: g["daily"]["hash"].__setitem__("day_mod", 9974)),
    ("first_win marks_n7 <= marks", lambda g: g["daily"]["first_win"].__setitem__("marks_n7", 5)),
    ("score gold_div=0", lambda g: g["daily"]["score"].__setitem__("gold_div", 0)),
    ("contracts_ref 缺失", lambda g: g["daily"].__setitem__("contracts_ref", "nope")),
    ("daily 名称非 2 字", lambda g: g["daily"]["boons"][0].__setitem__("name", "金穗穗")),
    ("gold_mul 非正数", lambda g: g["daily"]["boons"][0].__setitem__("num", 0)),
    ("stage_effect 非法效果", lambda g: g["daily"]["boons"][2].__setitem__("effect", "flight")),
    ("stage_effect seconds=0", lambda g: g["daily"]["burdens"][3].__setitem__("seconds", 0)),
    ("contracts[6] 去掉 requires_tag", lambda g: g["contracts"][5].pop("requires_tag")),
    ("contracts[10] unlock_marks 非 0", lambda g: g["contracts"][9].__setitem__("unlock_marks", 30)),
):
    g = copy.deepcopy(game)
    mutate(g)
    expect_raise(label, lambda g=g: mod.validate_daily(g))
g_bad = copy.deepcopy(game)
g_bad["daily"]["version"] = 2
expect_raise("validate_config 经 validate_v3 拒绝坏 daily", lambda: mod.validate_config(g_bad))

# =========================================================================== 2. 哈希（§4.2 7 样例 + 连续 30 天）
SAMPLES = [
    (20261229, 10, 1, 4),
    (20261230, 2, 1, 1),
    (20261231, 5, 1, 3),
    (20270101, 8, 4, 2),
    (20270104, 9, 2, 1),
    (20270107, 10, 3, 4),
    (20270109, 1, 3, 2),
]
for day, wc, wp, wn in SAMPLES:
    h, h2, c, p, n = mod.daily_hash(day, daily)
    check((c, p, n) == (wc, wp, wn), f"daily_hash({day}) = {wc}/{wp}/{wn} (h={h}, h2={h2})")

# 用生成出来的哈希命令（daily/apply 内联段；跳过 ensure 调用）直接跑 scoreboard 解释器
apply_pre = L("daily/apply")
hash_start = apply_pre.index("scoreboard players operation #t1 ab_tmp = #daily ab_day")
hash_end = apply_pre.index("scoreboard players add #d3 ab_tmp 1") + 1
compute_lines = apply_pre[hash_start:hash_end]
check(len(compute_lines) == 24 and "function abyss:daily/ensure" in apply_pre,
      "daily/apply 内联 daily/ensure + 24 行哈希（不再另设 helper）")
check("#d1 ab_tmp" in FN("daily/apply") and "#d2 ab_tmp" in FN("daily/apply")
      and "#d3 ab_tmp" in FN("daily/apply"), "daily/apply 输出 #d1/#d2/#d3（契约/利/弊）")
for day, wc, wp, wn in SAMPLES:
    sb = SB({"#daily ab_day": day})
    sb.run(compute_lines)
    got = (sb.get("#d1", "ab_tmp"), sb.get("#d2", "ab_tmp"), sb.get("#d3", "ab_tmp"))
    check(got == (wc, wp, wn), f"生成 daily/compute 实测 {day} -> 契约/利/弊 {got} == {(wc, wp, wn)}")

# 连续 30 天：生成命令结果与公式一致，且不出现 30 天全同
triples = set()
ok30 = True
for i in range(30):
    day = 20261229 + i
    sb = SB({"#daily ab_day": day})
    sb.run(compute_lines)
    got = (sb.get("#d1", "ab_tmp"), sb.get("#d2", "ab_tmp"), sb.get("#d3", "ab_tmp"))
    h = day % 9973
    h2 = h * h
    want = ((h + h2 // 100) % 10 + 1, (h2 // 1000) % 4 + 1, (h2 // 10000) % 4 + 1)
    if got != want or got != mod.daily_hash(day, daily)[2:]:
        ok30 = False
    triples.add(got)
check(ok30, "连续 30 天：生成命令 / daily_hash / Python 公式三者一致")
check(len(triples) > 1 and len(triples) >= 5, f"连续 30 天契约+利+弊无全同（{len(triples)} 种组合）")

# =========================================================================== 3. ensure / load / 懒重置
ensure = L("daily/ensure")
check(ensure[1] == "execute unless score #daily ab_day matches 20000101.. run scoreboard players set #daily ab_day 20261229",
      "daily/ensure 首条命令：未注入（不匹配 20000101..）→ 回退 20261229")
check(any("@s ab_daily_day = #daily ab_day" in ln and "@s ab_daily_today 0" in ln for ln in ensure),
      "daily/ensure：@s ab_daily_day != 今日 → ab_daily_today=0")
check(any("@s ab_daily_day = #daily ab_day" in ln and "operation @s ab_daily_day = #daily ab_day" in ln for ln in ensure),
      "daily/ensure：@s ab_daily_day 同步为今日")
sb = SB({"#daily ab_day": 0, "@s ab_daily_day": 20261228, "@s ab_daily_today": 500})
sb.run(ensure)
check(sb.get("#daily", "ab_day") == 20261229 and sb.get("@s", "ab_daily_today") == 0
      and sb.get("@s", "ab_daily_day") == 20261229,
      "未注入回退 20261229 并清今日最佳/同步 day")
sb = SB({"#daily ab_day": 20270107, "@s ab_daily_day": 20270107, "@s ab_daily_today": 500})
sb.run(ensure)
check(sb.get("#daily", "ab_day") == 20270107 and sb.get("@s", "ab_daily_today") == 500
      and sb.get("@s", "ab_daily_day") == 20270107,
      "已注入同日：不覆盖日期、今日最佳保留")
sb = SB({"#daily ab_day": 20270109, "@s ab_daily_day": 20270107, "@s ab_daily_today": 500})
sb.run(ensure)
check(sb.get("@s", "ab_daily_today") == 0 and sb.get("@s", "ab_daily_day") == 20270109,
      "跨日懒重置：20270107 → 20270109 时 today 清零、day=20270109")
load_txt = FN("load")
check("scoreboard players add #daily ab_day 0" in load_txt
      and "scoreboard players set #daily ab_day" not in load_txt,
      "load 只 add #daily ab_day 0 初始化、不写默认日期")

# =========================================================================== 4. apply / on_stage / run/start 顺序
apply_lines = L("daily/apply")
check(apply_lines[1] == "function abyss:daily/ensure"
      and apply_lines[hash_start:hash_end] == compute_lines,
      "daily/apply 调 daily/ensure 并内联哈希（与 show 共用同一段生成代码）")
for want in (
    "scoreboard players set #run ab_daily_on 1",
    "scoreboard players set #run ab_daily_win 0",
    "scoreboard players operation #run ab_daily_c = #d1 ab_tmp",
    "scoreboard players operation #run ab_daily_p = #d2 ab_tmp",
    "scoreboard players operation #run ab_daily_n = #d3 ab_tmp",
    "scoreboard players operation #run ab_contract = #d1 ab_tmp",
):
    check(any(ln.startswith("execute if score #daily ab_daily_pending matches 1 run ") and ln.endswith(want)
              for ln in apply_lines),
          f"daily/apply 仅 pending==1 写入：{want}")
check(any("今日签" in ln and "tellraw @s" in ln for ln in apply_lines),
      "daily/apply 发 tellraw 今日签")
check(any(ln.endswith("run function abyss:daily/on_stage") for ln in apply_lines),
      "daily/apply 调 daily/on_stage（开局词缀）")
i_on_stage = next(i for i, ln in enumerate(apply_lines) if ln.endswith("run function abyss:daily/on_stage"))
i_pclear = next(i for i, ln in enumerate(apply_lines)
                if ln.endswith("run scoreboard players set #daily ab_daily_pending 0"))
check(i_on_stage < i_pclear,
      "daily/apply 在 on_stage 之后清 pending（末尾顺序）")
check("function abyss:contract/apply" not in FN("daily/apply")
      and "不调用 contract/apply" in FN("daily/apply"),
      "daily/apply 不自行调用 contract/apply（由 run/start 之后统一调一次）")
pending_idx = next(i for i, ln in enumerate(apply_lines)
                   if ln.startswith("execute if score #daily ab_daily_pending matches 1"))
check("pending" in FN("daily/apply")
      and all(ln.startswith("execute if score #daily ab_daily_pending matches 1")
              for ln in apply_lines[pending_idx:] if not ln.startswith("#")),
      "daily/apply：哈希之后所有写/提示/词缀/pending 清零命令均以 pending==1 守护")

run_start = L("run/start")
di = next(i for i, ln in enumerate(run_start) if ln == "function abyss:daily/apply")
check(di > run_start.index("function abyss:run/clear_run_effects"),
      "run/start：daily/apply 在 clear_run_effects 之后（开局速度/缓慢不被清）")
check(di < run_start.index("scoreboard players set @s ab_gold 0")
      and di < run_start.index("function abyss:run/open_draft"),
      "run/start：daily/apply 在 @s ab_gold 0 与 open_draft 之前")
rs_txt = FN("run/start")
check("复制 @s ab_contract" in rs_txt and "contract/apply" in rs_txt and "unlock/apply" in rs_txt,
      "run/start 注释写明合并顺序：复制契约 → daily/apply → contract/apply → unlock/apply → open_draft")
check("复制 @s ab_contract -> #run ab_contract" in rs_txt
      and rs_txt.index("复制 @s ab_contract") < rs_txt.index("function abyss:daily/apply"),
      "run/start 注释中复制契约位于 daily/apply 之前")

on_stage = L("daily/on_stage")
check("execute if score #run ab_daily_on matches 1 if score #run ab_daily_p matches 3 run "
      "effect give @s minecraft:speed 60 1 true" in on_stage,
      "daily/on_stage：利 3 轻盈 → speed II 60s")
check("execute if score #run ab_daily_on matches 1 if score #run ab_daily_p matches 4 run "
      "function abyss:reward/card_random" in on_stage,
      "daily/on_stage：利 4 先手 → reward/card_random")
check("execute if score #run ab_daily_on matches 1 if score #run ab_daily_n matches 4 run "
      "effect give @s minecraft:slowness 30 0 true" in on_stage,
      "daily/on_stage：弊 4 迟滞 → slowness I 30s")
check(all("ab_daily_on matches 1" in ln for ln in on_stage if not ln.startswith("#")),
      "daily/on_stage 每条命令均守护 ab_daily_on==1")
for caller, want in (("run/next_stage", "daily/on_stage"), ("run/next_act", "daily/on_stage"),
                     ("route/complete", "daily/on_stage")):
    callers = L(caller)
    ok = (f"function abyss:{want}" in callers
          and callers.index(f"function abyss:{want}") < callers.index("function abyss:run/open_draft"))
    check(ok, f"{caller}：先 daily/on_stage 再 open_draft（先手发牌不污染 offer）")

# =========================================================================== 5. show 文案 / 按钮 / 行数
show = L("daily/show")
check(show[1] == "advancement revoke @s only abyss:daily_open",
      "daily/show 首行 revoke 进度 abyss:daily_open（可重复触发）")
check("function abyss:daily/ensure" in show and compute_lines == show[show.index("scoreboard players operation #t1 ab_tmp = #daily ab_day"):
                                                              show.index("scoreboard players add #d3 ab_tmp 1") + 1],
      "daily/show 与 daily/apply 内联同一段 ensure + 哈希生成代码")
check(any("日晷 · 每日深渊" in ln and '"objective":"ab_day"' in ln for ln in show),
      "daily/show 标题「日晷 · 每日深渊」+ 日期 #daily ab_day")
contracts = mod.daily_contract_view(game)
for cid in range(1, 11):
    cname, crule = contracts[cid]
    ln = next((x for x in show if f"score #d1 ab_tmp matches {cid} run" in x), "")
    check(f"（契约 {cid}）" in ln and cname in ln and crule in ln,
          f"daily/show 契约 {cid}：2 字名 {cname} + C3 rule")
for b in boons:
    ln = next((x for x in show if f"score #d2 ab_tmp matches {b['id']} run" in x), "")
    check(b["name"] in ln and b["rule"] in ln, f"daily/show 利 {b['name']} 文案")
for b in burdens:
    ln = next((x for x in show if f"score #d3 ab_tmp matches {b['id']} run" in x), "")
    check(b["name"] in ln and b["rule"] in ln, f"daily/show 弊 {b['name']} 文案")
check(any("今日最佳" in ln and "ab_daily_today" in ln and "历史最佳" in ln and "ab_daily_best" in ln
          and "ab_daily_bestd" in ln for ln in show),
      "daily/show 今日最佳/历史最佳（含 bestd 日期）")
check(sum(1 for ln in show if "首胜" in ln and "已领" in ln and "+5 印记" in ln) == 1
      and sum(1 for ln in show if "首胜" in ln and "未领" in ln and "+5 印记" in ln) == 1
      and sum(1 for ln in show if "首胜" in ln and "+8 印记" in ln) == 2
      and sum(1 for ln in show if "unless entity @s[tag=ab_unlock_7]" in ln and "首胜" in ln) == 2
      and sum(1 for ln in show if "if entity @s[tag=ab_unlock_7]" in ln and "首胜" in ln) == 2,
      "daily/show 首胜已领/未领 +5（带 ab_unlock_7 显示 +8，二选一）")
check(any("规则" in ln and "tellraw" in ln for ln in show), "daily/show 规则说明行")
btn = [ln for ln in show if "[开始每日]" in ln]
check(len(btn) == 1 and "/trigger ab_daily set 2" in btn[0] and '"action":"run_command"' in btn[0],
      "daily/show 按钮 [开始每日] → /trigger ab_daily set 2")
# 每次调用最多显示：标题 1 + 契约 1 + 利 1 + 弊 1 + 最佳 1 + 首胜 1 + 规则 1 + 按钮 1 = 8 ≤ 11
uncond = sum(1 for ln in show if ln.startswith("tellraw "))
grouped = {
    "contract": sum(1 for ln in show if "score #d1 ab_tmp matches" in ln and "tellraw" in ln),
    "boon": sum(1 for ln in show if "score #d2 ab_tmp matches" in ln and "tellraw" in ln),
    "burden": sum(1 for ln in show if "score #d3 ab_tmp matches" in ln and "tellraw" in ln),
    "firstwin": sum(1 for ln in show if ln.startswith("execute ") and "首胜" in ln),
}
max_lines = uncond + sum(1 for v in grouped.values() if v > 0)
check(grouped == {"contract": 10, "boon": 4, "burden": 4, "firstwin": 4} and uncond == 4
      and max_lines == 8 <= 11,
      f"daily/show 每次显示 8 行 ≤ 11（无条件 {uncond} + 4 组各 1；实际 {max_lines}）")

# 契约回退（缺 C3 数据/规则）
g2 = copy.deepcopy(game)
for c in g2["contracts"]:
    c.pop("rule", None)
    if c["id"] == 10:
        c["name"] = ""
view = mod.daily_contract_view(g2)
check(view[1][1] == "契约 1" and view[10][0] == "贪利" and view[10][1] == "契约 10",
      "契约规则缺失回退「契约 c」、名字缺失回退冻结表")

# =========================================================================== 6. start 四门 / pending
start = L("daily/start")
check(any("if entity @s[tag=ab_owner]" in ln and "你已在悬赏深渊中" in ln for ln in start),
      "daily/start 门 1：owner 拒绝并提示")
check(any("tag=!ab_owner" in ln and "ab_phase matches 1.." in ln and "已有玩家正在挑战深渊" in ln for ln in start),
      "daily/start 门 2：复活/局中（phase 1..）拒绝并提示")
check(any("tag=!ab_owner" in ln and "ab_phase matches 0 if entity @a[tag=ab_owner]" in ln
          and "已有玩家正在挑战深渊" in ln for ln in start),
      "daily/start 门 3：他人 owner 拒绝并提示")
check(any("unless entity @a[tag=ab_owner] unless dimension minecraft:overworld" in ln
          and "请先回到主世界" in ln for ln in start),
      "daily/start 门 4：非主世界拒绝并提示")
gate = "tag=!ab_owner] if score #run ab_phase matches 0 unless entity @a[tag=ab_owner] if dimension minecraft:overworld"
pending_lines = [ln for ln in start if "scoreboard players set #daily ab_daily_pending 1" in ln]
start_lines = [ln for ln in start if "function abyss:run/start" in ln]
check(len(pending_lines) == 1 and gate in pending_lines[0]
      and len(start_lines) == 1 and gate in start_lines[0],
      "daily/start 仅四门全过才置 pending=1 并调 run/start（各恰 1 行）")
check(sum(1 for ln in start if "function abyss:run/start" in ln) == 1,
      "daily/start 不绕过守卫直调 run/start")

# =========================================================================== 7. record 分数/首胜（解释器实测）
rec = L("daily/record")
rec_txt = FN("daily/record")
check(rec[1] == "function abyss:daily/ensure", "daily/record 先 daily/ensure（懒重置）")
check(all(ln.startswith("execute if score #run ab_daily_on matches 1 ") for ln in rec[2:] if not ln.startswith("#")),
      "daily/record 除 ensure 外每条命令守护 ab_daily_on==1")
check(not re.search(r"#(m|g|k) ab_tmp", rec_txt), "daily/record 不碰 #m/#g/#k")
for want in (
    "scoreboard players set #t1 ab_tmp 300",
    "scoreboard players operation #t1 ab_tmp *= #run ab_act",
    "scoreboard players set #t1 ab_tmp 100",
    "scoreboard players operation #t1 ab_tmp *= #run ab_stage",
    "scoreboard players set #t1 ab_tmp 10",
    "scoreboard players operation #t1 ab_tmp *= #run ab_kills",
    "scoreboard players operation #t1 ab_tmp = #run ab_gold_total",
    "scoreboard players set #t2 ab_tmp 2",
    "scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp",
    "scoreboard players set #t1 ab_tmp 20",
    "scoreboard players operation #t1 ab_tmp *= #run ab_run_marks",
    "scoreboard players set #t1 ab_tmp 500",
    "scoreboard players operation #t1 ab_tmp *= #run ab_daily_win",
):
    check(any(ln.endswith(want) for ln in rec), f"daily/record 系数/来源：{want}")
check("scoreboard players operation #daily ab_tmp += #t1 ab_tmp" in rec_txt
      and rec_txt.count("scoreboard players operation #daily ab_tmp += #t1 ab_tmp") == 6,
      "daily/record 六项累加到 #daily ab_tmp（act/stage/kill/gold/mark/win）")
check(any("if score #daily ab_tmp > @s ab_daily_today" in ln for ln in rec)
      and any("if score #daily ab_tmp > @s ab_daily_best" in ln for ln in rec)
      and sum(1 for ln in rec if "if score #daily ab_tmp > @s ab_daily_best" in ln) == 2
      and not any(">= @s ab_daily" in ln for ln in rec),
      "daily/record 今日/历史最佳严格 >（同分不覆盖），best 与 bestd 同条件更新")
check(any("ab_daily_win matches 1" in ln and "unless score @s ab_daily_clear = #daily ab_day" in ln
          and "scoreboard players set #t3 ab_tmp 5" in ln for ln in rec),
      "daily/record 首胜条件：胜局且 ab_daily_clear != 今日 → #t3=5")
check(any("if score #t3 ab_tmp matches 1.. if entity @s[tag=ab_unlock_7]" in ln
          and "scoreboard players set #t3 ab_tmp 8" in ln for ln in rec),
      "daily/record tag=ab_unlock_7 首胜 → #t3=8（+8）")
check(any("scoreboard players operation @s ab_marks += #t3 ab_tmp" in ln for ln in rec)
      and any("scoreboard players operation @s ab_daily_clear = #daily ab_day" in ln for ln in rec),
      "daily/record 首胜印记直接进 @s ab_marks 并写 ab_daily_clear")

def fresh_record(**kw):
    base = {
        "#run ab_daily_on": 1, "#run ab_daily_win": 0, "#run ab_act": 1, "#run ab_stage": 1,
        "#run ab_kills": 0, "#run ab_gold_total": 0, "#run ab_run_marks": 0,
        "#daily ab_day": 20270107, "#daily ab_tmp": 0, "#t3 ab_tmp": 0,
        "@s ab_daily_today": 0, "@s ab_daily_best": 0, "@s ab_daily_bestd": 0,
        "@s ab_daily_clear": 0, "@s ab_marks": 0, "@s ab_daily_day": 20270107,
    }
    base.update(kw)
    return base

# 例 1：全胜三幕 (act3 stage3 kills60 gold300 marks29 win1) → 3030
sb = SB(fresh_record(**{"#run ab_act": 3, "#run ab_stage": 3, "#run ab_kills": 60,
                        "#run ab_gold_total": 300, "#run ab_run_marks": 29, "#run ab_daily_win": 1}))
sb.run(rec)
check(sb.get("#daily", "ab_tmp") == 3030, f"record 例1 全胜得分 = 3030（实测 {sb.get('#daily', 'ab_tmp')}）")
check(sb.get("@s", "ab_daily_today") == 3030 and sb.get("@s", "ab_daily_best") == 3030
      and sb.get("@s", "ab_daily_bestd") == 20270107,
      "record 例1 today/best=3030、bestd=20270107")
check(sb.get("#t3", "ab_tmp") == 5 and sb.get("@s", "ab_marks") == 5
      and sb.get("@s", "ab_daily_clear") == 20270107,
      "record 例1 首胜 +5 进 ab_marks、ab_daily_clear=20270107")

# 例 2：第 1 幕第 2 阶段败 (act1 stage2 kills12 gold40 marks5 win0) → 740（弃局/失败也记分）
sb = SB(fresh_record(**{"#run ab_act": 1, "#run ab_stage": 2, "#run ab_kills": 12,
                        "#run ab_gold_total": 40, "#run ab_run_marks": 5, "#run ab_daily_win": 0}))
sb.run(rec)
check(sb.get("#daily", "ab_tmp") == 740, f"record 例2 败局得分 = 740（实测 {sb.get('#daily', 'ab_tmp')}）")
check(sb.get("@s", "ab_daily_today") == 740 and sb.get("@s", "ab_daily_best") == 740
      and sb.get("#t3", "ab_tmp") == 0 and sb.get("@s", "ab_marks") == 0
      and sb.get("@s", "ab_daily_clear") == 0,
      "record 例2 败局也记分但不发首胜（#t3=0、marks/clear 不变）")

# 同分不覆盖（例2 同分 740，today=740 best=800 bestd=20270101）
sb = SB(fresh_record(**{"#run ab_stage": 2, "#run ab_kills": 12, "#run ab_gold_total": 40,
                        "#run ab_run_marks": 5, "@s ab_daily_today": 740,
                        "@s ab_daily_best": 800, "@s ab_daily_bestd": 20270101}))
sb.run(rec)
check(sb.get("@s", "ab_daily_today") == 740 and sb.get("@s", "ab_daily_best") == 800
      and sb.get("@s", "ab_daily_bestd") == 20270101,
      "record 同分不覆盖 today/best/bestd（严格 >）")

# 更高分才覆盖（901 > 800 → best=901, bestd=20270107；today 更新）
sb = SB(fresh_record(**{"@s ab_daily_today": 740, "@s ab_daily_best": 800,
                        "@s ab_daily_bestd": 20270101, "#run ab_daily_win": 1}))
sb.run(rec)
check(sb.get("#daily", "ab_tmp") == 900 and sb.get("@s", "ab_daily_today") == 900
      and sb.get("@s", "ab_daily_best") == 900 and sb.get("@s", "ab_daily_bestd") == 20270107,
      "record 更高分覆盖 today/best 并更新 bestd=今日")
check(sb.get("#t3", "ab_tmp") == 5 and sb.get("@s", "ab_marks") == 5
      and sb.get("@s", "ab_daily_clear") == 20270107,
      "record 首次胜利发 +5 并写 clear")

# N7 玩家首胜 +8
sb = SB(fresh_record(**{"#run ab_daily_win": 1}), tags={"ab_unlock_7"})
sb.run(rec)
check(sb.get("#t3", "ab_tmp") == 8 and sb.get("@s", "ab_marks") == 8
      and sb.get("@s", "ab_daily_clear") == 20270107,
      "record 有 tag=ab_unlock_7：首胜 +8 进 ab_marks")

# 同日第二局：不再发首胜，但分数仍可刷新今日最佳
sb = SB(fresh_record(**{"#run ab_daily_win": 1, "#run ab_act": 2, "#run ab_stage": 1,
                        "@s ab_daily_clear": 20270107, "@s ab_daily_today": 100,
                        "@s ab_daily_best": 1000, "@s ab_daily_bestd": 20270102,
                        "@s ab_marks": 5}), tags={"ab_unlock_7"})
sb.run(rec)
check(sb.get("#t3", "ab_tmp") == 0 and sb.get("@s", "ab_marks") == 5
      and sb.get("@s", "ab_daily_clear") == 20270107,
      "record 同日第二局：不再发首胜（+5/+8 仅每日一次）")
check(sb.get("#daily", "ab_tmp") == 1200 and sb.get("@s", "ab_daily_today") == 1200
      and sb.get("@s", "ab_daily_best") == 1200 and sb.get("@s", "ab_daily_bestd") == 20270107,
      "record 同日第二局 1200 分更新今日/历史最佳与 bestd")

# 弃局（win=0）也记分
sb = SB(fresh_record())
sb.run(rec)
check(sb.get("#daily", "ab_tmp") == 400 and sb.get("@s", "ab_daily_today") == 400
      and sb.get("@s", "ab_daily_today") == 400 and sb.get("#t3", "ab_tmp") == 0,
      "record 弃局（第1幕第1阶段 win0）也记 400 分且不发首胜")

# 非每日局：record 全 no-op
sb = SB(fresh_record(**{"#run ab_daily_on": 0, "#run ab_daily_win": 1,
                        "#run ab_act": 3, "@s ab_daily_today": 7, "#t3 ab_tmp": 9,
                        "@s ab_marks": 3, "@s ab_daily_clear": 5}))
sb.run(rec)
check(sb.get("#daily", "ab_tmp") == 0 and sb.get("@s", "ab_daily_today") == 7
      and sb.get("#t3", "ab_tmp") == 9 and sb.get("@s", "ab_marks") == 3
      and sb.get("@s", "ab_daily_clear") == 5,
      "非每日局 record 不记分、不发首胜、不改 @s 分数")

# finish 接线
bank = L("finish/bank")
k_idx = next(i for i, ln in enumerate(bank) if ln == "scoreboard players operation #k ab_tmp = #run ab_kills")
rec_idx = bank.index("function abyss:daily/record")
marks_idx = next(i for i, ln in enumerate(bank) if "operation @s ab_marks += #run ab_run_marks" in ln)
check(k_idx < rec_idx < marks_idx,
      "finish/bank：daily/record 在 #k 复制之后、@s ab_marks += run_marks 之前")
victory = L("finish/victory")
check(victory[0] == "scoreboard players set #run ab_daily_win 1",
      "finish/victory 首行 #run ab_daily_win 1")
check("function abyss:finish/bank" in FN("finish/defeat") and "function abyss:finish/bank" in FN("finish/abandon"),
      "finish/defeat 与 finish/abandon 均经 finish/bank → daily/record（弃局/败局也记分）")
summary_caller = L("finish/summary")
check(summary_caller[-1] == "execute if score #run ab_daily_on matches 1 run function abyss:daily/summary",
      "finish/summary 末尾 if #run ab_daily_on==1 调 daily/summary")
summ = L("daily/summary")
summ_txt = FN("daily/summary")
check("每日得分" in summ_txt and "#daily ab_tmp" in summ_txt
      and "今日最佳" in summ_txt and "ab_daily_today" in summ_txt
      and "历史最佳" in summ_txt and "ab_daily_best" in summ_txt,
      "daily/summary：每日得分/今日最佳/历史最佳（#daily ab_tmp / today / best）")
check(any("if score #t3 ab_tmp matches 1.." in ln and "每日首胜" in ln and "#t3" in ln for ln in summ),
      "daily/summary 首胜行仅在 #t3>=1 时显示")
check(not re.search(r"#(m|g|k) ab_tmp", summ_txt), "daily/summary 不碰 #m/#g/#k")

# =========================================================================== 8. gold_mod / 丰碑荒芜 / 孤勇
gm = L("daily/gold_mod")
gm_txt = FN("daily/gold_mod")
check("scoreboard players set #t1 ab_tmp 13" in gm_txt
      and "scoreboard players operation #gold ab_tmp *= #t1 ab_tmp" in gm_txt
      and "scoreboard players set #t1 ab_tmp 10" in gm_txt
      and "scoreboard players operation #gold ab_tmp /= #t1 ab_tmp" in gm_txt,
      "daily/gold_mod 金穗：#gold *= 13 / 10")
check(gm_txt.index("ab_daily_p matches 1") < gm_txt.index("ab_daily_n matches 1")
      and "ab_daily_n matches 1" in gm_txt,
      "daily/gold_mod 同日金穗+枯水：先利后弊（×13/10 → ×7/10）")
for gold, on, p, n, want, label in (
    (100, 1, 1, 1, 91, "金穗+枯水 100 → 91（净 ×0.91）"),
    (100, 1, 1, 0, 130, "金穗 100 → 130"),
    (100, 1, 0, 1, 70, "枯水 100 → 70"),
    (100, 0, 1, 1, 100, "非每日局 gold_mod 不改金币"),
    (100, 1, 2, 0, 100, "丰碑日 gold_mod 不改金币"),
):
    sb = SB({"#gold ab_tmp": gold, "#run ab_daily_on": on, "#run ab_daily_p": p, "#run ab_daily_n": n})
    sb.run(gm)
    check(sb.get("#gold", "ab_tmp") == want, f"gold_mod 实测：{label}（got {sb.get('#gold', 'ab_tmp')}）")

cm = L("run/cleared_main")
credit_idx = cm.index("scoreboard players operation @s ab_gold += #gold ab_tmp")
gm_idx = cm.index("function abyss:daily/gold_mod")
check(gm_idx < credit_idx, "run/cleared_main：gold_mod 在 @s ab_gold 入账之前")
floor_idx = next(i for i, ln in enumerate(cm) if "score #gold ab_tmp matches ..0" in ln)
check(floor_idx < gm_idx, "run/cleared_main：gold_mod 在金币非负钳制之后")
check("daily/gold_mod" in FN("route/cleared")
      and L("route/cleared").index("function abyss:daily/gold_mod")
      < L("route/cleared").index("scoreboard players operation @s ab_gold += #gold ab_tmp"),
      "route/cleared：入账前调用 daily/gold_mod")
check("daily/gold_mod" in FN("rift/cleared")
      and L("rift/cleared").index("function abyss:daily/gold_mod")
      < L("rift/cleared").index("scoreboard players operation @s ab_gold += #gold ab_tmp"),
      "rift/cleared：入账前调用 daily/gold_mod")
check("ab_daily_p matches 2" in FN("run/cleared_main") and "ab_daily_n matches 2" in FN("run/cleared_main"),
      "run/cleared_main：丰碑 p==2 +1 / 荒芜 n==2 -1 已接")
i_p = next(i for i, ln in enumerate(cm) if "ab_daily_p matches 2" in ln)
i_n = next(i for i, ln in enumerate(cm) if "ab_daily_n matches 2" in ln)
# 第 10 轮合并决策：relic19 / 丰碑 / 荒芜 都计入固定加值 #bonus（倍率之后），
# 由 marks_award 统一做下限 0 与 #run 入账（cleared_main 不再对 #marks 操作/下限/入账）
i_bank = next(i for i, ln in enumerate(cm) if "function abyss:marks_award" in ln)
i_boss = next(i for i, ln in enumerate(cm) if "ab_stage matches 3" in ln and "add #bonus ab_tmp 2" in ln)
check(i_boss < i_p < i_n < i_bank,
      "run/cleared_main 印记顺序：悬赏令残页 → 丰碑 +1 → 荒芜 -1 → marks_award（固定加值 #bonus，倍率之后）")
check("add #bonus ab_tmp 1" in cm[i_p] and "remove #bonus ab_tmp 1" in cm[i_n],
      "丰碑 +1 / 荒芜 -1 计入固定加值 #bonus（不乘猎杀倍率）")
award = FN("marks_award")
check("scoreboard players operation #run ab_run_marks += #marks ab_tmp" in award
      and "matches ..0" in award,
      "marks_award 负责 #marks 下限 0 与 #run ab_run_marks 入账")
check("ab_daily" not in FN("route/cleared") and "ab_daily" not in FN("rift/cleared"),
      "route/cleared 与 rift/cleared 的印记不受每日丰碑/荒芜影响（岔路印记不变）")

reroll = L("run/reroll_request")
i_init = reroll.index("scoreboard players set #t1 ab_tmp 5")
i_reroll = next(i for i, ln in enumerate(reroll) if "ab_daily_n matches 3" in ln)
i_disc = next(i for i, ln in enumerate(reroll) if "ab_relic" in ln or "reroll_discount" in ln or "remove #t1 ab_tmp" in ln)
check(i_init < i_reroll < i_disc and "scoreboard players add #t1 ab_tmp 2" in reroll[i_reroll],
      "run/reroll_request：孤勇 +2 在 #t1 初始化后、遗物折扣前")
sb = SB({"#t1 ab_tmp": 5, "#run ab_daily_on": 1, "#run ab_daily_n": 3})
sb.run([reroll[i_reroll]])
check(sb.get("#t1", "ab_tmp") == 7, "孤勇实测：重抽价 5 → 7")
sb = SB({"#t1 ab_tmp": 5, "#run ab_daily_on": 1, "#run ab_daily_n": 1})
sb.run([reroll[i_reroll]])
check(sb.get("#t1", "ab_tmp") == 5, "非孤勇日重抽价不变")

# =========================================================================== 9. triggers / interaction / advancement / admin / e2e
trig = FN("player/triggers")
check("execute if score @s ab_daily matches 1 run function abyss:daily/show" in trig
      and "execute if score @s ab_daily matches 2 run function abyss:daily/start" in trig,
      "player/triggers：ab_daily 1→daily/show、2→daily/start")
trig_lines = L("player/triggers")
after = trig_lines.index("execute if score @s ab_daily matches 2 run function abyss:daily/start")
check("scoreboard players set @s ab_daily 0" in trig and "scoreboard players enable @s ab_daily" in trig
      and after < trig_lines.index("scoreboard players set @s ab_daily 0"),
      "player/triggers：ab_daily dispatch 在清零/enable 之前，清零+enable 保留")
check(sum(1 for ln in trig_lines if "run function" in ln and "@s ab_daily" in ln) == 2,
      "player/triggers：ab_daily 恰 2 条 dispatch（1/2；其余值忽略）")

setup = L("world/setup")
daily_setup = [ln for ln in setup if "ab_daily_int" in ln and not ln.startswith("#")]
check(len(daily_setup) == 2 and any("# C4 W3 日晷" in ln for ln in setup),
      "world/setup 追加日晷 2 条命令（kill + summon）+ 注释")
i_kill = next(i for i, ln in enumerate(setup) if "kill @e[type=minecraft:interaction,tag=ab_daily_int]" in ln)
i_sum = next(i for i, ln in enumerate(setup) if "summon minecraft:interaction" in ln and "ab_daily_int" in ln)
check(i_kill < i_sum, "world/setup：先 kill 同 tag 再 summon（防重复）")
sum_ln = setup[i_sum]
check('Tags:["ab_daily_int"]' in sum_ln and "1876.5 252.0 2103.5" in sum_ln
      and "response:1b" in sum_ln and "width:" in sum_ln and "height:" in sum_ln,
      "日晷 interaction @ 1876.5/252.0/2103.5（旧 camp 南墙），tag ab_daily_int，response 1b")
check(any("(1876,252,2103)" in ln for ln in setup),
      "world/setup 注释记录冻结坐标 (1876,252,2103)")
check("1876.5 252.0 2103.5" in sum_ln, "日晷位置 = 冻结坐标中心 (1876,252,2103)+0.5")

adv = json.loads(files.get("data/abyss/advancements/daily_open.json", "{}"))
crit = adv.get("criteria", {}).get("c", {})
check(crit.get("trigger") == "minecraft:player_interacted_with_entity"
      and crit.get("conditions", {}).get("entity", {}).get("type") == "minecraft:interaction"
      and 'Tags:["ab_daily_int"]' in crit.get("conditions", {}).get("entity", {}).get("nbt", ""),
      "advancement abyss:daily_open：右键 interaction ab_daily_int")
check(adv.get("rewards", {}).get("function") == "abyss:daily/show",
      "advancement abyss:daily_open rewards → abyss:daily/show")

check(FN("admin/set_day") == "scoreboard players set #daily ab_day 20270107\n",
      "admin/set_day = scoreboard players set #daily ab_day 20270107")
check(FN("admin/set_day_alt") == "scoreboard players set #daily ab_day 20270109\n",
      "admin/set_day_alt = scoreboard players set #daily ab_day 20270109")
check(FN("admin/daily_pending") == "scoreboard players set #daily ab_daily_pending 1\n",
      "admin/daily_pending = scoreboard players set #daily ab_daily_pending 1")
check(mod.daily_hash(20270107, daily)[2:] == (10, 3, 4)
      and mod.daily_hash(20270109, daily)[2:] == (1, 3, 2),
      "e2e 固定日 20270107→10/3/4、跨日 20270109→1/3/2")
check("function abyss:admin/set_day" in (TOOLS / "e2e_v4.py").read_text(encoding="utf-8"),
      "e2e_v4.py 源码含 allow-list 条目 function abyss:admin/set_day")
for cmd, want_ok, label in (
    ("function abyss:admin/set_day", True, "allow-list 接受 function abyss:admin/set_day"),
    ("function abyss:admin/set_day_alt", True, "allow-list 接受 function abyss:admin/set_day_alt"),
    ("function abyss:admin/daily_pending", True, "allow-list 接受 function abyss:admin/daily_pending"),
    ("function abyss:admin/reset", True, "allow-list 仍接受 function abyss:admin/reset"),
    ("function abyss:daily/show", False, "allow-list 拒绝 function abyss:daily/show"),
    ("function abyss:run/start", False, "allow-list 拒绝 function abyss:run/start"),
    ("function abyss:admin/set_day_x", False, "allow-list 拒绝 function abyss:admin/set_day_x"),
    ("trigger ab_daily set 2", False, "allow-list 拒绝 trigger ab_daily set 2"),
    ("scoreboard players set #daily ab_day 20270109", False, "allow-list 拒绝 RCON 直接 scoreboard set 日期"),
    ("tp AbyssBot 0 0 0", False, "allow-list 拒绝 tp"),
    ("give AbyssBot golden_apple 64", False, "allow-list 拒绝 give"),
):
    ok, why = e2e.rcon_command_allowed(cmd)
    check(ok == want_ok, f"{label} ({why})")

# =========================================================================== 10. cleanup / 持久字段
cleanup_txt = FN("run/cleanup")
check("scoreboard players set #daily ab_daily_pending 0" in cleanup_txt,
      "run/cleanup 追加 #daily ab_daily_pending 0")
check(all(name not in cleanup_txt for name in
          ("ab_daily_best ", "ab_daily_bestd", "ab_daily_today", "ab_daily_day", "ab_daily_clear")),
      "run/cleanup 不触碰 5 个每日持久字段")
check("scoreboard players set #daily ab_day" not in cleanup_txt and "scoreboard players reset" not in cleanup_txt.replace("reset * ab_hud", ""),
      "run/cleanup 不清 #daily ab_day")
check("function abyss:run/reset_scores" in cleanup_txt
      and all(name not in FN("run/reset_scores") for name in
              ("ab_daily_best", "ab_daily_bestd", "ab_daily_today", "ab_daily_day", "ab_daily_clear")),
      "run/reset_scores 不清每日持久字段（cleanup 经 reset_scores 仍保留）")
pt = FN("player/tick")
check(all(f"execute unless score @s {o} matches 0.. run scoreboard players add @s {o} 0" in pt
          for o in ("ab_daily_best", "ab_daily_bestd", "ab_daily_today", "ab_daily_day", "ab_daily_clear")),
      "player/tick 对 5 个每日持久字段缺省补 0")

# =========================================================================== 11. 数据驱动（改数据即改生成）
g3 = copy.deepcopy(game)
g3["daily"]["boons"][0]["name"] = "测试"
g3["daily"]["boons"][2]["seconds"] = 45
g3["daily"]["score"]["act"] = 321
g3["daily"]["first_win"]["marks_n7"] = 9
files3 = mod.build_pack(g3)
check("测试" in files3["data/abyss/functions/daily/show.mcfunction"],
      "数据驱动：改 boons[0].name → daily/show 跟随（无 build 硬编码文案）")
check("effect give @s minecraft:speed 45 1 true" in files3["data/abyss/functions/daily/on_stage.mcfunction"],
      "数据驱动：改轻盈 seconds 60→45 → daily/on_stage 跟随")
check("scoreboard players set #t1 ab_tmp 321" in files3["data/abyss/functions/daily/record.mcfunction"],
      "数据驱动：改 score.act 300→321 → daily/record 系数字面量跟随")
check("scoreboard players set #t3 ab_tmp 9" in files3["data/abyss/functions/daily/record.mcfunction"],
      "数据驱动：改 first_win.marks_n7 8→9 → daily/record 跟随")

# =========================================================================== 12. lint / 专名
ui_ok = True
for b in boons + burdens:
    for field in ("name", "rule"):
        text = b[field]
        ok_cls = lint_corpus.classify_game_path(f"daily.{'boons' if b in boons else 'burdens'}[0].{field}") == "ui"
        ok_lint = lint_corpus.lint_text("ui", text)["ok"]
        if not (ok_cls and ok_lint):
            ui_ok = False
check(ui_ok, "daily 4 利 4 弊 name/rule：game.json 分类 ui 且 textlint ui 通过")
check({"薄暮", "丰饶", "贫困", "猎杀", "复苏", "重赏", "轻装", "增援", "偷闲", "贪利"} <= set(lint_corpus.PROPER_NOUNS),
      "C3 契约 10 名在 lint_corpus.PROPER_NOUNS 白名单内（daily/show 引用）")
rep = lint_corpus.lint_corpus()
check(rep["ok"] and rep["counts"]["unclassified"] == 0 and rep["counts"]["violations"] == 0,
      f"lint_corpus 全量：0 违规 / 0 未分类（texts={rep['counts']['texts']}）")
check(rep["counts"]["texts"] == 1474 and rep["counts"]["ui"] == 361
      and rep["counts"]["narrative"] == 1026 and rep["counts"]["stele"] == 87,
      "lint_corpus 计数：texts=1474（stele 87 / narrative 1026 / ui 361；W2 合并后全量）")
check(rep["counts"]["pack_files"] == 1453, "lint_corpus pack_files = 1453（W2 合并后全量）")
check(all(f"data/abyss/functions/{n}.mcfunction" in files for n in
          ("daily/ensure", "daily/apply", "daily/on_stage", "daily/show",
           "daily/start", "daily/record", "daily/summary", "daily/gold_mod",
           "admin/set_day", "admin/set_day_alt", "admin/daily_pending")),
      "11 个 daily/admin 函数文件全部生成")

print()
if FAILS:
    print(f"RESULT: {PASSED} PASS, {len(FAILS)} FAIL")
    for f in FAILS:
        print("  FAIL:", f)
    raise SystemExit(1)
print(f"RESULT: {PASSED} PASS, 0 FAIL")
if PASSED < 80:
    print(f"RESULT: FAIL (only {PASSED} PASS < 80)")
    raise SystemExit(1)
raise SystemExit(0)
