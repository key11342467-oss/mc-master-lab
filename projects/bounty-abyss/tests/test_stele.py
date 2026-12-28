#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B1 战记碑生成器 + 文本 lint 离线单测。

运行: python projects/bounty-abyss/tests/test_stele.py
约定沿用 tests/test_build.py：直接脚本、逐条 PASS/FAIL、结尾 RESULT: PASS/FAIL、退出码 0/1。
只读 tools/textlint.py、tools/stele.py 与 tests/evidence/stele-sim-summary.json；
CLI 用例的临时文件全写在系统临时目录（结束时删除），不落仓库。
"""
from __future__ import annotations

import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
TOOLS = PROJECT / "tools"
TEXTLINT = TOOLS / "textlint.py"
STELE = TOOLS / "stele.py"
EVIDENCE = PROJECT / "tests" / "evidence" / "stele-sim-summary.json"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import textlint  # noqa: E402
import stele  # noqa: E402

PY = sys.executable
FAILS: list[str] = []
N = {"pass": 0, "fail": 0}


def check(cond: bool, label: str, detail: str = "") -> None:
    if cond:
        N["pass"] += 1
        print("PASS: " + label)
    else:
        N["fail"] += 1
        FAILS.append(label)
        print("FAIL: " + label + (("  [" + detail + "]") if detail else ""))


def rules(res: dict) -> set[str]:
    return {v["rule"] for v in res.get("violations", [])}


def warn_rules(res: dict) -> set[str]:
    return {w["rule"] for w in res.get("warnings", [])}


def run_cli(script: Path, *args: str, stdin: str | None = None, timeout: int = 240):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    return subprocess.run(
        [PY, str(script), *args],
        input=stdin,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=timeout,
    )


# =========================================================================== #
# 1. textlint：公共 API 与字数
# =========================================================================== #

GOOD = "它走过三条路，没有回头。"


def test_textlint_api() -> None:
    r = textlint.lint(GOOD)
    check(
        isinstance(r, dict) and set(r) == {"ok", "violations", "warnings", "chars"},
        "lint 返回 {ok, violations, warnings, chars}",
        str(sorted(r) if isinstance(r, dict) else type(r)),
    )
    check(r["ok"] is True and r["violations"] == [] and r["chars"] == 10 and r["warnings"] == [],
          "合规碑文 ok=True / 0 违规 / 0 警告 / 10 字", str(r))
    check(textlint.count_cjk("它走过三条路，没有回头。 ！？…\n\t") == 10, "字数只计 CJK（标点/空白不计）")
    try:
        textlint.lint(GOOD, kind="weird")
        bad_kind = False
    except ValueError:
        bad_kind = True
    check(bad_kind, "lint(kind=非法) 抛 ValueError")
    try:
        textlint.lint(123)
        bad_type = False
    except TypeError:
        bad_type = True
    check(bad_type, "lint(非 str 非 dict) 抛 TypeError")

    # 字数边界
    s8 = "走过三条路未回头"
    check(textlint.count_cjk(s8) == 8 and textlint.lint(s8)["ok"] is True, "字数下界 8 字通过（8 字）")
    s40 = "它走过三条路又折回泉边看过告示听过钟声最后停在此处没有留下名字只在石上留了个记号"
    check(textlint.count_cjk(s40) == 40 and textlint.lint(s40)["ok"] is True,
          "字数上界 40 字通过（40 字）", f"chars={textlint.count_cjk(s40)} r={textlint.lint(s40)['violations']}")
    s41 = s40 + "了"
    r41 = textlint.lint(s41)
    check(r41["ok"] is False and rules(r41) == {"char_count"} and r41["chars"] == 41,
          "41 字 → char_count（且仅此一条）", str(r41["violations"]))
    r7 = textlint.lint("走过三条路未回")
    check(r7["ok"] is False and "char_count" in rules(r7), "7 字 → char_count")
    rn = textlint.lint("此处长眠者。", kind="narrative")
    check(rn["ok"] is True and rn["chars"] == 5, "narrative 模式不查字数（5 字通过）")


# =========================================================================== #
# 2. textlint：比喻词（含「好像」与「影像」白名单）
# =========================================================================== #

def test_metaphor() -> None:
    samples = {
        "仿佛": "它站在路口，仿佛回到了原地。",
        "宛如": "它站在路口，宛如回到了原地。",
        "好似": "它站在路口，好似回到了原地。",
        "犹如": "它站在路口，犹如回到了原地。",
        "如同": "它站在路口，如同回到了原地。",
        "似乎": "它站在路口，似乎回到了原地。",
        "好像": "它站在路口，好像回到了原地。",
    }
    for w, text in samples.items():
        r = textlint.lint(text)
        check(r["ok"] is False and "metaphor" in rules(r), f"比喻词「{w}」→ metaphor", f"{text} → {rules(r)}")
    r = textlint.lint("它站在路口，像一棵树。")
    check(r["ok"] is False and rules(r) == {"metaphor"}, "单字「像」→ metaphor")
    # 「好像」不能被「像」白名单误救：上面已覆盖；再确认「影像」等不误伤
    whitelist_ok = [
        "它站在路口，看见自己的影像。",
        "它站在路口，看见自己的图像。",
        "它站在路口，看见自己的画像。",
        "它站在路口，看见自己的肖像。",
        "它站在路口，路边有一尊雕像。",
        "它站在路口，路边有一尊佛像。",
    ]
    for text in whitelist_ok:
        r = textlint.lint(text)
        check(r["ok"] is True and "metaphor" not in rules(r), f"「像」白名单不误伤：{text}", str(r["violations"]))


# =========================================================================== #
# 3. textlint：「不是X，是Y」
# =========================================================================== #

def test_not_x_is_y() -> None:
    r = textlint.lint("它不是怕黑，是累了。")
    check(r["ok"] is False and rules(r) == {"not_x_is_y"}, "「不是X，是Y」→ not_x_is_y", str(r["violations"]))
    r = textlint.lint("它不是怕黑，而是累了。")
    check(r["ok"] is False and "not_x_is_y" in rules(r), "「不是X，而是Y」→ not_x_is_y")
    r = textlint.lint("它没有回头，是怕黑。")
    check(r["ok"] is True and "not_x_is_y" not in rules(r), "反例：无「不是」→ 不误伤", str(r["violations"]))
    r = textlint.lint("它不是怕黑，只是累了。")
    check(r["ok"] is True and "not_x_is_y" not in rules(r), "反例：「不是…只是…」不命中给定正则")


# =========================================================================== #
# 4. textlint：顿悟词 / 解释词
# =========================================================================== #

def test_epiphany_and_explanation() -> None:
    eph = {
        "突然明白": "它站在路口，突然明白。",
        "忽然明白": "它站在路口，忽然明白。",
        "突然懂了": "它站在路口，突然懂了。",
        "忽然懂了": "它站在路口，忽然懂了。",
        "突然醒悟": "它站在路口，突然醒悟。",
        "幡然醒悟": "它站在路口，幡然醒悟。",
        "恍然大悟": "它站在路口，恍然大悟。",
        "明白过来": "它站在路口，明白过来。",
        "意识到": "它站在路口，意识到路断了。",
        "懂了": "它站在路口，忽然懂了。",
    }
    for w, text in eph.items():
        r = textlint.lint(text)
        check(r["ok"] is False and "epiphany" in rules(r), f"顿悟「{w}」→ epiphany", f"{text} → {rules(r)}")

    exp = {
        "因为": "它站在路口，因为路断了。",
        "所以": "路断了，所以它站住了。",
        "这意味着": "门开着，这意味着路还在。",
        "原来": "它站在路口，原来路断了。",
        "也就是说": "门开着，也就是说路还在。",
        "换句话说": "门开着，换句话说路还在。",
        "其实": "它站在路口，其实路断了。",
    }
    for w, text in exp.items():
        r = textlint.lint(text)
        check(r["ok"] is False and "explanation" in rules(r), f"解释词「{w}」→ explanation", f"{text} → {rules(r)}")
    r = textlint.lint("它原来住在泉边，后来走了。")
    check(r["ok"] is False and "explanation" in rules(r), "「原来」作时间义也硬禁（零容忍）", str(r["violations"]))
    r = textlint.lint("它站在路口，没有回头。")
    check(r["ok"] is True and "explanation" not in rules(r), "反例：无解释词 → 不误伤")


# =========================================================================== #
# 5. textlint：游戏术语
# =========================================================================== #

REQUIRED_GAME_TERMS = {
    "debuff", "buff", "解锁", "任务", "奖励", "系统", "判定", "进度", "等级", "经验",
    "HP", "存档", "读档", "成就", "提示", "玩家", "角色", "技能", "冷却", "回合",
    "击杀", "血量", "金币", "卡牌", "秘卷", "遗物", "商店", "事件", "Boss", "首领",
    "战斗", "敌人", "关卡", "房间",
}


def test_game_terms() -> None:
    check(REQUIRED_GAME_TERMS <= set(textlint.GAME_TERMS), "GAME_TERMS 覆盖题面列出的 34 个术语",
          str(sorted(REQUIRED_GAME_TERMS - set(textlint.GAME_TERMS))))
    missing = []
    for term in textlint.GAME_CJK_TERMS:
        text = f"它站在路口，这里写着「{term}」。"
        r = textlint.lint(text)
        if not (r["ok"] is False and "game_term" in rules(r)):
            missing.append((term, sorted(rules(r))))
    check(not missing, f"GAME_CJK_TERMS 全表 {len(textlint.GAME_CJK_TERMS)} 词均命中 game_term", str(missing[:6]))
    latin_missing = []
    for term in ("HP", "hp", "buff", "debuff", "Boss", "boss", "BOSS"):
        text = f"它站在路口，这里写着「{term}」。"
        r = textlint.lint(text)
        if not (r["ok"] is False and "game_term" in rules(r)):
            latin_missing.append((term, sorted(rules(r))))
    check(not latin_missing, "拉丁术语 HP/buff/debuff/Boss（大小写）均命中 game_term", str(latin_missing))
    r = textlint.lint("它完成任务，拿到奖励。")
    check(r["ok"] is False and "game_term" in rules(r), "自然句「完成任务，拿到奖励」→ game_term")
    r = textlint.lint("它买了商人的东西，货少了一件。")
    check(r["ok"] is True and "game_term" not in rules(r), "反例：世界侧说法「商人的东西」不误伤")
    r = textlint.lint("那件事，碑没有记下。")
    check(r["ok"] is True and "game_term" not in rules(r), "反例：「那件事」不是术语「事件」")


# =========================================================================== #
# 6. textlint：肉体禁词（单字根 / 复合 / 白名单 / 心 / 发）
# =========================================================================== #

def test_body_words() -> None:
    # 单字根：逐字正例（引述式帧，保证只触发 body）
    for ch in textlint.BODY_STRICT_SINGLE:
        text = f"它站在路口，这里写着「{ch}」。"
        r = textlint.lint(text)
        check(r["ok"] is False and rules(r) == {"body"}, f"肉体单字根「{ch}」→ body", f"{text} → {rules(r)}")
    # 复合黑名单全表（含「头发/心脏/双手/手里/十指」等）
    fail = []
    for w in textlint.BODY_COMPOUNDS:
        text = f"它站在路口，这里写着「{w}」。"
        r = textlint.lint(text)
        if not (r["ok"] is False and "body" in rules(r)):
            fail.append((w, sorted(rules(r))))
    check(not fail, f"BODY_COMPOUNDS 全表 {len(textlint.BODY_COMPOUNDS)} 词均命中 body", str(fail[:6]))
    # 自然句正例
    natural_bad = [
        ("头发", "它站在路口，头发被风吹乱。"),
        ("心脏", "它站在路口，心脏还在跳。"),
        ("心肌", "它站在路口，心肌还在跳。"),
        ("皮肤", "它站在路口，皮肤发凉。"),
        ("神经", "它站在路口，神经还在跳。"),
        ("双手", "它站在路口，双手还在抖。"),
        ("手里", "它站在路口，手里握着旧钱。"),
        ("血", "它站在路口，血还在流。"),
        ("指", "它站在路口，指着第三条路。"),
        ("掌心", "它站在路口，掌心朝上。"),
        ("足", "它站在路口，足下是石板。"),
    ]
    for label, text in natural_bad:
        r = textlint.lint(text)
        check(r["ok"] is False and "body" in rules(r), f"自然句肉体禁词「{label}」→ body", f"{text} → {rules(r)}")
    # 非肉体白名单：指/手/足/掌
    whitelist_ok = [
        "它站在路口，路标指向荒原。",
        "它站在路口，遇见一位高手。",
        "它站在路口，对手没有回头。",
        "它站在路口，给掌柜留了话。",
        "它站在路口，掌握着三条路。",
        "它给路人指路，没有回头。",
        "干粮足够撑到天黑。",
    ]
    misses = []
    for text in whitelist_ok:
        r = textlint.lint(text)
        if not (r["ok"] is True and "body" not in rules(r)):
            misses.append((text, sorted(rules(r))))
    check(not misses, "指/手/足/掌 非肉体白名单 7 词不误伤", str(misses))
    # 心：中心/向心/核心 放行（单独出现）
    for text in ("它站在路口，中心的灯亮着。", "它站在路口，那是一条向心的路。", "它站在路口，那是营地的核心。"):
        r = textlint.lint(text)
        check(r["ok"] is True and "body" not in rules(r), f"「心」语素豁免：{text}", str(r["violations"]))
    r = textlint.lint("它站在路口，心里记着路。")
    check(r["ok"] is False and "body" in rules(r), "非豁免「心里」→ body")
    r = textlint.lint("中心的灯照着核心的路。")
    check(r["ok"] is False and "body" in rules(r) and any("连用" in v["detail"] for v in r["violations"]),
          "「心」连用 2 次（中心+核心）→ body（≤1）", str(r["violations"]))
    r = textlint.lint("中心的灯照着心里的路。")
    check(r["ok"] is False and "body" in rules(r), "豁免语素 + 非豁免「心里」→ body")
    # 「发」：只禁头发义；发现/出发/发生 放行
    for text in ("它站在路口，发现路断了。", "它站在路口，从泉边出发。", "它站在路口，这里发生过一件事。"):
        r = textlint.lint(text)
        check(r["ok"] is True and "body" not in rules(r), f"「发」非头发义放行：{text}", str(r["violations"]))
    r = textlint.lint("它站在路口，这里写着「发」。")
    check(r["ok"] is True, "单字「发」不硬禁（只禁「头发」等复合词）", str(r["violations"]))


# =========================================================================== #
# 7. textlint：警告（排比/音高/双读法字段）与 lint_stele
# =========================================================================== #

def test_warnings_and_lint_stele() -> None:
    r = textlint.lint("它走过一条路。它看过一盏灯。它数过一回。")
    check(r["ok"] is True and "parallelism" in warn_rules(r), "排比粗检：三句同长度±1 → parallelism 警告（不违规）",
          str(r))
    r = textlint.lint("它看见无比壮丽的灯。")
    check(r["ok"] is True and r["violations"] == [] and "pitch" in warn_rules(r),
          "音高：壮丽+无比 堆叠 → pitch 警告（不违规）", str(r))
    r = textlint.lint("它看见壮丽的灯，没有回头。")
    check(r["ok"] is True and "pitch" not in warn_rules(r), "音高：单个宏大词不触发 pitch", str(r["warnings"]))

    good_stele = {
        "text": GOOD, "readings": ["甲：它不肯回头。", "乙：它不敢回头。"],
        "ambiguity_kind": "评价", "subject_state": "有主语", "coverage": ["primary", "consequence"],
    }
    r = textlint.lint_stele(good_stele)
    check(r["ok"] is True and r["chars"] == 10 and r["violations"] == [], "lint_stele 合法碑候选 → ok=True")

    # 缺 readings / 数量不对 / 空解读
    for label, patch in (
        ("缺 readings", {"readings": None}),
        ("readings 只有 1 条", {"readings": ["甲"]}),
        ("readings 有 3 条", {"readings": ["甲", "乙", "丙"]}),
        ("readings 含空串", {"readings": ["甲", "  "]}),
        ("ambiguity_kind 非法", {"ambiguity_kind": "因果"}),
        ("subject_state 非法", {"subject_state": "旁观"}),
        ("coverage 为空", {"coverage": []}),
    ):
        d = dict(good_stele)
        if patch.get("readings", "keep") is None and "readings" in patch:
            d.pop("readings")
        else:
            d.update(patch)
        r = textlint.lint_stele(d)
        expected_rule = {
            "缺 readings": "readings", "readings 只有 1 条": "readings", "readings 有 3 条": "readings",
            "readings 含空串": "readings", "ambiguity_kind 非法": "ambiguity_kind",
            "subject_state 非法": "subject_state", "coverage 为空": "coverage",
        }[label]
        check(r["ok"] is False and expected_rule in rules(r), f"lint_stele 硬校验：{label} → {expected_rule}",
              f"{label} → {sorted(rules(r))}")
    r = textlint.lint_stele({"text": "它站在路口，像一棵树。", "readings": ["甲", "乙"],
                             "ambiguity_kind": "时间", "subject_state": "无主语", "coverage": ["primary"]})
    check(r["ok"] is False and "metaphor" in rules(r), "lint_stele 文本违规原样上报（metaphor）")
    try:
        textlint.lint_stele("x")
        ok1 = False
    except TypeError:
        ok1 = True
    check(ok1, "lint_stele(非 dict) 抛 TypeError")
    try:
        textlint.lint_stele({"readings": ["a", "b"]})
        ok2 = False
    except ValueError:
        ok2 = True
    check(ok2, "lint_stele 缺 text 抛 ValueError")

    # lint(dict)：readings 类问题只算警告（非硬违规），硬字段在 lint_stele 才毙
    d = {"text": GOOD, "readings": ["只有一条"], "ambiguity_kind": "因果", "subject_state": "旁观"}
    r = textlint.lint(d)
    check(r["ok"] is True and {"readings", "ambiguity_kind", "subject_state"} <= warn_rules(r),
          "lint(stele dict)：readings/ambiguity_kind/subject_state 缺失或非法 → 警告级",
          str(r["warnings"]))
    r = textlint.lint({"text": GOOD})
    check(r["ok"] is True and "readings" in warn_rules(r), "lint(stele dict)：缺 readings → 仅 warning")


# =========================================================================== #
# 8. textlint CLI
# =========================================================================== #

def test_textlint_cli(TMP: Path) -> None:
    good_txt = TMP / "good.txt"
    good_txt.write_text(GOOD + "\n", encoding="utf-8")
    bad_txt = TMP / "bad.txt"
    bad_txt.write_text("它不是怕黑，是累了。", encoding="utf-8")

    p = run_cli(TEXTLINT, "--file", str(good_txt))
    check(p.returncode == 0 and "[OK]" in p.stdout and "0 violation" in p.stdout,
          "textlint CLI --file 正例 → 退出 0 / [OK]", p.stdout.strip()[:120])
    p = run_cli(TEXTLINT, "--file", str(bad_txt))
    check(p.returncode == 1 and "[FAIL]" in p.stdout and "not_x_is_y" in p.stdout,
          "textlint CLI --file 反例 → 退出 1 / [FAIL] + 规则名", p.stdout.strip()[:160])
    p = run_cli(TEXTLINT, "--file", str(bad_txt), "--json")
    try:
        obj = json.loads(p.stdout)
    except json.JSONDecodeError:
        obj = None
    check(p.returncode == 1 and isinstance(obj, dict) and obj["ok"] is False
          and [v["rule"] for v in obj["violations"]] == ["not_x_is_y"] and obj["chars"] == 8
          and obj.get("source", "").endswith("bad.txt"),
          "textlint CLI --json：ok=false / 1 violation / chars=8 / source", str(obj)[:160] if obj else p.stdout[:120])

    p = run_cli(TEXTLINT, "--stdin", stdin=GOOD)
    check(p.returncode == 0 and "[OK]" in p.stdout, "textlint CLI --stdin 正例 → 退出 0")
    st_good = json.dumps({"text": GOOD, "readings": ["甲", "乙"], "ambiguity_kind": "时间",
                          "subject_state": "有主语", "coverage": ["primary"]}, ensure_ascii=False)
    p = run_cli(TEXTLINT, "--stdin", stdin=st_good)
    check(p.returncode == 0 and "[OK]" in p.stdout, "textlint CLI --stdin JSON stele（合法）→ 退出 0")
    st_bad = json.dumps({"text": GOOD, "readings": ["仅一条"], "ambiguity_kind": "时间",
                         "subject_state": "有主语", "coverage": ["primary"]}, ensure_ascii=False)
    p = run_cli(TEXTLINT, "--stdin", stdin=st_bad)
    check(p.returncode == 1 and "readings" in p.stdout, "textlint CLI --stdin JSON stele（readings 不足）→ 退出 1")
    p = run_cli(TEXTLINT, "--stdin", "--kind", "narrative", stdin="此处长眠者。")
    check(p.returncode == 0 and "[OK]" in p.stdout, "textlint CLI --kind narrative 短文本不查字数 → 退出 0")
    p = run_cli(TEXTLINT, "--file", str(TMP / "nope.txt"))
    check(p.returncode != 0 and "文件不存在" in (p.stderr + p.stdout), "textlint CLI 文件不存在 → 非 0 清晰报错")


# =========================================================================== #
# 9. stele：模板库结构 / 槽位 / 全库 lint
# =========================================================================== #

def test_library() -> None:
    from stele import AVOID_LABELS, CATEGORIES, RELIC_WORLD, SHOP_ITEMS, WHITE_TEMPLATES, FALLBACK_TEMPLATES

    check(stele.category_count() == len(CATEGORIES) == 23 and stele.category_count() >= 12,
          "材料类别 23 类（≥12）")
    check(stele.image_count() == 80 and sum(len(s["images"]) for s in CATEGORIES.values()) == 80,
          "世界侧意象共 80 张（23 类各 ≥3 张）")
    bad_small = [(k, len(s["images"])) for k, s in CATEGORIES.items() if len(s["images"]) < 3]
    check(not bad_small, "每类 ≥3 种意象", str(bad_small))
    kinds = {s["kind"] for s in CATEGORIES.values()}
    check(kinds == {"free", "event"}, "类别分 free（路线/中止/次数/旧物）与 event（12 事件）两类")
    state_keys = ("none", "subject", "paradox", "other")
    bad_state = [(cat, img["id"], k) for cat, s in CATEGORIES.items() for img in s["images"]
                 for k in state_keys if not isinstance(img.get(k), str) or not img[k]]
    check(not bad_state, "每张意象四态齐全（无主语/有主语/矛盾/他者）→ 每类 ≥4 种句式", str(bad_state[:4]))
    bad_read = []
    for cat, s in CATEGORIES.items():
        for img in s["images"]:
            rd = img.get("reading")
            if not (isinstance(rd, tuple) and len(rd) == 3 and rd[0] in stele.AMBIGUITY_KINDS
                    and all(isinstance(x, str) and x.strip() for x in rd[1:]) and rd[1] != rd[2]):
                bad_read.append((cat, img["id"], rd))
    check(not bad_read, "每张意象都带双读法（歧义类型 ∈ 时间/施受/评价，两条解读不空且不同）", str(bad_read[:3]))

    # 全库 lint：23 类 × 80 图 × 4 态 × 3 组槽位 = 960 条
    relic = next(iter(RELIC_WORLD.values()))
    base = {"act": 2, "stage": 1, "n": 2, "k": 2, "r": relic, "at": "老兵面前"}
    variants = [base, dict(base, act=1, n=1, k=1, at="泉边"), dict(base, act=3, n=11, k=3, r="一枚旧钱")]
    total = 0
    bad = []
    for cat, s in CATEGORIES.items():
        for img in s["images"]:
            for key in state_keys:
                for slots in variants:
                    total += 1
                    text = stele.fill_slots(img[key], slots)
                    r = textlint.lint(text, kind="stele")
                    if not r["ok"]:
                        bad.append((cat, img["id"], key, text, [v["rule"] for v in r["violations"]]))
    check(total == 960 and not bad, f"模板库全量 lint：{total} 条（80 图 × 4 态 × 3 槽位）全部通过，0 违规",
          str(bad[:4]))

    # 白碑 / 兜底模板也全部过 lint（含 readings）
    bad_tpl = []
    for tpl in list(WHITE_TEMPLATES) + list(FALLBACK_TEMPLATES):
        d = {"text": tpl["text"], "readings": [tpl["reading"][1], tpl["reading"][2]],
             "ambiguity_kind": tpl["reading"][0], "subject_state": "有主语", "coverage": ["primary"]}
        r = textlint.lint_stele(d)
        if not r["ok"]:
            bad_tpl.append((tpl["id"], r["violations"]))
    check(len(WHITE_TEMPLATES) >= 4 and len(FALLBACK_TEMPLATES) >= 4 and not bad_tpl,
          "白碑 4 条 + 兜底 4 条模板全部通过 lint_stele", str(bad_tpl))

    # 中文数字 / 槽位
    cases = {1: "一", 2: "二", 3: "三", 10: "十", 11: "十一", 15: "十五", 20: "二十", 21: "二十一",
             30: "三十", 38: "三十八", 99: "九十九"}
    bad_num = [(n, stele.cn_num(n), s) for n, s in cases.items() if stele.cn_num(n) != s]
    check(not bad_num, "cn_num：一/二/十/十一/二十/三十八/九十九 等 11 例", str(bad_num))
    check(stele.fill_slots("{n}次，{nt}次", {"n": 2}) == "二次，两次"
          and stele.fill_slots("{kt}件", {"k": 2}) == "两件"
          and stele.fill_slots("{nt}次", {"n": 3}) == "三次"
          and stele.fill_slots("第{n}次", {"n": 2}) == "第二次"
          and stele.fill_slots("{k}件", {"k": 2}) == "二件",
          "fill_slots：{nt}/{kt} 在 n=2 用「两」，{n}/{k} 与第{n}次仍用「二」")
    try:
        stele.fill_slots("{unknown}", {})
        key_err = False
    except KeyError:
        key_err = True
    check(key_err, "fill_slots 缺槽位抛 KeyError（不做静默替换）")
    t = stele.render_image("relic", "rl-count", "有主语", {"k": 2, "r": "一枚旧钱"})
    check(t == "它带走了两件旧物，没有惊动谁。", "render_image 渲染（旧物计数=两件，不含「留名」撞词）", t)
    check(set(WHITE_TEMPLATES[0]) >= {"id", "text", "reading"} and all(len(t["reading"]) == 3 for t in WHITE_TEMPLATES),
          "白碑/兜底模板带 reading 三元组")


# =========================================================================== #
# 10. stele：主语四态权重
# =========================================================================== #

def test_subject_state_weights() -> None:
    check(stele.subject_state_weights(0) == (60, 30, 5, 5), "新碑权重 = (有 60, 无 30, 矛盾 5, 他者 5)")
    check(all(sum(stele.subject_state_weights(a)) == 100 for a in range(-2, 12)), "各碑龄权重和恒为 100")
    check(stele.subject_state_weights(5) == stele.subject_state_weights(9) == (30, 28, 21, 21),
          "碑龄 5+ 夹到老碑权重 (30, 28, 21, 21)")
    ws = [stele.subject_state_weights(a) for a in range(stele.MAX_AGE + 1)]
    check(all(ws[i][0] >= ws[i + 1][0] for i in range(len(ws) - 1))
          and all(ws[i][2] <= ws[i + 1][2] and ws[i][3] <= ws[i + 1][3] for i in range(len(ws) - 1)),
          "碑越老：有主语单调降，矛盾/他者单调升")

    def shares(age: int, n: int = 6000) -> dict[str, float]:
        rng = random.Random(20261229 + age)
        cnt = {s: 0 for s in stele.SUBJECT_STATES}
        for _ in range(n):
            cnt[stele.roll_subject_state(rng, age)] += 1
        return {s: c / n for s, c in cnt.items()}

    s0 = shares(0)
    check(abs(s0["有主语"] - 0.60) <= 0.10, "纯掷签 6000 次（age0）：有主语 ≈60%±10", f"{s0['有主语']:.3f}")
    check(abs(s0["无主语"] - 0.30) <= 0.10, "纯掷签 6000 次（age0）：无主语 ≈30%±10", f"{s0['无主语']:.3f}")
    check(abs(s0["矛盾主语"] - 0.05) <= 0.04, "纯掷签 6000 次（age0）：矛盾主语 ≈5%±4", f"{s0['矛盾主语']:.3f}")
    check(abs(s0["他者主语"] - 0.05) <= 0.04, "纯掷签 6000 次（age0）：他者主语 ≈5%±4", f"{s0['他者主语']:.3f}")
    s5 = shares(5)
    check(abs(s5["有主语"] - 0.30) <= 0.10 and abs(s5["无主语"] - 0.28) <= 0.10,
          "纯掷签 6000 次（age5 老碑）：有主语≈30% / 无主语≈28%", f"{s5}")
    check(abs(s5["矛盾主语"] - 0.21) <= 0.08 and abs(s5["他者主语"] - 0.21) <= 0.08,
          "纯掷签 6000 次（age5 老碑）：矛盾/他者 ≈21%", f"{s5}")
    check(s5["有主语"] < s0["有主语"] - 0.15, "老碑「有主语」显著低于新碑")


# =========================================================================== #
# 11. stele：run_log 校验
# =========================================================================== #

def test_run_log_validation() -> None:
    minimal = {"outcome": "victory", "finished_act": 3, "finished_stage": 3}
    norm = stele.validate_run_log(minimal)
    check(norm["run_id"] == "run" and norm["seed"] == 0 and norm["prior_steles"] == []
          and norm["aborted"] == [] and norm["bosses"] == [], "validate_run_log：缺省字段补默认值")
    check(stele.validate_run_log({"run_id": "r1", "seed": 5, "outcome": "defeat", "finished_act": 2,
                                  "finished_stage": 1})["finished_act"] == 2, "validate_run_log：合法精简 log 通过")

    def bad_case(label: str, log, needle: str) -> None:
        try:
            stele.validate_run_log(log)
            ok, msg = False, "未抛异常"
        except stele.RunLogError as exc:
            ok, msg = needle in str(exc), str(exc)
        except Exception as exc:  # noqa: BLE001
            ok, msg = False, f"抛了 {type(exc).__name__}: {exc}"
        check(ok, f"run_log 校验：{label} → RunLogError 含「{needle}」", msg)

    base = {"outcome": "victory", "finished_act": 3, "finished_stage": 3}
    bad_case("非对象", [], "run_log 必须是")
    bad_case("run_id 空串", dict(base, run_id=""), "run_id")
    bad_case("seed 非整数", dict(base, seed="x"), "seed")
    bad_case("缺 outcome", {"finished_act": 3, "finished_stage": 3}, "outcome")
    bad_case("outcome 非法", dict(base, outcome="win"), "outcome")
    bad_case("缺 finished_act", {"outcome": "victory", "finished_stage": 3}, "finished_act")
    bad_case("finished_act 越界", dict(base, finished_act=4), "finished_act")
    bad_case("finished_stage 越界", dict(base, finished_stage=0), "finished_stage")
    bad_case("bosses 元素非字符串", dict(base, bosses=[1]), "bosses[0]")
    bad_case("routes 节点缺 node", dict(base, routes=[{"act": 1}]), "routes[0].node")
    bad_case("routes 节点 act 越界", dict(base, routes=[{"act": 9, "node": "fight"}]), "routes[0].act")
    bad_case("events 缺 key", dict(base, events=[{"option": 1}]), "events[0].key")
    bad_case("events option=0", dict(base, events=[{"key": "altar", "option": 0}]), "events[0].option")
    bad_case("events effects 非对象", dict(base, events=[{"key": "altar", "option": 1, "effects": "x"}]),
             "events[0].effects")
    bad_case("shop gold 为负", dict(base, shop=[{"item": "relic", "gold": -1}]), "shop[0].gold")
    bad_case("relics 元素非字符串", dict(base, relics=[3]), "relics[0]")
    bad_case("aborted kind 非法", dict(base, aborted=[{"kind": "flee"}]), "aborted[0].kind")
    bad_case("aborted act 越界", dict(base, aborted=[{"kind": "death", "act": 0}]), "aborted[0].act")
    bad_case("kills 为字符串", dict(base, kills="5"), "kills")
    bad_case("prior_steles 含非字符串", dict(base, prior_steles=["旧碑", 5]), "prior_steles[1]")
    try:
        stele.generate({"outcome": "win"})
        gen_err = False
    except stele.RunLogError:
        gen_err = True
    check(gen_err, "generate(非法 run_log) 抛 RunLogError（不是 KeyError/崩溃）")


# =========================================================================== #
# 12. stele：generate 覆盖 / 白碑 / 兜底 / 取值 / 确定性
# =========================================================================== #

def mk_log(**kw):
    log = {
        "run_id": "t", "seed": 7, "outcome": "victory", "finished_act": 3, "finished_stage": 3,
        "bosses": [], "routes": [], "events": [], "shop": [], "relics": [],
        "kills": 0, "deaths": 0, "aborted": [], "gold": 0, "marks": 0, "heal": 0, "rerolls": 0,
        "prior_steles": [],
    }
    log.update(kw)
    return log


def build_logs() -> dict[str, dict]:
    def L(name: str, **kw):
        log = mk_log(run_id=name, seed=1000 + len(name))
        log.update(kw)
        return log

    blood = {"key": "blood_spring", "option": 1, "option_label": "饮下泉水", "effects": {"hp": 8, "gold": -5}}
    return {
        "victory_full": L("victory_full", outcome="victory", finished_act=3, finished_stage=3,
                          bosses=["a1", "a2", "a3"],
                          routes=[{"act": 1, "node": "fight"}, {"act": 1, "node": "event"},
                                  {"act": 2, "node": "elite"}, {"act": 2, "node": "rest"},
                                  {"act": 3, "node": "fight"}],
                          events=[dict(blood, act=1),
                                  {"key": "dice_gamble", "option": 1, "option_label": "押 10 金",
                                   "effects": {"gold": 20}, "act": 2},
                                  {"key": "altar", "option": 1, "option_label": "献祭鲜血",
                                   "effects": {"hp": -8, "card": True}, "act": 3}],
                          shop=[{"item": "relic", "gold": 18}, {"item": "heal", "gold": 10}],
                          relics=["blood_stone", "echo_bell"], kills=38, gold=47, marks=9, heal=16, rerolls=1),
        "defeat_abort": L("defeat_abort", outcome="defeat", finished_act=2, finished_stage=2,
                          bosses=["a1"],
                          routes=[{"act": 1, "node": "fight"}, {"act": 2, "node": "fight"}],
                          events=[{"key": "stone_tablet", "option": 1, "option_label": "解读（50% 成功）",
                                   "effects": {"hp": -4}, "act": 2}],
                          relics=["hunter_totem"], kills=17, deaths=1,
                          aborted=[{"kind": "death", "act": 2, "stage": 2}]),
        "abandon_mixed": L("abandon_mixed", outcome="abandon", finished_act=1, finished_stage=2,
                           routes=[{"act": 1, "node": "fight"}, {"act": 1, "node": "event"}],
                           events=[dict(blood, act=1),
                                   {"key": "dice_gamble", "option": 3, "option_label": "不赌",
                                    "effects": {}, "act": 1}],
                           kills=5, aborted=[{"kind": "abandon", "act": 1, "stage": 2}]),
        "left_event_only": L("left_event_only", outcome="abandon", finished_act=1, finished_stage=1,
                             routes=[{"act": 1, "node": "event"}],
                             events=[{"key": "dice_gamble", "option": 3, "option_label": "不赌",
                                      "effects": {}, "act": 1}]),
        "event_blood": L("event_blood", outcome="abandon", finished_act=2, finished_stage=1,
                         routes=[{"act": 2, "node": "event"}], events=[dict(blood, act=2)]),
        "event_altar": L("event_altar", outcome="abandon", finished_act=1, finished_stage=2,
                         routes=[{"act": 1, "node": "event"}],
                         events=[{"key": "altar", "option": 2, "option_label": "祈祷",
                                  "effects": {"gold": -6, "marks": 2}, "act": 1}]),
        "death_only": L("death_only", outcome="defeat", finished_act=3, finished_stage=1,
                        deaths=1, aborted=[{"kind": "death", "act": 3, "stage": 1}]),
        "abandon_only": L("abandon_only", outcome="abandon", finished_act=2, finished_stage=1,
                          aborted=[{"kind": "abandon", "act": 2, "stage": 1}]),
        "boss_only": L("boss_only", outcome="victory", finished_act=3, finished_stage=3,
                       bosses=["a1", "a2", "a3"]),
        "shop_relic": L("shop_relic", outcome="abandon", finished_act=1, finished_stage=2,
                        routes=[{"act": 1, "node": "shop"}],
                        shop=[{"item": "relic", "gold": 18}, {"item": "card", "gold": 12}],
                        relics=["echo_bell"], gold=-30),
        "fled_run": L("fled_run", outcome="abandon", finished_act=1, finished_stage=2,
                      routes=[{"act": 1, "node": "elite"}, {"act": 1, "node": "fight"}],
                      kills=6, aborted=[{"kind": "fled", "act": 1, "stage": 2, "node": "elite"}]),
        "counts_only": L("counts_only", outcome="abandon", finished_act=1, finished_stage=2,
                         routes=[{"act": 1, "node": "event"}], kills=15),
        "avoid_event": L("avoid_event", outcome="abandon", finished_act=2, finished_stage=2,
                         routes=[{"act": 2, "node": "event"}],
                         events=[{"key": "wounded", "option": 3, "option_label": "无视",
                                  "effects": {}, "act": 2}]),
        "rest_only": L("rest_only", outcome="abandon", finished_act=1, finished_stage=2,
                       routes=[{"act": 1, "node": "rest"}]),
        "elite_only": L("elite_only", outcome="abandon", finished_act=1, finished_stage=2,
                        routes=[{"act": 1, "node": "elite"}]),
        "fight_only": L("fight_only", outcome="abandon", finished_act=1, finished_stage=2,
                        routes=[{"act": 1, "node": "fight"}], kills=3),
        "shop_only": L("shop_only", outcome="abandon", finished_act=1, finished_stage=1,
                       shop=[{"item": "relic", "gold": 18}]),
        "relic_only": L("relic_only", outcome="abandon", finished_act=1, finished_stage=1,
                        relics=["echo_bell"]),
    }


COVER_EXPECT = {
    "victory_full": {"primary", "consequence"},
    "defeat_abort": {"death", "abort", "primary", "consequence"},
    "abandon_mixed": {"abandon", "abort", "primary", "consequence"},
    "left_event_only": {"avoid", "abort", "primary"},
    "event_blood": {"blood_spring", "primary", "consequence"},
    "event_altar": {"altar", "primary", "consequence"},
    "death_only": {"death", "abort", "primary"},
    "abandon_only": {"abandon", "abort", "primary"},
    "boss_only": {"boss", "primary", "consequence"},
    "shop_relic": {"relic", "primary", "consequence"},
    "fled_run": {"fled", "abort", "primary", "consequence"},
    "counts_only": {"counts", "primary", "consequence"},
    "avoid_event": {"avoid", "abort", "primary"},
    "rest_only": {"rest", "primary", "consequence"},
    "elite_only": {"elite", "primary", "consequence"},
    "fight_only": {"fight", "primary", "consequence"},
    "shop_only": {"shop", "primary", "consequence"},
    "relic_only": {"relic", "primary", "consequence"},
}


def test_generate_candidates() -> None:
    logs = build_logs()
    results = {}
    for name, log in logs.items():
        res = stele.generate(log, seed=20261229)
        results[name] = res
        cands, ch = res["candidates"], res["chosen"]
        ok_struct = (
            len(cands) == 3
            and len({c["text"] for c in cands}) == 3
            and all(c["lint"]["ok"] for c in cands)
            and res["lint"]["ok"] and res["lint"]["candidate_violations"] == 0
            and ch["lint"]["ok"] and ch.get("chosen") is True
            and ch["text"] == cands[res["chosen_index"]]["text"]
            and all(8 <= c["chars"] <= 40 for c in cands)
            and all(len(c["readings"]) == 2 and c["ambiguity_kind"] in stele.AMBIGUITY_KINDS for c in cands)
            and len({c["ambiguity_kind"] for c in cands}) >= 2
            and res["white"] is False and res["fallback"] is False
        )
        check(ok_struct, f"{name}: 3 候选互异 / 全过 lint / 字数 8–40 / 歧义类型≥2")
        eligible = [c for c in cands if c["lint"]["ok"] and set(res["required"]) <= set(c["coverage"])]
        shortest = min(c["chars"] for c in eligible) if eligible else None
        ok_pick = (
            bool(eligible)
            and ch["chars"] == shortest
            and ch["chars"] == min(c["chars"] for c in eligible)
            and set(res["required"]) <= set(ch["coverage"])
            and any(c["text"] == ch["text"] and c["chars"] == shortest for c in eligible)
        )
        check(ok_pick, f"{name}: chosen 覆盖 required 且为合格候选中 CJK 最短",
              f"req={res['required']} chosen_chars={ch['chars']} shortest={shortest} cov={ch['coverage']}")
        exp = COVER_EXPECT[name]
        check(exp <= set(ch["coverage"]), f"{name}: chosen.coverage ⊇ {sorted(exp)}", str(ch["coverage"]))

    # 聚合不变量
    check(all(not (r["white"] and r["fallback"]) for r in results.values()), "白碑与兜底互斥（18 局）")
    check(all(set(r["required"]) <= set(r["chosen"]["coverage"]) for r in results.values()),
          "18 局 chosen 全覆盖 required")
    check(all("primary" in r["chosen"]["coverage"] for r in results.values()),
          "18 局 chosen 均含 primary")


def test_white_and_fallback() -> None:
    white_logs = {
        "white_empty": mk_log(run_id="white_empty", seed=201, outcome="victory",
                              finished_act=3, finished_stage=3),
        "white_pass_event": mk_log(run_id="white_pass_event", seed=202, outcome="abandon",
                                   finished_act=2, finished_stage=1,
                                   routes=[{"act": 2, "node": "event"}]),
        "white_pass_shop": mk_log(run_id="white_pass_shop", seed=203, outcome="abandon",
                                  finished_act=1, finished_stage=3,
                                  routes=[{"act": 1, "node": "shop"}, {"act": 1, "node": "event"}]),
    }
    white_texts = {t["text"] for t in stele.WHITE_TEMPLATES}
    for name, log in white_logs.items():
        res = stele.generate(log, seed=20261229)
        cands, ch = res["candidates"], res["chosen"]
        check(res["white"] is True and res["fallback"] is False and res["required"] == ["primary", "white"],
              f"{name}: 白碑（无后果且无中止）→ white=True / required=[primary,white]",
              f"white={res['white']} fallback={res['fallback']} req={res['required']}")
        check(len(cands) == 3 and len({c["text"] for c in cands}) == 3 and all(c["lint"]["ok"] for c in cands)
              and ch["lint"]["ok"] and ch["chars"] == min(c["chars"] for c in cands)
              and {"primary", "white"} <= set(ch["coverage"]),
              f"{name}: 3 条白碑候选互异 / 全过 lint / 取最短 / 覆盖 white+primary",
              f"cands={[c['text'] for c in cands]} chosen={ch['text']} cov={ch['coverage']}")
        check(all(c["text"] in white_texts for c in cands) and all(c["coverage"] == ["primary", "white"] for c in cands),
              f"{name}: 候选全部来自白碑模板库（4 条取 3）")

    # 有后果/有中止的局不能落成白碑
    for name, log in build_logs().items():
        res = stele.generate(log, seed=20261229)
        if res["white"]:
            check(False, f"{name}: 非白碑局被误判为白碑")
            break
    else:
        check(True, "18 个非白碑局均未被误判为白碑")

    # ---- 兜底：不可译主材 / 不可能覆盖 ----
    fb_logs = {
        "fb_unknown_event": (
            mk_log(run_id="fb_unknown_event", seed=301, outcome="abandon", finished_act=2, finished_stage=1,
                   events=[{"key": "mystery_gate", "option": 1, "option_label": "推开", "effects": {"gold": 6}}]),
            "primary_untranslatable", ["primary", "consequence"],
        ),
        "fb_unknown_relic": (
            mk_log(run_id="fb_unknown_relic", seed=302, outcome="abandon", finished_act=1, finished_stage=1,
                   relics=["unknown_totem"]),
            "primary_untranslatable", ["primary", "consequence"],
        ),
        "fb_unknown_node": (
            mk_log(run_id="fb_unknown_node", seed=303, outcome="abandon", finished_act=1, finished_stage=1,
                   routes=[{"act": 1, "node": "mystery_room"}]),
            "primary_untranslatable", ["primary", "consequence"],
        ),
        "fb_no_cover": (
            mk_log(run_id="fb_no_cover", seed=304, outcome="defeat", finished_act=2, finished_stage=2,
                   aborted=[{"kind": "death", "act": 2, "stage": 2}],
                   events=[{"key": "unknown_omen", "option": 1, "option_label": "细看", "effects": {"marks": 2}}]),
            "no_covering_candidate", ["primary", "abort", "consequence"],
        ),
    }
    fb_texts = {t["text"] for t in stele.FALLBACK_TEMPLATES}
    for name, (log, reason, req) in fb_logs.items():
        res = stele.generate(log, seed=20261229)
        cands, ch = res["candidates"], res["chosen"]
        check(res["fallback"] is True and res["white"] is False and res["fallback_reason"] == reason
              and res["required"] == req,
              f"{name}: 兜底 fallback=True / reason={reason} / required={req}",
              f"fb={res['fallback']} reason={res['fallback_reason']} req={res['required']}")
        fails = [v["rule"] for c in cands for v in c["lint"]["violations"]]
        ok = (len(cands) == 3 and len({c["text"] for c in cands}) == 3 and not fails
              and ch["lint"]["ok"] and set(req) <= set(ch["coverage"])
              and set(req) <= set(stele.FALLBACK_COVERAGE)
              and all(c["text"] in fb_texts for c in cands)
              and any(c["text"] == ch["text"] for c in cands) and ch.get("chosen") is True)
        check(ok, f"{name}: 3 条兜底候选互异 / 全过 lint / 取最短且覆盖全 required / 来自兜底模板库",
              f"fails={fails} cov={ch['coverage']} texts={[c['text'] for c in cands]}")


def test_pick_chosen_and_fallback_branches() -> None:
    # pick_chosen 纯函数分支
    def c(text: str, chars: int, cov, ok: bool = True, tb: int = 0) -> dict:
        return {"text": text, "chars": chars, "coverage": list(cov), "lint": {"ok": ok}, "tiebreak": tb}

    check(stele.pick_chosen([], ["primary"]) is None, "pick_chosen：空候选 → None")
    check(stele.pick_chosen([c("甲", 9, ["primary", "consequence"], ok=False)], ["primary"]) is None,
          "pick_chosen：全部 lint 不过 → None")
    check(stele.pick_chosen([c("甲", 9, ["primary"]), c("乙", 10, ["primary"])], ["primary", "consequence"]) is None,
          "pick_chosen：全部不覆盖 required → None")
    cands = [
        c("短但不覆盖", 8, ["primary"], tb=1),
        c("甲", 12, ["primary", "consequence"], tb=50),
        c("乙", 9, ["primary", "consequence"], tb=200),
        c("丙", 9, ["primary", "consequence"], tb=100),
        c("丁", 9, ["primary", "consequence"], ok=False, tb=0),
    ]
    check(stele.pick_chosen(cands, ["primary", "consequence"]) == 3,
          "pick_chosen：取合格候选里最短；并列取 tiebreak 小者；忽略不覆盖/不过 lint 的")
    tie = [c("甲", 9, ["primary"], tb=5), c("乙", 9, ["primary"], tb=5), c("丙", 9, ["primary"], tb=7)]
    check(stele.pick_chosen(tie, ["primary"]) == 0, "pick_chosen：最短且 tiebreak 并列 → 取下标小者")

    # generate 的兜底分支：用假候选生成器注入异常
    log = build_logs()["victory_full"]
    orig = stele.build_normal_candidates
    fallback_texts = {t["text"] for t in stele.FALLBACK_TEMPLATES}

    def fake_cands(items):
        def _fn(log_, primary, second, counts_mat, state, rng):
            out = []
            for i, (text, ok, cov) in enumerate(items):
                out.append({
                    "candidate_id": f"c{i + 1}", "text": text, "subject_state": state,
                    "readings": ["甲", "乙"], "ambiguity_kind": "时间", "coverage": list(cov),
                    "materials": [], "pattern": "solo", "tiebreak": i,
                    "chars": textlint.count_cjk(text),
                    "lint": {"ok": ok, "violations": [] if ok else [{"rule": "fake", "detail": "", "span": None}],
                             "warnings": [], "chars": textlint.count_cjk(text)},
                })
            return out
        return _fn

    branches = {
        "candidate_lint_failed": [
            ("它走过三条路，没有回头。", False, ["primary", "consequence"]),
            ("它站在路口，没有回头。", False, ["primary", "consequence"]),
            ("它停在路口，风也停了。", False, ["primary", "consequence"]),
        ],
        "candidate_duplicate": [
            ("它走过三条路，没有回头。", True, ["primary", "consequence"]),
            ("它走过三条路，没有回头。", True, ["primary", "consequence"]),
            ("它走过三条路，没有回头。", True, ["primary", "consequence"]),
        ],
        "no_covering_candidate": [
            ("它走过三条路，没有回头。", True, ["primary"]),
            ("它站在路口，没有回头。", True, ["primary"]),
            ("它停在路口，风也停了。", True, ["primary"]),
        ],
    }
    try:
        for reason, items in branches.items():
            stele.build_normal_candidates = fake_cands(items)
            res = stele.generate(log, seed=20261229)
            ok = (res["fallback"] is True and res["fallback_reason"] == reason and res["lint"]["ok"]
                  and len(res["candidates"]) == 3 and all(c["lint"]["ok"] for c in res["candidates"])
                  and res["chosen"]["lint"]["ok"]
                  and set(res["required"]) <= set(res["chosen"]["coverage"])
                  and all(c["text"] in fallback_texts for c in res["candidates"]))
            check(ok, f"generate 兜底分支：{reason} → 回退安全兜底且全过 lint / 覆盖 required",
                  f"reason={res['fallback_reason']} texts={[c['text'] for c in res['candidates']]}")
    finally:
        stele.build_normal_candidates = orig
    # 恢复后正常路径不受影响
    res = stele.generate(log, seed=20261229)
    check(res["fallback"] is False and res["lint"]["ok"], "monkeypatch 复原后 generate 回到正常候选路径")


def test_determinism_and_age() -> None:
    logs = build_logs()

    def canon(res: dict) -> str:
        return json.dumps(res, ensure_ascii=False, sort_keys=True)

    a = stele.generate(logs["victory_full"], seed=20261229)
    b = stele.generate(logs["victory_full"], seed=20261229)
    check(canon(a) == canon(b), "确定性：victory_full 同 seed 复跑完全一致")
    c = stele.generate(logs["victory_full"], seed=999)
    check(c["seed"] == 999 and c["lint"]["ok"] and len(c["candidates"]) == 3,
          "seed 覆盖：--seed 生效并写回结果")
    d = stele.generate(dict(logs["victory_full"]), seed=20261229)
    check(canon(a) == canon(d), "确定性：同内容 run_log 深拷贝复跑一致")
    for name, log in logs.items():
        r1 = stele.generate(log, seed=424242)
        r2 = stele.generate(log, seed=424242)
        if canon(r1) != canon(r2):
            check(False, f"确定性：{name} 同 seed 复跑不一致")
            break
    else:
        check(True, "确定性：18 局同 seed 复跑全部一致")
    # 白碑 / 兜底也确定
    wlog = mk_log(run_id="w-det", seed=77, outcome="victory", finished_act=3, finished_stage=3)
    w1 = stele.generate(wlog, seed=20261229)
    w2 = stele.generate(wlog, seed=20261229)
    check(canon(w1) == canon(w2) and w1["white"] is True, "确定性：白碑同 seed 复跑一致")
    flog = mk_log(run_id="f-det", seed=78, outcome="abandon", finished_act=2, finished_stage=1,
                  events=[{"key": "mystery_gate", "option": 1, "option_label": "推开", "effects": {"gold": 6}}])
    f1 = stele.generate(flog, seed=20261229)
    f2 = stele.generate(flog, seed=20261229)
    check(canon(f1) == canon(f2) and f1["fallback"] is True, "确定性：兜底同 seed 复跑一致")
    # 碑龄：prior_steles 长度 → stele_age（封顶 5）
    l1 = mk_log(run_id="age-1", seed=1, outcome="victory", finished_act=3, finished_stage=3,
                bosses=["a1"], prior_steles=["旧碑甲"])
    l3 = mk_log(run_id="age-3", seed=2, outcome="victory", finished_act=3, finished_stage=3,
                bosses=["a1"], prior_steles=["甲", "乙", "丙"])
    l9 = mk_log(run_id="age-9", seed=3, outcome="victory", finished_act=3, finished_stage=3,
                bosses=["a1"], prior_steles=["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬"])
    check(stele.generate(l1, seed=7)["stele_age"] == 1
          and stele.generate(l3, seed=7)["stele_age"] == 3
          and stele.generate(l9, seed=7)["stele_age"] == 5,
          "碑龄：stele_age = min(len(prior_steles), 5)")


# =========================================================================== #
# 13. stele CLI 与 --simulate
# =========================================================================== #

def test_stele_cli(TMP: Path) -> None:
    logs = build_logs()
    log_path = TMP / "run_victory_full.json"
    log_path.write_text(json.dumps(logs["victory_full"], ensure_ascii=False, indent=1), encoding="utf-8")

    p = run_cli(STELE, "--log", str(log_path), "--json")
    try:
        obj = json.loads(p.stdout)
    except json.JSONDecodeError:
        obj = None
    check(p.returncode == 0 and isinstance(obj, dict)
          and len(obj.get("candidates", [])) == 3 and len(obj.get("chosen", {})) > 0
          and obj.get("lint", {}).get("ok") is True and obj.get("white") is False and obj.get("fallback") is False,
          "stele CLI --log --json：退出 0 / 3 候选 + chosen + lint.ok", (p.stderr or p.stdout)[:160])
    p2 = run_cli(STELE, "--log", str(log_path), "--json")
    check(p2.returncode == 0 and p2.stdout == p.stdout, "stele CLI --log --json：两次运行 stdout 完全一致（确定性）")
    if isinstance(obj, dict) and obj.get("candidates"):
        check(all(8 <= c["chars"] <= 40 for c in obj["candidates"]) and obj["candidates"][0]["candidate_id"] == "c1",
              "stele CLI 输出候选含 c1/c2/c3 与字数")

    p = run_cli(STELE, "--log", str(log_path))
    check(p.returncode == 0 and "chosen:" in p.stdout and "c1" in p.stdout and "c3" in p.stdout
          and "lint:" in p.stdout, "stele CLI --log 人类可读输出含 3 候选 / chosen / lint")
    p = run_cli(STELE, "--log", str(log_path), "--json", "--seed", "123")
    seed_ok = False
    try:
        seed_ok = json.loads(p.stdout).get("seed") == 123
    except json.JSONDecodeError:
        pass
    check(p.returncode == 0 and seed_ok, "stele CLI --seed 123 覆盖 run_log.seed")

    # 白碑 log 经 CLI 输出
    wlog = {"run_id": "cli-white", "seed": 5, "outcome": "victory", "finished_act": 3, "finished_stage": 3}
    wpath = TMP / "run_white.json"
    wpath.write_text(json.dumps(wlog, ensure_ascii=False), encoding="utf-8")
    p = run_cli(STELE, "--log", str(wpath), "--json")
    try:
        wobj = json.loads(p.stdout)
    except json.JSONDecodeError:
        wobj = {}
    check(p.returncode == 0 and wobj.get("white") is True and wobj.get("chosen", {}).get("coverage") == ["primary", "white"],
          "stele CLI 白碑 log → white=true / coverage=[primary,white]")

    # 错误路径
    bad_path = TMP / "run_bad.json"
    bad_path.write_text(json.dumps({"run_id": "bad", "outcome": "win", "finished_act": 1, "finished_stage": 1}),
                        encoding="utf-8")
    p = run_cli(STELE, "--log", str(bad_path))
    check(p.returncode == 2 and "RunLogError" in p.stderr and "outcome" in p.stderr,
          "stele CLI 非法 run_log → 退出 2 / stderr 含 RunLogError + 字段名", p.stderr.strip()[:160])
    p = run_cli(STELE, "--log", str(TMP / "missing.json"))
    check(p.returncode == 2 and "找不到 run_log 文件" in p.stderr, "stele CLI 文件不存在 → 退出 2 / 清晰报错")
    p = run_cli(STELE)
    check(p.returncode == 2 and ("--log" in p.stderr or "需要" in p.stderr), "stele CLI 无参数 → 退出 2（usage）")


def test_simulate_cli(TMP: Path) -> None:
    out1 = TMP / "sim1.json"
    p1 = run_cli(STELE, "--simulate", "200", "--seed", "20261229", "--out", str(out1), timeout=300)
    check(p1.returncode == 0, "--simulate 200 --seed 20261229 退出码 0", (p1.stderr or p1.stdout)[-300:])
    check("RESULT: PASS" in p1.stdout, "simulate stdout 含 RESULT: PASS", p1.stdout[-300:])
    check("candidates: 600 total / lint ok 600 / violations 0" in p1.stdout,
          "simulate stdout：600 候选 / 600 过 lint / 0 违规", p1.stdout[-500:])
    s1 = None
    try:
        s1 = json.loads(out1.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        check(False, "simulate --out 写出合法 JSON", repr(exc))
    if not isinstance(s1, dict):
        return
    sim = s1.get("sim", {})
    check(sim.get("runs") == 200 and sim.get("candidates") == 600 and sim.get("candidates_lint_ok") == 600
          and sim.get("violations") == 0 and sim.get("warnings") == 0 and sim.get("seed") == 20261229,
          "summary.sim：200 局 / 600 候选 / 600 通过 / 0 违规 / 0 警告", str(sim))
    inv = s1.get("invariants", {})
    check(inv.get("all_ok") is True and inv.get("candidates_lint_ok") is True
          and inv.get("chosen_covers_required") is True and inv.get("candidates_distinct") is True
          and inv.get("ambiguity_kinds_ge2") is True and inv.get("deterministic") is True,
          "summary.invariants：lint / 覆盖 / 互异 / 歧义≥2 / 确定性 全 True", str(inv))
    check(inv.get("white_cases") == 8 and inv.get("fallback_cases") == 12 and s1.get("white") == 8
          and s1.get("fallback") == 12 and sum(s1.get("fallback_reasons", {}).values()) == 12
          and set(s1.get("fallback_reasons", {})) == {"primary_untranslatable", "no_covering_candidate"},
          "summary：白碑 8 / 兜底 12（primary_untranslatable + no_covering_candidate）",
          str(s1.get("fallback_reasons")))
    cc = s1.get("chosen_chars", {})
    check(8 <= cc.get("min", 0) and cc.get("max", 999) <= 40 and sum(cc.get("buckets", {}).values()) == 200
          and 8 <= cc.get("mean", 0) <= 40,
          "summary.chosen_chars：min≥8 / max≤40 / 分桶合计 200 / mean 合理", str(cc))
    ss = s1.get("subject_states", {})
    tot = sum(ss.get(k, 0) for k in ("有主语", "无主语", "矛盾主语", "他者主语"))
    sh = ss.get("share", {})
    check(tot == 180 and 0.45 <= sh.get("有主语", 0) <= 0.75 and 0.18 <= sh.get("无主语", 0) <= 0.42
          and sh.get("矛盾主语", 1) <= 0.15 and sh.get("他者主语", 1) <= 0.15,
          "summary.subject_states：非白非兜底 180 局；有主语≈57% / 无主语≈27% / 矛盾·他者 各≤15%", str(ss))
    a0 = s1.get("subject_states_age0", {})
    a0n = sum(a0.get(k, 0) for k in ("有主语", "无主语", "矛盾主语", "他者主语"))
    check(a0n >= 60 and 0.45 <= a0.get("share", {}).get("有主语", 0) <= 0.75,
          "summary.subject_states_age0：新碑样本 ≥60 且有主语 share 在 0.45–0.75", str(a0))
    pc = s1.get("primary_categories", {})
    check(sum(pc.values()) == 200 and {"boss", "death", "abandon", "fallback", "white"} <= set(pc) and len(pc) >= 8,
          "summary.primary_categories：合计 200，覆盖 boss/death/abandon/fallback/white 等 ≥8 类", str(pc))
    ak = s1.get("ambiguity_kinds", {})
    ck, chk = ak.get("candidates", {}), ak.get("chosen", {})
    check(sum(ck.values()) == 600 and sum(chk.values()) == 200 and set(ck) == set(stele.AMBIGUITY_KINDS)
          and all(v > 0 for v in ck.values()), "summary.ambiguity_kinds：候选 600 / chosen 200 / 三类皆 >0", str(ak))
    uq = s1.get("uniqueness", {})
    check(1 <= uq.get("chosen_unique", 0) <= 200 and uq.get("chosen_unique", 0) > 100
          and uq.get("candidate_unique", 0) > uq.get("chosen_unique", 0)
          and abs(uq.get("chosen_dup_rate", -1) - round(1 - uq.get("chosen_unique", 0) / 200, 3)) < 1e-9,
          "summary.uniqueness：chosen_unique>100 / candidate_unique>chosen_unique / dup_rate 自洽", str(uq))
    smp = s1.get("samples", {})
    check(all(isinstance(smp.get(k), list) and len(smp[k]) > 0 for k in ("crafted", "white", "fallback", "random")),
          "summary.samples：crafted/white/fallback/random 样例齐备")
    check(all(8 <= len(t) <= 40 for t in smp.get("crafted", [])) and all("此处长眠者" in t or "碑" in t for t in smp.get("white", [])),
          "summary.samples：crafted 字数 8–40；white 样例含「此处长眠者」/「碑」")

    # 复跑一致
    out2 = TMP / "sim2.json"
    p2 = run_cli(STELE, "--simulate", "200", "--seed", "20261229", "--out", str(out2), timeout=300)
    try:
        s2 = json.loads(out2.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        s2 = None
    check(p2.returncode == 0 and s2 == s1, "--simulate 200 同 seed 复跑：退出 0 且 summary JSON 完全一致")

    # 交付的 evidence 文件
    check(EVIDENCE.is_file(), "evidence 文件存在：tests/evidence/stele-sim-summary.json")
    if EVIDENCE.is_file():
        ev_text = EVIDENCE.read_text(encoding="utf-8")
        try:
            ev = json.loads(ev_text)
        except json.JSONDecodeError:
            ev = None
        check(isinstance(ev, dict) and ev == s1, "evidence 内容与 --simulate 200 输出一致")
        check(len(ev_text.splitlines()) <= 40, "evidence ≤40 行", f"lines={len(ev_text.splitlines())}")


# =========================================================================== #
# main
# =========================================================================== #

def main() -> int:
    TMP = Path(tempfile.mkdtemp(prefix="b1-stele-test-"))
    try:
        sections = [
            ("textlint API / 字数", test_textlint_api),
            ("textlint 比喻词", test_metaphor),
            ("textlint 不是X是Y", test_not_x_is_y),
            ("textlint 顿悟 / 解释词", test_epiphany_and_explanation),
            ("textlint 游戏术语", test_game_terms),
            ("textlint 肉体禁词", test_body_words),
            ("textlint 警告 / lint_stele", test_warnings_and_lint_stele),
            ("textlint CLI", lambda: test_textlint_cli(TMP)),
            ("stele 模板库 / 槽位 / 全库 lint", test_library),
            ("stele 主语四态权重", test_subject_state_weights),
            ("stele run_log 校验", test_run_log_validation),
            ("stele 候选 / 覆盖", test_generate_candidates),
            ("stele 白碑 / 兜底", test_white_and_fallback),
            ("stele pick_chosen / 兜底分支", test_pick_chosen_and_fallback_branches),
            ("stele 确定性与碑龄", test_determinism_and_age),
            ("stele CLI", lambda: test_stele_cli(TMP)),
            ("stele --simulate 200", lambda: test_simulate_cli(TMP)),
        ]
        for title, fn in sections:
            print(f"\n== {title} ==")
            fn()
    finally:
        shutil.rmtree(TMP, ignore_errors=True)

    total = N["pass"] + N["fail"]
    print(f"\nPASS {N['pass']} / FAIL {N['fail']} / TOTAL {total}")
    if FAILS:
        print("FAILED:")
        for f in FAILS:
            print("  - " + f)
        print("RESULT: FAIL")
        return 1
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
