#!/usr/bin/env python3
"""textlint.py — 悬赏深渊 V4 里侧文本 lint（B1 起步，可复用模块 + CLI）。

出处 / LICENSING
----------------
规则改编自《碑名·文风圣经》（`D:\\Kimi_Agent_碑名基底完善计划\\碑名·文风圣经.md`）
与《碑名·运行基底》§二，仅供本仓库内部使用；**只借用规则文本，不复制任何外部代码**。
题名「碑名」在本项目里移植为「战记碑」：玩家一局（run）的后果被译成世界侧的短碑文。

用法
----
    python tools/textlint.py --file <stele.txt> [--json] [--kind stele]
    python tools/textlint.py --stdin [--json]
    python tools/textlint.py --file <stele.json> [--json]      # JSON 含 text/readings/...

模块 API
--------
    lint(text, kind="stele") -> {"ok", "violations", "warnings", "chars"}
        text 可为 str，或含 "text"（及可选 readings/ambiguity_kind/subject_state/coverage）的 dict。
        kind="stele"     碑文模式：全部硬规则（字数 8–40 + 禁用词 + 肉体禁词）。
        kind="narrative" 里侧长文本：同硬规则但**不查字数**（B7 扩展用）。
        kind="ui"        UI 文案模式（B7 扩展）：只查 4 条修辞/说教硬规则（metaphor、not_x_is_y、
                         epiphany、explanation）；技能/机制术语（金币/遗物/战斗/冷却…）与身体词
                         在这一档**放行**（HUD、按钮、机制说明、Boss 喊话、事件选项 desc 等）。
        dict 模式下若带 readings / ambiguity_kind，只记为 warning（双读法缺失属警告级）。
    lint_style(text) -> 同上结构（等价于 lint(text, "ui")，供 lint_corpus 直接调用）
    lint_stele(stele_dict) -> 同上结构
        硬校验：text 合法 + readings 恰 2 条非空 + ambiguity_kind ∈ 三歧义 + subject_state
        ∈ 四态 + coverage 非空。任何候选必须 lint_stele(...)["ok"] 才能返回。

硬规则（stele 模式）
--------------------
  1. char_count  CJK 字符数 8–40（不含标点、空白、拉丁字母、数字）。
  2. metaphor    像 / 仿佛 / 宛如 / 好似 / 犹如 / 如同 / 似乎（「好像」含「像」→ 也禁）。
                 「影像/图像/画像/肖像/像素/雕像/…」等非比喻的「像」语素走白名单放行。
  3. not_x_is_y  正则 `不是[^，。；]{1,10}[，,]\\s*(而)?是`，限额为零。
  4. epiphany    突然明白 / 忽然明白 / 意识到 / 懂了 / 恍然大悟 / 明白过来 等。
  5. explanation 因为 / 所以 / 这意味着 / 原来（时间义也算，零容忍）/ 也就是说 / 换句话说 / 其实。
  6. game_term   GAME_TERMS 显式词表（含 buff/debuff/HP/Boss 等拉丁词，按词边界匹配）。
  7. body        肉体禁词（见下）。

肉体禁词取舍（写清，不藏）
--------------------------
  圣经原表：肺、胃、肠、心脏、心肌、肋骨、骨、骨骼、皮肤、神经、羊水、子宫、胚胎、血、肉、肌、
  膜、腔、髓、脑、喉、瞳、指、趾、肩、手、足、掌、发、齿。
  * 明确单字根（出现即违规，无常见非肉体义）：肺 胃 肠 髓 喉 齿 瞳 趾 肩 骨 血 肉 肌 膜 腔 脑 肋。
    例外白名单：膜拜（膜）、腔调/官腔/唱腔/拿腔（腔）、电脑（脑）——避免误伤日常词。
  * 「心」：心脏/心肌直接违规；其余「心」仅放行 中心/向心/核心 三个日常语素，且**同一文本「心」总数 ≤1**
    （连用超过一次即违规，防谐音泄漏）；「心里」「小心」等一律违规。
  * 「指 手 足 掌」：单字常作非肉体义（指向、高手、足够、掌柜），故用**词组白名单**：
    出现处若落在白名单词内则放行，否则违规；同时保留明确的肉体词组黑名单
    （手指/手掌/指尖/手里/抬手/伸手/足印/脚印…）。
  * 「发」：只禁头发义（头发/白发/长发/短发/发丝/发梢/发根/发髻/…），
    「发生/发现/出发/发言/开发/触发」等一律放行（单字「发」无法判定，故不进单字表）。
  * 骨骼/肋骨/皮肤/神经/羊水/子宫/胚胎/心脏/心肌/头发 等复合词直接黑名单；
    「骨骼」已由单字「骨」覆盖，「肋骨」已由单字「肋」覆盖，不再重复列。
  * 玩家身体不落词：抬手/伸手/回头等动作若含禁词根仍会被拦；「碰/停/走」等动词不受限。

警告（不计违规，warnings）
--------------------------
  * parallelism 排比粗检：连续三句同长度（±1）或同头/同尾两字。
  * pitch       音高启发式：重大时刻形容词堆叠（≥2 个宏大形容词，或宏大词+程度副词叠加）。
  * readings / ambiguity_kind / subject_state：dict 模式下字段缺失或不合法（仅 warning）。

退出码：0 = 通过（无 violations）；1 = 有 violations。警告不影响退出码。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# --------------------------------------------------------------------------- #
# 常量
# --------------------------------------------------------------------------- #

CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")
SENT_SPLIT_RE = re.compile(r"[。！？；!?;]+")

SUBJECT_STATES = ("有主语", "无主语", "矛盾主语", "他者主语")
AMBIGUITY_KINDS = ("时间", "施受", "评价")

# 比喻词：像 单列（走白名单），其余直接命中。
METAPHOR_WORDS = ("仿佛", "宛如", "好似", "犹如", "如同", "似乎", "好像")
# 非比喻的「像」语素白名单（影像/图像/画像…）；「好像」不在此列 → 照禁。
XIANG_WHITELIST = (
    "影像", "图像", "画像", "肖像", "偶像", "录像", "像素", "雕像", "塑像", "头像",
    "像样", "像话", "造像", "佛像", "群像", "实像", "虚像", "镜像", "摄像", "像元",
    "像片", "成像", "像差", "像点", "画像", "像章",
)

NOT_X_IS_Y_RE = re.compile(r"不是[^，。；]{1,10}[，,]\s*(而)?是")

EPIPHANY_WORDS = (
    "突然明白", "忽然明白", "突然懂了", "忽然懂了", "突然醒悟", "幡然醒悟",
    "恍然大悟", "明白过来", "意识到", "懂了",
)
EXPLANATION_WORDS = (
    "因为", "所以", "这意味着", "原来", "也就是说", "换句话说", "其实",
)

# 游戏术语显式词表（碑文里理应不出现；「事件/提示/系统」等按零容忍处理）。
GAME_TERMS = (
    "debuff", "buff", "解锁", "任务", "奖励", "系统", "判定", "进度", "等级", "经验",
    "HP", "存档", "读档", "成就", "提示", "玩家", "角色", "技能", "冷却", "回合",
    "击杀", "血量", "金币", "卡牌", "秘卷", "遗物", "商店", "事件", "Boss", "首领",
    "战斗", "敌人", "关卡", "房间",
)
GAME_LATIN_RE = re.compile(r"\b(?:hp|buff|debuff|boss(?:es)?)\b", re.IGNORECASE)
GAME_CJK_TERMS = tuple(t for t in GAME_TERMS if CJK_RE.search(t))

# ---- 肉体禁词 -------------------------------------------------------------- #
# 明确单字根：无常见非肉体义，出现即违规。
BODY_STRICT_SINGLE = "肺胃肠髓喉齿瞳趾肩骨血肉肌膜腔脑肋"
# 单字根的少量日常词豁免（整词放行）。
BODY_SINGLE_EXEMPT = {
    "膜": ("膜拜",),
    "腔": ("腔调", "官腔", "唱腔", "拿腔"),
    "脑": ("电脑",),
}
# 复合黑名单（含头发义「发」与指/手/足/掌的明确肉体词组）。
BODY_COMPOUNDS = (
    # 内脏 / 组织 / 器官
    "心脏", "心肌", "皮肤", "神经", "羊水", "子宫", "胚胎",
    # 头发义「发」
    "头发", "白发", "长发", "短发", "黑发", "金发", "红发", "灰发", "银发", "棕发",
    "褐发", "乱发", "披发", "落发", "秀发", "鬓发", "毛发", "发丝", "发梢", "发根",
    "发际", "发髻", "发辫", "假发",
    # 手 / 掌
    "手掌", "手指", "指尖", "手背", "手心", "手腕", "手臂", "手肘", "双手", "单手",
    "一手", "两手", "手里", "手中", "手上", "手边", "抬手", "伸手", "挥手", "握手",
    "摆手", "招手", "举手", "拍手", "搓手", "摊手", "插手", "松手", "撒手", "垂手",
    "背手", "拽手", "拉手", "巴掌", "掌心", "鼓掌", "掌纹", "十指", "五指", "指节",
    "指腹", "指骨", "拇指", "食指", "小指", "中指", "无名指",
    # 足 / 趾
    "足印", "足迹", "足尖", "足跟", "双足", "驻足", "失足", "趾甲", "脚趾",
)
# 「指 手 足 掌」的**非肉体义**白名单：出现处若落在这些词内则放行。
# 选词原则：常见且与身体无关（指向/指挥/高手/足够/掌柜…）；「抬手/伸手/手里」等不在内。
BODY_AMBIGUOUS_WHITELIST = {
    "指": (
        "指向", "指路", "指引", "指挥", "指定", "指认", "指使", "指责", "指控", "指数",
        "指标", "指令", "指示", "指明", "指出", "指派", "指代", "指称", "指摘", "指南",
        "指教", "指正", "指日", "指不定", "指靠", "指望", "戒指",
    ),
    "手": (
        "手法", "手段", "高手", "歌手", "水手", "帮手", "凶手", "老手", "新手", "助手",
        "对手", "旗手", "舵手", "号手", "鼓手", "推手", "写手", "接手", "入手", "出手",
        "动手", "下手", "得手", "顺手", "随手", "亲手", "徒手", "空手", "棘手", "拿手",
        "上手", "失手", "束手", "住手", "着手", "转手", "经手", "过手", "放手", "炮手",
        "枪手", "猎手", "骑手", "射手", "棋手", "乐手", "能手", "好手", "国手",
    ),
    "足": (
        "十足", "充足", "满足", "不足", "足够", "足矣", "富足", "丰足", "足见", "足以",
        "足额", "足量", "知足", "立足",
    ),
    "掌": ("掌柜", "掌握", "掌控", "掌灯", "掌舵", "掌勺", "掌印", "掌事", "掌权", "掌厨"),
}
# 「心」：仅放行 中心/向心/核心 三个日常语素；同文本「心」总数 ≤1。
HEART_EXEMPT = ("中心", "向心", "核心")
HEART_COMPOUND_BAN = ("心脏", "心肌")

# 音高启发式词表
EPIC_WORDS = (
    "壮丽", "宏伟", "辉煌", "壮阔", "灿烂", "耀眼", "夺目", "磅礴", "浩荡", "肃穆",
    "雄伟", "瑰丽", "绚烂", "震撼", "伟大", "神圣", "庄严", "惊天动地", "气势磅礴",
)
INTENSIFIER_WORDS = ("无比", "极其", "十分", "格外", "异常", "非常", "万分", "分外", "格外")


# --------------------------------------------------------------------------- #
# 小工具
# --------------------------------------------------------------------------- #

def count_cjk(text: str) -> int:
    """CJK 字符数（不含标点、空白、拉丁字母、数字）。"""
    return len(CJK_RE.findall(text))


def _in_word_at(text: str, pos: int, word: str) -> bool:
    """text[pos] 是否落在 word 的某次出现内。"""
    ch = text[pos]
    for j, wc in enumerate(word):
        if wc != ch:
            continue
        start = pos - j
        if start >= 0 and text.startswith(word, start):
            return True
    return False


def _in_any_word(text: str, pos: int, words: tuple[str, ...] | list[str]) -> bool:
    return any(_in_word_at(text, pos, w) for w in words)


def _merge_spans(spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    out: list[tuple[int, int]] = []
    for s, e in sorted(spans):
        if out and s <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], e))
        else:
            out.append((s, e))
    return out


def _violation(rule: str, detail: str, start: int | None, end: int | None) -> dict:
    return {
        "rule": rule,
        "detail": detail,
        "span": None if start is None else [start, end],
    }


# --------------------------------------------------------------------------- #
# 硬规则扫描
# --------------------------------------------------------------------------- #

def _scan_metaphor(text: str) -> list[dict]:
    out: list[dict] = []
    hits: list[tuple[int, int, str]] = []
    # 多字比喻词（「好像」单列，也直接命中；「像」在下面逐字判白名单）
    for w in METAPHOR_WORDS:
        start = 0
        while True:
            i = text.find(w, start)
            if i < 0:
                break
            hits.append((i, i + len(w), w))
            start = i + 1
    # 单字「像」：不在白名单语素内即违规
    for i, ch in enumerate(text):
        if ch != "像":
            continue
        if _in_any_word(text, i, XIANG_WHITELIST):
            continue
        hits.append((i, i + 1, "像"))
    # 去重（例如「好像」既命中多字词又被「像」命中 —— 只留一条）
    seen: set[int] = set()
    for s, e, w in sorted(hits):
        if s in seen:
            continue
        seen.add(s)
        ctx = text[max(0, s - 3): min(len(text), e + 3)]
        out.append(_violation("metaphor", f"比喻词「{w}」：…{ctx}…", s, e))
    return out


def _scan_not_x_is_y(text: str) -> list[dict]:
    out = []
    for m in NOT_X_IS_Y_RE.finditer(text):
        out.append(_violation("not_x_is_y", f"「不是X，是Y」句式：{m.group(0)}", m.start(), m.end()))
    return out


def _scan_epiphany(text: str) -> list[dict]:
    out = []
    for w in EPIPHANY_WORDS:
        start = 0
        while True:
            i = text.find(w, start)
            if i < 0:
                break
            out.append(_violation("epiphany", f"顿悟句式「{w}」：…{text[max(0, i - 3): i + len(w) + 3]}…", i, i + len(w)))
            start = i + len(w)
    return out


def _scan_explanation(text: str) -> list[dict]:
    out = []
    for w in EXPLANATION_WORDS:
        start = 0
        while True:
            i = text.find(w, start)
            if i < 0:
                break
            out.append(_violation("explanation", f"解释词「{w}」：…{text[max(0, i - 3): i + len(w) + 3]}…", i, i + len(w)))
            start = i + len(w)
    return out


def _scan_game_terms(text: str) -> list[dict]:
    out = []
    for w in GAME_CJK_TERMS:
        start = 0
        while True:
            i = text.find(w, start)
            if i < 0:
                break
            out.append(_violation("game_term", f"游戏术语「{w}」", i, i + len(w)))
            start = i + len(w)
    for m in GAME_LATIN_RE.finditer(text):
        out.append(_violation("game_term", f"游戏术语「{m.group(0)}」", m.start(), m.end()))
    return out


def _scan_body(text: str) -> list[dict]:
    """肉体禁词扫描：复合黑名单 + 单字根 + 指/手/足/掌 白名单 + 心/发 特判。"""
    out: list[dict] = []
    reported: list[tuple[int, int]] = []

    def add(rule_detail: str, s: int, e: int, rule: str = "body") -> None:
        out.append(_violation(rule, rule_detail, s, e))
        reported.append((s, e))

    def already(s: int, e: int) -> bool:
        return any(not (e <= rs or s >= re_) for rs, re_ in reported)

    # 1) 复合黑名单
    for w in BODY_COMPOUNDS:
        start = 0
        while True:
            i = text.find(w, start)
            if i < 0:
                break
            if not already(i, i + len(w)):
                add(f"肉体禁词「{w}」", i, i + len(w))
            start = i + 1

    # 2) 心：心脏/心肌已在复合名单；其余仅放行 中心/向心/核心，且总数 ≤1
    heart_positions = [i for i, ch in enumerate(text) if ch == "心"]
    for i in heart_positions:
        if _in_any_word(text, i, HEART_COMPOUND_BAN):
            continue
        if not _in_any_word(text, i, HEART_EXEMPT):
            if not already(i, i + 1):
                add(f"「心」非豁免语素（仅 中心/向心/核心 放行）：…{text[max(0, i - 3): i + 4]}…", i, i + 1)
    if len(heart_positions) > 1:
        add(
            f"「心」同一文本连用 {len(heart_positions)} 次（≤1；中心/向心/核心 语素也计入）",
            heart_positions[0], heart_positions[-1] + 1,
        )

    # 3) 明确单字根（带少量整词豁免）
    for ch in BODY_STRICT_SINGLE:
        start = 0
        while True:
            i = text.find(ch, start)
            if i < 0:
                break
            exempt = BODY_SINGLE_EXEMPT.get(ch, ())
            if not (exempt and _in_any_word(text, i, exempt)):
                if not already(i, i + 1):
                    add(f"肉体禁词「{ch}」：…{text[max(0, i - 3): i + 4]}…", i, i + 1)
            start = i + 1

    # 4) 指/手/足/掌：不在非肉体白名单内即违规
    for ch, whitelist in BODY_AMBIGUOUS_WHITELIST.items():
        start = 0
        while True:
            i = text.find(ch, start)
            if i < 0:
                break
            if not _in_any_word(text, i, whitelist):
                if not already(i, i + 1):
                    add(f"肉体词根「{ch}」：…{text[max(0, i - 3): i + 4]}…", i, i + 1)
            start = i + 1

    out.sort(key=lambda v: (v["span"][0] if v["span"] else 0, v["rule"]))
    return out


# --------------------------------------------------------------------------- #
# 警告扫描
# --------------------------------------------------------------------------- #

def _scan_parallelism(text: str) -> list[dict]:
    sents = [s.strip() for s in SENT_SPLIT_RE.split(text) if s.strip()]
    if len(sents) < 3:
        return []
    for i in range(len(sents) - 2):
        trio = sents[i:i + 3]
        lens = [count_cjk(s) for s in trio]
        same_len = max(lens) - min(lens) <= 1
        heads = [s[:2] for s in trio]
        tails = [s[-2:] for s in trio]
        same_head = all(len(h) == 2 for h in heads) and len(set(heads)) == 1
        same_tail = all(len(t) == 2 for t in tails) and len(set(tails)) == 1
        if same_len or same_head or same_tail:
            why = "同长度(±1)" if same_len else ("同头" if same_head else "同尾")
            return [_violation(
                "parallelism",
                f"疑似排比（连续三句{why}）：{trio[0]}｜{trio[1]}｜{trio[2]}",
                None, None,
            )]
    return []


def _scan_pitch(text: str) -> list[dict]:
    epic = [w for w in EPIC_WORDS if w in text]
    intens = [w for w in INTENSIFIER_WORDS if w in text]
    if epic and (len(epic) + len(intens) >= 2):
        return [_violation(
            "pitch",
            f"重大时刻形容词堆叠（宏大词 {epic}，程度词 {intens}）；音高只降不升，宜删字。",
            None, None,
        )]
    return []


def _readings_warnings(stele: dict) -> list[dict]:
    out: list[dict] = []
    if "readings" not in stele:
        out.append(_violation("readings", "缺少 readings（双读法 2 条解读）", None, None))
    else:
        rs = stele.get("readings")
        if not isinstance(rs, (list, tuple)) or len(rs) != 2:
            out.append(_violation("readings", "readings 必须恰好 2 条", None, None))
        elif any(not isinstance(r, str) or not r.strip() for r in rs):
            out.append(_violation("readings", "readings 中有空解读", None, None))
    if "ambiguity_kind" in stele and stele.get("ambiguity_kind") not in AMBIGUITY_KINDS:
        out.append(_violation("ambiguity_kind", f"ambiguity_kind 须为 {AMBIGUITY_KINDS} 之一", None, None))
    if "subject_state" in stele and stele.get("subject_state") not in SUBJECT_STATES:
        out.append(_violation("subject_state", f"subject_state 须为 {SUBJECT_STATES} 之一", None, None))
    return out


# --------------------------------------------------------------------------- #
# 核心 lint
# --------------------------------------------------------------------------- #

def _lint_plain(text: str, kind: str) -> dict:
    if not isinstance(text, str):
        raise TypeError(f"text 必须是 str，收到 {type(text).__name__}")
    chars = count_cjk(text)
    violations: list[dict] = []
    warnings: list[dict] = []

    if kind == "stele" and not (8 <= chars <= 40):
        violations.append(_violation("char_count", f"{chars} 字（CJK，需 8–40）", 0, len(text)))

    violations += _scan_metaphor(text)
    violations += _scan_not_x_is_y(text)
    violations += _scan_epiphany(text)
    violations += _scan_explanation(text)
    violations += _scan_game_terms(text)
    violations += _scan_body(text)
    violations.sort(key=lambda v: ((v["span"][0] if v["span"] else 10**9), v["rule"]))

    warnings += _scan_parallelism(text)
    warnings += _scan_pitch(text)
    return {
        "ok": not violations,
        "violations": violations,
        "warnings": warnings,
        "chars": chars,
    }


STYLE_RULES = ("metaphor", "not_x_is_y", "epiphany", "explanation")


def lint_style(text: str) -> dict:
    """UI 文案风格档（B7）：只查 metaphor / not_x_is_y / epiphany / explanation 四条硬规则。

    术语（金币/遗物/战斗/冷却/Boss…）与身体词（血/手/心…）在 UI 档**放行**——HUD、按钮、
    机制说明、Boss 喊话、事件选项 desc 等需要说清规则；但比喻、X不是Y、顿悟、解释腔仍然禁止。
    """
    if not isinstance(text, str):
        raise TypeError(f"text 必须是 str，收到 {type(text).__name__}")
    violations: list[dict] = []
    violations += _scan_metaphor(text)
    violations += _scan_not_x_is_y(text)
    violations += _scan_epiphany(text)
    violations += _scan_explanation(text)
    violations.sort(key=lambda v: ((v["span"][0] if v["span"] else 10**9), v["rule"]))
    return {"ok": not violations, "violations": violations, "warnings": [], "chars": count_cjk(text)}


def lint(text, kind: str = "stele") -> dict:
    """文本 lint。返回 {"ok", "violations", "warnings", "chars"}（详见模块 docstring）。"""
    if kind not in ("stele", "narrative", "ui"):
        raise ValueError(f"kind 必须是 'stele'、'narrative' 或 'ui'，收到 {kind!r}")
    if isinstance(text, dict):
        stele = text
        if "text" not in stele or not isinstance(stele.get("text"), str):
            raise ValueError("stele dict 缺少字符串字段 text")
        if kind == "ui":
            return lint_style(stele["text"])
        base = _lint_plain(stele["text"], kind)
        base["warnings"] += _readings_warnings(stele)
        return base
    if kind == "ui":
        return lint_style(text)
    return _lint_plain(text, kind)


def lint_stele(stele: dict) -> dict:
    """战记碑候选的完整硬校验：text + readings×2 + ambiguity_kind + subject_state + coverage。"""
    if not isinstance(stele, dict):
        raise TypeError("lint_stele 需要 stele dict")
    text = stele.get("text")
    if not isinstance(text, str):
        raise ValueError("stele dict 缺少字符串字段 text")
    base = _lint_plain(text, "stele")
    violations = list(base["violations"])

    def hard(rule: str, detail: str) -> None:
        violations.append(_violation(rule, detail, None, None))

    rs = stele.get("readings")
    if "readings" not in stele:
        hard("readings", "缺少 readings（双读法 2 条解读）")
    elif not isinstance(rs, (list, tuple)) or len(rs) != 2:
        hard("readings", "readings 必须恰好 2 条")
    elif any(not isinstance(r, str) or not r.strip() for r in rs):
        hard("readings", "readings 中有空解读")
    if stele.get("ambiguity_kind") not in AMBIGUITY_KINDS:
        hard("ambiguity_kind", f"ambiguity_kind 须为 {AMBIGUITY_KINDS} 之一，收到 {stele.get('ambiguity_kind')!r}")
    if stele.get("subject_state") not in SUBJECT_STATES:
        hard("subject_state", f"subject_state 须为 {SUBJECT_STATES} 之一，收到 {stele.get('subject_state')!r}")
    cov = stele.get("coverage")
    if not isinstance(cov, (list, tuple, set)) or len(cov) == 0:
        hard("coverage", "coverage 不能为空（至少 primary / white / abort / consequence 之一）")

    violations.sort(key=lambda v: ((v["span"][0] if v["span"] else 10**9), v["rule"]))
    return {
        "ok": not violations,
        "violations": violations,
        "warnings": list(base["warnings"]),
        "chars": base["chars"],
    }


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #

def _load_cli_target(args: argparse.Namespace):
    if args.stdin:
        raw = sys.stdin.read()
        source = "<stdin>"
        if args.file:
            raise SystemExit("--file 与 --stdin 只能二选一")
        stripped = raw.lstrip("\ufeff").strip()
        if stripped.startswith("{") and stripped.endswith("}"):
            try:
                obj = json.loads(stripped)
                if isinstance(obj, dict) and "text" in obj:
                    return obj, source
            except json.JSONDecodeError:
                pass
        return raw, source
    if not args.file:
        raise SystemExit("需要 --file <path> 或 --stdin")
    p = Path(args.file)
    if not p.is_file():
        raise SystemExit(f"文件不存在: {p}")
    raw = p.read_text(encoding="utf-8-sig")
    if p.suffix.lower() == ".json" or raw.lstrip().startswith("{"):
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            obj = None
        if isinstance(obj, dict) and "text" in obj:
            return obj, str(p)
    return raw, str(p)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="悬赏深渊 V4 文本 lint（规则改编自《碑名·文风圣经》）")
    ap.add_argument("--file", help="待检文本文件（.txt；或含 text 的 .json stele）")
    ap.add_argument("--stdin", action="store_true", help="从标准输入读文本")
    ap.add_argument("--json", action="store_true", help="输出机器可读 JSON")
    ap.add_argument("--kind", default="stele", choices=["stele", "narrative", "ui"], help="stele=碑文(含字数 8–40)；narrative=里侧长文本(不查字数)；ui=UI 文案(仅 4 条修辞/说教硬规则)")
    args = ap.parse_args(argv)

    target, source = _load_cli_target(args)
    if isinstance(target, dict):
        result = lint_stele(target) if args.kind == "stele" else lint(target, kind=args.kind)
    else:
        result = lint(target, kind=args.kind)

    if args.json:
        out = dict(result)
        out["source"] = source
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        status = "OK" if result["ok"] else "FAIL"
        print(f"[{status}] {source}: {result['chars']} 字, {len(result['violations'])} violation(s), {len(result['warnings'])} warning(s)")
        for v in result["violations"]:
            print(f"  - {v['rule']}: {v['detail']}  span={v['span']}")
        for w in result["warnings"]:
            print(f"  ! WARN {w['rule']}: {w['detail']}")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
