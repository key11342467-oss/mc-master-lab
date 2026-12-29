#!/usr/bin/env python3
"""Generate the Bounty Abyss data pack from game.json.

Target: Minecraft Java 1.20.1, data pack format 15.
No /random, no scoreboard random, no macros, no /return run, no /damage score args.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))
import gen_world  # noqa: E402
import stele_ingame  # noqa: E402
import echo_ingame  # noqa: E402
import verb_ingame  # noqa: E402
import confirm_ingame  # noqa: E402
import flip_ingame  # noqa: E402
import presence_ingame  # noqa: E402
import word_altar_ingame  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
NS = "abyss"

RARITY = {
    "common": {"idx": 1, "label": "普通", "color": "white"},
    "rare": {"idx": 2, "label": "稀有", "color": "aqua"},
    "epic": {"idx": 3, "label": "史诗", "color": "light_purple"},
}
RARITY_BY_IDX = {v["idx"]: k for k, v in RARITY.items()}

EFFECT_IDS = {
    "speed": 1, "slowness": 2, "haste": 3, "mining_fatigue": 4, "strength": 5,
    "instant_health": 6, "instant_damage": 7, "jump_boost": 8, "nausea": 9,
    "regeneration": 10, "resistance": 11, "fire_resistance": 12, "water_breathing": 13,
    "invisibility": 14, "blindness": 15, "night_vision": 16, "hunger": 17, "weakness": 18,
    "poison": 19, "wither": 20, "health_boost": 21, "absorption": 22, "saturation": 23,
    "glowing": 24, "levitation": 25, "luck": 26, "unluck": 27, "slow_falling": 28,
    "conduit_power": 29, "dolphins_grace": 30, "bad_omen": 31, "hero_of_the_village": 32,
    "darkness": 33,
}
# Our run buffs: cleared at run start and run end (never restore arbitrary player effects).
RUN_EFFECTS = ["strength", "resistance", "speed", "health_boost", "absorption",
               "fire_resistance", "slowness", "weakness", "regeneration"]

TAG_INFO = {
    "fury": {"label": "狂怒", "color": "red"},
    "shock": {"label": "余震", "color": "aqua"},
    "guard": {"label": "壁垒", "color": "gold"},
    "hunt": {"label": "猎手", "color": "green"},
}

TRIGGERS = ["ab_start", "ab_help", "ab_abandon", "ab_pick1", "ab_pick2", "ab_pick3", "ab_buy",
            "ab_reroll", "ab_deck", "ab_shop1", "ab_shop2", "ab_shop3", "ab_leave", "ab_read", "ab_verb",
            "ab_word", "ab_soothe", "ab_altar"]

STATE_OBJECTIVES = [
    "ab_phase", "ab_act", "ab_stage", "ab_newact", "ab_dmode", "ab_class",
    "ab_offer1", "ab_offer2", "ab_offer3", "ab_bossid", "ab_bphase", "ab_bmax",
    # C3 Boss 三阶段：ab_beat = 共享战斗节拍（0..599，战斗 tick +1，600 归零）；
    # ab_p3add = P3 增援累计计数（上限见 bosses[*].p3.add_cap，boss/spawn 归零）
    "ab_beat", "ab_p3add",
    "ab_maxhp", "ab_time", "ab_tick", "ab_cooldown", "ab_blood", "ab_kills",
    "ab_alive_prev", "ab_enemies", "ab_run_marks", "ab_gold_total", "ab_phx",
    "ab_heal_used", "ab_tag_fury", "ab_tag_shock", "ab_tag_guard", "ab_tag_hunt",
    "ab_syn1", "ab_syn2", "ab_syn3", "ab_syn4",
    "ab_node", "ab_event",
    *[f"ab_relic{i}" for i in range(1, 21)],
    "ab_bought1", "ab_bought2", "ab_bought3", "ab_room", "ab_next", "ab_bgm", "ab_guide",
    # B8 裂缝回廊：未选的两条岔路（ab_rift1/2）、当前选择、正在打的裂缝战斗、裂缝奇遇/商店标记、菜单闸门
    "ab_rift1", "ab_rift2", "ab_rift_sel", "ab_rift_fight", "ab_rift_on", "ab_rift_gate",
    # C3-1：事件链下一段（ab_evnext，PR-0 冻结名）、守约每幕一次标记（ab_lv15_act，PR-0 冻结名）、遗物 9..20 旗标
    "ab_evnext", "ab_lv15_act",
    "ab_relic9", "ab_relic10", "ab_relic11", "ab_relic12", "ab_relic13", "ab_relic14",
    "ab_relic15", "ab_relic16", "ab_relic17", "ab_relic18", "ab_relic19", "ab_relic20",
]
# B2 碑林：运行态追踪（随 run/reset_scores 清零）+ 档案分数（objective ab_stele，跨局保留）
STELE_STATE_OBJECTIVES = [
    "ab_paint_wait", "ab_quiet", "ab_orphan", "ab_relic_cnt", "ab_last_relic", "ab_bought",
    "ab_visit_fight", "ab_visit_elite", "ab_visit_rest",
    "ab_avoid_ev", "ab_choose_ev", "ab_choose_opt", "ab_choose_br",
]
STELE_ARCHIVE_OBJECTIVES = ["ab_stele", "ab_head", "ab_last_stele"]
# B3 三回响：ab_hit_fork = 本局是否到过岔路（随 reset_scores 清零）；
# ab_echo = 档案 objective（上一碑 pid、岔路痕数、灯的计时/航点/周期）。
ECHO_STATE_OBJECTIVES = ["ab_hit_fork"]
ECHO_ARCHIVE_OBJECTIVES = ["ab_echo"]
# B9 存在型精英：当前存在所属幕 / 姿态 / 距离下一拍 / 已处理到第几幕；
# 随 run/reset_scores 清零，load 用 add 0 零初始化。
PRESENCE_STATE_OBJECTIVES = ["ab_presence", "ab_pres_pose", "ab_pres_beat", "ab_pres_done"]
# B4 动词层：ab_vflag = 档案 objective（45 个触层旗标、9 个计数、4 个运行时计数器）；
# 运行时由 run/start 的 verb/reset 清零；load 用 add 0 零初始化。
VERB_ARCHIVE_OBJECTIVES = ["ab_vflag"]
# B5 确认协议：ab_confirm = 档案 objective（9 个房词、9 个翻面旗、本局翻面数）；load 用 add 0 零初始化。
CONFIRM_ARCHIVE_OBJECTIVES = ["ab_confirm"]
# B10 投词祭坛：ab_waltar = 档案 objective（玩家持字、12 块碑名的磨损位、桥/水/路是否已长出）；
# 随 /reload 保留、不随 run/reset_scores 清零；load 用 add 0 零初始化假玩家分数。
WORD_ALTAR_ARCHIVE_OBJECTIVES = ["ab_waltar"]
STATE_OBJECTIVES = (STATE_OBJECTIVES + STELE_STATE_OBJECTIVES + ECHO_STATE_OBJECTIVES
                    + PRESENCE_STATE_OBJECTIVES)
# C4 W4：侧栏 HUD 14 行 + C4 公共注册（§6.1 / §6.3；PR-0 冻结名）。
# 7 个 run 状态：入 STATE_OBJECTIVES，load add 0、run/reset_scores 清零。
C4_RUN_OBJECTIVES = [
    "ab_daily_on", "ab_daily_win", "ab_daily_c", "ab_daily_p", "ab_daily_n",
    "ab_free_reroll", "ab_revive_used",
]
# 13 个 @s 持久字段（6 图鉴〔含 ab_codex_z〕+ 已读碑 + 解锁掩码 + 5 每日）：
# 不进 STATE_OBJECTIVES；objective_specs 注册 dummy，player/tick 缺省补 0；
# run/reset_scores / run/cleanup / finish/* 不触碰。
C4_PERSISTENT_OBJECTIVES = [
    "ab_codex_count", "ab_codex_e", "ab_codex_z", "ab_codex_b", "ab_codex_r", "ab_codex_v",
    "ab_stele_read", "ab_unlock_mask",
    "ab_daily_best", "ab_daily_bestd", "ab_daily_today", "ab_daily_day", "ab_daily_clear",
]
# 2 个 #daily 全局 objective（dummy；load 只 add 0，#daily ab_day 不写默认日期，由 daily/ensure 回退）。
C4_DAILY_GLOBAL_OBJECTIVES = ["ab_day", "ab_daily_pending"]
# C3-1 同轮并行未合入：#run ab_contract 是 C3 的 run 状态（PR-0 §4.2），HUD 契约行要读；
# 本块先按冻结名注册并随 reset_scores 清零（C3-1 合入后归 C3，勿重复添加）。
C3_INTERFACE_RUN_OBJECTIVES = ["ab_contract"]
# C3-2：复苏每幕一次防重（run 状态）；荆棘每实体血量比较（实体分数 objective）
C3_2_RUN_OBJECTIVES = ["ab_contract_act"]
C3_2_ENTITY_OBJECTIVES = ["ab_ehp", "ab_ehp_prev"]
STATE_OBJECTIVES = (STATE_OBJECTIVES + C4_RUN_OBJECTIVES + C3_INTERFACE_RUN_OBJECTIVES
                    + C3_2_RUN_OBJECTIVES)
# C4 W2：C3 契约三选一候选槽（PR-0 §2.2 冻结名 ab_ct_offer1..3，@s 持久、非 STATE）。
# C3-1 数据层未注册（objective 计数缺 3）；W2 的 contract/show|pick 读写它们，先按冻结名注册 dummy。
C3_INTERFACE_PERSISTENT_OBJECTIVES = ["ab_ct_offer1", "ab_ct_offer2", "ab_ct_offer3"]
# C4 触发层：4 个 trigger（18→22；C3 的 ab_skill 由 C3-3 再加到 23）。
# 只注册 / 清零 / enable；dispatch 分支由 W1/W2/W3 各自在 player/triggers 补。
C4_TRIGGERS = ["ab_codex", "ab_unlock", "ab_daily", "ab_contract_pick"]
TRIGGERS = TRIGGERS + C4_TRIGGERS
# C3-3 游侠（B 线）：ab_skill trigger（1=回风，2..4 预留；22→23）；ab_class 是持久分数，不是 trigger。
RANGER_TRIGGERS = ["ab_skill"]
TRIGGERS = TRIGGERS + RANGER_TRIGGERS
# C3-3 run 状态（PR-0 §2.2 冻结名）：入 STATE_OBJECTIVES，load add 0、run/reset_scores 清零。
# ab_arrows = 按需 clear @s minecraft:arrow 0 重算的实时箭矢数；ab_cd2/3/4 = 追猎/穿云/回风冷却槽；
# ab_lz = 连珠计数 0..3；ab_ev_arrows = 本局事件累计发箭；ab_shot_lock = 弓/弩 used 去抖锁；
# ab_sdmg = 本次箭技基础伤害合计（卡/遗物/协同/逆鳞/连珠）。
RANGER_STATE_OBJECTIVES = [
    "ab_arrows", "ab_cd2", "ab_cd3", "ab_cd4", "ab_lz",
    "ab_ev_arrows", "ab_shot_lock", "ab_sdmg",
]
# 实体分数 objective（非 run 状态、非玩家持久）：ab_mark = 猎印剩余秒（另同名实体 tag）。
RANGER_ENTITY_OBJECTIVES = ["ab_mark"]
STATE_OBJECTIVES = STATE_OBJECTIVES + RANGER_STATE_OBJECTIVES
# 技能冷却槽 → run objective 映射（ab_cd = 第一槽/ab_cooldown；ab_cd2/3/4 追猎/穿云/回风）
RANGER_CD_OBJECTIVE = {
    "ab_cd": "ab_cooldown", "ab_cd2": "ab_cd2", "ab_cd3": "ab_cd3", "ab_cd4": "ab_cd4",
}
# C4 W2：解锁树冻结表（PR-0 §3；game.json unlock.nodes 为数据真值，此处只做校验/位值）。
UNLOCK_FROZEN_NAMES = {
    1: "启程", 2: "拾荒手", 3: "第二枚箭袋", 4: "旧牌匣",
    5: "古碑拓片", 6: "复燃之羽", 7: "日晷", 8: "回声室",
}
UNLOCK_FROZEN_COSTS = {1: 0, 2: 15, 3: 30, 4: 50, 5: 70, 6: 90, 7: 110, 8: 135}
UNLOCK_EFFECTS = (
    "start_gold+4", "stage_gold+2", "class_ranger", "free_reroll",
    "start_card+codex_bonus", "revive_25", "daily_win_plus3+contracts_6_10", "bgm_hidden",
)
UNLOCK_GATE_STATS = {"ab_stele_read": (0, 12), "ab_codex_count": (0, 60)}
UNLOCK_GATE_LABELS = {"ab_stele_read": "碑词", "ab_codex_count": "图鉴"}
UNLOCK_PENDING_C5 = {8}  # N8 回声室：购买/掩码/tag/页面正常；C5 音频效果待 C5
# 营地交互物（旧 camp 冻结坐标，PR-0 §7；禁止改用 C2 新营地 (2432,251,2432)）
UNLOCK_INTERACTION_TAG = "ab_unlock_int"
UNLOCK_ADVANCEMENT = "abyss:unlock_open"
UNLOCK_POS = (1869.0, 252.0, 2103.0)  # 觉醒祭坛：旧 camp 南墙
CONTRACT_INTERACTION_TAG = "ab_contract_int"
CONTRACT_ADVANCEMENT = "abyss:contract_open"
CONTRACT_POS = (1869.0, 252.0, 2097.0)  # 契约祭坛：旧 camp 中轴（避开 12 碑环 x1861/1878 z2089..2098 与选职石台）
CONTRACT_OFFER_FALLBACK_DAY = 20261229  # 与 W3 daily 回退日一致；#daily ab_day 未注入时使用
# C4 HUD：遗物槽扩到 20（#run ab_relic1..20；C3-1 的遗物 9..20 合入前 9..20 恒 0）。
HUD_RELIC_SLOTS = 20
# C3 契约 1..10 冻结 2 字名（PR-0 §4.1）；C3-1 的 contracts[*].name 存在时优先用数据，空则回退 契约{c}。
CONTRACT_NAMES = {
    1: "薄暮", 2: "丰饶", 3: "贫困", 4: "猎杀", 5: "复苏",
    6: "重赏", 7: "轻装", 8: "增援", 9: "偷闲", 10: "贪利",
}
# C4 每日 4 利 / 4 弊冻结 2 字名（§4.3）；W3 的 daily.boons/burdens 存在时优先用数据。
DAILY_BOON_NAMES = {1: "金穗", 2: "丰碑", 3: "轻盈", 4: "先手"}
DAILY_BURDEN_NAMES = {1: "枯水", 2: "荒芜", 3: "孤勇", 4: "迟滞"}
# C3-3 营地选职石台（旧 camp 原点 1856,251,2080；避开四件套 z=2103 与 12 碑环 x1865..1878/z≈2098）。
# interaction 实体 tag + 进度 id + 奖励函数；坐标/ tag 写进报告供 C4 W2 避让。
C3_CLASS_SELECT = {
    "blade": {
        "tag": "ab_class_blade_int",
        "pos": (1860.5, 252.0, 2097.5),
        "advancement": "class_select_blade",
        "function": "class/select_blade",
    },
    "ranger": {
        "tag": "ab_class_ranger_int",
        "pos": (1863.5, 252.0, 2094.5),
        "advancement": "class_select_ranger",
        "function": "class/select_ranger",
    },
}
PLAYER_DUMMIES = ["ab_marks", "ab_class", "ab_gold", "ab_vita", "ab_death_seen"]
PLAYER_CRITERIA = {
    "ab_deaths": "deathCount",
    "ab_use": "minecraft.used:minecraft.fishing_rod",
    # C3-3 游侠：弓/弩射击计次（配合 ranger/tick 的 #shot_prev/#bolt_prev 差值检测 + ab_shot_lock 去抖）
    "ab_shot": "minecraft.used:minecraft.bow",
    "ab_bolt": "minecraft.used:minecraft.crossbow",
}
TEMP_OBJECTIVES = ["ab_tmp"]

# Player inventory slot ids (probe-verified in 1.20.1: offhand is -106; armor 100..103).
SLOT_IDS = {
    "armor.feet": 100, "armor.legs": 101, "armor.chest": 102, "armor.head": 103,
    "weapon.offhand": -106,
    **{f"hotbar.{i}": i for i in range(9)},
    **{f"inventory.{i}": 9 + i for i in range(27)},
}
DEFAULT_KIT_NAMES = {
    "minecraft:iron_helmet": "悬赏头盔", "minecraft:iron_chestplate": "悬赏胸甲",
    "minecraft:iron_leggings": "悬赏护腿", "minecraft:iron_boots": "悬赏战靴",
    "minecraft:shield": "悬赏盾牌", "minecraft:golden_apple": "深渊金苹果",
    "minecraft:cooked_beef": "深渊口粮", "minecraft:arrow": "悬赏箭矢",
    "minecraft:iron_sword": "悬赏之刃", "minecraft:bow": "备用长弓",
    "minecraft:fishing_rod": "余震符文", "minecraft:iron_axe": "悬赏战斧",
    "minecraft:diamond_sword": "悬赏之刃",
}
DEFAULT_KIT_COLORS = {
    "minecraft:iron_helmet": "gray", "minecraft:iron_chestplate": "gray",
    "minecraft:iron_leggings": "gray", "minecraft:iron_boots": "gray",
    "minecraft:shield": "gray", "minecraft:golden_apple": "gold",
    "minecraft:cooked_beef": "gold", "minecraft:arrow": "gray",
    "minecraft:iron_sword": "gold", "minecraft:bow": "gray",
    "minecraft:fishing_rod": "aqua", "minecraft:iron_axe": "gold",
    "minecraft:diamond_sword": "aqua",
}
MOB_IDS = {
    "zombie", "husk", "drowned", "skeleton", "stray", "spider", "cave_spider", "creeper",
    "blaze", "magma_cube", "wither_skeleton", "vindicator", "pillager", "ravager", "witch",
    "phantom", "piglin_brute", "piglin", "hoglin", "zoglin", "enderman", "silverfish", "vex",
}
WORLD_COLORS = {"red", "blue", "green", "yellow", "purple", "pink", "white", "gold"}

# M1-3 presentation: resource pack icons (font bounty_abyss:icons), custom sounds, BGM loop.
ICON_FONT = "bounty_abyss:icons"
ICONS = {
    "fury": "\ue000", "shock": "\ue001", "guard": "\ue002", "hunt": "\ue003",
    "gold": "\ue004", "marks": "\ue005", "hp": "\ue006", "relic": "\ue007",
    "event": "\ue008", "shop": "\ue009",
}
SND = {
    "card": "bounty_abyss:sfx_card_pick", "coin": "bounty_abyss:sfx_coin",
    "relic": "bounty_abyss:sfx_relic", "event": "bounty_abyss:sfx_event",
    "hit": "bounty_abyss:sfx_hit", "bgm_act1": "bounty_abyss:bgm_act1",
}
BGM_ACT1_TICKS = 860  # bgm_act1.ogg = 43.636 s = 872.7 ticks; retrigger 12 ticks early


class ConfigError(Exception):
    pass


# --------------------------------------------------------------------------- helpers

def J(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def snbt_string(value: str) -> str:
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


def text(value: str, color: str | None = None, bold: bool = False, italic: bool | None = None) -> dict:
    out: dict = {"text": value}
    if color:
        out["color"] = color
    if bold:
        out["bold"] = True
    if italic is not None:
        out["italic"] = italic
    return out


def sc(name: str, objective: str) -> dict:
    return {"score": {"name": name, "objective": objective}}


def ic(name: str) -> dict:
    return {"text": ICONS[name], "font": ICON_FONT}


def flatten_parts(parts) -> list:
    out = []
    for part in parts:
        if isinstance(part, str):
            out.append(text(part))
        elif isinstance(part, (list, tuple)):
            out.extend(flatten_parts(part))
        else:
            out.append(part)
    return out


def tellraw(name: str, *parts) -> str:
    return f"tellraw {name} {J(flatten_parts(parts))}"


def tellraw_json(*parts) -> str:
    return J(flatten_parts(parts))


def title(target: str, where: str, *parts) -> str:
    return f"title {target} {where} {J(flatten_parts(parts))}"


def click(label: str, color: str, command: str, hover: str, bold: bool = True) -> dict:
    return {
        "text": label, "color": color, "bold": bold,
        "clickEvent": {"action": "run_command", "value": command},
        "hoverEvent": {"action": "show_text", "contents": hover},
    }


def crowd(number: float) -> str:
    """Stable coordinate/attribute formatting."""
    s = f"{float(number):.6f}".rstrip("0").rstrip(".")
    return s if "." in s else s + ".0"


def fmt_ticks(minutes_seconds: int) -> str:
    return f"{minutes_seconds}"


def hud_contract_names(game: dict) -> dict[int, str]:
    """C4 HUD 契约 2 字名：C3 contracts[*].name 优先 → 冻结表 → 契约{c}。"""
    data: dict[int, str] = {}
    for c in game.get("contracts") or []:
        if isinstance(c, dict) and isinstance(c.get("name"), str) and c["name"].strip():
            data[c.get("id")] = c["name"].strip()
    out: dict[int, str] = {}
    for cid in range(1, 11):
        name = data.get(cid) or CONTRACT_NAMES.get(cid, "")
        name = name.strip() if isinstance(name, str) else ""
        out[cid] = name or f"契约{cid}"
    return out


def hud_daily_names(game: dict) -> tuple[dict[int, str], dict[int, str]]:
    """C4 HUD 每日 2 字名：daily.boons/burdens 优先 → 冻结表 → 利{c}/弊{c}。"""
    daily = game.get("daily") if isinstance(game.get("daily"), dict) else {}

    def pick(key: str, frozen: dict[int, str], prefix: str) -> dict[int, str]:
        data: dict[int, str] = {}
        for row in daily.get(key) or []:
            if isinstance(row, dict) and isinstance(row.get("name"), str) and row["name"].strip():
                data[row.get("id")] = row["name"].strip()
        out: dict[int, str] = {}
        for idx in range(1, 5):
            name = data.get(idx) or frozen.get(idx, "")
            name = name.strip() if isinstance(name, str) else ""
            out[idx] = name or f"{prefix}{idx}"
        return out

    return pick("boons", DAILY_BOON_NAMES, "利"), pick("burdens", DAILY_BURDEN_NAMES, "弊")


def class_select_advancement(tag: str, function: str) -> dict:
    """右键选职 interaction 的进度（单 criterion，仿 word_altar.advancement_body）。"""
    return {
        "criteria": {
            "c": {
                "trigger": "minecraft:player_interacted_with_entity",
                "conditions": {
                    "entity": {
                        "type": "minecraft:interaction",
                        "nbt": f'{{Tags:["{tag}"]}}',
                    },
                },
            }
        },
        "rewards": {"function": function},
    }


class Pack:
    def __init__(self) -> None:
        self.functions: dict[str, list[str]] = {}
        self.predicates: dict[str, dict] = {}
        self.tags: dict[str, list[str]] = {"load": [], "tick": []}
        self.meta: dict = {}
        self.data: dict[str, dict] = {}

    def fn(self, name: str, *lines: str) -> None:
        self.functions.setdefault(name, [])
        for line in lines:
            self.functions[name].append(line)

    def pred(self, name: str, chance: float) -> None:
        if not (0.0 < chance < 1.0):
            raise ConfigError(f"predicate {name}: chance must be in (0,1), got {chance}")
        self.predicates[name] = {"condition": "minecraft:random_chance", "chance": round(float(chance), 10)}

    def data_file(self, rel: str, body: dict) -> None:
        """额外的 data/<NS>/ 文件（如 advancements/...）；rel 相对 data/<NS>/。"""
        self.data[rel] = body

    def files(self) -> dict[str, str]:
        out: dict[str, str] = {}
        out["pack.mcmeta"] = J({"pack": {"pack_format": self.meta["pack_format"], "description": self.meta["description"]}})
        for name, lines in self.functions.items():
            out[f"data/{NS}/functions/{name}.mcfunction"] = "\n".join(lines) + "\n"
        for name, body in self.predicates.items():
            out[f"data/{NS}/predicates/{name}.json"] = J(body)
        for rel, body in self.data.items():
            out[f"data/{NS}/{rel}"] = J(body)
        for tag, values in self.tags.items():
            out[f"data/minecraft/tags/functions/{tag}.json"] = J({"values": values})
        return out


# --------------------------------------------------------------------------- config validation

def _require(cond: bool, message: str) -> None:
    if not cond:
        raise ConfigError(message)


def card_tags(card: dict) -> list[str]:
    return list(card.get("tags") or [])


def stage_variants(stage: dict) -> list[dict]:
    """Return the list of spawn variants for a stage (legacy stages have one)."""
    if stage.get("variants"):
        return stage["variants"]
    return [{"name": stage.get("name", ""), "chance": 1.0, "spawns": stage.get("spawns", [])}]


def boss_thresholds(boss: dict) -> tuple[int, int]:
    """(P2 threshold, P3 threshold) as floored HP values used by boss/check_{id}.

    round(..., 9) keeps decimal JSON thresholds exact before floor (180 * 0.35 is
    62.99999999999999 in binary floating point but must floor to 63).
    """
    return (int(math.floor(round(boss["hp"] * boss["enrage"]["threshold"], 9))),
            int(math.floor(round(boss["hp"] * boss["p3"]["threshold"], 9))))


def boss_phase_at(boss: dict, hp: float) -> int:
    """Effective boss phase for an HP value: 0=P1, 1=P2, 2=P3.

    Mirrors the generated two-step dispatch: a hit that crosses both thresholds
    fires P2 then P3 in the same boss/check_{id} evaluation, so the settled phase
    is 2. HP strictly between the two thresholds (e.g. 45%) settles in P2 only.
    """
    p2, p3 = boss_thresholds(boss)
    if hp <= p3:
        return 2
    if hp <= p2:
        return 1
    return 0


def objective_specs(game: dict) -> list[tuple[str, str]]:
    cards = game["cards"]
    specs: list[tuple[str, str]] = []
    seen: set[str] = set()

    def add(name: str, criteria: str) -> None:
        if name not in seen:
            seen.add(name)
            specs.append((name, criteria))

    for obj in (STATE_OBJECTIVES + PLAYER_DUMMIES + TEMP_OBJECTIVES
                + STELE_ARCHIVE_OBJECTIVES + ECHO_ARCHIVE_OBJECTIVES + VERB_ARCHIVE_OBJECTIVES
                + CONFIRM_ARCHIVE_OBJECTIVES + WORD_ALTAR_ARCHIVE_OBJECTIVES):
        add(obj, "dummy")
    # C4 W4：13 个玩家持久字段 + 2 个 #daily 全局 objective 注册为 dummy（不入 STATE_OBJECTIVES）
    for obj in C4_PERSISTENT_OBJECTIVES + C4_DAILY_GLOBAL_OBJECTIVES:
        add(obj, "dummy")
    # C3-3 游侠：实体分数 objective ab_mark（猎印剩余秒）
    for obj in RANGER_ENTITY_OBJECTIVES:
        add(obj, "dummy")
    # C3-2：荆棘每实体血量比较（dummy，不随 reset_scores 清零，按实体自然销毁）
    for obj in C3_2_ENTITY_OBJECTIVES:
        add(obj, "dummy")
    # C4 W2：C3 契约三选一候选槽（ab_ct_offer1..3，@s 持久、不入 STATE_OBJECTIVES）
    for obj in C3_INTERFACE_PERSISTENT_OBJECTIVES:
        add(obj, "dummy")
    for obj, criteria in PLAYER_CRITERIA.items():
        add(obj, criteria)
    for trig in TRIGGERS:
        add(trig, "trigger")
    for card in cards:
        add(f"ab_lv{card['id']}", "dummy")
    return specs


def validate_config(game: dict) -> None:
    for key in ("namespace", "version", "release", "release_name", "title", "description",
                "pack_format", "max_acts", "stages_per_act", "player", "arena", "world",
                "classes", "skills", "cards", "draft", "bestiary", "acts", "bosses",
                "relics", "routes", "events", "shop", "stele", "echo", "verb", "confirm", "flip",
                "presence", "word_altar", "codex"):
        _require(key in game, f"game.json missing key: {key}")
    # C4 W3：daily 块由 validate_v3 → validate_daily 单独校验（保持既有 required keys 源码行不变）
    _require(game["namespace"] == NS, "namespace must stay 'abyss'")
    _require(game["stages_per_act"] == 3, "V1 layout requires stages_per_act == 3")
    _require(game["max_acts"] == len(game["acts"]), "max_acts must equal number of acts")

    # objectives
    names = [name for name, _ in objective_specs(game)]
    _require(len(names) == len(set(names)), "duplicate objective names")
    for name in names:
        _require(re.fullmatch(r"[a-z0-9_]{1,16}", name) is not None, f"invalid objective name: {name!r}")
    for name in TRIGGERS:
        _require(len(name) <= 16, f"trigger objective too long: {name}")

    # cards
    ids = [c["id"] for c in game["cards"]]
    _require(len(ids) == len(set(ids)), "duplicate card ids")
    _require(all(isinstance(i, int) and i >= 1 for i in ids), "card ids must be positive ints")
    keys = [c["key"] for c in game["cards"]]
    _require(len(keys) == len(set(keys)), "duplicate card keys")
    for c in game["cards"]:
        for key in ("id", "key", "name", "rarity", "max_level", "desc"):
            _require(key in c, f"card {c.get('id')} missing {key}")
        _require(c["rarity"] in RARITY, f"card {c['id']} has bad rarity")
        _require(isinstance(c["max_level"], int) and c["max_level"] >= 1, f"card {c['id']} bad max_level")
        _require(re.fullmatch(r"[a-z0-9_]+", c["key"]) is not None, f"bad card key {c['key']}")
        _require(c.get("class", 0) in (0, 1, 2), f"card {c['id']} references unknown class")
        for tag in card_tags(c):
            _require(tag in TAG_INFO, f"card {c['id']} has bad tag {tag!r}")
        _require(len(card_tags(c)) == len(set(card_tags(c))), f"card {c['id']} has duplicate tags")

    # synergies (tag-pool passives)
    syns = game.get("synergies", [])
    _require(len(syns) <= 4, "at most 4 synergies fit the generated state objectives")
    _require(len({s["id"] for s in syns}) == len(syns), "duplicate synergy ids")
    allowed_syn_effects = {"strength", "max_hp", "skill_damage", "skill_radius", "skill_cooldown",
                           "wave_heal", "wave_gold", "wave_arrows"}
    for syn in syns:
        for key in ("id", "name", "tag", "threshold", "desc", "effects"):
            _require(key in syn, f"synergy {syn.get('id')} missing {key}")
        _require(syn["tag"] in TAG_INFO, f"synergy {syn['id']} bad tag")
        _require(isinstance(syn["threshold"], int) and syn["threshold"] >= 1, f"synergy {syn['id']} bad threshold")
        for k, v in syn["effects"].items():
            _require(k in allowed_syn_effects, f"synergy {syn['id']} bad effect {k}")
            _require(isinstance(v, (int, float)) and v >= 0, f"synergy {syn['id']} bad effect value {k}")

    # classes / skills / kits
    skill_by_id = {s["id"]: s for s in game["skills"]}
    _require(len(skill_by_id) == len(game["skills"]), "duplicate skill ids")
    class_ids = [c["id"] for c in game["classes"]]
    _require(len(class_ids) == len(set(class_ids)), "duplicate class ids")
    for cls in game["classes"]:
        for key in ("id", "key", "name", "unlock_marks", "skill", "kit"):
            _require(key in cls, f"class {cls.get('id')} missing {key}")
        _require(cls["skill"] in skill_by_id, f"class {cls['id']} has unknown skill")
        for entry in cls["kit"]:
            _require(entry["slot"] in SLOT_IDS, f"bad kit slot {entry.get('slot')}")
            _require(entry["item"].startswith("minecraft:"), f"bad kit item {entry.get('item')}")
            _require(int(entry.get("count", 1)) >= 1, "kit count must be >= 1")
    for s in game["skills"]:
        for key in ("id", "key", "name", "base_damage", "base_radius", "base_cooldown"):
            _require(key in s, f"skill {s.get('id')} missing {key}")
        _require(s["base_cooldown"] >= 20, "skill cooldown too small")
        for combo in s.get("enemy_effects", []):
            _require(combo["id"] in EFFECT_IDS, f"skill {s['id']} bad enemy effect")
        for map_key in ("card_damage", "card_radius", "card_cooldown"):
            bonus_map = s.get(map_key, {})
            _require(isinstance(bonus_map, dict), f"skill {s['id']} {map_key} must be an object")
            for cid in bonus_map:
                _require(str(cid).isdigit() and int(cid) in ids, f"skill {s['id']} {map_key} references unknown card {cid}")

    # draft weights
    draft = game["draft"]
    _require(draft["slots"] == 3, "V1 draft requires exactly 3 slots")
    _require(isinstance(draft["attempts"], int) and draft["attempts"] >= 1, "draft.attempts must be >= 1")
    pools = card_pools(game)
    weights = draft["weights"]
    _require("start" in weights and "normal" in weights and "boss" in weights, "draft weights must have start/normal/boss")
    for mode in ("start", "normal", "boss"):
        rows = weights[mode]
        if mode == "start" and "default" in rows:
            row_iter = [("default", rows["default"])]
        else:
            row_iter = [(str(act), rows.get(str(act))) for act in range(1, game["max_acts"] + 1)]
        for key, row in row_iter:
            _require(row is not None, f"draft weights missing {mode}/{key}")
            _require(len(row) == 3 and all(isinstance(x, (int, float)) and x >= 0 for x in row),
                     f"bad draft weights row {mode}/{key}")
            _require(abs(sum(row) - 1.0) < 1e-6, f"draft weights row {mode}/{key} must sum to 1")
            for idx, weight in enumerate(row, start=1):
                if weight > 0:
                    _require(len(pools[idx]) > 0, f"draft rarity {idx} has weight in {mode}/{key} but no cards")

    # acts / waves
    _require(len({a["id"] for a in game["acts"]}) == len(game["acts"]), "duplicate act ids")
    for act in game["acts"]:
        for key in ("id", "key", "name", "subtitle", "color", "boss_marks", "boss_gold", "stages"):
            _require(key in act, f"act {act.get('id')} missing {key}")
        _require(act["color"] in WORLD_COLORS, f"act {act['id']} bad color")
        _require(set(act["stages"].keys()) == {"1", "2"}, f"act {act['id']} must define stages 1 and 2")
        for stage_key, stage in act["stages"].items():
            for key in ("name", "gold", "marks"):
                _require(key in stage, f"act {act['id']} stage {stage_key} missing {key}")
            _require("spawns" in stage or stage.get("variants"), f"act {act['id']} stage {stage_key} has no spawns")
            if "spawns" in stage:
                for spawn in stage["spawns"]:
                    _require(spawn["enemy"] in game["bestiary"], f"unknown enemy {spawn.get('enemy')}")
                    _require(int(spawn.get("count", 1)) >= 1, "spawn count must be >= 1")
            if stage.get("variants"):
                _require(len(stage["variants"]) >= 1, "variants must not be empty")
                total_chance = sum(float(v.get("chance", 0)) for v in stage["variants"])
                _require(total_chance > 0, f"act {act['id']} stage {stage_key} variants need positive chance")
                for variant in stage["variants"]:
                    _require("spawns" in variant and "name" in variant, f"stage variant missing name/spawns")
                    _require(float(variant.get("chance", 0)) > 0, "variant chance must be > 0")
                    for spawn in variant["spawns"]:
                        _require(spawn["enemy"] in game["bestiary"], f"unknown enemy {spawn.get('enemy')}")
                        _require(int(spawn.get("count", 1)) >= 1, "spawn count must be >= 1")

    # bestiary
    affixes = game.get("affixes", {})
    for aid, affix in affixes.items():
        _require("name" in affix and "prefix" in affix, f"affix {aid} needs name + prefix")
        for num_key in ("hp_mult", "atk_add", "speed_mult", "armor_add", "kbr_add"):
            _require(isinstance(affix.get(num_key, 0), (int, float)), f"affix {aid} bad {num_key}")
        for eff in affix.get("effects", []):
            _require(eff["id"] in EFFECT_IDS, f"affix {aid} bad effect {eff.get('id')}")
    behaviors = game.get("behaviors", [])
    behavior_keys = [b.get("key") for b in behaviors]
    if behaviors:
        _require(len(behaviors) == 33, f"C3 behaviors count must be 33 (got {len(behaviors)})")
        _require(len(behavior_keys) == len(set(behavior_keys)),
                 "behavior keys must be unique")
        for bh in behaviors:
            for bkey in ("id", "key", "name", "tag", "beat", "desc"):
                _require(bkey in bh, f"behavior {bh.get('id')} missing {bkey}")
            _require(re.fullmatch(r"[a-z0-9_]+", bh["key"]) is not None,
                     f"bad behavior key {bh['key']!r}")
            _require(bh["tag"] == "beh_" + bh["key"],
                     f"behavior {bh['id']} tag must be beh_<key>")
            _require(isinstance(bh["beat"], int) and 0 <= bh["beat"] < 600,
                     f"behavior {bh['id']} beat out of range 0..599")
    for key, enemy in game["bestiary"].items():
        _require(enemy["mob"] in MOB_IDS, f"bestiary {key} unknown mob {enemy.get('mob')}")
        for bkey in enemy.get("behaviors", []):
            _require(bkey in behavior_keys, f"bestiary {key} references unknown behavior {bkey}")
        for field in ("name", "hp", "atk", "speed"):
            _require(field in enemy, f"bestiary {key} missing {field}")
        _require(enemy["hp"] > 0 and enemy["atk"] >= 0 and enemy["speed"] > 0, f"bestiary {key} bad stats")
        for eff in enemy.get("effects", []):
            _require(eff["id"] in EFFECT_IDS, f"bestiary {key} bad effect {eff.get('id')}")
        for aid in enemy.get("affixes", []):
            _require(aid in affixes, f"bestiary {key} references unknown affix {aid}")

    # bosses
    _require(len({b["id"] for b in game["bosses"]}) == len(game["bosses"]), "duplicate boss ids")
    acts_with_boss = set()
    for boss in game["bosses"]:
        for key in ("id", "key", "act", "mob", "name", "title", "hp", "atk", "speed", "effects",
                    "chance", "bar_color", "enrage", "p3"):
            _require(key in boss, f"boss {boss.get('id')} missing {key}")
        _require(boss["act"] in range(1, game["max_acts"] + 1), f"boss {boss['id']} bad act")
        _require(boss["mob"] in MOB_IDS, f"boss {boss['id']} unknown mob")
        _require(boss["bar_color"] in WORLD_COLORS, f"boss {boss['id']} bad bar color")
        _require(boss["chance"] > 0, f"boss {boss['id']} chance must be > 0")
        _require(0 < boss["enrage"]["threshold"] < 1, f"boss {boss['id']} bad enrage threshold")
        for eff in boss["effects"] + boss["enrage"].get("effects", []):
            _require(eff["id"] in EFFECT_IDS, f"boss {boss['id']} bad effect {eff.get('id')}")
        for add in boss["enrage"].get("adds", []):
            _require(add["enemy"] in game["bestiary"], f"boss {boss['id']} unknown add {add.get('enemy')}")
        p3 = boss["p3"]
        _require(0 < p3.get("threshold", 0) < boss["enrage"]["threshold"],
                 f"boss {boss['id']} bad p3 threshold")
        _require(isinstance(p3.get("title"), str) and p3["title"].strip() != "",
                 f"boss {boss['id']} p3 title required")
        _require(isinstance(p3.get("announce"), str) and p3["announce"].strip() != "",
                 f"boss {boss['id']} p3 announce required")
        for eff in p3.get("effects", []):
            _require(eff.get("id") in EFFECT_IDS, f"boss {boss['id']} bad p3 effect {eff.get('id')}")
            _require(int(eff.get("amp", 0)) >= 0, f"boss {boss['id']} bad p3 effect amp")
            _require(float(eff.get("duration", 4)) > 0, f"boss {boss['id']} bad p3 effect duration")
        for add in list(p3.get("adds", [])) + list(p3.get("initial_adds", [])):
            _require(add.get("enemy") in game["bestiary"],
                     f"boss {boss['id']} unknown p3 add {add.get('enemy')}")
            _require(isinstance(add.get("count", 1), int) and add.get("count", 1) >= 1,
                     f"boss {boss['id']} bad p3 add count")
        _require(isinstance(p3.get("add_interval", 200), int) and p3.get("add_interval", 200) > 0,
                 f"boss {boss['id']} bad p3 add_interval")
        _require(isinstance(p3.get("add_cap", 0), int) and p3.get("add_cap", 0) >= 1,
                 f"boss {boss['id']} bad p3 add_cap")
        for mech, fields in (("rock", ("interval", "warn", "radius", "damage")),
                             ("pillars", ("interval", "warn", "radius", "damage", "offset")),
                             ("steles", ("interval", "warn", "spacing", "radius", "damage", "offset"))):
            if mech in p3:
                _require(isinstance(p3[mech], dict), f"boss {boss['id']} bad p3 {mech}")
                for field in fields:
                    _require(isinstance(p3[mech].get(field), (int, float)) and p3[mech][field] > 0,
                             f"boss {boss['id']} bad p3 {mech}.{field}")
        _require(any(k in p3 for k in ("rock", "pillars", "steles")),
                 f"boss {boss['id']} p3 needs a periodic mechanic")
        acts_with_boss.add(boss["act"])
    _require(acts_with_boss == set(range(1, game["max_acts"] + 1)), "every act needs at least one boss")

    # arena geometry
    arena = game["arena"]
    _require(arena["wall_bottom"] == int(arena["center_y"]), "wall_bottom must equal center_y")
    _require(arena["ceiling_y"] > arena["wall_bottom"], "ceiling must be above wall bottom")
    _require(len(arena["spawn_points"]) >= 1, "need at least one spawn point")
    _require(arena["floor_radius"] >= 8, "arena floor too small")

    # player numbers
    player = game["player"]
    _require(player["base_hp"] == 20, "base_hp must stay 20 (Health Boost adds 4 per level)")
    _require(player["heal_amp"] >= 0 and player["victory_bonus_marks"] >= 0, "bad player numbers")
    _require(player.get("reroll_cost", 0) >= 0, "reroll_cost must be >= 0")
    fixed = draft.get("start_fixed", [])
    if fixed:
        _require(len(fixed) == draft["slots"], "start_fixed must list exactly draft.slots card ids")
        _require(len(set(fixed)) == len(fixed), "start_fixed card ids must be unique")
        _require(all(cid in ids for cid in fixed), "start_fixed references unknown card id")

    validate_v3(game)
    try:
        stele_ingame.validate_config(game, ROOT)
    except stele_ingame.SteleConfigError as exc:
        raise ConfigError(str(exc)) from exc
    try:
        echo_ingame.validate_config(game, ROOT)
    except echo_ingame.EchoConfigError as exc:
        raise ConfigError(str(exc)) from exc
    try:
        verb_ingame.validate_config(game, ROOT)
    except verb_ingame.VerbConfigError as exc:
        raise ConfigError(str(exc)) from exc
    try:
        confirm_ingame.validate_config(game, ROOT)
    except confirm_ingame.ConfirmConfigError as exc:
        raise ConfigError(str(exc)) from exc
    try:
        flip_ingame.validate_config(game, ROOT)
    except flip_ingame.FlipConfigError as exc:
        raise ConfigError(str(exc)) from exc
    try:
        presence_ingame.validate_presence(game)
    except presence_ingame.PresenceConfigError as exc:
        raise ConfigError(str(exc)) from exc
    try:
        word_altar_ingame.validate_config(game, ROOT)
    except word_altar_ingame.WordAltarConfigError as exc:
        raise ConfigError(str(exc)) from exc
    validate_unlock(game)


V3_RELIC_EFFECTS = {"wave_heal", "wave_gold", "skill_cooldown", "strength", "max_hp",
                    "act_gold", "reroll_discount", "kill_heal",
                    # C3-1 新遗物效果键（C3 §2）：静态项在 build 里接线，动态项仅数据/校验
                    "wave_arrows", "kill_gold", "kill_arrows", "skill_damage", "mark_duration",
                    "mark_damage", "low_wave_heal", "arrow_refill", "boss_absorb", "p3_buff",
                    "boss_marks", "boss_heal", "act_arrows"}
# C3-1 结构化遗物效果（字典值，由 validate_c3_data 校验形状）
C3_RELIC_DICT_EFFECTS = {"kill_gold", "kill_arrows", "low_wave_heal", "arrow_refill", "p3_buff"}
V3_NODE_KEYS = {1: "fight", 2: "elite", 3: "rest", 4: "event", 5: "shop"}
V3_NODE_REWARDS = {"gold", "marks", "relic", "heal_amp"}
V3_CHAT_COLORS = {"red", "blue", "green", "yellow", "purple", "pink", "white", "gold", "aqua",
                  "light_purple", "gray", "dark_gray", "dark_green", "dark_aqua", "dark_red",
                  "dark_purple", "dark_blue", "black"}
# C3 §3：事件新效果键 arrows（给箭）；运行时由 C3-3 接（C3-1 只做数据/校验）
V3_EVENT_FX = {"gold", "hp", "marks", "relic", "card", "arrows"}


def _validate_event_fx(event_key: str, fx: dict) -> None:
    _require(isinstance(fx, dict), f"event {event_key} effects must be an object")
    for k, v in fx.items():
        _require(k in V3_EVENT_FX, f"event {event_key} bad effect {k}")
        if k in ("relic", "card"):
            _require(v is True, f"event {event_key} {k} must be true")
        elif k == "hp":
            # 正数回血受 1.20.1 instant_health 4 HP 粒度约束（4 的倍数）；负数扣血走 /damage，任意非零整数
            _require(isinstance(v, int) and not isinstance(v, bool) and v != 0 and (v < 0 or v % 4 == 0),
                     f"event {event_key} bad hp {v}")
        elif k == "arrows":
            _require(isinstance(v, int) and not isinstance(v, bool) and v > 0,
                     f"event {event_key} bad arrows {v}")
        else:
            _require(isinstance(v, int) and not isinstance(v, bool) and v != 0,
                     f"event {event_key} bad {k} {v}")


def validate_v3(game: dict) -> None:
    relics = game["relics"]
    _require(len(relics) == 20, "V3 + C3 defines exactly 20 relics")
    _require([r["id"] for r in relics] == list(range(1, 21)), "relic ids must be 1..20 in order")
    _require(len({r["key"] for r in relics}) == 20, "duplicate relic keys")
    for r in relics:
        for key in ("id", "key", "name", "desc", "effects"):
            _require(key in r, f"relic {r.get('id')} missing {key}")
        _require(re.fullmatch(r"[a-z0-9_]+", r["key"]) is not None, f"bad relic key {r['key']}")
        _require(isinstance(r["effects"], dict) and r["effects"], f"relic {r['key']} needs effects")
        for k, v in r["effects"].items():
            _require(k in V3_RELIC_EFFECTS, f"relic {r['key']} bad effect {k}")
            if k == "kill_heal":
                _require(isinstance(v, dict) and isinstance(v.get("every"), int) and v["every"] >= 1
                         and isinstance(v.get("heal_amp"), int) and v["heal_amp"] >= 0,
                         f"relic {r['key']} bad kill_heal")
            elif k in C3_RELIC_DICT_EFFECTS:
                pass  # C3-1：形状在 validate_c3_data 里校验
            else:
                _require(isinstance(v, (int, float)) and v >= 0, f"relic {r['key']} bad effect value {k}")
    routes = game["routes"]
    _require(routes.get("slots") == 3, "route fork shows 3 choices")
    _require(isinstance(routes.get("attempts"), int) and routes["attempts"] >= 1, "routes.attempts must be >= 1")
    nodes = routes.get("nodes", [])
    _require([n["id"] for n in nodes] == [1, 2, 3, 4, 5], "route nodes must be ids 1..5 in order")
    for n in nodes:
        for key in ("id", "key", "name", "label", "color", "desc", "weight", "reward"):
            _require(key in n, f"route node {n.get('id')} missing {key}")
        _require(n["key"] == V3_NODE_KEYS[n["id"]], f"route node {n['id']} must be key {V3_NODE_KEYS[n['id']]}")
        _require(n["color"] in V3_CHAT_COLORS, f"route node {n['id']} bad color")
        _require(isinstance(n["weight"], (int, float)) and n["weight"] > 0, f"route node {n['id']} bad weight")
        _require(isinstance(n["reward"], dict), f"route node {n['id']} reward must be object")
        for k, v in n["reward"].items():
            _require(k in V3_NODE_REWARDS, f"route node {n['id']} bad reward {k}")
            if k == "relic":
                _require(isinstance(v, bool), f"route node {n['id']} relic reward must be bool")
            else:
                _require(isinstance(v, int) and v >= 0, f"route node {n['id']} bad reward value {k}")
        if n["key"] in ("fight", "elite"):
            waves = n.get("waves", {})
            _require(set(waves.keys()) == {str(a) for a in range(1, game["max_acts"] + 1)},
                     f"route node {n['key']} needs waves for every act")
            for spawns in waves.values():
                _require(isinstance(spawns, list) and spawns, f"route node {n['key']} wave must not be empty")
                for spawn in spawns:
                    _require(spawn.get("enemy") in game["bestiary"],
                             f"route node {n['key']} unknown enemy {spawn.get('enemy')}")
                    _require(int(spawn.get("count", 1)) >= 1, "route spawn count must be >= 1")
    events = game["events"]
    _require(len(events) == 20, "V3 + C3 defines exactly 20 events")
    _require([e["id"] for e in events] == list(range(1, 21)), "event ids must be 1..20 in order")
    _require(len({e["key"] for e in events}) == 20, "duplicate event keys")
    for e in events:
        for key in ("id", "key", "name", "text", "options"):
            _require(key in e, f"event {e.get('id')} missing {key}")
        _require(re.fullmatch(r"[a-z0-9_]+", e["key"]) is not None, f"bad event key {e['key']}")
        _require(2 <= len(e["options"]) <= 3, f"event {e['key']} needs 2-3 options")
        for o in e["options"]:
            for key in ("label", "desc"):
                _require(key in o, f"event {e['key']} option missing {key}")
            if "chance" in o:
                _require(isinstance(o["chance"], (int, float)) and 0 < o["chance"] < 1,
                         f"event {e['key']} bad chance")
                for key in ("success", "fail", "result", "result_fail"):
                    _require(key in o, f"event {e['key']} chance option missing {key}")
                _validate_event_fx(e["key"], o["success"])
                _validate_event_fx(e["key"], o["fail"])
            else:
                for key in ("effects", "result"):
                    _require(key in o, f"event {e['key']} option missing {key}")
                _validate_event_fx(e["key"], o["effects"])
    shop = game["shop"]
    for key in ("relic_cost", "card_cost", "heal_cost", "heal_amp"):
        _require(key in shop, f"shop missing {key}")
        _require(isinstance(shop[key], int) and shop[key] >= 0, f"shop {key} bad value")
    # V4 world: 10 chunk-aligned first-act rooms (M1-1)
    world = game["world"]
    _require(isinstance(world, dict), "world must be an object")
    for problem in gen_world.validate_world_config(world):
        _require(False, f"world: {problem}")
    validate_c3_data(game)
    validate_codex(game)
    validate_daily(game)


# --------------------------------------------------------------------------- C3-1 data layer

C3_CONTRACT_TAGS = {6: "ab_unlock_7", 7: "ab_unlock_7", 8: "ab_unlock_7", 9: "ab_unlock_7", 10: "ab_unlock_7"}
C3_CONTRACT_KEYS = {1: "dusk", 2: "bounty", 3: "poverty", 4: "hunt", 5: "revive",
                    6: "reward", 7: "light", 8: "reinforce", 9: "idle", 10: "greed"}
C3_CONTRACT_NAMES = {1: "薄暮", 2: "丰饶", 3: "贫困", 4: "猎杀", 5: "复苏",
                     6: "重赏", 7: "轻装", 8: "增援", 9: "偷闲", 10: "贪利"}
C3_RELIC_KEYS_NEW = ("string_box", "hunt_bag", "whetstone", "wind_chime", "eagle_feather",
                     "bronze_whistle", "bronze_string_box", "mark_nail", "gale_box", "night_lamp",
                     "bounty_fragment", "backup_string")
C3_RANGER_SKILL_KEYS = ("arrow_rain", "stalk_arrow", "pierce_cloud", "return_wind")
C3_SKILL_TRIGGERS = {"ab_use", "ab_shot", "ab_bolt", "ab_skill"}
C3_SKILL_CD_SLOTS = {"ab_cd", "ab_cd2", "ab_cd3", "ab_cd4"}
C3_EVENT_KEYS_ORDER = ("well_knot", "well_echo", "candle_warmth", "ring_name",
                       "white_ruts", "stele_back", "untended_lamp", "pool_boat")


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _validate_c3_relic_effect(relic_key: str, k: str, v) -> None:
    """C3 新遗物效果键的形状/数值校验（C3 §2）。"""
    if k in ("kill_gold", "kill_arrows"):
        _require(isinstance(v, dict) and _is_int(v.get("every")) and v["every"] >= 1
                 and _is_int(v.get("amount")) and v["amount"] >= 1,
                 f"relic {relic_key} bad {k} (need {{every>=1, amount>=1}})")
    elif k == "low_wave_heal":
        _require(isinstance(v, dict) and isinstance(v.get("threshold"), (int, float))
                 and not isinstance(v.get("threshold"), bool) and 0 < float(v["threshold"]) < 1
                 and _is_int(v.get("heal")) and v["heal"] >= 4 and v["heal"] % 4 == 0,
                 f"relic {relic_key} bad low_wave_heal (heal must be a positive multiple of 4 HP)")
    elif k == "arrow_refill":
        _require(isinstance(v, dict) and _is_int(v.get("below")) and _is_int(v.get("to"))
                 and 1 <= v["below"] < v["to"], f"relic {relic_key} bad arrow_refill (need below < to)")
    elif k == "p3_buff":
        _require(isinstance(v, dict) and _is_int(v.get("speed")) and v["speed"] >= 0
                 and _is_int(v.get("absorb")) and v["absorb"] >= 0,
                 f"relic {relic_key} bad p3_buff (need speed/absorb ticks/points)")
    elif k in ("wave_arrows", "skill_damage", "mark_duration", "mark_damage", "boss_absorb",
               "boss_marks", "boss_heal", "act_arrows"):
        _require(isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0,
                 f"relic {relic_key} bad effect value {k}")
        if k in ("boss_absorb", "boss_heal"):
            _require(int(v) % 4 == 0 and int(v) >= 4,
                     f"relic {relic_key} {k} must be a positive multiple of 4 HP")
    else:
        _require(False, f"relic {relic_key} unexpected C3 effect {k}")


def validate_c3_data(game: dict) -> None:
    """C3-1 数据层校验（独立函数；在 validate_v3 末尾调用一次）。

    覆盖：44 卡（id 连续/class∈{0,2}/稀有度/等级/字段）、20 遗物（rarity + 新效果键形状）、
    20 事件（next/chain_only/acts/arrows 合法 + 链完整性）、10 契约（冻结名单/解锁字段/hooks/effects）、
    8 词缀（split/thorns 字段 + desc）、游侠职业（技能/被动/kit）与 4 个游侠技能字段、引用完整性。
    """
    # ---- cards 1..44 ----
    cards = game["cards"]
    _require(len(cards) == 44, "C3 defines exactly 44 cards")
    _require([c["id"] for c in cards] == list(range(1, 45)), "card ids must be 1..44 in order")
    card_ids = {c["id"] for c in cards}
    _require(len({c["name"] for c in cards}) == 44, "duplicate card names")
    card_by_id = {c["id"]: c for c in cards}
    for c in cards:
        if c["id"] >= 29:
            for key in ("id", "key", "name", "rarity", "max_level", "desc", "tags", "class"):
                _require(key in c, f"card {c['id']} missing {key}")
            _require(card_class(c) in (0, 2), f"card {c['id']} class must be 0 (neutral) or 2 (ranger)")
            _require(card_tags(c), f"card {c['id']} needs at least one tag")
            _require(1 <= c["max_level"] <= 3, f"card {c['id']} max_level must be 1..3")
            _require(isinstance(c["desc"], str) and c["desc"], f"card {c['id']} empty desc")
    ranger_card_ids = sorted(c["id"] for c in cards if card_class(c) == 2)
    _require(ranger_card_ids == list(range(29, 43)),
             f"ranger cards must be ids 29..42 (got {ranger_card_ids})")
    _require([c["id"] for c in cards if c["id"] >= 43 and card_class(c) == 0] == [43, 44],
             "cards 43/44 (keep_oath/hoard) are the 2 neutral C3 cards")
    c3_keys = {c["key"] for c in cards if c["id"] >= 29}
    _require(len(c3_keys) == 16, "C3 card keys must be unique")

    # ---- relics 1..20 ----
    relics = game["relics"]
    _require(len(relics) == 20, "C3 defines exactly 20 relics")
    _require([r["id"] for r in relics] == list(range(1, 21)), "relic ids must be 1..20 in order")
    _require(len({r["name"] for r in relics}) == 20, "duplicate relic names")
    for r in relics:
        _require(r.get("rarity") in RARITY, f"relic {r['id']} needs rarity in {sorted(RARITY)}")
        for k, v in r["effects"].items():
            if k in C3_RELIC_DICT_EFFECTS or k in ("wave_arrows", "skill_damage", "mark_duration",
                                                   "mark_damage", "boss_absorb", "boss_marks",
                                                   "boss_heal", "act_arrows"):
                _validate_c3_relic_effect(r["key"], k, v)
            else:
                _require(k in ("wave_heal", "wave_gold", "skill_cooldown", "strength", "max_hp",
                               "act_gold", "reroll_discount", "kill_heal"),
                         f"relic {r['key']} bad effect {k}")
    _require(tuple(r["key"] for r in relics[8:]) == C3_RELIC_KEYS_NEW,
             "relic 9..20 keys must match the C3 table order")
    new_relic_keys = set()
    for r in relics[8:]:
        new_relic_keys |= set(r["effects"])
    _require({"wave_arrows", "kill_gold", "kill_arrows", "skill_damage", "mark_duration", "mark_damage",
              "low_wave_heal", "arrow_refill", "boss_absorb", "p3_buff", "boss_marks", "boss_heal",
              "act_arrows"} <= new_relic_keys, "C3 relic effect keys are not all used")

    # ---- events 1..20 ----
    events = game["events"]
    _require(len(events) == 20, "C3 defines exactly 20 events")
    _require([e["id"] for e in events] == list(range(1, 21)), "event ids must be 1..20 in order")
    _require(len({e["name"] for e in events}) == 20, "duplicate event names")
    event_by_id = {e["id"]: e for e in events}
    for e in events:
        if "acts" in e:
            acts = e["acts"]
            _require(isinstance(acts, list) and len(acts) >= 1 and len(set(acts)) == len(acts)
                     and all(_is_int(a) and 1 <= a <= game["max_acts"] for a in acts),
                     f"event {e['key']} bad acts {acts!r}")
        if "chain_only" in e:
            _require(isinstance(e["chain_only"], bool), f"event {e['key']} chain_only must be bool")
        for o in e["options"]:
            if "next" not in o:
                continue
            _require("chance" not in o, f"event {e['key']} next is only allowed on deterministic options")
            nxt = o["next"]
            _require(_is_int(nxt) and nxt in event_by_id,
                     f"event {e['key']} next references unknown event {nxt!r}")
            _require(event_by_id[nxt].get("chain_only") is True,
                     f"event {e['key']} next must target a chain_only event (got {nxt})")
            _require(nxt != e["id"], f"event {e['key']} cannot chain to itself")
            target_acts = set(event_by_id[nxt].get("acts", range(1, game["max_acts"] + 1)))
            head_acts = set(e.get("acts", range(1, game["max_acts"] + 1)))
            _require(target_acts <= head_acts,
                     f"event {e['key']} next={nxt} acts must be a subset of the head acts")
    chain_ids = {e["id"] for e in events if e.get("chain_only")}
    next_targets = {o["next"] for e in events for o in e["options"] if "next" in o}
    _require(chain_ids == next_targets, "every chain_only event must be targeted by exactly one next")
    _require(tuple(e["key"] for e in events[12:]) == C3_EVENT_KEYS_ORDER,
             "event 13..20 keys must match the C3 table order")
    chain_map = [(e["key"], o["next"]) for e in events for o in e["options"] if "next" in o]
    _require(chain_map == [("well_knot", 14), ("candle_warmth", 16), ("white_ruts", 18)],
             "event chains must be well_knot->14, candle_warmth->16, white_ruts->18")
    for e in events[12:]:
        _require(2 <= len(e["options"]) <= 3, f"event {e['key']} needs 2-3 options")
        _require(any("chance" not in o for o in e["options"]), f"event {e['key']} needs a safe option")

    # ---- contracts 1..10 (PR-0 冻结名单/门槛) ----
    contracts = game.get("contracts")
    _require(isinstance(contracts, list) and len(contracts) == 10, "C3 defines exactly 10 contracts")
    _require([c["id"] for c in contracts] == list(range(1, 11)), "contract ids must be 1..10 in order")
    _require(len({c["key"] for c in contracts}) == 10, "duplicate contract keys")
    _require(len({c["name"] for c in contracts}) == 10, "duplicate contract names")
    for c in contracts:
        cid = c["id"]
        for key in ("id", "key", "name", "rule", "hooks", "effects", "unlock_marks"):
            _require(key in c, f"contract {cid} missing {key}")
        _require(re.fullmatch(r"[a-z0-9_]+", c["key"]) is not None, f"bad contract key {c['key']}")
        _require(c["key"] == C3_CONTRACT_KEYS[cid], f"contract {cid} key must be {C3_CONTRACT_KEYS[cid]}")
        _require(c["name"] == C3_CONTRACT_NAMES[cid], f"contract {cid} name must be {C3_CONTRACT_NAMES[cid]}")
        _require(isinstance(c["rule"], str) and c["rule"], f"contract {cid} needs rule text")
        if "rarity" in c:
            _require(c["rarity"] in RARITY, f"contract {cid} bad rarity")
        _require(_is_int(c["unlock_marks"]) and c["unlock_marks"] == 0, f"contract {cid} unlock_marks must be 0")
        req = c.get("requires_tag")
        if cid in C3_CONTRACT_TAGS:
            _require(req == C3_CONTRACT_TAGS[cid], f"contract {cid} requires_tag must be {C3_CONTRACT_TAGS[cid]}")
        else:
            _require(req is None, f"contract {cid} must not carry requires_tag")
            _require(c.get("unlock_marks", 0) == 0, f"contract {cid} default unlock")
        _require(isinstance(c["hooks"], list) and len(c["hooks"]) >= 1
                 and all(isinstance(h, str) and re.fullmatch(r"[a-z0-9_]+", h) for h in c["hooks"]),
                 f"contract {cid} hooks must be a non-empty list of snake_case names")
        _require(len(set(c["hooks"])) == len(c["hooks"]), f"contract {cid} duplicate hooks")
        _require(isinstance(c["effects"], dict) and c["effects"], f"contract {cid} needs effects")
        for k, v in c["effects"].items():
            _require(isinstance(k, str) and re.fullmatch(r"[a-z0-9_]+", k) is not None,
                     f"contract {cid} bad effect key {k!r}")
            _require(isinstance(v, (int, float, bool, str)) and not (isinstance(v, float) and v != v),
                     f"contract {cid} bad effect value {k}={v!r}")

    # ---- affixes: 6 legacy + split/thorns ----
    affixes = game["affixes"]
    _require(len(affixes) == 8, "C3 brings the affix count to 8 (6 legacy + split + thorns)")
    for aid in ("split", "thorns"):
        aff = affixes.get(aid)
        _require(isinstance(aff, dict) and aff.get("name") and aff.get("prefix") and aff.get("desc"),
                 f"affix {aid} needs name/prefix/desc")
    split = affixes["split"]
    _require(split["name"] == "分裂", "affix split name must be 分裂")
    _require(isinstance(split.get("trigger_hp_ratio"), (int, float)) and 0 < float(split["trigger_hp_ratio"]) < 1,
             "affix split bad trigger_hp_ratio")
    _require(_is_int(split.get("spawn")) and split["spawn"] >= 1, "affix split bad spawn count")
    _require(isinstance(split.get("child_hp_mult"), (int, float)) and float(split["child_hp_mult"]) > 0
             and isinstance(split.get("child_atk_mult"), (int, float)) and float(split["child_atk_mult"]) > 0,
             "affix split bad child multipliers")
    _require(split.get("once") is True, "affix split triggers once")
    thorns = affixes["thorns"]
    _require(thorns["name"] == "荆棘", "affix thorns name must be 荆棘")
    _require(_is_int(thorns.get("reflect_damage")) and thorns["reflect_damage"] >= 1, "affix thorns bad reflect_damage")
    _require(_is_int(thorns.get("radius")) and thorns["radius"] >= 1, "affix thorns bad radius")
    _require(_is_int(thorns.get("cooldown_ticks")) and thorns["cooldown_ticks"] >= 1, "affix thorns bad cooldown_ticks")

    # ---- classes: 1 blade + 2 ranger ----
    class_by_id = {c["id"]: c for c in game["classes"]}
    _require(set(class_by_id) == {1, 2}, "C3 defines exactly classes 1 (blade) and 2 (ranger)")
    _require(class_by_id[1]["unlock_marks"] == 0, "class 1 unlock_marks must stay 0")
    ranger = class_by_id[2]
    _require(ranger["key"] == "ranger" and ranger["name"] == "游侠", "class 2 must be ranger/游侠")
    _require(ranger["unlock_marks"] == 30, "ranger unlock_marks must be 30 (C4 N3)")
    _require(ranger.get("unlock_tag") == "ab_unlock_3", "ranger unlock truth is tag ab_unlock_3 (C4 N3)")
    _require(ranger["skill"] in {s["id"] for s in game["skills"]}, "ranger class skill must exist")
    passive = ranger.get("passive")
    _require(isinstance(passive, dict) and passive.get("key") and passive.get("name") and passive.get("desc")
             and isinstance(passive.get("effects"), dict) and passive["effects"],
             "ranger class needs passive data (key/name/desc/effects)")
    _require(passive["name"] == "远目", "ranger passive name must be 远目")
    _require(_is_int(passive["effects"].get("wave_clear_arrows")) and passive["effects"]["wave_clear_arrows"] >= 0,
             "ranger passive bad wave_clear_arrows")
    refill = passive["effects"].get("wave_start_refill")
    _require(isinstance(refill, dict) and _is_int(refill.get("below")) and _is_int(refill.get("to"))
             and 0 <= refill["below"] < refill["to"], "ranger passive bad wave_start_refill")
    kit = ranger["kit"]
    _require(any(e["slot"] == "hotbar.8" and e["item"] == "minecraft:fishing_rod" for e in kit),
             "ranger kit needs the skill rod (fishing_rod) at hotbar.8")
    _require(any(e["item"] == "minecraft:bow" for e in kit) and any(e["item"] == "minecraft:crossbow" for e in kit),
             "ranger kit needs both bow (猎风长弓) and crossbow (回风轻弩)")
    _require(any(e["item"] == "minecraft:arrow" for e in kit), "ranger kit needs arrow ammo")
    _require(len({e["slot"] for e in kit}) == len(kit), "ranger kit slots must be unique")

    # ---- skills: shockwave + 4 ranger actives ----
    skill_by_id = {s["id"]: s for s in game["skills"]}
    _require(set(skill_by_id) == {1, 2, 3, 4, 5}, "C3 defines 5 skills (shockwave + 4 ranger)")
    _require(skill_by_id[1]["key"] == "shockwave", "skill 1 must stay shockwave")
    _require(skill_by_id[ranger["skill"]]["key"] == "arrow_rain", "ranger class skill must be arrow_rain (id 2)")
    ranger_skills = [s for s in game["skills"] if s["id"] >= 2]
    _require(tuple(s["key"] for s in ranger_skills) == C3_RANGER_SKILL_KEYS,
             "ranger skills 2..5 must be arrow_rain/stalk_arrow/pierce_cloud/return_wind")
    for s in ranger_skills:
        sid = s["id"]
        for key in ("kind", "name", "desc", "trigger", "cooldown_slot", "base_damage", "base_radius",
                    "base_cooldown", "cap_damage", "cap_radius", "min_cooldown"):
            _require(key in s, f"ranger skill {sid} missing {key}")
        _require(s["kind"] == "ranger", f"ranger skill {sid} kind must be ranger")
        _require(s["trigger"] in C3_SKILL_TRIGGERS, f"ranger skill {sid} bad trigger {s['trigger']}")
        _require(s["cooldown_slot"] in C3_SKILL_CD_SLOTS, f"ranger skill {sid} bad cooldown_slot")
        _require(s["base_cooldown"] >= 20 and 20 <= s["min_cooldown"] <= s["base_cooldown"],
                 f"ranger skill {sid} bad cooldown/min_cooldown")
        _require(s["base_damage"] >= 0 and s["cap_damage"] >= s["base_damage"], f"ranger skill {sid} bad damage caps")
        _require(s["base_radius"] >= 0 and s["cap_radius"] >= s["base_radius"], f"ranger skill {sid} bad radius caps")
        for map_key in ("card_damage", "card_radius", "card_cooldown", "card_arrows",
                        "card_mark_damage", "card_low_hp_damage", "card_volley_damage",
                        "card_long_damage"):
            bonus = s.get(map_key, {})
            _require(isinstance(bonus, dict), f"ranger skill {sid} {map_key} must be an object")
            for cid_str, val in bonus.items():
                _require(str(cid_str).isdigit() and int(cid_str) in card_ids and int(cid_str) >= 29,
                         f"ranger skill {sid} {map_key} references unknown ranger card {cid_str}")
                _require(card_class(card_by_id[int(cid_str)]) == 2,
                         f"ranger skill {sid} {map_key} card {cid_str} must be a ranger card")
                _require(isinstance(val, (int, float)) and val >= 0, f"ranger skill {sid} {map_key} bad value")
        if "mark_card" in s:
            _require(_is_int(s["mark_card"]) and s["mark_card"] in card_ids
                     and card_class(card_by_id[s["mark_card"]]) == 2,
                     f"ranger skill {sid} mark_card must reference a ranger card")
        if "mark_seconds" in s:
            _require(_is_int(s["mark_seconds"]) and s["mark_seconds"] >= 1,
                     f"ranger skill {sid} bad mark_seconds")
    skills_by_key = {s["key"]: s for s in ranger_skills}
    _require(_is_int(skills_by_key["arrow_rain"].get("ammo_cost")) and skills_by_key["arrow_rain"]["ammo_cost"] >= 1,
             "arrow_rain needs ammo_cost >= 1")
    _require(_is_int(skills_by_key["stalk_arrow"].get("mark_seconds")) and skills_by_key["stalk_arrow"]["mark_seconds"] >= 1,
             "stalk_arrow needs mark_seconds >= 1")
    _require(_is_int(skills_by_key["pierce_cloud"].get("targets")) and skills_by_key["pierce_cloud"]["targets"] >= 1,
             "pierce_cloud needs targets >= 1")
    rw = skills_by_key["return_wind"]
    _require(_is_int(rw.get("base_arrows")) and _is_int(rw.get("cap_arrows"))
             and 0 < rw["base_arrows"] <= rw["cap_arrows"], "return_wind needs base_arrows <= cap_arrows")
    _require(isinstance(rw.get("speed_seconds"), (int, float)) and rw["speed_seconds"] > 0,
             "return_wind needs speed_seconds > 0")

    # ---- cross references ----
    _require(cards[0]["id"] == 1 and len(cards) == 44 and all(cid in card_ids for cid in range(1, 45)),
             "card id continuity broken")
    for syn in game.get("synergies", []):
        _require(syn["tag"] in TAG_INFO, f"synergy {syn['id']} tags must stay in the 4 archetypes")
    for key, enemy in game["bestiary"].items():
        for aid in enemy.get("affixes", []):
            _require(aid in affixes, f"bestiary {key} references unknown affix {aid}")
    events_regular = [e for e in events if not e.get("chain_only")]
    _require(len(events_regular) == 17, "regular event pool must be 17 (12 legacy + 5 C3 heads/singles)")


# --------------------------------------------------------------------------- C4 W1 codex

CODEX_CATEGORIES = ("enemy", "zone", "relic", "boss", "event")
CODEX_CAT_CODES = {"enemy": "e", "zone": "z", "boss": "b", "relic": "r", "event": "v"}
CODEX_CAT_COUNTS = {"enemy": 21, "zone": 9, "relic": 20, "boss": 3, "event": 7}
CODEX_CAT_OBJECTIVES = {
    "enemy": "ab_codex_e", "zone": "ab_codex_z", "boss": "ab_codex_b",
    "relic": "ab_codex_r", "event": "ab_codex_v",
}
CODEX_CAT_HINTS = {
    "enemy": "清空其所在房间", "zone": "首次抵达", "boss": "击败首领",
    "relic": "获得", "event": "首次经历",
}
CODEX_CAT_COLORS = {
    "enemy": "red", "zone": "gold", "boss": "light_red", "relic": "light_purple", "event": "aqua",
}
CODEX_ELITE_KEYS = ("z_elite1", "ws_elite2", "rav_elite3", "z_elite1b", "ws_elite2b", "rav_elite3b")
CODEX_EVENT_KEYS = ("blood_spring", "bounty_note", "stone_tablet", "abyss_echo",
                    "well_knot", "untended_lamp", "pool_boat")
# 主阶段 1/2/3 ↔ C2 三区桶 A/B/C 的房间（与 spawn/a{act}s{stage} 的 wave_room 一致：combat_a / combat_b / boss）
CODEX_MAIN_STAGE_ROOMS = {1: "combat_a", 2: "combat_b", 3: "boss"}
CODEX_PAGE_COUNTS = (8, 8, 8, 6, 8, 8, 4, 3, 7)
CODEX_PAGE_SIZE_DEFAULT = 8
CODEX_MAX_DESC = 24
CODEX_CAP = 60
CODEX_MARK_TOTAL = 92
CODEX_INTERACTION_TAG = "ab_codex_int"
CODEX_INTERACTION_POS = (1862.0, 252.0, 2103.0)
CODEX_INTERACTION_SIZE = (1.0, 1.0)
CODEX_ADVANCEMENT = "abyss:codex_open"


def codex_zone_keys(game: dict) -> list[str]:
    return [f"zone_a{a}s{s}" for a in range(1, game["max_acts"] + 1)
            for s in range(1, game["stages_per_act"] + 1)]


def codex_zone_info(act: int, stage: int) -> tuple[str, str, str, str]:
    """(C2 zone_key, C1 区名, C2 theme 名, 主阶段房间) for zone_a{act}s{stage}."""
    room = CODEX_MAIN_STAGE_ROOMS[stage]
    bucket = gen_world.ZONE_ROOM_ZONE[room]
    zone_key, zone_name, _size = gen_world.ZONE_ZONE_INFO[act][bucket]
    return zone_key, zone_name, gen_world.ZONE_ACT_NAMES[act], room


def codex_zone_name(key: str) -> str:
    m = re.fullmatch(r"zone_a(\d+)s(\d+)", key)
    if not m:
        raise ConfigError(f"bad codex zone key: {key}")
    return codex_zone_info(int(m.group(1)), int(m.group(2)))[1]


def codex_entry_cat_code(entry: dict) -> str:
    return CODEX_CAT_CODES[entry["cat"]]


def codex_entry_tag(entry: dict) -> str:
    return f"ab_cx_{codex_entry_cat_code(entry)}_{entry['key']}"


def codex_entry_fn(entry: dict) -> str:
    return f"codex/entry/{codex_entry_cat_code(entry)}_{entry['key']}"


def codex_entry_base(entry: dict) -> int:
    if entry["cat"] == "enemy":
        return 2 if entry.get("kind") == "elite" else 1
    return {"zone": 1, "boss": 3, "relic": 2, "event": 1}[entry["cat"]]


def codex_entry_name(entry: dict, game: dict) -> str:
    cat, key = entry["cat"], entry["key"]
    if cat == "zone":
        return codex_zone_name(key)
    if cat == "enemy":
        return game["bestiary"][key]["name"]
    if cat == "boss":
        return next(b["name"] for b in game["bosses"] if b["key"] == key)
    if cat == "relic":
        return next(r["name"] for r in game["relics"] if r["key"] == key)
    if cat == "event":
        return next(e["name"] for e in game["events"] if e["key"] == key)
    raise ConfigError(f"unknown codex category: {cat}")


def codex_pages(game: dict) -> list[list[dict]]:
    """Derive the 9 chat pages from codex.page_groups (group cats in category_order)."""
    codex = game["codex"]
    entries = codex["entries"]
    pages: list[list[dict]] = []
    for group in codex.get("page_groups", []):
        cats = list(group.get("cats") or [])
        per = int(group.get("per_page", CODEX_PAGE_SIZE_DEFAULT))
        rows: list[dict] = []
        for cat in codex.get("category_order", []):
            if cat in cats:
                rows.extend(e for e in entries if e["cat"] == cat)
        for i in range(0, len(rows), per):
            pages.append(rows[i:i + per])
    return pages


def codex_stage_enemy_keys(game: dict, act_id: int, stage_key: str) -> list[str]:
    """Roster for a main stage (same source tables as spawn/a{act}s{stage})."""
    act = next(a for a in game["acts"] if a["id"] == act_id)
    keys: list[str] = []
    if str(stage_key) == "3":
        for boss in game["bosses"]:
            if boss["act"] != act_id:
                continue
            if boss["key"] not in keys:
                keys.append(boss["key"])
            groups = list(boss.get("initial_adds", []))
            groups += list(boss.get("enrage", {}).get("adds", []))
            p3 = boss.get("p3", {})
            groups += list(p3.get("initial_adds", [])) + list(p3.get("adds", []))
            for group in groups:
                if group["enemy"] not in keys:
                    keys.append(group["enemy"])
        return keys
    stage = act["stages"][str(stage_key)]
    for variant in stage_variants(stage):
        for group in variant.get("spawns", []):
            if group["enemy"] not in keys:
                keys.append(group["enemy"])
    return keys


def codex_route_enemy_keys(game: dict, node_id: int) -> list[str]:
    node = next(n for n in game["routes"]["nodes"] if n["id"] == node_id)
    keys: list[str] = []
    for act in range(1, game["max_acts"] + 1):
        for group in node.get("waves", {}).get(str(act), []):
            if group["enemy"] not in keys:
                keys.append(group["enemy"])
    return keys


def codex_room_rosters(game: dict) -> dict[str, list[str]]:
    """All codex room rosters: 9 main stages + route_fight/route_elite/rift (enemy keys)."""
    rosters: dict[str, list[str]] = {}
    for act in range(1, game["max_acts"] + 1):
        for stage in range(1, game["stages_per_act"] + 1):
            rosters[f"a{act}s{stage}"] = codex_stage_enemy_keys(game, act, str(stage))
    rosters["route_fight"] = codex_route_enemy_keys(game, 1)
    rosters["route_elite"] = codex_route_enemy_keys(game, 2)
    rift: list[str] = []
    for key in rosters["route_fight"] + rosters["route_elite"]:
        if key not in rift:
            rift.append(key)
    rosters["rift"] = rift
    return rosters


def validate_codex(game: dict) -> None:
    """C4 W1 图鉴数据校验：60 条 / 五类 21/9/20/3/7 / key 不重 / 来源块存在 /
    9 页覆盖 60 / elite 恰 6 / zone 9 条与九区一一对应 / cap 不超 / 首见 92 / 21 敌全覆盖。"""
    _require("codex" in game and isinstance(game["codex"], dict), "game.json missing codex block")
    codex = game["codex"]
    _require(_is_int(codex.get("cap")) and codex["cap"] == CODEX_CAP, f"codex.cap must be {CODEX_CAP}")
    _require(codex.get("category_order") == list(CODEX_CATEGORIES),
             "codex.category_order must be enemy/zone/relic/boss/event")
    entries = codex.get("entries")
    _require(isinstance(entries, list) and len(entries) == CODEX_CAP,
             f"codex.entries must contain {CODEX_CAP} entries (got {len(entries) if isinstance(entries, list) else '?'})")
    _require(len(entries) <= codex["cap"], "codex entries exceed cap")
    keys = [e.get("key") for e in entries if isinstance(e, dict)]
    _require(len(keys) == len(entries) and len(keys) == len(set(keys)), "duplicate or malformed codex keys")
    for e in entries:
        _require(isinstance(e, dict), "codex entry must be an object")
        for field in ("key", "cat", "desc", "source", "glyph", "r"):
            _require(field in e, f"codex entry {e.get('key')} missing {field}")
        _require(isinstance(e["key"], str) and re.fullmatch(r"[a-z0-9_]+", e["key"]) is not None,
                 f"bad codex key {e['key']!r}")
        _require(e["cat"] in CODEX_CATEGORIES, f"codex {e['key']} bad category {e['cat']!r}")
        _require(isinstance(e["desc"], str) and 0 < len(e["desc"]) <= CODEX_MAX_DESC,
                 f"codex {e['key']} desc must be 1..{CODEX_MAX_DESC} chars (got {len(e.get('desc', ''))})")
        _require(isinstance(e["source"], str) and bool(e["source"]), f"codex {e['key']} needs source")
        _require(isinstance(e["glyph"], str) and len(e["glyph"]) == 1, f"codex {e['key']} glyph must be 1 char")
        _require(_is_int(e["r"]) and 0 <= e["r"] <= 255, f"codex {e['key']} r must be 0..255")
        if e["cat"] == "enemy":
            _require(e.get("kind") in ("normal", "elite"), f"codex enemy {e['key']} kind must be normal/elite")
    counts = {cat: sum(1 for e in entries if e["cat"] == cat) for cat in CODEX_CATEGORIES}
    _require(counts == CODEX_CAT_COUNTS,
             f"codex category counts must be 21/9/20/3/7, got {[counts[c] for c in CODEX_CATEGORIES]}")
    # source blocks
    enemies = [e for e in entries if e["cat"] == "enemy"]
    _require({e["key"] for e in enemies} == set(game["bestiary"]),
             "codex enemy keys must match bestiary")
    elites = [e for e in enemies if e.get("kind") == "elite"]
    _require(len(elites) == 6 and {e["key"] for e in elites} == set(CODEX_ELITE_KEYS),
             "codex must mark exactly the 6 elite/variant bestiary keys as kind=elite")
    for e in enemies:
        want = "elite" if game["bestiary"][e["key"]].get("elite") else "normal"
        _require(e["kind"] == want, f"codex enemy {e['key']} kind must be {want}")
    relics = [e for e in entries if e["cat"] == "relic"]
    _require({e["key"] for e in relics} == {r["key"] for r in game["relics"]},
             "codex relic keys must match relics")
    bosses = [e for e in entries if e["cat"] == "boss"]
    _require({e["key"] for e in bosses} == {b["key"] for b in game["bosses"]},
             "codex boss keys must match bosses")
    events = [e for e in entries if e["cat"] == "event"]
    event_keys = {ev["key"] for ev in game["events"]}
    _require({e["key"] for e in events} == set(CODEX_EVENT_KEYS) and set(CODEX_EVENT_KEYS) <= event_keys,
             "codex event keys must be the 7 chosen events present in events")
    chain_only = {ev["key"] for ev in game["events"] if ev.get("chain_only")}
    _require(not ({e["key"] for e in events} & chain_only), "chain-only events must not enter the codex")
    # zones: 9 entries map 1:1 to C1 nine zones / C2 zones data
    zones = [e for e in entries if e["cat"] == "zone"]
    want_zones = codex_zone_keys(game)
    _require(len(want_zones) == 9 and {e["key"] for e in zones} == set(want_zones),
             "codex zone entries must be zone_a1s1..zone_a3s3")
    world_zones = game["world"].get("zones", {})
    for stage in range(1, 4):
        _require(gen_world.ZONE_ROOM_ZONE[CODEX_MAIN_STAGE_ROOMS[stage]] == "ABC"[stage - 1],
                 f"C2 main stage {stage} must map to zone bucket {'ABC'[stage - 1]}")
    for act in range(1, game["max_acts"] + 1):
        for stage in range(1, game["stages_per_act"] + 1):
            zkey = f"zone_a{act}s{stage}"
            zone_key, _zone_name, theme_name, room = codex_zone_info(act, stage)
            e = next(x for x in zones if x["key"] == zkey)
            _require(e["source"] == theme_name, f"codex {zkey} source must be C2 theme {theme_name}")
            try:
                c2_room = world_zones["acts"][str(act)]["rooms"][room]
            except (KeyError, TypeError):
                raise ConfigError(f"world.zones missing act {act} room {room} for codex {zkey}") from None
            _require(c2_room.get("zone_key") == zone_key
                     and c2_room.get("theme_key") == gen_world.ZONE_ACT_KEYS[act],
                     f"codex {zkey} does not match C2 zone_key/theme_key for act {act} room {room}")
    # pages: 4 groups -> 9 pages covering 60 exactly; <=8 entries per page
    groups = codex.get("page_groups")
    _require(isinstance(groups, list) and len(groups) == 4, "codex.page_groups must have 4 groups")
    seen_cats: list[str] = []
    for g in groups:
        _require(isinstance(g, dict) and isinstance(g.get("cats"), list) and bool(g["cats"]),
                 "codex page group needs non-empty cats")
        _require(all(c in CODEX_CATEGORIES for c in g["cats"]), "codex page group has unknown cat")
        seen_cats.extend(g["cats"])
        per = g.get("per_page", CODEX_PAGE_SIZE_DEFAULT)
        _require(_is_int(per) and 1 <= per <= CODEX_PAGE_SIZE_DEFAULT, "codex per_page must be 1..8")
    _require(sorted(seen_cats) == sorted(CODEX_CATEGORIES),
             "codex page_groups must cover every cat exactly once")
    pages = codex_pages(game)
    _require(len(pages) == 9, f"codex must lay out 9 pages (got {len(pages)})")
    _require(tuple(len(p) for p in pages) == CODEX_PAGE_COUNTS,
             f"codex page sizes must be {list(CODEX_PAGE_COUNTS)}, got {[len(p) for p in pages]}")
    flat = [e["key"] for p in pages for e in p]
    _require(len(flat) == len(set(flat)) == len(keys) and set(flat) == set(keys),
             "codex pages must cover all 60 entries exactly once")
    # marks: 92 base first-seen marks
    total = sum(codex_entry_base(e) for e in entries)
    _require(total == CODEX_MARK_TOTAL, f"codex first-seen marks must total {CODEX_MARK_TOTAL} (got {total})")
    # every enemy covered by at least one room roster
    rosters = codex_room_rosters(game)
    covered = {k for rkeys in rosters.values() for k in rkeys}
    _require(set(game["bestiary"]) <= covered, "every bestiary enemy must appear in a codex room roster")

# --------------------------------------------------------------------------- C4 W3 每日深渊

DAILY_FALLBACK_DAY = 20261229
DAILY_E2E_DAY = 20270107
DAILY_E2E_ALT_DAY = 20270109
DAILY_SAMPLE_DAYS = (
    (20261229, 10, 1, 4),
    (20261230, 2, 1, 1),
    (20261231, 5, 1, 3),
    (20270101, 8, 4, 2),
    (20270104, 9, 2, 1),
    (20270107, 10, 3, 4),
    (20270109, 1, 3, 2),
)
DAILY_BOON_KINDS = ("gold_mul", "stage_marks", "stage_effect", "stage_card")
DAILY_BURDEN_KINDS = ("gold_mul", "stage_marks", "reroll_cost", "stage_effect")


def daily_block(game: dict) -> dict:
    daily = game.get("daily")
    _require(isinstance(daily, dict), "game.json missing daily block")
    return daily


def daily_hash(day: int, daily: dict) -> tuple[int, int, int, int]:
    """§4.2 日期哈希：返回 (h, h2, contract 1..10, boon 1..4, burden 1..4)。"""
    h = int(day) % int(daily["hash"]["day_mod"])
    h2 = h * h
    c = (h + h2 // int(daily["hash"]["contract_div"])) % 10 + 1
    p = (h2 // int(daily["hash"]["boon_div"])) % 4 + 1
    n = (h2 // int(daily["hash"]["burden_div"])) % 4 + 1
    return h, h2, c, p, n


def daily_contract_view(game: dict) -> dict[int, tuple[str, str]]:
    """C3 契约 1..10 的 (2 字名, 规则)；缺失时名字回退 契约{cid}、规则回退 契约 {cid}。"""
    daily = game.get("daily") if isinstance(game.get("daily"), dict) else {}
    ref = daily.get("contracts_ref", "contracts")
    rows = game.get(ref) if isinstance(game.get(ref), list) else []
    by_id = {c.get("id"): c for c in rows if isinstance(c, dict)}
    names = hud_contract_names(game)
    out: dict[int, tuple[str, str]] = {}
    for cid in range(1, 11):
        row = by_id.get(cid) or {}
        name = row.get("name").strip() if isinstance(row.get("name"), str) else ""
        rule = row.get("rule").strip() if isinstance(row.get("rule"), str) else ""
        out[cid] = (name or names.get(cid) or f"契约{cid}", rule or f"契约 {cid}")
    return out


def daily_world_setup_lines(game: dict) -> list[str]:
    """C4 W3 日晷 interaction（旧 camp 南墙 (1876,252,2103)）：先 kill 同 tag 再 summon。"""
    return [
        "# C4 W3 日晷：旧 camp 南墙 (1876,252,2103) 的 interaction 命中箱（先 kill 同 tag 再 summon；"
        "右键 → 进度 abyss:daily_open → daily/show）",
        "execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_daily_int]",
        'execute in minecraft:overworld run summon minecraft:interaction 1876.5 252.0 2103.5 '
        '{Tags:["ab_daily_int"],width:1.6f,height:2.4f,response:1b}',
    ]


def validate_daily(game: dict) -> None:
    """C4 W3 daily 数据校验（§4.3 / §6.2）：4 利 4 弊、字段白名单、首胜/分数系数、契约引用。"""
    daily = game.get("daily")
    _require(isinstance(daily, dict), "game.json missing daily block")
    for key in ("version", "fallback_day", "hash", "boons", "burdens", "first_win", "score", "contracts_ref"):
        _require(key in daily, f"daily missing {key}")
    _require(daily["version"] == 1, "daily.version must be 1")
    _require(_is_int(daily["fallback_day"]) and daily["fallback_day"] == DAILY_FALLBACK_DAY,
             f"daily.fallback_day must be {DAILY_FALLBACK_DAY}")
    h = daily["hash"]
    _require(isinstance(h, dict) and h.get("day_mod") == 9973 and h.get("contract_div") == 100
             and h.get("boon_div") == 1000 and h.get("burden_div") == 10000,
             "daily.hash must be day_mod=9973 / contract_div=100 / boon_div=1000 / burden_div=10000")

    def _rows(key: str, kinds: tuple[str, ...]) -> list[dict]:
        rows = daily[key]
        _require(isinstance(rows, list) and len(rows) == 4, f"daily.{key} must have exactly 4 entries")
        _require([r.get("id") for r in rows] == [1, 2, 3, 4], f"daily.{key} ids must be 1..4 in order")
        _require(len({r.get("name") for r in rows}) == 4, f"daily.{key} names must be unique")
        _require([r.get("kind") for r in rows] == list(kinds),
                 f"daily.{key} kinds must be {list(kinds)} in order")
        for r in rows:
            _require(isinstance(r.get("name"), str) and len(r["name"]) == 2,
                     f"daily.{key}[{r.get('id')}] name must be 2 chars")
            _require(isinstance(r.get("rule"), str) and r["rule"].strip(),
                     f"daily.{key}[{r.get('id')}] needs rule text")
            kind = r["kind"]
            if kind == "gold_mul":
                _require(_is_int(r.get("num")) and r["num"] >= 1 and _is_int(r.get("den")) and r["den"] >= 1,
                         f"daily.{key}[{r['id']}] gold_mul needs positive int num/den")
            elif kind == "stage_marks":
                _require(_is_int(r.get("value")) and r["value"] != 0,
                         f"daily.{key}[{r['id']}] stage_marks needs non-zero int value")
            elif kind == "stage_effect":
                _require(r.get("effect") in EFFECT_IDS, f"daily.{key}[{r['id']}] bad effect")
                _require(_is_int(r.get("seconds")) and r["seconds"] >= 1,
                         f"daily.{key}[{r['id']}] seconds must be >= 1")
                _require(_is_int(r.get("amp")) and r["amp"] >= 0,
                         f"daily.{key}[{r['id']}] amp must be >= 0")
            elif kind == "stage_card":
                _require(_is_int(r.get("count")) and r["count"] >= 1,
                         f"daily.{key}[{r['id']}] count must be >= 1")
            elif kind == "reroll_cost":
                _require(_is_int(r.get("value")) and r["value"] >= 1,
                         f"daily.{key}[{r['id']}] reroll_cost value must be >= 1")
            else:
                _require(False, f"daily.{key}[{r['id']}] bad kind {kind!r}")
        return rows

    _rows("boons", DAILY_BOON_KINDS)
    _rows("burdens", DAILY_BURDEN_KINDS)
    fw = daily["first_win"]
    _require(isinstance(fw, dict) and _is_int(fw.get("marks")) and _is_int(fw.get("marks_n7"))
             and fw["marks"] > 0 and fw["marks_n7"] > fw["marks"],
             "daily.first_win needs marks > 0 and marks_n7 > marks")
    score = daily["score"]
    _require(isinstance(score, dict), "daily.score must be an object")
    for key in ("act", "stage", "kill", "gold_div", "mark", "win"):
        _require(_is_int(score.get(key)) and score[key] >= 1, f"daily.score.{key} must be a positive int")
    ref = daily["contracts_ref"]
    _require(ref == "contracts", "daily.contracts_ref must be 'contracts'")
    contracts = game.get(ref)
    _require(isinstance(contracts, list) and len(contracts) == 10
             and [c.get("id") for c in contracts] == list(range(1, 11)),
             "daily.contracts_ref must point to C3 contracts 1..10")
    for c in contracts:
        if c["id"] >= 6:
            _require(c.get("requires_tag") == "ab_unlock_7" and c.get("unlock_marks") == 0,
                     f"daily: contracts[{c['id']}] must be gated by ab_unlock_7 (unlock_marks 0)")
    # 冻结哈希样例（§4.2）：公式自检，防契约/利/弊取模写错
    for day, want_c, want_p, want_n in DAILY_SAMPLE_DAYS:
        _, _, c, p, n = daily_hash(day, daily)
        _require((c, p, n) == (want_c, want_p, want_n),
                 f"daily hash self-check failed for {day}: got {(c, p, n)} want {(want_c, want_p, want_n)}")

def unlock_bit(node_id: int) -> int:
    """C4 解锁位值：N1..N8 -> 1,2,4,8,16,32,64,128（2^(n-1)）。"""
    return 1 << (int(node_id) - 1)


def unlock_mask(node_ids) -> int:
    """一组节点 id 的 ab_unlock_mask 值（满解锁 255）。"""
    return sum(unlock_bit(int(n)) for n in node_ids)


def contract_offer_ids(day: int, cap: int) -> tuple[int, int, int]:
    """C4 W2 契约候选确定性生成（与 contract/offer_roll 的记分板算法逐行同义）。

    cap = 5（未觉醒 N7，契约 1..5）或 10（有 tag=ab_unlock_7，契约 1..10）；
    day 非 20000101..29991231 时回退 CONTRACT_OFFER_FALLBACK_DAY(20261229)；
    base = day % cap，三槽 = base+1、base+2、base+3（超过 cap 回绕），保证不重复。
    """
    cap = int(cap)
    if cap < 3:
        raise ConfigError(f"contract offer cap must be >= 3, got {cap}")
    day = int(day)
    if not (20000101 <= day <= 29991231):
        day = CONTRACT_OFFER_FALLBACK_DAY
    base = day % cap
    return (base % cap + 1, (base + 1) % cap + 1, (base + 2) % cap + 1)


def _interaction_advancement(tag: str, reward_fn: str) -> dict:
    """右键 interaction 实体触发单 criterion advancement（rewards → 展示函数；展示函数首行 revoke）。"""
    return {
        "criteria": {
            "c": {
                "trigger": "minecraft:player_interacted_with_entity",
                "conditions": {
                    "entity": {
                        "type": "minecraft:interaction",
                        "nbt": f'{{Tags:["{tag}"]}}',
                    },
                },
            }
        },
        "rewards": {"function": reward_fn},
    }


def c4_world_setup_lines() -> list[str]:
    """world/setup 追加行：旧 camp 觉醒祭坛 / 契约祭坛 interaction（先 kill 同 tag 再 summon）。"""
    return [
        "# C4 W2 觉醒祭坛：旧 camp 南墙 interaction 命中箱（右键 → unlock/show，进度 abyss:unlock_open）",
        f"execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag={UNLOCK_INTERACTION_TAG}]",
        f"execute in minecraft:overworld run summon minecraft:interaction "
        f"{UNLOCK_POS[0]:.1f} {UNLOCK_POS[1]:.1f} {UNLOCK_POS[2]:.1f} "
        f'{{Tags:["{UNLOCK_INTERACTION_TAG}"],width:1.8f,height:2.8f,response:1b}}',
        "# C4 W2 契约祭坛：旧 camp 中轴 interaction 命中箱（右键 → contract/show，进度 abyss:contract_open）",
        f"execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag={CONTRACT_INTERACTION_TAG}]",
        f"execute in minecraft:overworld run summon minecraft:interaction "
        f"{CONTRACT_POS[0]:.1f} {CONTRACT_POS[1]:.1f} {CONTRACT_POS[2]:.1f} "
        f'{{Tags:["{CONTRACT_INTERACTION_TAG}"],width:1.8f,height:2.8f,response:1b}}',
    ]


def validate_unlock(game: dict) -> None:
    """C4 W2 解锁树数据校验（C4 §6.2 / PR-0 §3）。"""
    _require("unlock" in game, "game.json missing key: unlock")
    cfg = game["unlock"]
    _require(isinstance(cfg, dict), "unlock must be an object")
    for key in ("version", "currency", "mask_max", "nodes"):
        _require(key in cfg, f"unlock missing key: {key}")
    _require(cfg["version"] == 1, "unlock.version must be 1")
    _require(cfg["currency"] == "ab_marks", "unlock.currency must be ab_marks")
    _require(cfg["mask_max"] == 255, "unlock.mask_max must be 255 (8-bit node mask)")
    nodes = cfg["nodes"]
    _require(isinstance(nodes, list) and len(nodes) == 8, "unlock must define exactly 8 nodes")
    _require(all(isinstance(n, dict) for n in nodes), "unlock.nodes entries must be objects")
    _require([n.get("id") for n in nodes] == list(range(1, 9)), "unlock node ids must be 1..8 in order")
    names: list[str] = []
    total_cost = 0
    for idx, node in enumerate(nodes, start=1):
        where = f"unlock.nodes[{idx - 1}]"
        for key in ("id", "name", "cost", "requires", "gates", "effect", "effect_text"):
            _require(key in node, f"{where} missing {key}")
        _require(node["id"] == idx, f"{where} id must be {idx}")
        name = node["name"]
        _require(isinstance(name, str) and name != "" and name.strip() == name, f"{where}.name bad")
        _require(name == UNLOCK_FROZEN_NAMES[idx],
                 f"{where}.name must stay {UNLOCK_FROZEN_NAMES[idx]!r} (PR-0 freeze)")
        names.append(name)
        cost = node["cost"]
        _require(_is_int(cost) and cost >= 0, f"{where}.cost must be a non-negative int")
        total_cost += cost
        reqs = node["requires"]
        _require(isinstance(reqs, list) and len(set(reqs)) == len(reqs), f"{where}.requires bad list")
        for r in reqs:
            _require(_is_int(r) and 1 <= r < idx,
                     f"{where}.requires must reference earlier node ids, got {r!r}")
        gates = node["gates"]
        _require(isinstance(gates, list), f"{where}.gates must be a list")
        seen_gates: set[str] = set()
        for gate in gates:
            _require(isinstance(gate, dict), f"{where}.gates entries must be objects")
            stat = gate.get("stat")
            _require(stat in UNLOCK_GATE_STATS, f"{where} unknown gate stat {stat!r}")
            _require(stat not in seen_gates, f"{where} duplicate gate stat {stat}")
            seen_gates.add(stat)
            lo, hi = UNLOCK_GATE_STATS[stat]
            gmin = gate.get("min")
            _require(_is_int(gmin) and lo <= gmin <= hi,
                     f"{where}.gates.{stat}.min out of range {lo}..{hi}")
        _require(node["effect"] in UNLOCK_EFFECTS,
                 f"{where}.effect {node['effect']!r} not in whitelist")
        etext = node["effect_text"]
        _require(isinstance(etext, str) and etext != "" and etext.strip() == etext,
                 f"{where}.effect_text bad")
    _require(len(set(names)) == 8, "unlock node names must be unique")
    _require(total_cost == 500, f"unlock total cost must be 500, got {total_cost}")
    # 与 C3 契约对接：requires_tag 必须指向本树节点 tag；unlock_marks 统一 0（PR-0 §4.1）
    contract_tags = {f"ab_unlock_{i}" for i in range(1, 9)}
    for c in game.get("contracts", []):
        tag = c.get("requires_tag")
        if tag is not None:
            _require(tag in contract_tags,
                     f"contract {c.get('id')} requires_tag {tag!r} is not an unlock node tag")
        _require(c.get("unlock_marks", 0) == 0,
                 f"contract {c.get('id')} unlock_marks must be 0 (unlock tree owns gates)")


def card_class(card: dict) -> int:
    """卡牌职业：缺省/0 = 通用（C3 §1 口述为「0=中立」），1 = 剑士专属，2 = 游侠专属。"""
    return int(card.get("class", 0))


def card_pools(game: dict, class_id: int = 1) -> dict[int, list[dict]]:
    """按稀有度分池，并按职业过滤（C3 D12 / PR-0 冻结）。

    通用卡（无 class 或 class=0）进所有职业池；专属卡（class==class_id）只进本职业池。
    因此剑士池排除 class=2，游侠池排除 class=1（draft/check 保留 class 条件作双保险）。
    """
    pools: dict[int, list[dict]] = {1: [], 2: [], 3: []}
    for card in sorted(game["cards"], key=lambda c: c["id"]):
        if card_class(card) not in (0, class_id):
            continue
        pools[RARITY[card["rarity"]]["idx"]].append(card)
    return pools


def draft_rows(game: dict) -> list[tuple[str, int | None, list[float]]]:
    """(mode, act or None, weights) rows in deterministic order for drafting."""
    out = []
    weights = game["draft"]["weights"]
    # start
    rows = weights["start"]
    if "default" in rows:
        out.append(("start", None, rows["default"]))
    for act in range(1, game["max_acts"] + 1):
        if str(act) in rows:
            out.append(("start", act, rows[str(act)]))
    for mode_number, mode in ((1, "normal"), (2, "boss")):
        for act in range(1, game["max_acts"] + 1):
            out.append((mode, act, weights[mode][str(act)]))
    return out


def conditional_chances(weights: list[float]) -> list[tuple[int, float | None]]:
    """For weights [w1,w2,w3] return [(rarity_idx, chance|None), ...].

    chance is the conditional probability of choosing this rarity given all
    earlier positive-weight rarities failed; None means unconditional final pick.
    Zero-weight rarities are skipped. This is the same math the generator uses.
    """
    positive = [i for i, w in enumerate(weights, start=1) if w > 0]
    out: list[tuple[int, float | None]] = []
    remaining = sum(weights)
    for idx in positive:
        w = weights[idx - 1]
        if remaining - w <= 1e-12:
            out.append((idx, None))
            break
        out.append((idx, w / remaining))
        remaining -= w
    return out


# --------------------------------------------------------------------------- generated content builders

class Builder:
    def __init__(self, game: dict) -> None:
        self.game = game
        self.pack = Pack()
        self.cards = sorted(game["cards"], key=lambda c: c["id"])
        self.card_by_id = {c["id"]: c for c in self.cards}
        self.card_by_key = {c["key"]: c for c in self.cards}
        self.bosses = sorted(game["bosses"], key=lambda b: b["id"])
        self.boss_by_id = {b["id"]: b for b in self.bosses}
        self.class_by_id = {c["id"]: c for c in game["classes"]}
        self.skill_by_id = {s["id"]: s for s in game["skills"]}
        self.max_acts = game["max_acts"]
        self.stages = game["stages_per_act"]
        self.arena = game["arena"]
        self.player = game["player"]
        self.synergies = game.get("synergies", [])
        self.synergy_by_id = {s["id"]: s for s in self.synergies}
        self.synergy_index = {s["id"]: i for i, s in enumerate(self.synergies, start=1)}
        self.affixes = game.get("affixes", {})
        self.behaviors = game.get("behaviors", [])
        self.behavior_by_key = {b["key"]: b for b in self.behaviors}
        self._elite_spawn_built: set[str] = set()
        self.relics = sorted(game.get("relics", []), key=lambda r: r["id"])
        self.relic_by_id = {r["id"]: r for r in self.relics}
        self.routes = game.get("routes", {"slots": 3, "attempts": 8, "nodes": []})
        self.route_nodes = sorted(self.routes.get("nodes", []), key=lambda n: n["id"])
        self.node_by_id = {n["id"]: n for n in self.route_nodes}
        self.events = sorted(game.get("events", []), key=lambda e: e["id"])
        self.shop = game.get("shop", {})
        self.stele_pool: dict = {}
        self.echo_ctx: dict = {}
        self.verb_ctx: dict = {}
        self.world = game.get("world", {"rooms": {}, "spawn_points": [], "boss_spawn": [13, 1, 20]})
        self.room_order = list(gen_world.ROOM_ORDER)
        self.room_index = {name: i for i, name in enumerate(self.room_order)}
        self.stage_names = self._stage_names()

    def room_center(self, name: str) -> tuple[float, float, float]:
        x, y, z = self.world["rooms"][name]
        return x + 13.5, y + 1, z + 13.5

    def room_point(self, name: str, rel: list[float]) -> list[float]:
        x, y, z = self.world["rooms"][name]
        return [x + rel[0], y + rel[1], z + rel[2]]

    def arrow_entry(self) -> dict | None:
        for cls in self.game["classes"]:
            for entry in cls["kit"]:
                if entry["item"] == "minecraft:arrow":
                    return entry
        return None

    def arrow_item(self) -> str:
        entry = self.arrow_entry()
        if entry is None:
            raise ConfigError("an arrow entry in a class kit is required for arrow rewards")
        return self.item_with_nbt(entry)

    def synergy_cond(self, synergy_id: str, invert: bool = False) -> str:
        idx = self.synergy_index[synergy_id]
        return f"unless score #run ab_syn{idx} matches 1" if invert else f"if score #run ab_syn{idx} matches 1"

    def active_synergy_flags(self, effect_key: str) -> list[tuple[str, str, float]]:
        """Return [(synergy_id, cond, value)] for synergies that carry effect_key."""
        out = []
        for syn in self.synergies:
            val = syn.get("effects", {}).get(effect_key)
            if val:
                out.append((syn["id"], self.synergy_cond(syn["id"]), float(val)))
        return out

    def resolved_enemy(self, e: dict) -> dict:
        """Apply affix modifiers to a bestiary/boss-shaped dict (pure, no mutation)."""
        out = dict(e)
        out["effects"] = [dict(x) for x in e.get("effects", [])]
        affix_ids = list(e.get("affixes") or [])
        if not affix_ids:
            return out
        prefixes = []
        hp = float(e["hp"])
        atk = float(e.get("atk", 2))
        speed = float(e["speed"])
        armor = float(e.get("armor", 0))
        kbr = float(e.get("kbr", 0))
        for aid in affix_ids:
            aff = self.affixes[aid]
            prefixes.append(aff.get("prefix", aff["name"]))
            hp *= float(aff.get("hp_mult", 1.0))
            atk += float(aff.get("atk_add", 0))
            speed *= float(aff.get("speed_mult", 1.0))
            armor += float(aff.get("armor_add", 0))
            kbr += float(aff.get("kbr_add", 0))
            out["effects"].extend(dict(x) for x in aff.get("effects", []))
        merged: dict[str, dict] = {}
        for eff in out["effects"]:
            prev = merged.get(eff["id"])
            if prev is None or int(eff.get("amp", 0)) > int(prev.get("amp", 0)):
                merged[eff["id"]] = eff
        out["effects"] = list(merged.values())
        out["hp"] = round(hp, 3)
        out["atk"] = round(atk, 3)
        out["speed"] = round(speed, 4)
        out["armor"] = round(armor, 3)
        out["kbr"] = round(min(1.0, kbr), 3)
        out["name"] = "·".join(prefixes + [e["name"]])
        out["affix_ids"] = affix_ids
        return out

    # ----- common helpers

    def _stage_names(self) -> dict[tuple[int, int], dict]:
        out: dict[tuple[int, int], dict] = {}
        for act in self.game["acts"]:
            for s in ("1", "2"):
                out[(act["id"], int(s))] = act["stages"][s]
        return out

    def boss_rows_for_act(self, act_id: int) -> list[dict]:
        return [b for b in self.bosses if b["act"] == act_id]

    def pred_file(self, name: str, chance: float) -> None:
        self.pack.pred(name, chance)

    def summon_line(self, enemy: dict, point: list[float], boss: bool = False, extra_tags: list[str] | None = None) -> str:
        return (f"execute in minecraft:overworld run summon minecraft:{enemy['mob']} "
                f"{crowd(point[0])} {crowd(point[1])} {crowd(point[2])} {self.enemy_nbt(enemy, boss=boss, extra_tags=extra_tags)}")

    def enemy_nbt(self, e: dict, boss: bool = False, extra_tags: list[str] | None = None) -> str:
        affix_ids = list(e.get("affixes") or [])
        e = self.resolved_enemy(e)
        tags = ["ab_enemy"]
        if e.get("elite"):
            tags.append("ab_elite")
        if boss:
            tags.append("ab_boss")
        kind = e.get("_key")
        if kind:
            tags.append(f"ab_kind_{kind}")
        # C3 §5：词缀实体 tag（分裂/荆棘驱动 affix/* 函数）
        for aid in affix_ids:
            tags.append(f"aff_{aid}")
        # C3 §6：bestiary 行为统一用 beh_<key> 实体 tag 驱动扫描
        for bkey in e.get("behaviors", []):
            tags.append(f"beh_{bkey}")
        if extra_tags:
            tags.extend(extra_tags)
        # 去重并保持顺序
        seen_tags: set[str] = set()
        tags = [t for t in tags if not (t in seen_tags or seen_tags.add(t))]
        name_color = e.get("color") or ("red" if boss else ("gold" if e.get("elite") else "white"))
        name_json = J({"text": e["name"], "color": name_color, "italic": False})
        hp = e["hp"]
        parts = [
            "Tags:[" + ",".join(J(t) for t in tags) + "]",
            "PersistenceRequired:1b",
            "CustomName:" + snbt_string(name_json),
            f"Health:{round(hp, 3)}f",
            "Attributes:[" + ",".join([
                f'{{Name:"generic.max_health",Base:{hp}d}}',
                f'{{Name:"generic.attack_damage",Base:{e.get("atk", 2)}d}}',
                f'{{Name:"generic.movement_speed",Base:{e["speed"]}d}}',
                f'{{Name:"generic.armor",Base:{e.get("armor", 0)}d}}',
                f'{{Name:"generic.knockback_resistance",Base:{e.get("kbr", 0)}d}}',
                f'{{Name:"generic.follow_range",Base:48d}}',
            ]) + "]",
            "HandDropChances:[0.0f,0.0f]",
            "ArmorDropChances:[0.0f,0.0f,0.0f,0.0f]",
            'DeathLootTable:"minecraft:empty"',
        ]
        hand = e.get("hand")
        offhand = e.get("offhand")
        if hand or offhand:
            main = f'{{id:"{hand}",Count:1b}}' if hand else "{}"
            off = f'{{id:"{offhand}",Count:1b}}' if offhand else "{}"
            parts.append(f"HandItems:[{main},{off}]")
        armor_keys = [("head", "armor.head"), ("chest", "armor.chest"), ("legs", "armor.legs"), ("feet", "armor.feet")]
        if any(k in e for k in ("head", "chest", "legs", "feet")):
            # NBT ArmorItems order is feet, legs, chest, head.
            items = []
            for k in ("feet", "legs", "chest", "head"):
                items.append(f'{{id:"{e[k]}",Count:1b}}' if e.get(k) else "{}")
            parts.append("ArmorItems:[" + ",".join(items) + "]")
        if e.get("size") is not None:
            parts.append(f"Size:{int(e['size'])}")
        if e.get("effects"):
            eff_parts = []
            for eff in e["effects"]:
                eff_parts.append(f"{{Id:{EFFECT_IDS[eff['id']]}b,Amplifier:{int(eff.get('amp', 0))}b,"
                                 f"Duration:{int(eff.get('duration', 999999))},ShowParticles:0b,ShowIcon:1b}}")
            parts.append("ActiveEffects:[" + ",".join(eff_parts) + "]")
        return "{" + ",".join(parts) + "}"

    def boss_as_enemy(self, boss: dict) -> dict:
        """Boss dict flattened into the enemy shape used by enemy_nbt."""
        return {
            "mob": boss["mob"], "name": boss["name"], "hp": boss["hp"], "atk": boss["atk"],
            "speed": boss["speed"], "armor": boss.get("armor", 0), "kbr": boss.get("kbr", 0),
            "hand": boss.get("hand"), "offhand": boss.get("offhand"),
            "effects": boss.get("effects", []), "elite": False, "size": boss.get("size"),
            "color": boss.get("name_color", "red"), "_key": f"boss_{boss['id']}",
        }

    def enemy_variant(self, e: dict, hp_mult: float = 1.0, speed_mult: float = 1.0,
                      affix_ids: list[str] | None = None) -> dict:
        """Pure enemy copy with contract/affix stat multipliers applied before resolved_enemy."""
        out = dict(e)
        out["hp"] = round(float(e["hp"]) * hp_mult, 4)
        out["speed"] = round(float(e["speed"]) * speed_mult, 5)
        if affix_ids is not None:
            out["affixes"] = list(affix_ids)
        return out

    def _contract_summon_line(self, enemy: dict, point: list[float] | None,
                              cond: str, boss: bool = False) -> str:
        if point is None:
            coord = "~ ~ ~"
        else:
            coord = f"{crowd(point[0])} {crowd(point[1])} {crowd(point[2])}"
        nbt = self.enemy_nbt(enemy, boss=boss)
        prefix = f"execute in minecraft:overworld {cond} run " if cond else "execute in minecraft:overworld run "
        return f"{prefix}summon minecraft:{enemy['mob']} {coord} {nbt}"

    def elite_spawn_fn(self, key: str) -> str:
        """Generate spawn/elite/<key>: random 1 affix (contract 4: 2 distinct) + contract 1/2 stats.

        Called with `execute in minecraft:overworld positioned <x> <y> <z> run function ...`.
        """
        p = self.pack
        if key in self._elite_spawn_built:
            return f"spawn/elite/{key}"
        self._elite_spawn_built.add(key)
        base = self.game["bestiary"][key]
        base = dict(base)
        base["_key"] = key
        affix_ids = list(self.affixes.keys())
        n = len(affix_ids)
        lines: list[str] = []
        # 随机第一词缀（均匀 1/n）
        lines += ["scoreboard players set #aff1 ab_tmp 0", "scoreboard players set #aff2 ab_tmp 0",
                  "scoreboard players set #affd ab_tmp 0"]
        for idx, chance in conditional_chances([1.0] * n):
            if chance is None:
                lines.append(f"execute if score #aff1 ab_tmp matches 0 run scoreboard players set #aff1 ab_tmp {idx}")
            else:
                pred = f"affix/roll/a{idx}"
                self.pred_file(pred, chance)
                lines.append(f"execute if score #aff1 ab_tmp matches 0 if predicate abyss:{pred} "
                             f"run scoreboard players set #aff1 ab_tmp {idx}")
        # 契约·猎杀（4）：第二词缀；否则 #aff2 保持 0
        lines.append("execute if score #run ab_contract matches 4 run function abyss:affix/roll_second")
        roll_second = ["scoreboard players set #affd ab_tmp 0"]
        for idx, chance in conditional_chances([1.0] * (n - 1)):
            if chance is None:
                roll_second.append(f"execute if score #affd ab_tmp matches 0 run scoreboard players set #affd ab_tmp {idx}")
            else:
                pred = f"affix/roll/d{idx}"
                self.pred_file(pred, chance)
                roll_second.append(f"execute if score #affd ab_tmp matches 0 if predicate abyss:{pred} "
                                   f"run scoreboard players set #affd ab_tmp {idx}")
        roll_second += [
            "scoreboard players operation #aff2 ab_tmp = #aff1 ab_tmp",
            "scoreboard players operation #aff2 ab_tmp += #affd ab_tmp",
            f"execute if score #aff2 ab_tmp matches {n + 1}.. run scoreboard players remove #aff2 ab_tmp {n}",
        ]
        p.fn("affix/roll_second", *roll_second)

        def nbt_for(aids: list[str], hp_mult: float = 1.0, speed_mult: float = 1.0) -> str:
            var = self.enemy_variant(base, hp_mult=hp_mult, speed_mult=speed_mult, affix_ids=aids)
            return self.enemy_nbt(var)

        # 默认 / 契约 1（移速×1.3）/ 契约 2（生命×1.25）：各 1 条词缀
        for a1 in range(1, n + 1):
            aid = affix_ids[a1 - 1]
            lines.append(
                f"execute unless score #run ab_contract matches 1 unless score #run ab_contract matches 2 "
                f"unless score #run ab_contract matches 4 if score #aff1 ab_tmp matches {a1} "
                f"run summon minecraft:{base['mob']} ~ ~ ~ {nbt_for([aid])}")
            lines.append(
                f"execute if score #run ab_contract matches 1 if score #aff1 ab_tmp matches {a1} "
                f"run summon minecraft:{base['mob']} ~ ~ ~ {nbt_for([aid], speed_mult=1.3)}")
            lines.append(
                f"execute if score #run ab_contract matches 2 if score #aff1 ab_tmp matches {a1} "
                f"run summon minecraft:{base['mob']} ~ ~ ~ {nbt_for([aid], hp_mult=1.25)}")
        # 契约·猎杀（4）：两条不重复词缀
        for a1 in range(1, n + 1):
            for a2 in range(1, n + 1):
                if a1 == a2:
                    continue
                aids = [affix_ids[a1 - 1], affix_ids[a2 - 1]]
                lines.append(
                    f"execute if score #run ab_contract matches 4 if score #aff1 ab_tmp matches {a1} "
                    f"if score #aff2 ab_tmp matches {a2} run summon minecraft:{base['mob']} ~ ~ ~ {nbt_for(aids)}")
        p.fn(f"spawn/elite/{key}", *lines)
        return f"spawn/elite/{key}"

    def spawn_group_lines(self, group: dict, start_point_index: int = 0,
                          room: str | None = None) -> tuple[list[str], int]:
        """Spawn one wave group (bestiary refs + count). Returns lines and next point index.

        With ``room`` set the spawn points are the room-local ``world.spawn_points``.
        契约钩子：1 薄暮移速×1.3；2 丰饶生命×1.25；4 猎杀精英词缀+1；8 增援每波每敌种 count+1。
        """
        key = group["enemy"]
        enemy = dict(self.game["bestiary"][key])
        enemy["_key"] = key
        lines: list[str] = []
        base_count = int(group.get("count", 1))
        # 契约·增援（8）：多 1 只（即使未选契约 8 也预留一个点位，保证同组点位分配稳定）
        total = base_count + 1
        points = self.arena["spawn_points"] if room is None else self.world["spawn_points"]
        idx = start_point_index
        is_elite = bool(enemy.get("elite"))
        elite_fn = self.elite_spawn_fn(key) if is_elite else ""
        for i in range(total):
            point = points[idx % len(points)]
            if room is not None:
                point = self.room_point(room, point)
            if is_elite:
                cond8 = "if score #run ab_contract matches 8"
                pos = f"{crowd(point[0])} {crowd(point[1])} {crowd(point[2])}"
                if i < base_count:
                    lines.append(f"execute in minecraft:overworld positioned {pos} "
                                 f"unless score #run ab_contract matches 8 run function abyss:{elite_fn}")
                    lines.append(f"execute in minecraft:overworld positioned {pos} "
                                 f"{cond8} run function abyss:{elite_fn}")
                else:
                    lines.append(f"execute in minecraft:overworld positioned {pos} "
                                 f"{cond8} run function abyss:{elite_fn}")
            else:
                base_line = self._contract_summon_line(
                    enemy, point,
                    "unless score #run ab_contract matches 1 unless score #run ab_contract matches 2 "
                    "unless score #run ab_contract matches 8")
                speed_line = self._contract_summon_line(
                    self.enemy_variant(enemy, speed_mult=1.3), point,
                    "if score #run ab_contract matches 1")
                hp_line = self._contract_summon_line(
                    self.enemy_variant(enemy, hp_mult=1.25), point,
                    "if score #run ab_contract matches 2")
                c8_line = self._contract_summon_line(
                    enemy, point, "if score #run ab_contract matches 8")
                if i < base_count:
                    lines += [base_line, speed_line, hp_line, c8_line]
                else:
                    lines.append(c8_line)
            idx += 1
        return lines, idx

    # ----- objectives / load / tick

    def build_load(self) -> None:
        p = self.pack
        specs = objective_specs(self.game)
        for name, criteria in specs:
            p.fn("load", f"scoreboard objectives add {name} {criteria}")
        p.fn("load", f"scoreboard objectives modify ab_marks displayname {J(text('深渊印记', 'light_purple', bold=True))}")
        p.fn("load", f"scoreboard objectives add ab_hud dummy {J(text('悬赏深渊', 'gold', bold=True))}")
        p.fn("load", "scoreboard objectives setdisplay sidebar")
        # bossbar: add then configure; add errors harmlessly when the bar already exists after /reload
        p.fn("load", f"bossbar add abyss:boss {J(text('悬赏深渊', 'gold', bold=True))}")
        p.fn("load", "bossbar set abyss:boss color purple")
        p.fn("load", "bossbar set abyss:boss style notched_20")
        p.fn("load", "bossbar set abyss:boss max 100")
        fl = self.arena["forceload"]
        p.fn("load", "execute in minecraft:overworld run forceload add "
                     f"{fl['x1']} {fl['z1']} {fl['x2']} {fl['z2']}")
        world = self.game["world"]
        sx, _sy, sz = world["room_size"]
        for name, origin in world["rooms"].items():
            x, z = origin[0], origin[2]
            x2 = ((x + sx - 1) >> 4) * 16 + 15
            z2 = ((z + sz - 1) >> 4) * 16 + 15
            p.fn("load", "execute in minecraft:overworld run forceload add "
                         f"{x} {z} {x2} {z2}")
        # zero-init #run state without clobbering a run that is active across /reload
        for obj in STATE_OBJECTIVES:
            p.fn("load", f"scoreboard players add #run {obj} 0")
        # C4 W4：#daily 全局 objective 缺省 0（只 add 0，不写默认日期；daily/ensure 回退 20261229）
        p.fn("load", "scoreboard players add #daily ab_day 0",
                     "scoreboard players add #daily ab_daily_pending 0")
        # C3-3 游侠：弓/弩计次差值记忆（#shot_prev/#bolt_prev）与回风匣每波补箭旗标（#refill17）
        p.fn("load", "scoreboard players add #shot_prev ab_shot 0",
                     "scoreboard players add #bolt_prev ab_bolt 0",
                     "scoreboard players add #refill17 ab_relic17 0")
        for card in self.cards:
            p.fn("load", f"scoreboard players add #run ab_lv{card['id']} 0")
        # B2 碑林：档案分数用 add 0 零初始化（/reload 不覆盖已有碑林）；静默刻碑检查；重绘碑文
        p.fn("load", "scoreboard players add #run ab_head 0", "scoreboard players add #run ab_last_stele 0")
        for slot in range(1, 13):
            p.fn("load", f"scoreboard players add #st{slot} ab_stele 0")
        p.fn("load", "scoreboard players add #st_sel ab_stele 0",
             "scoreboard players add #st_read ab_stele 0", "scoreboard players add #st_mode ab_stele 0")
        p.fn("load", "execute if score #run ab_phase matches 1..7 unless entity @a[tag=ab_owner] run function abyss:stele/quiet")
        p.fn("load", "execute if score #run ab_phase matches 8 unless entity @a[tag=ab_owner] run function abyss:stele/quiet")
        # 区块加载竞态（2026-12-29 实测）：load / schedule 2t 执行时，营地 forceload 区块的实体尚未
        # 载入世界（约 Done 后 2~3 秒才可见）；此时 kill @e 看不到存档里的旧碑文实体，summon 却照常
        # 入队，旧实体随后载入 → 碑文叠加成 3 份（12 槽时 72 个展示实体）。所以 load 不直接重绘，
        # 只置 ab_paint_wait=1；tick 等 4 个角点命中箱（覆盖营地 4 个区块）都出现后再 paint_ready。
        p.fn("load", "scoreboard players set #run ab_paint_wait 1")
        # B3 三回响：档案分数零初始化（add 0，/reload 不覆盖已有回响：上一碑 pid、岔路痕数、灯计时/航点/周期）
        p.fn("load", *echo_ingame.load_lines())
        # B4 动词层：档案分数零初始化（add 0，/reload 不覆盖触层旗标）
        p.fn("load", *verb_ingame.load_lines())
        # B5 确认协议：档案分数零初始化（add 0，/reload 不覆盖词与翻面状态）
        p.fn("load", *confirm_ingame.load_lines())
        # B10 投词祭坛：档案分数零初始化（add 0，/reload 不覆盖磨损碑名与长出的一寸）
        p.fn("load", *word_altar_ingame.load_lines(self.game))
        p.fn("load", f"say {self.game['title']} {self.game['release']} loaded. Use /trigger ab_help set 1")

        p.fn("tick",
             "execute as @a at @s run function abyss:player/tick",
             "execute as @a[tag=ab_owner] at @s run function abyss:run/tick",
             "function abyss:stele/quiet_tick",
             "execute in minecraft:overworld if score #run ab_paint_wait matches 1"
             " if entity @e[type=minecraft:interaction,tag=ab_stele_int_1]"
             " if entity @e[type=minecraft:interaction,tag=ab_stele_int_4]"
             " if entity @e[type=minecraft:interaction,tag=ab_stele_int_8]"
             " if entity @e[type=minecraft:interaction,tag=ab_stele_int_12]"
             " run function abyss:stele/paint_ready",
             # B3 存在转向：游荡的灯按节律走点（必须排在 tick 里，随服务器 tick 推进）
             "function abyss:echo/tick",
             # B4 动词层：滑石站位检测（站上去才累计；离开清零）
             "function abyss:verb/tick")

    def build_arena(self) -> None:
        p = self.pack
        a = self.arena
        cx, cz = a["block_x"], a["block_z"]
        r = a["floor_radius"]
        x1, x2 = cx - r, cx + r
        z1, z2 = cz - r, cz + r
        y = a["block_y"]
        wb, cy = a["wall_bottom"], a["ceiling_y"]
        p.fn("arena/ensure",
             "execute in minecraft:overworld unless block "
             f"{x1} {wb} {z1} minecraft:barrier run function abyss:arena/build")
        b = [
            f"execute in minecraft:overworld run fill {x1} {y} {z1} {x2} {y} {z2} {a['floor_block']}",
            # obsidian border at floor level
            f"execute in minecraft:overworld run fill {x1} {y} {z1} {x2} {y} {z1} {a['border_block']}",
            f"execute in minecraft:overworld run fill {x1} {y} {z2} {x2} {y} {z2} {a['border_block']}",
            f"execute in minecraft:overworld run fill {x1} {y} {z1 + 1} {x1} {y} {z2 - 1} {a['border_block']}",
            f"execute in minecraft:overworld run fill {x2} {y} {z1 + 1} {x2} {y} {z2 - 1} {a['border_block']}",
        ]
        ph = a["pillar_height"]
        for px, py, pz in a["pillars"]:
            b.append(f"execute in minecraft:overworld run fill {px} {py} {pz} {px} {py + ph - 1} {pz} {a['pillar_block']}")
            b.append(f"execute in minecraft:overworld run setblock {px} {py + ph} {pz} {a['lamp_block']} replace")
        for lx, ly, lz in a["floor_lamps"]:
            b.append(f"execute in minecraft:overworld run setblock {lx} {ly} {lz} {a['lamp_block']} replace")
        # Invisible barrier walls + an OPAQUE roof.  The roof must block skylight:
        # with a barrier/transparent ceiling, zombies and skeletons burn at noon
        # and a wave can wipe itself while the player is still reading the draft.
        for z in (z1, z2):
            b.append(f"execute in minecraft:overworld run fill {x1} {wb} {z} {x2} {cy} {z} minecraft:barrier")
        for x in (x1, x2):
            b.append(f"execute in minecraft:overworld run fill {x} {wb} {z1 + 1} {x} {cy} {z2 - 1} minecraft:barrier")
        b.append(f"execute in minecraft:overworld run fill {x1} {cy} {z1} {x2} {cy} {z2} minecraft:polished_blackstone")
        b.append(f"execute in minecraft:overworld run forceload add "
                 f"{a['forceload']['x1']} {a['forceload']['z1']} {a['forceload']['x2']} {a['forceload']['z2']}")
        p.fn("arena/build", *b)

    # ----- kit helpers

    def item_nbt(self, entry: dict) -> str:
        item = entry["item"]
        nbt = entry.get("nbt", {}) or {}
        parts = ["abyss_kit:1b"]
        name = entry.get("name") or DEFAULT_KIT_NAMES.get(item, "悬赏补给")
        color = entry.get("color") or DEFAULT_KIT_COLORS.get(item, "white")
        display = [f"Name:{snbt_string(J({'text': name, 'color': color, 'italic': False}))}"]
        lore = entry.get("lore") or []
        if lore:
            display.append("Lore:[" + ",".join(snbt_string(J({"text": l, "color": "gray", "italic": False}))
                                               for l in lore) + "]")
        parts.append("display:{" + ",".join(display) + "}")
        if nbt.get("unbreakable"):
            parts.append("Unbreakable:1b")
        ench = nbt.get("enchant") or {}
        if ench:
            e_items = []
            for key, level in ench.items():
                full = key if ":" in key else f"minecraft:{key}"
                e_items.append(f'{{id:{J(full)},lvl:{int(level)}}}')
            parts.append("Enchantments:[" + ",".join(e_items) + "]")
        extra = nbt.get("extra")
        if extra:
            parts.append(extra.strip().strip("{}"))
        return "{" + ",".join(parts) + "}"

    def item_with_nbt(self, entry: dict) -> str:
        return entry["item"] + self.item_nbt(entry)

    def build_kits(self) -> None:
        p = self.pack
        # clear_kit removes every class kit item variant (full NBT match).
        clear_variants: list[str] = []
        for cls in sorted(self.game["classes"], key=lambda c: c["id"]):
            # Snapshot occupancy of every target slot BEFORE giving anything.
            # (Checking again after "item replace" would see our own item and
            #  hand out a duplicate through "give" every time.)
            flags: list[tuple[str, dict, str, int]] = []
            snapshot: list[str] = []
            for idx, entry in enumerate(cls["kit"]):
                inv_id = SLOT_IDS[entry["slot"]]
                slot_ref = f"{{Slot:{inv_id}b}}"
                flag = f"#k{idx}"
                snapshot.append(f"scoreboard players set {flag} ab_tmp 0")
                snapshot.append(f"execute if data entity @s Inventory[{slot_ref}] run scoreboard players set {flag} ab_tmp 1")
                item = self.item_with_nbt(entry)
                flags.append((flag, entry, item, int(entry.get("count", 1))))
            lines = list(snapshot)
            for flag, entry, item, count in flags:
                count_arg = f" {count}" if count > 1 else ""
                lines.append(f"execute if score {flag} ab_tmp matches 0 run "
                             f"item replace entity @s {entry['slot']} with {item}{count_arg}")
                lines.append(f"execute if score {flag} ab_tmp matches 1 run give @s {item} {count}")
                clear_variants.append(item)
            p.fn(f"kit/{cls['key']}", *lines)
        seen = []
        for item in clear_variants:
            if item not in seen:
                seen.append(item)
        p.fn("run/clear_kit", *[f"clear @s {item}" for item in seen])

    # ----- effects / cards

    def build_effects(self) -> None:
        p = self.pack
        lines = ["# Refresh passive card buffs; called after each card pick and wave start."]
        # tag totals = sum of owned card levels carrying each tag
        for tag in TAG_INFO:
            lines.append(f"scoreboard players set #run ab_tag_{tag} 0")
        for card in self.cards:
            for tag in card_tags(card):
                lines.append(f"scoreboard players operation #run ab_tag_{tag} += #run ab_lv{card['id']}")
        for i, syn in enumerate(self.synergies, start=1):
            lines += [
                f"scoreboard players set #run ab_syn{i} 0",
                f"execute if score #run ab_tag_{syn['tag']} matches {syn['threshold']}.. "
                f"run scoreboard players set #run ab_syn{i} 1",
            ]
        # max hp = base + bulwark + synergy bonuses (health boost amplifier follows the total)
        lines.append(f"scoreboard players set #run ab_maxhp {self.player['base_hp']}")
        if 2 in self.card_by_id:
            lines += [
                "scoreboard players set #t1 ab_tmp 4",
                "scoreboard players operation #t1 ab_tmp *= #run ab_lv2",
                "scoreboard players operation #run ab_maxhp += #t1 ab_tmp",
            ]
        for _, cond, val in self.active_synergy_flags("max_hp"):
            lines.append(f"execute {cond} run scoreboard players add #run ab_maxhp {int(val)}")
        for _, cond, val in self.relics_with("max_hp"):
            lines.append(f"execute {cond} run scoreboard players add #run ab_maxhp {int(val)}")
        # C3-2 契约·轻装（7）：最大生命 -6（与卡/遗物 max_hp 加法叠加，ab_maxhp 与属性同步）
        lines.append("execute if score #run ab_contract matches 7 run scoreboard players remove #run ab_maxhp 6")
        max_bonus = 4 * (self.card_by_id[2]["max_level"] if 2 in self.card_by_id else 0)
        max_bonus += sum(int(v) for _, _, v in self.active_synergy_flags("max_hp"))
        max_bonus += sum(int(v) for _, _, v in self.relics_with("max_hp"))
        max_units = max(0, max_bonus // 4)
        if max_units > 0:
            # health_boost 只按正向加成计算（轻装 -6 不改变加成单位数；基础最大生命由 contract/apply/7 设为 14）
            lines += [
                "scoreboard players set #t2 ab_tmp " + str(max_units),
            ]
            for amp in range(max_units):
                lines.append(
                    f"execute if score #t2 ab_tmp matches {amp + 1} run effect give @s minecraft:health_boost infinite {amp} true")
        # strength levels = rage + blood_pact + synergy strength
        strength_lines = ["scoreboard players set #t1 ab_tmp 0"]
        if 1 in self.card_by_id:
            strength_lines.append("scoreboard players operation #t1 ab_tmp += #run ab_lv1")
        if 17 in self.card_by_id:
            strength_lines.append("scoreboard players operation #t1 ab_tmp += #run ab_lv17")
        for _, cond, val in self.active_synergy_flags("strength"):
            strength_lines.append(f"execute {cond} run scoreboard players add #t1 ab_tmp {int(val)}")
        for _, cond, val in self.relics_with("strength"):
            strength_lines.append(f"execute {cond} run scoreboard players add #t1 ab_tmp {int(val)}")
        max_strength = (self.card_by_id[1]["max_level"] if 1 in self.card_by_id else 0)
        max_strength += (self.card_by_id[17]["max_level"] if 17 in self.card_by_id else 0)
        max_strength += sum(int(v) for _, _, v in self.active_synergy_flags("strength"))
        max_strength += sum(int(v) for _, _, v in self.relics_with("strength"))
        for total in range(1, max_strength + 1):
            strength_lines.append(
                f"execute if score #t1 ab_tmp matches {total} run effect give @s minecraft:strength infinite {total - 1} true")
        lines += strength_lines
        # card 3 iron skin
        for lvl in range(1, self.card_by_id[3]["max_level"] + 1):
            lines.append(f"execute if score #run ab_lv3 matches {lvl} run effect give @s minecraft:resistance infinite {lvl - 1} true")
        # card 4 swift
        for lvl in range(1, self.card_by_id[4]["max_level"] + 1):
            lines.append(f"execute if score #run ab_lv4 matches {lvl} run effect give @s minecraft:speed infinite {lvl - 1} true")
        p.fn("run/effects", *lines)

        # clear run-affected effects (start and end)
        p.fn("run/clear_run_effects",
             *[f"effect clear @s minecraft:{name}" for name in RUN_EFFECTS])

        arrow_entry = None
        for cls in self.game["classes"]:
            for entry in cls["kit"]:
                if entry["item"] == "minecraft:arrow":
                    arrow_entry = entry
                    break
            if arrow_entry:
                break
        if any(c["key"] == "quiver" for c in self.cards) and arrow_entry is None:
            raise ConfigError("quiver card requires an arrow entry in a class kit")

        for card in self.cards:
            cid = card["id"]
            key = card["key"]
            lines = [f"# card/{cid} {card['name']} ({key})"]
            if key == "bulwark":
                lines += [
                    f"scoreboard players add #run ab_lv{cid} 1",
                    "function abyss:run/effects",
                    "effect give @s minecraft:instant_health 1 0 true",
                ]
            elif key == "contract":
                lines += [
                    f"scoreboard players add #run ab_lv{cid} 1",
                    "scoreboard players add @s ab_gold 30",
                    "function abyss:run/effects",
                ]
            elif key == "phoenix":
                lines += [
                    f"scoreboard players add #run ab_lv{cid} 1",
                    "scoreboard players set #run ab_phx 0",
                    "function abyss:run/effects",
                ]
            elif key == "quiver":
                lines += [
                    f"scoreboard players add #run ab_lv{cid} 1",
                    f"give @s {self.item_with_nbt(arrow_entry)} 12",
                    "function abyss:run/effects",
                ]
            elif key == "keep_oath":
                # C3 守约（卡 43）：每幕一次低血抗性；选到时本幕计数清零
                lines += [
                    f"scoreboard players add #run ab_lv{cid} 1",
                    "scoreboard players set #run ab_lv15_act 0",
                    "function abyss:run/effects",
                ]
            elif key in ("rage", "iron_skin", "swift", "shock", "fountain", "greed",
                         "bloodthirst", "wave_guard", "resonance", "killstreak",
                         "finesse", "shock_master", "blood_pact", "last_stand",
                         "battle_trance", "war_drum", "echo_core", "overload_core",
                         "venom_wave", "glass_cannon", "scavenger", "arrow_cache",
                         "beast_slayer", "second_wind",
                         # C3-1 新卡：猎印/箭雨铭文/追猎铭文/续弦/猎风/踏风/逆鳞/穿云/鹰眼/回风铭文/连珠/长弦/百步/密雨/积宝
                         "hunt_mark", "rain_inscription", "stalk_inscription", "restring",
                         "hunt_wind", "wind_step", "reverse_scale", "pierce_cloud",
                         "eagle_eye", "gale_inscription", "volley", "long_string",
                         "hundred_steps", "dense_rain", "hoard"):
                lines += [f"scoreboard players add #run ab_lv{cid} 1", "function abyss:run/effects"]
            else:
                raise ConfigError(f"no effect code for card key {key!r}")
            p.fn(f"card/apply/{cid}", *lines)

        # generic draft apply dispatch
        apply_lines = []
        for card in self.cards:
            cid = card["id"]
            apply_lines.append(
                f"execute if score #card ab_tmp matches {cid} if score #run ab_lv{cid} matches ..{card['max_level'] - 1} "
                f"run function abyss:card/apply/{cid}")
        p.fn("draft/apply", *apply_lines)

        picked = []
        for card in self.cards:
            cid = card["id"]
            rc = RARITY[card["rarity"]]
            parts = [
                text("✦ 获得秘卷：", "gold", bold=True),
                text(card["name"], rc["color"], bold=True),
                text(f" [{rc['label']}] ", "gray"),
                text("— " + card["desc"], "gray"),
            ]
            picked.append(f"execute if score #card ab_tmp matches {cid} run " + tellraw("@s", *parts))
        picked.append("playsound minecraft:entity.player.levelup master @s ~ ~ ~ 0.5 1.4")
        picked.append("playsound bounty_abyss:sfx_card_pick master @s ~ ~ ~ 0.8 1.1")
        p.fn("draft/picked", *picked)

    # ----- hooks / death / phoenix

    def build_hooks(self) -> None:
        p = self.pack
        p.fn(
            "run/on_kills",
            "scoreboard players operation #run ab_kills += #delta ab_tmp",
            "execute if score #run ab_lv8 matches 1.. run scoreboard players operation #run ab_blood += #delta ab_tmp",
            "execute if score #run ab_lv8 matches 1.. run function abyss:run/blood_tick",
            "execute if score #run ab_lv8 matches 1.. run function abyss:run/blood_tick",
            "execute if score #run ab_lv8 matches 1.. run function abyss:run/blood_tick",
            # battle trance (card 19): short speed burst on every kill
            "execute if score #run ab_lv19 matches 1 run effect give @s minecraft:speed 3 0 true",
            "execute if score #run ab_lv19 matches 2 run effect give @s minecraft:speed 4 1 true",
            *[f"execute if score #run ab_relic{r['id']} matches 1 run function abyss:relic/kill_heal_{r['id']}"
              for r in self.relics if "kill_heal" in r.get("effects", {})],
            # C3-1 猎获袋/回风匣：击杀金币与游侠箭矢（每 N 杀）
            *[f"execute if score #run ab_relic{r['id']} matches 1 run function abyss:relic/kill_gold_{r['id']}"
              for r in self.relics if "kill_gold" in r.get("effects", {})],
            *[f"execute if score #run ab_relic{r['id']} matches 1 run function abyss:relic/kill_arrows_{r['id']}"
              for r in self.relics if "kill_arrows" in r.get("effects", {})],
            # C3-3 游侠：续弦（卡 32）回箭、猎风（卡 33）追猎箭冷却减免（仅游侠生效，只追加本段）
            "execute if score #run ab_class matches 2 if score #run ab_lv32 matches 1.. run function abyss:ranger/on_kill",
            "execute if score #run ab_class matches 2 if score #run ab_lv33 matches 1.. run function abyss:ranger/hunt_wind",
            # C3-2 契约·贪利（10）：每击杀 +1 金（含同 tick 多杀与分裂子体；#delta = 本 tick 击杀数）
            "execute if score #run ab_contract matches 10 run scoreboard players operation @s ab_gold += #delta ab_tmp",
            "execute if score #run ab_contract matches 10 run scoreboard players operation #run ab_gold_total += #delta ab_tmp",
        )
        p.fn(
            "run/blood_tick",
            "execute if score #run ab_lv8 matches 2 if score #run ab_blood matches 3.. run function abyss:run/blood_heal_3",
            "execute if score #run ab_lv8 matches 1 if score #run ab_blood matches 4.. run function abyss:run/blood_heal_4",
        )
        for threshold in (3, 4):
            p.fn(
                f"run/blood_heal_{threshold}",
                f"scoreboard players remove #run ab_blood {threshold}",
                "effect give @s minecraft:instant_health 1 0 true",
                "execute at @s run particle minecraft:heart ~ ~1.2 ~ 0.4 0.4 0.4 0.02 8 normal",
            )
        # phoenix check reads fresh health; triggers at or below half of max HP
        p.fn(
            "run/phoenix_check",
            "scoreboard players set #h ab_tmp 0",
            "execute store result score #h ab_tmp run data get entity @s Health 1",
            "scoreboard players set #t1 ab_tmp 1",
            "scoreboard players operation #t1 ab_tmp *= #run ab_maxhp",
            "scoreboard players set #t2 ab_tmp 2",
            "scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp",
            "execute if score #run ab_lv11 matches 1.. if score #run ab_phx matches 0 if score #h ab_tmp matches 1.. "
            "if score #h ab_tmp <= #t1 ab_tmp run function abyss:run/phoenix",
        )
        p.fn(
            "run/phoenix",
            "scoreboard players set #run ab_phx 1",
            "effect give @s minecraft:instant_health 1 1 true",
            "effect give @s minecraft:absorption 6 1 true",
            "effect give @s minecraft:resistance 3 0 true",
            "execute at @s run particle minecraft:totem_of_undying ~ ~1 ~ 0.4 0.6 0.4 0.1 60 normal",
            "playsound minecraft:item.totem.use master @s ~ ~ ~ 0.9 1.0",
            "title @s actionbar " + J([text("不死鸟之羽燃起！", "gold", bold=True), text("  回复 8 生命 · 吸收 II 6 秒 · 抗性 I 3 秒", "yellow")]),
        )
        # C3 守约（卡 43）：每幕一次，生命首次不高于一半时获得抗性提升 I 4/6 秒（ab_lv15_act 防重）。
        p.fn(
            "run/keep_oath_check",
            "scoreboard players set #h ab_tmp 0",
            "execute store result score #h ab_tmp run data get entity @s Health 1",
            "scoreboard players set #t1 ab_tmp 1",
            "scoreboard players operation #t1 ab_tmp *= #run ab_maxhp",
            "scoreboard players set #t2 ab_tmp 2",
            "scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp",
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run function abyss:run/keep_oath",
        )
        p.fn(
            "run/keep_oath",
            "scoreboard players set #run ab_lv15_act 1",
            "execute if score #run ab_lv43 matches 2 run effect give @s minecraft:resistance 6 0 true",
            "execute if score #run ab_lv43 matches 1 run effect give @s minecraft:resistance 4 0 true",
            "execute at @s run particle minecraft:totem_of_undying ~ ~1 ~ 0.4 0.6 0.4 0.1 24 normal",
            "title @s actionbar " + J([text("守约", "gold", bold=True), text("  抗性提升 I", "yellow")]),
        )
        # C4 W2 N6 复燃之羽：每局一次，生命首次 ≤25% 时回 8 生命 + 吸收 II 6 秒（照 run/phoenix_check/run/phoenix）
        p.fn(
            "run/revive_check",
            "scoreboard players set #h ab_tmp 0",
            "execute store result score #h ab_tmp run data get entity @s Health 1",
            "scoreboard players set #t1 ab_tmp 1",
            "scoreboard players operation #t1 ab_tmp *= #run ab_maxhp",
            "scoreboard players set #t2 ab_tmp 4",
            "scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp",
            "execute if score #run ab_revive_used matches 0 if score #h ab_tmp matches 1.. "
            "if score #h ab_tmp <= #t1 ab_tmp run function abyss:run/revive",
        )
        p.fn(
            "run/revive",
            "scoreboard players set #run ab_revive_used 1",
            "effect give @s minecraft:instant_health 1 1 true",
            "effect give @s minecraft:absorption 6 1 true",
            "execute at @s run particle minecraft:totem_of_undying ~ ~1 ~ 0.4 0.6 0.4 0.1 60 normal",
            "playsound minecraft:item.totem.use master @s ~ ~ ~ 0.9 1.0",
            "title @s actionbar " + J([text("复燃之羽燃起！", "gold", bold=True), text("  回复 8 生命 · 吸收 II 6 秒", "yellow")]),
        )
        # Death detect: runs only when deaths changed.
        p.fn(
            "run/death_detect",
            "scoreboard players operation @s ab_death_seen = @s ab_deaths",
            "execute if score #run ab_phase matches 1..7 run function abyss:run/on_death",
        )
        p.fn(
            "run/on_death",
            "scoreboard players set #run ab_phase 8",
            "execute in minecraft:overworld run kill @e[tag=ab_enemy]",
            "execute in minecraft:overworld run kill @e[tag=ab_anchor]",
            "execute in minecraft:overworld run kill @e[type=item,x=1840,y=245,z=1870,dx=300,dy=25,dz=250]",
            "bossbar set abyss:boss visible false",
            "scoreboard players set #run ab_cooldown 0",
        )
        p.fn(
            "run/tick_respawn",
            "scoreboard players set #h ab_tmp 0",
            "execute store result score #h ab_tmp run data get entity @s Health 1",
            "execute if score #h ab_tmp matches 1.. run function abyss:finish/defeat",
        )

    # ----- C3-2 contracts / shared mark & relic helpers

    def build_contracts(self) -> None:
        p = self.pack
        # 契约·apply：0 = 无操作；1..10 分派（钩子读取 #run ab_contract matches <id>）
        dispatch = ["# C3-2 contract/apply：按本局契约 id 应用一次性效果（0 = 无操作）"]
        for cid in range(1, 11):
            dispatch.append(f"execute if score #run ab_contract matches {cid} run function abyss:contract/apply/{cid}")
        p.fn("contract/apply", *dispatch)
        notes = {
            1: "# 薄暮：钩子读取 #run ab_contract=1（敌移速×1.3 / 波清路线事件金币×1.4 向下取整）",
            2: "# 丰饶：钩子读取 #run ab_contract=2（敌最大生命×1.25 / 精英安抚事件遗物回报+1，商店不加）",
            3: "# 贫困：钩子读取 #run ab_contract=3（商店拒付 / 选牌第 4 槽 draft/roll_slot4）",
            4: "# 猎杀：钩子读取 #run ab_contract=4（精英 2 条不重复词缀 / marks_award ×1.5 上取整）",
            5: "# 复苏：每幕一次低血回复 8（ab_contract_act 防重）/ Boss 生命×1.3",
            6: "# 重赏：钩子读取 #run ab_contract=6（波清路线金币×1.5 / 商店价 27·18·15）",
            7: "# 轻装：最大生命 -6（属性/ab_maxhp 同步）/ 主动技能冷却 -15",
            8: "# 增援：生成器每波每敌种 count+1 / 波清金币 +4",
            9: "# 偷闲：休整回复 8→4 / 每幕开始 +6 金（act_intro）",
            10: "# 贪利：每击杀 +1 金（on_kills，按同 tick 击杀数）/ 每幕开始 -2 生命最低 1",
        }
        for cid in range(1, 11):
            lines = [notes[cid]]
            if cid == 5:
                lines.append("scoreboard players set #run ab_contract_act 0")
            if cid == 7:
                lines += [
                    "attribute @s minecraft:generic.max_health base set 14",
                    "function abyss:run/effects",
                ]
            p.fn(f"contract/apply/{cid}", *lines)
        # 复苏低血检测（30% 上限、每幕一次）
        p.fn(
            "contract/revive_check",
            "scoreboard players set #h ab_tmp 0",
            "execute store result score #h ab_tmp run data get entity @s Health 1",
            "scoreboard players set #t1 ab_tmp 3",
            "scoreboard players operation #t1 ab_tmp *= #run ab_maxhp",
            "scoreboard players set #t2 ab_tmp 10",
            "scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp",
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run function abyss:contract/revive",
        )
        p.fn(
            "contract/revive",
            "scoreboard players set #run ab_contract_act 1",
            "effect give @s minecraft:instant_health 1 1 true",
            "execute at @s run particle minecraft:totem_of_undying ~ ~1 ~ 0.4 0.6 0.4 0.1 48 normal",
            "playsound minecraft:item.totem.use master @s ~ ~ ~ 0.8 1.1",
            "title @s actionbar " + J([text("契约·复苏", "gold", bold=True), text("  回复 8 生命", "yellow")]),
        )
        # 统一印记结算顺序：基础 → 契约倍率（猎杀 ×1.5 向上取整）→ 固定加值 → 积宝（finish/bank）→ 下限 0
        # 契约·贪利（10）：每幕开始 -2 生命，最低 1
        p.fn(
            "contract/greed_act",
            "scoreboard players set #h ab_tmp 0",
            "execute store result score #h ab_tmp run data get entity @s Health 1",
            "execute if score #h ab_tmp matches 3.. run damage @s 2 minecraft:magic",
            "execute if score #h ab_tmp matches 2 run damage @s 1 minecraft:magic",
        )
        # 契约·丰饶（2）：遗物回报额外 +1 件（保留 #ok 语义：至少成功一件即 #ok=1）
        p.fn(
            "relic/grant_extra",
            "scoreboard players set #ok1 ab_tmp 0",
            "execute if score #ok ab_tmp matches 1 run scoreboard players set #ok1 ab_tmp 1",
            "function abyss:relic/grant_random",
            "execute if score #ok ab_tmp matches 1 run scoreboard players set #ok1 ab_tmp 1",
            "scoreboard players operation #ok ab_tmp = #ok1 ab_tmp",
        )
        p.fn(
            "marks_award",
            "# 输入 #marks ab_tmp（基础）、#bonus ab_tmp（固定加值）",
            "execute if score #run ab_contract matches 4 run scoreboard players operation #t1 ab_tmp = #marks ab_tmp",
            "execute if score #run ab_contract matches 4 run scoreboard players set #t2 ab_tmp 3",
            "execute if score #run ab_contract matches 4 run scoreboard players operation #t1 ab_tmp *= #t2 ab_tmp",
            "execute if score #run ab_contract matches 4 run scoreboard players add #t1 ab_tmp 1",
            "execute if score #run ab_contract matches 4 run scoreboard players set #t2 ab_tmp 2",
            "execute if score #run ab_contract matches 4 run scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp",
            "execute if score #run ab_contract matches 4 run scoreboard players operation #marks ab_tmp = #t1 ab_tmp",
            "scoreboard players operation #marks ab_tmp += #bonus ab_tmp",
            "execute if score #marks ab_tmp matches ..0 run scoreboard players set #marks ab_tmp 0",
            "scoreboard players operation #run ab_run_marks += #marks ab_tmp",
        )

    # ----- tick / hud

    def build_tick(self) -> None:
        p = self.pack
        # player/tick
        lines = [
            "execute unless score @s ab_class matches 1.. run scoreboard players set @s ab_class 1",
            "execute unless score @s ab_marks matches 0.. run scoreboard players add @s ab_marks 0",
            "execute unless score @s ab_vita matches 0.. run scoreboard players add @s ab_vita 0",
            "execute unless score @s ab_death_seen matches 0.. run scoreboard players operation @s ab_death_seen = @s ab_deaths",
        ]
        # C4 W4：13 个持久字段缺省补 0（§6.1 含 ab_codex_z；§6.3 的“12 行”为补列前旧数）
        for obj in C4_PERSISTENT_OBJECTIVES:
            lines.append(f"execute unless score @s {obj} matches 0.. run scoreboard players add @s {obj} 0")
        # C4 W2：C3 契约候选槽 ab_ct_offer1..3 缺省补 0（持久、非 STATE；W1/W3 不触碰）
        for obj in C3_INTERFACE_PERSISTENT_OBJECTIVES:
            lines.append(f"execute unless score @s {obj} matches 0.. run scoreboard players add @s {obj} 0")
        lines += [
            "execute unless entity @s[tag=ab_init] run function abyss:player/init",
            "execute if score #run ab_quiet matches 1 if entity @s[tag=ab_owner] run function abyss:stele/quiet_greet",
            "function abyss:player/triggers",
        ]
        p.fn("player/tick", *lines)
        p.fn(
            "player/init",
            "tag @s add ab_init",
            "scoreboard players add @s ab_marks 0",
            "execute unless score @s ab_class matches 1.. run scoreboard players set @s ab_class 1",
            # C4 W2：ab_contract_pick 复位 -1（0 = 清除契约合法值），首次进服即避开 0 分支
            "scoreboard players set @s ab_contract_pick -1",
            "scoreboard players operation @s ab_death_seen = @s ab_deaths",
            "function abyss:player/welcome",
        )
        p.fn(
            "player/welcome",
            "# first-join welcome with clickable buttons",
            tellraw("@s", text("◆ 欢迎来到悬赏深渊 ◆", "gold", bold=True)),
            tellraw("@s", text("肉鸽试炼：3 幕 × 3 阶段，44 张秘卷、4 大流派、20 件遗物与 20 场奇遇，挑战 3 个首领。", "gray")),
            tellraw("@s",
                    click("[ 开始挑战 ]", "green", "/trigger ab_start set 1", "开始一局悬赏深渊"),
                    text("   "),
                    click("[ 查看玩法 ]", "aqua", "/trigger ab_help set 1", "查看规则与操作")),
            "playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.7 1.0",
        )

        # triggers
        trig_lines = []
        for t in TRIGGERS:
            if t == "ab_start":
                trig_lines.append("execute if score @s ab_start matches 1.. run function abyss:lobby/start_request")
            elif t == "ab_help":
                trig_lines.append("execute if score @s ab_help matches 1.. run function abyss:lobby/help")
            elif t == "ab_abandon":
                trig_lines.append("execute if score @s ab_abandon matches 1.. run function abyss:lobby/abandon_request")
            elif t == "ab_pick1":
                # 契约·贫困（3）：ab_pick1 取值 4 选择第 4 张（避免新增 trigger，冻结 TRIGGERS 不变）
                trig_lines.append("execute if score @s ab_pick1 matches 4 run function abyss:run/take_offer4_request")
                trig_lines.append("execute if score @s ab_pick1 matches 1..3 run function abyss:run/pick1")
            elif t in ("ab_pick2", "ab_pick3"):
                slot = t[-1]
                trig_lines.append(f"execute if score @s {t} matches 1.. run function abyss:run/pick{slot}")
            elif t == "ab_buy":
                trig_lines.append("execute if score @s ab_buy matches 1.. run function abyss:run/buy_heal")
            elif t == "ab_reroll":
                trig_lines.append("execute if score @s ab_reroll matches 1.. run function abyss:run/reroll_request")
            elif t == "ab_deck":
                trig_lines.append("execute if score @s ab_deck matches 1.. run function abyss:run/deck")
            elif t in ("ab_shop1", "ab_shop2", "ab_shop3"):
                slot = t[-1]
                trig_lines.append(f"execute if score @s {t} matches 1.. run function abyss:shop/buy{slot}")
            elif t == "ab_leave":
                trig_lines.append("execute if score @s ab_leave matches 1.. run function abyss:run/leave")
            elif t == "ab_read":
                trig_lines.append("execute if score @s ab_read matches 1.. run function abyss:stele/read_request")
            elif t == "ab_verb":
                trig_lines.append("execute if score @s ab_verb matches 1.. run function abyss:verb/request")
            elif t == "ab_word":
                # B5 确认协议：1..9 静默登记到当前房；10.. 只提示「没听清」
                trig_lines.append("execute if score @s ab_word matches 1..9 run function abyss:confirm/save")
                trig_lines.append("execute if score @s ab_word matches 10.. run function abyss:confirm/bad")
            elif t == "ab_soothe":
                # B9 存在型精英：1 安抚 / 2 摆脱
                trig_lines.append("execute if score @s ab_soothe matches 1.. run function abyss:presence/soothe")
            elif t == "ab_altar":
                # B10 投词祭坛：1.. 投下随身携带的字（与右键祭坛 interaction 同入口）
                trig_lines.append("execute if score @s ab_altar matches 1.. run function abyss:word_altar/offer")
            elif t == "ab_skill":
                # C3-3 游侠回风：1=回风（2..4 预留，其余忽略）；仅游侠/战斗中/冷却槽 4 就绪时释放
                trig_lines.append("execute if score @s ab_skill matches 1 if score #run ab_class matches 2 "
                                  "if score #run ab_phase matches 1 run function abyss:skill/use/5")
            elif t == "ab_codex":
                # C4 W1 图鉴：1..9 = 页码；0/其余忽略（任意位置可看，无阶段门）
                for page_no in range(1, 10):
                    trig_lines.append(f"execute if score @s ab_codex matches {page_no} run function abyss:codex/page/{page_no}")
            elif t == "ab_daily":
                # C4 W3 每日深渊：1=看签（日晷页）/ 2=开始每日（四门守卫 + pending → run/start）；其余忽略
                trig_lines.append("execute if score @s ab_daily matches 1 run function abyss:daily/show")
                trig_lines.append("execute if score @s ab_daily matches 2 run function abyss:daily/start")
            elif t == "ab_unlock":
                # C4 W2 觉醒祭坛：1..8 购买 N1..N8；9 打开/刷新页面；0/其余忽略
                trig_lines.append("execute if score @s ab_unlock matches 1..8 run function abyss:unlock/buy")
                trig_lines.append("execute if score @s ab_unlock matches 9 run function abyss:unlock/show")
            elif t == "ab_contract_pick":
                # C4 W2 契约祭坛：0 清除并刷新；1..3 选候选；4..13 直选契约 1..10；其余忽略
                trig_lines.append("execute if score @s ab_contract_pick matches 0..13 run function abyss:contract/pick")
        for t in TRIGGERS:
            if t == "ab_contract_pick":
                # 0 是合法的清除值：触发层复位为 -1，避免把默认复位误当成「清除契约」
                trig_lines.append("scoreboard players set @s ab_contract_pick -1")
            else:
                trig_lines.append(f"scoreboard players set @s {t} 0")
        for t in TRIGGERS:
            trig_lines.append(f"scoreboard players enable @s {t}")
        p.fn("player/triggers", *trig_lines)

        # run/tick
        p.fn(
            "run/tick",
            "execute if score @s ab_deaths > @s ab_death_seen run function abyss:run/death_detect",
            "execute if score #run ab_cooldown matches 1.. run scoreboard players remove #run ab_cooldown 1",
            # C3-3 游侠：追猎(ab_cd2)/穿云(ab_cd3)/回风(ab_cd4) 冷却槽逐 tick 递减；弓/弩去抖锁递减
            "execute if score #run ab_class matches 2 if score #run ab_cd2 matches 1.. run scoreboard players remove #run ab_cd2 1",
            "execute if score #run ab_class matches 2 if score #run ab_cd3 matches 1.. run scoreboard players remove #run ab_cd3 1",
            "execute if score #run ab_class matches 2 if score #run ab_cd4 matches 1.. run scoreboard players remove #run ab_cd4 1",
            "execute if score #run ab_shot_lock matches 1.. run scoreboard players remove #run ab_shot_lock 1",
            "execute if score #run ab_phase matches 1..7 if score #run ab_act matches 1 run function abyss:run/bgm_tick",
            "execute if score #run ab_phase matches 1 run function abyss:run/tick_fighting",
            "execute if score #run ab_phase matches 1 if score #run ab_presence matches 1..3 run function abyss:presence/tick",
            "execute if score #run ab_phase matches 6 run function abyss:room/gate_tick",
            "execute if score #run ab_phase matches 8 run function abyss:run/tick_respawn",
            "execute if score @s ab_use matches 1.. run function abyss:run/tick_use",
            "scoreboard players add #run ab_time 1",
            "scoreboard players add #run ab_tick 1",
            "scoreboard players add #run ab_guide 1",
            # C3-3 游侠：弓/弩计次、猎印每 20 tick 递减、回风匣每波补箭
            "execute if score #run ab_class matches 2 run function abyss:ranger/tick",
            "execute if score #run ab_tick matches 10.. run function abyss:run/tick_hud",
        )
        p.fn(
            "run/tick_use",
            "scoreboard players set @s ab_use 0",
            "execute if score #run ab_phase matches 1 run function abyss:run/skill_input",
        )
        p.fn(
            "run/skill_input",
            "execute if score #run ab_cooldown matches 0 run function abyss:skill/cast",
        )
        fight = [
            # C3 shared combat beat: +1 per fighting tick, wraps to 0 at 600 (values 1..599, 0 on wrap)
            "scoreboard players add #run ab_beat 1",
            "execute if score #run ab_beat matches 600.. run scoreboard players set #run ab_beat 0",
            # C3-2 敌人行为扫描（beh/<key>）与词缀 split/thorns
            "function abyss:beh/tick",
            "function abyss:affix/split",
            "function abyss:affix/thorns",
            "scoreboard players set #alive ab_tmp 0",
            "execute in minecraft:overworld as @e[tag=ab_enemy] run scoreboard players add #alive ab_tmp 1",
            "scoreboard players operation #delta ab_tmp = #run ab_alive_prev",
            "scoreboard players operation #delta ab_tmp -= #alive ab_tmp",
            "execute if score #delta ab_tmp matches 1.. run function abyss:run/on_kills",
            "scoreboard players operation #run ab_alive_prev = #alive ab_tmp",
            "execute in minecraft:overworld if entity @e[tag=ab_boss] if score #run ab_bphase matches 0..1 run function abyss:boss/check",
            "execute in minecraft:overworld if entity @e[tag=ab_boss] if score #run ab_bphase matches 2 run function abyss:boss/p3/tick",
            "execute if score #run ab_lv11 matches 1.. if score #run ab_phx matches 0 run function abyss:run/phoenix_check",
            # C3 守约（卡 43）：每幕一次低血抗性（ab_lv15_act）
            "execute if score #run ab_lv43 matches 1.. if score #run ab_lv15_act matches 0 run function abyss:run/keep_oath_check",
            # C3-2 契约·复苏（5）：每幕一次低血自动回 8（ab_contract_act 防重）
            "execute if score #run ab_contract matches 5 if score #run ab_contract_act matches 0 run function abyss:contract/revive_check",
            # C4 W2 N6 复燃之羽：每局一次生命 ≤25% 回 8 + 吸收 II 6 秒（与不死鸟独立，ab_revive_used 防重）
            "execute if entity @s[tag=ab_unlock_6] if score #run ab_revive_used matches 0 run function abyss:run/revive_check",
        ]
        if 18 in self.card_by_id:
            fight += [
                "# last stand (card 18): refresh regeneration while at or below half health",
                "scoreboard players set #h ab_tmp 0",
                "execute store result score #h ab_tmp run data get entity @s Health 1",
                "scoreboard players set #t1 ab_tmp 1",
                "scoreboard players operation #t1 ab_tmp *= #run ab_maxhp",
                "scoreboard players set #t2 ab_tmp 2",
                "scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp",
                "execute if score #run ab_lv18 matches 1.. if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp "
                "run function abyss:run/last_stand",
            ]
            p.fn(
                "run/last_stand",
                "execute if score #run ab_lv18 matches 2 run effect give @s minecraft:regeneration 5 1 true",
                "execute if score #run ab_lv18 matches 1 run effect give @s minecraft:regeneration 5 0 true",
            )
        fight.append("execute if score #alive ab_tmp matches 0 run function abyss:run/cleared")
        p.fn("run/tick_fighting", *fight)

        hud_lines = [
            "scoreboard players set #run ab_tick 0",
            "execute store result score @s ab_vita run data get entity @s Health 1",
            "scoreboard players set #run ab_enemies 0",
            "execute in minecraft:overworld as @e[tag=ab_enemy] run scoreboard players add #run ab_enemies 1",
            "function abyss:hud",
            "execute if score #run ab_guide matches ..1200 if score #run ab_phase matches 1 run function abyss:hud/guide/1",
            "execute if score #run ab_guide matches ..1200 if score #run ab_phase matches 2 run function abyss:hud/guide/2",
            "execute if score #run ab_guide matches ..1200 if score #run ab_phase matches 3 run function abyss:hud/guide/3",
            "execute if score #run ab_guide matches ..1200 if score #run ab_phase matches 4 run function abyss:hud/guide/4",
            "execute if score #run ab_guide matches ..1200 if score #run ab_phase matches 5 run function abyss:hud/guide/5",
            "execute if score #run ab_guide matches ..1200 if score #run ab_phase matches 6 run function abyss:hud/guide/6",
            "execute if score #run ab_guide matches ..1200 if score #run ab_phase matches 7 run function abyss:hud/guide/7",
        ]
        for boss in self.bosses:
            hud_lines.append(
                f"execute in minecraft:overworld if entity @e[tag=ab_boss] if score #run ab_bossid matches {boss['id']} "
                f"run function abyss:boss/bar/{boss['id']}")
        hud_lines += [
            "execute in minecraft:overworld if entity @e[tag=ab_boss] store result bossbar abyss:boss value "
            "run data get entity @e[tag=ab_boss,limit=1] Health 1",
            "execute unless entity @e[tag=ab_boss] run bossbar set abyss:boss visible false",
            "function abyss:hud/sidebar_update",
        ]
        p.fn("run/tick_hud", *hud_lines)

        # actionbar HUD: fake holders #run and player @s score components (tested in client)
        hud = [
            text("⚔ ", "gold", bold=True),
            text("第", "gray"), sc("#run", "ab_act"), text("幕 · 第", "gray"), sc("#run", "ab_stage"),
            text("阶段 ", "gray"),
            text(" 敌 ", "red"), sc("#run", "ab_enemies"),
            text("   ", "dark_gray"), ic("hp"), text(" ", "gray"), sc("@s", "ab_vita"),
            text("/", "dark_gray"), sc("#run", "ab_maxhp"),
            text("   ", "dark_gray"), ic("gold"), text(" ", "gray"), sc("@s", "ab_gold"),
        ]
        p.fn("hud", title("@s", "actionbar", *hud))
        # 60-second inline guide: first 60 s of a run, append one short action hint to the HUD.
        guide_tips = {
            1: "  左键攻击 · 右键鱼竿放技能",
            2: "  点击聊天里的 [ 选择 ]",
            3: "  选一条岔路",
            4: "  做出选择",
            5: "  买完点 [ 离开商店 ]",
            6: "  走进铁栅门 →",
            7: "  在裂缝前做出选择",
        }
        for phase, tip in guide_tips.items():
            p.fn(f"hud/guide/{phase}", title("@s", "actionbar", *(hud + [text(tip, "yellow")])))

        # load objective init for new triggers etc. handled; here build help.

        help_lines = [
            "# lobby/help",
            tellraw("@s", text("◆ 悬赏深渊 · 玩法 ◆", "gold", bold=True)),
            tellraw("@s", text("1. 一局 3 幕，每幕 2 个普通阶段 + 1 个首领；清空敌人后立刻 3 选 1 抽秘卷（共 44 张，分普通/稀有/史诗）；清空第 2 波后会出现三条岔路。", "white")),
            tellraw("@s", text("2. 点击聊天栏按钮，或输入 /trigger ab_pick1 set 1（/pick2、/pick3 同理）选择秘卷、岔路或事件选项。", "white")),
            tellraw("@s", text(f"3. 抽秘卷时可 /trigger ab_reroll set 1 花 {self.player.get('reroll_cost', 5)} 金币重抽；首领战后的秘卷奖励中可 /trigger ab_buy set 1 花 {self.player['heal_cost']} 金币回复 8 生命（每幕一次）；/trigger ab_abandon set 1 放弃。", "white")),
            tellraw("@s", text("4. 进入试炼场会发放补给包；你原本的物品不会被收走，但带入神装会削弱挑战性。", "gray")),
            tellraw("@s", text("5. 钓鱼竿是主动技能【余震】：战斗中右键释放，基础 4 伤 / 4 格 / 5 秒，秘卷可升级但封顶 10 伤 / 6 格 / 3 秒。", "aqua")),
            tellraw("@s", text("6. 开局三选一固定为狂怒、余震铭文、坚壁之一；击败首领后必得稀有以上秘卷；通关第三幕首领额外 +5 深渊印记。", "white")),
            tellraw("@s", text("7. 死亡或放弃会结束本局，已获得的深渊印记保留。印记显示在右侧栏。", "white")),
            tellraw("@s", text("8. 秘卷带【狂怒】【余震】【壁垒】【猎手】标签；同流派累计层数达到门槛自动激活协同。输入 /trigger ab_deck set 1 可随时查看构筑与协同进度。", "aqua")),
            tellraw("@s", text("9. 第 2 阶段可能出现异变敌潮：精英带有前缀词缀（疾风、重甲、巨躯、狂怒、咒抗、再生、分裂、荆棘），战利品与强度随词缀变化。", "gold")),
            tellraw("@s", text("10. 清空第 2 波后出现三条岔路：战斗 / 精英 / 休整 / 事件 / 商店。精英与事件可掉落遗物（共 20 件），商店可用金币购买遗物、秘卷或治疗；选路后进入首领战。", "gold")),
            tellraw("@s", text(self.game["stele"]["messages"]["help_line"], "aqua")),
            tellraw("@s", text(self.game["verb"]["messages"]["help_line"], "aqua")),
            tellraw("@s", text(self.game["confirm"]["messages"]["help_line"], "aqua")),
            tellraw("@s", text(self.game["word_altar"]["messages"]["help_line"], "aqua")),
            tellraw("@s", text("注意：开局会清掉力量/抗性/速度/生命提升/伤害吸收/抗火/再生等战斗增益；结束后会收回补给并清理这些效果。", "red")),
            tellraw("@s",
                    click("[ 开始挑战 ]", "green", "/trigger ab_start set 1", "开始一局悬赏深渊"),
                    text("   "),
                    click("[ 关闭 ]", "gray", "/trigger ab_help set 1", "关闭提示")),
        ]
        p.fn("lobby/help", *help_lines)

    # ----- lobby / run lifecycle

    def build_lobby(self) -> None:
        p = self.pack
        p.fn(
            "lobby/start_request",
            tellraw("@s", text("你已在悬赏深渊中。完成或放弃当前悬赏后才能再次开始。", "yellow"))
            if False else "execute if entity @s[tag=ab_owner] run " + tellraw(
                "@s", text("你已在悬赏深渊中。完成或放弃当前悬赏后才能再次开始。", "yellow")),
            "execute if entity @s[tag=!ab_owner] if score #run ab_phase matches 1.. run "
            + tellraw("@s", text("已有玩家正在挑战深渊，同一时间只允许一人。", "yellow")),
            "execute if entity @s[tag=!ab_owner] if score #run ab_phase matches 0 if entity @a[tag=ab_owner] run "
            + tellraw("@s", text("已有玩家正在挑战深渊，同一时间只允许一人。", "yellow")),
            "execute if entity @s[tag=!ab_owner] if score #run ab_phase matches 0 unless entity @a[tag=ab_owner] "
            "unless dimension minecraft:overworld run "
            + tellraw("@s", text("请先回到主世界，再使用 /trigger ab_start set 1。", "red")),
            "execute if entity @s[tag=!ab_owner] if score #run ab_phase matches 0 unless entity @a[tag=ab_owner] "
            "if dimension minecraft:overworld run function abyss:run/start",
        )
        p.fn(
            "lobby/abandon_request",
            "execute unless entity @s[tag=ab_owner] run " + tellraw("@s", text("你当前不在悬赏中。", "gray")),
            "execute if entity @s[tag=ab_owner] run function abyss:finish/abandon",
        )

    def build_run_lifecycle(self) -> None:
        p = self.pack
        ecx, ecy, ecz = self.room_center("entrance")
        p.fn(
            "run/start",
            "# M1-2: place the 10 world rooms, then spawn the player in the entrance hall",
            "execute in minecraft:overworld run function abyss:world/setup",
            "function abyss:run/reset_scores",
            # C3-2 契约：reset_scores 之后复制 @s ab_contract → #run ab_contract；
            # 本局契约效果（contract/apply）在 daily/apply 之后统一应用一次（W3 每日会改写 #run ab_contract）
            "scoreboard players operation #run ab_contract = @s ab_contract",
            # B9 存在型精英：清状态与实体（在 reset_scores 之后）
            "function abyss:presence/cleanup",
            # B4 动词层 reset 在 world/setup（重建触石/浮字）与 reset_scores 之后：清旗标/计数/首触文本
            "function abyss:verb/reset",
            # B5 确认协议 reset：清 9 个房词 / 9 个翻面旗 / 本局翻面数 / 上一局里侧浮字
            "function abyss:confirm/reset",
            # B3 三回响 apply 必须在 world/setup（重放房间方块）与 reset_scores（清 ab_hit_fork）之后
            "function abyss:echo/apply",
            # B10 投词祭坛 apply 也在 world/setup 之后：按已长出标记把桥 / 水 / 路重新放回奇遇房
            "function abyss:word_altar/apply",
            "scoreboard players set #run ab_room 1",
            "scoreboard players set #run ab_phase 2",
            "scoreboard players set #run ab_act 1",
            "scoreboard players set #run ab_stage 1",
            "scoreboard players set #run ab_newact 1",
            "scoreboard players operation #run ab_class = @s ab_class",
            "function abyss:run/clear_kit",
            "function abyss:run/clear_run_effects",
            # C4 W3 每日深渊：合并顺序 = 复制 @s ab_contract -> #run ab_contract（C3-2）→ daily/apply
            # → contract/apply（C3-2；恰好一次）→ unlock/apply（W2）→ run/open_draft。
            # daily/apply 必须在 clear_run_effects 之后（否则开局轻盈/迟滞会被清），且不自行调用 contract/apply。
            "# C4 W3 每日深渊：合并顺序 = 复制 @s ab_contract -> #run ab_contract（C3-2）→ daily/apply"
            " → contract/apply（C3-2；恰好一次）→ unlock/apply（W2）→ run/open_draft。",
            "# daily/apply 必须在 clear_run_effects 之后（否则开局轻盈/迟滞被清），且不自行调用 contract/apply。",
            "function abyss:daily/apply",
            "function abyss:contract/apply",
            "execute if score #run ab_class matches 1 run function abyss:kit/blade",
            # C3-1：游侠起手套件（kit/ranger 由 classes[2].kit 数据生成；技能入口/冷却槽留给 C3-3）
            "execute if score #run ab_class matches 2 run function abyss:kit/ranger",
            # C3-3 游侠：开局同步弓/弩计次基线、起手箭数计数，并在聊天栏提示当前职业（选职后开局生效）
            "execute if score #run ab_class matches 2 run scoreboard players operation #shot_prev ab_shot = @s ab_shot",
            "execute if score #run ab_class matches 2 run scoreboard players operation #bolt_prev ab_bolt = @s ab_bolt",
            "execute if score #run ab_class matches 2 run function abyss:ranger/start",
            "execute if score #run ab_class matches 1 run " + tellraw(
                "@s", text("[职业] ", "gold", bold=True), text("剑士", "gold", bold=True),
                text(" · 鱼竿释放震荡波", "gray")),
            "execute if score #run ab_class matches 2 run " + tellraw(
                "@s", text("[职业] ", "gold", bold=True), text("游侠", "green", bold=True),
                text(" · 弓射击触发追猎箭 · 弩射击触发穿云箭 · 鱼竿释放箭雨 · ", "gray"),
                click("[ 回风 ]", "aqua", "/trigger ab_skill set 1", "释放回风：获得箭矢与速度")),
            f"execute in minecraft:overworld run tp @s {crowd(ecx)} {crowd(ecy)} {crowd(ecz)} 0 0",
            "effect give @s minecraft:instant_health 1 20 true",
            "scoreboard players set @s ab_use 0",
            "scoreboard players set @s ab_gold 0",
            # C4 W2：解锁树生效（N1 起始金币 +4 在 ab_gold 0 之后；N4 免费重抽标记；N5 额外随机秘卷 1 张；须在 open_draft 前）
            # 合并期望顺序（PR-0 §4.3）：复制 @s ab_contract→#run ab_contract（reset_scores 后）→ daily/apply → contract/apply → unlock/apply → open_draft
            "function abyss:unlock/apply",
            "scoreboard players operation @s ab_death_seen = @s ab_deaths",
            "tag @s add ab_owner",
            "scoreboard objectives setdisplay sidebar ab_hud",
            "function abyss:hud/sidebar_update",
            "function abyss:run/open_draft",
            "function abyss:verb/hint",
            "function abyss:confirm/hint",
            "playsound minecraft:block.beacon.activate master @s ~ ~ ~ 0.6 1.3",
        )
        reset = ["scoreboard players set #run ab_phase 0"]
        for obj in STATE_OBJECTIVES:
            if obj == "ab_phase":
                continue
            reset.append(f"scoreboard players set #run {obj} 0")
        for card in self.cards:
            reset.append(f"scoreboard players set #run ab_lv{card['id']} 0")
        p.fn("run/reset_scores", *reset)

        # open draft / roll
        p.fn(
            "run/open_draft",
            "scoreboard players set #run ab_phase 2",
            "execute if score #run ab_dmode matches 0 run function abyss:draft/fixed_start",
            "execute if score #run ab_dmode matches 1.. run function abyss:draft/roll",
            "function abyss:draft/show",
            "execute if score #run ab_dmode matches 0 run " + title("@s", "title", text("悬赏深渊", "gold", bold=True)),
            "execute if score #run ab_dmode matches 0 run " + title("@s", "subtitle", text("选择一张起始秘卷", "gray")),
            "execute if score #run ab_dmode matches 0 run title @s times 5 40 10",
            "execute if score #run ab_dmode matches 2 run " + title("@s", "title", text("首领已陨落", "gold", bold=True)),
            "execute if score #run ab_dmode matches 2 run " + title("@s", "subtitle", text("从三张稀有以上的秘卷中抉择", "gray")),
            "execute if score #run ab_dmode matches 2 run title @s times 5 40 10",
        )
        p.fn(
            "draft/roll",
            "scoreboard players set #offer1 ab_tmp 0",
            "scoreboard players set #offer2 ab_tmp 0",
            "scoreboard players set #offer3 ab_tmp 0",
            "scoreboard players set #offer4 ab_tmp 0",
            "scoreboard players set #card ab_tmp 0",
            "scoreboard players set #ok ab_tmp 0",
            "function abyss:draft/roll_slot1",
            "function abyss:draft/roll_slot2",
            "function abyss:draft/roll_slot3",
            # 契约·贫困（3）：第 4 个候选槽
            "execute if score #run ab_contract matches 3 run function abyss:draft/roll_slot4",
        )

    # ----- draft

    def build_draft(self) -> None:
        p = self.pack
        slots = 3
        # 契约·贫困（3）：选牌 4 选 1，第 4 槽与 1..3 共用同一套抽取/去重/权重逻辑
        draft_slots = 4
        attempts = int(self.game["draft"]["attempts"])
        fixed = list(self.game["draft"].get("start_fixed", []))
        if fixed:
            fixed_lines = [f"scoreboard players set #offer{s} ab_tmp {cid}" for s, cid in enumerate(fixed, start=1)]
            fixed_lines.append("scoreboard players set #offer4 ab_tmp 0")
            # 契约·贫困（3）：开局固定 3 选之外再抽第 4 张
            fixed_lines.append("execute if score #run ab_contract matches 3 run function abyss:draft/roll_slot4")
            p.fn("draft/fixed_start", *fixed_lines)
        for s in range(1, draft_slots + 1):
            lines = [f"scoreboard players set #offer{s} ab_tmp 0"]
            for i in range(attempts):
                if i == 0:
                    lines.append(f"run function abyss:draft/try/{s}".replace("run ", ""))
                else:
                    lines.append(f"execute if score #offer{s} ab_tmp matches 0 run function abyss:draft/try/{s}")
            lines.append(f"execute if score #offer{s} ab_tmp matches 0 run function abyss:draft/fallback/{s}")
            p.fn(f"draft/roll_slot{s}", *lines)
            p.fn(
                f"draft/try/{s}",
                "function abyss:draft/roll_rarity",
                "scoreboard players set #card ab_tmp 0",
            )
            p.functions[f"draft/try/{s}"] = [
                "function abyss:draft/roll_rarity",
                "scoreboard players set #card ab_tmp 0",
                "execute if score #rarity ab_tmp matches 1 run function abyss:draft/take/1",
                "execute if score #rarity ab_tmp matches 2 run function abyss:draft/take/2",
                "execute if score #rarity ab_tmp matches 3 run function abyss:draft/take/3",
                "function abyss:draft/check",
                f"execute if score #ok ab_tmp matches 1 run scoreboard players operation #offer{s} ab_tmp = #card ab_tmp",
            ]
            fb = []
            for card in self.cards:
                fb += [
                    f"execute if score #offer{s} ab_tmp matches 0 run scoreboard players set #card ab_tmp {card['id']}",
                    f"execute if score #offer{s} ab_tmp matches 0 run function abyss:draft/check",
                    f"execute if score #offer{s} ab_tmp matches 0 if score #ok ab_tmp matches 1 run scoreboard players set #offer{s} ab_tmp {card['id']}",
                ]
            p.fn(f"draft/fallback/{s}", *fb)

        # roll_rarity
        mode_num = {"start": 0, "normal": 1, "boss": 2}
        roll = ["scoreboard players set #rarity ab_tmp 0"]
        for mode, act, weights in draft_rows(self.game):
            if mode == "start":
                if act is None:
                    cond = "if score #run ab_dmode matches 0"
                    path = "draft/r/start/default"
                else:
                    cond = f"if score #run ab_dmode matches 0 if score #run ab_act matches {act}"
                    path = f"draft/r/start/{act}"
            else:
                prefix = "normal" if mode == "normal" else "boss"
                cond = f"if score #run ab_dmode matches {mode_num[prefix]} if score #run ab_act matches {act}"
                path = f"draft/r/{prefix}/{act}"
            for idx, chance in conditional_chances(weights):
                rk = RARITY_BY_IDX[idx]
                if chance is None:
                    roll.append(f"execute {cond} if score #rarity ab_tmp matches 0 run scoreboard players set #rarity ab_tmp {idx}")
                else:
                    pred = f"{path}/{rk}"
                    self.pred_file(pred, chance)
                    roll.append(f"execute {cond} if score #rarity ab_tmp matches 0 if predicate abyss:{pred} "
                                f"run scoreboard players set #rarity ab_tmp {idx}")
        roll.append("execute if score #rarity ab_tmp matches 0 run scoreboard players set #rarity ab_tmp 1")
        p.fn("draft/roll_rarity", *roll)

        # take functions（C3 D12 / PR-0 冻结：按职业分池；两池相同时保持旧生成物逐字节等价）
        pools_by_class = {1: card_pools(self.game, 1), 2: card_pools(self.game, 2)}

        def take_lines(idx: int, pool: list[dict], pred_prefix: str, guard: str = "execute ") -> list[str]:
            lines: list[str] = []
            if not pool:
                if guard == "execute ":
                    lines.append("scoreboard players set #card ab_tmp 0")
                return lines
            n = len(pool)
            for i, card in enumerate(pool):
                if i == n - 1:
                    lines.append(f"{guard}if score #card ab_tmp matches 0 run "
                                 f"scoreboard players set #card ab_tmp {card['id']}")
                else:
                    pred = f"{pred_prefix}/{idx}/{i}"
                    self.pred_file(pred, 1.0 / (n - i))
                    lines.append(f"{guard}if score #card ab_tmp matches 0 if predicate abyss:{pred} "
                                 f"run scoreboard players set #card ab_tmp {card['id']}")
            return lines

        for idx in (1, 2, 3):
            blade_pool = pools_by_class[1][idx]
            ranger_pool = pools_by_class[2][idx]
            if [c["id"] for c in blade_pool] == [c["id"] for c in ranger_pool]:
                lines = take_lines(idx, blade_pool, "draft/u")
            else:
                lines = take_lines(idx, blade_pool, "draft/u",
                                   guard="execute unless score #run ab_class matches 2 ")
                lines += take_lines(idx, ranger_pool, "draft/u/r",
                                    guard="execute if score #run ab_class matches 2 ")
            p.fn(f"draft/take/{idx}", *lines)

        # check eligibility
        chk = ["scoreboard players set #ok ab_tmp 0"]
        for card in self.cards:
            cid = card["id"]
            cond = f"if score #card ab_tmp matches {cid} if score #run ab_lv{cid} matches ..{card['max_level'] - 1}"
            if card.get("class", 0):
                cond += f" if score #run ab_class matches {card['class']}"
            chk.append(f"execute {cond} run scoreboard players set #ok ab_tmp 1")
        for s in range(1, draft_slots + 1):
            chk.append(f"execute if score #offer{s} ab_tmp matches 1.. if score #card ab_tmp = #offer{s} ab_tmp "
                       f"run scoreboard players set #ok ab_tmp 0")
        p.fn("draft/check", *chk)
        p.fn("draft/clear_offers",
             "scoreboard players set #offer1 ab_tmp 0",
             "scoreboard players set #offer2 ab_tmp 0",
             "scoreboard players set #offer3 ab_tmp 0",
             "scoreboard players set #offer4 ab_tmp 0")

        # show
        show = [
            "execute store result score @s ab_vita run data get entity @s Health 1",
            tellraw("@s",
                    text("◆ ", "gold"), text("悬赏深渊", "gold", bold=True), text(" ◆  ", "gold"),
                    ic("gold"), text(" ", "gray"), sc("@s", "ab_gold"),
                    text("   ", "dark_gray"), ic("hp"), text(" ", "gray"), sc("@s", "ab_vita"), text("/", "dark_gray"), sc("#run", "ab_maxhp"),
                    text("   第 ", "gray"), sc("#run", "ab_act"), text(" 幕 · 第 ", "gray"), sc("#run", "ab_stage"),
                    text(" 阶段", "gray")),
        ]
        tag_line = [text("  流派  ", "dark_gray")]
        for i, tag in enumerate(TAG_INFO):
            info = TAG_INFO[tag]
            if i:
                tag_line.append(text("   ", "dark_gray"))
            tag_line += [ic(tag), text(" ", "dark_gray"), text(info["label"] + " ", info["color"]),
                         sc("#run", f"ab_tag_{tag}")]
        show.append(tellraw("@s", *tag_line))
        for i, syn in enumerate(self.synergies, start=1):
            show.append(f"execute if score #run ab_syn{i} matches 1 run " + tellraw(
                "@s", text("  ✦ 协同：", "gold"), text(syn["name"], "gold", bold=True),
                text(" — " + syn["desc"], "yellow")))
        for s in range(1, slots + 1):
            for card in self.cards:
                show.append(f"execute if score #offer{s} ab_tmp matches {card['id']} run function abyss:draft/line/{s}/{card['id']}")
        for card in self.cards:
            show.append(f"execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches {card['id']} "
                        f"run function abyss:draft/line/4/{card['id']}")
        show.append("execute if score #run ab_contract matches 3 run "
                    + tellraw("@s", text("契约·贫困：可选四张秘卷，第 4 张用 /trigger ab_pick1 set 4 选择。", "gold")))
        show.append(tellraw("@s", text("点击 [ 选择 ] 或输入 /trigger ab_pick1/2/3 set 1 选择秘卷：", "yellow")))
        heal_btn = click(f"[ 休整 · {self.player['heal_cost']} 金 +{4 * (self.player['heal_amp'] + 1)} HP ]",
                         "green", "/trigger ab_buy set 1", "首领战后的休整期，每幕一次：花金币回复生命")
        reroll_btn = click(f"[ 重抽 · {self.player.get('reroll_cost', 5)} 金 ]", "aqua",
                           "/trigger ab_reroll set 1", "重新抽取三个选项")
        abandon_btn = click("[ 放弃本次悬赏 ]", "red", "/trigger ab_abandon set 1", "结束本局，保留已得印记")
        deck_btn = click("[ 查看构筑 ]", "light_purple", "/trigger ab_deck set 1", "查看持有的秘卷、流派层数与协同进度")
        show.append("execute if score #run ab_dmode matches 2 if score #run ab_heal_used matches 0 run "
                    + tellraw("@s", text("可选：", "dark_gray"), heal_btn, text("   "),
                              reroll_btn, text("   "), abandon_btn, text("   "), deck_btn))
        show.append("execute unless score #run ab_dmode matches 2 run "
                    + tellraw("@s", text("可选：", "dark_gray"),
                              text("[ 休整：首领战后开放 ]", "dark_gray"), text("   "),
                              reroll_btn, text("   "), abandon_btn, text("   "), deck_btn))
        show.append("execute if score #run ab_dmode matches 2 if score #run ab_heal_used matches 1.. run "
                    + tellraw("@s", text("可选：", "dark_gray"),
                              text("[ 休整：本幕已使用 ]", "dark_gray"), text("   "),
                              reroll_btn, text("   "), abandon_btn, text("   "), deck_btn))
        p.fn("draft/show", *show)

        for s in range(1, draft_slots + 1):
            for card in self.cards:
                cid = card["id"]
                rc = RARITY[card["rarity"]]
                tag_parts = []
                for tag in card_tags(card):
                    info = TAG_INFO[tag]
                    tag_parts.append(text("  ", "dark_gray"))
                    tag_parts.append(ic(tag))
                    tag_parts.append(text(info["label"], info["color"]))
                pick_cmd = f"/trigger ab_pick{s} set 1" if s <= slots else "/trigger ab_pick1 set 4"
                line1 = [
                    text("  [ ", "dark_gray"), text(str(s), "yellow", bold=True), text(" ] ", "dark_gray"),
                    text(card["name"], rc["color"], bold=True),
                    text("  ·  ", "dark_gray"), text(rc["label"], rc["color"]),
                    *tag_parts,
                    text("   "),
                    click("[ 选择 ]", "green", pick_cmd, f"选择「{card['name']}」"),
                ]
                line2 = [text("        " + card["desc"], "gray")]
                p.fn(f"draft/line/{s}/{cid}",
                     tellraw("@s", *line1),
                     tellraw("@s", *line2))

        # deck view: tags, synergy progress, owned cards
        p.fn(
            "run/deck",
            "execute unless entity @s[tag=ab_owner] run " + tellraw("@s", text("你当前不在悬赏中，无法查看构筑。", "gray")),
            "execute if entity @s[tag=ab_owner] run function abyss:run/deck_show",
        )
        deck = [tellraw("@s", text("◆ 当前构筑 ◆", "gold", bold=True))]
        deck_tag_line = [text("  流派  ", "dark_gray")]
        for i, tag in enumerate(TAG_INFO):
            info = TAG_INFO[tag]
            if i:
                deck_tag_line.append(text("   ", "dark_gray"))
            deck_tag_line += [text(info["label"] + " ", info["color"]), sc("#run", f"ab_tag_{tag}")]
        deck.append(tellraw("@s", *deck_tag_line))
        for i, syn in enumerate(self.synergies, start=1):
            tag_info = TAG_INFO[syn["tag"]]
            syn_parts = [
                text(f"协同·{syn['name']}", "gold", bold=True),
                text(f"（{tag_info['label']} {syn['threshold']} 层）", "gray"),
                text("  当前 ", "dark_gray"), sc("#run", f"ab_tag_{syn['tag']}"),
                text(f"/{syn['threshold']}", "dark_gray"),
                text("  " + syn["desc"], "yellow"),
            ]
            deck.append(f"execute if score #run ab_syn{i} matches 1 run "
                        + tellraw("@s", text("  ✦ 已激活 ", "green", bold=True), *syn_parts))
            deck.append(f"execute unless score #run ab_syn{i} matches 1 run "
                        + tellraw("@s", text("  · 未激活 ", "dark_gray"), *syn_parts))
        for card in self.cards:
            cid = card["id"]
            rc = RARITY[card["rarity"]]
            tags = [TAG_INFO[t] for t in card_tags(card)]
            parts = []
            for i, info in enumerate(tags):
                parts.append(text(("" if i == 0 else " ") + "[" + info["label"] + "]", info["color"]))
            parts += [
                text("  " + card["name"], rc["color"], bold=True),
                text("  Lv.", "gray"), sc("#run", f"ab_lv{cid}"),
                text(f"/{card['max_level']}", "dark_gray"),
                text("  " + card["desc"], "gray"),
            ]
            deck.append(f"execute if score #run ab_lv{cid} matches 1.. run " + tellraw("@s", *parts))
        deck.append(tellraw("@s", text("◆ 遗物 ◆", "light_purple", bold=True)))
        deck.append("scoreboard players set #t3 ab_tmp 0")
        for relic in self.relics:
            deck.append(f"execute if score #run ab_relic{relic['id']} matches 1 run scoreboard players set #t3 ab_tmp 1")
        deck.append("execute if score #t3 ab_tmp matches 0 run "
                    + tellraw("@s", text("  （暂无遗物：岔路事件、精英与商人可获得）", "dark_gray")))
        for relic in self.relics:
            deck.append(f"execute if score #run ab_relic{relic['id']} matches 1 run "
                        + tellraw("@s",
                                  text("  ", "dark_gray"), ic("relic"), text(" ", "light_purple"), text(relic["name"], "light_purple", bold=True),
                                  text(" — " + relic["desc"], "gray")))
        deck.append(tellraw("@s", text("提示：流派层数按秘卷等级累加；达到门槛立即生效。", "dark_gray")))
        p.fn("run/deck_show", *deck)

        # pick handlers
        for s in range(1, slots + 1):
            p.fn(
                f"run/pick{s}",
                "execute unless entity @s[tag=ab_owner] run " + tellraw("@s", text("你不在悬赏中。", "gray")),
                "execute if entity @s[tag=ab_owner] unless score #run ab_phase matches 2..4 unless score #run ab_phase matches 7 run "
                + tellraw("@s", text("现在没有可以选择的选项。", "gray")),
                f"execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #offer{s} ab_tmp matches 0 run "
                + tellraw("@s", text("这个选项是空的，请选择其他秘卷。", "yellow")),
                f"execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #offer{s} ab_tmp matches 1.. "
                f"run function abyss:run/take_offer{s}",
                # phase 4 must be evaluated before phase 3: picking an event route flips
                # the phase to 4 inside route/pick, and executing the phase-4 line afterwards
                # would auto-pick event option 1 in the same trigger call.
                f"execute if entity @s[tag=ab_owner] if score #run ab_phase matches 4 run function abyss:event/pick{s}",
                f"execute if entity @s[tag=ab_owner] if score #run ab_phase matches 3 run function abyss:route/pick{s}",
                # 裂缝回廊（phase 7）必须放最后：选完事件/商店会把 phase 改走
                f"execute if entity @s[tag=ab_owner] if score #run ab_phase matches 7 run function abyss:rift/pick{s}",
            )
            p.fn(
                f"run/take_offer{s}",
                f"scoreboard players operation #card ab_tmp = #offer{s} ab_tmp",
                "function abyss:draft/apply",
                "function abyss:draft/picked",
                "function abyss:draft/clear_offers",
                "function abyss:run/advance",
            )
        # 契约·贫困（3）：第 4 槽（/trigger ab_pick1 set 4 触发）
        p.fn(
            "run/take_offer4_request",
            "execute unless entity @s[tag=ab_owner] run " + tellraw("@s", text("你不在悬赏中。", "gray")),
            "execute if entity @s[tag=ab_owner] unless score #run ab_phase matches 2 run "
            + tellraw("@s", text("现在没有可以选择的选项。", "gray")),
            "execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #offer4 ab_tmp matches 0 run "
            + tellraw("@s", text("这个选项是空的，请选择其他秘卷。", "yellow")),
            "execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #offer4 ab_tmp matches 1.. "
            "run function abyss:run/take_offer4",
        )
        p.fn(
            "run/take_offer4",
            "scoreboard players operation #card ab_tmp = #offer4 ab_tmp",
            "function abyss:draft/apply",
            "function abyss:draft/picked",
            "function abyss:draft/clear_offers",
            "function abyss:run/advance",
        )

        rcost = int(self.player.get("reroll_cost", 5))
        reroll_setup = [f"scoreboard players set #t1 ab_tmp {rcost}"]
        # C4 W3 每日「孤勇」：重抽价格 +2（#t1 初始化后、遗物折扣前；N4 免费分支由 W2 另接）
        for burden in daily_block(self.game)["burdens"]:
            if burden.get("kind") == "reroll_cost":
                reroll_setup.append(
                    f"execute if score #run ab_daily_on matches 1 if score #run ab_daily_n matches {burden['id']} "
                    f"run scoreboard players add #t1 ab_tmp {int(burden['value'])}")
        for _, cond, val in self.relics_with("reroll_discount"):
            reroll_setup.append(f"execute {cond} run scoreboard players remove #t1 ab_tmp {int(val)}")
        reroll_setup.append("execute if score #t1 ab_tmp matches ..0 run scoreboard players set #t1 ab_tmp 0")
        # C4 W2 N4 旧牌匣：每局首次重抽免费。unlock/apply 在 N4 已觉醒时置 #run ab_free_reroll 1；
        # 用 #t2 预判免费（同 tick 内 reroll_free 会清 ab_free_reroll，不能在付费分支再读它）。
        reroll_setup += [
            "scoreboard players set #t2 ab_tmp 0",
            "execute if entity @s[tag=ab_unlock_4] if score #run ab_free_reroll matches 1 "
            "run scoreboard players set #t2 ab_tmp 1",
        ]
        p.fn(
            "run/reroll_request",
            *reroll_setup,
            "execute unless entity @s[tag=ab_owner] run " + tellraw("@s", text("你不在悬赏中。", "gray")),
            "execute if entity @s[tag=ab_owner] unless score #run ab_phase matches 2 run "
            + tellraw("@s", text("现在没有在选择秘卷，无法重抽。", "gray")),
            "execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #run ab_dmode matches 0 run "
            + tellraw("@s", text("起始秘卷固定，不可重抽；之后每波都可以重抽。", "yellow")),
            "execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #run ab_dmode matches 1.. "
            "if score #t2 ab_tmp matches 1 run function abyss:run/reroll_free",
            "execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #run ab_dmode matches 1.. "
            "if score #t2 ab_tmp matches 0 if score @s ab_gold < #t1 ab_tmp run "
            + tellraw("@s", text("金币不足，重抽需要 ", "yellow"), sc("#t1", "ab_tmp"), text(" 金。", "yellow")),
            "execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #run ab_dmode matches 1.. "
            "if score #t2 ab_tmp matches 0 if score @s ab_gold >= #t1 ab_tmp run function abyss:run/reroll_do",
        )
        p.fn(
            "run/reroll_free",
            "scoreboard players set #run ab_free_reroll 0",
            "function abyss:draft/roll",
            "function abyss:draft/show",
            tellraw("@s", text("[旧牌匣] ", "gold", bold=True), text("本局首次重抽免费。", "green")),
            "playsound minecraft:ui.button.click master @s ~ ~ ~ 0.7 1.2",
        )
        p.fn(
            "run/reroll_do",
            "scoreboard players operation @s ab_gold -= #t1 ab_tmp",
            "function abyss:draft/roll",
            "function abyss:draft/show",
            "playsound minecraft:ui.button.click master @s ~ ~ ~ 0.7 1.2",
        )

    def build_advance_and_skills(self) -> None:
        p = self.pack
        p.fn(
            "run/advance",
            "# M1-2: after picking a card, walk to the next room instead of spawning in place",
            "scoreboard players set #run ab_next 0",
            "execute if score #run ab_stage matches 1 run scoreboard players set #run ab_next 2",
            "execute if score #run ab_stage matches 2 run scoreboard players set #run ab_next 3",
            "execute if score #run ab_stage matches 3 run scoreboard players set #run ab_next 9",
            "function abyss:room/walk_prompt",
            "scoreboard players set #run ab_phase 6",
        )
        # act_intro
        p.fn("run/act_intro", "title @s times 10 45 10")
        for act in sorted(self.game["acts"], key=lambda a: a["id"]):
            p.fn("run/act_intro",
                 f"execute if score #run ab_act matches {act['id']} run "
                 + title("@s", "title", text(f"第{'一二三四五六七八九'[act['id'] - 1]}幕 · {act['name']}", act["color"], bold=True)))
            p.fn("run/act_intro",
                 f"execute if score #run ab_act matches {act['id']} run "
                 + title("@s", "subtitle", text(act["subtitle"], "gray")))
        act_gold_lines = [f"execute {cond} run scoreboard players add @s ab_gold {int(val)}"
                          for _, cond, val in self.relics_with("act_gold")]
        # C3 备份弦（act_arrows）：每幕开始给箭（与商人的印章 act_gold 同注入点 run/act_intro）
        act_arrow_lines = [f"execute {cond} run give @s {self.arrow_item()} {int(val)}"
                           for _, cond, val in self.relics_with("act_arrows")]
        p.fn("run/act_intro",
             *act_gold_lines,
             *act_arrow_lines,
             # C3-2 契约·偷闲（9）：每幕开始 +6 金（同入 ab_gold_total）
             "execute if score #run ab_contract matches 9 run scoreboard players add @s ab_gold 6",
             "execute if score #run ab_contract matches 9 run scoreboard players add #run ab_gold_total 6",
             # C3-2 契约·贪利（10）：每幕开始 -2 生命，最低 1
             "execute if score #run ab_contract matches 10 run function abyss:contract/greed_act",
             "execute if score #run ab_act matches 2.. run stopsound @s music bounty_abyss:bgm_act1",
             "scoreboard players set #run ab_bphase 0",
             "scoreboard players set #run ab_phx 0",
             "scoreboard players set #run ab_lv15_act 0",
             # C3-2 复苏：每幕重置一次防重标记
             "scoreboard players set #run ab_contract_act 0",
             "scoreboard players set #run ab_newact 0",
             "playsound minecraft:entity.ender_dragon.growl master @s ~ ~ ~ 0.5 0.8")

        # buy heal
        cost = self.player["heal_cost"]
        amp = self.player["heal_amp"]
        hp = 4 * (amp + 1)
        p.fn(
            "run/buy_heal",
            "execute unless entity @s[tag=ab_owner] run " + tellraw("@s", text("你不在悬赏中。", "gray")),
            "execute if entity @s[tag=ab_owner] unless score #run ab_phase matches 2 run "
            + tellraw("@s", text("只能在挑选秘卷时治疗。", "yellow")),
            "execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 unless score #run ab_dmode matches 2 run "
            + tellraw("@s", text("休整只在首领战后的秘卷奖励中出现。", "yellow")),
            "execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #run ab_dmode matches 2 "
            "if score #run ab_heal_used matches 1.. run "
            + tellraw("@s", text("本幕休整已经使用过了。", "yellow")),
            f"execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #run ab_dmode matches 2 "
            f"if score #run ab_heal_used matches 0 if score @s ab_gold matches ..{cost - 1} run "
            + tellraw("@s", text(f"金币不足，治疗需要 {cost} 金。", "yellow")),
            f"execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #run ab_dmode matches 2 "
            f"if score #run ab_heal_used matches 0 if score @s ab_gold matches {cost}.. "
            "run function abyss:run/buy_heal_do",
        )
        p.fn(
            "run/buy_heal_do",
            "scoreboard players set #h ab_tmp 0",
            "execute store result score #h ab_tmp run data get entity @s Health 1",
            "execute if score #h ab_tmp >= #run ab_maxhp run " + tellraw("@s", text("生命已满，无需治疗。", "gray")),
            "execute if score #h ab_tmp < #run ab_maxhp run scoreboard players remove @s ab_gold " + str(cost),
            "execute if score #h ab_tmp < #run ab_maxhp run scoreboard players add #run ab_heal_used 1",
            f"execute if score #h ab_tmp < #run ab_maxhp run effect give @s minecraft:instant_health 1 {amp} true",
            "execute if score #h ab_tmp < #run ab_maxhp run playsound minecraft:item.honey_bottle.drink master @s ~ ~ ~ 0.8 1.0",
            "execute if score #h ab_tmp < #run ab_maxhp run " + tellraw(
                "@s", text(f"花费 {cost} 金币，回复 {hp} 点生命（本幕休整已用）。", "green")),
            "execute if score #h ab_tmp < #run ab_maxhp run function abyss:draft/show",
        )
        # remove accidental trailing space artifact cleanly
        p.functions["run/buy_heal_do"] = [l.rstrip() for l in p.functions["run/buy_heal_do"]]

        # skill cast functions
        self.build_skills()

    def build_skills(self) -> None:
        p = self.pack
        # Skill modifiers are computed at cast time so V2+ cards and synergies compose freely.
        dispatch = []
        built: set[int] = set()
        ranger_skills = [s for s in sorted(self.game["skills"], key=lambda s: s["id"])
                         if s.get("kind") == "ranger"]
        if ranger_skills:
            self._build_ranger_shared(p)
        for cls in sorted(self.game["classes"], key=lambda c: c["id"]):
            skill = self.skill_by_id[cls["skill"]]
            dispatch.append(
                f"execute if score #run ab_class matches {cls['id']} run function abyss:skill/use/{skill['id']}")
            if skill["id"] in built:
                continue
            built.add(skill["id"])
            if skill.get("kind") == "ranger":
                # C3-3：游侠技能（箭雨/追猎/穿云/回风）走独立的箭矢/猎印/多槽冷却生成器
                self._build_ranger_skill(skill, p)
                continue
            sid = skill["id"]
            key = skill.get("key", "")
            cap_damage = int(skill.get("cap_damage", 10))
            cap_radius = int(skill.get("cap_radius", 6))
            min_cd = int(skill.get("min_cooldown", 60))
            has_echo = key == "shockwave" and 21 in self.card_by_id
            has_slayer = key == "shockwave" and 27 in self.card_by_id
            max_all_bonus = 2 if has_echo else 0
            max_spec_bonus = 2 if has_slayer else 0
            # Every damage rider is merged into ONE /damage call per enemy. Chaining two
            # /damage commands in the same tick loses the second hit to hurt invulnerability.
            for rad in range(1, cap_radius + 1):
                for dmg in range(1, cap_damage + max_all_bonus + 1):
                    p.fn(
                        f"skill/{sid}/strike/{dmg}/{rad}",
                        f"# {skill['name']} normal strike: {dmg} damage / {rad} blocks (non-elite, non-boss)",
                        f"execute at @s as @e[tag=ab_enemy,distance=..{rad},tag=!ab_elite,tag=!ab_boss] "
                        f"run damage @s {dmg} minecraft:player_attack by @a[tag=ab_owner,limit=1]",
                        f"execute if entity @e[tag=ab_enemy,distance=..{rad},tag=!ab_elite,tag=!ab_boss] "
                        f"run playsound bounty_abyss:sfx_hit master @s ~ ~ ~ 0.55 1.0",
                    )
                for dmg in range(1, cap_damage + max_all_bonus + max_spec_bonus + 1):
                    p.fn(
                        f"skill/{sid}/special/{dmg}/{rad}",
                        f"# {skill['name']} champion strike: {dmg} damage / {rad} blocks (elite and boss)",
                        f"execute at @s as @e[tag=ab_enemy,distance=..{rad},tag=ab_elite] "
                        f"run damage @s {dmg} minecraft:player_attack by @a[tag=ab_owner,limit=1]",
                        f"execute at @s as @e[tag=ab_enemy,distance=..{rad},tag=ab_boss] "
                        f"run damage @s {dmg} minecraft:player_attack by @a[tag=ab_owner,limit=1]",
                        f"execute if entity @e[tag=ab_enemy,distance=..{rad},tag=ab_elite] "
                        f"run playsound bounty_abyss:sfx_hit master @s ~ ~ ~ 0.55 1.0",
                        f"execute if entity @e[tag=ab_enemy,distance=..{rad},tag=ab_boss] "
                        f"run playsound bounty_abyss:sfx_hit master @s ~ ~ ~ 0.55 1.0",
                    )
                effects = skill.get("enemy_effects", [])
                if effects:
                    p.fn(
                        f"skill/{sid}/effects/{rad}",
                        *[
                            f"execute at @s as @e[tag=ab_enemy,distance=..{rad}] run effect give @s minecraft:{eff['id']} "
                            f"{int(eff.get('seconds', 3))} {int(eff.get('amp', 0))} true"
                            for eff in effects
                        ],
                    )
                if key == "shockwave" and 23 in self.card_by_id:
                    p.fn(f"skill/{sid}/venom1/{rad}",
                         f"execute at @s as @e[tag=ab_enemy,distance=..{rad}] run effect give @s minecraft:poison 4 0 true")
                    p.fn(f"skill/{sid}/venom2/{rad}",
                         f"execute at @s as @e[tag=ab_enemy,distance=..{rad}] run effect give @s minecraft:poison 5 1 true")
            use = [
                "# Cast profile: base + card levels + active synergies, then caps.",
                f"scoreboard players set #dmg ab_tmp {int(skill['base_damage'])}",
                f"scoreboard players set #rad ab_tmp {int(skill['base_radius'])}",
                f"scoreboard players set #cd ab_tmp {int(skill['base_cooldown'])}",
            ]
            for field, var, op in (("card_damage", "#dmg", "+="),
                                   ("card_radius", "#rad", "+="),
                                   ("card_cooldown", "#cd", "-=")):
                for cid_str, per in skill.get(field, {}).items():
                    cid = int(cid_str)
                    use += [
                        f"scoreboard players set #t1 ab_tmp {int(per)}",
                        f"scoreboard players operation #t1 ab_tmp *= #run ab_lv{cid}",
                        f"scoreboard players operation {var} ab_tmp {op} #t1 ab_tmp",
                    ]
            for i, syn in enumerate(self.synergies, start=1):
                effs = syn.get("effects", {})
                if effs.get("skill_damage"):
                    use.append(f"execute if score #run ab_syn{i} matches 1 run "
                               f"scoreboard players add #dmg ab_tmp {int(effs['skill_damage'])}")
                if effs.get("skill_radius"):
                    use.append(f"execute if score #run ab_syn{i} matches 1 run "
                               f"scoreboard players add #rad ab_tmp {int(effs['skill_radius'])}")
                if effs.get("skill_cooldown"):
                    use.append(f"execute if score #run ab_syn{i} matches 1 run "
                               f"scoreboard players remove #cd ab_tmp {int(effs['skill_cooldown'])}")
            # C3 砺石（skill_damage）：余震与箭技共用；游侠技能由 C3-3 同样读取 relics_with("skill_damage")
            for _, cond, val in self.relics_with("skill_damage"):
                use.append(f"execute {cond} run scoreboard players add #dmg ab_tmp {int(val)}")
            for _, cond, val in self.relics_with("skill_cooldown"):
                use.append(f"execute {cond} run scoreboard players remove #cd ab_tmp {int(val)}")
            # C3 契约 7「轻装」：全部主动技能冷却缩短 15 tick（4 槽统一，受各自下限约束）
            use.append("execute if score #run ab_contract matches 7 run scoreboard players remove #cd ab_tmp 15")
            use += [
                f"execute if score #dmg ab_tmp matches {cap_damage + 1}.. run scoreboard players set #dmg ab_tmp {cap_damage}",
                "execute if score #dmg ab_tmp matches ..0 run scoreboard players set #dmg ab_tmp 1",
                f"execute if score #rad ab_tmp matches {cap_radius + 1}.. run scoreboard players set #rad ab_tmp {cap_radius}",
                "execute if score #rad ab_tmp matches ..0 run scoreboard players set #rad ab_tmp 1",
                # C3-2 契约·轻装（7）：主动技能冷却 -15 tick（不低于各自下限；
                # 游侠 ab_cd2/3/4 的 -15 由 B 线按同一契约键处理）
                "execute if score #run ab_contract matches 7 run scoreboard players remove #cd ab_tmp 15",
                f"execute if score #cd ab_tmp matches ..{min_cd - 1} run scoreboard players set #cd ab_tmp {min_cd}",
            ]
            # Count targets once, before any damage: echo_core needs the pre-hit count.
            for rad in range(1, cap_radius + 1):
                use.append(
                    f"execute if score #rad ab_tmp matches {rad} at @s store result score #hits ab_tmp "
                    f"if entity @e[tag=ab_enemy,distance=..{rad}]")
            if key == "shockwave" and 13 in self.card_by_id:
                # killstreak: -20 ticks per 5 kills per level, still respecting the cooldown floor
                use += [
                    "scoreboard players set #t1 ab_tmp 0",
                    "scoreboard players operation #t1 ab_tmp = #run ab_kills",
                    "scoreboard players set #t2 ab_tmp 5",
                    "scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp",
                    "scoreboard players set #t2 ab_tmp 20",
                    "scoreboard players operation #t1 ab_tmp *= #t2 ab_tmp",
                    "scoreboard players operation #t1 ab_tmp *= #run ab_lv13",
                    "scoreboard players operation #cd ab_tmp -= #t1 ab_tmp",
                    f"execute if score #cd ab_tmp matches ..{min_cd - 1} run scoreboard players set #cd ab_tmp {min_cd}",
                ]
            use += [
                "scoreboard players set #b_all ab_tmp 0",
                "scoreboard players set #b_spec ab_tmp 0",
            ]
            if has_echo:
                use.append("execute if score #run ab_lv21 matches 1.. if score #hits ab_tmp matches 3.. "
                           "run scoreboard players set #b_all ab_tmp 2")
            if has_slayer:
                use.append("execute if score #run ab_lv27 matches 1.. run scoreboard players set #b_spec ab_tmp 2")
            use += [
                "scoreboard players operation #tdmg ab_tmp = #dmg ab_tmp",
                "scoreboard players operation #tdmg ab_tmp += #b_all ab_tmp",
                "scoreboard players operation #sdmg ab_tmp = #tdmg ab_tmp",
                "scoreboard players operation #sdmg ab_tmp += #b_spec ab_tmp",
                "scoreboard players operation #run ab_cooldown = #cd ab_tmp",
            ]
            for rad in range(1, cap_radius + 1):
                for dmg in range(1, cap_damage + max_all_bonus + 1):
                    use.append(f"execute if score #tdmg ab_tmp matches {dmg} if score #rad ab_tmp matches {rad} "
                               f"run function abyss:skill/{sid}/strike/{dmg}/{rad}")
                for dmg in range(1, cap_damage + max_all_bonus + max_spec_bonus + 1):
                    use.append(f"execute if score #sdmg ab_tmp matches {dmg} if score #rad ab_tmp matches {rad} "
                               f"run function abyss:skill/{sid}/special/{dmg}/{rad}")
                if skill.get("enemy_effects"):
                    use.append(f"execute if score #rad ab_tmp matches {rad} run function abyss:skill/{sid}/effects/{rad}")
            if key == "shockwave":
                if has_echo:
                    use += [
                        "execute if score #run ab_lv21 matches 1.. if score #hits ab_tmp matches 3.. "
                        "at @s run effect give @s minecraft:absorption 5 0 true",
                        "execute if score #run ab_lv21 matches 1.. if score #hits ab_tmp matches 3.. "
                        "at @s run particle minecraft:witch ~ ~1.2 ~ 0.5 0.4 0.5 0.03 16 normal",
                    ]
                if has_slayer:
                    use.append("execute if score #run ab_lv27 matches 1.. at @s run particle minecraft:crit "
                               "~ ~1.2 ~ 0.4 0.4 0.4 0.04 12 normal")
                if 23 in self.card_by_id:
                    for rad in range(1, cap_radius + 1):
                        use.append(f"execute if score #run ab_lv23 matches 1 if score #rad ab_tmp matches {rad} "
                                   f"run function abyss:skill/{sid}/venom1/{rad}")
                        use.append(f"execute if score #run ab_lv23 matches 2 if score #rad ab_tmp matches {rad} "
                                   f"run function abyss:skill/{sid}/venom2/{rad}")
            if skill.get("self_heal_amp") and int(skill.get("self_heal_amp", 0)) > 0:
                use.append(f"effect give @s minecraft:instant_health 1 {int(skill['self_heal_amp'])} true")
            use += [
                f"execute at @s run particle {skill['particle']} ~ ~1.2 ~ 0.1 0.1 0.1 0 1 normal",
                "execute at @s run particle minecraft:crit ~ ~1.2 ~ 2.6 0.5 2.6 0.05 50 normal",
                "execute at @s run particle minecraft:end_rod ~ ~1.0 ~ 2.0 0.3 1.8 0.02 24 normal",
                f"playsound {skill['sound']} master @s ~ ~ ~ 0.7 1.1",
            ]
            if key == "shockwave" and 22 in self.card_by_id:
                use.append("execute if score #run ab_lv22 matches 1.. run damage @s 1 minecraft:magic")
            p.fn(f"skill/use/{sid}", *use)
        # C3-3：其余游侠技能（3 追猎箭 / 4 穿云箭 / 5 回风）不在 classes[].skill 里，统一补齐
        for skill in ranger_skills:
            if skill["id"] in built:
                continue
            built.add(skill["id"])
            self._build_ranger_skill(skill, p)
        p.fn("skill/cast", *dispatch)

    # ----- C3-3 ranger skills (arrows economy / mark / independent cooldown slots)

    def _build_ranger_shared(self, p: Pack) -> None:
        """Shared ranger helpers: marks, shot counters, arrow counting, relics, cards tail."""
        # 猎印挂印（execute as 目标；#mk ab_tmp = 新持续秒数）：仅刷新为较长者，并加实体 tag ab_mark
        p.fn(
            "ranger/mark_apply",
            "# C3-3 猎印：挂印/刷新（#mk ab_tmp = 秒数，同一目标取较长者）；实体 tag + 分数 ab_mark",
            "scoreboard players add @s ab_mark 0",
            "execute if score @s ab_mark < #mk ab_tmp run scoreboard players operation @s ab_mark = #mk ab_tmp",
            "tag @s add ab_mark",
        )
        # 每 20 tick 扫 @e[tag=ab_mark] 减 1 秒，归零去 tag
        p.fn(
            "ranger/mark_decay",
            "# C3-3 猎印衰减（每 20 tick 调用一次）：剩余秒 -1，归零去 tag",
            "execute as @e[tag=ab_mark] run scoreboard players remove @s ab_mark 1",
            "execute as @e[tag=ab_mark] if score @s ab_mark matches ..0 run tag @s remove ab_mark",
        )
        # 箭矢实时计数（与 C3 §1.1 一致：clear ... 0 只统计不清除，实机语义未验证）
        p.fn(
            "ranger/count_arrows",
            "# C3-3 箭矢计数：clear @s minecraft:arrow 0 只统计不清除（实机未验）",
            "execute store result score #run ab_arrows run clear @s minecraft:arrow 0",
        )
        # 踏风（卡 34）：释放箭技后速度 I 2/3/4 秒
        p.fn(
            "ranger/wind_step",
            "# C3-3 踏风（卡 34）：每次释放箭技后获得速度 I 2/3/4 秒（不含回风）",
            "execute if score #run ab_lv34 matches 1 run effect give @s minecraft:speed 2 0 true",
            "execute if score #run ab_lv34 matches 2 run effect give @s minecraft:speed 3 0 true",
            "execute if score #run ab_lv34 matches 3 run effect give @s minecraft:speed 4 0 true",
        )
        # 连珠（卡 39）：每 3 次箭技后的下一发消耗蓄能并清零，否则计数 +1（上限 3）
        p.fn(
            "ranger/volley_tick",
            "# C3-3 连珠（卡 39）：本次施放若消耗蓄能（#vl=1）则清零，否则计数 +1（封顶 3）",
            "execute if score #vl ab_tmp matches 1 run scoreboard players set #run ab_lz 0",
            "execute if score #vl ab_tmp matches 0 if score #run ab_lz matches ..2 run scoreboard players add #run ab_lz 1",
        )
        # 续弦（卡 32）：每 3 / 2 击杀回 1 箭（on_kills 调用；仅游侠）
        p.fn(
            "ranger/on_kill",
            "# C3-3 续弦（卡 32）：每 3 击杀（2 级每 2 击杀）回复 1 支箭",
            "scoreboard players set #t1 ab_tmp 0",
            "execute if score #run ab_lv32 matches 1 run scoreboard players operation #t1 ab_tmp = #run ab_kills",
            "execute if score #run ab_lv32 matches 1 run scoreboard players set #t2 ab_tmp 3",
            "execute if score #run ab_lv32 matches 1 run scoreboard players operation #t1 ab_tmp %= #t2 ab_tmp",
            "execute if score #run ab_lv32 matches 1 if score #t1 ab_tmp matches 0 run "
            f"give @s {self.arrow_item()} 1",
            "execute if score #run ab_lv32 matches 2 run scoreboard players operation #t1 ab_tmp = #run ab_kills",
            "execute if score #run ab_lv32 matches 2 run scoreboard players set #t2 ab_tmp 2",
            "execute if score #run ab_lv32 matches 2 run scoreboard players operation #t1 ab_tmp %= #t2 ab_tmp",
            "execute if score #run ab_lv32 matches 2 if score #t1 ab_tmp matches 0 run "
            f"give @s {self.arrow_item()} 1",
        )
        # 猎风（卡 33）：每次击杀使追猎箭冷却 -10 tick/级，最低 30 tick（只对 >30 的剩余冷却生效）
        p.fn(
            "ranger/hunt_wind",
            "# C3-3 猎风（卡 33）：每次击杀 ab_cd2 -10 tick/级，剩余冷却不低过 30 tick",
            "scoreboard players set #t1 ab_tmp 10",
            "scoreboard players operation #t1 ab_tmp *= #run ab_lv33",
            "scoreboard players operation #t2 ab_tmp = #run ab_cd2",
            "scoreboard players operation #t2 ab_tmp -= #t1 ab_tmp",
            "execute if score #run ab_cd2 matches 31.. if score #t2 ab_tmp matches ..29 run scoreboard players set #t2 ab_tmp 30",
            "execute if score #run ab_cd2 matches 31.. run scoreboard players operation #run ab_cd2 = #t2 ab_tmp",
        )
        # 弓/弩射击计次差值检测：ab_shot / ab_bolt 为 minecraft.used 统计，用 #shot_prev/#bolt_prev 记上一 tick
        p.fn(
            "ranger/shot",
            "# C3-3 弓射击计次命中：去抖锁 2 tick；战斗阶段且 ab_cd2 就绪时释放追猎箭",
            "scoreboard players set #run ab_shot_lock 2",
            "execute if score #run ab_phase matches 1 if score #run ab_cd2 matches 0 run function abyss:skill/use/3",
        )
        p.fn(
            "ranger/bolt",
            "# C3-3 弩射击计次命中：去抖锁 2 tick；战斗阶段且 ab_cd3 就绪时释放穿云箭",
            "scoreboard players set #run ab_shot_lock 2",
            "execute if score #run ab_phase matches 1 if score #run ab_cd3 matches 0 run function abyss:skill/use/4",
        )
        # 回风匣（遗物 17）：每波首次箭矢 <4 时补到 8（below/to 由遗物数据生成）
        refill = None
        for relic in self.relics:
            spec = relic.get("effects", {}).get("arrow_refill")
            if spec:
                refill = (relic, spec)
                break
        if refill:
            relic, spec = refill
            below, to = int(spec["below"]), int(spec["to"])
            cond = self.relic_cond(relic["id"])
            lines = [
                "# C3-3 回风匣（遗物 17）：每波首次箭矢少于 below 时补到 to（按当前数量补足）",
                f"execute {cond} if score #refill17 ab_relic{relic['id']} matches 0 run function abyss:ranger/count_arrows",
                "scoreboard players set #ok ab_tmp 0",
                f"execute {cond} if score #refill17 ab_relic{relic['id']} matches 0 if score #run ab_arrows matches ..{below - 1} run scoreboard players set #ok ab_tmp 1",
            ]
            for a in range(0, below):
                lines.append(
                    f"execute if score #ok ab_tmp matches 1 if score #run ab_arrows matches {a} run "
                    f"give @s {self.arrow_item()} {to - a}")
            lines += [
                f"execute if score #ok ab_tmp matches 1 run scoreboard players set #run ab_arrows {to}",
                f"execute if score #ok ab_tmp matches 1 run scoreboard players set #refill17 ab_relic{relic['id']} 1",
            ]
            p.fn("ranger/refill17", *lines)
        # 每 tick（仅游侠）：射击差值检测 + 猎印每 20 tick 衰减 + 回风匣补箭
        tick_lines = [
            "# C3-3 游侠 run/tick：弓/弩计次差值检测（ab_shot_lock 去抖）",
            "execute if score #run ab_shot_lock matches 0 if score @s ab_shot > #shot_prev ab_shot run function abyss:ranger/shot",
            "execute if score #run ab_shot_lock matches 0 if score @s ab_bolt > #bolt_prev ab_bolt run function abyss:ranger/bolt",
            "scoreboard players operation #shot_prev ab_shot = @s ab_shot",
            "scoreboard players operation #bolt_prev ab_bolt = @s ab_bolt",
            "# 猎印每 20 tick 递减 1 秒（#run ab_time % 20 == 0）",
            "scoreboard players operation #t1 ab_tmp = #run ab_time",
            "scoreboard players set #t2 ab_tmp 20",
            "scoreboard players operation #t1 ab_tmp %= #t2 ab_tmp",
            "execute if score #t1 ab_tmp matches 0 run function abyss:ranger/mark_decay",
        ]
        if refill:
            rid = refill[0]["id"]
            tick_lines.append(f"execute if score #run ab_relic{rid} matches 1 if score #refill17 ab_relic{rid} matches 0 run function abyss:ranger/refill17")
        p.fn("ranger/tick", *tick_lines)
        # 开局/波始/波清
        p.fn(
            "ranger/start",
            "# C3-3 游侠开局：同步起手箭数到 ab_arrows",
            "function abyss:ranger/count_arrows",
        )
        p.fn(
            "ranger/wave_start",
            "# C3-3 游侠波始：被动「远目」0 箭补到 8 支；重置回风匣每波补箭旗标（9/15 波始发箭已先结算）",
            "function abyss:ranger/count_arrows",
            "scoreboard players set #ok ab_tmp 0",
            "execute if score #run ab_arrows matches 0 run scoreboard players set #ok ab_tmp 1",
            "execute if score #ok ab_tmp matches 1 run scoreboard players set #run ab_arrows 8",
            f"execute if score #ok ab_tmp matches 1 run give @s {self.arrow_item()} 8",
            "scoreboard players set #refill17 ab_relic17 0",
        )

    def _ranger_cooldown_lines(self, skill: dict) -> list[str]:
        """Ranger cooldown profile: base - card_cooldown*lv - synergy - relic skill_cooldown - contract 7, clamped."""
        min_cd = int(skill.get("min_cooldown", 60))
        lines = [f"scoreboard players set #cd ab_tmp {int(skill['base_cooldown'])}"]
        for cid_str, per in skill.get("card_cooldown", {}).items():
            cid = int(cid_str)
            lines += [
                f"scoreboard players set #t1 ab_tmp {int(per)}",
                f"scoreboard players operation #t1 ab_tmp *= #run ab_lv{cid}",
                "scoreboard players operation #cd ab_tmp -= #t1 ab_tmp",
            ]
        for i, syn in enumerate(self.synergies, start=1):
            eff = syn.get("effects", {}).get("skill_cooldown")
            if eff:
                lines.append(f"execute if score #run ab_syn{i} matches 1 run scoreboard players remove #cd ab_tmp {int(eff)}")
        for _, cond, val in self.relics_with("skill_cooldown"):
            lines.append(f"execute {cond} run scoreboard players remove #cd ab_tmp {int(val)}")
        lines += [
            "# C3 契约 7「轻装」：冷却 -15 tick（下限之前结算）",
            "execute if score #run ab_contract matches 7 run scoreboard players remove #cd ab_tmp 15",
            f"execute if score #cd ab_tmp matches ..{min_cd - 1} run scoreboard players set #cd ab_tmp {min_cd}",
        ]
        return lines

    def _ranger_profile_lines(self, skill: dict) -> list[str]:
        """Ranger cast profile into #run ab_sdmg (base+flat+lowhp+volley), #rm (mark bonus), #rl (far bonus), #rad, #mk."""
        lines = [
            f"# C3-3 {skill['name']} 档案：基础 + 卡/遗物/协同 + 条件；带印/远距在逐目标 hit 中结算并封顶",
            "scoreboard players set #vl ab_tmp 0",
        ]
        if int(skill.get("base_damage", 0)) > 0:
            lines.append(f"scoreboard players set #run ab_sdmg {int(skill['base_damage'])}")
            for cid_str, per in skill.get("card_damage", {}).items():
                cid = int(cid_str)
                lines += [
                    f"scoreboard players set #t1 ab_tmp {int(per)}",
                    f"scoreboard players operation #t1 ab_tmp *= #run ab_lv{cid}",
                    "scoreboard players operation #run ab_sdmg += #t1 ab_tmp",
                ]
            # 砺石（遗物 11）与协同 skill_damage 与卡面加伤累加进同一值
            for _, cond, val in self.relics_with("skill_damage"):
                lines.append(f"execute {cond} run scoreboard players add #run ab_sdmg {int(val)}")
            for i, syn in enumerate(self.synergies, start=1):
                eff = syn.get("effects", {}).get("skill_damage")
                if eff:
                    lines.append(f"execute if score #run ab_syn{i} matches 1 run scoreboard players add #run ab_sdmg {int(eff)}")
            # 逆鳞（卡 35）：生命不高于一半时 +2/级（进箭技总伤后再封顶）
            for cid_str, per in skill.get("card_low_hp_damage", {}).items():
                cid = int(cid_str)
                lines += [
                    "scoreboard players set #h ab_tmp 0",
                    "execute store result score #h ab_tmp run data get entity @s Health 1",
                    "scoreboard players set #t1 ab_tmp 1",
                    "scoreboard players operation #t1 ab_tmp *= #run ab_maxhp",
                    "scoreboard players set #t2 ab_tmp 2",
                    "scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp",
                    f"scoreboard players set #t2 ab_tmp {int(per)}",
                    f"scoreboard players operation #t2 ab_tmp *= #run ab_lv{cid}",
                    "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run scoreboard players operation #run ab_sdmg += #t2 ab_tmp",
                ]
            # 连珠（卡 39）：ab_lz==3 且持有时本发 +2/级并置 #vl=1 供 volley_tick 清零
            for cid_str, per in skill.get("card_volley_damage", {}).items():
                cid = int(cid_str)
                lines += [
                    f"execute if score #run ab_lz matches 3 if score #run ab_lv{cid} matches 1.. run scoreboard players set #vl ab_tmp 1",
                    f"scoreboard players set #t1 ab_tmp {int(per)}",
                    f"execute if score #vl ab_tmp matches 1 run scoreboard players operation #t1 ab_tmp *= #run ab_lv{cid}",
                    "execute if score #vl ab_tmp matches 1 run scoreboard players operation #run ab_sdmg += #t1 ab_tmp",
                ]
            # 带印加伤 #rm：卡 29/41/42 + 遗物 13/16 mark_damage + 穿云自带 marked_bonus
            lines.append("scoreboard players set #rm ab_tmp 0")
            for cid_str, per in skill.get("card_mark_damage", {}).items():
                cid = int(cid_str)
                lines += [
                    f"scoreboard players set #t1 ab_tmp {int(per)}",
                    f"scoreboard players operation #t1 ab_tmp *= #run ab_lv{cid}",
                    "scoreboard players operation #rm ab_tmp += #t1 ab_tmp",
                ]
            for _, cond, val in self.relics_with("mark_damage"):
                lines.append(f"execute {cond} run scoreboard players add #rm ab_tmp {int(val)}")
            if int(skill.get("marked_bonus", 0)) > 0:
                lines.append(f"scoreboard players add #rm ab_tmp {int(skill['marked_bonus'])}")
            # 长弦（卡 40）：8 格以外的目标加伤 #rl（追猎/穿云）
            lines.append("scoreboard players set #rl ab_tmp 0")
            for cid_str, per in skill.get("card_long_damage", {}).items():
                cid = int(cid_str)
                lines += [
                    f"scoreboard players set #t1 ab_tmp {int(per)}",
                    f"scoreboard players operation #t1 ab_tmp *= #run ab_lv{cid}",
                    "scoreboard players operation #rl ab_tmp += #t1 ab_tmp",
                ]
            # 猎印持续秒数 #mk：技能基础 + 追猎铭文(31) 2/级 + 鹰眼(37) 1/级 + 遗物 mark_duration/20
            if skill.get("mark_seconds"):
                lines += [
                    f"scoreboard players set #mk ab_tmp {int(skill['mark_seconds'])}",
                    "scoreboard players set #t1 ab_tmp 2",
                    "scoreboard players operation #t1 ab_tmp *= #run ab_lv31",
                    "scoreboard players operation #mk ab_tmp += #t1 ab_tmp",
                    "scoreboard players operation #mk ab_tmp += #run ab_lv37",
                ]
                for _, cond, val in self.relics_with("mark_duration"):
                    sec = int(round(float(val) / 20.0))
                    if sec > 0:
                        lines.append(f"execute {cond} run scoreboard players add #mk ab_tmp {sec}")
        if int(skill.get("cap_radius", 0)) > 0:
            cap_rad = int(skill["cap_radius"])
            lines.append(f"scoreboard players set #rad ab_tmp {int(skill['base_radius'])}")
            for cid_str, per in skill.get("card_radius", {}).items():
                cid = int(cid_str)
                lines += [
                    f"scoreboard players set #t1 ab_tmp {int(per)}",
                    f"scoreboard players operation #t1 ab_tmp *= #run ab_lv{cid}",
                    "scoreboard players operation #rad ab_tmp += #t1 ab_tmp",
                ]
            for i, syn in enumerate(self.synergies, start=1):
                eff = syn.get("effects", {}).get("skill_radius")
                if eff:
                    lines.append(f"execute if score #run ab_syn{i} matches 1 run scoreboard players add #rad ab_tmp {int(eff)}")
            lines += [
                f"execute if score #rad ab_tmp matches {cap_rad + 1}.. run scoreboard players set #rad ab_tmp {cap_rad}",
                "execute if score #rad ab_tmp matches ..0 run scoreboard players set #rad ab_tmp 1",
            ]
        return lines

    def _build_ranger_hit(self, skill: dict, p: Pack) -> None:
        sid = skill["id"]
        cap = int(skill["cap_damage"])
        lines = [
            f"# C3-3 {skill['name']} 逐目标命中：基础 #run ab_sdmg + 带印 #rm + 8 格以外 #rl，随后封顶 {cap}",
            "scoreboard players operation #rd ab_tmp = #run ab_sdmg",
            "execute if entity @s[tag=ab_mark] run scoreboard players operation #rd ab_tmp += #rm ab_tmp",
        ]
        if skill.get("card_long_damage"):
            lines.append("execute if entity @s[distance=8.01..] run scoreboard players operation #rd ab_tmp += #rl ab_tmp")
        lines += [
            f"execute if score #rd ab_tmp matches {cap + 1}.. run scoreboard players set #rd ab_tmp {cap}",
            "execute if score #rd ab_tmp matches ..0 run scoreboard players set #rd ab_tmp 1",
        ]
        for v in range(1, cap + 1):
            lines.append(f"execute if score #rd ab_tmp matches {v} run function abyss:skill/{sid}/strike/{v}")
        p.fn(f"skill/{sid}/hit", *lines)

    def _build_ranger_skill(self, skill: dict, p: Pack) -> None:
        sid = skill["id"]
        key = skill["key"]
        slot_obj = RANGER_CD_OBJECTIVE[skill["cooldown_slot"]]
        name = skill["name"]
        if key == "return_wind":
            cast = [
                f"# C3-3 {name}（技能 {sid}）：回复箭矢 + 速度 I；冷却槽 {slot_obj}",
                f"scoreboard players set #ar ab_tmp {int(skill['base_arrows'])}",
            ]
            for cid_str, per in skill.get("card_arrows", {}).items():
                cid = int(cid_str)
                cast += [
                    f"scoreboard players set #t1 ab_tmp {int(per)}",
                    f"scoreboard players operation #t1 ab_tmp *= #run ab_lv{cid}",
                    "scoreboard players operation #ar ab_tmp += #t1 ab_tmp",
                ]
            cap_arrows = int(skill["cap_arrows"])
            cast.append(f"execute if score #ar ab_tmp matches {cap_arrows + 1}.. run scoreboard players set #ar ab_tmp {cap_arrows}")
            for n in range(1, cap_arrows + 1):
                cast.append(f"execute if score #ar ab_tmp matches {n} run give @s {self.arrow_item()} {n}")
            cast += self._ranger_cooldown_lines(skill)
            cast += [
                f"scoreboard players operation #run {slot_obj} = #cd ab_tmp",
                f"effect give @s minecraft:speed {int(skill.get('speed_seconds', 3))} 0 true",
                "playsound minecraft:block.beacon.power_select master @s ~ ~ ~ 0.7 1.2",
                "function abyss:ranger/count_arrows",
            ]
            p.fn(f"skill/{sid}_cast", *cast)
            p.fn(
                f"skill/use/{sid}",
                f"# C3-3 {name}（技能 {sid}）：/trigger ab_skill set 1 入口；冷却槽 {slot_obj}",
                f"execute if score #run {slot_obj} matches 0 run function abyss:skill/{sid}_cast",
            )
            return
        cap = int(skill["cap_damage"])
        cap_rad = int(skill["cap_radius"])
        marks = bool(skill.get("mark_seconds"))
        mark_card = skill.get("mark_card")
        for dmg in range(1, cap + 1):
            lines = [
                f"# {name} 命中：{dmg} 伤害",
                f"damage @s {dmg} minecraft:player_attack by @a[tag=ab_owner,limit=1]",
            ]
            if marks:
                if mark_card:
                    lines.append(f"execute if score #run ab_lv{int(mark_card)} matches 1.. run function abyss:ranger/mark_apply")
                else:
                    lines.append("function abyss:ranger/mark_apply")
            p.fn(f"skill/{sid}/strike/{dmg}", *lines)
        self._build_ranger_hit(skill, p)
        cast = self._ranger_profile_lines(skill) + self._ranger_cooldown_lines(skill)
        if key == "arrow_rain":
            for rad in range(1, cap_rad + 1):
                cast.append(f"execute if score #rad ab_tmp matches {rad} at @s as @e[tag=ab_enemy,distance=..{rad}] run function abyss:skill/{sid}/hit")
            cast += [
                f"scoreboard players operation #run {slot_obj} = #cd ab_tmp",
                "function abyss:ranger/wind_step",
                "function abyss:ranger/volley_tick",
                "execute at @s run particle minecraft:crit ~ ~1.2 ~ 2.6 0.5 2.6 0.05 30 normal",
                "playsound minecraft:entity.arrow.shoot master @s ~ ~ ~ 0.8 1.0",
            ]
            p.fn(f"skill/{sid}_cast", *cast)
            cost = int(skill["ammo_cost"])
            p.fn(
                f"skill/use/{sid}",
                f"# C3-3 {name}（技能 {sid}）：鱼竿右键入口；冷却槽 {slot_obj}；消耗 {cost} 支箭",
                "function abyss:ranger/count_arrows",
                "scoreboard players set #ok ab_tmp 0",
                f"execute if score #run ab_arrows matches {cost}.. run scoreboard players set #ok ab_tmp 1",
                "execute if score #ok ab_tmp matches 0 run "
                + title("@s", "actionbar", text(f"箭矢不足：{name}需要 {cost} 支箭", "yellow")),
                f"execute if score #ok ab_tmp matches 1 run clear @s minecraft:arrow {cost}",
                f"execute if score #ok ab_tmp matches 1 run scoreboard players remove #run ab_arrows {cost}",
                f"execute if score #ok ab_tmp matches 1 run function abyss:skill/{sid}_cast",
            )
            return
        # stalk_arrow / pierce_cloud：索敌最近 N 个（距离由 #rad 决定）
        targets = int(skill.get("targets", 1))
        for rad in range(1, cap_rad + 1):
            cast.append(
                f"execute if score #rad ab_tmp matches {rad} at @s as "
                f"@e[tag=ab_enemy,distance=..{rad},sort=nearest,limit={targets}] run function abyss:skill/{sid}/hit")
        cast += [
            f"scoreboard players operation #run {slot_obj} = #cd ab_tmp",
            "function abyss:ranger/wind_step",
            "function abyss:ranger/volley_tick",
        ]
        if key == "stalk_arrow":
            cast.append("playsound minecraft:entity.arrow.shoot master @s ~ ~ ~ 0.8 1.1")
        else:
            cast.append("playsound minecraft:item.crossbow.shoot master @s ~ ~ ~ 0.8 1.0")
        p.fn(f"skill/{sid}_cast", *cast)
        trig_note = "ab_shot 弓射击计次" if key == "stalk_arrow" else "ab_bolt 弩射击计次"
        p.fn(
            f"skill/use/{sid}",
            f"# C3-3 {name}（技能 {sid}）：{trig_note} 入口；冷却槽 {slot_obj}",
            f"execute if score #run {slot_obj} matches 0 run function abyss:skill/{sid}_cast",
        )

    def build_cleared_and_finish(self) -> None:
        p = self.pack
        # cleared
        lines = [
            # C4 W1 图鉴：主阶段清场批量解锁敌+区（首行、早于 next_stage/next_act；与 spawn/a{act}s{stage} 同源）
            *[f"execute if score #run ab_act matches {act['id']} if score #run ab_stage matches {stage_key} "
              f"run function abyss:codex/room/a{act['id']}s{stage_key}"
              for act in sorted(self.game["acts"], key=lambda a: a["id"]) for stage_key in ("1", "2", "3")],
            "# run/cleared: phase 1 and zero living enemies",
        ]
        # compute gold and marks into temps by act/stage before changing stage/act
        lines.append("scoreboard players set #gold ab_tmp 0")
        for act in self.game["acts"]:
            for stage_key in ("1", "2"):
                stage = act["stages"][stage_key]
                lines.append(
                    f"execute if score #run ab_act matches {act['id']} if score #run ab_stage matches {stage_key} "
                    f"run scoreboard players set #gold ab_tmp {stage['gold']}")
            lines.append(
                f"execute if score #run ab_act matches {act['id']} if score #run ab_stage matches 3 "
                f"run scoreboard players set #gold ab_tmp {act['boss_gold']}")
        # greed
        if 7 in self.card_by_id:
            lines += [
                "scoreboard players set #t1 ab_tmp 2",
                "scoreboard players operation #t1 ab_tmp *= #run ab_lv7",
                "scoreboard players operation #gold ab_tmp += #t1 ab_tmp",
            ]
        # hunt_instinct (synergy): extra gold per cleared wave
        for _, cond, val in self.active_synergy_flags("wave_gold"):
            lines.append(f"execute {cond} run scoreboard players add #gold ab_tmp {int(val)}")
        for relic, cond, val in self.relics_with("wave_gold"):
            if "wave_arrows" in relic.get("effects", {}):
                continue  # C3 弦音盒/铜弦匣：金币随箭矢在波始发放（run/wave_start），与文案一致
            lines.append(f"execute {cond} run scoreboard players add #gold ab_tmp {int(val)}")
        # scavenger (card 25): one roll per clear, +4 gold and +4 arrows on success
        if 25 in self.card_by_id:
            lines.append("scoreboard players set #scav ab_tmp 0")
            for lvl in range(1, self.card_by_id[25]["max_level"] + 1):
                pred = f"clear/scavenger/{lvl}"
                self.pred_file(pred, 0.25 * lvl)
                lines.append(
                    f"execute if score #run ab_lv25 matches {lvl} if predicate abyss:{pred} "
                    f"run scoreboard players set #scav ab_tmp 1")
            lines.append("execute if score #scav ab_tmp matches 1 run scoreboard players add #gold ab_tmp 4")
        # wave-clear gold penalties: blood_pact (-2/level) and glass_cannon (-3); never below 0
        if 17 in self.card_by_id:
            lines += [
                "scoreboard players set #t1 ab_tmp 2",
                "scoreboard players operation #t1 ab_tmp *= #run ab_lv17",
                "scoreboard players operation #gold ab_tmp -= #t1 ab_tmp",
            ]
        if 24 in self.card_by_id:
            lines.append(
                "execute if score #run ab_lv24 matches 1.. run scoreboard players remove #gold ab_tmp 3")
        lines.append("execute if score #gold ab_tmp matches ..0 run scoreboard players set #gold ab_tmp 0")
        # precision bonus (card 14): health >= 90% of max HP at clear time
        if 14 in self.card_by_id:
            max_lv14 = self.card_by_id[14]["max_level"]
            lines += [
                "scoreboard players set #h ab_tmp 0",
                "execute store result score #h ab_tmp run data get entity @s Health 1",
                "scoreboard players set #t1 ab_tmp 9",
                "scoreboard players operation #t1 ab_tmp *= #run ab_maxhp",
                "scoreboard players set #t2 ab_tmp 0",
                "scoreboard players operation #t2 ab_tmp = #h ab_tmp",
                "scoreboard players set #s ab_tmp 10",
                "scoreboard players operation #t2 ab_tmp *= #s ab_tmp",
            ]
            for lvl in range(1, max_lv14 + 1):
                lines.append(
                    f"execute if score #run ab_lv14 matches {lvl} if score #t2 ab_tmp >= #t1 ab_tmp "
                    f"run scoreboard players add #gold ab_tmp {4 * lvl}")
        # C3-2 契约金币（作用于波清全部金币合计）：1 薄暮 ×1.4（×7/5 向下取整）、
        # 6 重赏 ×1.5（×3/2 向下取整）、8 增援 波清 +4
        for cid, num, den in ((1, 7, 5), (6, 3, 2)):
            lines += [
                f"execute if score #run ab_contract matches {cid} run scoreboard players set #t1 ab_tmp {num}",
                f"execute if score #run ab_contract matches {cid} run scoreboard players set #t2 ab_tmp {den}",
                f"execute if score #run ab_contract matches {cid} run scoreboard players operation #gold ab_tmp *= #t1 ab_tmp",
                f"execute if score #run ab_contract matches {cid} run scoreboard players operation #gold ab_tmp /= #t2 ab_tmp",
            ]
        lines.append("execute if score #run ab_contract matches 8 run scoreboard players add #gold ab_tmp 4")
        # C4 W2 N2 拾荒手：每阶段结算金币 +2（含 Boss；在金币结算后、daily 金币倍率前）
        lines.append("execute if entity @s[tag=ab_unlock_2] run scoreboard players add #gold ab_tmp 2")
        # C4 W3 每日金币倍率（金穗/枯水）：期望位于 W2 N2 +2 之后、入账之前
        lines.append("function abyss:daily/gold_mod")
        lines += [
            "scoreboard players operation @s ab_gold += #gold ab_tmp",
            "scoreboard players operation #run ab_gold_total += #gold ab_tmp",
        ]
        # marks：基础进入 #marks、固定加值进入 #bonus；统一由 marks_award 按
        # 基础 → 契约倍率（猎杀 ×1.5 上取整）→ 固定加值 → 下限 0 结算
        lines.append("scoreboard players set #marks ab_tmp 0")
        lines.append("scoreboard players set #bonus ab_tmp 0")
        for act in self.game["acts"]:
            for stage_key in ("1", "2"):
                stage = act["stages"][stage_key]
                lines.append(
                    f"execute if score #run ab_act matches {act['id']} if score #run ab_stage matches {stage_key} "
                    f"run scoreboard players set #marks ab_tmp {stage['marks']}")
            lines.append(
                f"execute if score #run ab_act matches {act['id']} if score #run ab_stage matches 3 "
                f"run scoreboard players set #marks ab_tmp {act['boss_marks']}")
        # C3 悬赏令残页（boss_marks）：击败首领（第 3 阶段清场）时额外印记（固定加值，在契约倍率之后加入）
        for _, cond, val in self.relics_with("boss_marks"):
            lines.append(f"execute {cond} if score #run ab_stage matches 3 run scoreboard players add #bonus ab_tmp {int(val)}")
        # C4 W3 每日印记：丰碑 +1 → 荒芜 -1（下限 0）→ 入账（主阶段 #marks；岔路印记不变）
        _daily = daily_block(self.game)
        for boon in _daily["boons"]:
            if boon.get("kind") == "stage_marks":
                lines.append(
                    f"execute if score #run ab_daily_on matches 1 if score #run ab_daily_p matches {boon['id']} "
                    f"run scoreboard players add #bonus ab_tmp {int(boon['value'])}")
        for burden in _daily["burdens"]:
            if burden.get("kind") == "stage_marks":
                val = int(burden["value"])
                op = "add" if val > 0 else "remove"
                lines.append(
                    f"execute if score #run ab_daily_on matches 1 if score #run ab_daily_n matches {burden['id']} "
                    f"run scoreboard players {op} #bonus ab_tmp {abs(val)}")
        lines.append("function abyss:marks_award")
        # quiver (card 15): 4 arrows per level after each cleared wave
        arrow_item = self.arrow_item()
        if 15 in self.card_by_id:
            for lvl in range(1, self.card_by_id[15]["max_level"] + 1):
                lines.append(
                    f"execute if score #run ab_lv15 matches {lvl} run give @s {arrow_item} {4 * lvl}")
        # hunt_instinct (synergy): extra arrows per cleared wave
        for _, cond, val in self.active_synergy_flags("wave_arrows"):
            lines.append(f"execute {cond} run give @s {arrow_item} {int(val)}")
        # scavenger (card 25): arrows on the same single roll used for gold above
        if 25 in self.card_by_id:
            lines.append(f"execute if score #scav ab_tmp matches 1 run give @s {arrow_item} 4")
        # second_wind (card 28): check health BEFORE other clear heals, at or below half max HP
        if 28 in self.card_by_id:
            lines += [
                "scoreboard players set #h ab_tmp 0",
                "execute store result score #h ab_tmp run data get entity @s Health 1",
                "scoreboard players set #t1 ab_tmp 1",
                "scoreboard players operation #t1 ab_tmp *= #run ab_maxhp",
                "scoreboard players set #t2 ab_tmp 2",
                "scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp",
                "execute if score #run ab_lv28 matches 2 if score #h ab_tmp <= #t1 ab_tmp run effect give @s minecraft:instant_health 1 0 true",
                "execute if score #run ab_lv28 matches 2 if score #h ab_tmp <= #t1 ab_tmp run effect give @s minecraft:instant_health 1 0 true",
                "execute if score #run ab_lv28 matches 1 if score #h ab_tmp <= #t1 ab_tmp run effect give @s minecraft:instant_health 1 0 true",
            ]
        # C3 赤铜哨（low_wave_heal）：低血时波清额外回复（在其它回复之前判定）
        lines += self._low_wave_heal_lines()
        # wave clear heal: one Instant Health I (4 HP) per unit
        base_heals = int(self.player["wave_clear_heal_amp"])
        for _ in range(base_heals):
            lines.append("effect give @s minecraft:instant_health 1 0 true")
        if 6 in self.card_by_id:
            for lvl in range(1, self.card_by_id[6]["max_level"] + 1):
                for _ in range(lvl):
                    lines.append(f"execute if score #run ab_lv6 matches {lvl} run effect give @s minecraft:instant_health 1 0 true")
        # iron_bastion (synergy): extra heal per cleared wave
        for _, cond, val in self.active_synergy_flags("wave_heal"):
            for _ in range(int(val)):
                lines.append(f"execute {cond} run effect give @s minecraft:instant_health 1 0 true")
        for _, cond, val in self.relics_with("wave_heal"):
            for _ in range(int(val)):
                lines.append(f"execute {cond} run effect give @s minecraft:instant_health 1 0 true")
        lines += [
            "execute at @s run particle minecraft:heart ~ ~1.2 ~ 0.5 0.5 0.5 0.02 6 normal",
            tellraw("@s",
                    text("[深渊] ", "gold", bold=True), text("本波肃清！", "green"),
                    text("  金币 +", "gray"), sc("#gold", "ab_tmp"),
                    text("  印记 +", "gray"), sc("#marks", "ab_tmp")),
            "playsound minecraft:entity.experience_orb.pickup master @s ~ ~ ~ 0.7 1.2",
            "playsound bounty_abyss:sfx_coin master @s ~ ~ ~ 0.7 1.0",
        ]
        # victory check
        lines.append("scoreboard players set #done ab_tmp 0")
        lines.append(
            f"execute if score #run ab_act matches {self.max_acts} if score #run ab_stage matches {self.stages} run function abyss:finish/victory")
        # advance stage / act only if still phase 1
        lines += [
            "execute if score #run ab_phase matches 1 if score #run ab_stage matches 1 run function abyss:run/next_stage",
            "execute if score #run ab_phase matches 1 if score #run ab_stage matches 2 run function abyss:run/go_fork",
            "execute if score #run ab_phase matches 1 if score #run ab_stage matches 3 run function abyss:run/next_act",
        ]
        p.fn("run/cleared_main", *lines)
        p.fn("run/cleared",
             # C3-3 游侠被动「远目」：每波清空额外获得 4 支箭（普通/岔路/裂缝/首领波清都经 run/cleared 一次）
             f"execute if score #run ab_class matches 2 run give @s {arrow_item} 4",
             "execute if score #run ab_node matches 1..2 run function abyss:route/cleared",
             # B8：裂缝战斗清场先发节点奖励（不推进阶段），随后照常结算本阶段
             "execute if score #run ab_rift_fight matches 1..2 run function abyss:rift/cleared",
             "execute if score #run ab_phase matches 1 run function abyss:run/cleared_main")
        p.fn("run/next_stage",
             "scoreboard players add #run ab_stage 1",
             "scoreboard players set #run ab_dmode 1",
             # C4 W3：新阶段开始词缀（先手发牌会清 offer，须在 open_draft 之前）
             "function abyss:daily/on_stage",
             "function abyss:run/open_draft")
        p.fn("run/next_act",
             "scoreboard players add #run ab_act 1",
             "scoreboard players set #run ab_stage 1",
             "scoreboard players set #run ab_newact 1",
             "scoreboard players set #run ab_dmode 2",
             "scoreboard players set #run ab_heal_used 0",
             f"give @s {self.arrow_item()} 16",
             # C4 W3：新阶段开始词缀（先手发牌会清 offer，须在 open_draft 之前）
             "function abyss:daily/on_stage",
             "function abyss:run/open_draft")

        # finish bank / summary / cleanup
        if 10 in self.card_by_id:
            p.fn(
                "finish/contract_penalty",
                "scoreboard players remove #run ab_run_marks 4",
                "execute if score #run ab_run_marks matches ..0 run scoreboard players set #run ab_run_marks 0",
            )
        if 44 in self.card_by_id:
            # C3 积宝（卡 44）：结算时每剩余 10 金币 +1 印记（上限 3），在卡 10 惩罚之后、入账之前
            p.fn(
                "finish/hoard",
                "scoreboard players set #t1 ab_tmp 0",
                "scoreboard players operation #t1 ab_tmp = @s ab_gold",
                "scoreboard players set #t2 ab_tmp 10",
                "scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp",
                "execute if score #t1 ab_tmp matches 4.. run scoreboard players set #t1 ab_tmp 3",
                "scoreboard players operation #run ab_run_marks += #t1 ab_tmp",
            )
        p.fn(
            "finish/bank",
            "execute if score #run ab_lv10 matches 1.. run function abyss:finish/contract_penalty"
            if 10 in self.card_by_id else "# no contract penalty",
            "execute if score #run ab_lv44 matches 1.. run function abyss:finish/hoard"
            if 44 in self.card_by_id else "# no hoard conversion",
            # 结算顺序：基础→契约/遗物倍率→固定加值→积宝→下限 0
            "execute if score #run ab_run_marks matches ..0 run scoreboard players set #run ab_run_marks 0",
            "scoreboard players operation #m ab_tmp = #run ab_run_marks",
            "scoreboard players operation #g ab_tmp = #run ab_gold_total",
            "scoreboard players operation #k ab_tmp = #run ab_kills",
            # C4 W3 每日记分：在 #k 复制之后、@s ab_marks += run_marks 之前（不碰 #m/#g/#k）
            "function abyss:daily/record",
            "execute if score #run ab_run_marks matches 1.. run scoreboard players operation @s ab_marks += #run ab_run_marks",
            "scoreboard players set #run ab_run_marks 0",
        )
        p.fn(
            "finish/summary",
            tellraw("@s", text("──────── 悬赏结算 ────────", "dark_gray")),
            tellraw("@s", text("深渊印记 +", "light_purple", bold=True), sc("#m", "ab_tmp"),
                    text("   金币 +", "yellow"), sc("#g", "ab_tmp"),
                    text("   击杀 ", "gray"), sc("#k", "ab_tmp")),
            tellraw("@s", text("当前总印记：", "gray"), sc("@s", "ab_marks")),
            # C4 W3 每日结算行：末尾 if #run ab_daily_on == 1
            "execute if score #run ab_daily_on matches 1 run function abyss:daily/summary",
        )
        p.fn(
            "finish/victory",
            "scoreboard players set #run ab_daily_win 1",
            f"scoreboard players add #run ab_run_marks {self.player['victory_bonus_marks']}",
            "function abyss:finish/bank",
            "title @s times 10 70 20",
            "title @s title " + J([text("深渊征服者", "gold", bold=True)]),
            "title @s subtitle " + J([text("三幕皆破，王座上的回响终于沉寂。", "yellow")]),
            "playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1.0 1.0",
            # C4 W1：首领图鉴兜底（正常路径由 codex/room/a{act}s3 解锁；调用方守卫防重复）
            *self._codex_boss_fallback_lines(),
            "function abyss:finish/summary",
            "scoreboard players set #st_mode ab_stele 1",
            "function abyss:stele/carve",
            "function abyss:run/cleanup",
            "function abyss:stele/notify",
        )
        p.fn(
            "finish/defeat",
            "function abyss:finish/bank",
            "title @s times 10 60 20",
            "title @s title " + J([text("深渊吞没了你", "red", bold=True)]),
            "title @s subtitle " + J([text("已得印记留了下来，下一次带着构筑回来。", "gray")]),
            "playsound minecraft:entity.wither.death master @s ~ ~ ~ 0.6 1.0",
            "function abyss:finish/summary",
            "scoreboard players set #st_mode ab_stele 2",
            "function abyss:stele/carve",
            "function abyss:run/cleanup",
            "function abyss:stele/notify",
        )
        p.fn(
            "finish/abandon",
            "function abyss:finish/bank",
            "title @s times 5 40 10",
            "title @s title " + J([text("已离开深渊", "gray", bold=True)]),
            "title @s subtitle " + J([text("已获得的印记会保留。", "gray")]),
            "function abyss:finish/summary",
            "scoreboard players set #st_mode ab_stele 3",
            "function abyss:stele/carve",
            "function abyss:run/cleanup",
            "function abyss:stele/notify",
        )
        camp_x, camp_y, camp_z = self.room_center("camp")
        p.fn(
            "run/cleanup",
            "execute in minecraft:overworld run kill @e[tag=ab_enemy]",
            "execute in minecraft:overworld run kill @e[tag=ab_anchor]",
            "execute in minecraft:overworld run kill @e[type=item,x=1840,y=245,z=1870,dx=300,dy=25,dz=250]",
            "function abyss:verb/cleanup",
            "function abyss:presence/cleanup",
            "function abyss:confirm/reset",
            "bossbar set abyss:boss players",
            "bossbar set abyss:boss visible false",
            "stopsound @s music bounty_abyss:bgm_act1",
            "scoreboard objectives setdisplay sidebar",
            "scoreboard players reset * ab_hud",
            f"execute in minecraft:overworld run tp @s {crowd(camp_x)} {crowd(camp_y)} {crowd(camp_z)} 0 0",
            "function abyss:run/clear_kit",
            "function abyss:run/clear_run_effects",
            "effect give @s minecraft:instant_health 1 20 true",
            "scoreboard players set @s ab_gold 0",
            "scoreboard players set @s ab_use 0",
            "scoreboard players operation @s ab_death_seen = @s ab_deaths",
            "tag @s remove ab_owner",
            # C3-2 轻装：结束本局恢复玩家基础最大生命
            "execute if score #run ab_contract matches 7 run attribute @s minecraft:generic.max_health base set 20",
            "function abyss:run/reset_scores",
            "execute store result score @s ab_vita run data get entity @s Health 1",
            # C4 W3：run/cleanup 只清一次性 pending；不碰任何持久字段（ab_daily_* 等）
            "scoreboard players set #daily ab_daily_pending 0",
        )

    # ----- V3: relics / forks / events / shop

    def relic_cond(self, relic_id: int) -> str:
        return f"if score #run ab_relic{relic_id} matches 1"

    def relics_with(self, effect_key: str) -> list[tuple[dict, str, float]]:
        """Return [(relic, cond, value)] for relics that carry effect_key."""
        out = []
        for relic in self.relics:
            val = relic.get("effects", {}).get(effect_key)
            if val:
                out.append((relic, self.relic_cond(relic["id"]), float(val)))
        return out

    def _low_wave_heal_lines(self) -> list[str]:
        """C3 赤铜哨（low_wave_heal）：波清时若生命不高于 threshold×上限，额外回复 heal 点（4 HP 粒度）。"""
        lines: list[str] = []
        for relic in self.relics:
            spec = relic.get("effects", {}).get("low_wave_heal")
            if not spec:
                continue
            cond = self.relic_cond(relic["id"])
            pct = int(round(float(spec["threshold"]) * 100))
            heal = int(spec["heal"])
            lines += [
                "scoreboard players set #h ab_tmp 0",
                "execute store result score #h ab_tmp run data get entity @s Health 1",
                f"scoreboard players set #t1 ab_tmp {pct}",
                "scoreboard players operation #t1 ab_tmp *= #run ab_maxhp",
                "scoreboard players set #t2 ab_tmp 100",
                "scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp",
                f"execute {cond} if score #h ab_tmp <= #t1 ab_tmp run effect give @s minecraft:instant_health 1 {heal // 4 - 1} true",
            ]
        return lines

    def _event_fx_lines(self, fx: dict) -> list[str]:
        """Translate an event effect dict into commands (bounded, never lethal)."""
        lines: list[str] = []
        gold = int(fx.get("gold", 0))
        if gold > 0:
            # C3-2 契约·薄暮（1）：事件金币收益 ×1.4 向下取整
            scaled = gold * 14 // 10
            if scaled != gold:
                lines.append(f"execute if score #run ab_contract matches 1 run scoreboard players add @s ab_gold {scaled}")
                lines.append(f"execute unless score #run ab_contract matches 1 run scoreboard players add @s ab_gold {gold}")
            else:
                lines.append(f"scoreboard players add @s ab_gold {gold}")
            lines.append("playsound bounty_abyss:sfx_coin master @s ~ ~ ~ 0.6 1.0")
        elif gold < 0:
            lines.append(f"scoreboard players remove @s ab_gold {-gold}")
            lines.append("execute if score @s ab_gold matches ..0 run scoreboard players set @s ab_gold 0")
        hp = int(fx.get("hp", 0))
        if hp > 0:
            lines.append(f"effect give @s minecraft:instant_health 1 {hp // 4 - 1} true")
        elif hp < 0:
            lines += [
                "scoreboard players set #h ab_tmp 0",
                "execute store result score #h ab_tmp run data get entity @s Health 1",
                f"execute if score #h ab_tmp matches {-hp + 1}.. run damage @s {-hp} minecraft:magic",
            ]
        marks = int(fx.get("marks", 0))
        if marks > 0:
            # C3-2 统一印记结算（契约·猎杀 ×1.5 上取整）
            lines += [
                f"scoreboard players set #marks ab_tmp {marks}",
                "scoreboard players set #bonus ab_tmp 0",
                "function abyss:marks_award",
            ]
        elif marks < 0:
            lines.append(f"scoreboard players remove #run ab_run_marks {-marks}")
            lines.append("execute if score #run ab_run_marks matches ..0 run scoreboard players set #run ab_run_marks 0")
        if fx.get("relic"):
            lines.append("function abyss:relic/grant_random")
            # C3-2 契约·丰饶（2）：事件遗物回报 +1 件（商店不加）
            lines.append("execute if score #run ab_contract matches 2 run function abyss:relic/grant_extra")
            lines.append("execute if score #ok ab_tmp matches 0 run scoreboard players add @s ab_gold 10")
        if fx.get("card"):
            lines.append("function abyss:reward/card_random")
            lines.append("execute if score #ok ab_tmp matches 0 run scoreboard players add @s ab_gold 8")
        if fx.get("arrows"):
            # C3-3：事件 arrows 效果落地——累计 #run ab_ev_arrows 并直接发放悬赏箭矢（全职业可用）
            n = int(fx["arrows"])
            lines.append(f"scoreboard players add #run ab_ev_arrows {n}")
            lines.append(f"give @s {self.arrow_item()} {n}")
        if not lines:
            lines.append("# no effect")
        return lines

    def build_relics(self) -> None:
        p = self.pack
        relics = self.relics
        n = len(relics)
        lines = ["scoreboard players set #ok ab_tmp 0"]
        for idx, chance in conditional_chances([1.0] * n):
            if chance is None:
                lines.append(f"execute if score #t3 ab_tmp matches 0 run scoreboard players set #t3 ab_tmp {idx}")
            else:
                pred = f"relic/start/{idx}"
                self.pred_file(pred, chance)
                lines.append(f"execute if score #t3 ab_tmp matches 0 if predicate abyss:{pred} "
                             f"run scoreboard players set #t3 ab_tmp {idx}")
        for k in range(n):
            lines.append("scoreboard players operation #t1 ab_tmp = #t3 ab_tmp")
            if k:
                lines.append(f"scoreboard players add #t1 ab_tmp {k}")
            lines.append(f"execute if score #t1 ab_tmp matches {n + 1}.. run scoreboard players remove #t1 ab_tmp {n}")
            for relic in relics:
                rid = relic["id"]
                lines.append(
                    f"execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches {rid} "
                    f"if score #run ab_relic{rid} matches 0 run function abyss:relic/obtain/{rid}")
        p.fn("relic/grant_random", *lines)
        for relic in relics:
            rid = relic["id"]
            p.fn(
                f"relic/obtain/{rid}",
                # C4 W1 图鉴：获得遗物首见（首行，调用方守卫；条目函数不做内层守卫）
                *self._codex_relic_hook_lines(relic),
                f"scoreboard players set #run ab_relic{rid} 1",
                "scoreboard players add #run ab_relic_cnt 1",
                f"scoreboard players set #run ab_last_relic {rid}",
                "scoreboard players set #ok ab_tmp 1",
                tellraw("@s", ic("relic"), text(" 获得遗物：", "light_purple", bold=True),
                        text(relic["name"], "light_purple", bold=True),
                        text(" — " + relic["desc"], "gray")),
                "function abyss:run/effects",
                "playsound minecraft:item.totem.use master @s ~ ~ ~ 0.5 1.2",
                "playsound bounty_abyss:sfx_relic master @s ~ ~ ~ 0.8 1.0",
            )
        for relic in relics:
            kh = relic.get("effects", {}).get("kill_heal")
            if not kh:
                continue
            rid = relic["id"]
            p.fn(
                f"relic/kill_heal_{rid}",
                "scoreboard players operation #t1 ab_tmp = #run ab_kills",
                f"scoreboard players set #t2 ab_tmp {int(kh['every'])}",
                "scoreboard players operation #t1 ab_tmp %= #t2 ab_tmp",
                f"execute if score #t1 ab_tmp matches 0 run effect give @s minecraft:instant_health 1 {int(kh['heal_amp'])} true",
            )
        # C3-1 猎获袋/回风匣：每 N 杀给金币（双职业）与箭矢（仅游侠 ab_class==2）
        arrow_item = self.arrow_item()
        for relic in relics:
            eff = relic.get("effects", {})
            rid = relic["id"]
            if "kill_gold" in eff:
                kg = eff["kill_gold"]
                p.fn(
                    f"relic/kill_gold_{rid}",
                    "scoreboard players operation #t1 ab_tmp = #run ab_kills",
                    f"scoreboard players set #t2 ab_tmp {int(kg['every'])}",
                    "scoreboard players operation #t1 ab_tmp %= #t2 ab_tmp",
                    f"execute if score #t1 ab_tmp matches 0 run scoreboard players add @s ab_gold {int(kg['amount'])}",
                    f"execute if score #t1 ab_tmp matches 0 run scoreboard players add #run ab_gold_total {int(kg['amount'])}",
                )
            if "kill_arrows" in eff:
                ka = eff["kill_arrows"]
                p.fn(
                    f"relic/kill_arrows_{rid}",
                    "scoreboard players operation #t1 ab_tmp = #run ab_kills",
                    f"scoreboard players set #t2 ab_tmp {int(ka['every'])}",
                    "scoreboard players operation #t1 ab_tmp %= #t2 ab_tmp",
                    f"execute if score #t1 ab_tmp matches 0 if score #run ab_class matches 2 run give @s {arrow_item} {int(ka['amount'])}",
                )

    def build_routes(self) -> None:
        p = self.pack
        nodes = self.route_nodes
        slots = int(self.routes.get("slots", 3))
        attempts = int(self.routes.get("attempts", 8))
        abandon_btn = click("[ 放弃本次悬赏 ]", "red", "/trigger ab_abandon set 1", "结束本局，保留已得印记")
        deck_btn = click("[ 查看构筑 ]", "light_purple", "/trigger ab_deck set 1", "查看持有的秘卷、流派层数、协同与遗物")

        def reward_text(node: dict) -> str:
            reward = node.get("reward", {})
            parts = []
            if reward.get("gold"):
                parts.append(f"金币 +{reward['gold']}")
            if reward.get("marks"):
                parts.append(f"印记 +{reward['marks']}")
            if reward.get("relic"):
                parts.append("遗物 +1")
            if reward.get("heal_amp"):
                parts.append(f"回复 {4 * (int(reward['heal_amp']) + 1)} 生命")
            return " · ".join(parts) if parts else "无额外奖励"

        p.fn(
            "run/open_fork",
            "scoreboard players set #run ab_phase 3",
            # B3 路径记痕：走到过岔路就记一笔（刻碑时 echo/record 读取，上限 6 道）
            "scoreboard players set #run ab_hit_fork 1",
            "scoreboard players set #run ab_dmode 1",
            "function abyss:draft/clear_offers",
            "function abyss:route/roll",
            "function abyss:route/show",
            "title @s times 5 40 10",
            title("@s", "title", text("岔路", "gold", bold=True)),
            title("@s", "subtitle", text("三条道路在雾中浮现", "gray")),
            "playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.6 1.3",
        )
        roll = ["scoreboard players set #node ab_tmp 0"]
        for idx, chance in conditional_chances([float(n["weight"]) for n in nodes]):
            node = nodes[idx - 1]
            if chance is None:
                roll.append(f"execute if score #node ab_tmp matches 0 run scoreboard players set #node ab_tmp {node['id']}")
            else:
                pred = f"route/node/{node['key']}"
                self.pred_file(pred, chance)
                roll.append(f"execute if score #node ab_tmp matches 0 if predicate abyss:{pred} "
                            f"run scoreboard players set #node ab_tmp {node['id']}")
        roll.append(f"execute if score #node ab_tmp matches 0 run scoreboard players set #node ab_tmp {nodes[0]['id']}")
        p.fn("route/roll_node", *roll)
        p.fn("route/roll",
             "scoreboard players set #node ab_tmp 0",
             *[f"function abyss:route/roll_slot{s}" for s in range(1, slots + 1)])
        for s in range(1, slots + 1):
            slot_lines = [f"scoreboard players set #offer{s} ab_tmp 0"]
            for _ in range(attempts):
                slot_lines.append(f"execute if score #offer{s} ab_tmp matches 0 run function abyss:route/try/{s}")
            slot_lines.append(f"execute if score #offer{s} ab_tmp matches 0 run function abyss:route/fallback/{s}")
            p.fn(f"route/roll_slot{s}", *slot_lines)
            try_lines = [
                "function abyss:route/roll_node",
                "scoreboard players set #ok ab_tmp 1",
                "execute if score #node ab_tmp matches 0 run scoreboard players set #ok ab_tmp 0",
            ]
            for j in range(1, slots + 1):
                try_lines.append(
                    f"execute if score #offer{j} ab_tmp matches 1.. if score #node ab_tmp = #offer{j} ab_tmp "
                    f"run scoreboard players set #ok ab_tmp 0")
            try_lines.append(
                f"execute if score #ok ab_tmp matches 1 run scoreboard players operation #offer{s} ab_tmp = #node ab_tmp")
            p.fn(f"route/try/{s}", *try_lines)
            fb_lines = []
            for node in nodes:
                others = " ".join(f"unless score #offer{j} ab_tmp matches {node['id']}" for j in range(1, slots + 1))
                fb_lines.append(
                    f"execute if score #offer{s} ab_tmp matches 0 {others} "
                    f"run scoreboard players set #offer{s} ab_tmp {node['id']}")
            p.fn(f"route/fallback/{s}", *fb_lines)
        show = [
            "execute store result score @s ab_vita run data get entity @s Health 1",
            tellraw("@s",
                    text("◆ ", "gold"), text("岔路", "gold", bold=True), text(" ◆  ", "gold"),
                    ic("gold"), text(" ", "gray"), sc("@s", "ab_gold"),
                    text("   ", "dark_gray"), ic("hp"), text(" ", "gray"), sc("@s", "ab_vita"), text("/", "dark_gray"), sc("#run", "ab_maxhp"),
                    text("   第 ", "gray"), sc("#run", "ab_act"), text(" 幕 · 第 ", "gray"), sc("#run", "ab_stage"),
                    text(" 阶段", "gray")),
            tellraw("@s", text("三条岔路——选一条，走进对应的房间，随后进入首领战。", "gray")),
        ]
        for s in range(1, slots + 1):
            for node in nodes:
                show.append(f"execute if score #offer{s} ab_tmp matches {node['id']} run "
                            f"function abyss:route/line/{s}/{node['key']}")
        show.append(tellraw("@s", text("点击 [ 选择 ] 或输入 /trigger ab_pick1/2/3 set 1 选择道路：", "yellow")))
        show.append(tellraw("@s", text("可选：", "dark_gray"), abandon_btn, text("   "), deck_btn))
        p.fn("route/show", *show)
        for s in range(1, slots + 1):
            for node in nodes:
                p.fn(
                    f"route/line/{s}/{node['key']}",
                    tellraw("@s",
                            text("  [ ", "dark_gray"), text(str(s), "yellow", bold=True), text(" ] ", "dark_gray"),
                            text("【" + node["label"] + "】", node["color"], bold=True),
                            text(node["name"], node["color"], bold=True),
                            text("   "),
                            click("[ 选择 ]", "green", f"/trigger ab_pick{s} set 1", f"走这条路：{node['name']}")),
                    tellraw("@s", text("        " + node["desc"], "gray"),
                            text("  奖励：", "dark_gray"), text(reward_text(node), "yellow")),
                )
            p.fn(
                f"route/pick{s}",
                f"execute if score #offer{s} ab_tmp matches 0 run "
                + tellraw("@s", text("这条路是空的，请选择其他道路。", "yellow")),
                f"execute if score #run ab_phase matches 3 if score #offer{s} ab_tmp matches 1.. "
                f"run function abyss:route/take{s}",
            )
            others = [x for x in range(1, slots + 1) if x != s]
            # B8 裂缝回廊：记下未选的两条路，下一幕第一间战斗房前以裂缝重现（取前两条）
            p.fn(f"route/take{s}",
                 f"scoreboard players operation #run ab_node = #offer{s} ab_tmp",
                 f"scoreboard players operation #run ab_rift1 = #offer{others[0]} ab_tmp",
                 f"scoreboard players operation #run ab_rift2 = #offer{others[1]} ab_tmp",
                 "function abyss:route/enter")
        node_rooms = {"fight": "combat_a", "elite": "elite", "rest": "rest",
                      "event": "event", "shop": "shop"}
        p.fn("route/enter",
             "scoreboard players set #run ab_next 0",
             *[f"execute if score #run ab_node matches {node['id']} run scoreboard players set #run ab_next "
               f"{self.room_index[node_rooms[node['key']]]}" for node in nodes],
             "function abyss:room/walk_prompt",
             "scoreboard players set #run ab_phase 6")
        for nid, wave_no, title_text, tell_text, sound in (
                (1, 1, "岔路 · 死战", "死战开始——清空敌人后继续前行。", "entity.zombie.ambient"),
                (2, 2, "岔路 · 精英伏击", "精英现身——击败它以获得遗物。", "entity.wither.spawn")):
            key = self.node_by_id[nid]["key"]
            visit_line = {"fight": "scoreboard players set #run ab_visit_fight 1",
                          "elite": "scoreboard players set #run ab_visit_elite 1"}[key]
            p.fn(
                f"route/arrive_{key}",
                "function abyss:draft/clear_offers",
                visit_line,
                "scoreboard players set #run ab_phase 1",
                "function abyss:run/effects",
                "function abyss:run/wave_start",
                f"function abyss:route/wave/{wave_no}",
                "title @s times 5 40 10",
                title("@s", "title", text(title_text, "gold", bold=True)),
                title("@s", "subtitle", text(tell_text, "red")),
                tellraw("@s", text("[岔路] ", "gold", bold=True), text(tell_text, "gold")),
                f"playsound minecraft:{sound} master @s ~ ~ ~ 0.6 0.8",
                *(["function abyss:presence/spawn"] if key == "elite" else []),
            )
        rest = self.node_by_id[3]
        rest_amp = int(rest.get("reward", {}).get("heal_amp", 0))
        rest_hp = 4 * (rest_amp + 1) if rest_amp else 0
        p.fn(
            "route/arrive_rest",
            "function abyss:draft/clear_offers",
            "scoreboard players set #run ab_visit_rest 1",
            # C3-2 契约·偷闲（9）：休整回复减半（8→4，向下取整）
            *([f"execute unless score #run ab_contract matches 9 run effect give @s minecraft:instant_health 1 {rest_amp} true"] if rest_amp else []),
            *([f"execute if score #run ab_contract matches 9 run effect give @s minecraft:instant_health 1 {max(0, rest_amp - 1)} true"] if rest_amp else []),
            "execute at @s run particle minecraft:heart ~ ~1.2 ~ 0.4 0.4 0.4 0.02 10 normal",
            "playsound minecraft:item.honey_bottle.drink master @s ~ ~ ~ 0.8 1.0",
            "execute unless score #run ab_contract matches 9 run " + tellraw(
                "@s", text("[岔路] ", "gold", bold=True),
                text(f"你在余烬营地休整，回复 {rest_hp} 点生命。" if rest_amp else "你在余烬营地休整了片刻。", "green")),
            "execute if score #run ab_contract matches 9 run " + tellraw(
                "@s", text("[岔路] ", "gold", bold=True),
                text(f"你在余烬营地休整，回复 {4 * (max(0, rest_amp - 1) + 1)} 点生命。" if rest_amp else "你在余烬营地休整了片刻。", "green")),
            "function abyss:route/complete",
        )
        p.fn(
            "route/arrive_event",
            "function abyss:draft/clear_offers",
            "scoreboard players set #run ab_phase 4",
            "function abyss:event/roll",
            "function abyss:event/show",
            "title @s times 5 40 10",
            title("@s", "title", text("奇遇", "gold", bold=True)),
            title("@s", "subtitle", text("命运的分岔", "gray")),
            "playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.5 1.6",
            "playsound bounty_abyss:sfx_event master @s ~ ~ ~ 0.8 1.0",
        )
        p.fn(
            "route/arrive_shop",
            "function abyss:draft/clear_offers",
            "scoreboard players set #run ab_phase 5",
            "scoreboard players set #run ab_bought1 0",
            "scoreboard players set #run ab_bought2 0",
            "scoreboard players set #run ab_bought3 0",
            "function abyss:shop/show",
            "title @s times 5 40 10",
            title("@s", "title", text("流浪商人", "aqua", bold=True)),
            title("@s", "subtitle", text("用金币换取力量", "gray")),
            "playsound minecraft:entity.villager.ambient master @s ~ ~ ~ 0.7 1.0",
        )
        p.fn(
            "route/complete",
            "function abyss:draft/clear_offers",
            "scoreboard players set #run ab_stage 3",
            "scoreboard players set #run ab_node 0",
            "scoreboard players set #run ab_event 0",
            "scoreboard players set #run ab_dmode 1",
            # C4 W3：第 3 阶段（首领阶段）开始词缀（须在 open_draft 之前）
            "function abyss:daily/on_stage",
            "function abyss:run/open_draft",
        )
        for nid in (1, 2):
            node = self.node_by_id[nid]
            disp = []
            for act in range(1, self.max_acts + 1):
                disp.append(f"execute if score #run ab_act matches {act} run function abyss:route/wave/{nid}/{act}")
                spawn_lines = []
                pi = 0
                route_room = "combat_a" if nid == 1 else "elite"
                for group in node["waves"][str(act)]:
                    sl, pi = self.spawn_group_lines(group, pi, room=route_room)
                    spawn_lines += sl
                p.fn(f"route/wave/{nid}/{act}", *spawn_lines)
            p.fn(f"route/wave/{nid}", *disp)
        cl = [
            "function abyss:presence/vanish",
            "scoreboard players set #gold ab_tmp 0",
            "scoreboard players set #marks ab_tmp 0",
        ]
        for nid in (1, 2):
            reward = self.node_by_id[nid].get("reward", {})
            cl.append(f"execute if score #run ab_node matches {nid} run scoreboard players set #gold ab_tmp {int(reward.get('gold', 0))}")
            cl.append(f"execute if score #run ab_node matches {nid} run scoreboard players set #marks ab_tmp {int(reward.get('marks', 0))}")
        if 7 in self.card_by_id:
            cl += [
                "scoreboard players set #t1 ab_tmp 2",
                "scoreboard players operation #t1 ab_tmp *= #run ab_lv7",
                "scoreboard players operation #gold ab_tmp += #t1 ab_tmp",
            ]
        for _, cond, val in self.active_synergy_flags("wave_gold"):
            cl.append(f"execute {cond} run scoreboard players add #gold ab_tmp {int(val)}")
        for relic, cond, val in self.relics_with("wave_gold"):
            if "wave_arrows" in relic.get("effects", {}):
                continue  # C3 弦音盒/铜弦匣：金币随箭矢在波始发放（run/wave_start）
            cl.append(f"execute {cond} run scoreboard players add #gold ab_tmp {int(val)}")
        cl.append("execute if score #gold ab_tmp matches ..0 run scoreboard players set #gold ab_tmp 0")
        # C3-2 契约金币（岔路/裂缝清场）：1 薄暮 ×1.4（×7/5）、6 重赏 ×1.5（×3/2）、8 增援 +4
        for cid, num, den in ((1, 7, 5), (6, 3, 2)):
            cl += [
                f"execute if score #run ab_contract matches {cid} run scoreboard players set #t1 ab_tmp {num}",
                f"execute if score #run ab_contract matches {cid} run scoreboard players set #t2 ab_tmp {den}",
                f"execute if score #run ab_contract matches {cid} run scoreboard players operation #gold ab_tmp *= #t1 ab_tmp",
                f"execute if score #run ab_contract matches {cid} run scoreboard players operation #gold ab_tmp /= #t2 ab_tmp",
            ]
        cl.append("execute if score #run ab_contract matches 8 run scoreboard players add #gold ab_tmp 4")
        # C4 W3 每日金币倍率（岔路/裂缝入账前）
        cl.append("function abyss:daily/gold_mod")
        cl += [
            "scoreboard players operation @s ab_gold += #gold ab_tmp",
            "scoreboard players operation #run ab_gold_total += #gold ab_tmp",
            "scoreboard players set #bonus ab_tmp 0",
            "function abyss:marks_award",
        ]
        # C3 赤铜哨（low_wave_heal）：岔路/裂缝清场同样在其它回复之前判定
        cl += self._low_wave_heal_lines()
        for _, cond, val in self.relics_with("wave_heal"):
            for _ in range(int(val)):
                cl.append(f"execute {cond} run effect give @s minecraft:instant_health 1 0 true")
        if self.node_by_id[2].get("reward", {}).get("relic"):
            cl += [
                "execute if score #run ab_node matches 2 run function abyss:relic/grant_random",
                # C3-2 契约·丰饶（2）：精英房遗物回报 +1 件
                "execute if score #run ab_node matches 2 if score #run ab_contract matches 2 run function abyss:relic/grant_extra",
                "execute if score #run ab_node matches 2 if score #ok ab_tmp matches 0 run scoreboard players add @s ab_gold 10",
                "execute if score #run ab_node matches 2 if score #ok ab_tmp matches 0 run "
                + tellraw("@s", text("[岔路] ", "gold", bold=True), text("遗物已集齐，改为获得 10 金币。", "yellow")),
            ]
        cl += [
            "execute at @s run particle minecraft:heart ~ ~1.2 ~ 0.5 0.5 0.5 0.02 6 normal",
            tellraw("@s",
                    text("[岔路] ", "gold", bold=True), text("岔路肃清！", "green"),
                    text("  金币 +", "gray"), sc("#gold", "ab_tmp"),
                    text("  印记 +", "gray"), sc("#marks", "ab_tmp")),
            "playsound minecraft:entity.experience_orb.pickup master @s ~ ~ ~ 0.7 1.2",
            "playsound bounty_abyss:sfx_coin master @s ~ ~ ~ 0.7 1.0",
            # C4 W1 图鉴：岔路战斗/精英清场批量解锁（#run ab_node 仍为本节点；必须早于 route/complete 清 0）
            "execute if score #run ab_node matches 1 run function abyss:codex/room/route_fight",
            "execute if score #run ab_node matches 2 run function abyss:codex/room/route_elite",
            "function abyss:route/complete",
        ]
        p.fn("route/cleared", *cl)

    def build_events(self) -> None:
        p = self.pack
        events = self.events
        slots = int(self.routes.get("slots", 3))
        abandon_btn = click("[ 放弃本次悬赏 ]", "red", "/trigger ab_abandon set 1", "结束本局，保留已得印记")
        deck_btn = click("[ 查看构筑 ]", "light_purple", "/trigger ab_deck set 1", "查看持有的秘卷、流派层数、协同与遗物")
        roll = ["scoreboard players set #run ab_event 0"]
        # C3 §3 事件链：ab_evnext 优先（上一段的 next 写入），取出后立即清零；
        # 链尾事件 acts 不含当前幕则失效并回到常规池。chain_only 事件永不进随机池。
        chain_events = [ev for ev in events if ev.get("chain_only")]
        roll.append("execute if score #run ab_evnext matches 1.. run scoreboard players operation #run ab_event = #run ab_evnext")
        roll.append("execute if score #run ab_evnext matches 1.. run scoreboard players set #run ab_evnext 0")
        for ev in chain_events:
            acts = ev.get("acts")
            if acts and len(acts) < self.max_acts:
                unless = "".join(f" unless score #run ab_act matches {a}" for a in acts)
                roll.append(f"execute if score #run ab_event matches {ev['id']}{unless} run scoreboard players set #run ab_event 0")
        regular_events = [ev for ev in events if not ev.get("chain_only")]
        for act_id in range(1, self.max_acts + 1):
            pool = [ev for ev in regular_events
                    if act_id in ev.get("acts", range(1, self.max_acts + 1))]
            for idx, chance in conditional_chances([1.0] * len(pool)):
                ev = pool[idx - 1]
                guard = f"if score #run ab_event matches 0 if score #run ab_act matches {act_id}"
                if chance is None:
                    roll.append(f"execute {guard} run scoreboard players set #run ab_event {ev['id']}")
                else:
                    pred = f"event/r/{act_id}/{idx}"
                    self.pred_file(pred, chance)
                    roll.append(f"execute {guard} if predicate abyss:{pred} "
                                f"run scoreboard players set #run ab_event {ev['id']}")
        p.fn("event/roll", *roll)
        show = [
            "execute store result score @s ab_vita run data get entity @s Health 1",
            tellraw("@s",
                    text("◆ ", "gold"), ic("event"), text(" ", "gold"), text("奇遇", "gold", bold=True), text(" ◆  ", "gold"),
                    ic("gold"), text(" ", "gray"), sc("@s", "ab_gold"),
                    text("   ", "dark_gray"), ic("hp"), text(" ", "gray"), sc("@s", "ab_vita"), text("/", "dark_gray"), sc("#run", "ab_maxhp")),
            *[f"execute if score #run ab_event matches {ev['id']} run function abyss:event/show/{ev['id']}" for ev in events],
            tellraw("@s", text("点击 [ 选择 ] 或输入 /trigger ab_pick1/2/3 set 1 做出选择：", "yellow")),
            tellraw("@s", text("可选：", "dark_gray"), abandon_btn, text("   "), deck_btn),
        ]
        p.fn("event/show", *show)
        for ev in events:
            eid = ev["id"]
            ev_lines = [
                # C4 W1 图鉴：首次展示 7 条事件之一时解锁（首行，调用方守卫；其余 13 条不挂）
                *self._codex_event_hook_lines(ev["key"]),
                tellraw("@s", text("【", "gold"), text(ev["name"], "gold", bold=True), text("】", "gold")),
                tellraw("@s", text(ev["text"], "white")),
            ]
            for s, opt in enumerate(ev["options"], start=1):
                ev_lines.append(tellraw(
                    "@s",
                    text("  [ ", "dark_gray"), text(str(s), "yellow", bold=True), text(" ] ", "dark_gray"),
                    text(opt["label"], "aqua", bold=True),
                    text("   "),
                    click("[ 选择 ]", "green", f"/trigger ab_pick{s} set 1", opt["desc"]),
                ))
                ev_lines.append(tellraw("@s", text("        " + opt["desc"], "gray")))
            p.fn(f"event/show/{eid}", *ev_lines)
        for s in range(1, slots + 1):
            lines = ["scoreboard players set #ok ab_tmp 0"]
            for ev in events:
                if s <= len(ev["options"]):
                    lines.append(f"execute if score #run ab_event matches {ev['id']} run scoreboard players set #ok ab_tmp 1")
            lines.append("execute if score #ok ab_tmp matches 0 run " + tellraw("@s", text("这里没有这个选项。", "yellow")))
            lines.append(f"execute if score #ok ab_tmp matches 1 run function abyss:event/choose{s}")
            p.fn(f"event/pick{s}", *lines)
            choose = []
            for ev in events:
                if s <= len(ev["options"]):
                    choose.append(f"execute if score #run ab_event matches {ev['id']} run function abyss:event/opt/{ev['id']}/{s}")
            # B8：裂缝里的奇遇（ab_rift_on=1）选完回到本幕战斗，不走岔路收尾
            choose.append("execute unless score #run ab_rift_on matches 1 run function abyss:route/complete")
            choose.append("execute if score #run ab_rift_on matches 1 run function abyss:rift/event_done")
            p.fn(f"event/choose{s}", *choose)
        for ev in events:
            eid = ev["id"]
            for s, opt in enumerate(ev["options"], start=1):
                # C3 §3 事件链：带 next 的选项在结算后写 #run ab_evnext（下一次进奇遇房优先抽出）
                next_line = [f"scoreboard players set #run ab_evnext {int(opt['next'])}"] if "next" in opt else []
                if "chance" in opt:
                    pred = f"event/{eid}/{s}"
                    self.pred_file(pred, float(opt["chance"]))
                    p.fn(f"event/opt/{eid}/{s}",
                         "scoreboard players set #ok ab_tmp 0",
                         f"execute if predicate abyss:{pred} run scoreboard players set #ok ab_tmp 1",
                         f"execute if score #ok ab_tmp matches 1 run function abyss:event/opt/{eid}/{s}/s",
                         f"execute if score #ok ab_tmp matches 0 run function abyss:event/opt/{eid}/{s}/f")
                    p.fn(f"event/opt/{eid}/{s}/s",
                         f"scoreboard players set #run ab_choose_ev {eid}",
                         f"scoreboard players set #run ab_choose_opt {s}",
                         "scoreboard players set #run ab_choose_br 1",
                         f"function abyss:event/fx/{eid}/{s}/s",
                         *next_line,
                         tellraw("@s", text(opt["result"], "green")))
                    p.fn(f"event/opt/{eid}/{s}/f",
                         f"scoreboard players set #run ab_choose_ev {eid}",
                         f"scoreboard players set #run ab_choose_opt {s}",
                         "scoreboard players set #run ab_choose_br 0",
                         f"function abyss:event/fx/{eid}/{s}/f",
                         *next_line,
                         tellraw("@s", text(opt["result_fail"], "yellow")))
                    p.fn(f"event/fx/{eid}/{s}/s", *self._event_fx_lines(opt["success"]))
                    p.fn(f"event/fx/{eid}/{s}/f", *self._event_fx_lines(opt["fail"]))
                else:
                    if stele_ingame.is_avoidance(opt, s):
                        track = [f"scoreboard players set #run ab_avoid_ev {eid}"]
                    else:
                        track = [f"scoreboard players set #run ab_choose_ev {eid}",
                                 f"scoreboard players set #run ab_choose_opt {s}",
                                 "scoreboard players set #run ab_choose_br 1"]
                    p.fn(f"event/opt/{eid}/{s}",
                         *track,
                         f"function abyss:event/fx/{eid}/{s}",
                         *next_line,
                         tellraw("@s", text(opt["result"], "green")))
                    p.fn(f"event/fx/{eid}/{s}", *self._event_fx_lines(opt["effects"]))
        # reward/card_random helpers shared by events and the shop
        p.fn("reward/card_random",
             "scoreboard players set #ok ab_tmp 0",
             "execute if score #ok ab_tmp matches 0 run function abyss:reward/card_try",
             "execute if score #ok ab_tmp matches 0 run function abyss:reward/card_try",
             "execute if score #ok ab_tmp matches 0 run function abyss:reward/card_try",
             "function abyss:draft/clear_offers")
        p.fn("reward/card_try",
             "function abyss:draft/roll",
             *[f"function abyss:reward/try_offer{s}" for s in range(1, slots + 1)])
        for s in range(1, slots + 1):
            p.fn(f"reward/try_offer{s}",
                 f"execute if score #ok ab_tmp matches 0 run scoreboard players operation #card ab_tmp = #offer{s} ab_tmp",
                 "execute if score #ok ab_tmp matches 0 run function abyss:shop/check_card",
                 "execute if score #ok ab_tmp matches 1 run function abyss:draft/apply",
                 "execute if score #ok ab_tmp matches 1 run function abyss:draft/picked",
                 "execute if score #ok ab_tmp matches 1 run scoreboard players set #ok ab_tmp 2")

    # ----- B8 裂缝回廊：岔路未选的两条路，在下一幕第一间战斗房前以裂缝重现

    def build_rift(self) -> None:
        """B8: unchosen fork roads become a rift choice before the next act's first fight."""
        p = self.pack
        nodes = self.route_nodes
        slots = int(self.routes.get("slots", 3))
        abandon_btn = click("[ 放弃本次悬赏 ]", "red", "/trigger ab_abandon set 1", "结束本局，保留已得印记")
        deck_btn = click("[ 查看构筑 ]", "light_purple", "/trigger ab_deck set 1", "查看持有的秘卷、流派层数、协同与遗物")

        def reward_text(node: dict) -> str:
            reward = node.get("reward", {})
            parts = []
            if reward.get("gold"):
                parts.append(f"金币 +{reward['gold']}")
            if reward.get("marks"):
                parts.append(f"印记 +{reward['marks']}")
            if reward.get("relic"):
                parts.append("遗物 +1")
            if reward.get("heal_amp"):
                parts.append(f"回复 {4 * (int(reward['heal_amp']) + 1)} 生命")
            return " · ".join(parts) if parts else "无额外奖励"

        show = [
            "execute store result score @s ab_vita run data get entity @s Health 1",
            tellraw("@s",
                    text("◆ ", "light_purple"), text("裂缝回廊", "light_purple", bold=True), text(" ◆  ", "light_purple"),
                    ic("gold"), text(" ", "gray"), sc("@s", "ab_gold"),
                    text("   ", "dark_gray"), ic("hp"), text(" ", "gray"), sc("@s", "ab_vita"),
                    text("/", "dark_gray"), sc("#run", "ab_maxhp"),
                    text("   第 ", "gray"), sc("#run", "ab_act"), text(" 幕", "gray")),
            tellraw("@s", text("未选择的路在裂缝中回响——借其难度，或拾其馈赠；也可绕开，继续前行。", "gray")),
        ]
        for s, obj in ((1, "ab_rift1"), (2, "ab_rift2")):
            for node in nodes:
                show.append(f"execute if score #run {obj} matches {node['id']} run "
                            f"function abyss:rift/line/{s}/{node['key']}")
        show.append(tellraw("@s",
                            text("  [ ", "dark_gray"), text("3", "yellow", bold=True), text(" ] ", "dark_gray"),
                            text("【绕开】", "gray", bold=True), text("不入裂缝，继续前行", "gray"),
                            text("   "),
                            click("[ 绕开 ]", "green", "/trigger ab_pick3 set 1", "不取裂缝中的路，直接开始战斗")))
        show.append(tellraw("@s", text("点击 [ 选择 ] / [ 绕开 ] 或输入 /trigger ab_pick1/2/3 set 1 做出选择：", "yellow")))
        show.append(tellraw("@s", text("可选：", "dark_gray"), abandon_btn, text("   "), deck_btn))
        p.fn("rift/show", *show)
        p.fn("rift/open",
             "scoreboard players set #run ab_rift_gate 1",
             "scoreboard players set #run ab_phase 7",
             "function abyss:rift/show",
             "title @s times 5 40 10",
             title("@s", "title", text("裂缝回廊", "light_purple", bold=True)),
             title("@s", "subtitle", text("未选择的路在低语", "gray")),
             "playsound minecraft:entity.enderman.teleport master @s ~ ~ ~ 0.6 1.2",
             "playsound bounty_abyss:sfx_event master @s ~ ~ ~ 0.6 0.9")
        for s in (1, 2):
            for node in nodes:
                p.fn(f"rift/line/{s}/{node['key']}",
                     tellraw("@s",
                             text("  [ ", "dark_gray"), text(str(s), "yellow", bold=True), text(" ] ", "dark_gray"),
                             text("【" + node["label"] + "】", node["color"], bold=True),
                             text(node["name"], node["color"], bold=True),
                             text("   "),
                             click("[ 选择 ]", "green", f"/trigger ab_pick{s} set 1", f"走这条未选的路：{node['name']}")),
                     tellraw("@s", text("        " + node["desc"], "gray"),
                             text("  奖励：", "dark_gray"), text(reward_text(node), "yellow")))
        for s in range(1, slots + 1):
            if s <= 2:
                pick = [
                    f"execute if score #run ab_phase matches 7 if score #run ab_rift{s} matches 0 run "
                    + tellraw("@s", text("裂缝的这一侧是空的。", "yellow")),
                    f"execute if score #run ab_phase matches 7 if score #run ab_rift{s} matches 1.. "
                    f"run function abyss:rift/select{s}",
                ]
            else:
                pick = ["execute if score #run ab_phase matches 7 run function abyss:rift/dismiss"]
            p.fn(f"rift/pick{s}", *pick)
        for s in (1, 2):
            p.fn(f"rift/select{s}",
                 f"scoreboard players operation #run ab_rift_sel = #run ab_rift{s}",
                 "function abyss:rift/dispatch")
        targets = {"fight": "start_fight", "elite": "start_fight", "rest": "start_rest",
                   "event": "start_event", "shop": "start_shop"}
        p.fn("rift/dispatch",
             *[f"execute if score #run ab_rift_sel matches {node['id']} run function abyss:rift/{targets[node['key']]}"
               for node in nodes])
        clear = [
            "scoreboard players set #run ab_rift1 0",
            "scoreboard players set #run ab_rift2 0",
            "scoreboard players set #run ab_rift_gate 0",
            "scoreboard players set #run ab_rift_on 0",
        ]
        p.fn("rift/dismiss",
             "scoreboard players set #run ab_rift1 0",
             "scoreboard players set #run ab_rift2 0",
             "scoreboard players set #run ab_rift_gate 0",
             "function abyss:rift/resume_fight",
             tellraw("@s", text("[裂缝] ", "light_purple", bold=True), text("你绕开了裂缝，继续前行。", "gray")))
        p.fn("rift/resume_fight", "function abyss:room/fight_begin")

        # 战斗类裂缝：借用该节点本幕敌潮，清场后额外发放节点奖励（不跳过正常阶段）
        p.fn("rift/start_fight",
             "scoreboard players operation #run ab_rift_fight = #run ab_rift_sel",
             *clear,
             "function abyss:draft/clear_offers",
             "scoreboard players set #run ab_phase 1",
             "function abyss:run/effects",
             "execute if score #run ab_newact matches 1 run function abyss:run/act_intro",
             "function abyss:run/wave_start",
             "function abyss:rift/wave",
             "title @s times 5 40 10",
             title("@s", "title", text("裂缝回廊", "light_purple", bold=True)),
             title("@s", "subtitle", text("裂隙中的敌潮", "red")),
             tellraw("@s", text("[裂缝] ", "light_purple", bold=True), text("未选择的路在此回响——清空敌人！", "gold")),
             "playsound minecraft:entity.wither.spawn master @s ~ ~ ~ 0.5 0.8")
        for nid in (1, 2):
            node = self.node_by_id[nid]
            disp = []
            for act in range(1, self.max_acts + 1):
                disp.append(f"execute if score #run ab_act matches {act} run function abyss:rift/wave/{nid}/{act}")
                spawn_lines = []
                pi = 0
                for group in node["waves"][str(act)]:
                    sl, pi = self.spawn_group_lines(group, pi, room="combat_a")
                    spawn_lines += sl
                p.fn(f"rift/wave/{nid}/{act}", *spawn_lines)
            p.fn(f"rift/wave/{nid}", *disp)
        p.fn("rift/wave",
             *[f"execute if score #run ab_rift_fight matches {nid} run function abyss:rift/wave/{nid}"
               for nid in (1, 2)])
        cl = [
            "scoreboard players set #gold ab_tmp 0",
            "scoreboard players set #marks ab_tmp 0",
        ]
        for nid in (1, 2):
            reward = self.node_by_id[nid].get("reward", {})
            cl.append(f"execute if score #run ab_rift_fight matches {nid} run scoreboard players set #gold ab_tmp {int(reward.get('gold', 0))}")
            cl.append(f"execute if score #run ab_rift_fight matches {nid} run scoreboard players set #marks ab_tmp {int(reward.get('marks', 0))}")
        if 7 in self.card_by_id:
            cl += [
                "scoreboard players set #t1 ab_tmp 2",
                "scoreboard players operation #t1 ab_tmp *= #run ab_lv7",
                "scoreboard players operation #gold ab_tmp += #t1 ab_tmp",
            ]
        for _, cond, val in self.active_synergy_flags("wave_gold"):
            cl.append(f"execute {cond} run scoreboard players add #gold ab_tmp {int(val)}")
        for relic, cond, val in self.relics_with("wave_gold"):
            if "wave_arrows" in relic.get("effects", {}):
                continue  # C3 弦音盒/铜弦匣：金币随箭矢在波始发放（run/wave_start）
            cl.append(f"execute {cond} run scoreboard players add #gold ab_tmp {int(val)}")
        cl.append("execute if score #gold ab_tmp matches ..0 run scoreboard players set #gold ab_tmp 0")
        # C3-2 契约金币（裂缝清场）：1 薄暮 ×1.4（×7/5）、6 重赏 ×1.5（×3/2）、8 增援 +4
        for cid, num, den in ((1, 7, 5), (6, 3, 2)):
            cl += [
                f"execute if score #run ab_contract matches {cid} run scoreboard players set #t1 ab_tmp {num}",
                f"execute if score #run ab_contract matches {cid} run scoreboard players set #t2 ab_tmp {den}",
                f"execute if score #run ab_contract matches {cid} run scoreboard players operation #gold ab_tmp *= #t1 ab_tmp",
                f"execute if score #run ab_contract matches {cid} run scoreboard players operation #gold ab_tmp /= #t2 ab_tmp",
            ]
        cl.append("execute if score #run ab_contract matches 8 run scoreboard players add #gold ab_tmp 4")
        # C4 W3 每日金币倍率（岔路/裂缝入账前）
        cl.append("function abyss:daily/gold_mod")
        cl += [
            "scoreboard players operation @s ab_gold += #gold ab_tmp",
            "scoreboard players operation #run ab_gold_total += #gold ab_tmp",
            "scoreboard players set #bonus ab_tmp 0",
            "function abyss:marks_award",
        ]
        # C3 赤铜哨（low_wave_heal）：岔路/裂缝清场同样在其它回复之前判定
        cl += self._low_wave_heal_lines()
        for _, cond, val in self.relics_with("wave_heal"):
            for _ in range(int(val)):
                cl.append(f"execute {cond} run effect give @s minecraft:instant_health 1 0 true")
        if self.node_by_id[2].get("reward", {}).get("relic"):
            cl += [
                "execute if score #run ab_rift_fight matches 2 run function abyss:relic/grant_random",
                # C3-2 契约·丰饶（2）：精英房遗物回报 +1 件
                "execute if score #run ab_rift_fight matches 2 if score #run ab_contract matches 2 run function abyss:relic/grant_extra",
                "execute if score #run ab_rift_fight matches 2 if score #ok ab_tmp matches 0 run scoreboard players add @s ab_gold 10",
                "execute if score #run ab_rift_fight matches 2 if score #ok ab_tmp matches 0 run "
                + tellraw("@s", text("[裂缝] ", "light_purple", bold=True), text("遗物已集齐，改为获得 10 金币。", "yellow")),
            ]
        cl += [
            "execute at @s run particle minecraft:heart ~ ~1.2 ~ 0.5 0.5 0.5 0.02 6 normal",
            tellraw("@s",
                    text("[裂缝] ", "light_purple", bold=True), text("裂隙肃清！", "green"),
                    text("  金币 +", "gray"), sc("#gold", "ab_tmp"),
                    text("  印记 +", "gray"), sc("#marks", "ab_tmp")),
            "playsound minecraft:entity.experience_orb.pickup master @s ~ ~ ~ 0.7 1.2",
            "playsound bounty_abyss:sfx_coin master @s ~ ~ ~ 0.7 1.0",
            "scoreboard players set #run ab_rift_fight 0",
            # C4 W1 图鉴：裂缝战斗清场批量解锁（复用 bestiary 敌种；调用方守卫条目）
            "function abyss:codex/room/rift",
        ]
        p.fn("rift/cleared", *cl)

        # 休整类裂缝：治疗 + 回到本幕第一场战斗
        rest = self.node_by_id[3]
        rest_amp = int(rest.get("reward", {}).get("heal_amp", 0))
        rest_hp = 4 * (rest_amp + 1) if rest_amp else 0
        p.fn("rift/start_rest",
             *clear,
             "function abyss:draft/clear_offers",
             # C3-2 契约·偷闲（9）：休整回复减半（8→4，向下取整）
             *([f"execute unless score #run ab_contract matches 9 run effect give @s minecraft:instant_health 1 {rest_amp} true"] if rest_amp else []),
             *([f"execute if score #run ab_contract matches 9 run effect give @s minecraft:instant_health 1 {max(0, rest_amp - 1)} true"] if rest_amp else []),
             "execute at @s run particle minecraft:heart ~ ~1.2 ~ 0.4 0.4 0.4 0.02 10 normal",
             "playsound minecraft:item.honey_bottle.drink master @s ~ ~ ~ 0.8 1.0",
             "execute unless score #run ab_contract matches 9 run " + tellraw(
                 "@s", text("[裂缝] ", "light_purple", bold=True),
                 text(f"你在裂缝中的余烬营地休整，回复 {rest_hp} 点生命。" if rest_amp else "你在裂缝中的余烬营地休整了片刻。", "green")),
             "execute if score #run ab_contract matches 9 run " + tellraw(
                 "@s", text("[裂缝] ", "light_purple", bold=True),
                 text(f"你在裂缝中的余烬营地休整，回复 {4 * (max(0, rest_amp - 1) + 1)} 点生命。" if rest_amp else "你在裂缝中的余烬营地休整了片刻。", "green")),
             "function abyss:rift/resume_fight")

        # 奇遇类裂缝：复用奇遇系统，选完经 event_done 回到本幕战斗
        p.fn("rift/start_event",
             *clear,
             "scoreboard players set #run ab_rift_on 1",
             "function abyss:draft/clear_offers",
             "scoreboard players set #run ab_phase 4",
             "function abyss:event/roll",
             "function abyss:event/show",
             "title @s times 5 40 10",
             title("@s", "title", text("裂缝回廊", "light_purple", bold=True)),
             title("@s", "subtitle", text("另一条路上的奇遇", "gray")),
             "playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.5 1.6",
             "playsound bounty_abyss:sfx_event master @s ~ ~ ~ 0.8 1.0")
        p.fn("rift/start_shop",
             *clear,
             "scoreboard players set #run ab_rift_on 1",
             "function abyss:draft/clear_offers",
             "scoreboard players set #run ab_phase 5",
             "scoreboard players set #run ab_bought1 0",
             "scoreboard players set #run ab_bought2 0",
             "scoreboard players set #run ab_bought3 0",
             "function abyss:shop/show",
             "title @s times 5 40 10",
             title("@s", "title", text("裂缝回廊", "light_purple", bold=True)),
             title("@s", "subtitle", text("流浪商人停在另一条路上", "gray")),
             "playsound minecraft:entity.villager.ambient master @s ~ ~ ~ 0.7 1.0")
        p.fn("rift/event_done",
             "scoreboard players set #run ab_event 0",
             "scoreboard players set #run ab_rift_on 0",
             "function abyss:rift/resume_fight")
        p.fn("rift/shop_done",
             "scoreboard players set #run ab_rift_on 0",
             "function abyss:rift/resume_fight")

    def build_shop(self) -> None:
        p = self.pack
        relics = self.relics
        rcost = int(self.shop["relic_cost"])
        ccost = int(self.shop["card_cost"])
        hcost = int(self.shop["heal_cost"])
        hamp = int(self.shop["heal_amp"])
        hhp = 4 * (hamp + 1)
        # 契约·重赏（6）：商店价格 ×1.5，向下取整（18→27 / 12→18 / 10→15）
        rcost6, ccost6, hcost6 = rcost * 3 // 2, ccost * 3 // 2, hcost * 3 // 2

        def price_setup(base: int, enhanced: int) -> list[str]:
            return [
                f"scoreboard players set #cost ab_tmp {base}",
                f"execute if score #run ab_contract matches 6 run scoreboard players set #cost ab_tmp {enhanced}",
            ]

        abandon_btn = click("[ 放弃本次悬赏 ]", "red", "/trigger ab_abandon set 1", "结束本局，保留已得印记")
        deck_btn = click("[ 查看构筑 ]", "light_purple", "/trigger ab_deck set 1", "查看持有的秘卷、流派层数、协同与遗物")
        # eligibility check for a single card (no duplicate-offer exclusion)
        chk = ["scoreboard players set #ok ab_tmp 0"]
        for card in self.cards:
            cid = card["id"]
            cond = f"if score #card ab_tmp matches {cid} if score #run ab_lv{cid} matches ..{card['max_level'] - 1}"
            if card.get("class", 0):
                cond += f" if score #run ab_class matches {card['class']}"
            chk.append(f"execute {cond} run scoreboard players set #ok ab_tmp 1")
        p.fn("shop/check_card", *chk)

        def offer_tellraw(price: int) -> list:
            return [
                text("  [ ", "dark_gray"), text("1", "yellow", bold=True), text(" ] ", "dark_gray"),
                text("遗物盲盒", "light_purple", bold=True),
                text(f"  随机获得一件未拥有的遗物（{price} 金）", "gray"), text("   "),
                click(f"[ 购买 · {price} 金 ]", "green", "/trigger ab_shop1 set 1", "随机获得一件未拥有的遗物"),
            ]

        show = [
            "execute store result score @s ab_vita run data get entity @s Health 1",
            "scoreboard players set #t3 ab_tmp 0",
            *[f"execute if score #run ab_relic{r['id']} matches 1 run scoreboard players add #t3 ab_tmp 1" for r in relics],
            "scoreboard players set #t2 ab_tmp 1",
            *[f"execute if score #run ab_relic{r['id']} matches 0 run scoreboard players set #t2 ab_tmp 0" for r in relics],
            tellraw("@s",
                    text("◆ ", "aqua"), ic("shop"), text(" ", "aqua"), text("流浪商人", "aqua", bold=True), text(" ◆  ", "aqua"),
                    ic("gold"), text(" ", "gray"), sc("@s", "ab_gold"),
                    text("   ", "dark_gray"), ic("hp"), text(" ", "gray"), sc("@s", "ab_vita"), text("/", "dark_gray"), sc("#run", "ab_maxhp")),
            tellraw("@s", text("用金币换取力量（每项限购一次）：", "gray")),
            "execute if score #run ab_contract matches 3 run "
            + tellraw("@s", text("契约·贫困：商人不做你的生意，商品无法购买。", "yellow")),
            "execute if score #run ab_bought1 matches 1.. run " + tellraw(
                "@s", text("  [ 1 ] ", "dark_gray"), text("遗物盲盒", "dark_gray", bold=True), text("  — 已售出", "dark_gray")),
            "execute if score #run ab_bought1 matches 0 if score #t2 ab_tmp matches 1 run " + tellraw(
                "@s", text("  [ 1 ] ", "dark_gray"), text("遗物盲盒", "dark_gray", bold=True), text("  — 遗物已集齐", "dark_gray")),
            "execute if score #run ab_bought1 matches 0 if score #t2 ab_tmp matches 0 if score #run ab_contract matches 6 run "
            + tellraw("@s", *offer_tellraw(rcost6)),
            "execute if score #run ab_bought1 matches 0 if score #t2 ab_tmp matches 0 unless score #run ab_contract matches 6 run "
            + tellraw("@s", *offer_tellraw(rcost)),
            "execute if score #run ab_bought2 matches 1.. run " + tellraw(
                "@s", text("  [ 2 ] ", "dark_gray"), text("秘卷残页", "dark_gray", bold=True), text("  — 已售出", "dark_gray")),
            "execute if score #run ab_bought2 matches 0 if score #run ab_contract matches 6 run " + tellraw(
                "@s",
                text("  [ ", "dark_gray"), text("2", "yellow", bold=True), text(" ] ", "dark_gray"),
                text("秘卷残页", "aqua", bold=True),
                text(f"  随机获得并升级一张可用秘卷（{ccost6} 金）", "gray"), text("   "),
                click(f"[ 购买 · {ccost6} 金 ]", "green", "/trigger ab_shop2 set 1", "随机获得并升级一张可用秘卷")),
            "execute if score #run ab_bought2 matches 0 unless score #run ab_contract matches 6 run " + tellraw(
                "@s",
                text("  [ ", "dark_gray"), text("2", "yellow", bold=True), text(" ] ", "dark_gray"),
                text("秘卷残页", "aqua", bold=True),
                text(f"  随机获得并升级一张可用秘卷（{ccost} 金）", "gray"), text("   "),
                click(f"[ 购买 · {ccost} 金 ]", "green", "/trigger ab_shop2 set 1", "随机获得并升级一张可用秘卷")),
            "execute if score #run ab_bought3 matches 1.. run " + tellraw(
                "@s", text("  [ 3 ] ", "dark_gray"), text("疗伤药膏", "dark_gray", bold=True), text("  — 已售出", "dark_gray")),
            "execute if score #run ab_bought3 matches 0 if score #run ab_contract matches 6 run " + tellraw(
                "@s",
                text("  [ ", "dark_gray"), text("3", "yellow", bold=True), text(" ] ", "dark_gray"),
                text("疗伤药膏", "green", bold=True),
                text(f"  回复 {hhp} 点生命（{hcost6} 金）", "gray"), text("   "),
                click(f"[ 购买 · {hcost6} 金 ]", "green", "/trigger ab_shop3 set 1", f"花费 {hcost6} 金币回复 {hhp} 点生命")),
            "execute if score #run ab_bought3 matches 0 unless score #run ab_contract matches 6 run " + tellraw(
                "@s",
                text("  [ ", "dark_gray"), text("3", "yellow", bold=True), text(" ] ", "dark_gray"),
                text("疗伤药膏", "green", bold=True),
                text(f"  回复 {hhp} 点生命（{hcost} 金）", "gray"), text("   "),
                click(f"[ 购买 · {hcost} 金 ]", "green", "/trigger ab_shop3 set 1", f"花费 {hcost} 金币回复 {hhp} 点生命")),
            tellraw("@s", text("已拥有遗物（", "gray"), sc("#t3", "ab_tmp"), text(f"/{len(relics)}）：", "gray")),
            "execute if score #t3 ab_tmp matches 0 run " + tellraw("@s", text("  （暂无遗物）", "dark_gray")),
            *[f"execute if score #run ab_relic{r['id']} matches 1 run " + tellraw(
                "@s", text("  ", "dark_gray"), ic("relic"), text(" ", "light_purple"), text(r["name"], "light_purple", bold=True),
                text(" — " + r["desc"], "gray")) for r in relics],
            tellraw("@s", text("可选：", "dark_gray"),
                    click("[ 离开商店 ]", "yellow", "/trigger ab_leave set 1", "离开商店，准备首领战"),
                    text("   "), abandon_btn, text("   "), deck_btn),
        ]
        p.fn("shop/show", *show)
        owner = "if entity @s[tag=ab_owner]"
        blocked_msg = "execute " + owner + " if score #run ab_phase matches 5 if score #run ab_contract matches 3 run " + tellraw(
            "@s", text("契约·贫困：金币被推回钱袋，商人不肯松口。", "yellow"))

        # ---- 购买入口：契约·贫困拒付；所有价格读 #cost（契约·重赏 6 时 ×1.5）
        p.fn(
            "shop/buy1",
            "execute unless entity @s[tag=ab_owner] run " + tellraw("@s", text("你不在悬赏中。", "gray")),
            f"execute {owner} unless score #run ab_phase matches 5 run " + tellraw("@s", text("现在不在商店中。", "gray")),
            blocked_msg,
            "execute unless score #run ab_contract matches 3 if entity @s[tag=ab_owner] if score #run ab_phase matches 5 "
            "run function abyss:shop/buy1_body",
        )
        p.fn(
            "shop/buy1_body",
            f"execute {owner} if score #run ab_phase matches 5 if score #run ab_bought1 matches 1 run "
            + tellraw("@s", text("遗物盲盒已经售出了。", "yellow")),
            "scoreboard players set #t2 ab_tmp 1",
            *[f"execute if score #run ab_relic{r['id']} matches 0 run scoreboard players set #t2 ab_tmp 0" for r in relics],
            *price_setup(rcost, rcost6),
            f"execute {owner} if score #run ab_phase matches 5 if score #run ab_bought1 matches 0 if score #t2 ab_tmp matches 1 run "
            + tellraw("@s", text("遗物已集齐，商人没有可卖的遗物了。", "gray")),
            f"execute {owner} if score #run ab_phase matches 5 if score #run ab_bought1 matches 0 if score #t2 ab_tmp matches 0 "
            "if score @s ab_gold < #cost ab_tmp run "
            + tellraw("@s", text("金币不足，遗物盲盒需要 ", "yellow"), sc("#cost", "ab_tmp"), text(" 金。", "yellow")),
            f"execute {owner} if score #run ab_phase matches 5 if score #run ab_bought1 matches 0 if score #t2 ab_tmp matches 0 "
            "if score @s ab_gold >= #cost ab_tmp run function abyss:shop/buy1_do",
        )
        p.fn("shop/buy1_do",
             *price_setup(rcost, rcost6),
             "scoreboard players operation @s ab_gold -= #cost ab_tmp",
             "scoreboard players set #run ab_bought1 1",
             "scoreboard players set #run ab_bought 1",
             "function abyss:relic/grant_random",
             "function abyss:shop/show",
             "playsound minecraft:entity.experience_orb.pickup master @s ~ ~ ~ 0.7 1.2",
             "playsound bounty_abyss:sfx_coin master @s ~ ~ ~ 0.7 1.0")
        p.fn(
            "shop/buy2",
            "execute unless entity @s[tag=ab_owner] run " + tellraw("@s", text("你不在悬赏中。", "gray")),
            f"execute {owner} unless score #run ab_phase matches 5 run " + tellraw("@s", text("现在不在商店中。", "gray")),
            blocked_msg,
            "execute unless score #run ab_contract matches 3 if entity @s[tag=ab_owner] if score #run ab_phase matches 5 "
            "run function abyss:shop/buy2_body",
        )
        p.fn(
            "shop/buy2_body",
            f"execute {owner} if score #run ab_phase matches 5 if score #run ab_bought2 matches 1 run "
            + tellraw("@s", text("秘卷残页已经售出了。", "yellow")),
            *price_setup(ccost, ccost6),
            f"execute {owner} if score #run ab_phase matches 5 if score #run ab_bought2 matches 0 "
            "if score @s ab_gold < #cost ab_tmp run "
            + tellraw("@s", text("金币不足，秘卷残页需要 ", "yellow"), sc("#cost", "ab_tmp"), text(" 金。", "yellow")),
            f"execute {owner} if score #run ab_phase matches 5 if score #run ab_bought2 matches 0 "
            "if score @s ab_gold >= #cost ab_tmp run function abyss:shop/buy2_do",
        )
        p.fn("shop/buy2_do",
             *price_setup(ccost, ccost6),
             "function abyss:reward/card_random",
             "execute if score #ok ab_tmp matches 1.. run scoreboard players operation @s ab_gold -= #cost ab_tmp",
             "execute if score #ok ab_tmp matches 1.. run scoreboard players set #run ab_bought2 1",
             "execute if score #ok ab_tmp matches 1.. run scoreboard players set #run ab_bought 2",
             "execute if score #ok ab_tmp matches 0 run "
             + tellraw("@s", text("没有可用的秘卷（可能都已满级），金币未扣。", "yellow")),
             "function abyss:shop/show")
        p.fn(
            "shop/buy3",
            "execute unless entity @s[tag=ab_owner] run " + tellraw("@s", text("你不在悬赏中。", "gray")),
            f"execute {owner} unless score #run ab_phase matches 5 run " + tellraw("@s", text("现在不在商店中。", "gray")),
            blocked_msg,
            "execute unless score #run ab_contract matches 3 if entity @s[tag=ab_owner] if score #run ab_phase matches 5 "
            "run function abyss:shop/buy3_body",
        )
        p.fn(
            "shop/buy3_body",
            f"execute {owner} if score #run ab_phase matches 5 if score #run ab_bought3 matches 1 run "
            + tellraw("@s", text("疗伤药膏已经售出了。", "yellow")),
            *price_setup(hcost, hcost6),
            f"execute {owner} if score #run ab_phase matches 5 if score #run ab_bought3 matches 0 "
            "if score @s ab_gold < #cost ab_tmp run "
            + tellraw("@s", text("金币不足，疗伤药膏需要 ", "yellow"), sc("#cost", "ab_tmp"), text(" 金。", "yellow")),
            f"execute {owner} if score #run ab_phase matches 5 if score #run ab_bought3 matches 0 "
            "if score @s ab_gold >= #cost ab_tmp run function abyss:shop/buy3_do",
        )
        p.fn("shop/buy3_do",
             *price_setup(hcost, hcost6),
             "scoreboard players set #h ab_tmp 0",
             "execute store result score #h ab_tmp run data get entity @s Health 1",
             "execute if score #h ab_tmp >= #run ab_maxhp run " + tellraw("@s", text("生命已满，无需治疗。", "gray")),
             "execute if score #h ab_tmp < #run ab_maxhp run scoreboard players operation @s ab_gold -= #cost ab_tmp",
             "execute if score #h ab_tmp < #run ab_maxhp run scoreboard players set #run ab_bought3 1",
             f"execute if score #h ab_tmp < #run ab_maxhp run effect give @s minecraft:instant_health 1 {hamp} true",
             "execute if score #h ab_tmp < #run ab_maxhp run playsound minecraft:item.honey_bottle.drink master @s ~ ~ ~ 0.8 1.0",
             "execute if score #h ab_tmp < #run ab_maxhp run "
             + tellraw("@s", text("花费 ", "green"), sc("#cost", "ab_tmp"), text(f" 金币，回复 {hhp} 点生命。", "green")),
             "function abyss:shop/show")
        p.fn("shop/leave",
             "execute unless score #run ab_rift_on matches 1 run function abyss:route/complete",
             "execute if score #run ab_rift_on matches 1 run function abyss:rift/shop_done",
             tellraw("@s", text("[商店] ", "aqua", bold=True), text("你带着货物离开了流浪商人。", "gray")))
        p.fn("run/leave",
             "execute unless entity @s[tag=ab_owner] run " + tellraw("@s", text("你不在悬赏中。", "gray")),
             f"execute {owner} unless score #run ab_phase matches 5 run " + tellraw("@s", text("现在不在商店中。", "gray")),
             f"execute {owner} if score #run ab_phase matches 5 run function abyss:shop/leave")

    # ----- C4 W2: 解锁树 + 觉醒祭坛 + 契约祭坛

    def build_unlock(self) -> None:
        """C4 W2 解锁树：unlock/show|count|line/N|buy|buy_do|apply + abyss:unlock_open。"""
        p = self.pack
        nodes = sorted(self.game["unlock"]["nodes"], key=lambda n: n["id"])
        node_by_id = {n["id"]: n for n in nodes}

        def tag(nid: int) -> str:
            return f"ab_unlock_{nid}"

        def req_conds(node: dict) -> list[str]:
            return [f"if entity @s[tag={tag(r)}]" for r in node["requires"]]

        def gate_conds(node: dict) -> list[str]:
            return [f"if score @s {g['stat']} matches {g['min']}.." for g in node["gates"]]

        def req_text(node: dict) -> str:
            parts = [f"需 {node['cost']} 印记"]
            for r in node["requires"]:
                parts.append(f"需先觉醒 N{r} {node_by_id[r]['name']}")
            for g in node["gates"]:
                parts.append(f"需 {UNLOCK_GATE_LABELS[g['stat']]}{g['min']}")
            return " · " + " · ".join(parts)

        # 已觉醒计数（#uc ab_tmp）
        count_lines = ["scoreboard players set #uc ab_tmp 0"]
        for n in nodes:
            count_lines.append(
                f"execute if entity @s[tag={tag(n['id'])}] run scoreboard players add #uc ab_tmp 1")
        p.fn("unlock/count", *count_lines)

        # 页面：命令 12 行（≤12）；聊天输出 10 行（页头 + 8 节点 + 页脚）
        header = tellraw("@s",
                         text("觉醒祭坛", "gold", bold=True),
                         text(" · 累计印记 ", "gray"), sc("@s", "ab_marks"),
                         text(" · 已觉醒 ", "gray"), sc("#uc", "ab_tmp"), text("/8", "gray"))
        footer = tellraw("@s", text("点击 [解锁] 或输入 /trigger ab_unlock set 1..8 购买；/trigger ab_unlock set 9 刷新页面。", "gray"))
        show_lines = [
            f"advancement revoke @s only {UNLOCK_ADVANCEMENT}",
            "function abyss:unlock/count",
            header,
            *[f"function abyss:unlock/line/{n['id']}" for n in nodes],
            footer,
        ]
        if len(show_lines) > 12:
            raise ConfigError(f"unlock/show exceeds 12 lines ({len(show_lines)})")
        p.fn("unlock/show", *show_lines)

        # 每个节点一行状态：已觉醒 / 可解锁（带 [解锁] click）/ 未满足（列出具体需求）
        for n in nodes:
            nid = n["id"]
            name = n["name"]
            etext = n["effect_text"]
            cost = n["cost"]
            pending = [text(" · 待 C5", "dark_gray")] if nid in UNLOCK_PENDING_C5 else []
            unlocked_row = tellraw(
                "@s", text("[✓] ", "green"), text(f"N{nid} {name}", "green", bold=True),
                text(" · " + etext, "gray"), *pending)
            met = [f"unless entity @s[tag={tag(nid)}]"] + req_conds(n) + gate_conds(n) + [f"if score @s ab_marks matches {cost}.."]
            unlockable_row = tellraw(
                "@s", text("[ ] ", "gray"), text(f"N{nid} {name}", "white", bold=True),
                text(" · " + etext, "gray"), *pending,
                text(f" · 需 {cost} 印记", "dark_gray"), text("  "),
                click("[解锁]", "green", f"/trigger ab_unlock set {nid}", f"觉醒 {name}（消耗 {cost} 印记）"))
            locked_row = tellraw(
                "@s", text("[ ] ", "dark_gray"), text(f"N{nid} {name}", "dark_gray", bold=True),
                text(" · " + etext, "gray"), *pending, text(req_text(n), "dark_gray"))
            p.fn(
                f"unlock/line/{nid}",
                "scoreboard players set #ok ab_tmp 0",
                f"execute {' '.join(met)} run scoreboard players set #ok ab_tmp 1",
                f"execute if entity @s[tag={tag(nid)}] run {unlocked_row}",
                f"execute unless entity @s[tag={tag(nid)}] if score #ok ab_tmp matches 1 run {unlockable_row}",
                f"execute unless entity @s[tag={tag(nid)}] if score #ok ab_tmp matches 0 run {locked_row}",
            )

        # 购买：门（非挑战者 + #run ab_phase 0）→ 已觉醒 / 前置 / 门槛 / 印记不足 → buy_do
        gatepass = "if entity @s[tag=!ab_owner] if score #run ab_phase matches 0"
        door_msg = tellraw("@s", text("只能回到营地·觉醒祭坛解锁。", "yellow"))
        buy_lines = [
            "# C4 W2 觉醒祭坛购买：#t = @s ab_unlock（1..8）；先过门再逐项校验，失败报具体缺项",
            "scoreboard players operation #t ab_tmp = @s ab_unlock",
            "execute if score #t ab_tmp matches 1..8 if entity @s[tag=ab_owner] run " + door_msg,
            "execute if score #t ab_tmp matches 1..8 unless entity @s[tag=ab_owner] unless score #run ab_phase matches 0 run " + door_msg,
        ]
        for n in nodes:
            nid = n["id"]
            cost = n["cost"]
            base = f"execute {gatepass} if score #t ab_tmp matches {nid}"
            buy_lines.append(
                f"{base} if entity @s[tag={tag(nid)}] run "
                + tellraw("@s", text(f"N{nid} {n['name']} 已觉醒。", "gray")))
            locked = f"{base} unless entity @s[tag={tag(nid)}]"
            met: list[str] = []
            for r in n["requires"]:
                cond = " ".join([locked] + met + [f"unless entity @s[tag={tag(r)}]"])
                buy_lines.append(
                    f"{cond} run "
                    + tellraw("@s", text(f"需要先觉醒 N{r} {node_by_id[r]['name']}。", "yellow")))
                met.append(f"if entity @s[tag={tag(r)}]")
            for g in n["gates"]:
                stat = g["stat"]
                gmin = g["min"]
                cond = " ".join([locked] + met + [f"unless score @s {stat} matches {gmin}.."])
                buy_lines.append(
                    f"{cond} run "
                    + tellraw("@s", text(f"需 {UNLOCK_GATE_LABELS[stat]}{gmin}，当前 ", "yellow"),
                              sc("@s", stat), text("。", "yellow")))
                met.append(f"if score @s {stat} matches {gmin}..")
            if cost > 0:
                cond = " ".join([locked] + met + [f"if score @s ab_marks matches ..{cost - 1}"])
                buy_lines.append(
                    f"{cond} run "
                    + tellraw("@s", text(f"印记不足，需 {cost} 印记，当前 ", "yellow"),
                              sc("@s", "ab_marks"), text("。", "yellow")))
            cond = " ".join([locked] + met + [f"if score @s ab_marks matches {cost}.."])
            buy_lines.append(f"{cond} run function abyss:unlock/buy_do")
        p.fn("unlock/buy", *buy_lines)

        # 落账：扣印记 + 掩码位值 + 永久 tag + 回执 + 音效 + 刷新
        do_lines = ["# C4 W2 觉醒祭坛落账：#t=节点号；双写 tag @s add ab_unlock_N 与 @s ab_unlock_mask += 2^(N-1)"]
        for n in nodes:
            nid = n["id"]
            cost = n["cost"]
            bit = unlock_bit(nid)
            cond = f"execute if score #t ab_tmp matches {nid}"
            if cost > 0:
                do_lines.append(f"{cond} run scoreboard players remove @s ab_marks {cost}")
            do_lines.append(f"{cond} run scoreboard players add @s ab_unlock_mask {bit}")
            do_lines.append(f"{cond} run tag @s add {tag(nid)}")
            parts = [text("[觉醒] ", "gold", bold=True), text(f"N{nid} {n['name']}", "green", bold=True),
                     text(" — " + n["effect_text"], "gray")]
            if nid in UNLOCK_PENDING_C5:
                parts.append(text(" · 待 C5", "dark_gray"))
            do_lines.append(f"{cond} run " + tellraw("@s", *parts))
        do_lines += [
            "playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.8 1.2",
            "function abyss:unlock/show",
        ]
        p.fn("unlock/buy_do", *do_lines)

        # 开局生效：N1 起始金币 +4（ab_gold 0 之后）；N4 免费重抽标记；N5 额外随机秘卷（open_draft 前）
        p.fn(
            "unlock/apply",
            "# C4 W2 解锁树开局生效（run/start 在 @s ab_gold 0 之后、run/open_draft 之前调用）",
            "# N1 启程：每局起始金币 +4",
            "execute if entity @s[tag=ab_unlock_1] run scoreboard players add @s ab_gold 4",
            "# N4 旧牌匣：每局首次重抽免费标记（run/reroll_request 读取）",
            "execute if entity @s[tag=ab_unlock_4] run scoreboard players set #run ab_free_reroll 1",
            "# N5 古碑拓片：每局开局额外 1 张随机秘卷（reward/card_random 直接入牌组，不进入选牌）",
            "execute if entity @s[tag=ab_unlock_5] run function abyss:reward/card_random",
            "# N2/N3/N6/N7/N8 分别在 run/cleared_main、C3-3 选职、run/tick_fighting、daily/record、C5 读取 tag",
        )
        p.data_file("advancements/unlock_open.json",
                    _interaction_advancement(UNLOCK_INTERACTION_TAG, "abyss:unlock/show"))

    def build_contract_altar(self) -> None:
        """C4 W2 契约祭坛：contract/show|offer_roll|pick|chosen + abyss:contract_open。"""
        p = self.pack
        contracts = sorted(self.game["contracts"], key=lambda c: c["id"])
        gate_tag = {c["id"]: c.get("requires_tag") for c in contracts}
        free_ids = [c["id"] for c in contracts if not gate_tag[c["id"]]]
        all_ids = [c["id"] for c in contracts]
        cap_free = max(free_ids)
        cap_all = max(all_ids)
        offer_gate_tag = gate_tag.get(cap_all) or "ab_unlock_7"

        # 候选生成：三槽全空时调用；日期哈希确定性轮换（与 contract_offer_ids 同义，无新增随机谓词）
        p.fn(
            "contract/offer_roll",
            "# C4 W2 契约候选：三槽全空时按日期哈希生成 3 个不重复候选（1..5；觉醒 N7 后 1..10）",
            "# base = day % cap；候选 = base+1, base+2, base+3（超过 cap 回绕）；day 未注入回退 20261229",
            f"scoreboard players set #t1 ab_tmp {cap_free}",
            f"execute if entity @s[tag={offer_gate_tag}] run scoreboard players set #t1 ab_tmp {cap_all}",
            f"scoreboard players set #t2 ab_tmp {CONTRACT_OFFER_FALLBACK_DAY}",
            "execute if score #daily ab_day matches 20000101..29991231 run "
            "scoreboard players operation #t2 ab_tmp = #daily ab_day",
            "scoreboard players operation #t3 ab_tmp = #t2 ab_tmp",
            "scoreboard players operation #t3 ab_tmp %= #t1 ab_tmp",
            "scoreboard players operation #t2 ab_tmp = #t3 ab_tmp",
            "scoreboard players add #t2 ab_tmp 1",
            "scoreboard players operation @s ab_ct_offer1 = #t2 ab_tmp",
            "scoreboard players operation #t2 ab_tmp = #t3 ab_tmp",
            "scoreboard players add #t2 ab_tmp 2",
            "execute if score #t2 ab_tmp > #t1 ab_tmp run scoreboard players operation #t2 ab_tmp -= #t1 ab_tmp",
            "scoreboard players operation @s ab_ct_offer2 = #t2 ab_tmp",
            "scoreboard players operation #t2 ab_tmp = #t3 ab_tmp",
            "scoreboard players add #t2 ab_tmp 3",
            "execute if score #t2 ab_tmp > #t1 ab_tmp run scoreboard players operation #t2 ab_tmp -= #t1 ab_tmp",
            "scoreboard players operation @s ab_ct_offer3 = #t2 ab_tmp",
        )

        empty_offers = ("unless score @s ab_ct_offer1 matches 1..10 unless score @s ab_ct_offer2 matches 1..10 "
                        "unless score @s ab_ct_offer3 matches 1..10")
        show = [
            f"advancement revoke @s only {CONTRACT_ADVANCEMENT}",
            f"execute {empty_offers} run function abyss:contract/offer_roll",
        ]
        show.append(
            "execute unless score @s ab_contract matches 1..10 run "
            + tellraw("@s", text("◆ 契约祭坛 ◆", "gold", bold=True),
                      text(" 当前契约：", "gray"), text("无", "dark_gray")))
        for c in contracts:
            cid, name, rule = c["id"], c["name"], c["rule"]
            show.append(
                f"execute if score @s ab_contract matches {cid} run "
                + tellraw("@s", text("◆ 契约祭坛 ◆", "gold", bold=True),
                          text(" 当前契约：", "gray"), text(name, "white", bold=True),
                          text(" — " + rule, "gray")))
        for t in (1, 2, 3):
            slot_obj = f"ab_ct_offer{t}"
            show.append(
                f"execute unless score @s {slot_obj} matches 1..10 run "
                + tellraw("@s", text(f"候选 {t}：", "gray"), text("空", "dark_gray")))
            for c in contracts:
                cid, name, rule, req = c["id"], c["name"], c["rule"], gate_tag[c["id"]]
                base = f"execute if score @s {slot_obj} matches {cid}"
                if req:
                    show.append(
                        f"{base} if entity @s[tag={req}] run "
                        + tellraw("@s", text(f"候选 {t}：", "gray"), text(name, "white", bold=True),
                                  text(" — " + rule, "gray"), text("   "),
                                  click(f"[选 {t}]", "green", f"/trigger ab_contract_pick set {t}",
                                        f"选择契约 {name}")))
                    show.append(
                        f"{base} unless entity @s[tag={req}] run "
                        + tellraw("@s", text(f"候选 {t}：", "gray"), text(name, "dark_gray", bold=True),
                                  text(" — 未解锁（需觉醒日晷 N7）", "dark_gray")))
                else:
                    show.append(
                        f"{base} run "
                        + tellraw("@s", text(f"候选 {t}：", "gray"), text(name, "white", bold=True),
                                  text(" — " + rule, "gray"), text("   "),
                                  click(f"[选 {t}]", "green", f"/trigger ab_contract_pick set {t}",
                                        f"选择契约 {name}")))
        # 降级兜底：三槽仍空（正常不会发生，offer_roll 至少能填 1..5）时列出直选列表
        for c in contracts:
            cid, name, rule, req = c["id"], c["name"], c["rule"], gate_tag[c["id"]]
            cond = f"execute {empty_offers}" + (f" if entity @s[tag={req}]" if req else "")
            show.append(
                f"{cond} run "
                + tellraw("@s", text(f"直选 {cid}：", "gray"), text(name, "white", bold=True),
                          text(" — " + rule, "gray"), text("   "),
                          click(f"[选 {cid}]", "green", f"/trigger ab_contract_pick set {cid + 3}",
                                f"直接选择契约 {name}")))
        show.append(tellraw("@s", text(
            "点击 [选 1..3] 选择候选，或输入 /trigger ab_contract_pick set 1..3；set 0 清除当前契约。", "gray")))
        show.append(tellraw("@s",
                            click("[清除契约]", "red", "/trigger ab_contract_pick set 0", "清除当前契约")))
        show.append(
            f"execute unless entity @s[tag={offer_gate_tag}] run "
            + tellraw("@s", text("觉醒日晷（N7）可解锁契约 6–10。", "dark_gray")))
        p.fn("contract/show", *show)

        # 选择：0 清除；1..3 选候选（校验存在/解锁）；4..13 直选契约 t-3（校验解锁）
        pick = [
            "# C4 W2 契约选择：0 清除并刷新；1..3 选候选槽；4..13 直选契约 1..10（4→1 … 13→10）",
            "execute if score @s ab_contract_pick matches 0 run scoreboard players set @s ab_contract 0",
            "execute if score @s ab_contract_pick matches 0 run "
            + tellraw("@s", text("[契约] ", "gold", bold=True), text("已清除当前契约。", "gray")),
            "execute if score @s ab_contract_pick matches 0 run function abyss:contract/show",
        ]
        for t in (1, 2, 3):
            slot_obj = f"ab_ct_offer{t}"
            pick.append(
                f"execute if score @s ab_contract_pick matches {t} unless score @s {slot_obj} matches 1..10 run "
                + tellraw("@s", text(f"候选 {t} 为空，请选择其他候选。", "yellow")))
            for c in contracts:
                cid, name, req = c["id"], c["name"], gate_tag[c["id"]]
                base = f"execute if score @s ab_contract_pick matches {t} if score @s {slot_obj} matches {cid}"
                if req:
                    pick.append(f"{base} if entity @s[tag={req}] run scoreboard players set @s ab_contract {cid}")
                    pick.append(f"{base} if entity @s[tag={req}] run function abyss:contract/chosen")
                    pick.append(
                        f"{base} unless entity @s[tag={req}] run "
                        + tellraw("@s", text(f"契约 {cid} {name} 未解锁：需觉醒日晷 N7。", "yellow")))
                else:
                    pick.append(f"{base} run scoreboard players set @s ab_contract {cid}")
                    pick.append(f"{base} run function abyss:contract/chosen")
        for c in contracts:
            cid, name, req = c["id"], c["name"], gate_tag[c["id"]]
            val = cid + 3
            base = f"execute if score @s ab_contract_pick matches {val}"
            if req:
                pick.append(f"{base} if entity @s[tag={req}] run scoreboard players set @s ab_contract {cid}")
                pick.append(f"{base} if entity @s[tag={req}] run function abyss:contract/chosen")
                pick.append(
                    f"{base} unless entity @s[tag={req}] run "
                    + tellraw("@s", text(f"契约 {cid} {name} 未解锁：需觉醒日晷 N7。", "yellow")))
            else:
                pick.append(f"{base} run scoreboard players set @s ab_contract {cid}")
                pick.append(f"{base} run function abyss:contract/chosen")
        p.fn("contract/pick", *pick)

        chosen = ["# C4 W2 契约落盘回执：@s ab_contract 已写入后播报并刷新契约页"]
        for c in contracts:
            cid, name, rule = c["id"], c["name"], c["rule"]
            chosen.append(
                f"execute if score @s ab_contract matches {cid} run "
                + tellraw("@s", text("[契约] ", "gold", bold=True), text("已选择：", "gray"),
                          text(name, "white", bold=True), text(" — " + rule, "gray")))
        chosen += [
            "playsound minecraft:block.amethyst_block.chime master @s ~ ~ ~ 0.6 1.2",
            "function abyss:contract/show",
        ]
        p.fn("contract/chosen", *chosen)
        p.data_file("advancements/contract_open.json",
                    _interaction_advancement(CONTRACT_INTERACTION_TAG, "abyss:contract/show"))

    # ----- world layout (M1-1)

    def build_world(self) -> None:
        p = self.pack
        world = self.game["world"]
        lines = [
            "# Place the 10 first-act rooms (operator command; safe to re-run).",
            "# Marker entities are the gate triggers walked into in phase 6 (see gen_world.GATES).",
            "execute in minecraft:overworld run kill @e[type=minecraft:marker,tag=ab_gate]",
        ]
        for name, origin in world["rooms"].items():
            x, y, z = origin
            lines.append(f"execute in minecraft:overworld run place template abyss:rooms/{name} {x} {y} {z}")
        offsets = {"n": (13.5, 1, 1.5), "s": (13.5, 1, 25.5),
                   "w": (1.5, 1, 13.5), "e": (25.5, 1, 13.5)}
        for name, origin in world["rooms"].items():
            ox, oy, oz = origin
            for door in gen_world.GATES[name]:
                dx, dy, dz = offsets[door]
                lines.append(
                    f"execute in minecraft:overworld run summon minecraft:marker "
                    f"{crowd(ox + dx)} {crowd(oy + dy)} {crowd(oz + dz)} {{Tags:[\"ab_gate\"]}}")
        lines += stele_ingame.world_setup_lines(self.game)
        # C3-3 营地选职石台：先 kill 同 tag 旧 interaction，再 summon 剑士/游侠两座命中箱
        # （放在 verb 段之前，保持 verb 段仍紧贴 B10 word-altar 末尾 3 行）
        lines.append("# C3-3 营地选职石台：右键选剑士/游侠（进度 class_select_blade / class_select_ranger）")
        for cfg in C3_CLASS_SELECT.values():
            lines.append(f"execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag={cfg['tag']}]")
        for cfg in C3_CLASS_SELECT.values():
            x, y, z = cfg["pos"]
            lines.append(
                f"execute in minecraft:overworld run summon minecraft:interaction "
                f"{x:g} {y:g} {z:g} "
                f'{{Tags:["{cfg["tag"]}"],width:1.0f,height:2.0f,response:1b}}')
        lines += verb_ingame.world_setup_lines(self.game)
        lines += word_altar_ingame.world_setup_lines(self.word_altar_ctx)
        # C4 W1 图鉴书架（仅此一件套；其余三件套归 W2/W3）
        lines += self.codex_world_setup_lines()
        # C4 W3 日晷 interaction（旧 camp 南墙 (1876,252,2103)；先 kill 同 tag 再 summon）
        lines += daily_world_setup_lines(self.game)
        lines += c4_world_setup_lines()
        p.fn("world/setup", *lines)

    # ----- C2: 31 zone templates / three-act staging layout / forceload inventory
    def build_world_zones(self) -> None:
        """C2 三幕 31 模板独立展示区（离线可验证；不替换旧 rooms/ 运行时）。"""
        p = self.pack
        zones = self.world["zones"]
        entries: list[tuple[str, dict]] = [("camp", zones["camp"])]
        for act in (1, 2, 3):
            act_cfg = zones["acts"][str(act)]
            for room in gen_world.ZONE_ROOMS:
                entries.append((f"act{act}/{room}", act_cfg["rooms"][room]))

        def gate_lines(origin: list[int], size: list[int], gates: list[str]) -> list[str]:
            ox, oy, oz = origin
            sx, _sy, sz = size
            cx, cz = sx // 2, sz // 2
            offsets = {
                "n": (cx + 0.5, 1, 1.5), "s": (cx + 0.5, 1, sz - 1.5),
                "w": (1.5, 1, cz + 0.5), "e": (sx - 1.5, 1, cz + 0.5),
            }
            out = []
            for side in gates:
                dx, dy, dz = offsets[side]
                out.append(
                    f"execute in minecraft:overworld run summon minecraft:marker "
                    f"{crowd(ox + dx)} {crowd(oy + dy)} {crowd(oz + dz)} "
                    f"{{Tags:[\"ab_zone_gate\"]}}")
            return out

        regions = zones["forceload_regions"]
        p.fn("world/zones_forceload",
             "# C2 三幕 31 模板独立翼 forceload（31 条区块盒 = "
             f"{zones['forceload_chunks_total']} 区块；与旧 rooms/ + arena 的 44 块合计 "
             f"{zones['legacy_compat']['combined_forceload_chunks']}/{zones['forceload_limit_per_dim']}）",
             *[f"execute in minecraft:overworld run forceload add "
               f"{r[0]} {r[1]} {r[2]} {r[3]}" for r in regions])
        p.fn("world/zones_cleanup",
             "# C2 清理 zones 独立翼门 marker 与 forceload（不影响旧 rooms/ 十房）",
             "execute in minecraft:overworld run kill @e[type=minecraft:marker,tag=ab_zone_gate]",
             *[f"execute in minecraft:overworld run forceload remove "
               f"{r[0]} {r[1]} {r[2]} {r[3]}" for r in regions])
        setup = [
            "# C2 三幕 31 模板展示区（独立翼，不替代 rooms/ 旧十房运行时）",
            "function abyss:world/zones_forceload",
            "execute in minecraft:overworld run kill @e[type=minecraft:marker,tag=ab_zone_gate]",
        ]
        for tid, cfg in entries:
            x, y, z = cfg["origin"]
            setup.append(
                f"execute in minecraft:overworld run place template "
                f"abyss:zones/{tid} {x} {y} {z}")
        for _tid, cfg in entries:
            setup.extend(gate_lines(cfg["origin"], cfg["size"], cfg["gates"]))
        p.fn("world/zones_setup", *setup)
        for act in (1, 2, 3):
            act_lines = [f"# C2 第{act}幕（{gen_world.ZONE_ACT_NAMES[act]}）10 模板独立翼"]
            for room in gen_world.ZONE_ROOMS:
                tid = f"act{act}/{room}"
                cfg = zones["acts"][str(act)]["rooms"][room]
                x, y, z = cfg["origin"]
                act_lines.append(
                    f"execute in minecraft:overworld run place template "
                    f"abyss:zones/{tid} {x} {y} {z}")
            p.fn(f"world/zones_act/{act}", *act_lines)
        p.fn("world/zones_sync_act",
             "# C2 按 #run ab_act 分派当前幕 10 模板（未接入旧 runtime；迁移时由 run/start / run/next_act 调用）",
             "execute if score #run ab_act matches 1 run function abyss:world/zones_act/1",
             "execute if score #run ab_act matches 2 run function abyss:world/zones_act/2",
             "execute if score #run ab_act matches 3 run function abyss:world/zones_act/3")

    # ----- M1-2: world rooms / walking between rooms

    def build_rooms(self) -> None:
        """M1-2: phase 6 = walk through a gate to the next world room."""
        p = self.pack
        idx = self.room_index
        for name in self.room_order:
            i = idx[name]
            cx, cy, cz = self.room_center(name)
            p.fn(f"room/enter/{i}",
                 f"execute in minecraft:overworld run tp @s {crowd(cx)} {crowd(cy)} {crowd(cz)} 0 0",
                 f"scoreboard players set #run ab_room {i}",
                 "scoreboard players set #run ab_next 0",
                 "function abyss:room/arrive")
        p.fn("room/travel",
             *[f"execute if score #run ab_next matches {i} run function abyss:room/enter/{i}"
               for i in range(len(self.room_order))])
        p.fn("room/gate_tick",
             "# executed as the owner; check a gate marker within 1.8 blocks of the player",
             "execute at @s if entity @e[type=minecraft:marker,tag=ab_gate,distance=..1.8] "
             "run function abyss:room/travel")
        labels = {
            "camp": ("→ 营地", "gray"), "entrance": ("→ 入口大厅", "gray"),
            "combat_a": ("→ 战斗房", "gold"), "combat_b": ("→ 战斗房 · 深处", "gold"),
            "elite": ("→ 精英伏击", "red"), "rest": ("→ 余烬营地", "green"),
            "event": ("→ 奇遇", "light_purple"), "shop": ("→ 流浪商人", "aqua"),
            "fork": ("→ 岔路大厅", "gold"), "boss": ("→ 首领王座", "red"),
        }
        prompt = [
            "title @s times 5 40 10",
            title("@s", "title", text("前路已开", "gold", bold=True)),
        ]
        for i, name in enumerate(self.room_order):
            label, color = labels[name]
            prompt.append(f"execute if score #run ab_next matches {i} run "
                          + title("@s", "subtitle", text(label, color)))
        prompt += [
            tellraw("@s", text("[深渊] ", "gold", bold=True), text("走向任意一道铁栅门，前往下一间房。", "yellow")),
            "playsound minecraft:block.iron_door.open master @s ~ ~ ~ 0.7 1.0",
        ]
        p.fn("room/walk_prompt", *prompt)
        p.fn("room/arrive",
             "execute if score #run ab_node matches 1..5 run function abyss:room/arrive_route",
             "execute if score #run ab_node matches 0 run function abyss:room/arrive_stage")
        p.fn("room/arrive_stage",
             f"execute if score #run ab_room matches {idx['fork']} run function abyss:run/open_fork",
             *[f"execute if score #run ab_room matches {idx[name]} run function abyss:room/arrive_fight"
               for name in ("combat_a", "combat_b", "boss")])
        p.fn("room/arrive_fight",
             # B8 裂缝回廊：下一幕第一间战斗房（combat_a）前，若带着上幕未选的岔路，先开裂缝菜单
             f"execute if score #run ab_room matches {idx['combat_a']} if score #run ab_newact matches 1 "
             "if score #run ab_rift1 matches 1..5 run function abyss:rift/open",
             "execute if score #run ab_rift_gate matches 0 run function abyss:room/fight_begin")
        p.fn("room/fight_begin",
             "scoreboard players set #run ab_phase 1",
             "function abyss:run/effects",
             "execute if score #run ab_newact matches 1 run function abyss:run/act_intro",
             "function abyss:spawn/current")
        p.fn("room/arrive_route",
             *[f"execute if score #run ab_node matches {nid} run function abyss:route/arrive_{self.node_by_id[nid]['key']}"
               for nid in (1, 2, 3, 4, 5)])
        p.fn("run/go_fork",
             "scoreboard players set #run ab_next 8",
             "function abyss:room/walk_prompt",
             "scoreboard players set #run ab_phase 6")

    # ----- spawning / bosses

    def build_spawns(self) -> None:
        p = self.pack
        # Buffs that trigger at the start of every wave, normal and boss alike.
        wave_start = ["# Cards 9 / 20 / 26: buffs at wave start"]
        if 9 in self.card_by_id:
            for lvl in range(1, self.card_by_id[9]["max_level"] + 1):
                wave_start.append(
                    f"execute if score #run ab_lv9 matches {lvl} run effect give @s minecraft:absorption 120 {lvl - 1} true")
        if 20 in self.card_by_id:
            wave_start += [
                "execute if score #run ab_lv20 matches 1 run effect give @s minecraft:strength 8 0 true",
                "execute if score #run ab_lv20 matches 2 run effect give @s minecraft:strength 10 1 true",
            ]
        if 26 in self.card_by_id:
            arrow_item = self.arrow_item()
            for lvl in range(1, self.card_by_id[26]["max_level"] + 1):
                wave_start.append(
                    f"execute if score #run ab_lv26 matches {lvl} run give @s {arrow_item} {4 * lvl}")
        # C3 弦音盒/铜弦匣（wave_arrows + wave_gold）：波始发箭与金币（文本口径=波开始；旧聚金磁石 wave_gold 仍在波清）
        arrow_item = self.arrow_item()
        for relic, cond, val in self.relics_with("wave_arrows"):
            wave_start.append(f"execute {cond} run give @s {arrow_item} {int(val)}")
        for relic, cond, val in self.relics_with("wave_gold"):
            if "wave_arrows" not in relic.get("effects", {}):
                continue
            wave_start.append(f"execute {cond} run scoreboard players add @s ab_gold {int(val)}")
            wave_start.append(f"execute {cond} run scoreboard players add #run ab_gold_total {int(val)}")
        # C3-3 游侠波始：重置回风匣每波补箭旗标，并结算被动「远目」0 箭补 8（在 9/15 波始发箭之后）
        wave_start += [
            "scoreboard players set #refill17 ab_relic17 0",
            "execute if score #run ab_class matches 2 run function abyss:ranger/wave_start",
        ]
        p.fn("run/wave_start", "scoreboard players set #run ab_beat 0", *wave_start)

        disp = []
        for act in sorted(self.game["acts"], key=lambda a: a["id"]):
            for stage_key, stage in act["stages"].items():
                variants = stage_variants(stage)
                fname = f"spawn/a{act['id']}s{stage_key}"
                disp.append(
                    f"execute if score #run ab_act matches {act['id']} if score #run ab_stage matches {stage_key} "
                    f"run function abyss:{fname}")
                entry = [
                    f"# act {act['id']} stage {stage_key}: {len(variants)} variant(s)",
                    "function abyss:run/wave_start",
                    "scoreboard players set #variant ab_tmp 0",
                ]
                if len(variants) == 1:
                    entry.append(f"function abyss:{fname}/v1")
                else:
                    weights = [float(v.get("chance", 0)) for v in variants]
                    remaining = sum(weights)
                    for i, (variant, w) in enumerate(zip(variants, weights), start=1):
                        if remaining - w <= 1e-12 or w / remaining >= 1.0:
                            entry.append(
                                f"execute if score #variant ab_tmp matches 0 run scoreboard players set #variant ab_tmp {i}")
                        else:
                            pred = f"spawn/{act['id']}/{stage_key}/v{i}"
                            self.pred_file(pred, w / remaining)
                            entry.append(
                                f"execute if score #variant ab_tmp matches 0 if predicate abyss:{pred} "
                                f"run scoreboard players set #variant ab_tmp {i}")
                        remaining -= w
                    for i in range(1, len(variants) + 1):
                        entry.append(
                            f"execute if score #variant ab_tmp matches {i} run function abyss:{fname}/v{i}")
                p.fn(fname, *entry)
                for i, variant in enumerate(variants, start=1):
                    vname = variant.get("name") or stage.get("name") or f"第{stage_key}阶段"
                    vlines = [
                        f"# variant {i}: {vname}",
                        title("@s", "subtitle", *[text("第 ", "gray"), sc("#run", "ab_stage"),
                                                     text(" 阶段 · ", "gray"), text(vname, "gold", bold=True)]),
                    ]
                    pi = 0
                    wave_room = "combat_a" if str(stage_key) == "1" else "combat_b"
                    for group in variant["spawns"]:
                        spawn_lines, pi = self.spawn_group_lines(group, pi, room=wave_room)
                        vlines += spawn_lines
                    vlines.append(
                        tellraw("@s", text("▸ ", "gold"),
                                text(f"第 {['一', '二', '三', '四', '五', '六', '七', '八', '九'][act['id'] - 1]}幕 · {vname}", "gold", bold=True),
                                text("  敌潮来袭", "gray")))
                    vlines.append("playsound minecraft:entity.zombie.ambient master @s ~ ~ ~ 0.5 0.8")
                    p.fn(f"{fname}/v{i}", *vlines)
        # stage 3 => boss roll (wave buffs are applied inside boss/roll)
        disp.append(f"execute if score #run ab_stage matches {self.stages} if score #run ab_act matches 1..{self.max_acts} run function abyss:boss/roll")
        p.fn("spawn/current", *disp)

        # boss roll (weighted variants by act; V1 has one per act, code is ready for variants)
        roll = ["function abyss:run/wave_start", "scoreboard players set #run ab_bossid 0"]
        for act_id in range(1, self.max_acts + 1):
            bosses = self.boss_rows_for_act(act_id)
            weights = [float(b["chance"]) for b in bosses]
            remaining = sum(weights)
            for i, boss in enumerate(bosses):
                w = weights[i]
                cond = f"if score #run ab_act matches {act_id} if score #run ab_bossid matches 0"
                if remaining - w <= 1e-12:
                    roll.append(f"execute {cond} run scoreboard players set #run ab_bossid {boss['id']}")
                else:
                    chance = w / remaining
                    if chance >= 1.0:
                        roll.append(f"execute {cond} run scoreboard players set #run ab_bossid {boss['id']}")
                    else:
                        pred = f"boss/{act_id}/{boss['id']}"
                        self.pred_file(pred, chance)
                        roll.append(f"execute {cond} if predicate abyss:{pred} run scoreboard players set #run ab_bossid {boss['id']}")
                    remaining -= w
        for boss in self.bosses:
            roll.append(f"execute if score #run ab_bossid matches {boss['id']} run function abyss:boss/spawn/{boss['id']}")
        p.fn("boss/roll", *roll)

        for boss in self.bosses:
            bid = boss["id"]
            enemy = self.boss_as_enemy(boss)
            boss_hp = float(boss["hp"])
            bmax = int(round(boss_hp))
            bmax_c2 = int(round(boss_hp * 1.25))
            bmax_c5 = int(round(boss_hp * 1.3))
            boss_point = self.room_point("boss", self.world["boss_spawn"])
            enemy_c1 = self.enemy_variant(enemy, speed_mult=1.3)
            enemy_c2 = self.enemy_variant(enemy, hp_mult=1.25)
            enemy_c5 = self.enemy_variant(enemy, hp_mult=1.3)
            default_cond = ("unless score #run ab_contract matches 1 unless score #run ab_contract matches 2 "
                            "unless score #run ab_contract matches 5")
            lines = [
                f"# boss {bid}: {boss['name']}",
                "scoreboard players set #run ab_bmax 0",
                # 契约：1 薄暮移速×1.3；2 丰饶生命×1.25；5 复苏首领生命×1.3（ab_bmax 与阈值同基准）
                f"execute {default_cond} run scoreboard players set #run ab_bmax {bmax}",
                f"execute if score #run ab_contract matches 1 run scoreboard players set #run ab_bmax {bmax}",
                f"execute if score #run ab_contract matches 2 run scoreboard players set #run ab_bmax {bmax_c2}",
                f"execute if score #run ab_contract matches 5 run scoreboard players set #run ab_bmax {bmax_c5}",
                "scoreboard players set #run ab_bphase 0",
                "scoreboard players set #run ab_beat 0",
                "scoreboard players set #run ab_p3add 0",
                "execute in minecraft:overworld run kill @e[type=minecraft:marker,tag=ab_p3warn]",
                f"scoreboard players set #run ab_bossid {bid}",
                self._contract_summon_line(enemy_c1, boss_point, "if score #run ab_contract matches 1", boss=True),
                self._contract_summon_line(enemy_c2, boss_point, "if score #run ab_contract matches 2", boss=True),
                self._contract_summon_line(enemy_c5, boss_point, "if score #run ab_contract matches 5", boss=True),
                self._contract_summon_line(enemy, boss_point, default_cond, boss=True),
            ]
            pi = 0
            for add in boss.get("initial_adds", []):
                add_lines, pi = self.spawn_group_lines(add, pi, room="boss")
                lines += add_lines
            # C3 守夜灯（boss_absorb）/ 悬赏令残页（boss_heal）：首领战开始时发放
            for _, cond, val in self.relics_with("boss_absorb"):
                lines.append(f"execute {cond} run effect give @s minecraft:absorption 300 {int(val) // 4 - 1} true")
            for _, cond, val in self.relics_with("boss_heal"):
                lines.append(f"execute {cond} run effect give @s minecraft:instant_health 1 {int(val) // 4 - 1} true")
            lines += [
                f"function abyss:boss/bar/{bid}",
                "title @s times 5 40 10",
                "title @s title " + J([text(f"首领战 · {boss['name']}", "red", bold=True)]),
                "title @s subtitle " + J([text(boss["title"], "gold")]),
                tellraw("@s", text("☠ 首领现身：", "red", bold=True), text(boss["name"], "light_red", bold=True),
                        text("  " + boss["title"], "gray")),
                "playsound minecraft:entity.ender_dragon.growl master @s ~ ~ ~ 0.8 0.8",
            ]
            p.fn(f"boss/spawn/{bid}", *lines)
            boss_hp = float(boss["hp"])
            bmax = int(round(boss_hp))
            bmax_c2 = int(round(boss_hp * 1.25))
            bmax_c5 = int(round(boss_hp * 1.3))
            p.fn(
                f"boss/bar/{bid}",
                f"bossbar set abyss:boss name {J({'text': boss['name'], 'color': boss['bar_color']})}",
                f"bossbar set abyss:boss color {boss['bar_color']}",
                "bossbar set abyss:boss style notched_10",
                f"execute unless score #run ab_contract matches 2 unless score #run ab_contract matches 5 "
                f"run bossbar set abyss:boss max {bmax}",
                f"execute if score #run ab_contract matches 2 run bossbar set abyss:boss max {bmax_c2}",
                f"execute if score #run ab_contract matches 5 run bossbar set abyss:boss max {bmax_c5}",
                "bossbar set abyss:boss players @a[tag=ab_owner]",
                "bossbar set abyss:boss visible true",
            )
        # check / enrage
        checks = []
        for boss in self.bosses:
            checks.append(f"execute if score #run ab_bossid matches {boss['id']} run function abyss:boss/check_{boss['id']}")
        p.fn("boss/check", *checks)
        for boss in self.bosses:
            bid = boss["id"]
            # 阈值按本场实际上限 #run ab_bmax 计算（契约 2/5 放大 Boss 血量时阈值同步放大）
            p2_pct = int(round(float(boss["enrage"]["threshold"]) * 100))
            p3_pct = int(round(float(boss["p3"]["threshold"]) * 100))
            pct_lines = []
            for var, pct in (("#th1", p2_pct), ("#th2", p3_pct)):
                pct_lines += [
                    f"scoreboard players set {var} ab_tmp 0",
                    f"scoreboard players operation {var} ab_tmp = #run ab_bmax",
                    f"scoreboard players set #t1 ab_tmp {pct}",
                    f"scoreboard players operation {var} ab_tmp *= #t1 ab_tmp",
                    "scoreboard players set #t2 ab_tmp 100",
                    f"scoreboard players operation {var} ab_tmp /= #t2 ab_tmp",
                ]
            p.fn(
                f"boss/check_{bid}",
                "scoreboard players set #bhp ab_tmp 0",
                "execute in minecraft:overworld store result score #bhp ab_tmp run data get entity @e[tag=ab_boss,limit=1] Health 1",
                *pct_lines,
                "execute in minecraft:overworld if entity @e[tag=ab_boss] if score #run ab_bphase matches 0 "
                "if score #bhp ab_tmp <= #th1 ab_tmp run function abyss:boss/enrage/" + str(bid),
                "execute in minecraft:overworld if entity @e[tag=ab_boss] if score #run ab_bphase matches 1 "
                "if score #bhp ab_tmp <= #th2 ab_tmp run function abyss:boss/p3/" + str(bid),
            )
            enrage = boss["enrage"]
            en = ["scoreboard players set #run ab_bphase 1"]
            for eff in enrage.get("effects", []):
                en.append(f"execute in minecraft:overworld run effect give @e[tag=ab_boss,limit=1] minecraft:{eff['id']} infinite {int(eff.get('amp', 0))} true")
            pi = 0
            for add in enrage.get("adds", []):
                add_lines, pi = self.spawn_group_lines(add, pi, room="boss")
                en += add_lines
            en += [
                "title @s times 5 40 10",
                "title @s title " + J([text("首领狂暴", "red", bold=True)]),
                "title @s subtitle " + J([text(enrage["announce"], "gold")]),
                tellraw("@s", text("[首领狂暴] ", "red", bold=True), text(enrage["announce"], "gold")),
                "playsound minecraft:entity.wither.spawn master @s ~ ~ ~ 0.8 1.0",
            ]
            p.fn(f"boss/enrage/{bid}", *en)

        # C3 §8: Boss P3 (threshold 35%). boss/p3/{id} = entry; boss/p3/tick = periodic
        # mechanics driven by shared combat beat #run ab_beat (values 1..599, 0 on wrap at 600).
        def num(v) -> str:
            return f"{v:g}"

        def rel(d: int) -> str:
            return "~" if d == 0 else f"~{d}"

        def beat_slots(interval: int) -> list[int]:
            """Beat values at each interval within 1..599, plus 0 (wrap tick at 600)."""
            return list(range(interval, 600, interval)) + [0]

        def p3_add_fn(bid: int, p3: dict) -> None:
            cap = int(p3["add_cap"])
            lines = []
            for add in p3.get("adds", []):
                cnt = int(add.get("count", 1))
                limit = cap - cnt
                spawn_lines, _pi = self.spawn_group_lines(add, 0, room="boss")
                cond = f"if score #run ab_p3add matches ..{limit} run "
                for ln in spawn_lines:
                    lines.append(ln.replace("execute in minecraft:overworld run ",
                                            "execute in minecraft:overworld " + cond, 1))
                lines.append(f"execute if score #run ab_p3add matches ..{limit} run scoreboard players add #run ab_p3add {cnt}")
            if not lines:
                lines.append("# no periodic P3 adds configured")
            p.fn(f"boss/p3/{bid}/add", *lines)

        p3_sounds = {
            101: "minecraft:entity.ravager.roar",   # C3 §8.1 指定
            201: "minecraft:entity.blaze.ambient",   # §8.2 未指定，取烈焰系音效
            301: "minecraft:entity.wither.spawn",    # §8.3 未指定，取凋零系音效
        }
        # 场地落点贴地：Boss 水平相对坐标仍以 Boss 为原点，竖直落在地板站立层
        # （world.floor_y + 1 = 252），避免浮空 Boss（烈焰君王）把火柱带到半空打不到玩家。
        stand_y = int(self.world["floor_y"]) + 1
        tick_dispatch = []
        for boss in self.bosses:
            bid = boss["id"]
            p3 = boss["p3"]
            # entry: bphase=2, subtitle p3.title, [首领三阶段] tellraw, sound, one-shot initial adds
            entry = [
                "scoreboard players set #run ab_bphase 2",
                "title @s times 5 40 10",
                "title @s subtitle " + J([text(p3["title"], "gold")]),
                tellraw("@s", text("[首领三阶段] ", "red", bold=True), text(p3["announce"], "gold")),
                f"playsound {p3_sounds.get(bid, 'minecraft:entity.ravager.roar')} master @s ~ ~ ~ 0.8 0.9",
            ]
            pi = 0
            for add in p3.get("initial_adds", []):
                add_lines, pi = self.spawn_group_lines(add, pi, room="boss")
                entry += add_lines
                entry.append(f"scoreboard players add #run ab_p3add {int(add.get('count', 1))}")
            # C3-3 守夜灯（遗物 18）p3_buff：首领进入第三阶段时速度 I 8 秒 + 吸收 4（与 A 线 P3 各改各段）
            for relic in self.relics:
                pb = relic.get("effects", {}).get("p3_buff")
                if not pb:
                    continue
                cond = self.relic_cond(relic["id"])
                dur = max(1, int(pb.get("speed", 0)) // 20)
                if int(pb.get("speed", 0)) > 0:
                    entry.append(f"execute {cond} run effect give @s minecraft:speed {dur} 0 true")
                if int(pb.get("absorb", 0)) >= 4:
                    entry.append(f"execute {cond} run effect give @s minecraft:absorption {dur} {int(pb['absorb']) // 4 - 1} true")
            p.fn(f"boss/p3/{bid}", *entry)
            p3_add_fn(bid, p3)
            add_beats = beat_slots(int(p3.get("add_interval", 200)))
            tick = []
            if "rock" in p3:
                rock = p3["rock"]
                radius, damage = num(rock["radius"]), num(rock["damage"])
                tick.append("execute as @e[type=minecraft:marker,tag=ab_p3_rock] at @s run particle minecraft:smoke ~ ~0.2 ~ 0.9 0.1 0.9 0.01 3 normal")
                for b in beat_slots(int(rock["interval"])):
                    tick.append(f"execute if score #run ab_beat matches {b} run function abyss:boss/p3/{bid}/rock_warn")
                p.fn(
                    f"boss/p3/{bid}/rock_warn",
                    "kill @e[type=minecraft:marker,tag=ab_p3_rock]",
                    'execute at @a[tag=ab_owner,limit=1] run summon minecraft:marker ~ ~ ~ {Tags:["ab_p3warn","ab_p3_rock"]}',
                    "execute at @e[type=minecraft:marker,tag=ab_p3_rock,limit=1] run particle minecraft:smoke ~ ~0.2 ~ 1.0 0.1 1.0 0.01 20 normal",
                    "execute at @e[type=minecraft:marker,tag=ab_p3_rock,limit=1] run playsound minecraft:block.stone.break master @a ~ ~ ~ 0.7 0.7",
                    f"schedule function abyss:boss/p3/{bid}/rock_hit {int(rock['warn'])}t",
                )
                p.fn(
                    f"boss/p3/{bid}/rock_hit",
                    "execute at @e[type=minecraft:marker,tag=ab_p3_rock,limit=1] run particle minecraft:smoke ~ ~0.3 ~ 1.2 0.2 1.2 0.02 30 normal",
                    "execute at @e[type=minecraft:marker,tag=ab_p3_rock,limit=1] run playsound minecraft:block.stone.break master @a ~ ~ ~ 0.9 0.5",
                    f"execute at @e[type=minecraft:marker,tag=ab_p3_rock,limit=1] as @a[tag=ab_owner,distance=..{radius}] run damage @s {damage} minecraft:generic",
                    "kill @e[type=minecraft:marker,tag=ab_p3_rock]",
                )
            if "pillars" in p3:
                pil = p3["pillars"]
                off = int(pil["offset"])
                radius, damage = num(pil["radius"]), num(pil["damage"])
                tick.append("execute as @e[type=minecraft:marker,tag=ab_p3_pillar] at @s run particle minecraft:flame ~ ~0.2 ~ 1.6 0.1 1.6 0.01 3 normal")
                for b in beat_slots(int(pil["interval"])):
                    tick.append(f"execute if score #run ab_beat matches {b} run function abyss:boss/p3/{bid}/pillar_warn")
                    for eff in p3.get("effects", []):
                        dur, amp = int(eff.get("duration", 4)), int(eff.get("amp", 0))
                        tick.append(
                            f"execute if score #run ab_beat matches {b} in minecraft:overworld run "
                            f"effect give @e[tag=ab_boss,limit=1] minecraft:{eff['id']} {dur} {amp} true")
                warn_lines = ["kill @e[type=minecraft:marker,tag=ab_p3_pillar]"] + [
                    f'execute at @e[tag=ab_boss,limit=1] run summon minecraft:marker ~{dx} {stand_y} ~{dz} '
                    '{Tags:["ab_p3warn","ab_p3_pillar"]}'
                    for dx, dz in ((off, off), (off, -off), (-off, off), (-off, -off))
                ]
                warn_lines += [
                    "execute as @e[type=minecraft:marker,tag=ab_p3_pillar] at @s run particle minecraft:flame ~ ~0.2 ~ 1.6 0.1 1.6 0.01 20 normal",
                    "execute as @e[type=minecraft:marker,tag=ab_p3_pillar] at @s run playsound minecraft:block.fire.ambient master @a ~ ~ ~ 0.8 0.8",
                    f"schedule function abyss:boss/p3/{bid}/pillar_hit {int(pil['warn'])}t",
                ]
                p.fn(f"boss/p3/{bid}/pillar_warn", *warn_lines)
                p.fn(
                    f"boss/p3/{bid}/pillar_hit",
                    "execute as @e[type=minecraft:marker,tag=ab_p3_pillar] at @s run particle minecraft:flame ~ ~0.3 ~ 1.4 0.2 1.4 0.02 30 normal",
                    "execute as @e[type=minecraft:marker,tag=ab_p3_pillar] at @s run playsound minecraft:entity.generic.explode master @a ~ ~ ~ 0.8 1.1",
                    f"execute as @e[type=minecraft:marker,tag=ab_p3_pillar] at @s as @a[tag=ab_owner,distance=..{radius}] run damage @s {damage} minecraft:generic",
                    "kill @e[type=minecraft:marker,tag=ab_p3_pillar]",
                )
            if "steles" in p3:
                st = p3["steles"]
                off = int(st["offset"])
                radius, damage = num(st["radius"]), num(st["damage"])
                spacing = int(st["spacing"])
                tick.append("execute as @e[type=minecraft:marker,tag=ab_p3_stele] at @s run particle minecraft:large_smoke ~ ~0.2 ~ 1.5 0.1 1.5 0.01 3 normal")
                for b in beat_slots(int(st["interval"])):
                    tick.append(f"execute if score #run ab_beat matches {b} run function abyss:boss/p3/{bid}/stele_cast")
                cast = [f"schedule function abyss:boss/p3/{bid}/stele_warn_{k} {spacing * (k - 1)}t" for k in range(1, 5)]
                p.fn(f"boss/p3/{bid}/stele_cast", *cast)
                dirs = [(off, 0), (-off, 0), (0, off), (0, -off)]
                for k, (dx, dz) in enumerate(dirs, start=1):
                    p.fn(
                        f"boss/p3/{bid}/stele_warn_{k}",
                        f"kill @e[type=minecraft:marker,tag=ab_p3_stele{k}]",
                        f'execute at @e[tag=ab_boss,limit=1] run summon minecraft:marker {rel(dx)} {stand_y} {rel(dz)} '
                        f'{{Tags:["ab_p3warn","ab_p3_stele","ab_p3_stele{k}"]}}',
                        f"execute at @e[type=minecraft:marker,tag=ab_p3_stele{k},limit=1] run particle minecraft:large_smoke ~ ~0.2 ~ 1.5 0.1 1.5 0.01 25 normal",
                        f"execute at @e[type=minecraft:marker,tag=ab_p3_stele{k},limit=1] run playsound minecraft:block.stone.break master @a ~ ~ ~ 0.6 0.6",
                        f"schedule function abyss:boss/p3/{bid}/stele_hit_{k} {int(st['warn'])}t",
                    )
                    p.fn(
                        f"boss/p3/{bid}/stele_hit_{k}",
                        f"execute at @e[type=minecraft:marker,tag=ab_p3_stele{k},limit=1] run particle minecraft:large_smoke ~ ~0.3 ~ 1.4 0.2 1.4 0.02 30 normal",
                        f"execute at @e[type=minecraft:marker,tag=ab_p3_stele{k},limit=1] run playsound minecraft:block.anvil.land master @a ~ ~ ~ 0.8 0.7",
                        f"execute at @e[type=minecraft:marker,tag=ab_p3_stele{k},limit=1] as @a[tag=ab_owner,distance=..{radius}] run damage @s {damage} minecraft:generic",
                        f"kill @e[type=minecraft:marker,tag=ab_p3_stele{k}]",
                    )
            for b in add_beats:
                tick.append(f"execute if score #run ab_beat matches {b} run function abyss:boss/p3/{bid}/add")
            p.fn(f"boss/p3/tick_{bid}", *tick)
            tick_dispatch.append(f"execute if score #run ab_bossid matches {bid} run function abyss:boss/p3/tick_{bid}")
        p.fn("boss/p3/tick", *tick_dispatch)
        # admin reset
        p.fn(
            "admin/reset",
            "execute as @a[tag=ab_owner,limit=1] run function abyss:finish/abandon",
            "execute in minecraft:overworld run kill @e[tag=ab_enemy]",
            "execute in minecraft:overworld run kill @e[tag=ab_anchor]",
            "bossbar set abyss:boss players",
            "bossbar set abyss:boss visible false",
            "function abyss:run/reset_scores",
            tellraw("@a", text("[悬赏深渊] 管理员已重置进行中的悬赏。", "yellow")),
        )

    # ----- metadata / build entry

    # ----- M1-3 / M1-4: presentation (BGM loop, sidebar HUD, icons/sounds)

    def build_presentation(self) -> None:
        p = self.pack

        # BGM: act 1 loop; timer stored in #run ab_bgm (reset by run/reset_scores)
        p.fn("run/bgm_tick",
             "scoreboard players remove #run ab_bgm 1",
             "execute if score #run ab_bgm matches ..0 run function abyss:run/bgm_play")
        p.fn("run/bgm_play",
             f"scoreboard players set #run ab_bgm {BGM_ACT1_TICKS}",
             f"playsound {SND['bgm_act1']} music @s ~ ~ ~ 1.0 1.0 1.0")

        def holder(value: str) -> str:
            # 1.20.1 score-holder fake names: Brigadier cannot parse a quoted name that
            # contains a space ("Expected whitespace to end one argument"), and quotes are
            # stored literally ("生命20" shows the quotes on the sidebar). All HUD labels
            # below are space-free, so emit the bare name.
            if any(ch.isspace() or ch == '"' for ch in value):
                raise ValueError(f"HUD holder name must not contain spaces/quotes: {value!r}")
            return value

        relics = self.relics
        upd = [
            "scoreboard objectives setdisplay sidebar ab_hud",
            "scoreboard players reset * ab_hud",
            "scoreboard players set #hud ab_tmp 0",
        ]
        # C4：遗物槽按 20 固定计数（#run ab_relic1..20；当前数据 8 件时 9..20 恒 0）
        for rid in range(1, HUD_RELIC_SLOTS + 1):
            upd.append(f"execute if score #run ab_relic{rid} matches 1 run scoreboard players add #hud ab_tmp 1")
        # C4：秘卷张数 = Σ #run ab_lv{id}（按 cards 生成，C3-1 加到 44 张自动覆盖；不碰 #hud）
        upd.append("scoreboard players set #hud2 ab_tmp 0")
        for card in self.cards:
            upd.append(f"scoreboard players operation #hud2 ab_tmp += #run ab_lv{card['id']}")
        upd += [
            "function abyss:hud/stage",
            "function abyss:hud/hp",
            "function abyss:hud/gold",
            "function abyss:hud/marks",
            "function abyss:hud/runmarks",
            "function abyss:hud/deck",
            "function abyss:hud/relics",
            "function abyss:hud/stele",
            "function abyss:hud/contract",
            "function abyss:hud/daily",
            "function abyss:hud/codex",
            "function abyss:hud/kills",
            "function abyss:hud/verb",
            "function abyss:hud/confirm",
        ]
        p.fn("hud/sidebar_update", *upd)

        stage_lines = []
        for a in range(1, self.max_acts + 1):
            for s in range(1, self.stages + 1):
                stage_lines.append(
                    f"execute if score #run ab_act matches {a} if score #run ab_stage matches {s} run "
                    f"scoreboard players set {holder(f'§7第§f{a}§7幕·§f{s}§7阶段')} ab_hud 15")
        p.fn("hud/stage", *stage_lines)

        hp_lines = [f"execute if score @s ab_vita matches {v} run scoreboard players set {holder(f'§c生命§f{v}')} ab_hud 14"
                    for v in range(0, 80)]
        hp_lines.append(f"execute if score @s ab_vita matches 80.. run scoreboard players set {holder('§c生命§f80+')} ab_hud 14")
        p.fn("hud/hp", *hp_lines)

        gold_lines = [f"execute if score @s ab_gold matches {v} run scoreboard players set {holder(f'§6金币§f{v}')} ab_hud 13"
                      for v in range(0, 200)]
        gold_lines.append(f"execute if score @s ab_gold matches 200.. run scoreboard players set {holder('§6金币§f200+')} ab_hud 13")
        p.fn("hud/gold", *gold_lines)

        mark_lines = [f"execute if score @s ab_marks matches {v} run scoreboard players set {holder(f'§d印记§f{v}')} ab_hud 12"
                      for v in range(0, 100)]
        mark_lines.append(f"execute if score @s ab_marks matches 100.. run scoreboard players set {holder('§d印记§f100+')} ab_hud 12")
        p.fn("hud/marks", *mark_lines)

        # C4 第 5 行：本局印记（不出现「印记」二字，避免 bot 的 印记 正则二次匹配）
        runmark_lines = [f"execute if score #run ab_run_marks matches {v} run scoreboard players set {holder(f'§d本局§f+{v}')} ab_hud 11"
                         for v in range(0, 100)]
        runmark_lines.append(f"execute if score #run ab_run_marks matches 100.. run scoreboard players set {holder('§d本局§f+100+')} ab_hud 11")
        p.fn("hud/runmarks", *runmark_lines)

        # C4 第 6 行：秘卷张数（#hud2 ab_tmp 由 sidebar_update 按 cards 累加）
        deck_lines = [f"execute if score #hud2 ab_tmp matches {v} run scoreboard players set {holder(f'§e秘卷§f{v}')} ab_hud 10"
                      for v in range(0, 25)]
        deck_lines.append(f"execute if score #hud2 ab_tmp matches 25.. run scoreboard players set {holder('§e秘卷§f25+')} ab_hud 10")
        p.fn("hud/deck", *deck_lines)

        relic_lines = [f"execute if score #hud ab_tmp matches {c} run scoreboard players set {holder(f'§9遗物§f{c}/{HUD_RELIC_SLOTS}')} ab_hud 9"
                       for c in range(0, HUD_RELIC_SLOTS + 1)]
        p.fn("hud/relics", *relic_lines)

        # C4 第 8 行：碑词（已读碑数 @s ab_stele_read，0..12）
        stele_lines = [f"execute if score @s ab_stele_read matches {c} run scoreboard players set {holder(f'§5碑词§f{c}§7/12')} ab_hud 8"
                       for c in range(0, 12)]
        stele_lines.append(f"execute if score @s ab_stele_read matches 12.. run scoreboard players set {holder('§5碑词§f12§7/12')} ab_hud 8")
        p.fn("hud/stele", *stele_lines)

        # C4 第 9 行：契约（#run ab_contract 0→无，1..10→C3 2 字名；缺失回退 契约{c}）
        contract_names = hud_contract_names(self.game)
        contract_lines = [f"execute if score #run ab_contract matches 0 run scoreboard players set {holder('§6契约§f无')} ab_hud 7"]
        for cid in range(1, 11):
            contract_lines.append(
                f"execute if score #run ab_contract matches {cid} run "
                f"scoreboard players set {holder(f'§6契约§f{contract_names[cid]}')} ab_hud 7")
        p.fn("hud/contract", *contract_lines)

        # C4 第 10 行：每日（未开启 / 4 利 × 4 弊 = 16 组合 2 字名）
        boon_names, burden_names = hud_daily_names(self.game)
        daily_lines = [f"execute unless score #run ab_daily_on matches 1 run scoreboard players set {holder('§b每日§f未开启')} ab_hud 6"]
        for p_id in range(1, 5):
            for n_id in range(1, 5):
                daily_lines.append(
                    f"execute if score #run ab_daily_on matches 1 if score #run ab_daily_p matches {p_id} "
                    f"if score #run ab_daily_n matches {n_id} run "
                    f"scoreboard players set {holder(f'§b每日§f{boon_names[p_id]}·{burden_names[n_id]}')} ab_hud 6")
        p.fn("hud/daily", *daily_lines)

        # C4 第 11 行：图鉴（@s ab_codex_count，0..60；满值封顶 60/60）
        codex_lines = [f"execute if score @s ab_codex_count matches {c} run scoreboard players set {holder(f'§8图鉴§f{c}/60')} ab_hud 5"
                       for c in range(0, 60)]
        codex_lines.append(f"execute if score @s ab_codex_count matches 60.. run scoreboard players set {holder('§8图鉴§f60/60')} ab_hud 5")
        p.fn("hud/codex", *codex_lines)

        kill_lines = [f"execute if score #run ab_kills matches {v} run scoreboard players set {holder(f'§a连杀§f{v}')} ab_hud 4"
                      for v in range(0, 100)]
        kill_lines.append(f"execute if score #run ab_kills matches 100.. run scoreboard players set {holder('§a连杀§f100+')} ab_hud 4")
        p.fn("hud/kills", *kill_lines)

    # ----- C4 W3: 每日深渊

    def build_daily(self) -> None:
        p = self.pack
        game = self.game
        daily = daily_block(game)
        fallback = int(daily["fallback_day"])
        hcfg = daily["hash"]
        boons = sorted(daily["boons"], key=lambda r: r["id"])
        burdens = sorted(daily["burdens"], key=lambda r: r["id"])
        contracts = daily_contract_view(game)
        n_contracts, n_boons, n_burdens = 10, len(boons), len(burdens)
        score = daily["score"]
        first_win = daily["first_win"]

        # daily/ensure：回退日（未注入 #daily ab_day 时）+ 跨日懒重置（@s ab_daily_day != 今日）
        p.fn(
            "daily/ensure",
            "# C4 W3 日期回退与懒重置：@s ab_daily_day 与 #daily ab_day 不同 → ab_daily_today=0、ab_daily_day=今天",
            f"execute unless score #daily ab_day matches 20000101.. run scoreboard players set #daily ab_day {fallback}",
            "execute unless score @s ab_daily_day = #daily ab_day run scoreboard players set @s ab_daily_today 0",
            "execute unless score @s ab_daily_day = #daily ab_day run scoreboard players operation @s ab_daily_day = #daily ab_day",
        )

        # 共享哈希生成代码（daily/apply 与 daily/show 各自内联同一段：ensure + 哈希 → #d1/#d2/#d3）
        hash_lines = [
            "scoreboard players operation #t1 ab_tmp = #daily ab_day",
            f"scoreboard players set #t2 ab_tmp {int(hcfg['day_mod'])}",
            "scoreboard players operation #t1 ab_tmp %= #t2 ab_tmp",
            "scoreboard players operation #t2 ab_tmp = #t1 ab_tmp",
            "scoreboard players operation #t2 ab_tmp *= #t1 ab_tmp",
            f"scoreboard players set #t3 ab_tmp {int(hcfg['contract_div'])}",
            "scoreboard players operation #d1 ab_tmp = #t2 ab_tmp",
            "scoreboard players operation #d1 ab_tmp /= #t3 ab_tmp",
            "scoreboard players operation #d1 ab_tmp += #t1 ab_tmp",
            f"scoreboard players set #t3 ab_tmp {n_contracts}",
            "scoreboard players operation #d1 ab_tmp %= #t3 ab_tmp",
            "scoreboard players add #d1 ab_tmp 1",
            f"scoreboard players set #t3 ab_tmp {int(hcfg['boon_div'])}",
            "scoreboard players operation #d2 ab_tmp = #t2 ab_tmp",
            "scoreboard players operation #d2 ab_tmp /= #t3 ab_tmp",
            f"scoreboard players set #t3 ab_tmp {n_boons}",
            "scoreboard players operation #d2 ab_tmp %= #t3 ab_tmp",
            "scoreboard players add #d2 ab_tmp 1",
            f"scoreboard players set #t3 ab_tmp {int(hcfg['burden_div'])}",
            "scoreboard players operation #d3 ab_tmp = #t2 ab_tmp",
            "scoreboard players operation #d3 ab_tmp /= #t3 ab_tmp",
            f"scoreboard players set #t3 ab_tmp {n_burdens}",
            "scoreboard players operation #d3 ab_tmp %= #t3 ab_tmp",
            "scoreboard players add #d3 ab_tmp 1",
        ]

        # daily/apply：仅当 #daily ab_daily_pending==1 生效；不自行调 contract/apply（由 run/start 在之后调一次）
        pending = "execute if score #daily ab_daily_pending matches 1"
        apply = [
            "# C4 W3 每日开局（run/start；仅 pending==1 生效）：ensure + 哈希（输出 #d1/#d2/#d3）→ 写 #run ab_daily_*",
            "function abyss:daily/ensure",
            *hash_lines,
            f"{pending} run scoreboard players set #run ab_daily_on 1",
            f"{pending} run scoreboard players set #run ab_daily_win 0",
            f"{pending} run scoreboard players operation #run ab_contract = #d1 ab_tmp",
            f"{pending} run scoreboard players operation #run ab_daily_c = #d1 ab_tmp",
            f"{pending} run scoreboard players operation #run ab_daily_p = #d2 ab_tmp",
            f"{pending} run scoreboard players operation #run ab_daily_n = #d3 ab_tmp",
            f"{pending} run " + tellraw(
                "@s",
                text("[每日] ", "aqua", bold=True), text("今日签 · 契约 ", "gray"), sc("#d1", "ab_tmp"),
                text(" · 利 ", "gray"), sc("#d2", "ab_tmp"), text(" · 弊 ", "gray"), sc("#d3", "ab_tmp"),
                text("  "), click("[查看今日签]", "aqua", "/trigger ab_daily set 1", "查看今日契约、利与弊"),
            ),
            f"{pending} run function abyss:daily/on_stage",
            f"{pending} run scoreboard players set #daily ab_daily_pending 0",
            "# 不调用 contract/apply：由 run/start 在 daily/apply 之后统一调用一次（C3-2；PR-0 冻结）",
        ]
        p.fn("daily/apply", *apply)

        # daily/on_stage：阶段开始词缀（开局 + next_stage + next_act + route/complete）
        on_stage = ["# C4 W3 阶段开始词缀（仅每日局）：轻盈/迟滞速度效果 + 先手随机秘卷"]
        for boon in boons:
            if boon["kind"] == "stage_effect":
                on_stage.append(
                    f"execute if score #run ab_daily_on matches 1 if score #run ab_daily_p matches {boon['id']} "
                    f"run effect give @s minecraft:{boon['effect']} {int(boon['seconds'])} {int(boon['amp'])} true")
            elif boon["kind"] == "stage_card":
                for _ in range(int(boon["count"])):
                    on_stage.append(
                        f"execute if score #run ab_daily_on matches 1 if score #run ab_daily_p matches {boon['id']} "
                        f"run function abyss:reward/card_random")
        for burden in burdens:
            if burden["kind"] == "stage_effect":
                on_stage.append(
                    f"execute if score #run ab_daily_on matches 1 if score #run ab_daily_n matches {burden['id']} "
                    f"run effect give @s minecraft:{burden['effect']} {int(burden['seconds'])} {int(burden['amp'])} true")
        p.fn("daily/on_stage", *on_stage)

        # daily/show：日晷页（≤11 行；首行 revoke 进度以便重复右键）
        m5, m8 = int(first_win["marks"]), int(first_win["marks_n7"])
        show = [
            "# C4 W3 日晷页（≤11 行）：右键进度 abyss:daily_open 的奖励函数；首行 revoke 以便重复触发",
            "advancement revoke @s only abyss:daily_open",
            "# 与 daily/apply 共用同一段生成代码：ensure + 日期哈希（#d1/#d2/#d3）",
            "function abyss:daily/ensure",
            *hash_lines,
            tellraw("@s", text("◆ ", "aqua"), text("日晷 · 每日深渊 ", "aqua", bold=True),
                    text("日期 ", "gray"), sc("#daily", "ab_day")),
        ]
        for cid in range(1, 11):
            cname, crule = contracts[cid]
            show.append(f"execute if score #d1 ab_tmp matches {cid} run " + tellraw(
                "@s", text("契约 ", "gold"), text(cname, "white", bold=True),
                text(f"（契约 {cid}） ", "dark_gray"), text(crule, "gray")))
        for boon in boons:
            show.append(f"execute if score #d2 ab_tmp matches {boon['id']} run " + tellraw(
                "@s", text("利 ", "green"), text(boon["name"], "green", bold=True),
                text(" · ", "dark_gray"), text(boon["rule"], "gray")))
        for burden in burdens:
            show.append(f"execute if score #d3 ab_tmp matches {burden['id']} run " + tellraw(
                "@s", text("弊 ", "red"), text(burden["name"], "red", bold=True),
                text(" · ", "dark_gray"), text(burden["rule"], "gray")))
        show.append(tellraw(
            "@s", text("今日最佳 ", "gray"), sc("@s", "ab_daily_today"),
            text(" · 历史最佳 ", "gray"), sc("@s", "ab_daily_best"),
            text("（", "dark_gray"), sc("@s", "ab_daily_bestd"), text("）", "dark_gray")))
        for tag_cond, amount in (
            ("unless entity @s[tag=ab_unlock_7] ", m5),
            ("if entity @s[tag=ab_unlock_7] ", m8),
        ):
            show.append(f"execute {tag_cond}if score @s ab_daily_clear = #daily ab_day run " + tellraw(
                "@s", text("首胜 ", "gray"), text("已领", "green"), text(f"（+{amount} 印记）", "gray")))
            show.append(f"execute {tag_cond}unless score @s ab_daily_clear = #daily ab_day run " + tellraw(
                "@s", text("首胜 ", "gray"), text("未领", "yellow"), text(f"（+{amount} 印记）", "gray")))
        show.append(tellraw(
            "@s", text("规则：每日一签，契约、利与弊当天固定；可挑战多局，首胜额外得印记，败局与弃局也记录得分。", "gray")))
        show.append(tellraw(
            "@s", click("[开始每日]", "green", "/trigger ab_daily set 2", "开始今日的每日深渊")))
        p.fn("daily/show", *show)

        # daily/start：四门（owner / phase 0 / 无他人 owner / overworld）→ pending=1 → run/start
        p.fn(
            "daily/start",
            "# C4 W3 每日开局门（与 lobby/start_request 同款四门）：通过后置 pending=1 再调 run/start（由 daily/apply 消费）",
            "execute if entity @s[tag=ab_owner] run " + tellraw(
                "@s", text("你已在悬赏深渊中。完成或放弃当前悬赏后才能再次开始。", "yellow")),
            "execute if entity @s[tag=!ab_owner] if score #run ab_phase matches 1.. run " + tellraw(
                "@s", text("已有玩家正在挑战深渊，同一时间只允许一人。", "yellow")),
            "execute if entity @s[tag=!ab_owner] if score #run ab_phase matches 0 if entity @a[tag=ab_owner] run "
            + tellraw("@s", text("已有玩家正在挑战深渊，同一时间只允许一人。", "yellow")),
            "execute if entity @s[tag=!ab_owner] if score #run ab_phase matches 0 unless entity @a[tag=ab_owner] "
            "unless dimension minecraft:overworld run " + tellraw(
                "@s", text("请先回到主世界，再开始每日深渊。", "red")),
            "execute if entity @s[tag=!ab_owner] if score #run ab_phase matches 0 unless entity @a[tag=ab_owner] "
            "if dimension minecraft:overworld run scoreboard players set #daily ab_daily_pending 1",
            "execute if entity @s[tag=!ab_owner] if score #run ab_phase matches 0 unless entity @a[tag=ab_owner] "
            "if dimension minecraft:overworld run function abyss:run/start",
        )

        # daily/record：finish/bank（卡 10 惩罚与 #m/#g/#k 复制之后、@s ab_marks += run_marks 之前）
        g = "execute if score #run ab_daily_on matches 1"
        record = [
            "# C4 W3 每日记分（finish/bank）：不改 #m/#g/#k；#daily ab_tmp=本局得分、#t3 ab_tmp=首胜印记数(0=未发)",
            "function abyss:daily/ensure",
            f"{g} run scoreboard players set #t3 ab_tmp 0",
            f"{g} run scoreboard players set #daily ab_tmp 0",
            f"{g} run scoreboard players set #t1 ab_tmp {int(score['act'])}",
            f"{g} run scoreboard players operation #t1 ab_tmp *= #run ab_act",
            f"{g} run scoreboard players operation #daily ab_tmp += #t1 ab_tmp",
            f"{g} run scoreboard players set #t1 ab_tmp {int(score['stage'])}",
            f"{g} run scoreboard players operation #t1 ab_tmp *= #run ab_stage",
            f"{g} run scoreboard players operation #daily ab_tmp += #t1 ab_tmp",
            f"{g} run scoreboard players set #t1 ab_tmp {int(score['kill'])}",
            f"{g} run scoreboard players operation #t1 ab_tmp *= #run ab_kills",
            f"{g} run scoreboard players operation #daily ab_tmp += #t1 ab_tmp",
            f"{g} run scoreboard players operation #t1 ab_tmp = #run ab_gold_total",
            f"{g} run scoreboard players set #t2 ab_tmp {int(score['gold_div'])}",
            f"{g} run scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp",
            f"{g} run scoreboard players operation #daily ab_tmp += #t1 ab_tmp",
            f"{g} run scoreboard players set #t1 ab_tmp {int(score['mark'])}",
            f"{g} run scoreboard players operation #t1 ab_tmp *= #run ab_run_marks",
            f"{g} run scoreboard players operation #daily ab_tmp += #t1 ab_tmp",
            f"{g} run scoreboard players set #t1 ab_tmp {int(score['win'])}",
            f"{g} run scoreboard players operation #t1 ab_tmp *= #run ab_daily_win",
            f"{g} run scoreboard players operation #daily ab_tmp += #t1 ab_tmp",
            "# 今日/历史最佳：严格 >（同分不覆盖）；bestd 记录达成历史最佳的日期",
            f"{g} if score #daily ab_tmp > @s ab_daily_today run scoreboard players operation @s ab_daily_today = #daily ab_tmp",
            f"{g} if score #daily ab_tmp > @s ab_daily_best run scoreboard players operation @s ab_daily_bestd = #daily ab_day",
            f"{g} if score #daily ab_tmp > @s ab_daily_best run scoreboard players operation @s ab_daily_best = #daily ab_tmp",
            "# 首胜：胜局且 ab_daily_clear != 今日 → +5（tag ab_unlock_7 时 +8）直接进 @s ab_marks，并写 ab_daily_clear",
            f"{g} if score #run ab_daily_win matches 1 unless score @s ab_daily_clear = #daily ab_day "
            f"run scoreboard players set #t3 ab_tmp {m5}",
            f"{g} if score #t3 ab_tmp matches 1.. if entity @s[tag=ab_unlock_7] run scoreboard players set #t3 ab_tmp {m8}",
            f"{g} if score #t3 ab_tmp matches 1.. run scoreboard players operation @s ab_marks += #t3 ab_tmp",
            f"{g} if score #t3 ab_tmp matches 1.. run scoreboard players operation @s ab_daily_clear = #daily ab_day",
        ]
        p.fn("daily/record", *record)

        # daily/summary：finish/summary 末尾由 run/start 已守护的 if #run ab_daily_on==1 调用
        p.fn(
            "daily/summary",
            "# C4 W3 每日结算行（finish/summary 末尾 if #run ab_daily_on==1 调用）：读 #daily ab_tmp / @s ab_daily_today|best",
            tellraw("@s", text("每日得分 ", "aqua", bold=True), sc("#daily", "ab_tmp"),
                    text(" · 今日最佳 ", "gray"), sc("@s", "ab_daily_today"),
                    text(" · 历史最佳 ", "gray"), sc("@s", "ab_daily_best")),
            "execute if score #t3 ab_tmp matches 1.. run " + tellraw(
                "@s", text("每日首胜 ", "gold"), text("印记 +", "light_purple"), sc("#t3", "ab_tmp")),
        )

        # daily/gold_mod：金穗 ×13/10 → 枯水 ×7/10（先利后弊，入账前；仅每日局）
        gm = ["# C4 W3 每日金币倍率（金穗/枯水）：作用于 #gold ab_tmp 入账前；先利后弊（同日 13/10 → 7/10）"]
        for kind, rows, key in (("p", boons, "ab_daily_p"), ("n", burdens, "ab_daily_n")):
            for row in rows:
                if row["kind"] != "gold_mul":
                    continue
                cond = f"execute if score #run ab_daily_on matches 1 if score #run {key} matches {row['id']}"
                gm += [
                    f"{cond} run scoreboard players set #t1 ab_tmp {int(row['num'])}",
                    f"{cond} run scoreboard players operation #gold ab_tmp *= #t1 ab_tmp",
                    f"{cond} run scoreboard players set #t1 ab_tmp {int(row['den'])}",
                    f"{cond} run scoreboard players operation #gold ab_tmp /= #t1 ab_tmp",
                ]
        p.fn("daily/gold_mod", *gm)

        # admin：e2e 固定日注入（冻结 §8）与 pending 测试入口
        p.fn("admin/set_day", f"scoreboard players set #daily ab_day {DAILY_E2E_DAY}")
        p.fn("admin/set_day_alt", f"scoreboard players set #daily ab_day {DAILY_E2E_ALT_DAY}")
        p.fn("admin/daily_pending", "scoreboard players set #daily ab_daily_pending 1")

        # 右键日晷 interaction 的进度：rewards → daily/show（可重复；daily/show 首行 revoke）
        p.data_file("advancements/daily_open.json", {
            "criteria": {
                "c": {
                    "trigger": "minecraft:player_interacted_with_entity",
                    "conditions": {
                        "entity": {
                            "type": "minecraft:interaction",
                            "nbt": '{Tags:["ab_daily_int"]}',
                        },
                    },
                },
            },
            "rewards": {"function": f"{NS}:daily/show"},
        })

    def build_stele(self) -> None:
        """B2 营地碑林：生成 abyss:stele/* 函数与读碑进度；world/setup 追加行由 build_world 取。"""
        self.stele_pool = stele_ingame.build(self.pack, self.game)

    def build_echo(self) -> None:
        """B3 世界三回响：abyss:echo/*（措辞回响 / 存在转向 / 路径记痕）。"""
        self.echo_ctx = echo_ingame.build(self.pack, self.game)

    def build_verb(self) -> None:
        """B4 动词层：abyss:verb/* 与 abyss:hud/verb（九间房 × 五块触石）。"""
        self.verb_ctx = verb_ingame.build(self.pack, self.game)

    def build_confirm(self) -> None:
        """B5 确认协议：abyss:confirm/* 与 abyss:hud/confirm（词登记 / 等→翻面判定 / 侧栏）。"""
        self.confirm_ctx = confirm_ingame.build(self.pack, self.game)

    def build_flip(self) -> None:
        """B6 里侧翻面：abyss:flip/{r} 与 abyss:flip/text/{r}/{w}（九房翻面效果 + 词版浮字）。"""
        self.flip_ctx = flip_ingame.build(self.pack, self.game)

    def build_presence(self) -> None:
        """B9 存在型精英：abyss:presence/*（每幕精英房中央的存在 / 姿态节律 / 安抚奖励）。"""
        self.presence_ctx = presence_ingame.build(self.pack, self.game)

    def build_word_altar(self) -> None:
        """B10 投词祭坛：abyss:word_altar/*（读碑掉词 / 祭坛投词 / 桥·水·路一寸）。"""
        self.word_altar_ctx = word_altar_ingame.build(self.pack, self.game)

    def build_class_select(self) -> None:
        """C3-3 营地选职：右键石台 advancement → class/select_{blade,ranger} 写 @s ab_class。"""
        p = self.pack
        p.fn(
            "class/select_blade",
            "# C3-3 选职石台·剑士：写 @s ab_class=1（持久，非 trigger；开局复制到 #run ab_class）",
            "advancement revoke @s only abyss:class_select_blade",
            "scoreboard players set @s ab_class 1",
            tellraw("@s", text("[职业] ", "gold", bold=True), text("已选择剑士，开局时生效。", "green")),
            "playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.7 1.2",
        )
        p.fn(
            "class/select_ranger",
            "# C3-3 选职石台·游侠：未解锁（缺 tag=ab_unlock_3）拒绝并提示；已解锁写 @s ab_class=2",
            "advancement revoke @s only abyss:class_select_ranger",
            "execute unless entity @s[tag=ab_unlock_3] run " + tellraw(
                "@s", text("[职业] ", "gold", bold=True),
                text("需觉醒·第二枚箭袋（30 印记）才能选择游侠。", "yellow")),
            "execute unless entity @s[tag=ab_unlock_3] run playsound minecraft:entity.villager.no master @s ~ ~ ~ 0.7 1.0",
            "execute if entity @s[tag=ab_unlock_3] run scoreboard players set @s ab_class 2",
            "execute if entity @s[tag=ab_unlock_3] run " + tellraw(
                "@s", text("[职业] ", "gold", bold=True), text("已选择游侠，开局时生效。", "green")),
            "execute if entity @s[tag=ab_unlock_3] run playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.7 1.2",
        )
        for cfg in C3_CLASS_SELECT.values():
            p.data_file(
                f"advancements/{cfg['advancement']}.json",
                class_select_advancement(cfg["tag"], f"abyss:{cfg['function']}"),
            )
    # ----- C4 W1: codex (图鉴 60 条 / 9 页 / 首见钩子)

    def codex_entry_by_key(self, cat: str, key: str) -> dict | None:
        for entry in self.game["codex"]["entries"]:
            if entry["cat"] == cat and entry["key"] == key:
                return entry
        return None

    def _codex_guard_call(self, entry: dict) -> str:
        return (f"execute unless entity @s[tag={codex_entry_tag(entry)}] "
                f"run function abyss:{codex_entry_fn(entry)}")

    def _codex_entry_lines(self, entry: dict) -> list[str]:
        tag = codex_entry_tag(entry)
        name = codex_entry_name(entry, self.game)
        base = codex_entry_base(entry)
        cat_obj = CODEX_CAT_OBJECTIVES[entry["cat"]]
        return [
            f"# 图鉴 {entry['cat']}/{entry['key']}：{name}（首见 +{base} 印记；N5 古碑拓片再 +1）",
            f"tag @s add {tag}",
            "scoreboard players add @s ab_codex_count 1",
            f"scoreboard players add @s {cat_obj} 1",
            f"scoreboard players add @s ab_marks {base}",
            "# N5 古碑拓片（tag 镜像）：首见印记 +1",
            "execute if entity @s[tag=ab_unlock_5] run scoreboard players add @s ab_marks 1",
            tellraw("@s",
                    text("[图鉴新条目] ", "light_purple", bold=True),
                    text(name, "white", bold=True),
                    text("  首见 +", "gray"), text(str(base), "white"), text(" 印记", "gray")),
        ]

    def _codex_room_lines(self, room: str, enemy_keys: list[str], zone_key: str | None = None) -> list[str]:
        lines = [f"# 图鉴房间 {room}：清场批量解锁（与刷怪表同源；调用方守卫，条目函数无内层守卫）"]
        for key in enemy_keys:
            entry = self.codex_entry_by_key("enemy", key) or self.codex_entry_by_key("boss", key)
            if entry is not None:
                lines.append(self._codex_guard_call(entry))
        if zone_key is not None:
            entry = self.codex_entry_by_key("zone", zone_key)
            if entry is not None:
                lines.append(self._codex_guard_call(entry))
        return lines

    def _codex_header_line(self) -> str:
        return tellraw(
            "@s",
            text("图鉴 ", "light_purple", bold=True),
            sc("@s", "ab_codex_count"), text("/60 ", "white"),
            text("· 敌 ", "gray"), sc("@s", "ab_codex_e"), text("/21 ", "white"),
            text("· 区 ", "gray"), sc("@s", "ab_codex_z"), text("/9 ", "white"),
            text("· 首领 ", "gray"), sc("@s", "ab_codex_b"), text("/3 ", "white"),
            text("· 遗物 ", "gray"), sc("@s", "ab_codex_r"), text("/20 ", "white"),
            text("· 事件 ", "gray"), sc("@s", "ab_codex_v"), text("/7", "white"),
        )

    def _codex_page_entry_lines(self, entry: dict) -> list[str]:
        tag = codex_entry_tag(entry)
        name = codex_entry_name(entry, self.game)
        glyph_color = CODEX_CAT_COLORS[entry["cat"]]
        unlocked = tellraw(
            "@s",
            text(entry["glyph"], glyph_color, bold=True), text(" "),
            text(name, "white"), text(" — ", "gray"),
            text(entry["desc"], "white"),
            text(f" [{entry['source']}]", "dark_gray"),
        )
        locked = tellraw(
            "@s",
            text(entry["glyph"], glyph_color, bold=True), text(" "),
            text("？？？", "dark_gray"),
            text(f" · {entry['source']} · {CODEX_CAT_HINTS[entry['cat']]}", "gray"),
        )
        return [
            f"execute if entity @s[tag={tag}] run {unlocked}",
            f"execute unless entity @s[tag={tag}] run {locked}",
        ]

    def _codex_footer_line(self, page: int, total: int) -> str:
        prev_page = total if page == 1 else page - 1
        next_page = 1 if page == total else page + 1
        return tellraw(
            "@s",
            click("[上一页]", "aqua", f"/trigger ab_codex set {prev_page}", f"翻到第 {prev_page} 页"),
            text("  "),
            text(f"{page}/{total}", "gray"),
            text("  "),
            click("[下一页]", "aqua", f"/trigger ab_codex set {next_page}", f"翻到第 {next_page} 页"),
            text("  "),
            click("[关闭]", "gray", "/trigger ab_codex set 0", "关闭图鉴"),
        )

    def _codex_boss_fallback_lines(self) -> list[str]:
        lines = ["# C4 W1 首领图鉴兜底（正常由 codex/room/a{act}s3 解锁；调用方守卫防重复）"]
        for entry in self.game["codex"]["entries"]:
            if entry["cat"] == "boss":
                lines.append(self._codex_guard_call(entry))
        return lines

    def _codex_relic_hook_lines(self, relic: dict) -> list[str]:
        for entry in self.game["codex"]["entries"]:
            if entry["cat"] == "relic" and entry["key"] == relic["key"]:
                return [self._codex_guard_call(entry)]
        raise ConfigError(f"codex missing relic entry: {relic['key']}")

    def _codex_event_hook_lines(self, event_key: str) -> list[str]:
        for entry in self.game["codex"]["entries"]:
            if entry["cat"] == "event" and entry["key"] == event_key:
                return [self._codex_guard_call(entry)]
        return []

    def codex_world_setup_lines(self) -> list[str]:
        px, py, pz = CODEX_INTERACTION_POS
        w, h = CODEX_INTERACTION_SIZE
        return [
            "# C4 W1 图鉴书架：旧 camp 南墙 (1862,252,2103) interaction 命中箱（右键打开图鉴，进度 abyss:codex_open）",
            f"execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag={CODEX_INTERACTION_TAG}]",
            f"execute in minecraft:overworld run summon minecraft:interaction {crowd(px)} {crowd(py)} {crowd(pz)} "
            f'{{Tags:["{CODEX_INTERACTION_TAG}"],width:{crowd(w)}f,height:{crowd(h)}f,response:1b}}',
        ]

    def build_codex(self) -> None:
        p = self.pack
        entries = self.game["codex"]["entries"]
        # 60 个条目函数（不做内层守卫，由调用方 unless entity @s[tag=...] 守卫）
        for entry in entries:
            p.fn(codex_entry_fn(entry), *self._codex_entry_lines(entry))
        # 12 个房间函数：9 主阶段（含区条目与 a{act}s3 首领条目）+ 岔路战斗/精英 + 裂缝
        for act in range(1, self.max_acts + 1):
            for stage in range(1, self.stages + 1):
                room = f"a{act}s{stage}"
                enemy_keys = codex_stage_enemy_keys(self.game, act, str(stage))
                p.fn(f"codex/room/{room}",
                     *self._codex_room_lines(room, enemy_keys, zone_key=f"zone_{room}"))
        rosters = codex_room_rosters(self.game)
        p.fn("codex/room/route_fight", *self._codex_room_lines("route_fight", rosters["route_fight"]))
        p.fn("codex/room/route_elite", *self._codex_room_lines("route_elite", rosters["route_elite"]))
        p.fn("codex/room/rift", *self._codex_room_lines("rift", rosters["rift"]))
        # 9 页聊天文本页（页头计数 + ≤8 条目×1 行 + 页脚按钮）
        pages = codex_pages(self.game)
        for idx, page in enumerate(pages, start=1):
            lines = [f"# 图鉴第 {idx}/{len(pages)} 页（≤8 条 × 1 行 + 页头 + 页脚 = ≤10 行）",
                     self._codex_header_line()]
            for entry in page:
                lines.extend(self._codex_page_entry_lines(entry))
            lines.append(self._codex_footer_line(idx, len(pages)))
            p.fn(f"codex/page/{idx}", *lines)
        # 入口展示函数 + 可重复右键进度
        p.fn("codex/show",
             f"advancement revoke @s only {CODEX_ADVANCEMENT}",
             "function abyss:codex/page/1")
        p.data_file("advancements/codex_open.json", {
            "criteria": {"c": {
                "trigger": "minecraft:player_interacted_with_entity",
                "conditions": {"entity": {
                    "type": "minecraft:interaction",
                    "nbt": f'{{Tags:["{CODEX_INTERACTION_TAG}"]}}',
                }},
            }},
            "rewards": {"function": f"{NS}:codex/show"},
        })
        # 已读碑旁挂 +1（每条碑首次读取：@s ab_sread_{slot} 标识 + ab_stele_read +1；不改碑基）
        for pos in sorted(self.game["stele"]["ring"], key=lambda p_: int(p_["slot"])):
            slot = int(pos["slot"])
            key = f"stele/read/{slot}"
            body = p.functions.get(key)
            if body is None:
                raise ConfigError(f"codex stele hook: missing function {key}")
            hook = [
                f"execute unless entity @s[tag=ab_sread_{slot}] run scoreboard players add @s ab_stele_read 1",
                f"execute unless entity @s[tag=ab_sread_{slot}] run tag @s add ab_sread_{slot}",
            ]
            at = 1 if body and body[0].startswith("#") else 0
            p.functions[key] = body[:at] + hook + body[at:]
    # ----- C3-2 affixes (split / thorns) + 33 enemy behaviors

    def build_affix_and_behaviors(self) -> None:
        p = self.pack
        self._build_affix_functions()
        self._build_behaviors()

    def _build_affix_functions(self) -> None:
        p = self.pack
        # ---- 词缀·分裂（split）：每 20 tick 扫描 aff_split 且未触发；首次 <=50% 分出 2 小体
        p.fn(
            "affix/split",
            "# 每 20 tick 扫描分裂词缀（aff_split，未触发 ab_split_done）",
            "scoreboard players operation #t1 ab_tmp = #run ab_beat",
            "scoreboard players set #t2 ab_tmp 20",
            "scoreboard players operation #t1 ab_tmp %= #t2 ab_tmp",
            "execute if score #t1 ab_tmp matches 0 as @e[tag=ab_enemy,tag=aff_split,tag=!ab_split_done] at @s "
            "run function abyss:affix/split_one",
        )
        p.fn(
            "affix/split_one",
            "scoreboard players set #h ab_tmp 0",
            "execute store result score #h ab_tmp run data get entity @s Health 1",
            "scoreboard players set #m ab_tmp 0",
            'execute store result score #m ab_tmp run data get entity @s Attributes[{Name:"generic.max_health"}].Base 1',
            "scoreboard players set #t1 ab_tmp 50",
            "scoreboard players operation #t1 ab_tmp *= #m ab_tmp",
            "scoreboard players set #t2 ab_tmp 100",
            "scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp",
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run function abyss:affix/split_do",
        )
        p.fn(
            "affix/split_do",
            "tag @s add ab_split_done",
            *[f"execute if entity @s[tag=ab_kind_{key}] run function abyss:affix/split_child/{key}"
              for key, e in self.game["bestiary"].items() if e.get("elite")],
        )
        # 子体 NBT：hp = 母体 max_hp × 0.4、atk = 母体 atk × 0.7、无词缀、ab_split_child
        for key, base in self.game["bestiary"].items():
            if not base.get("elite"):
                continue
            child_lines: list[str] = ["# 分裂子体：无词缀、无行为；按母体 giant/berserk 词缀与契约 2 重算"]
            for giant, c2 in ((False, False), (True, False), (False, True), (True, True)):
                hp_mult = 0.4 * (1.4 if giant else 1.0) * (1.25 if c2 else 1.0)
                for berserk in (False, True):
                    conds = [
                        "if entity @s[tag=aff_giant]" if giant else "unless entity @s[tag=aff_giant]",
                        "if score #run ab_contract matches 2" if c2 else "unless score #run ab_contract matches 2",
                        "if entity @s[tag=aff_berserk]" if berserk else "unless entity @s[tag=aff_berserk]",
                    ]
                    cond = " ".join(conds)
                    child = self.enemy_variant(base, hp_mult=hp_mult, affix_ids=[])
                    child["elite"] = False
                    child["behaviors"] = []
                    child_atk = (float(base["atk"]) + (2.0 if berserk else 0.0)) * 0.7
                    child["atk"] = round(child_atk, 3)
                    nbt = self.enemy_nbt(child, extra_tags=["ab_split_child"])
                    for _ in range(2):
                        child_lines.append(
                            f"execute {cond} run summon minecraft:{base['mob']} ~ ~ ~ {nbt}")
            p.fn(f"affix/split_child/{key}", *child_lines)

        # ---- 词缀·荆棘（thorns）：每 5 tick 扫；受击后 4 格内玩家反伤 2，每 20 tick 一次
        p.fn(
            "affix/thorns",
            "# 每 5 tick 扫描荆棘词缀；每 20 tick 最多反伤一次",
            "scoreboard players operation #t1 ab_tmp = #run ab_beat",
            "scoreboard players set #t2 ab_tmp 5",
            "scoreboard players operation #t1 ab_tmp %= #t2 ab_tmp",
            "execute if score #t1 ab_tmp matches 0 as @e[tag=ab_enemy,tag=aff_thorns] at @s "
            "run function abyss:affix/thorns_scan",
        )
        p.fn(
            "affix/thorns_scan",
            "execute store result score @s ab_ehp run data get entity @s Health 1",
            "scoreboard players operation #t1 ab_tmp = #run ab_beat",
            "scoreboard players set #t2 ab_tmp 20",
            "scoreboard players operation #t1 ab_tmp %= #t2 ab_tmp",
            "execute if score #t1 ab_tmp matches 0 if score @s ab_ehp < @s ab_ehp_prev "
            "run function abyss:affix/thorns_hit",
            "execute if score @s ab_ehp >= @s ab_ehp_prev run scoreboard players operation @s ab_ehp_prev = @s ab_ehp",
        )
        p.fn(
            "affix/thorns_hit",
            "execute at @s as @a[tag=ab_owner,distance=..4] run damage @s 2 minecraft:generic",
            "execute at @s run particle minecraft:crit ~ ~1 ~ 0.3 0.3 0.3 0.05 10 normal",
            "playsound minecraft:enchant.thorns.hit master @a ~ ~ ~ 0.6 1.0",
            "scoreboard players operation @s ab_ehp_prev = @s ab_ehp",
        )

    def _build_behaviors(self) -> None:
        p = self.pack
        behaviors = {b["key"]: b for b in self.behaviors}
        tick: list[str] = ["# C3-2 行为总扫描（tag=ab_enemy + beh_<key>，节拍复用 #run ab_beat）"]

        def beats(interval: int) -> list[int]:
            return list(range(interval, 600, interval)) + [0]

        def add_tick(cond: str, selector: str, func: str) -> None:
            tick.append(f"execute {cond} as @e[{selector}] at @s run function abyss:{func}")

        def add_tick_if(cond: str, selector: str, if_cond: str, func: str) -> None:
            tick.append(f"execute {cond} as @e[{selector}] at @s {if_cond} run function abyss:{func}")

        def hp_check_lines(pct: int) -> list[str]:
            return [
                "scoreboard players set #h ab_tmp 0",
                "execute store result score #h ab_tmp run data get entity @s Health 1",
                "scoreboard players set #m ab_tmp 0",
                'execute store result score #m ab_tmp run data get entity @s Attributes[{Name:"generic.max_health"}].Base 1',
                f"scoreboard players set #t1 ab_tmp {pct}",
                "scoreboard players operation #t1 ab_tmp *= #m ab_tmp",
                "scoreboard players set #t2 ab_tmp 100",
                "scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp",
            ]

        def inc_tags(prefix: str, n: int) -> list[str]:
            lines = []
            for i in range(n, 1, -1):
                lines.append(
                    f"execute if entity @s[tag={prefix}_{i - 1}] unless entity @s[tag={prefix}_{i}] "
                    f"run tag @s add {prefix}_{i}")
            lines.append(f"execute unless entity @s[tag={prefix}_1] run tag @s add {prefix}_1")
            return lines

        def enemy_nbt_of(key: str, extra: list[str] | None = None) -> str:
            e = dict(self.game["bestiary"][key])
            e["_key"] = key
            return self.enemy_nbt(e, extra_tags=extra)

        def add_summon_lines(key: str) -> list[tuple[str, str]]:
            # 行为召唤的援兵同样吃契约 1（移速×1.3）/ 2（生命×1.25）；默认 0/其它契约走基线
            e = dict(self.game["bestiary"][key])
            e["_key"] = key
            mob = e["mob"]
            base_nbt = self.enemy_nbt(e, extra_tags=["beh_add"])
            c1_nbt = self.enemy_nbt(self.enemy_variant(e, speed_mult=1.3), extra_tags=["beh_add"])
            c2_nbt = self.enemy_nbt(self.enemy_variant(e, hp_mult=1.25), extra_tags=["beh_add"])
            return [
                ("unless score #run ab_contract matches 1 unless score #run ab_contract matches 2",
                 f"run summon minecraft:{mob} ~ ~ ~ {base_nbt}"),
                ("if score #run ab_contract matches 1", f"run summon minecraft:{mob} ~ ~ ~ {c1_nbt}"),
                ("if score #run ab_contract matches 2", f"run summon minecraft:{mob} ~ ~ ~ {c2_nbt}"),
            ]

        def marker_behavior(key: str, radius: float, dmg: int, warn: int,
                            self_center: bool = False, extra: list[str] | None = None,
                            particle: str = "minecraft:smoke", sound: str = "minecraft:block.stone.break"):
            tag = f"ab_beh_{key}"
            spawn_pos = "execute at @s" if self_center else "execute at @a[tag=ab_owner,limit=1]"
            p.fn(
                f"beh/{key}",
                f"{spawn_pos} run summon minecraft:marker ~ ~ ~ "
                f'{{Tags:["ab_beh_warn","{tag}"]}}',
                f"execute at @e[type=minecraft:marker,tag={tag},limit=1] run particle {particle} ~ ~0.2 ~ 1.0 0.1 1.0 0.01 20 normal",
                f"execute at @e[type=minecraft:marker,tag={tag},limit=1] run playsound {sound} master @a ~ ~ ~ 0.7 0.7",
                f"schedule function abyss:beh/{key}_hit {warn}t",
            )
            hit = [
                f"execute at @e[type=minecraft:marker,tag={tag},limit=1] run particle {particle} ~ ~0.3 ~ 1.2 0.2 1.2 0.02 30 normal",
                f"execute at @e[type=minecraft:marker,tag={tag},limit=1] run playsound {sound} master @a ~ ~ ~ 0.9 0.5",
                f"execute at @e[type=minecraft:marker,tag={tag},limit=1] as @a[tag=ab_owner,distance=..{radius}] run damage @s {dmg} minecraft:generic",
            ]
            if extra:
                hit.extend(extra)
            hit.append(f"kill @e[type=minecraft:marker,tag={tag}]")
            p.fn(f"beh/{key}_hit", *hit)

        # ---- A1 / A2 被动（原版 AI）
        p.fn("beh/melee", "# A1 近身缠斗：原版近战 AI（零新写）")
        p.fn("beh/ranged", "# A2 远程定射：原版弓/法术 AI（零新写）")

        # ---- A3 扑击（beat 120，5..9 格，每场最多 3 次）
        for b in beats(120):
            add_tick_if(f"if score #run ab_beat matches {b}",
                        "tag=ab_enemy,tag=beh_leap,tag=!beh_leap_3",
                        "if entity @a[tag=ab_owner,distance=5..9]", "beh/leap")
        p.fn(
            "beh/leap",
            *inc_tags("beh_leap", 3),
            "execute at @s facing entity @a[tag=ab_owner,limit=1] eyes run tp @s ^ ^ ^3",
            "execute at @s as @a[tag=ab_owner,distance=..2.5] run damage @s 3 minecraft:generic",
            "execute at @s run particle minecraft:cloud ~ ~ ~ 0.3 0.1 0.3 0.02 8 normal",
            "playsound minecraft:entity.fox.leap master @a ~ ~ ~ 0.7 1.0",
        )

        # ---- A4 侧移游走（beat 60 倍数，4..10 格）
        p.fn("beh/strafe", "execute at @s run tp @s ^1.5 ^ ^")
        p.fn("beh/strafe_left", "execute at @s run tp @s ^-1.5 ^ ^")
        for i, b in enumerate(beats(60)):
            fn = "beh/strafe" if i % 2 == 0 else "beh/strafe_left"
            add_tick_if(f"if score #run ab_beat matches {b}",
                        "tag=ab_enemy,tag=beh_strafe",
                        "if entity @a[tag=ab_owner,distance=4..10]", fn)

        # ---- A5 退避（beat 80 倍数，生命<=30% 且 4 格内有目标，一次，3 步后退）
        for b in beats(80):
            add_tick_if(f"if score #run ab_beat matches {b}",
                        "tag=ab_enemy,tag=beh_retreat,tag=!beh_done_retreat",
                        "if entity @a[tag=ab_owner,distance=..4]", "beh/retreat")
        p.fn(
            "beh/retreat",
            *hp_check_lines(30),
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run tag @s add beh_done_retreat",
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run tag @s add beh_done",
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run tag @s add beh_retreating",
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run schedule function abyss:beh/retreat_step1 20t",
        )
        for step in (1, 2, 3):
            lines = ["execute as @e[tag=ab_enemy,tag=beh_retreating] at @s run tp @s ^ ^ ^-1"]
            if step < 3:
                lines.append(f"schedule function abyss:beh/retreat_step{step + 1} 20t")
            else:
                lines.append("tag @e[tag=ab_enemy,tag=beh_retreating] remove beh_retreating")
            p.fn(f"beh/retreat_step{step}", *lines)

        # ---- A6 征召援兵（beat 160 一次；当幕近战+远程各 1，存活上限 2）
        act_pairs = {1: ("z_rust", "sk_rust"), 2: ("ws_ember", "b_ember"), 3: ("pb_abyss", "b_abyss")}
        for b in beats(160):
            add_tick("if score #run ab_beat matches " + str(b),
                     "tag=ab_enemy,tag=beh_call,tag=!beh_done_call", "beh/call")
        call_lines = [
            "tag @s add beh_done_call",
            "tag @s add beh_done",
            "execute store result score #t1 ab_tmp if entity @e[tag=ab_enemy,tag=beh_add]",
        ]
        for act, (mk, rk) in act_pairs.items():
            for add_key in (mk, rk):
                for cond, cmd in add_summon_lines(add_key):
                    call_lines.append(
                        f"execute if score #t1 ab_tmp matches 0 if score #run ab_act matches {act} "
                        f"{cond} {cmd}")
        p.fn("beh/call", *call_lines)

        # ---- A7 濒危加速（生命<=40% 一次：速度 I 5 秒）
        tick.append("execute as @e[tag=ab_enemy,tag=beh_low_hp_speed,tag=!beh_done_low_hp_speed] at @s "
                    "run function abyss:beh/low_hp_speed")
        p.fn(
            "beh/low_hp_speed",
            *hp_check_lines(40),
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run tag @s add beh_done_low_hp_speed",
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run tag @s add beh_done",
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run effect give @s minecraft:speed 5 0 true",
            "execute at @s run particle minecraft:cloud ~ ~1 ~ 0.3 0.3 0.3 0.03 8 normal",
        )

        # ---- A8 群体鼓舞（beat 100 倍数：8 格内友军速度 I 3 秒）
        for b in beats(100):
            add_tick(f"if score #run ab_beat matches {b}", "tag=ab_enemy,tag=beh_rally", "beh/rally")
        p.fn(
            "beh/rally",
            "execute at @s run effect give @e[tag=ab_enemy,distance=..8] minecraft:speed 3 0 true",
            "execute at @s run particle minecraft:note ~ ~1.5 ~ 0.5 0.3 0.5 0.02 8 normal",
        )

        # ---- B1 蓄力冲锋（beat 100 倍数，6..12 格；预警 + 10 步每 2 tick 0.6 格，末步 5 伤）
        for b in beats(100):
            add_tick_if(f"if score #run ab_beat matches {b}",
                        "tag=ab_enemy,tag=beh_charge,tag=!beh_charging",
                        "if entity @a[tag=ab_owner,distance=6..12]", "beh/charge")
        p.fn(
            "beh/charge",
            "tag @s add beh_charging",
            "execute at @s run particle minecraft:enchanted_hit ~ ~1 ~ 0.4 0.3 0.4 0.05 12 normal",
            "playsound minecraft:entity.ravager.roar master @a ~ ~ ~ 0.6 1.2",
            "title @s actionbar " + J(text("精英冲锋", "red", bold=True)),
            "schedule function abyss:beh/charge_step1 2t",
        )
        for step in range(1, 11):
            lines = [
                "execute as @e[tag=ab_enemy,tag=beh_charging] at @s facing entity @a[tag=ab_owner,limit=1] eyes "
                "run tp @s ^ ^ ^0.6",
            ]
            if step == 10:
                lines += [
                    "execute as @e[tag=ab_enemy,tag=beh_charging] at @s as @a[tag=ab_owner,distance=..2.5] run damage @s 5 minecraft:generic",
                    "tag @e[tag=ab_enemy,tag=beh_charging] remove beh_charging",
                ]
            else:
                lines.append(f"schedule function abyss:beh/charge_step{step + 1} 2t")
            p.fn(f"beh/charge_step{step}", *lines)

        # ---- B2 震地（beat 160，3..6 格；20 tick 预警，半径 3 伤 4 + 击退）
        marker_behavior("slam", 3, 4, 20, self_center=True,
                        extra=[
                            "execute at @e[type=minecraft:marker,tag=ab_beh_slam,limit=1] as "
                            "@a[tag=ab_owner,distance=..3] run tp @s ^ ^ ^1.5",
                        ],
                        sound="minecraft:entity.ravager.stunned")
        for b in beats(160):
            add_tick_if(f"if score #run ab_beat matches {b}",
                        "tag=ab_enemy,tag=beh_slam",
                        "if entity @a[tag=ab_owner,distance=3..6]", "beh/slam")

        # ---- 箭矢辅助（B3 连珠三射 / D1 交叉火力困难：箭矢 NoGravity + 每 tick 朝玩家移动并命中）
        arrow_nbt = '{Tags:["ab_beh_arrow"],damage:3.0d,Motion:[0.0d,0.0d,0.0d],NoGravity:1b}'
        tick.append("execute as @e[type=minecraft:arrow,tag=ab_beh_arrow] at @s run function abyss:beh/arrow_tick")
        p.fn(
            "beh/arrow_tick",
            "execute at @s if entity @a[tag=ab_owner,distance=..1.2] as @a[tag=ab_owner,distance=..1.2] run damage @s 3 minecraft:generic",
            "execute at @s if entity @a[tag=ab_owner,distance=..1.2] run kill @s",
            "execute at @s if entity @a[tag=ab_owner,distance=1.3..] facing entity @a[tag=ab_owner,limit=1] eyes "
            "run tp @s ^ ^ ^0.5",
        )
        p.fn(
            "beh/triple",
            f"execute at @s run summon minecraft:arrow ~ ~1 ~ {arrow_nbt}",
            f"execute at @s run summon minecraft:arrow ~0.3 ~1.1 ~ {arrow_nbt}",
            f"execute at @s run summon minecraft:arrow ~-0.3 ~1.1 ~ {arrow_nbt}",
            "playsound minecraft:entity.arrow.shoot master @a ~ ~ ~ 0.7 1.0",
        )
        for b in beats(120):
            add_tick_if(f"if score #run ab_beat matches {b}",
                        "tag=ab_enemy,tag=beh_triple",
                        "if entity @a[tag=ab_owner,distance=5..14]", "beh/triple")

        # ---- B4 护卫召唤（beat 60 首次 + 生命<=50% 一次，共 2 次；每次 2 名近战，存活上限 4）
        melee_by_act = {1: "z_rust", 2: "ws_ember", 3: "pb_abyss"}
        spawn_guard = []
        for act, mk in melee_by_act.items():
            for _ in range(2):
                for cond, cmd in add_summon_lines(mk):
                    spawn_guard.append(f"execute if score #run ab_act matches {act} {cond} {cmd}")
        p.fn("beh/guard_spawn", *spawn_guard)
        p.fn(
            "beh/guard_summon",
            "execute store result score #t1 ab_tmp if entity @e[tag=ab_enemy,tag=beh_add]",
            "execute if score #t1 ab_tmp matches ..2 run function abyss:beh/guard_spawn",
        )
        p.fn("beh/guard", "tag @s add beh_guard_1", "tag @s add beh_done", "function abyss:beh/guard_summon")
        p.fn(
            "beh/guard_hp",
            *hp_check_lines(50),
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run tag @s add beh_guard_2",
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run function abyss:beh/guard_summon",
        )
        for b in beats(60):
            add_tick(f"if score #run ab_beat matches {b}",
                     "tag=ab_enemy,tag=beh_guard,tag=!beh_guard_1", "beh/guard")
        tick.append("execute as @e[tag=ab_enemy,tag=beh_guard,tag=beh_guard_1,tag=!beh_guard_2] at @s "
                    "run function abyss:beh/guard_hp")

        # ---- B5 回春光环（beat 80 倍数，4 格内友军 instant_health，每场最多 3 次）
        for b in beats(80):
            add_tick(f"if score #run ab_beat matches {b}",
                     "tag=ab_enemy,tag=beh_heal_aura,tag=!beh_heal_aura_3", "beh/heal_aura")
        p.fn(
            "beh/heal_aura",
            *inc_tags("beh_heal_aura", 3),
            "execute at @s run effect give @e[tag=ab_enemy,distance=..4] minecraft:instant_health 1 0 true",
            "execute at @s run particle minecraft:heart ~ ~1 ~ 0.4 0.3 0.4 0.02 10 normal",
        )

        # ---- B6 受击闪现（生命每降 25% 触发一次，每场<=2 次；先低血再中血，避免同 tick 双触发）
        tick.append("execute as @e[tag=ab_enemy,tag=beh_blink,tag=!beh_blink_2] at @s "
                    "run function abyss:beh/blink")
        p.fn(
            "beh/blink",
            *hp_check_lines(50),
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp "
            "if entity @s[tag=beh_blink_1] unless entity @s[tag=beh_blink_2] run function abyss:beh/blink_second",
            *hp_check_lines(75),
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp "
            "unless entity @s[tag=beh_blink_1] run function abyss:beh/blink_first",
        )
        for suffix, tag_name in (("first", "beh_blink_1"), ("second", "beh_blink_2")):
            p.fn(
                f"beh/blink_{suffix}",
                f"tag @s add {tag_name}",
                "tag @s add beh_done",
                "execute at @a[tag=ab_owner,limit=1] run tp @s ^ ^ ^-4",
                "effect give @s minecraft:speed 2 0 true",
                "execute at @s run particle minecraft:witch ~ ~1 ~ 0.3 0.3 0.3 0.05 12 normal",
                "playsound minecraft:entity.enderman.teleport master @a ~ ~ ~ 0.6 1.1",
            )

        # ---- B7 濒危毒雾（生命<=25% 一次：3 格毒雾 5 秒，每 20 tick 1 伤）
        tick.append("execute as @e[tag=ab_enemy,tag=beh_cloud,tag=!beh_done_cloud] at @s "
                    "run function abyss:beh/cloud")
        p.fn(
            "beh/cloud",
            *hp_check_lines(25),
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run tag @s add beh_done_cloud",
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run tag @s add beh_done",
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run tag @s add beh_clouding",
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run schedule function abyss:beh/cloud_end 100t",
        )
        p.fn("beh/cloud_end", "tag @e[tag=ab_enemy,tag=beh_clouding] remove beh_clouding")
        for b in beats(20):
            add_tick(f"if score #run ab_beat matches {b}", "tag=ab_enemy,tag=beh_clouding", "beh/cloud_hit")
        p.fn(
            "beh/cloud_hit",
            "execute at @s as @a[tag=ab_owner,distance=..3] run damage @s 1 minecraft:magic",
            "execute at @s run particle minecraft:entity_effect ~ ~1 ~ 0.5 0.3 0.5 0.05 12 normal",
        )

        # ---- B8 重装架势（生命<=60% 一次：抗性提升 I 5s + 吸收 8 点 5s）
        tick.append("execute as @e[tag=ab_enemy,tag=beh_stance,tag=!beh_done_stance] at @s "
                    "run function abyss:beh/stance")
        p.fn(
            "beh/stance",
            *hp_check_lines(60),
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run tag @s add beh_done_stance",
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run tag @s add beh_done",
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run effect give @s minecraft:resistance 5 0 true",
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run effect give @s minecraft:absorption 5 1 true",
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run title @s actionbar "
            + J(text("重装架势", "gold", bold=True)),
        )

        # ---- C1 落石（beat 120，6 格内：目标脚下 20 tick 预警，半径 2 伤 3）
        marker_behavior("rockfall", 2, 3, 20)
        for b in beats(120):
            add_tick_if(f"if score #run ab_beat matches {b}", "tag=ab_enemy,tag=beh_rockfall",
                        "if entity @a[tag=ab_owner,distance=..6]", "beh/rockfall")

        # ---- C2 窄巷包抄（beat 100 倍数，目标距>=8 且 8 格内>=2 友军）
        for b in beats(100):
            tick.append(
                f"execute if score #run ab_beat matches {b} as @e[tag=ab_enemy,tag=beh_alley] at @s "
                f"if entity @a[tag=ab_owner,distance=8..] run function abyss:beh/alley")
        p.fn(
            "beh/alley",
            "execute store result score #t1 ab_tmp if entity @e[tag=ab_enemy,distance=..8]",
            "execute if score #t1 ab_tmp matches 2.. at @s run effect give @e[tag=ab_enemy,distance=..8] minecraft:speed 3 0 true",
            "execute if score #t1 ab_tmp matches 2.. at @s run particle minecraft:cloud ~ ~1 ~ 0.5 0.2 0.5 0.02 8 normal",
        )

        # ---- C3 唱诗回响（beat 100 倍数：自身抗性 I 3s，6 格内友军 2s）
        for b in beats(100):
            add_tick(f"if score #run ab_beat matches {b}", "tag=ab_enemy,tag=beh_chant", "beh/chant")
        p.fn(
            "beh/chant",
            "execute at @s run effect give @e[tag=ab_enemy,distance=..6] minecraft:resistance 2 0 true",
            "effect give @s minecraft:resistance 3 0 true",
            "execute at @s run particle minecraft:note ~ ~1.5 ~ 0.5 0.3 0.5 0.02 8 normal",
        )

        # ---- C4 烛火附着（beat 140，4..10 格：20 tick 预警，半径 2.5 伤 3）
        marker_behavior("candle", 2.5, 3, 20, particle="minecraft:flame", sound="minecraft:block.fire.ambient")
        for b in beats(140):
            add_tick_if(f"if score #run ab_beat matches {b}", "tag=ab_enemy,tag=beh_candle",
                        "if entity @a[tag=ab_owner,distance=4..10]", "beh/candle")

        # ---- C5 铜环震荡（beat 160，4 格内：自身圆心 24 tick 预警，半径 4 伤 3 + 缓慢 I 2s）
        marker_behavior("ring", 4, 3, 24, self_center=True,
                        extra=[
                            "execute at @e[type=minecraft:marker,tag=ab_beh_ring,limit=1] run effect give "
                            "@a[tag=ab_owner,distance=..4] minecraft:slowness 2 0 true",
                        ],
                        particle="minecraft:crit", sound="minecraft:block.bell.use")
        for b in beats(160):
            add_tick_if(f"if score #run ab_beat matches {b}", "tag=ab_enemy,tag=beh_ring",
                        "if entity @a[tag=ab_owner,distance=..4]", "beh/ring")

        # ---- C6 碑影落点（beat 120，7 格内：24 tick 预警，半径 2.5 伤 4）
        marker_behavior("stele", 2.5, 4, 24, particle="minecraft:large_smoke", sound="minecraft:block.anvil.land")
        for b in beats(120):
            add_tick_if(f"if score #run ab_beat matches {b}", "tag=ab_enemy,tag=beh_stele",
                        "if entity @a[tag=ab_owner,distance=..7]", "beh/stele")

        # ---- C7 静水拖步（beat 100，8 格内：玩家缓慢 I 3s；自身速度 I 2s）
        for b in beats(100):
            add_tick_if(f"if score #run ab_beat matches {b}", "tag=ab_enemy,tag=beh_stillwater",
                        "if entity @a[tag=ab_owner,distance=..8]", "beh/stillwater")
        p.fn(
            "beh/stillwater",
            "execute at @s run effect give @a[tag=ab_owner,distance=..8] minecraft:slowness 3 0 true",
            "effect give @s minecraft:speed 2 0 true",
            "execute at @s run particle minecraft:effect ~ ~1 ~ 0.4 0.2 0.4 0.02 8 normal",
        )

        # ---- C8 终末加压（生命<=50% 一次：攻击 +2 + 速度 I 6s）
        tick.append("execute as @e[tag=ab_enemy,tag=beh_final_pressure,tag=!beh_done_final_pressure] at @s "
                    "run function abyss:beh/final_pressure")
        p.fn(
            "beh/final_pressure",
            *hp_check_lines(50),
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run tag @s add beh_done_final_pressure",
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run tag @s add beh_done",
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run attribute @s "
            "minecraft:generic.attack_damage modifier add 00000000-0000-0000-0000-0000000000c8 beh_pressure 2 add",
            "execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run effect give @s minecraft:speed 6 0 true",
        )

        # ---- D1 交叉火力（beat 100，6..14 格：两箭各 3 伤）
        p.fn(
            "beh/volley",
            f"execute at @s run summon minecraft:arrow ~ ~1 ~ {arrow_nbt}",
            f"execute at @s run summon minecraft:arrow ~0.2 ~1.0 ~ {arrow_nbt}",
            "playsound minecraft:entity.arrow.shoot master @a ~ ~ ~ 0.7 1.1",
        )
        for b in beats(100):
            add_tick_if(f"if score #run ab_beat matches {b}", "tag=ab_enemy,tag=beh_volley",
                        "if entity @a[tag=ab_owner,distance=6..14]", "beh/volley")

        # ---- D2 走射（beat 60：后撤 1.5 + 侧移 1）
        p.fn("beh/kite", "execute at @s run tp @s ^1.0 ^ ^-1.5")
        for b in beats(60):
            add_tick(f"if score #run ab_beat matches {b}", "tag=ab_enemy,tag=beh_kite", "beh/kite")

        # ---- D3 蛮力猛击（beat 120，2.5 格内：6 伤并后推 2 格 + 动作栏）
        for b in beats(120):
            add_tick_if(f"if score #run ab_beat matches {b}", "tag=ab_enemy,tag=beh_crush",
                        "if entity @a[tag=ab_owner,distance=..2.5]", "beh/crush")
        p.fn(
            "beh/crush",
            "execute at @s as @a[tag=ab_owner,distance=..2.5] run damage @s 6 minecraft:generic",
            "execute at @s as @a[tag=ab_owner,distance=..2.5] run tp @s ^ ^ ^2",
            "title @s actionbar " + J(text("猛击", "red", bold=True)),
            "playsound minecraft:entity.player.attack.knockback master @a ~ ~ ~ 0.8 1.0",
        )

        # ---- D4 重踏（beat 140，3 格内：自身圆心 16 tick 预警，半径 3 伤 3 + 缓慢 I 2s）
        marker_behavior("stomp", 3, 3, 16, self_center=True,
                        extra=[
                            "execute at @e[type=minecraft:marker,tag=ab_beh_stomp,limit=1] run effect give "
                            "@a[tag=ab_owner,distance=..3] minecraft:slowness 2 0 true",
                        ],
                        sound="minecraft:entity.ravager.stunned")
        for b in beats(140):
            add_tick_if(f"if score #run ab_beat matches {b}", "tag=ab_enemy,tag=beh_stomp",
                        "if entity @a[tag=ab_owner,distance=..3]", "beh/stomp")

        # ---- D5 疾扑（beat 100，6..10 格：连扑 2 次，每次落点靠近玩家 2.5 格内 3 伤）
        for b in beats(100):
            add_tick_if(f"if score #run ab_beat matches {b}", "tag=ab_enemy,tag=beh_pounce",
                        "if entity @a[tag=ab_owner,distance=6..10]", "beh/pounce")
        p.fn(
            "beh/pounce",
            "tag @s add beh_pouncing",
            "execute at @s facing entity @a[tag=ab_owner,limit=1] eyes run tp @s ^ ^ ^3",
            "execute at @s as @a[tag=ab_owner,distance=..2.5] run damage @s 3 minecraft:generic",
            "schedule function abyss:beh/pounce2 10t",
        )
        p.fn(
            "beh/pounce2",
            "execute as @e[tag=ab_enemy,tag=beh_pouncing] at @s facing entity @a[tag=ab_owner,limit=1] eyes "
            "run tp @s ^ ^ ^3",
            "execute as @e[tag=ab_enemy,tag=beh_pouncing] at @s as @a[tag=ab_owner,distance=..2.5] run damage @s 3 minecraft:generic",
            "tag @e[tag=ab_enemy,tag=beh_pouncing] remove beh_pouncing",
        )

        # ---- D6 旋风斩（beat 120，2.5 格内：即时 4 伤 + sweep_attack）
        for b in beats(120):
            add_tick_if(f"if score #run ab_beat matches {b}", "tag=ab_enemy,tag=beh_whirl",
                        "if entity @a[tag=ab_owner,distance=..2.5]", "beh/whirl")
        p.fn(
            "beh/whirl",
            "execute at @s as @a[tag=ab_owner,distance=..2.5] run damage @s 4 minecraft:generic",
            "execute at @s run particle minecraft:sweep_attack ~ ~1 ~ 1.5 0.2 1.5 0.02 16 normal",
            "playsound minecraft:entity.player.attack.sweep master @a ~ ~ ~ 0.8 1.0",
        )

        # ---- D7 腐化之触（beat 140，3 格内：凋零 I 3 秒）
        for b in beats(140):
            add_tick_if(f"if score #run ab_beat matches {b}", "tag=ab_enemy,tag=beh_decay_touch",
                        "if entity @a[tag=ab_owner,distance=..3]", "beh/decay_touch")
        p.fn(
            "beh/decay_touch",
            "execute at @s run effect give @a[tag=ab_owner,distance=..3] minecraft:wither 3 0 true",
            "execute at @s run particle minecraft:entity_effect ~ ~1 ~ 0.4 0.3 0.4 0.03 10 normal",
        )

        # ---- D8 火球术（beat 120，6..16 格：20 tick 预警，半径 2.5 伤 4）
        marker_behavior("fireball", 2.5, 4, 20, particle="minecraft:flame", sound="minecraft:entity.blaze.shoot")
        for b in beats(120):
            add_tick_if(f"if score #run ab_beat matches {b}", "tag=ab_enemy,tag=beh_fireball",
                        "if entity @a[tag=ab_owner,distance=6..16]", "beh/fireball")

        # ---- D9 影袭（beat 60 首次 + beat 160 倍数；玩家距>=9 格）
        tick.append("execute if score #run ab_beat matches 60 as @e[tag=ab_enemy,tag=beh_shadow_strike,"
                    "tag=!beh_done_shadow_strike] at @s if entity @a[tag=ab_owner,distance=9..] "
                    "run function abyss:beh/shadow_strike")
        for b in beats(160):
            add_tick_if(f"if score #run ab_beat matches {b}", "tag=ab_enemy,tag=beh_shadow_strike",
                        "if entity @a[tag=ab_owner,distance=9..]", "beh/shadow_strike")
        p.fn(
            "beh/shadow_strike",
            "tag @s add beh_done_shadow_strike",
            "tag @s add beh_done",
            "execute at @a[tag=ab_owner,limit=1] run tp @s ^1.5 ^ ^-4",
            "effect give @s minecraft:speed 2 0 true",
            "execute at @s run particle minecraft:soul ~ ~1 ~ 0.3 0.3 0.3 0.05 10 normal",
            "playsound minecraft:entity.enderman.teleport master @a ~ ~ ~ 0.6 1.1",
        )

        p.fn("beh/tick", *tick)
        # 数据保底：33 条 behavior 都有 beh/<key> 函数
        for key in behaviors:
            if f"beh/{key}" not in self.pack.functions:
                p.fn(f"beh/{key}", f"# {key}（数据占位）")

    def build_all(self) -> Pack:
        p = self.pack
        p.meta["pack_format"] = self.game["pack_format"]
        p.meta["description"] = f"{self.game['title']} {self.game['release']} v{self.game['version']} · 肉鸽试炼数据包"
        p.tags["load"] = ["abyss:load"]
        p.tags["tick"] = ["abyss:tick"]
        self.build_load()
        self.build_arena()
        self.build_kits()
        self.build_effects()
        self.build_hooks()
        self.build_contracts()
        self.build_affix_and_behaviors()
        self.build_tick()
        self.build_lobby()
        self.build_run_lifecycle()
        self.build_draft()
        self.build_advance_and_skills()
        self.build_cleared_and_finish()
        self.build_relics()
        self.build_routes()
        self.build_events()
        self.build_rift()
        self.build_shop()
        self.build_presentation()
        self.build_daily()
        self.build_stele()
        self.build_echo()
        self.build_verb()
        self.build_confirm()
        self.build_flip()
        self.build_presence()
        self.build_word_altar()
        self.build_class_select()
        self.build_codex()
        self.build_unlock()
        self.build_contract_altar()
        self.build_world()
        self.build_world_zones()
        self.build_rooms()
        self.build_spawns()
        return self.pack


# --------------------------------------------------------------------------- CLI

def load_game(path: Path | None = None) -> dict:
    path = path or (ROOT / "game.json")
    return json.loads(path.read_text(encoding="utf-8"))


def build_pack(game: dict) -> dict[str, str]:
    validate_config(game)
    builder = Builder(game)
    pack = builder.build_all()
    return pack.files()


def write_pack(game: dict, out_dir: Path | None = None) -> Path:
    out_dir = out_dir or (ROOT / "pack")
    files = build_pack(game)
    if out_dir.exists():
        shutil.rmtree(out_dir)
    for rel, content in files.items():
        target = out_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8", newline="\n")
    gen_world.write_rooms(out_dir / "data" / NS / "structures" / "rooms")
    gen_world.write_zones(out_dir / "data" / NS / "structures" / "zones")
    gen_world.write_word_altar(out_dir / "data" / NS / "structures" / "word_altar")
    return out_dir


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--game", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    game = load_game(args.game)
    validate_config(game)
    out = write_pack(game, args.out)
    files = build_pack(game)
    print(f"built {game['title']} {game['release']} v{game['version']} -> {out}")
    print(f"functions={sum(1 for k in files if k.endswith('.mcfunction'))} "
          f"predicates={sum(1 for k in files if k.endswith('.json') and '/predicates/' in k)} "
          f"rooms={len(gen_world.ROOM_ORDER)} zones={len(gen_world.ZONE_TEMPLATES)} files={len(files)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
