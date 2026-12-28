#!/usr/bin/env python3
"""stele.py — 悬赏深渊 V4 · 卷二 B1 战记碑生成器（规则版）。

出处 / LICENSING
----------------
文体规则与「主语四态 / 歧义三种 / 双读法 / 三禁 / 8–40 字 / 白碑」取自
《碑名·文风圣经》与《碑名·运行基底》（`D:\\Kimi_Agent_碑名基底完善计划\\`），
**只借用规则文本，不复制任何代码**；lint 在 `tools/textlint.py`。
「碑名」移植为「战记碑」：一局 run 的后果被译成世界侧短碑，玩家视角全部擦除。

设计文档 / 人工抽样表：`docs/research/2026-12-29-b1-stele.md`。

一、run_log（输入 JSON，B1 规则版 schema）
------------------------------------------
    {
      "run_id": "sim-000",            # str，可选，默认 "run"；参与确定性种子
      "seed": 20261229,               # int，可选，默认 0（--seed 可覆盖）
      "outcome": "victory" | "defeat" | "abandon",          # 必填
      "finished_act": 1..3,           # 必填，结束在第几幕
      "finished_stage": 1..3,         # 必填，结束在第几段
      "bosses": ["a1","a2"],          # 已杀 boss：a1=劫掠督军 a2=烈焰君王 a3=深渊领主（未知值→不可译）
      "routes": [{"act": 1, "node": "fight"|"elite"|"rest"|"event"|"shop"}],
      "events": [{"key": "blood_spring", "option": 1, "option_label": "饮下泉水",
                  "effects": {"hp": 8, "gold": -5}, "act": 1, "stage": 2}],   # act/stage 可选
      "shop": [{"item": "relic"|"card"|"heal", "gold": 18}],
      "relics": ["blood_stone", ...], # 8 遗物 key；未知→不可译
      "kills": 15, "deaths": 1,       # kills 参与「十五次」候选
      "aborted": [{"kind": "abandon"|"death"|"left_event"|"fled",
                   "act": 1, "stage": 2, "ref": "blood_spring", "node": "elite"}],  # 后三键可选
      "gold": 42, "marks": 6, "heal": 8, "rerolls": 2,    # 审计字段（B1 不单独出模板）
      "prior_steles": ["旧碑文本", ...]  # 旧碑列表：只用于碑龄（len，封顶 5）；旧词借引留待后续
    }

说明与容错：
  * `aborted` 可省略；事件里选「离开/绕开/不赌/无视」等回避项会自动派生 `left_event` 中止，
    不用在 `aborted` 里重复写；写了同 `ref` 的显式项则去重。
  * `outcome=="defeat"` 且 `aborted` 里没有 `death` 时，按 `finished_act/stage` 推断一次死亡中止。
  * `outcome=="abandon"` 不会自动推断中止：`aborted: []` 表示「空跑/纯路过」，可立白碑。
  * 未知的事件 key / 路线 node / 遗物 / boss / 商店 item / 未知节点 → 记为**不可译材料**
    （不是报错）：若它成为主材或必需后果无法被覆盖，走兜底模板 `fallback=true`。
  * 结构错误（outcome 不在枚举、finished_act 越界、kills 为负、routes 非数组等）抛 `RunLogError`。

二、生成六步（确定性：同输入 + seed → 同输出）
----------------------------------------------
  1. 选材：提取中止材料（abandon > death > fled > left_event）与后果材料
     （boss > event(按影响) > relic > shop > elite > rest > fight > counts）。
     两者皆无 → 白碑（`white=true`，4 条白碑模板取 3，取最短）。
  2. 翻译：所有材料在库中已是**世界侧后果**（如 血泉→「泉浅了一寸」、营地→「火没熄」、
     商店→「货少了一件」、boss→「第三个尽头，它还在走」）；玩家视角、游戏术语全部擦除。
  3. 断环：模板里不出现因果连词，A 与 C 并列不相连；「为什么」留给读者（双读法）。
  4. 主语四态（碑龄加权，见 `SUBJECT_STATE_WEIGHTS`；age=len(prior_steles) 封顶 5）：
        age 0：有主语 60 / 无主语 30 / 矛盾 5 / 他者 5
        age 1：54/30/8/8；2：48/30/11/11；3：42/30/14/14；4：36/30/17/17；5+：30/28/21/21
     白碑与兜底不掷签（固定「此处长眠者」式，subject_state=有主语）。
  5. 生成 3 候选（同一主语态内）：
        c1 = 主材(img0, 态) [+ 二手 none]             —— 「主材+二手」
        c2 = 主材(img1, 态)                            —— 「主材」
        c3 = counts(态) + 主材(img2/0, none)           —— 「十五次」次数句（有击杀时）
             否则 = 二手(态) + 主材(img2/0, none)     —— 倒装对句
             否则 = 主材(img2, 态)                    —— 第三意象（自由选图类）
             否则 = 「第{act}幕，」+ 主材(img0, 态)     —— 幕框（事件-唯一材料类）
     每条候选带 `readings`（2 条解读，均不被文字证实）+ `ambiguity_kind`（时间/施受/评价）；
     自由选图类的 3 张图分别配 评价/施受/时间（或至少前两张不同类），事件类 specific=评价/施受、
     generic=时间，故 3 候选至少覆盖 2 种歧义类型（实测 3 种常见）。
     逐条 `textlint.lint_stele`；任何返回候选都必须 ok=true，否则整局回退。
  6. 取「最短且覆盖」：`required` = `primary` +（有中止则 `abort`）+（有后果则 `consequence`）
     （白碑为 `white`+`primary`；兜底为 `primary`+`abort`+`consequence`）。
     候选的 `coverage` = 角色标签（primary/abort/consequence/secondary）+ 材料类别标签
     （如 `boss`/`blood_spring`/`rest`/`counts`/`white`）。在 lint 通过且覆盖 required 的候选里取
     CJK 字数最短；并列按候选 `tiebreak`（由 seed 派生）裁决。全部不通过/都不覆盖 →
     3 条兜底模板（`fallback=true`，`fallback_reason` 说明：`primary_untranslatable` /
     `candidate_lint_failed` / `candidate_duplicate` / `no_covering_candidate`）。

三、输出结构（--json）
----------------------
    {
      "run_id", "seed", "stele_age", "subject_state", "white", "fallback", "fallback_reason",
      "required": [...],
      "candidates": [ {candidate_id, text, chars, subject_state, readings:[a,b], ambiguity_kind,
                       coverage:[...], materials:[{category,role,image}], pattern, tiebreak,
                       lint:{ok,violations,warnings,chars}, eligible:bool} × 3 ],
      "chosen": { 同候选 + "chosen": true },
      "chosen_index": 0,
      "lint": {"ok": true, "candidate_violations": 0, "candidate_warnings": 0, "chosen_ok": true}
    }

四、CLI
-------
    python tools/stele.py --log <run_log.json> [--json] [--seed N]
    python tools/stele.py --simulate 200 --seed 20261229 [--out tests/evidence/stele-sim-summary.json] [--json]

`--simulate` 用确定性伪随机合成 200 个 run log（含 victory/defeat/abandon、各式路线/事件/商店、
8 个白碑、12 个不可译 fallback 探针，以及 12 个手工边界局），跑生成 + lint + 覆盖 + 取值；
退出码 0 当且仅当全部不变量成立（600 候选全过 lint、0 违规、chosen 覆盖 required、
每局 3 候选互异且 ≥2 种歧义类型、同 seed 复跑完全一致、白碑与 fallback 探针数达标）。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import textlint  # noqa: E402  (同目录模块；不依赖包结构)

# --------------------------------------------------------------------------- #
# 常量：世界侧词表 / run_log 枚举
# --------------------------------------------------------------------------- #

PROJECT = HERE.parent
EVIDENCE_PATH = PROJECT / "tests" / "evidence" / "stele-sim-summary.json"

BOSS_ACT = {"a1": 1, "a2": 2, "a3": 3}
RELIC_KEYS = (
    "blood_stone", "gold_magnet", "echo_bell", "war_banner",
    "giant_heart", "merchant_seal", "lucky_coin", "hunter_totem",
)
# 遗物的世界侧译名（碑文里不出现「遗物」二字；「心脏」是肉体禁词 → 译「巨石」）。
RELIC_WORLD = {
    "blood_stone": "一块暗石",
    "gold_magnet": "一块吸钱的石头",
    "echo_bell": "一只旧铃铛",
    "war_banner": "一面残旗",
    "giant_heart": "一块巨石",
    "merchant_seal": "一枚商人的印章",
    "lucky_coin": "一枚旧钱",
    "hunter_totem": "一只木刻的兽",
}
SHOP_ITEMS = ("relic", "card", "heal")
ROUTE_NODES = ("fight", "elite", "rest", "event", "shop")
ABORT_KINDS = ("abandon", "death", "left_event", "fled")
OUTCOMES = ("victory", "defeat", "abandon")
# 事件回避项的世界侧落点（用于 `avoid` 类材料 `{at}` 槽）
EVENT_AT = {
    "blood_spring": "泉边", "lost_chest": "箱前", "dice_gamble": "桌前", "altar": "祭坛前",
    "wounded": "岩壁边", "mist_chest": "雾边", "stone_tablet": "碑前", "bounty_note": "告示前",
    "veteran_relic": "老兵面前", "abyss_echo": "深渊前", "thorn_gate": "门前", "campfire": "火边",
}
AVOID_LABELS = {"离开", "绕开", "不赌", "无视", "不拿", "不碰", "继续赶路"}
DEFAULT_AVOID_AT = "那处"

SUBJECT_STATES = textlint.SUBJECT_STATES
AMBIGUITY_KINDS = textlint.AMBIGUITY_KINDS

# 碑龄 → 四态权重（有主语 / 无主语 / 矛盾主语 / 他者主语）；碑越老后三态越高。
SUBJECT_STATE_WEIGHTS: tuple[tuple[int, int, int, int], ...] = (
    (60, 30, 5, 5),    # age 0 新碑
    (54, 30, 8, 8),
    (48, 30, 11, 11),
    (42, 30, 14, 14),
    (36, 30, 17, 17),
    (30, 28, 21, 21),  # age 5+ 老碑
)
MAX_AGE = len(SUBJECT_STATE_WEIGHTS) - 1


def subject_state_weights(stele_age: int) -> tuple[int, int, int, int]:
    """返回该碑龄下的（有主语, 无主语, 矛盾主语, 他者主语）权重；越界自动夹到 0..5。"""
    idx = min(max(int(stele_age), 0), MAX_AGE)
    return SUBJECT_STATE_WEIGHTS[idx]


def roll_subject_state(rng: random.Random, stele_age: int = 0) -> str:
    """按碑龄权重掷主语态（纯掷签；单测用 6000+ 次验证分布）。"""
    weights = subject_state_weights(stele_age)
    total = sum(weights)
    r = rng.random() * total
    acc = 0.0
    for state, w in zip(SUBJECT_STATES, weights):
        acc += w
        if r < acc:
            return state
    return SUBJECT_STATES[-1]


# --------------------------------------------------------------------------- #
# 中文数字（slot 填「次数 / 幕数 / 物件数」）
# --------------------------------------------------------------------------- #

_CN_DIGITS = "零一二三四五六七八九"
_CN_UNITS = ("", "十", "百", "千")


def cn_num(n: int) -> str:
    """0–9999 的中文数字：15→十五、21→二十一、101→一百零一、2026→二千零二十六。"""
    n = int(n)
    if n < 0:
        return "负" + cn_num(-n)
    if n == 0:
        return "零"
    if n > 9999:
        return str(n)
    digits = [int(c) for c in str(n)]
    parts: list[str] = []
    zero_pending = False
    for i, d in enumerate(digits):
        unit = _CN_UNITS[len(digits) - 1 - i]
        if d == 0:
            if parts:
                zero_pending = True
            continue
        if zero_pending:
            parts.append("零")
            zero_pending = False
        if d == 1 and unit == "十" and not parts:
            parts.append("十")
        else:
            parts.append(_CN_DIGITS[d] + unit)
    return "".join(parts)


# --------------------------------------------------------------------------- #
# 模板库（人工撰写）
# --------------------------------------------------------------------------- #
# 结构：
#   CATEGORIES[cat] = {
#       "label": 中文名, "role": "abort"|"consequence", "kind": "free"|"event",
#       "images": [ {id, none, subject, paradox, other, reading: (kind, 读法A, 读法B),
#                    when?: {"opt": 1, "result": "success"|"fail"}, generic?: True} ... ]
#   }
# 四态键：none=无主语 / subject=有主语 / paradox=矛盾主语 / other=他者主语。
# 所有文本均为世界侧短碑（8–40 字、无比喻/解释/顿悟/游戏术语/肉体词），由单测逐条过 lint。
# 读法约定：free 类的 img0=评价、img1=施受、img2=时间（至少前两张不同类）；
#           event 类的 specific=评价或施受、generic=时间 → 3 候选必覆盖 ≥2 种歧义。

CATEGORIES: dict[str, dict[str, Any]] = {}

# ---- 中止类：弃途 / 战败 / 退走 / 回避 ------------------------------------ #
CATEGORIES["abandon"] = {
    "label": "弃途（主动中止）", "role": "abort", "kind": "free",
    "images": [
        {
            "id": "ab-gate",
            "none": "第{act}幕还没走完，路先停了。",
            "subject": "第{act}幕还没走完，它先停了。",
            "paradox": "第{act}幕还没走完，它先停了。它还在走。",
            "other": "没走完的第{act}幕，记得它。",
            "reading": ("评价", "停在半路，是收手。", "停在半路，是认输。"),
        },
        {
            "id": "ab-road",
            "none": "路没走完，它停在了半路。",
            "subject": "它没走完第{act}幕，停在半路。",
            "paradox": "它没走完第{act}幕，停在半路。它还在那条路上。",
            "other": "没走完的那条路，还记得它。",
            "reading": ("施受", "是它把路留在了身后。", "是路把它留在了身后。"),
        },
        {
            "id": "ab-door",
            "none": "第{act}幕的门开着，没有再往里走。",
            "subject": "它走到第{act}幕门前，没有进去。",
            "paradox": "第{act}幕的门开着，它没有进去。它已经进去了。",
            "other": "第{act}幕的门，记得它停在门外。",
            "reading": ("时间", "它在门开之后才停下的。", "它在门开之前就停下了。"),
        },
        {
            "id": "ab-look",
            "none": "在第{act}幕回头望了一眼。",
            "subject": "它在第{act}幕回头望了一眼。",
            "paradox": "它在第{act}幕回头望了一眼。它没有回头。",
            "other": "第{act}幕记得它回头的那一眼。",
            "reading": ("评价", "回头，是舍不得。", "回头，是放下了。"),
        },
    ],
}

CATEGORIES["death"] = {
    "label": "战败（倒在中途）", "role": "abort", "kind": "free",
    "images": [
        {
            "id": "de-lamp",
            "none": "第{act}幕的灯灭了，后来没有再亮。",
            "subject": "它没有走出第{act}幕，灯灭了。",
            "paradox": "第{act}幕的灯灭了。它还在走。",
            "other": "第{act}幕的灯，记得它来过。",
            "reading": ("评价", "没有走出这一幕，是力尽。", "没有走出这一幕，是它不肯走。"),
        },
        {
            "id": "de-road",
            "none": "路断在第{act}幕，没有再接上。",
            "subject": "它没有走完第{act}幕，路断了。",
            "paradox": "它没有走完第{act}幕，路断了。它还在往前走。",
            "other": "第{act}幕的路，记得它停在这里。",
            "reading": ("施受", "是路先断的。", "是它把路走断的。"),
        },
        {
            "id": "de-name",
            "none": "名字留在了第{act}幕。",
            "subject": "它把名字留在了第{act}幕。",
            "paradox": "名字留在了第{act}幕。它还在往前走。",
            "other": "第{act}幕，记得那个名字。",
            "reading": ("时间", "名字是在它停下之后留下的。", "名字是在它停下之前就留下的。"),
        },
        {
            "id": "de-wind",
            "none": "风停在第{act}幕，没有再起。",
            "subject": "它停在第{act}幕，风也停了。",
            "paradox": "它停在第{act}幕，风也停了。风还在吹。",
            "other": "第{act}幕的风，记得它停下的地方。",
            "reading": ("时间", "风是在它停下之后停的。", "风是在它停下之前就停了的。"),
        },
    ],
}

CATEGORIES["fled"] = {
    "label": "退走（不战而退）", "role": "abort", "kind": "free",
    "images": [
        {
            "id": "fl-door",
            "none": "门还开着，没有再往里走。",
            "subject": "它和那扇门对望了一会儿，退了。",
            "paradox": "它退了。它还站在门口。",
            "other": "门记得它退回去的那一步。",
            "reading": ("评价", "退走，是识相。", "退走，是不甘。"),
        },
        {
            "id": "fl-step",
            "none": "退了两步，门没有追来。",
            "subject": "它退了两步，门没有追来。",
            "paradox": "它退了两步，门没有追来。它还在门前。",
            "other": "门没有追。门记得它退过。",
            "reading": ("时间", "门先让开的，它才退。", "它先退的，门才让开。"),
        },
        {
            "id": "fl-road",
            "none": "退回来，后面的路还开着。",
            "subject": "它退回来，后面的路还开着。",
            "paradox": "它退回来，后面的路还开着。它还在往前走。",
            "other": "后面的路，记得它退回来过。",
            "reading": ("评价", "退回来，是留了后路。", "退回来，是舍了前路。"),
        },
    ],
}

CATEGORIES["avoid"] = {
    "label": "回避（事件里绕开/离开/不赌）", "role": "abort", "kind": "free",
    "images": [
        {
            "id": "av-turn",
            "none": "走到{at}，又绕开了。",
            "subject": "它走到{at}，又绕开了。",
            "paradox": "它走到{at}，又绕开了。它还停在那里。",
            "other": "风记得它来过{at}，又走了。",
            "reading": ("评价", "绕开，是看不上。", "绕开，是不敢碰。"),
        },
        {
            "id": "av-trace",
            "none": "{at}，没有留下痕迹。",
            "subject": "它在{at}停了一会儿，走了。",
            "paradox": "它在{at}停了一会儿，走了。它还在那里。",
            "other": "风记得它停在{at}的那一会儿。",
            "reading": ("施受", "是它放过了那件事。", "是那件事放过了它。"),
        },
        {
            "id": "av-look",
            "none": "在{at}看了一眼，没有碰。",
            "subject": "它在{at}看了一眼，没有碰。",
            "paradox": "它在{at}看了一眼，没有碰。它已经拿走了。",
            "other": "风记得它看过{at}的那一眼。",
            "reading": ("时间", "它看那一眼的时候，那里还没有醒。", "它看那一眼的时候，那里已经醒了。"),
        },
        {
            "id": "av-hold",
            "none": "在{at}站了一会儿。",
            "subject": "它在{at}站了一会儿，走了。",
            "paradox": "它在{at}站了一会儿，走了。它还在那里。",
            "other": "风记得它站在{at}的那一会儿。",
            "reading": ("评价", "站一会儿，是动了心。", "站一会儿，是道了别。"),
        },
        {
            "id": "av-back",
            "none": "走到{at}，又折了回来。",
            "subject": "它走到{at}，又折了回来。",
            "paradox": "它走到{at}，又折了回来。它还在往前。",
            "other": "风记得它从{at}折回的那一步。",
            "reading": ("时间", "折回的时候，那里还没有醒。", "折回的时候，那里已经醒了。"),
        },
    ],
}

# ---- 后果类（非事件）：营地 / 商人 / 战斗 / 伏击 / 尽头 / 旧物 / 次数 -------- #
CATEGORIES["rest"] = {
    "label": "余烬营地（篝火/休整）", "role": "consequence", "kind": "free",
    "images": [
        {
            "id": "re-fire",
            "none": "火没熄，灰还是温的。",
            "subject": "它添了一根柴，火没熄。",
            "paradox": "火没熄。它走了。它还在火边。",
            "other": "火记得它添过的那根柴。",
            "reading": ("评价", "添一根柴，是它特意留的火。", "添一根柴，只是它顺手的事。"),
        },
        {
            "id": "re-ember",
            "none": "余烬里多了一截新柴。",
            "subject": "它在火边坐过，余烬里多了一截新柴。",
            "paradox": "余烬里多了一截新柴。余烬还是冷的。",
            "other": "余烬记得那截新柴。",
            "reading": ("施受", "柴是它添进去的。", "柴是自己滚进去的。"),
        },
        {
            "id": "re-stone",
            "none": "坐过的那块石头，还温着。",
            "subject": "它坐过的那块石头，还温着。",
            "paradox": "它坐过的那块石头，还温着。它没有坐过。",
            "other": "石头记得有人坐过。",
            "reading": ("时间", "它坐下，是因为走累了。", "它坐下，是为了等什么。"),
        },
    ],
}

CATEGORIES["shop"] = {
    "label": "流浪商人（购买）", "role": "consequence", "kind": "free",
    "images": [
        {
            "id": "sh-goods",
            "none": "货少了一件，钱袋轻了一截。",
            "subject": "它买了商人的东西，货少了一件。",
            "paradox": "货少了一件。它什么也没有买。",
            "other": "商人的货架，记得那笔账。",
            "reading": ("施受", "是它挑了那件货。", "是那件货挑中了它。"),
        },
        {
            "id": "sh-scale",
            "none": "商人的秤低了一格。",
            "subject": "它在秤前站过，商人的秤低了一格。",
            "paradox": "商人的秤低了一格。钱袋没有轻。",
            "other": "商人的秤记得那一格。",
            "reading": ("时间", "钱先离手，货才离架。", "货先离架，钱才离手。"),
        },
        {
            "id": "sh-counter",
            "none": "柜台空了一角，没有还价。",
            "subject": "柜台空了一角，它没有还价。",
            "paradox": "柜台空了一角。它什么也没有拿。",
            "other": "柜台记得它放下的钱袋。",
            "reading": ("评价", "不还价，是它大方。", "不还价，是它没得选。"),
        },
    ],
}

CATEGORIES["fight"] = {
    "label": "血战岔路（清路）", "role": "consequence", "kind": "free",
    "images": [
        {
            "id": "fi-quiet",
            "none": "那条岔路安静下来。",
            "subject": "它清空了那条岔路。",
            "paradox": "那条岔路安静下来。它还没有停。",
            "other": "那条岔路，记得它来过。",
            "reading": ("评价", "清空一条路，是本事。", "清空一条路，是不得已。"),
        },
        {
            "id": "fi-rust",
            "none": "风里的铁锈味淡了些。",
            "subject": "它到过岔口，铁锈味淡了些。",
            "paradox": "风里的铁锈味淡了些。它还在原地。",
            "other": "风记得那股铁锈味。",
            "reading": ("时间", "铁锈味在它来之前就淡了。", "铁锈味在它走之后才淡的。"),
        },
        {
            "id": "fi-empty",
            "none": "拦路的东西不在了。",
            "subject": "它走过岔口，拦路的东西不在了。",
            "paradox": "拦路的东西不在了。它们还拦在那里。",
            "other": "岔口记得那阵乱，也记得后来的静。",
            "reading": ("施受", "是它把拦路的东西清走的。", "是拦路的东西自己让开的。"),
        },
    ],
}

CATEGORIES["elite"] = {
    "label": "精英伏击（拆伏）", "role": "consequence", "kind": "free",
    "images": [
        {
            "id": "el-flag",
            "none": "伏击的那面旗倒了。",
            "subject": "它走过之后，伏击的旗倒了。",
            "paradox": "伏击的旗倒了。旗还立着。",
            "other": "林子记得那面倒下的旗。",
            "reading": ("评价", "放倒那面旗，是拆穿。", "放倒那面旗，是逞强。"),
        },
        {
            "id": "el-grass",
            "none": "埋伏的那处，草重新直起来。",
            "subject": "它走过之后，草重新直起来。",
            "paradox": "草重新直起来了。埋伏的还在那里。",
            "other": "草记得那场伏击的动静。",
            "reading": ("评价", "草直起来，是没有人再来了。", "草直起来，是这里被忘了。"),
        },
        {
            "id": "el-shadow",
            "none": "林子里少了一道影子。",
            "subject": "它穿过林子，少了一道影子。",
            "paradox": "林子里少了一道影子。那道影子还在。",
            "other": "林子记得挡住它的那道影子。",
            "reading": ("时间", "影子在它来之前就少了。", "影子在它走之后才少的。"),
        },
    ],
}

CATEGORIES["boss"] = {
    "label": "三幕尽头（杀 boss）", "role": "consequence", "kind": "free",
    "images": [
        {
            "id": "bo-end",
            "none": "第{act}个尽头，灯还亮着，没有人停下。",
            "subject": "第{act}个尽头，它还在走。",
            "paradox": "第{act}个尽头，它还在走。尽头还在前面。",
            "other": "第{act}个尽头，记得它来过。",
            "reading": ("施受", "还在走，是它不认尽头。", "还在走，是尽头不认它。"),
        },
        {
            "id": "bo-light",
            "none": "第{act}个尽头，灯没有灭。",
            "subject": "它走过第{act}个尽头，灯没有灭。",
            "paradox": "第{act}个尽头，灯没有灭。它没有走到。",
            "other": "第{act}个尽头的灯，记得它。",
            "reading": ("评价", "灯留着，是给别人照路。", "灯留着，是没人来熄。"),
        },
        {
            "id": "bo-throne",
            "none": "走到第{act}个尽头，没有人坐下。",
            "subject": "走到第{act}个尽头，它没有坐下。",
            "paradox": "第{act}个尽头，它没有坐下。王座空着，它已经坐过了。",
            "other": "王座记得它站过的那一会儿。",
            "reading": ("评价", "不坐下，是它不想要。", "不坐下，是它不敢坐。"),
        },
        {
            "id": "bo-door",
            "none": "第{act}个尽头的门，开着一道缝。",
            "subject": "它在第{act}个尽头的门前停过。门开着。",
            "paradox": "第{act}个尽头的门开着。它站在门里，又站在门外。",
            "other": "第{act}个尽头的门，记得它在门前停过。",
            "reading": ("施受", "门是它推开的。", "门是自己开的。"),
        },
        {
            "id": "bo-ash",
            "none": "第{act}个尽头的灰，落了一半。",
            "subject": "它走过第{act}个尽头，灰落了一半。",
            "paradox": "第{act}个尽头的灰，落了一半。它已经走过了，还在走。",
            "other": "第{act}个尽头的灰，记得那阵风。",
            "reading": ("时间", "灰是在它走过之后才落的。", "灰是在它走过之前就落的。"),
        },
    ],
}

CATEGORIES["relic"] = {
    "label": "旧物（获得遗物）", "role": "consequence", "kind": "free",
    "images": [
        {
            "id": "rl-take",
            "none": "带走{r}，没有惊动谁。",
            "subject": "它带走{r}，没有惊动谁。",
            "paradox": "它带走{r}，没有惊动谁。{r}还在原处。",
            "other": "拿走{r}的地方，记得它。",
            "reading": ("施受", "是它挑走了旧物。", "是旧物挑中了它。"),
        },
        {
            "id": "rl-count",
            "none": "{kt}件旧物换了主人。",
            "subject": "它带走了{kt}件旧物，没有惊动谁。",
            "paradox": "{kt}件旧物换了主人。旧物还在原处。",
            "other": "旧物记得被带走的那天。",
            "reading": ("评价", "带走旧物，是收获。", "带走旧物，是背上了债。"),
        },
        {
            "id": "rl-empty",
            "none": "旧物放的地方，空了一角。",
            "subject": "它来过放旧物的地方，那里空了一角。",
            "paradox": "旧物放的地方空了一角。旧物还在那里。",
            "other": "空着的那一角，记得旧物。",
            "reading": ("时间", "东西先空的，它才走。", "它先走的，东西才空。"),
        },
    ],
}

CATEGORIES["counts"] = {
    "label": "数数（击杀次数）", "role": "consequence", "kind": "free",
    "images": [
        {
            "id": "ct-count",
            "none": "{nt}次，一次也没有少。",
            "subject": "它来过{n}次，一次也没有少。",
            "paradox": "数到{n}，一次也没有少。它还在数。",
            "other": "路记得那{nt}次，一次也没有少。",
            "reading": ("施受", "是它在数着路。", "是路在数着它。"),
        },
        {
            "id": "ct-quiet",
            "none": "{nt}次之后，路才安静。",
            "subject": "它数到{n}，路才安静。",
            "paradox": "{nt}次之后，路安静了。它还在数。",
            "other": "路替它记着那{nt}次。",
            "reading": ("评价", "路安静，是它数完了。", "路安静，是它数不下去了。"),
        },
        {
            "id": "ct-last",
            "none": "第{n}次，还是没有回头。",
            "subject": "它走到第{n}次，没有回头。",
            "paradox": "第{n}次，没有回头。它还在回头。",
            "other": "第{n}次，门还记得它。",
            "reading": ("评价", "不回头，是它硬撑。", "不回头，是它不敢看。"),
        },
    ],
}

# ---- 事件类（12 个游戏事件 → 世界侧后果；specific + generic 各一张） -------- #
CATEGORIES["blood_spring"] = {
    "label": "血泉", "role": "consequence", "kind": "event",
    "images": [
        {
            "id": "bs-drink", "when": {"opt": 1},
            "none": "泉浅了一寸，雾还热着。",
            "subject": "它饮过泉，泉浅了一寸。",
            "paradox": "它饮过泉，泉浅了一寸。它还在喝。",
            "other": "泉记得它饮过的那一口。",
            "reading": ("评价", "饮泉，是为了活下去。", "饮泉，是贪那一口。"),
        },
        {
            "id": "bs-pay", "when": {"opt": 2},
            "none": "泉底多了一枚旧钱。",
            "subject": "它往泉里投了一枚旧钱。",
            "paradox": "泉底多了一枚旧钱。它没有投过钱。",
            "other": "泉底的那枚旧钱，记得它。",
            "reading": ("评价", "投钱，是买路。", "投钱，是还债。"),
        },
        {
            "id": "bs-mist", "generic": True,
            "none": "泉边的雾淡了些，泉没有走。",
            "subject": "它来过泉边，雾淡了些。",
            "paradox": "泉边的雾淡了些。它走了。它还在泉边。",
            "other": "泉记得它来过，雾淡了些。",
            "reading": ("时间", "雾在它来之前就淡了。", "雾在它走之后才淡。"),
        },
    ],
}

CATEGORIES["lost_chest"] = {
    "label": "失落宝箱", "role": "consequence", "kind": "event",
    "images": [
        {
            "id": "lc-open", "when": {"opt": 1, "result": "success"},
            "none": "旧箱子空了，锁掉在地上。",
            "subject": "它撬开了旧箱子，里面空了。",
            "paradox": "旧箱子空了，锁还锁着。",
            "other": "旧箱子记得那声锁响。",
            "reading": ("评价", "箱子里的东西，是它应得的。", "箱子里的东西，是它偷来的。"),
        },
        {
            "id": "lc-trap", "when": {"opt": 1, "result": "fail"},
            "none": "锁没断，箱子合得更紧。",
            "subject": "它去撬锁，锁没有断。",
            "paradox": "锁没断，箱子合得更紧。箱子开着。",
            "other": "旧箱子记得它碰锁的那一下。",
            "reading": ("评价", "碰了锁又退开，是惜命。", "碰了锁又退开，是胆小。"),
        },
        {
            "id": "lc-pay", "when": {"opt": 2},
            "none": "箱子开了，锁还挂着。",
            "subject": "它在箱前留下了什么，箱子开了。",
            "paradox": "箱子开了，锁还挂着。箱子没有开过。",
            "other": "旧箱子记得它留下的东西。",
            "reading": ("评价", "拿东西换钱，是它赚了。", "拿东西换钱，是它赔了。"),
        },
        {
            "id": "lc-lock", "generic": True,
            "none": "旧箱子还压在灌木下，锁没有动。",
            "subject": "它来过，旧箱子还压在灌木下。",
            "paradox": "旧箱子还压在灌木下。它已经把箱子带走了。",
            "other": "旧箱子记得有人在它前面停过。",
            "reading": ("时间", "锁在它来之前就锈了。", "锁在它走之后才锈的。"),
        },
    ],
}

CATEGORIES["dice_gamble"] = {
    "label": "赌徒骰子", "role": "consequence", "kind": "event",
    "images": [
        {
            "id": "dg-six", "when": {"result": "success"},
            "none": "骰子停在六点，钱堆高了一截。",
            "subject": "它押中了六点，钱堆高了一截。",
            "paradox": "骰子停在六点。它没有押。",
            "other": "骰子记得它押的那一把。",
            "reading": ("评价", "赢下这一把，是运气。", "赢下这一把，是赌徒放的水。"),
        },
        {
            "id": "dg-one", "when": {"result": "fail"},
            "none": "骰子停在一点，钱换了主人。",
            "subject": "它输了一把，钱换了主人。",
            "paradox": "骰子停在一点。它没有押。",
            "other": "骰子记得那一把的响。",
            "reading": ("评价", "输掉这一把，是骰子不帮它。", "输掉这一把，是它自己贪。"),
        },
        {
            "id": "dg-table", "generic": True,
            "none": "桌边的赌徒收了骰子。",
            "subject": "它在桌边站过，赌徒收了骰子。",
            "paradox": "赌徒收了骰子。骰子还在转。",
            "other": "骰子记得它来过桌边。",
            "reading": ("时间", "赌徒先收的骰子，它才走。", "它先走的，赌徒才收骰子。"),
        },
    ],
}

CATEGORIES["altar"] = {
    "label": "神秘祭坛", "role": "consequence", "kind": "event",
    "images": [
        {
            "id": "al-card", "when": {"opt": 1},
            "none": "祭坛吐出一卷旧纸。",
            "subject": "它献上一样东西，祭坛吐出一卷旧纸。",
            "paradox": "祭坛吐出一卷旧纸。它什么也没有留下。",
            "other": "祭坛记得它留下的东西。",
            "reading": ("评价", "那卷旧纸，是它求来的。", "那卷旧纸，是祭坛硬塞给它的。"),
        },
        {
            "id": "al-pray", "when": {"opt": 2},
            "none": "祭坛的凹槽亮了一格。",
            "subject": "它站了一会儿，凹槽亮了一格。",
            "paradox": "祭坛的凹槽亮了一格。祭坛没有醒。",
            "other": "祭坛记得它站过的那一会儿。",
            "reading": ("施受", "是它点亮了那一格。", "是那一格自己亮的。"),
        },
        {
            "id": "al-stone", "generic": True,
            "none": "祭坛上的紫光淡了些。",
            "subject": "它站在祭坛边，紫光淡了些。",
            "paradox": "祭坛的紫光淡了些。祭坛一直亮着。",
            "other": "祭坛记得它来过的那天。",
            "reading": ("时间", "紫光先淡的，它才来。", "它先来的，紫光才淡。"),
        },
    ],
}

CATEGORIES["wounded"] = {
    "label": "受伤的冒险者", "role": "consequence", "kind": "event",
    "images": [
        {
            "id": "wo-help", "when": {"opt": 1},
            "none": "岩壁边多了一句谢。",
            "subject": "它放下钱，岩壁边多了一句谢。",
            "paradox": "岩壁边多了一句谢。岩壁边没有人。",
            "other": "岩壁记得它留下的那句谢。",
            "reading": ("评价", "帮这一把，是它心软。", "帮这一把，是它想听那句谢。"),
        },
        {
            "id": "wo-rob", "when": {"opt": 2},
            "none": "岩壁下多了一只钱袋。",
            "subject": "它经过岩壁，钱袋换了主人。",
            "paradox": "岩壁下多了一只钱袋。钱袋还是空的。",
            "other": "岩壁记得那只钱袋。",
            "reading": ("评价", "拿走钱袋，是趁人之危。", "拿走钱袋，是各凭本事。"),
        },
        {
            "id": "wo-wall", "generic": True,
            "none": "岩壁边，那人还靠着。",
            "subject": "它走过岩壁，那人还靠着。",
            "paradox": "岩壁边，那人还靠着。那人已经走了。",
            "other": "岩壁记得靠着的那个人。",
            "reading": ("时间", "它先看见那人，那人才看见它。", "那人先看见它，它才看见那人。"),
        },
    ],
}

CATEGORIES["mist_chest"] = {
    "label": "迷雾宝箱", "role": "consequence", "kind": "event",
    "images": [
        {
            "id": "mc-open", "when": {"opt": 1, "result": "success"},
            "none": "雾散了，箱子已经空了。",
            "subject": "它打开箱子，雾散了。",
            "paradox": "雾散了，箱子空着。雾还浓着。",
            "other": "雾记得它打开过箱子。",
            "reading": ("评价", "打开箱子，是它胆子大。", "打开箱子，是它运气好。"),
        },
        {
            "id": "mc-trap", "when": {"opt": 1, "result": "fail"},
            "none": "雾没散，箱子合上了。",
            "subject": "它碰了箱子，雾没有散。",
            "paradox": "雾没散，箱子合上了。箱子开着。",
            "other": "雾记得它碰过箱子。",
            "reading": ("评价", "碰了箱子又退开，是谨慎。", "碰了箱子又退开，是白来一趟。"),
        },
        {
            "id": "mc-burn", "when": {"opt": 2},
            "none": "雾散了，灰烬里多了一枚印记。",
            "subject": "它在火边坐过，灰烬里多了一枚印记。",
            "paradox": "雾散了，灰烬里多了一枚印记。火没有点着。",
            "other": "灰烬记得它点的那把火。",
            "reading": ("施受", "那枚印记，是它烧出来的。", "那枚印记，是雾自己落下的。"),
        },
        {
            "id": "mc-fog", "generic": True,
            "none": "雾浓着，箱子没有动。",
            "subject": "它来过这里，雾没有散。",
            "paradox": "雾还浓着。箱子已经空了。",
            "other": "雾记得它停在雾前。",
            "reading": ("时间", "雾在它来之前就浓了。", "雾在它走之后才浓的。"),
        },
    ],
}

CATEGORIES["stone_tablet"] = {
    "label": "石碑低语", "role": "consequence", "kind": "event",
    "images": [
        {
            "id": "st-read", "when": {"opt": 1, "result": "success"},
            "none": "碑上的字停了一拍。",
            "subject": "它读过碑文，碑上的字停了一拍。",
            "paradox": "碑上的字停了一拍。碑还在低语。",
            "other": "碑记得它读过的那一行。",
            "reading": ("评价", "读懂碑文，是得了指点。", "读懂碑文，是中了它的套。"),
        },
        {
            "id": "st-fail", "when": {"opt": 1, "result": "fail"},
            "none": "碑上多了一行字，没人读过。",
            "subject": "它读了碑，碑上多了一行。",
            "paradox": "碑上的字多了一行。碑上一个字也没有。",
            "other": "碑记得它没有读完的那一行。",
            "reading": ("施受", "多出的那一行，是碑写给它的。", "多出的那一行，是它自己刻上去的。"),
        },
        {
            "id": "st-break", "when": {"opt": 2},
            "none": "碑裂成两半，底座空了。",
            "subject": "它砸开碑，底座空了。",
            "paradox": "碑裂成两半。碑上的字还在流。",
            "other": "裂开的碑，还记得它。",
            "reading": ("评价", "砸开碑，是取财。", "砸开碑，是断了这里的路。"),
        },
        {
            "id": "st-hum", "generic": True,
            "none": "碑低语着，字慢慢流。",
            "subject": "它来过，碑低语了几声。",
            "paradox": "碑还在低语。碑上没有一个字。",
            "other": "碑记得它来之前的事。",
            "reading": ("时间", "碑在它来之前就低语了。", "碑在它走之后才低语。"),
        },
    ],
}

CATEGORIES["bounty_note"] = {
    "label": "悬赏告示", "role": "consequence", "kind": "event",
    "images": [
        {
            "id": "bn-tear", "when": {"opt": 1},
            "none": "墙上只剩半张告示。",
            "subject": "它撕下告示，墙上只剩半张。",
            "paradox": "墙上只剩半张告示。告示还是完整的。",
            "other": "墙记得那张被撕走的告示。",
            "reading": ("评价", "撕下告示，是得了赏钱。", "撕下告示，是替人挡了灾。"),
        },
        {
            "id": "bn-find", "when": {"opt": 2, "result": "success"},
            "none": "告示后面，墙空了一块。",
            "subject": "它摸到告示后面，墙空了一块。",
            "paradox": "告示后面，墙空了一块。墙没有动过。",
            "other": "墙记得被拿走的那笔钱。",
            "reading": ("施受", "藏起来的钱，是它找到的。", "藏起来的钱，是有人故意留给它的。"),
        },
        {
            "id": "bn-fake", "when": {"opt": 2, "result": "fail"},
            "none": "告示后面，什么也没有。",
            "subject": "它追到告示后面，什么也没有。",
            "paradox": "告示后面什么也没有。它已经拿到了那笔钱。",
            "other": "墙记得它白跑的那一趟。",
            "reading": ("评价", "追这一趟，是勤快。", "追这一趟，是上了当。"),
        },
        {
            "id": "bn-paper", "generic": True,
            "none": "告示还钉在墙上，字迹潦草。",
            "subject": "它路过时，告示还钉在墙上。",
            "paradox": "告示还钉在墙上。告示已经不见了。",
            "other": "墙记得它停在告示前。",
            "reading": ("时间", "告示在它来之前就旧了。", "告示在它走之后才旧的。"),
        },
    ],
}

CATEGORIES["veteran_relic"] = {
    "label": "老兵遗物", "role": "consequence", "kind": "event",
    "images": [
        {
            "id": "vr-badge", "when": {"opt": 1},
            "none": "石头上的徽章不见了。",
            "subject": "它收下徽章，石头上空了。",
            "paradox": "石头上的徽章不见了。徽章还在石头上。",
            "other": "石头记得那枚徽章。",
            "reading": ("评价", "收下徽章，是领了情。", "收下徽章，是占了便宜。"),
        },
        {
            "id": "vr-gold", "when": {"opt": 2},
            "none": "老兵面前，石头空着。",
            "subject": "它走到老兵面前，石头空着。",
            "paradox": "老兵面前，石头空着。石头上的东西还在。",
            "other": "老兵记得那只钱袋。",
            "reading": ("施受", "钱是老兵推过来的。", "钱是它自己拿走的。"),
        },
        {
            "id": "vr-wait", "generic": True,
            "none": "老兵还坐在石头上，没有动。",
            "subject": "它来过，老兵坐在石头上。",
            "paradox": "老兵还坐在石头上。石头已经空了。",
            "other": "石头记得老兵坐过的那些年。",
            "reading": ("时间", "老兵在它来之前就坐着了。", "老兵在它走之后才坐下。"),
        },
    ],
}

CATEGORIES["abyss_echo"] = {
    "label": "深渊回响", "role": "consequence", "kind": "event",
    "images": [
        {
            "id": "ae-card", "when": {"opt": 1, "result": "success"},
            "none": "低语吐出一卷旧纸。",
            "subject": "它停了一会儿，低语吐出一卷旧纸。",
            "paradox": "低语吐出一卷旧纸。低语没有停。",
            "other": "低语记得它停下来听的那一会儿。",
            "reading": ("评价", "那卷旧纸，是它应得的。", "那卷旧纸，是它不该听的。"),
        },
        {
            "id": "ae-fail", "when": {"opt": 1, "result": "fail"},
            "none": "低语少了两声，账上少了两笔。",
            "subject": "它在低语前站过，低语少了两声。",
            "paradox": "账上少了两笔。低语一声也没有少。",
            "other": "低语记得它听过的那一阵。",
            "reading": ("施受", "少掉的两声，是被它听没的。", "少掉的两声，是低语自己收回去的。"),
        },
        {
            "id": "ae-coin", "when": {"opt": 2},
            "none": "低语还在，地上多了四枚钱。",
            "subject": "它走过低语，地上多了四枚钱。",
            "paradox": "地上多了四枚钱。钱没有掉过。",
            "other": "低语记得它快步走过的样子。",
            "reading": ("施受", "地上的钱，是它掉的。", "地上的钱，是低语故意丢的。"),
        },
        {
            "id": "ae-whisper", "generic": True,
            "none": "低语贴着岩壁爬，没有停。",
            "subject": "它来过这里，低语响了很久。",
            "paradox": "低语还在。周围静得什么也没有。",
            "other": "岩壁记得它停下的那会儿。",
            "reading": ("时间", "低语在它来之前就在了。", "低语在它走之后才响。"),
        },
    ],
}

CATEGORIES["thorn_gate"] = {
    "label": "荆棘之门", "role": "consequence", "kind": "event",
    "images": [
        {
            "id": "tg-force", "when": {"opt": 1},
            "none": "门后的钱袋空了，荆棘断了几根。",
            "subject": "它扯开荆棘，门后的钱袋空了。",
            "paradox": "门后的钱袋空了。荆棘一根也没有断。",
            "other": "门后的钱袋，记得它。",
            "reading": ("评价", "硬闯进去，是它胆子大。", "硬闯进去，是它没别的路。"),
        },
        {
            "id": "tg-pay", "when": {"opt": 2},
            "none": "荆棘门开了一道缝。",
            "subject": "它放下钱，荆棘门开了一道缝。",
            "paradox": "荆棘门开了一道缝。门还关着。",
            "other": "荆棘门记得那袋钱。",
            "reading": ("评价", "出钱开路，是买了条近道。", "出钱开路，是喂了守门的。"),
        },
        {
            "id": "tg-thorn", "generic": True,
            "none": "荆棘还挂在门上，没有动。",
            "subject": "它来过，荆棘还挂在门上。",
            "paradox": "荆棘还挂在门上。门上已经没有荆棘。",
            "other": "门记得它站在门前的那一会儿。",
            "reading": ("时间", "荆棘在它来之前就挂着。", "荆棘在它走之后才挂上。"),
        },
    ],
}

CATEGORIES["campfire"] = {
    "label": "篝火休息", "role": "consequence", "kind": "event",
    "images": [
        {
            "id": "cf-warm", "when": {"opt": 1},
            "none": "火没熄，多坐了一会儿。",
            "subject": "它多坐了一会儿，火没熄。",
            "paradox": "火没熄。它来过。它没有来过。",
            "other": "火记得它坐过的那一会儿。",
            "reading": ("评价", "多坐那一会儿，是偷懒。", "多坐那一会儿，是攒力气。"),
        },
        {
            "id": "cf-pack", "when": {"opt": 2},
            "none": "火边多了一卷旧纸。",
            "subject": "它在火边坐过，那里多了一卷旧纸。",
            "paradox": "火边多了一卷旧纸。行囊还是原样。",
            "other": "火边记得那卷旧纸。",
            "reading": ("施受", "那卷旧纸，是它从行囊里翻出来的。", "那卷旧纸，是火边本来就有的。"),
        },
        {
            "id": "cf-glow", "generic": True,
            "none": "火亮着，火边没有人。",
            "subject": "它到过这里，火亮着。",
            "paradox": "火亮着，火边没有人。它没有走。",
            "other": "火记得它停在火边。",
            "reading": ("时间", "火在它来之前就亮着。", "火在它走之后才亮。"),
        },
    ],
}

# 索引：cat -> image_id -> image
_IMAGE_INDEX: dict[str, dict[str, dict[str, Any]]] = {
    cat: {img["id"]: img for img in spec["images"]} for cat, spec in CATEGORIES.items()
}


def category_count() -> int:
    return len(CATEGORIES)


def image_count() -> int:
    return sum(len(spec["images"]) for spec in CATEGORIES.values())


# --------------------------------------------------------------------------- #
# 白碑 / 兜底模板（登记清楚；每条都必须过 lint_stele）
# --------------------------------------------------------------------------- #
# 白碑：无后果且无中止（空跑 / 纯路过）。4 条里按 seed 取 3；coverage = white+primary。
WHITE_TEMPLATES: list[dict[str, Any]] = [
    {
        "id": "white-1", "text": "此处长眠者，只是路过。",
        "reading": ("评价", "只是路过，是它什么也没有做。", "只是路过，是它把什么都看过了。"),
    },
    {
        "id": "white-2", "text": "此处长眠者，曾在此路过。",
        "reading": ("时间", "它先路过这里，碑才立起。", "碑先立在这里，它才路过。"),
    },
    {
        "id": "white-3", "text": "此处长眠者，路过此地，未留一字。",
        "reading": ("施受", "字是它不肯留。", "字是碑没有记。"),
    },
    {
        "id": "white-4", "text": "此处长眠者，来过，又走了。",
        "reading": ("评价", "来过又走，是白来一趟。", "来过又走，是已经足够。"),
    },
]
WHITE_COVERAGE = ("white", "primary")

# 兜底：主材不可译 / 候选全不过 lint / 无候选覆盖 required。4 条里按 seed 取 3；
# coverage 登记为结构性全标签（generic 兜底承认「碑没有记全」，对 required 做兜底覆盖）。
FALLBACK_TEMPLATES: list[dict[str, Any]] = [
    {
        "id": "fallback-1", "text": "此处长眠者，走了一半。后面的，碑没有记。",
        "reading": ("评价", "没记下来的，是不必记。", "没记下来的，是来不及记。"),
    },
    {
        "id": "fallback-2", "text": "此处有过一件事。碑只记下了一半。",
        "reading": ("时间", "那件事在先，碑在后。", "碑在先，那件事在后。"),
    },
    {
        "id": "fallback-3", "text": "此处长眠者，走了一半。碑只记到这里。",
        "reading": ("施受", "是碑没有记全。", "是它没有留下可记的。"),
    },
    {
        "id": "fallback-4", "text": "此处长眠者，曾在此停过。别的，碑没有记。",
        "reading": ("评价", "别的没记，是没什么可记。", "别的没记，是有事没记。"),
    },
]
FALLBACK_COVERAGE = ("primary", "abort", "consequence", "secondary")


# --------------------------------------------------------------------------- #
# run_log 校验
# --------------------------------------------------------------------------- #

class RunLogError(ValueError):
    """run_log 结构/取值错误（带字段路径的清晰报错）。"""


def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _req_int(log: dict, key: str, lo: int, hi: int | None = None) -> int:
    if key not in log:
        raise RunLogError(f"缺少必填字段 {key}（整数 {lo}..{hi if hi is not None else '∞'}）")
    v = log[key]
    if not _is_int(v):
        raise RunLogError(f"{key} 必须是整数，收到 {type(v).__name__}: {v!r}")
    if v < lo or (hi is not None and v > hi):
        rng = f"{lo}..{hi}" if hi is not None else f">= {lo}"
        raise RunLogError(f"{key} 超出范围（需 {rng}），收到 {v}")
    return v


def _opt_int(log: dict, key: str, default: int, lo: int, hi: int | None = None) -> int:
    if key not in log or log[key] is None:
        return default
    return _req_int(log, key, lo, hi)


def _opt_list(log: dict, key: str) -> list:
    v = log.get(key, [])
    if v is None:
        return []
    if not isinstance(v, list):
        raise RunLogError(f"{key} 必须是数组，收到 {type(v).__name__}")
    return v


def _need_dict(v: Any, path: str) -> dict:
    if not isinstance(v, dict):
        raise RunLogError(f"{path} 必须是对象，收到 {type(v).__name__}")
    return v


def _need_str(v: Any, path: str) -> str:
    if not isinstance(v, str) or not v:
        raise RunLogError(f"{path} 必须是非空字符串，收到 {v!r}")
    return v


def validate_run_log(log: Any) -> dict[str, Any]:
    """校验并规范化 run_log；结构错误抛 RunLogError（带字段路径）。"""
    if not isinstance(log, dict):
        raise RunLogError(f"run_log 必须是 JSON 对象，收到 {type(log).__name__}")

    out: dict[str, Any] = {}
    rid = log.get("run_id", "run")
    if not isinstance(rid, str) or not rid:
        raise RunLogError(f"run_id 必须是非空字符串，收到 {rid!r}")
    out["run_id"] = rid

    seed = log.get("seed", 0)
    if not _is_int(seed):
        raise RunLogError(f"seed 必须是整数，收到 {type(seed).__name__}: {seed!r}")
    out["seed"] = seed

    if "outcome" not in log:
        raise RunLogError("缺少必填字段 outcome（victory|defeat|abandon）")
    outcome = log["outcome"]
    if outcome not in OUTCOMES:
        raise RunLogError(f"outcome 必须是 victory|defeat|abandon 之一，收到 {outcome!r}")
    out["outcome"] = outcome

    out["finished_act"] = _req_int(log, "finished_act", 1, 3)
    out["finished_stage"] = _req_int(log, "finished_stage", 1, 3)

    bosses = _opt_list(log, "bosses")
    for i, b in enumerate(bosses):
        _need_str(b, f"bosses[{i}]")
    out["bosses"] = list(bosses)

    routes = _opt_list(log, "routes")
    out_routes: list[dict[str, Any]] = []
    for i, r in enumerate(routes):
        r = _need_dict(r, f"routes[{i}]")
        act = r.get("act", out["finished_act"])
        if not _is_int(act) or not (1 <= act <= 3):
            raise RunLogError(f"routes[{i}].act 必须是 1..3 的整数，收到 {act!r}")
        node = r.get("node")
        if not isinstance(node, str) or not node:
            raise RunLogError(f"routes[{i}].node 必须是非空字符串（fight|elite|rest|event|shop），收到 {node!r}")
        out_routes.append({"act": act, "node": node})
    out["routes"] = out_routes

    events = _opt_list(log, "events")
    out_events: list[dict[str, Any]] = []
    for i, e in enumerate(events):
        e = _need_dict(e, f"events[{i}]")
        key = _need_str(e.get("key"), f"events[{i}].key")
        opt = e.get("option")
        if not _is_int(opt) or opt < 1:
            raise RunLogError(f"events[{i}].option 必须是 >=1 的整数（1 基选项序号），收到 {opt!r}")
        label = e.get("option_label", "")
        if not isinstance(label, str):
            raise RunLogError(f"events[{i}].option_label 必须是字符串，收到 {type(label).__name__}")
        effects = e.get("effects", {})
        if not isinstance(effects, dict):
            raise RunLogError(f"events[{i}].effects 必须是对象（如 {{'gold': 8}}），收到 {type(effects).__name__}")
        act = e.get("act", out["finished_act"])
        stage = e.get("stage", out["finished_stage"])
        if not _is_int(act) or not (1 <= act <= 3):
            raise RunLogError(f"events[{i}].act 必须是 1..3 的整数，收到 {act!r}")
        if not _is_int(stage) or not (1 <= stage <= 3):
            raise RunLogError(f"events[{i}].stage 必须是 1..3 的整数，收到 {stage!r}")
        out_events.append({
            "key": key, "option": opt, "option_label": label, "effects": dict(effects),
            "act": act, "stage": stage,
        })
    out["events"] = out_events

    shop = _opt_list(log, "shop")
    out_shop: list[dict[str, Any]] = []
    for i, s in enumerate(shop):
        s = _need_dict(s, f"shop[{i}]")
        item = _need_str(s.get("item"), f"shop[{i}].item")
        gold = s.get("gold", 0)
        if not _is_int(gold) or gold < 0:
            raise RunLogError(f"shop[{i}].gold 必须是 >=0 的整数，收到 {gold!r}")
        out_shop.append({"item": item, "gold": gold})
    out["shop"] = out_shop

    relics = _opt_list(log, "relics")
    for i, r in enumerate(relics):
        _need_str(r, f"relics[{i}]")
    out["relics"] = list(relics)

    out["kills"] = _opt_int(log, "kills", 0, 0)
    out["deaths"] = _opt_int(log, "deaths", 0, 0)
    out["gold"] = _opt_int(log, "gold", 0, -10**9)
    out["marks"] = _opt_int(log, "marks", 0, -10**9)
    out["heal"] = _opt_int(log, "heal", 0, 0)
    out["rerolls"] = _opt_int(log, "rerolls", 0, 0)

    aborted = _opt_list(log, "aborted")
    out_aborted: list[dict[str, Any]] = []
    for i, a in enumerate(aborted):
        a = _need_dict(a, f"aborted[{i}]")
        kind = a.get("kind")
        if kind not in ABORT_KINDS:
            raise RunLogError(f"aborted[{i}].kind 必须是 abandon|death|left_event|fled 之一，收到 {kind!r}")
        act = a.get("act", out["finished_act"])
        stage = a.get("stage", out["finished_stage"])
        if not _is_int(act) or not (1 <= act <= 3):
            raise RunLogError(f"aborted[{i}].act 必须是 1..3 的整数，收到 {act!r}")
        if not _is_int(stage) or not (1 <= stage <= 3):
            raise RunLogError(f"aborted[{i}].stage 必须是 1..3 的整数，收到 {stage!r}")
        entry: dict[str, Any] = {"kind": kind, "act": act, "stage": stage}
        for k in ("ref", "node", "option_label"):
            if k in a and a[k] is not None:
                if not isinstance(a[k], str):
                    raise RunLogError(f"aborted[{i}].{k} 必须是字符串，收到 {type(a[k]).__name__}")
                entry[k] = a[k]
        out_aborted.append(entry)
    out["aborted"] = out_aborted

    prior = _opt_list(log, "prior_steles")
    for i, p in enumerate(prior):
        if not isinstance(p, str):
            raise RunLogError(f"prior_steles[{i}] 必须是字符串，收到 {type(p).__name__}")
    out["prior_steles"] = list(prior)

    return out


# --------------------------------------------------------------------------- #
# 选材（步骤 ①/②：世界侧材料）
# --------------------------------------------------------------------------- #

@dataclass
class Material:
    """一个世界侧材料（不可译材料 untranslatable=True，images 为空）。"""

    category: str
    role: str            # "abort" | "consequence"
    priority: int
    slots: dict[str, Any] = field(default_factory=dict)
    images: list[str] = field(default_factory=list)
    order: int = 0
    untranslatable: bool = False
    tag: str = ""


def _free_images(cat: str) -> list[str]:
    return [img["id"] for img in CATEGORIES[cat]["images"]]


def _clean_effects(effects: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in effects.items():
        if v in (0, False, None):
            continue
        out[k] = v
    return out


def _infer_result(effects: dict[str, Any]) -> str:
    """由 effects 推断 success/fail（chance 选项的显式结果缺省时用）。"""

    def n(k: str) -> float:
        v = effects.get(k, 0)
        return v if isinstance(v, (int, float)) and not isinstance(v, bool) else 0

    gains = n("gold") > 0 or n("marks") > 0 or n("hp") > 0 or bool(effects.get("relic")) or bool(effects.get("card"))
    losses = n("gold") < 0 or n("marks") < 0 or n("hp") < 0
    if gains:
        return "success"
    if losses:
        return "fail"
    return "neutral"


def _event_image_ids(key: str, option: int, effects: dict[str, Any]) -> list[str]:
    """返回该事件实例可用的图片序列 [specific..., generic...]；至少 2 张才算可译。"""
    spec = CATEGORIES[key]
    result = _infer_result(effects)
    specific: list[str] = []
    generic: list[str] = []
    all_specific: list[str] = []
    for img in spec["images"]:
        if img.get("generic"):
            generic.append(img["id"])
            continue
        all_specific.append(img["id"])
        when = img.get("when") or {}
        opt_ok = when.get("opt") in (None, 0, option)
        res_ok = when.get("result", "any") in ("any", result)
        if opt_ok and res_ok:
            specific.append(img["id"])
    if not specific:
        specific = list(all_specific)
    matched = specific + generic
    if len(matched) < 2:
        allids = [img["id"] for img in spec["images"]]
        matched = allids
    return matched if len(matched) >= 2 else []


def _is_avoidance(event: dict[str, Any]) -> bool:
    """事件选项是否「回避项」：无实际效果且标签是离开/绕开/不赌/无视…（或第 3 项）。"""
    if _clean_effects(event["effects"]):
        return False
    if event["option_label"] in AVOID_LABELS:
        return True
    return event["option"] == 3


def extract_materials(log: dict[str, Any]) -> dict[str, Any]:
    """从规范化的 run_log 提取中止/后果材料（步骤 ① 选材 + 步骤 ② 世界侧翻译）。"""
    fin_act, fin_stage = log["finished_act"], log["finished_stage"]
    aborts: list[Material] = []
    cons: list[Material] = []
    cons_all: list[Material] = []
    order = 0

    def add_cons(m: Material) -> None:
        nonlocal order
        m.order = order
        order += 1
        cons_all.append(m)
        if not m.untranslatable:
            cons.append(m)

    def add_abort(m: Material) -> None:
        nonlocal order
        m.order = order
        order += 1
        aborts.append(m)

    # ---- 中止：显式 aborted ----
    explicit_left_refs: set[str] = set()
    for a in log["aborted"]:
        kind = a["kind"]
        act = a["act"]
        stage = a["stage"]
        if kind == "abandon":
            add_abort(Material("abandon", "abort", 100, {"act": act}, _free_images("abandon")))
        elif kind == "death":
            add_abort(Material("death", "abort", 90, {"act": act, "stage": stage}, _free_images("death")))
        elif kind == "fled":
            add_abort(Material("fled", "abort", 80, {"act": act}, _free_images("fled")))
        elif kind == "left_event":
            ref = a.get("ref", "")
            if ref:
                explicit_left_refs.add(ref)
            at = EVENT_AT.get(ref, DEFAULT_AVOID_AT)
            add_abort(Material("avoid", "abort", 70, {"at": at}, _free_images("avoid")))
    # ---- 后果：事件（含回避项派生 left_event 中止） ----
    derived_avoid: list[Material] = []
    for ev in log["events"]:
        key = ev["key"]
        if key not in CATEGORIES:
            add_cons(Material("unknown", "consequence", 90, untranslatable=True, tag="unknown_event"))
            continue
        if _is_avoidance(ev):
            if key not in explicit_left_refs:
                derived_avoid.append(Material(
                    "avoid", "abort", 70, {"at": EVENT_AT.get(key, DEFAULT_AVOID_AT)}, _free_images("avoid"),
                ))
            continue
        clean = _clean_effects(ev["effects"])
        if not clean:
            continue
        matched = _event_image_ids(key, ev["option"], clean)
        if not matched:
            add_cons(Material("unknown", "consequence", 90, untranslatable=True, tag="unknown_event"))
            continue
        # 事件强度：卡/遗物 > 印记 > 生命 > 金钱；用于「多事件时谁当主材」
        impact = 0
        if clean.get("card") or clean.get("relic"):
            impact += 5
        impact += min(abs(int(clean.get("marks", 0) or 0)) * 2, 7)
        impact += min(abs(int(clean.get("hp", 0) or 0)) // 2, 4)
        impact += min(abs(int(clean.get("gold", 0) or 0)) // 5, 3)
        impact = min(impact, 9)
        add_cons(Material(
            key, "consequence", 80 + impact, {"act": ev["act"]}, matched,
        ))
    for m in derived_avoid:
        add_abort(m)
    # ---- 后果：boss ----
    known_boss_acts = [BOSS_ACT[b] for b in log["bosses"] if b in BOSS_ACT]
    unknown_boss = any(b not in BOSS_ACT for b in log["bosses"])
    if known_boss_acts:
        b_act = max(known_boss_acts)
        add_cons(Material("boss", "consequence", 100 + b_act, {"act": b_act}, _free_images("boss")))
    if unknown_boss:
        add_cons(Material("unknown", "consequence", 99, untranslatable=True, tag="unknown_boss"))
    # ---- 后果：旧物（遗物） ----
    known_relics = [r for r in log["relics"] if r in RELIC_WORLD]
    unknown_relic = any(r not in RELIC_WORLD for r in log["relics"])
    if known_relics:
        last = known_relics[-1]
        add_cons(Material(
            "relic", "consequence", 70,
            {"r": RELIC_WORLD[last], "k": len(log["relics"])},
            _free_images("relic"),
        ))
    if unknown_relic:
        add_cons(Material("unknown", "consequence", 75, untranslatable=True, tag="unknown_relic"))
    # ---- 后果：商店 ----
    known_shop = [s for s in log["shop"] if s["item"] in SHOP_ITEMS]
    unknown_shop = any(s["item"] not in SHOP_ITEMS for s in log["shop"])
    if known_shop:
        add_cons(Material("shop", "consequence", 60, {}, _free_images("shop")))
    if unknown_shop:
        add_cons(Material("unknown", "consequence", 65, untranslatable=True, tag="unknown_shop_item"))
    # ---- 后果：路线节点（fight/elite/rest 是实际发生的行动；event/shop 节点由事件/购买体现） ----
    node_prio = {"fight": 30, "elite": 50, "rest": 40}
    for r in log["routes"]:
        node = r["node"]
        if node in node_prio:
            add_cons(Material(node, "consequence", node_prio[node], {}, _free_images(node)))
        elif node in ("event", "shop"):
            continue
        else:
            add_cons(Material("unknown", "consequence", 95, untranslatable=True, tag="unknown_route_node"))
    # ---- 后果：击杀次数（次数句材料，优先级最低） ----
    if log["kills"] > 0:
        add_cons(Material("counts", "consequence", 20, {"n": log["kills"]}, _free_images("counts"), tag="counts"))

    # ---- 战败推断：outcome=defeat 且无 death 中止 ----
    if log["outcome"] == "defeat" and not any(a.role == "abort" and a.category == "death" for a in aborts):
        add_abort(Material("death", "abort", 90, {"act": fin_act, "stage": fin_stage}, _free_images("death")))

    return {"aborts": aborts, "cons": cons, "cons_all": cons_all}


# --------------------------------------------------------------------------- #
# 候选构建（步骤 ④/⑤/⑥）
# --------------------------------------------------------------------------- #

def _state_key(state: str) -> str:
    return {"有主语": "subject", "无主语": "none", "矛盾主语": "paradox", "他者主语": "other"}[state]


_SLOT_RE = re.compile(r"\{(\w+)\}")


def fill_slots(text: str, slots: dict[str, Any]) -> str:
    """填 slot：{act}/{stage}/{n}/{k} → 中文数字，{r}/{at} → 世界侧名词。

    {nt}/{kt} 是「两」变体：计数词（次/件）前 n=2 时用「两」而不是「二」，
    由 n/k 自动派生，模板里在量词前用 {nt}/{kt}，序号「第{n}次」仍用 {n}。
    """
    slots = dict(slots)
    if isinstance(slots.get("n"), int):
        slots.setdefault("nt", "两" if slots["n"] == 2 else cn_num(slots["n"]))
    if isinstance(slots.get("k"), int):
        slots.setdefault("kt", "两" if slots["k"] == 2 else cn_num(slots["k"]))

    def repl(m: Any) -> str:
        key = m.group(1)
        if key not in slots:
            raise KeyError(f"模板槽 {{{key}}} 未提供，slots={sorted(slots)}")
        val = slots[key]
        if key in ("act", "stage", "n", "k") and isinstance(val, int):
            return cn_num(val)
        return str(val)

    return _SLOT_RE.sub(repl, text)


def render_image(cat: str, image_id: str, state: str, slots: dict[str, Any]) -> str:
    """渲染某类别某意象在指定主语态下的世界侧文本。"""
    img = _IMAGE_INDEX[cat][image_id]
    return fill_slots(img[_state_key(state)], slots)


def image_reading(cat: str, image_id: str) -> tuple[str, str, str]:
    return _IMAGE_INDEX[cat][image_id]["reading"]


def _mat_tags(m: Material, primary: bool = False) -> set[str]:
    tags = {m.category, m.role}
    if primary:
        tags.add("primary")
    if m.tag == "counts":
        tags.add("counts")
    return tags


def _pick_img(m: Material, idx: int) -> str:
    """取第 idx 张匹配图；不足则夹到末张。"""
    return m.images[min(idx, len(m.images) - 1)]


def _make_candidate(
    cid: str,
    text: str,
    state: str,
    reading: tuple[str, str, str],
    coverage: set[str],
    materials: list[dict[str, str]],
    pattern: str,
    tiebreak: int,
) -> dict[str, Any]:
    kind, a, b = reading
    cand: dict[str, Any] = {
        "candidate_id": cid,
        "text": text,
        "subject_state": state,
        "readings": [a, b],
        "ambiguity_kind": kind,
        "coverage": sorted(set(coverage)),
        "materials": materials,
        "pattern": pattern,
        "tiebreak": tiebreak,
    }
    res = textlint.lint_stele(cand)
    cand["chars"] = res["chars"]
    cand["lint"] = res
    return cand


def _materials_meta(pairs: list[tuple[Material, str]]) -> list[dict[str, str]]:
    return [{"category": m.category, "role": m.role, "image": img} for m, img in pairs]


def build_normal_candidates(
    log: dict[str, Any],
    primary: Material,
    second: Material | None,
    counts_mat: Material | None,
    state: str,
    rng: random.Random,
) -> list[dict[str, Any]]:
    """生成 3 个普通候选（c1 主材+二手 / c2 主材 / c3 次数句或倒装或第三意象）。

    自由选图类（≥3 张图）用 seed 派生一个 3 图排列，c1/c2/c3 各取一张（互异，读法随图）；
    事件类固定 c1=特定图、c2=通用图、c3=特定图（特定图读法=评价/施受，通用图读法=时间）。
    """
    p = primary
    is_event = CATEGORIES[p.category]["kind"] == "event"
    if is_event or len(p.images) < 3:
        i1, i2, i3 = 0, min(1, len(p.images) - 1), 0
    else:
        i1, i2, i3 = rng.sample(range(len(p.images)), 3)
    p_img1, p_img2, p_img3 = p.images[i1], p.images[i2], p.images[i3]

    # ---- c1：主材(img1, 态) [+ 二手 none] ----
    p_text = render_image(p.category, p_img1, state, p.slots)
    cov1 = _mat_tags(p, primary=True)
    mats1: list[tuple[Material, str]] = [(p, p_img1)]
    if second is not None:
        s_img = _pick_img(second, 0)
        text1 = p_text + render_image(second.category, s_img, "无主语", second.slots)
        cov1 |= _mat_tags(second)
        cov1.add("secondary")
        mats1.append((second, s_img))
        pat1 = "pair"
    else:
        text1 = p_text
        pat1 = "solo"
    cand1 = _make_candidate(
        "c1", text1, state, image_reading(p.category, p_img1), cov1,
        _materials_meta(mats1), pat1, rng.randrange(1_000_000),
    )

    # ---- c2：主材(img2, 态) ----
    text2 = render_image(p.category, p_img2, state, p.slots)
    cov2 = _mat_tags(p, primary=True)
    cand2 = _make_candidate(
        "c2", text2, state, image_reading(p.category, p_img2), cov2,
        _materials_meta([(p, p_img2)]), "solo", rng.randrange(1_000_000),
    )

    # ---- c3：次数句 > 倒装对句 > 第三意象 / 幕框 ----
    if p.category == "counts":
        text3 = render_image(p.category, p_img3, state, p.slots)
        cov3 = _mat_tags(p, primary=True)
        cand3 = _make_candidate(
            "c3", text3, state, image_reading(p.category, p_img3), cov3,
            _materials_meta([(p, p_img3)]), "solo", rng.randrange(1_000_000),
        )
    elif counts_mat is not None and counts_mat is not p:
        k_img = _pick_img(counts_mat, 0)
        text3 = render_image(counts_mat.category, k_img, state, counts_mat.slots) + render_image(
            p.category, p_img3, "无主语", p.slots,
        )
        cov3 = _mat_tags(p, primary=True) | _mat_tags(counts_mat) | {"secondary"}
        cand3 = _make_candidate(
            "c3", text3, state, image_reading(p.category, p_img3), cov3,
            _materials_meta([(counts_mat, k_img), (p, p_img3)]), "count_lead", rng.randrange(1_000_000),
        )
    elif second is not None:
        s_img = _pick_img(second, 0)
        text3 = render_image(second.category, s_img, state, second.slots) + render_image(
            p.category, p_img3, "无主语", p.slots,
        )
        cov3 = _mat_tags(p, primary=True) | _mat_tags(second) | {"secondary"}
        cand3 = _make_candidate(
            "c3", text3, state, image_reading(p.category, p_img3), cov3,
            _materials_meta([(second, s_img), (p, p_img3)]), "reverse_pair", rng.randrange(1_000_000),
        )
    elif is_event or len(p.images) < 3:
        act = p.slots.get("act", log["finished_act"])
        text3 = "第" + cn_num(act) + "幕，" + render_image(p.category, p_img1, state, p.slots)
        cov3 = _mat_tags(p, primary=True)
        cand3 = _make_candidate(
            "c3", text3, state, image_reading(p.category, p_img1), cov3,
            _materials_meta([(p, p_img1)]), "act_frame", rng.randrange(1_000_000),
        )
    else:
        text3 = render_image(p.category, p_img3, state, p.slots)
        cov3 = _mat_tags(p, primary=True)
        cand3 = _make_candidate(
            "c3", text3, state, image_reading(p.category, p_img3), cov3,
            _materials_meta([(p, p_img3)]), "solo", rng.randrange(1_000_000),
        )

    return [cand1, cand2, cand3]


def build_pool_candidates(
    templates: list[dict[str, Any]],
    coverage: tuple[str, ...],
    pattern: str,
    rng: random.Random,
) -> list[dict[str, Any]]:
    """从 4 条白碑/兜底模板里按 seed 取 3 条（互异），构造候选。"""
    picks = rng.sample(range(len(templates)), 3)
    out: list[dict[str, Any]] = []
    for j, idx in enumerate(picks):
        t = templates[idx]
        out.append(_make_candidate(
            f"c{j + 1}", t["text"], "有主语", t["reading"], set(coverage),
            [], pattern, rng.randrange(1_000_000),
        ))
    return out


def pick_chosen(candidates: list[dict[str, Any]], required: list[str]) -> int | None:
    """在 lint 通过且 coverage ⊇ required 的候选里取 CJK 最短；并列按 tiebreak。

    返回下标；无合格候选 → None（调用方走兜底）。纯函数，便于单测覆盖
    「全部不通过 / 都不覆盖 / 并列取 seed」三类分支。
    """
    need = set(required)
    eligible = [
        i for i, c in enumerate(candidates)
        if c.get("lint", {}).get("ok") and need <= set(c.get("coverage", []))
    ]
    if not eligible:
        return None
    return min(eligible, key=lambda i: (candidates[i]["chars"], candidates[i]["tiebreak"], i))


def _candidate_digest(cand: dict[str, Any]) -> tuple:
    return (cand["text"], tuple(cand["readings"]), cand["ambiguity_kind"], tuple(cand["coverage"]), cand["subject_state"])


def _fallback_result(
    log: dict[str, Any],
    eff_seed: int,
    age: int,
    required: list[str],
    reason: str,
    rng: random.Random,
    lint_ok: bool = True,
) -> dict[str, Any]:
    cands = build_pool_candidates(FALLBACK_TEMPLATES, FALLBACK_COVERAGE, "fallback", rng)
    idx = pick_chosen(cands, required)
    if idx is None:  # 理论不可达：兜底覆盖率 ⊇ 任何 required
        idx = min(range(len(cands)), key=lambda i: (cands[i]["chars"], cands[i]["tiebreak"], i))
    chosen = dict(cands[idx])
    chosen["chosen"] = True
    return {
        "run_id": log["run_id"],
        "seed": eff_seed,
        "stele_age": age,
        "subject_state": "有主语",
        "white": False,
        "fallback": True,
        "fallback_reason": reason,
        "required": list(required),
        "candidates": cands,
        "chosen": chosen,
        "chosen_index": idx,
        "lint": {
            "ok": all(c["lint"]["ok"] for c in cands) and chosen["lint"]["ok"],
            "candidate_violations": sum(len(c["lint"]["violations"]) for c in cands),
            "candidate_warnings": sum(len(c["lint"]["warnings"]) for c in cands),
            "chosen_ok": chosen["lint"]["ok"],
        },
    }


def generate(run_log: dict[str, Any], seed: int | None = None) -> dict[str, Any]:
    """B1 战记碑生成：run_log → 3 候选 → lint → 最短且覆盖（或白碑/兜底）。

    确定性：同 run_log + 同 seed → 完全相同的输出（rng 由 f"stele:{seed}:{run_id}" 派生）。
    """
    log = validate_run_log(run_log)
    eff_seed = int(seed) if seed is not None else int(log["seed"])
    run_id = log["run_id"]
    rng = random.Random(f"stele:{eff_seed}:{run_id}")
    age = min(len(log["prior_steles"]), MAX_AGE)

    mats = extract_materials(log)
    aborts, cons, cons_all = mats["aborts"], mats["cons"], mats["cons_all"]
    white = not aborts and not cons_all

    # ---- 白碑：无后果且无中止 ----
    if white:
        required = ["primary", "white"]
        cands = build_pool_candidates(WHITE_TEMPLATES, WHITE_COVERAGE, "white", rng)
        idx = pick_chosen(cands, required)
        if idx is None:  # 理论不可达
            idx = min(range(len(cands)), key=lambda i: (cands[i]["chars"], cands[i]["tiebreak"], i))
        chosen = dict(cands[idx])
        chosen["chosen"] = True
        return {
            "run_id": run_id,
            "seed": eff_seed,
            "stele_age": age,
            "subject_state": "有主语",
            "white": True,
            "fallback": False,
            "fallback_reason": None,
            "required": required,
            "candidates": cands,
            "chosen": chosen,
            "chosen_index": idx,
            "lint": {
                "ok": all(c["lint"]["ok"] for c in cands) and chosen["lint"]["ok"],
                "candidate_violations": sum(len(c["lint"]["violations"]) for c in cands),
                "candidate_warnings": sum(len(c["lint"]["warnings"]) for c in cands),
                "chosen_ok": chosen["lint"]["ok"],
            },
        }

    # ---- 选主材 ----
    if aborts:
        primary = min(aborts, key=lambda m: (-m.priority, m.order))
    else:
        primary = max(cons_all, key=lambda m: (m.priority, m.order))

    required = ["primary"]
    if aborts:
        required.append("abort")
    if cons_all:
        required.append("consequence")

    # ---- 主材不可译 → 直接兜底 ----
    if primary is None or primary.untranslatable:
        return _fallback_result(log, eff_seed, age, required, "primary_untranslatable", rng)

    # ---- 二手材料（主材之外最重的可译后果）与 counts 材料 ----
    candidates_other = [m for m in cons if not m.untranslatable and m.order != primary.order]
    second: Material | None = max(candidates_other, key=lambda m: (m.priority, m.order)) if candidates_other else None
    counts_mat: Material | None = next((m for m in cons if m.category == "counts"), None)

    # ---- 主语态掷签（白碑/兜底不掷；此处已排除白碑，兜底在不可译分支之前已返回） ----
    state = roll_subject_state(rng, age)

    # ---- 生成 3 候选并逐条 lint ----
    cands = build_normal_candidates(log, primary, second, counts_mat, state, rng)

    common = {
        "run_id": run_id,
        "seed": eff_seed,
        "stele_age": age,
        "subject_state": state,
        "white": False,
        "fallback": False,
        "fallback_reason": None,
        "required": required,
    }

    def _fallback_from(reason: str) -> dict[str, Any]:
        return _fallback_result(log, eff_seed, age, required, reason, rng)

    if len(cands) != 3:
        return _fallback_from("candidate_count")
    if any(not c["lint"]["ok"] for c in cands):
        return _fallback_from("candidate_lint_failed")
    if len({c["text"] for c in cands}) != 3:
        return _fallback_from("candidate_duplicate")

    idx = pick_chosen(cands, required)
    if idx is None:
        return _fallback_from("no_covering_candidate")

    chosen = dict(cands[idx])
    chosen["chosen"] = True
    result = dict(common)
    result.update({
        "candidates": cands,
        "chosen": chosen,
        "chosen_index": idx,
        "lint": {
            "ok": all(c["lint"]["ok"] for c in cands) and chosen["lint"]["ok"],
            "candidate_violations": sum(len(c["lint"]["violations"]) for c in cands),
            "candidate_warnings": sum(len(c["lint"]["warnings"]) for c in cands),
            "chosen_ok": chosen["lint"]["ok"],
        },
    })
    return result


# --------------------------------------------------------------------------- #
# 仿真：200 局合成 run_log → 生成/ lint / 覆盖 / 取值 统计
# --------------------------------------------------------------------------- #

# 12 个事件在游戏侧的选项与数值（来源 game.json；仿真只用来造真 run_log）。
# avoid=True 表示回避项（effects 为空，自动派生 left_event 中止）。
SIM_EVENTS: dict[str, list[dict[str, Any]]] = {
    "blood_spring": [
        {"label": "饮下泉水", "effects": {"hp": 8, "gold": -5}},
        {"label": "投入金币", "effects": {"gold": -8, "marks": 2}},
        {"label": "离开", "avoid": True},
    ],
    "lost_chest": [
        {"label": "撬开（60% 成功）", "chance": 0.6, "success": {"gold": 15, "marks": 1}, "fail": {"hp": -4}},
        {"label": "献上鲜血", "effects": {"hp": -4, "gold": 8}},
        {"label": "绕开", "avoid": True},
    ],
    "dice_gamble": [
        {"label": "押 10 金", "chance": 0.5, "success": {"gold": 20}, "fail": {"gold": -10}},
        {"label": "押 5 金", "chance": 0.5, "success": {"gold": 10}, "fail": {"gold": -5}},
        {"label": "不赌", "avoid": True},
    ],
    "altar": [
        {"label": "献祭鲜血", "effects": {"hp": -8, "card": True}},
        {"label": "祈祷", "effects": {"gold": -6, "marks": 2}},
        {"label": "离开", "avoid": True},
    ],
    "wounded": [
        {"label": "救治", "effects": {"gold": -8, "marks": 3}},
        {"label": "搜刮", "effects": {"gold": 12, "hp": -4}},
        {"label": "无视", "avoid": True},
    ],
    "mist_chest": [
        {"label": "打开（70% 成功）", "chance": 0.7, "success": {"relic": True}, "fail": {"hp": -8}},
        {"label": "点燃迷雾", "effects": {"gold": -5, "marks": 2}},
        {"label": "离开", "avoid": True},
    ],
    "stone_tablet": [
        {"label": "解读（50% 成功）", "chance": 0.5, "success": {"marks": 4}, "fail": {"hp": -4}},
        {"label": "砸碎", "effects": {"gold": 8}},
        {"label": "离开", "avoid": True},
    ],
    "bounty_note": [
        {"label": "撕下", "effects": {"gold": 12, "hp": -4}},
        {"label": "追查（60% 成功）", "chance": 0.6, "success": {"gold": 18}, "fail": {"gold": -6}},
        {"label": "离开", "avoid": True},
    ],
    "veteran_relic": [
        {"label": "收下", "effects": {"relic": True, "hp": -4}},
        {"label": "拿走金币", "effects": {"gold": 12}},
        {"label": "离开", "avoid": True},
    ],
    "abyss_echo": [
        {"label": "倾听（50% 成功）", "chance": 0.5, "success": {"card": True}, "fail": {"marks": -2}},
        {"label": "屏蔽", "effects": {"gold": 4}},
        {"label": "离开", "avoid": True},
    ],
    "thorn_gate": [
        {"label": "硬闯", "effects": {"hp": -8, "gold": 16}},
        {"label": "金币开路", "effects": {"gold": -10, "marks": 3}},
        {"label": "离开", "avoid": True},
    ],
    "campfire": [
        {"label": "烤火", "effects": {"hp": 8}},
        {"label": "整理行囊", "effects": {"gold": -6, "card": True}},
        {"label": "离开", "avoid": True},
    ],
}
EVENT_KEYS = tuple(SIM_EVENTS.keys())
RELIC_COST = {"relic": 18, "card": 12, "heal": 10}

# 仿真中的特殊局（固定索引，保证 200 局里必然覆盖白碑 / fallback / 各边界）。
SIM_WHITE_INDICES = tuple(range(3, 200, 25))                    # 3,28,...,178 → 8 局白碑
SIM_FALLBACK_INDICES = (7, 13, 20, 31, 44, 58, 72, 84, 97, 110, 121, 136)  # 12 局 fallback 探针
SIM_CRAFTED_INDICES = (0, 1, 2, 4, 5, 6, 8, 9, 10, 11, 12, 14)  # 12 局手工边界


def _sim_event(act: int, rng: random.Random, ctx: dict[str, Any]) -> dict[str, Any]:
    """按游戏侧选项造一个事件；同步累计 gold/marks/heal/relics。"""
    key = rng.choice(EVENT_KEYS)
    opts = SIM_EVENTS[key]
    opt_idx = rng.choices(range(len(opts)), weights=[42, 34, 24])[0]
    o = opts[opt_idx]
    if o.get("avoid"):
        effects: dict[str, Any] = {}
    elif "chance" in o:
        effects = dict(o["success"] if rng.random() < o["chance"] else o["fail"])
    else:
        effects = dict(o["effects"])
    for k, v in effects.items():
        if k == "gold":
            ctx["gold"] += int(v)
        elif k == "marks":
            ctx["marks"] += int(v)
        elif k == "hp" and int(v) > 0:
            ctx["heal"] += int(v)
        elif k == "relic":
            ctx["relics"].append(rng.choice(RELIC_KEYS))
    return {"key": key, "option": opt_idx + 1, "option_label": o["label"], "effects": effects, "act": act}


def _random_sim_log(i: int, seed: int, rng: random.Random, prior_steles: list[str]) -> dict[str, Any]:
    """确定性伪随机造一局常规 run_log（victory/defeat/abandon + 路线/事件/商店/遗物）。"""
    act_choices = [1, 2, 3] if i % 3 else [3, 2, 1]
    outcome = rng.choices(["victory", "defeat", "abandon"], weights=[0.30, 0.35, 0.35])[0]
    if outcome == "victory":
        fin_act, fin_stage = 3, 3
        bosses = ["a1", "a2", "a3"]
    elif outcome == "defeat":
        fin_act = rng.choice(act_choices)
        fin_stage = rng.randint(1, 2)
        bosses = [f"a{a}" for a in range(1, fin_act)]
    else:
        fin_act = rng.choice(act_choices)
        fin_stage = rng.randint(1, 3)
        bosses = [f"a{a}" for a in range(1, fin_act)]

    ctx: dict[str, Any] = {"gold": 0, "marks": 0, "heal": 0, "relics": []}
    routes: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []
    shop: list[dict[str, Any]] = []
    kills = 0
    for act in range(1, fin_act + 1):
        last_act = act == fin_act
        n_nodes = rng.randint(1, 3) if last_act and outcome != "victory" else rng.randint(2, 4)
        for _ in range(n_nodes):
            node = rng.choices(["fight", "elite", "rest", "event", "shop"], weights=[30, 18, 14, 23, 15])[0]
            routes.append({"act": act, "node": node})
            if node == "fight":
                kills += rng.randint(2, 6)
            elif node == "elite":
                kills += rng.randint(2, 4)
                if rng.random() < 0.5:
                    ctx["relics"].append(rng.choice(RELIC_KEYS))
            elif node == "rest":
                ctx["heal"] += 8
            elif node == "event":
                events.append(_sim_event(act, rng, ctx))
            elif node == "shop":
                if rng.random() < 0.65:
                    item = rng.choice(["relic", "card", "heal"])
                    shop.append({"item": item, "gold": RELIC_COST[item]})
                    ctx["gold"] -= RELIC_COST[item]
                    if item == "relic":
                        ctx["relics"].append(rng.choice(RELIC_KEYS))
                    elif item == "heal":
                        ctx["heal"] += 8
    kills += 3 * len(bosses) + rng.randint(0, 2)

    aborted: list[dict[str, Any]] = []
    if outcome == "defeat":
        # 80% 显式写 death；20% 省略 → 由 outcome=defeat 推断（两路都测）
        if rng.random() < 0.80:
            aborted.append({"kind": "death", "act": fin_act, "stage": fin_stage})
        if rng.random() < 0.15 and fin_act > 1:
            aborted.append({"kind": "fled", "act": fin_act - 1, "stage": 2, "node": "elite"})
    elif outcome == "abandon":
        if rng.random() < 0.70:
            aborted.append({"kind": "abandon", "act": fin_act, "stage": fin_stage})
        if rng.random() < 0.12:
            aborted.append({"kind": "fled", "act": fin_act, "stage": max(1, fin_stage - 1), "node": "fight"})

    return {
        "run_id": f"sim-{i:03d}",
        "seed": seed + i,
        "outcome": outcome,
        "finished_act": fin_act,
        "finished_stage": fin_stage,
        "bosses": bosses,
        "routes": routes,
        "events": events,
        "shop": shop,
        "relics": ctx["relics"],
        "kills": kills,
        "deaths": 1 if outcome == "defeat" else 0,
        "aborted": aborted,
        "gold": ctx["gold"],
        "marks": ctx["marks"],
        "heal": ctx["heal"],
        "rerolls": rng.randint(0, 2),
        "prior_steles": list(prior_steles),
    }


def _white_sim_log(i: int, seed: int, rng: random.Random) -> dict[str, Any]:
    """白碑局：无后果且无中止。空跑（无路线）或纯路过（只经过 event/shop 岔口但没发生任何事）。"""
    pure_pass = i % 2 == 1
    act = rng.randint(1, 3)
    return {
        "run_id": f"sim-{i:03d}",
        "seed": seed + i,
        "outcome": "abandon",
        "finished_act": act,
        "finished_stage": rng.randint(1, 3),
        "bosses": [],
        "routes": [{"act": act, "node": "event"}] if pure_pass else [],
        "events": [],
        "shop": [],
        "relics": [],
        "kills": 0,
        "deaths": 0,
        "aborted": [],
        "gold": 0,
        "marks": 0,
        "heal": 0,
        "rerolls": 0,
        "prior_steles": [],
    }


def _fallback_sim_log(i: int, seed: int, idx: int) -> dict[str, Any]:
    """fallback 探针：不可译材料（未知事件 / 未知节点 / 未知遗物）触发兜底。"""
    base: dict[str, Any] = {
        "run_id": f"sim-{i:03d}",
        "seed": seed + i,
        "outcome": "abandon",
        "finished_act": 2,
        "finished_stage": 1,
        "bosses": [],
        "routes": [],
        "events": [],
        "shop": [],
        "relics": [],
        "kills": 0,
        "deaths": 0,
        "aborted": [],
        "gold": 0,
        "marks": 0,
        "heal": 0,
        "rerolls": 0,
        "prior_steles": [],
    }
    kind = idx % 5
    if kind == 0:  # 只有未知事件 → 主材不可译
        base["events"] = [{"key": "mystery_gate", "option": 1, "option_label": "推开", "effects": {"gold": 6}}]
    elif kind == 1:  # 未知事件 + 战败（推断 death）→ 主材=death，未知后果无法覆盖
        base["outcome"] = "defeat"
        base["events"] = [{"key": "unknown_omen", "option": 1, "option_label": "细看", "effects": {"marks": 2}}]
    elif kind == 2:  # 未知路线节点 → 主材不可译
        base["routes"] = [{"act": 1, "node": "mystery_room"}]
    elif kind == 3:  # 未知事件 + 已知 fight/kills → 未知事件优先级 90 压过 fight/counts → 主材不可译
        base["events"] = [{"key": "mystery_gate", "option": 1, "option_label": "推开", "effects": {"gold": 6}}]
        base["routes"] = [{"act": 1, "node": "fight"}]
        base["kills"] = 9
    else:  # 未知遗物 → 主材不可译
        base["relics"] = ["unknown_totem"]
    return base


def _crafted_sim_log(i: int, seed: int, kind: str) -> dict[str, Any]:
    """12 个手工边界局：覆盖 boss 主材 / 各类中止 / 纯事件 / 纯次数 / 纯 boss / 旧物+商店等。"""
    common = {
        "run_id": f"sim-{i:03d}", "seed": seed + i, "prior_steles": [],
        "gold": 0, "marks": 0, "heal": 0, "rerolls": 0,
    }
    if kind == "victory_full":
        return {**common, "outcome": "victory", "finished_act": 3, "finished_stage": 3,
                "bosses": ["a1", "a2", "a3"],
                "routes": [{"act": 1, "node": "fight"}, {"act": 1, "node": "event"}, {"act": 1, "node": "shop"},
                           {"act": 2, "node": "elite"}, {"act": 2, "node": "event"}, {"act": 2, "node": "rest"},
                           {"act": 3, "node": "fight"}, {"act": 3, "node": "event"}, {"act": 3, "node": "shop"}],
                "events": [
                    {"key": "blood_spring", "option": 1, "option_label": "饮下泉水", "effects": {"hp": 8, "gold": -5}, "act": 1},
                    {"key": "dice_gamble", "option": 1, "option_label": "押 10 金", "effects": {"gold": 20}, "act": 2},
                    {"key": "altar", "option": 1, "option_label": "献祭鲜血", "effects": {"hp": -8, "card": True}, "act": 3},
                ],
                "shop": [{"item": "relic", "gold": 18}, {"item": "heal", "gold": 10}],
                "relics": ["blood_stone", "echo_bell"], "kills": 38, "deaths": 0, "aborted": [],
                "gold": 47, "marks": 9, "heal": 16, "rerolls": 1}
    if kind == "defeat_abort":
        return {**common, "outcome": "defeat", "finished_act": 2, "finished_stage": 2,
                "bosses": ["a1"],
                "routes": [{"act": 1, "node": "fight"}, {"act": 1, "node": "event"}, {"act": 1, "node": "rest"},
                           {"act": 2, "node": "fight"}, {"act": 2, "node": "event"}],
                "events": [
                    {"key": "mist_chest", "option": 1, "option_label": "打开（70% 成功）", "effects": {"relic": True}, "act": 1},
                    {"key": "stone_tablet", "option": 1, "option_label": "解读（50% 成功）", "effects": {"hp": -4}, "act": 2},
                ],
                "shop": [], "relics": ["hunter_totem"], "kills": 17, "deaths": 1,
                "aborted": [{"kind": "death", "act": 2, "stage": 2}], "gold": 10, "marks": 3, "heal": 8, "rerolls": 0}
    if kind == "abandon_mixed":
        return {**common, "outcome": "abandon", "finished_act": 1, "finished_stage": 2, "bosses": [],
                "routes": [{"act": 1, "node": "fight"}, {"act": 1, "node": "event"}, {"act": 1, "node": "event"}],
                "events": [
                    {"key": "blood_spring", "option": 1, "option_label": "饮下泉水", "effects": {"hp": 8, "gold": -5}, "act": 1},
                    {"key": "dice_gamble", "option": 3, "option_label": "不赌", "effects": {}, "act": 1},
                ],
                "shop": [], "relics": [], "kills": 5, "deaths": 0,
                "aborted": [{"kind": "abandon", "act": 1, "stage": 2}], "gold": -5, "marks": 0, "heal": 8, "rerolls": 1}
    if kind == "left_event_only":
        return {**common, "outcome": "abandon", "finished_act": 1, "finished_stage": 1, "bosses": [],
                "routes": [{"act": 1, "node": "event"}],
                "events": [{"key": "dice_gamble", "option": 3, "option_label": "不赌", "effects": {}, "act": 1}],
                "shop": [], "relics": [], "kills": 0, "deaths": 0, "aborted": []}
    if kind == "event_only_blood":
        return {**common, "outcome": "abandon", "finished_act": 2, "finished_stage": 1, "bosses": [],
                "routes": [{"act": 2, "node": "event"}],
                "events": [{"key": "blood_spring", "option": 1, "option_label": "饮下泉水", "effects": {"hp": 8, "gold": -5}, "act": 2}],
                "shop": [], "relics": [], "kills": 0, "deaths": 0, "aborted": [], "gold": -5}
    if kind == "event_only_altar":
        return {**common, "outcome": "abandon", "finished_act": 1, "finished_stage": 2, "bosses": [],
                "routes": [{"act": 1, "node": "event"}],
                "events": [{"key": "altar", "option": 2, "option_label": "祈祷", "effects": {"gold": -6, "marks": 2}, "act": 1}],
                "shop": [], "relics": [], "kills": 0, "deaths": 0, "aborted": [], "gold": -6, "marks": 2}
    if kind == "death_only":
        return {**common, "outcome": "defeat", "finished_act": 3, "finished_stage": 1, "bosses": [],
                "routes": [], "events": [], "shop": [], "relics": [], "kills": 0, "deaths": 1,
                "aborted": [{"kind": "death", "act": 3, "stage": 1}]}
    if kind == "abandon_only":
        return {**common, "outcome": "abandon", "finished_act": 2, "finished_stage": 1, "bosses": [],
                "routes": [], "events": [], "shop": [], "relics": [], "kills": 0, "deaths": 0,
                "aborted": [{"kind": "abandon", "act": 2, "stage": 1}]}
    if kind == "boss_only":
        return {**common, "outcome": "victory", "finished_act": 3, "finished_stage": 3,
                "bosses": ["a1", "a2", "a3"], "routes": [], "events": [], "shop": [], "relics": [],
                "kills": 0, "deaths": 0, "aborted": []}
    if kind == "shop_relic":
        return {**common, "outcome": "abandon", "finished_act": 1, "finished_stage": 2, "bosses": [],
                "routes": [{"act": 1, "node": "shop"}],
                "events": [], "shop": [{"item": "relic", "gold": 18}, {"item": "card", "gold": 12}],
                "relics": ["echo_bell"], "kills": 0, "deaths": 0, "aborted": [], "gold": -30}
    if kind == "fled_run":
        return {**common, "outcome": "abandon", "finished_act": 1, "finished_stage": 2, "bosses": [],
                "routes": [{"act": 1, "node": "elite"}, {"act": 1, "node": "fight"}],
                "events": [], "shop": [], "relics": [], "kills": 6, "deaths": 0,
                "aborted": [{"kind": "fled", "act": 1, "stage": 2, "node": "elite"}]}
    if kind == "counts_only":
        return {**common, "outcome": "abandon", "finished_act": 1, "finished_stage": 2, "bosses": [],
                "routes": [{"act": 1, "node": "event"}], "events": [], "shop": [], "relics": [],
                "kills": 15, "deaths": 0, "aborted": []}
    raise RunLogError(f"未知 crafted 类型 {kind}")


_CRAFTED_KINDS = {
    0: "victory_full", 1: "defeat_abort", 2: "abandon_mixed", 4: "left_event_only",
    5: "event_only_blood", 6: "event_only_altar", 8: "death_only", 9: "abandon_only",
    10: "boss_only", 11: "shop_relic", 12: "fled_run", 14: "counts_only",
}


def run_simulation(n: int = 200, seed: int = 20261229) -> tuple[list[dict[str, Any]], list[tuple[dict[str, Any], str]]]:
    """跑 N 局仿真；返回 (records, logs_with_tags)。确定性：同 (n, seed) → 同结果。"""
    rng = random.Random(f"stele-sim-logs:{seed}")
    history: list[str] = []
    records: list[dict[str, Any]] = []
    logs: list[tuple[dict[str, Any], str]] = []
    for i in range(n):
        if i in SIM_WHITE_INDICES:
            log = _white_sim_log(i, seed, rng)
            tag = "white"
        elif i in SIM_FALLBACK_INDICES:
            order = SIM_FALLBACK_INDICES.index(i)
            probe_idx = [0, 1, 2, 3, 4, 0, 1, 2, 3, 4, 0, 1][order % 12]
            log = _fallback_sim_log(i, seed, probe_idx)
            tag = "fallback"
        elif i in _CRAFTED_KINDS:
            log = _crafted_sim_log(i, seed, _CRAFTED_KINDS[i])
            tag = "crafted:" + _CRAFTED_KINDS[i]
        else:
            age = rng.choices([0, 1, 2, 3, 5], weights=[55, 15, 12, 10, 8])[0]
            prior = history[-age:] if age and history else []
            log = _random_sim_log(i, seed, rng, prior)
            tag = "random"
        logs.append((log, tag))
        result = generate(log, seed=seed)
        records.append({"index": i, "tag": tag, "log": log, "result": result})
        history.append(result["chosen"]["text"])
    return records, logs


def _digest_records(records: list[dict[str, Any]]) -> str:
    h = hashlib.sha256()
    for rec in records:
        r = rec["result"]
        payload = {
            "i": rec["index"], "chosen": r["chosen"]["text"], "white": r["white"],
            "fallback": r["fallback"], "state": r["subject_state"],
            "cands": [[c["text"], c["ambiguity_kind"], c["coverage"], c["chars"]] for c in r["candidates"]],
        }
        h.update(json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8"))
    return h.hexdigest()


def summarize_simulation(records: list[dict[str, Any]], seed: int, deterministic: bool) -> dict[str, Any]:
    """把仿真 records 汇成 ≤40 行的机器可读 summary。"""
    n = len(records)
    cands = [c for rec in records for c in rec["result"]["candidates"]]
    chosen = [rec["result"]["chosen"] for rec in records]
    violations = sum(len(c["lint"]["violations"]) for c in cands)
    warnings = sum(len(c["lint"]["warnings"]) for c in cands)

    distinct_ok = all(len({c["text"] for c in rec["result"]["candidates"]}) == 3 for rec in records)
    coverage_ok = all(set(rec["result"]["required"]) <= set(rec["result"]["chosen"]["coverage"]) for rec in records)
    ambiguity_ok = all(len({c["ambiguity_kind"] for c in rec["result"]["candidates"]}) >= 2 for rec in records)
    lint_ok = all(c["lint"]["ok"] for c in cands)
    chosen_ok = all(c["lint"]["ok"] for c in chosen)

    white_recs = [rec for rec in records if rec["result"]["white"]]
    fallback_recs = [rec for rec in records if rec["result"]["fallback"]]
    normal_recs = [rec for rec in records if not rec["result"]["white"] and not rec["result"]["fallback"]]

    def state_dist(recs: list[dict[str, Any]]) -> dict[str, int]:
        d = {s: 0 for s in SUBJECT_STATES}
        for rec in recs:
            d[rec["result"]["subject_state"]] = d.get(rec["result"]["subject_state"], 0) + 1
        return d

    def frac_dist(d: dict[str, int]) -> dict[str, float]:
        total = sum(d.values()) or 1
        return {k: round(v / total, 3) for k, v in d.items()}

    # chosen 字数分布
    lens = [c["chars"] for c in chosen]
    buckets = {"8-10": 0, "11-13": 0, "14-16": 0, "17-20": 0, "21-25": 0, "26-40": 0}
    for L in lens:
        if L <= 10:
            buckets["8-10"] += 1
        elif L <= 13:
            buckets["11-13"] += 1
        elif L <= 16:
            buckets["14-16"] += 1
        elif L <= 20:
            buckets["17-20"] += 1
        elif L <= 25:
            buckets["21-25"] += 1
        else:
            buckets["26-40"] += 1

    # 材料覆盖：chosen 主材类别 + 每局 required 覆盖
    primary_cats: dict[str, int] = {}
    for rec in records:
        r = rec["result"]
        if r["white"]:
            primary_cats["white"] = primary_cats.get("white", 0) + 1
        elif r["fallback"]:
            primary_cats["fallback"] = primary_cats.get("fallback", 0) + 1
        else:
            pcat = r["candidates"][0]["materials"][0]["category"] if r["candidates"][0]["materials"] else "?"
            primary_cats[pcat] = primary_cats.get(pcat, 0) + 1

    cand_kinds = {k: 0 for k in AMBIGUITY_KINDS}
    chosen_kinds = {k: 0 for k in AMBIGUITY_KINDS}
    for c in cands:
        cand_kinds[c["ambiguity_kind"]] = cand_kinds.get(c["ambiguity_kind"], 0) + 1
    for c in chosen:
        chosen_kinds[c["ambiguity_kind"]] = chosen_kinds.get(c["ambiguity_kind"], 0) + 1

    fallback_reasons: dict[str, int] = {}
    for rec in fallback_recs:
        reason = rec["result"]["fallback_reason"] or "unknown"
        fallback_reasons[reason] = fallback_reasons.get(reason, 0) + 1

    chosen_texts = [c["text"] for c in chosen]
    cand_texts = [c["text"] for c in cands]
    chosen_unique = len(set(chosen_texts))
    cand_unique = len(set(cand_texts))

    age0_recs = [rec for rec in normal_recs if rec["result"]["stele_age"] == 0]
    state_all = state_dist(normal_recs)
    state_age0 = state_dist(age0_recs)

    white_cases = len(white_recs)
    fallback_cases = len(fallback_recs)
    fb_need = 10 if n >= 200 else (1 if n >= 8 else 0)
    white_need = 1 if n >= 25 else 0
    all_ok = (
        lint_ok and chosen_ok and violations == 0 and coverage_ok and distinct_ok
        and ambiguity_ok and deterministic and white_cases >= white_need
        and fallback_cases >= fb_need
    )

    # 抽样：优先手工边界局 + 随机局，便于文档人工抽样表引用
    def sample_texts(keys: list[str], limit: int = 8) -> list[str]:
        out: list[str] = []
        for rec in records:
            if rec["tag"] in keys or (keys == ["*"]):
                t = rec["result"]["chosen"]["text"]
                if t not in out:
                    out.append(t)
                if len(out) >= limit:
                    break
        return out

    samples = {
        "crafted": sample_texts([k for k in ("crafted:" + v for v in _CRAFTED_KINDS.values())], 8),
        "white": sample_texts(["white"], 3),
        "fallback": sample_texts(["fallback"], 2),
        "random": sample_texts(["random"], 5),
    }

    summary: dict[str, Any] = {
        "sim": {
            "runs": n, "seed": seed, "candidates": len(cands),
            "candidates_lint_ok": sum(1 for c in cands if c["lint"]["ok"]),
            "violations": violations, "warnings": warnings,
        },
        "invariants": {
            "candidates_lint_ok": lint_ok and chosen_ok,
            "chosen_covers_required": coverage_ok,
            "candidates_distinct": distinct_ok,
            "ambiguity_kinds_ge2": ambiguity_ok,
            "deterministic": deterministic,
            "white_cases": white_cases,
            "fallback_cases": fallback_cases,
            "all_ok": all_ok,
        },
        "chosen_chars": {
            "min": min(lens), "max": max(lens), "mean": round(sum(lens) / len(lens), 2),
            "buckets": buckets,
        },
        "subject_states": {**state_all, "share": frac_dist(state_all), "scope": "non-white non-fallback"},
        "subject_states_age0": {**state_age0, "share": frac_dist(state_age0)},
        "primary_categories": dict(sorted(primary_cats.items(), key=lambda kv: (-kv[1], kv[0]))),
        "ambiguity_kinds": {"candidates": cand_kinds, "chosen": chosen_kinds},
        "white": white_cases,
        "fallback": fallback_cases,
        "fallback_reasons": fallback_reasons,
        "uniqueness": {
            "chosen_unique": chosen_unique, "chosen_dup_rate": round(1 - chosen_unique / max(n, 1), 3),
            "candidate_unique": cand_unique, "candidate_dup_rate": round(1 - cand_unique / max(len(cands), 1), 3),
        },
        "samples": samples,
    }
    return summary


def simulate(n: int = 200, seed: int = 20261229, out_path: Path | str | None = None) -> tuple[dict[str, Any], bool]:
    """跑仿真 + 复跑确定性校验；返回 (summary, all_ok)。out_path 非空则写 summary JSON。"""
    rec_a, _ = run_simulation(n, seed)
    rec_b, _ = run_simulation(n, seed)
    det = _digest_records(rec_a) == _digest_records(rec_b)
    summary = summarize_simulation(rec_a, seed, det)
    if out_path:
        p = Path(out_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(dumps_summary(summary), encoding="utf-8")
    return summary, bool(summary["invariants"]["all_ok"])


def dumps_summary(summary: dict[str, Any]) -> str:
    """summary 一行一顶层键的紧凑 JSON（保证 ≤40 行）。"""
    lines = ["{"]
    items = list(summary.items())
    for i, (k, v) in enumerate(items):
        comma = "," if i < len(items) - 1 else ""
        lines.append(f"  {json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)}{comma}")
    lines.append("}")
    return "\n".join(lines) + "\n"


def _human_sim_summary(summary: dict[str, Any]) -> list[str]:
    sim = summary["sim"]
    inv = summary["invariants"]
    chars = summary["chosen_chars"]
    st = summary["subject_states"]
    st0 = summary["subject_states_age0"]
    uni = summary["uniqueness"]
    lines = [
        f"stele simulate: {sim['runs']} runs, seed={sim['seed']}",
        f"candidates: {sim['candidates']} total / lint ok {sim['candidates_lint_ok']} / violations {sim['violations']} / warnings {sim['warnings']}",
        "invariants: " + " ".join([
            f"lint={'OK' if inv['candidates_lint_ok'] else 'FAIL'}",
            f"coverage={'OK' if inv['chosen_covers_required'] else 'FAIL'}",
            f"distinct={'OK' if inv['candidates_distinct'] else 'FAIL'}",
            f"ambiguity>=2={'OK' if inv['ambiguity_kinds_ge2'] else 'FAIL'}",
            f"deterministic={'OK' if inv['deterministic'] else 'FAIL'}",
            f"white={inv['white_cases']}",
            f"fallback={inv['fallback_cases']}",
        ]),
        f"chosen chars: min {chars['min']} / max {chars['max']} / mean {chars['mean']} / buckets {json.dumps(chars['buckets'], ensure_ascii=False)}",
        f"subject states (non-white non-fallback): 有主语 {st['有主语']} ({st['share']['有主语']:.0%}) / 无主语 {st['无主语']} ({st['share']['无主语']:.0%}) / 矛盾 {st['矛盾主语']} / 他者 {st['他者主语']} ; age0: 有主语 {st0['有主语']} ({st0['share']['有主语']:.0%})",
        "primary materials: " + ", ".join(f"{k}:{v}" for k, v in list(summary["primary_categories"].items())[:10]),
        f"white {summary['white']} / fallback {summary['fallback']} {json.dumps(summary['fallback_reasons'], ensure_ascii=False)}",
        f"uniqueness: chosen {uni['chosen_unique']}/{sim['runs']} (dup {uni['chosen_dup_rate']:.0%}); candidates {uni['candidate_unique']}/{sim['candidates']} (dup {uni['candidate_dup_rate']:.0%})",
    ]
    return lines


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #

def _print_result_human(res: dict[str, Any]) -> None:
    head = f"run={res['run_id']} seed={res['seed']} age={res['stele_age']} state={res['subject_state']}"
    flags = []
    if res["white"]:
        flags.append("WHITE")
    if res["fallback"]:
        flags.append(f"FALLBACK({res['fallback_reason']})")
    print(head + (" [" + ",".join(flags) + "]" if flags else ""))
    print("required: " + ", ".join(res["required"]))
    for j, c in enumerate(res["candidates"]):
        mark = "*" if j == res["chosen_index"] else " "
        if c["lint"]["ok"]:
            lint_s = f"lint=OK({c['chars']}字)"
        else:
            lint_s = "lint=FAIL " + "; ".join(v["rule"] for v in c["lint"]["violations"])
        print(f" {mark} {c['candidate_id']} [{c['ambiguity_kind']}] {c['text']}  {lint_s}  cov={','.join(c['coverage'])}")
        print(f"     A: {c['readings'][0]}")
        print(f"     B: {c['readings'][1]}")
    ch = res["chosen"]
    print(f"chosen: {ch['text']} ({ch['chars']} 字, {ch['ambiguity_kind']})")
    print(f"lint: candidates_violations={res['lint']['candidate_violations']} warnings={res['lint']['candidate_warnings']} ok={res['lint']['ok']}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="悬赏深渊 V4 · B1 战记碑生成器（规则版）")
    ap.add_argument("--log", help="run_log JSON 路径")
    ap.add_argument("--json", action="store_true", help="输出机器可读 JSON")
    ap.add_argument("--seed", type=int, default=None, help="覆盖 run_log.seed（确定性）")
    ap.add_argument("--simulate", type=int, metavar="N", help="合成 N 局并统计（验收用 200）")
    ap.add_argument("--out", default=None, help="simulate 的 summary JSON 输出路径（默认 tests/evidence/stele-sim-summary.json）")
    args = ap.parse_args(argv)

    if args.simulate is not None:
        if args.simulate < 1:
            print("--simulate 需要 >= 1", file=sys.stderr)
            return 2
        out = Path(args.out) if args.out else EVIDENCE_PATH
        seed = args.seed if args.seed is not None else 20261229
        summary, ok = simulate(args.simulate, seed, out)
        if args.json:
            print(json.dumps(summary, ensure_ascii=False, indent=2))
        else:
            for line in _human_sim_summary(summary):
                print(line)
            print(f"summary written: {out}")
            print("RESULT:", "PASS" if ok else "FAIL")
        return 0 if ok else 1

    if not args.log:
        ap.error("需要 --log <run_log.json> 或 --simulate <N>")
    try:
        raw = json.loads(Path(args.log).read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        print(f"找不到 run_log 文件: {args.log}", file=sys.stderr)
        return 2
    except json.JSONDecodeError as exc:
        print(f"run_log 不是合法 JSON: {exc}", file=sys.stderr)
        return 2
    try:
        res = generate(raw, seed=args.seed)
    except RunLogError as exc:
        print(f"RunLogError: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        _print_result_human(res)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
