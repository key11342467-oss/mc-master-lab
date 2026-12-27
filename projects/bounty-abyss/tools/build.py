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
               "fire_resistance", "slowness", "weakness"]

TRIGGERS = ["ab_start", "ab_help", "ab_abandon", "ab_pick1", "ab_pick2", "ab_pick3", "ab_buy", "ab_reroll"]

STATE_OBJECTIVES = [
    "ab_phase", "ab_act", "ab_stage", "ab_newact", "ab_dmode", "ab_class",
    "ab_offer1", "ab_offer2", "ab_offer3", "ab_bossid", "ab_bphase", "ab_bmax",
    "ab_maxhp", "ab_time", "ab_tick", "ab_cooldown", "ab_blood", "ab_kills",
    "ab_alive_prev", "ab_enemies", "ab_run_marks", "ab_gold_total", "ab_phx",
    "ab_heal_used",
]
PLAYER_DUMMIES = ["ab_marks", "ab_class", "ab_gold", "ab_vita", "ab_death_seen"]
PLAYER_CRITERIA = {
    "ab_deaths": "deathCount",
    "ab_use": "minecraft.used:minecraft.fishing_rod",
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


class Pack:
    def __init__(self) -> None:
        self.functions: dict[str, list[str]] = {}
        self.predicates: dict[str, dict] = {}
        self.tags: dict[str, list[str]] = {"load": [], "tick": []}
        self.meta: dict = {}

    def fn(self, name: str, *lines: str) -> None:
        self.functions.setdefault(name, [])
        for line in lines:
            self.functions[name].append(line)

    def pred(self, name: str, chance: float) -> None:
        if not (0.0 < chance < 1.0):
            raise ConfigError(f"predicate {name}: chance must be in (0,1), got {chance}")
        self.predicates[name] = {"condition": "minecraft:random_chance", "chance": round(float(chance), 10)}

    def files(self) -> dict[str, str]:
        out: dict[str, str] = {}
        out["pack.mcmeta"] = J({"pack": {"pack_format": self.meta["pack_format"], "description": self.meta["description"]}})
        for name, lines in self.functions.items():
            out[f"data/{NS}/functions/{name}.mcfunction"] = "\n".join(lines) + "\n"
        for name, body in self.predicates.items():
            out[f"data/{NS}/predicates/{name}.json"] = J(body)
        for tag, values in self.tags.items():
            out[f"data/minecraft/tags/functions/{tag}.json"] = J({"values": values})
        return out


# --------------------------------------------------------------------------- config validation

def _require(cond: bool, message: str) -> None:
    if not cond:
        raise ConfigError(message)


def objective_specs(game: dict) -> list[tuple[str, str]]:
    cards = game["cards"]
    specs: list[tuple[str, str]] = []
    seen: set[str] = set()

    def add(name: str, criteria: str) -> None:
        if name not in seen:
            seen.add(name)
            specs.append((name, criteria))

    for obj in STATE_OBJECTIVES + PLAYER_DUMMIES + TEMP_OBJECTIVES:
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
                "pack_format", "max_acts", "stages_per_act", "player", "arena", "classes",
                "skills", "cards", "draft", "bestiary", "acts", "bosses"):
        _require(key in game, f"game.json missing key: {key}")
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
        _require(c.get("class", 0) in (0, 1), f"card {c['id']} references unknown class")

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
            for key in ("name", "gold", "marks", "spawns"):
                _require(key in stage, f"act {act['id']} stage {stage_key} missing {key}")
            for spawn in stage["spawns"]:
                _require(spawn["enemy"] in game["bestiary"], f"unknown enemy {spawn.get('enemy')}")
                _require(int(spawn.get("count", 1)) >= 1, "spawn count must be >= 1")

    # bestiary
    for key, enemy in game["bestiary"].items():
        _require(enemy["mob"] in MOB_IDS, f"bestiary {key} unknown mob {enemy.get('mob')}")
        for field in ("name", "hp", "atk", "speed"):
            _require(field in enemy, f"bestiary {key} missing {field}")
        _require(enemy["hp"] > 0 and enemy["atk"] >= 0 and enemy["speed"] > 0, f"bestiary {key} bad stats")
        for eff in enemy.get("effects", []):
            _require(eff["id"] in EFFECT_IDS, f"bestiary {key} bad effect {eff.get('id')}")

    # bosses
    _require(len({b["id"] for b in game["bosses"]}) == len(game["bosses"]), "duplicate boss ids")
    acts_with_boss = set()
    for boss in game["bosses"]:
        for key in ("id", "key", "act", "mob", "name", "title", "hp", "atk", "speed", "effects",
                    "chance", "bar_color", "enrage"):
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


def card_pools(game: dict) -> dict[int, list[dict]]:
    pools: dict[int, list[dict]] = {1: [], 2: [], 3: []}
    for card in sorted(game["cards"], key=lambda c: c["id"]):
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
        self.stage_names = self._stage_names()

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
        tags = ["ab_enemy"]
        if e.get("elite"):
            tags.append("ab_elite")
        if boss:
            tags.append("ab_boss")
        if extra_tags:
            tags.extend(extra_tags)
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
            "color": boss.get("name_color", "red"),
        }

    def spawn_group_lines(self, group: dict, start_point_index: int = 0) -> tuple[list[str], int]:
        """Spawn one wave group (bestiary refs + count). Returns lines and next point index."""
        enemy = self.game["bestiary"][group["enemy"]]
        lines = []
        count = int(group.get("count", 1))
        points = self.arena["spawn_points"]
        idx = start_point_index
        for _ in range(count):
            point = points[idx % len(points)]
            lines.append(self.summon_line(enemy, point))
            idx += 1
        return lines, idx

    # ----- objectives / load / tick

    def build_load(self) -> None:
        p = self.pack
        specs = objective_specs(self.game)
        for name, criteria in specs:
            p.fn("load", f"scoreboard objectives add {name} {criteria}")
        p.fn("load", f"scoreboard objectives modify ab_marks displayname {J(text('深渊印记', 'light_purple', bold=True))}")
        p.fn("load", "scoreboard objectives setdisplay sidebar ab_marks")
        # bossbar: add then configure; add errors harmlessly when the bar already exists after /reload
        p.fn("load", f"bossbar add abyss:boss {J(text('悬赏深渊', 'gold', bold=True))}")
        p.fn("load", "bossbar set abyss:boss color purple")
        p.fn("load", "bossbar set abyss:boss style notched_20")
        p.fn("load", "bossbar set abyss:boss max 100")
        fl = self.arena["forceload"]
        p.fn("load", "execute in minecraft:overworld run forceload add "
                     f"{fl['x1']} {fl['z1']} {fl['x2']} {fl['z2']}")
        p.fn("load", "function abyss:arena/ensure")
        # zero-init #run state without clobbering a run that is active across /reload
        for obj in STATE_OBJECTIVES:
            p.fn("load", f"scoreboard players add #run {obj} 0")
        for card in self.cards:
            p.fn("load", f"scoreboard players add #run ab_lv{card['id']} 0")
        p.fn("load", f"say {self.game['title']} {self.game['release']} loaded. Use /trigger ab_help set 1")

        p.fn("tick",
             "execute as @a at @s run function abyss:player/tick",
             "execute as @a[tag=ab_owner] at @s run function abyss:run/tick")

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
        # card 1 rage
        for lvl in range(1, self.card_by_id[1]["max_level"] + 1):
            lines.append(f"execute if score #run ab_lv1 matches {lvl} run effect give @s minecraft:strength infinite {lvl - 1} true")
        # card 2 bulwark: max hp and health boost
        lines += [
            "scoreboard players set #t1 ab_tmp 4",
            "scoreboard players operation #t1 ab_tmp *= #run ab_lv2",
            f"scoreboard players set #run ab_maxhp {self.player['base_hp']}",
            "scoreboard players operation #run ab_maxhp += #t1 ab_tmp",
        ]
        for lvl in range(1, self.card_by_id[2]["max_level"] + 1):
            lines.append(f"execute if score #run ab_lv2 matches {lvl} run effect give @s minecraft:health_boost infinite {lvl - 1} true")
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
            elif key in ("rage", "iron_skin", "swift", "shock", "fountain", "greed",
                         "bloodthirst", "wave_guard", "resonance", "killstreak",
                         "finesse", "shock_master"):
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
            "execute in minecraft:overworld run kill @e[type=item,x=1985,y=250,z=1985,dx=30,dy=14,dz=30]",
            "bossbar set abyss:boss visible false",
            "scoreboard players set #run ab_cooldown 0",
        )
        p.fn(
            "run/tick_respawn",
            "scoreboard players set #h ab_tmp 0",
            "execute store result score #h ab_tmp run data get entity @s Health 1",
            "execute if score #h ab_tmp matches 1.. run function abyss:finish/defeat",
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
            "execute unless entity @s[tag=ab_init] run function abyss:player/init",
            "function abyss:player/triggers",
        ]
        p.fn("player/tick", *lines)
        p.fn(
            "player/init",
            "tag @s add ab_init",
            "scoreboard players add @s ab_marks 0",
            "execute unless score @s ab_class matches 1.. run scoreboard players set @s ab_class 1",
            "scoreboard players operation @s ab_death_seen = @s ab_deaths",
            "function abyss:player/welcome",
        )
        p.fn(
            "player/welcome",
            "# first-join welcome with clickable buttons",
            tellraw("@s", text("◆ 欢迎来到悬赏深渊 ◆", "gold", bold=True)),
            tellraw("@s", text("肉鸽试炼：3 幕 × 3 阶段，每波三选一秘卷，挑战 3 个首领。", "gray")),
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
            elif t in ("ab_pick1", "ab_pick2", "ab_pick3"):
                slot = t[-1]
                trig_lines.append(f"execute if score @s {t} matches 1.. run function abyss:run/pick{slot}")
            elif t == "ab_buy":
                trig_lines.append("execute if score @s ab_buy matches 1.. run function abyss:run/buy_heal")
            elif t == "ab_reroll":
                trig_lines.append("execute if score @s ab_reroll matches 1.. run function abyss:run/reroll_request")
        for t in TRIGGERS:
            trig_lines.append(f"scoreboard players set @s {t} 0")
        for t in TRIGGERS:
            trig_lines.append(f"scoreboard players enable @s {t}")
        p.fn("player/triggers", *trig_lines)

        # run/tick
        p.fn(
            "run/tick",
            "execute if score @s ab_deaths > @s ab_death_seen run function abyss:run/death_detect",
            "execute if score #run ab_cooldown matches 1.. run scoreboard players remove #run ab_cooldown 1",
            "execute if score #run ab_phase matches 1 run function abyss:run/tick_fighting",
            "execute if score #run ab_phase matches 8 run function abyss:run/tick_respawn",
            "execute if score @s ab_use matches 1.. run function abyss:run/tick_use",
            "scoreboard players add #run ab_time 1",
            "scoreboard players add #run ab_tick 1",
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
            "scoreboard players set #alive ab_tmp 0",
            "execute in minecraft:overworld as @e[tag=ab_enemy] run scoreboard players add #alive ab_tmp 1",
            "scoreboard players operation #delta ab_tmp = #run ab_alive_prev",
            "scoreboard players operation #delta ab_tmp -= #alive ab_tmp",
            "execute if score #delta ab_tmp matches 1.. run function abyss:run/on_kills",
            "scoreboard players operation #run ab_alive_prev = #alive ab_tmp",
            "execute in minecraft:overworld if entity @e[tag=ab_boss] if score #run ab_bphase matches 0 run function abyss:boss/check",
            "execute if score #run ab_lv11 matches 1.. if score #run ab_phx matches 0 run function abyss:run/phoenix_check",
            "execute if score #alive ab_tmp matches 0 run function abyss:run/cleared",
        ]
        p.fn("run/tick_fighting", *fight)

        hud_lines = [
            "scoreboard players set #run ab_tick 0",
            "execute store result score @s ab_vita run data get entity @s Health 1",
            "scoreboard players set #run ab_enemies 0",
            "execute in minecraft:overworld as @e[tag=ab_enemy] run scoreboard players add #run ab_enemies 1",
            "function abyss:hud",
        ]
        for boss in self.bosses:
            hud_lines.append(
                f"execute in minecraft:overworld if entity @e[tag=ab_boss] if score #run ab_bossid matches {boss['id']} "
                f"run function abyss:boss/bar/{boss['id']}")
        hud_lines += [
            "execute in minecraft:overworld if entity @e[tag=ab_boss] store result bossbar abyss:boss value "
            "run data get entity @e[tag=ab_boss,limit=1] Health 1",
            "execute unless entity @e[tag=ab_boss] run bossbar set abyss:boss visible false",
        ]
        p.fn("run/tick_hud", *hud_lines)

        # actionbar HUD: fake holders #run and player @s score components (tested in client)
        hud = [
            text("⚔ ", "gold", bold=True),
            text("第", "gray"), sc("#run", "ab_act"), text("幕 · 第", "gray"), sc("#run", "ab_stage"),
            text("阶段 ", "gray"),
            text(" 敌 ", "red"), sc("#run", "ab_enemies"),
            text("   ❤ ", "red"), sc("@s", "ab_vita"), text("/", "dark_gray"), sc("#run", "ab_maxhp"),
            text("   ✦ ", "yellow"), sc("@s", "ab_gold"),
        ]
        p.fn("hud", title("@s", "actionbar", *hud))

        # load objective init for new triggers etc. handled; here build help.

        help_lines = [
            "# lobby/help",
            tellraw("@s", text("◆ 悬赏深渊 · 玩法 ◆", "gold", bold=True)),
            tellraw("@s", text("1. 一局 3 幕，每幕 2 个普通阶段 + 1 个首领；清空敌人后立刻 3 选 1 抽秘卷。", "white")),
            tellraw("@s", text("2. 点击聊天栏按钮，或输入 /trigger ab_pick1 set 1（/pick2、/pick3 同理）选择秘卷。", "white")),
            tellraw("@s", text(f"3. 抽秘卷时可 /trigger ab_reroll set 1 花 {self.player.get('reroll_cost', 5)} 金币重抽；首领战后的秘卷奖励中可 /trigger ab_buy set 1 花 {self.player['heal_cost']} 金币回复 8 生命（每幕一次）；/trigger ab_abandon set 1 放弃。", "white")),
            tellraw("@s", text("4. 进入试炼场会发放补给包；你原本的物品不会被收走，但带入神装会削弱挑战性。", "gray")),
            tellraw("@s", text("5. 钓鱼竿是主动技能【余震】：战斗中右键释放，基础 4 伤 / 4 格 / 5 秒，秘卷可升级但封顶 10 伤 / 6 格 / 3 秒。", "aqua")),
            tellraw("@s", text("6. 开局三选一固定为狂怒、余震铭文、坚壁之一；击败首领后必得稀有以上秘卷；通关第三幕首领额外 +5 深渊印记。", "white")),
            tellraw("@s", text("7. 死亡或放弃会结束本局，已获得的深渊印记保留。印记显示在右侧栏。", "white")),
            tellraw("@s", text("注意：开局会清掉力量/抗性/速度/生命提升/伤害吸收/抗火等战斗增益；结束后会收回补给并清理这些效果。", "red")),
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
        a = self.arena
        p.fn(
            "run/start",
            "execute in minecraft:overworld run function abyss:arena/ensure",
            "kill @e[tag=ab_anchor]",
            "execute at @s run summon minecraft:armor_stand ~ ~ ~ {Tags:[\"ab_anchor\"],Invisible:1b,Marker:1b,NoGravity:1b,Invulnerable:1b,Small:1b}",
            "function abyss:run/reset_scores",
            "scoreboard players set #run ab_phase 2",
            "scoreboard players set #run ab_act 1",
            "scoreboard players set #run ab_stage 1",
            "scoreboard players set #run ab_newact 1",
            "scoreboard players operation #run ab_class = @s ab_class",
            "function abyss:run/clear_kit",
            "function abyss:run/clear_run_effects",
            "execute if score #run ab_class matches 1 run function abyss:kit/blade",
            f"execute in minecraft:overworld run tp @s {crowd(a['center_x'])} {crowd(a['center_y'])} {crowd(a['center_z'])} 0 0",
            "effect give @s minecraft:instant_health 1 20 true",
            "scoreboard players set @s ab_use 0",
            "scoreboard players set @s ab_gold 0",
            "scoreboard players operation @s ab_death_seen = @s ab_deaths",
            "tag @s add ab_owner",
            "function abyss:run/open_draft",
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
            "scoreboard players set #card ab_tmp 0",
            "scoreboard players set #ok ab_tmp 0",
            "function abyss:draft/roll_slot1",
            "function abyss:draft/roll_slot2",
            "function abyss:draft/roll_slot3",
        )

    # ----- draft

    def build_draft(self) -> None:
        p = self.pack
        slots = 3
        attempts = int(self.game["draft"]["attempts"])
        fixed = list(self.game["draft"].get("start_fixed", []))
        if fixed:
            p.fn("draft/fixed_start", *[f"scoreboard players set #offer{s} ab_tmp {cid}" for s, cid in enumerate(fixed, start=1)])
        for s in range(1, slots + 1):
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

        # take functions
        pools = card_pools(self.game)
        for idx in (1, 2, 3):
            pool = pools[idx]
            lines = []
            if not pool:
                lines.append("scoreboard players set #card ab_tmp 0")
            else:
                n = len(pool)
                for i, card in enumerate(pool):
                    if i == n - 1:
                        lines.append(f"execute if score #card ab_tmp matches 0 run scoreboard players set #card ab_tmp {card['id']}")
                    else:
                        pred = f"draft/u/{idx}/{i}"
                        self.pred_file(pred, 1.0 / (n - i))
                        lines.append(f"execute if score #card ab_tmp matches 0 if predicate abyss:{pred} "
                                     f"run scoreboard players set #card ab_tmp {card['id']}")
            p.fn(f"draft/take/{idx}", *lines)

        # check eligibility
        chk = ["scoreboard players set #ok ab_tmp 0"]
        for card in self.cards:
            cid = card["id"]
            cond = f"if score #card ab_tmp matches {cid} if score #run ab_lv{cid} matches ..{card['max_level'] - 1}"
            if card.get("class", 0):
                cond += f" if score #run ab_class matches {card['class']}"
            chk.append(f"execute {cond} run scoreboard players set #ok ab_tmp 1")
        for s in range(1, slots + 1):
            chk.append(f"execute if score #offer{s} ab_tmp matches 1.. if score #card ab_tmp = #offer{s} ab_tmp "
                       f"run scoreboard players set #ok ab_tmp 0")
        p.fn("draft/check", *chk)
        p.fn("draft/clear_offers",
             "scoreboard players set #offer1 ab_tmp 0",
             "scoreboard players set #offer2 ab_tmp 0",
             "scoreboard players set #offer3 ab_tmp 0")

        # show
        show = [
            "execute store result score @s ab_vita run data get entity @s Health 1",
            tellraw("@s",
                    text("◆ ", "gold"), text("悬赏深渊", "gold", bold=True), text(" ◆  ", "gold"),
                    text("金币 ", "gray"), sc("@s", "ab_gold"),
                    text("   ❤ ", "red"), sc("@s", "ab_vita"), text("/", "dark_gray"), sc("#run", "ab_maxhp"),
                    text("   第 ", "gray"), sc("#run", "ab_act"), text(" 幕 · 第 ", "gray"), sc("#run", "ab_stage"),
                    text(" 阶段", "gray")),
        ]
        for s in range(1, slots + 1):
            for card in self.cards:
                show.append(f"execute if score #offer{s} ab_tmp matches {card['id']} run function abyss:draft/line/{s}/{card['id']}")
        show.append(tellraw("@s", text("点击 [ 选择 ] 或输入 /trigger ab_pick1/2/3 set 1 选择秘卷：", "yellow")))
        heal_btn = click(f"[ 休整 · {self.player['heal_cost']} 金 +{4 * (self.player['heal_amp'] + 1)} HP ]",
                         "green", "/trigger ab_buy set 1", "首领战后的休整期，每幕一次：花金币回复生命")
        reroll_btn = click(f"[ 重抽 · {self.player.get('reroll_cost', 5)} 金 ]", "aqua",
                           "/trigger ab_reroll set 1", "重新抽取三个选项")
        abandon_btn = click("[ 放弃本次悬赏 ]", "red", "/trigger ab_abandon set 1", "结束本局，保留已得印记")
        show.append("execute if score #run ab_dmode matches 2 if score #run ab_heal_used matches 0 run "
                    + tellraw("@s", text("可选：", "dark_gray"), heal_btn, text("   "),
                              reroll_btn, text("   "), abandon_btn))
        show.append("execute unless score #run ab_dmode matches 2 run "
                    + tellraw("@s", text("可选：", "dark_gray"),
                              text("[ 休整：首领战后开放 ]", "dark_gray"), text("   "),
                              reroll_btn, text("   "), abandon_btn))
        show.append("execute if score #run ab_dmode matches 2 if score #run ab_heal_used matches 1.. run "
                    + tellraw("@s", text("可选：", "dark_gray"),
                              text("[ 休整：本幕已使用 ]", "dark_gray"), text("   "),
                              reroll_btn, text("   "), abandon_btn))
        p.fn("draft/show", *show)

        for s in range(1, slots + 1):
            for card in self.cards:
                cid = card["id"]
                rc = RARITY[card["rarity"]]
                line1 = [
                    text("  [ ", "dark_gray"), text(str(s), "yellow", bold=True), text(" ] ", "dark_gray"),
                    text(card["name"], rc["color"], bold=True),
                    text("  ·  ", "dark_gray"), text(rc["label"], rc["color"]),
                    text("   "),
                    click("[ 选择 ]", "green", f"/trigger ab_pick{s} set 1", f"选择「{card['name']}」"),
                ]
                line2 = [text("        " + card["desc"], "gray")]
                p.fn(f"draft/line/{s}/{cid}",
                     tellraw("@s", *line1),
                     tellraw("@s", *line2))

        # pick handlers
        for s in range(1, slots + 1):
            p.fn(
                f"run/pick{s}",
                "execute unless entity @s[tag=ab_owner] run " + tellraw("@s", text("你不在悬赏中。", "gray")),
                "execute if entity @s[tag=ab_owner] unless score #run ab_phase matches 2 run "
                + tellraw("@s", text("现在没有在选择秘卷。", "gray")),
                f"execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #offer{s} ab_tmp matches 0 run "
                + tellraw("@s", text("这个选项是空的，请选择其他秘卷。", "yellow")),
                f"execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #offer{s} ab_tmp matches 1.. "
                f"run function abyss:run/take_offer{s}",
            )
            p.fn(
                f"run/take_offer{s}",
                f"scoreboard players operation #card ab_tmp = #offer{s} ab_tmp",
                "function abyss:draft/apply",
                "function abyss:draft/picked",
                "function abyss:draft/clear_offers",
                "function abyss:run/advance",
            )

        rcost = int(self.player.get("reroll_cost", 5))
        p.fn(
            "run/reroll_request",
            "execute unless entity @s[tag=ab_owner] run " + tellraw("@s", text("你不在悬赏中。", "gray")),
            "execute if entity @s[tag=ab_owner] unless score #run ab_phase matches 2 run "
            + tellraw("@s", text("现在没有在选择秘卷，无法重抽。", "gray")),
            "execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #run ab_dmode matches 0 run "
            + tellraw("@s", text("起始秘卷固定，不可重抽；之后每波都可以重抽。", "yellow")),
            f"execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #run ab_dmode matches 1.. "
            f"if score @s ab_gold matches ..{rcost - 1} run " + tellraw("@s", text(f"金币不足，重抽需要 {rcost} 金。", "yellow")),
            f"execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #run ab_dmode matches 1.. "
            f"if score @s ab_gold matches {rcost}.. run function abyss:run/reroll_do",
        )
        p.fn(
            "run/reroll_do",
            f"scoreboard players remove @s ab_gold {rcost}",
            "function abyss:draft/roll",
            "function abyss:draft/show",
            "playsound minecraft:ui.button.click master @s ~ ~ ~ 0.7 1.2",
        )

    def build_advance_and_skills(self) -> None:
        p = self.pack
        p.fn(
            "run/advance",
            "scoreboard players set #run ab_phase 1",
            "function abyss:run/effects",
            "execute if score #run ab_newact matches 1 run function abyss:run/act_intro",
            "function abyss:spawn/current",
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
        p.fn("run/act_intro",
             "scoreboard players set #run ab_bphase 0",
             "scoreboard players set #run ab_phx 0",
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
        # skill upgrade cards: 5, 12, 16; killstreak 13 reduces cooldown from current kill count.
        upgrade_ids = (5, 12, 16, 13)
        max_levels = {cid: (self.card_by_id[cid]["max_level"] if cid in self.card_by_id else 0)
                      for cid in upgrade_ids}
        dispatch = []
        for cls in sorted(self.game["classes"], key=lambda c: c["id"]):
            skill = self.skill_by_id[cls["skill"]]
            cap_damage = int(skill.get("cap_damage", 10))
            cap_radius = int(skill.get("cap_radius", 6))
            min_cd = int(skill.get("min_cooldown", 60))
            for l5 in range(max_levels[5] + 1):
                for l12 in range(max_levels[12] + 1):
                    for l16 in range(max_levels[16] + 1):
                        for l13 in range(max_levels[13] + 1):
                            name = f"skill/cast_{skill['id']}_{l5}_{l12}_{l16}_{l13}"
                            dispatch.append(
                                f"execute if score #run ab_class matches {cls['id']} if score #run ab_lv5 matches {l5} "
                                f"if score #run ab_lv12 matches {l12} if score #run ab_lv16 matches {l16} "
                                f"if score #run ab_lv13 matches {l13} run function abyss:{name}")
                            levels = ((5, l5), (12, l12), (16, l16))
                            dmg = skill["base_damage"] + sum(
                                skill.get("card_damage", {}).get(str(k), 0) * v for k, v in levels)
                            radius = skill["base_radius"] + sum(
                                skill.get("card_radius", {}).get(str(k), 0) * v for k, v in levels)
                            cd = skill["base_cooldown"] - sum(
                                skill.get("card_cooldown", {}).get(str(k), 0) * v for k, v in levels)
                            dmg = min(cap_damage, int(dmg))
                            radius = min(cap_radius, int(radius))
                            cd = max(min_cd, int(cd))
                            lines = [f"scoreboard players set #run ab_cooldown {cd}"]
                            if l13 > 0:
                                lines += [
                                    "scoreboard players set #t1 ab_tmp 0",
                                    "scoreboard players operation #t1 ab_tmp = #run ab_kills",
                                    "scoreboard players set #t2 ab_tmp 5",
                                    "scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp",
                                    f"scoreboard players set #t2 ab_tmp {20 * l13}",
                                    "scoreboard players operation #t1 ab_tmp *= #t2 ab_tmp",
                                    "scoreboard players operation #run ab_cooldown -= #t1 ab_tmp",
                                    f"execute if score #run ab_cooldown matches ..{min_cd - 1} run scoreboard players set #run ab_cooldown {min_cd}",
                                ]
                            lines.append(
                                f"execute at @s as @e[tag=ab_enemy,distance=..{radius}] run damage @s {dmg} minecraft:player_attack by @a[tag=ab_owner,limit=1]")
                            for eff in skill.get("enemy_effects", []):
                                lines.append(
                                    f"execute at @s as @e[tag=ab_enemy,distance=..{radius}] run effect give @s minecraft:{eff['id']} "
                                    f"{int(eff.get('seconds', 3))} {int(eff.get('amp', 0))} true")
                            heal_amp = int(skill.get("self_heal_amp", 0)) + int(skill.get("self_heal_per_level", {}).get("5", 0)) * l5
                            if skill.get("self_heal_amp") is not None and skill.get("self_heal_amp", 0) > 0:
                                lines.append(f"effect give @s minecraft:instant_health 1 {heal_amp} true")
                            lines += [
                                f"execute at @s run particle {skill['particle']} ~ ~1.2 ~ 0.1 0.1 0.1 0 1 normal",
                                "execute at @s run particle minecraft:crit ~ ~1.2 ~ 2.6 0.5 2.6 0.05 50 normal",
                                "execute at @s run particle minecraft:end_rod ~ ~1.0 ~ 2.0 0.3 1.8 0.02 24 normal",
                                f"playsound {skill['sound']} master @s ~ ~ ~ 0.7 1.1",
                            ]
                            p.fn(name, *lines)
        p.fn("skill/cast", *dispatch)

    def build_cleared_and_finish(self) -> None:
        p = self.pack
        # cleared
        lines = ["# run/cleared: phase 1 and zero living enemies"]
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
        lines += [
            "scoreboard players operation @s ab_gold += #gold ab_tmp",
            "scoreboard players operation #run ab_gold_total += #gold ab_tmp",
        ]
        # marks
        lines.append("scoreboard players set #marks ab_tmp 0")
        for act in self.game["acts"]:
            for stage_key in ("1", "2"):
                stage = act["stages"][stage_key]
                lines.append(
                    f"execute if score #run ab_act matches {act['id']} if score #run ab_stage matches {stage_key} "
                    f"run scoreboard players set #marks ab_tmp {stage['marks']}")
            lines.append(
                f"execute if score #run ab_act matches {act['id']} if score #run ab_stage matches 3 "
                f"run scoreboard players set #marks ab_tmp {act['boss_marks']}")
        lines.append("scoreboard players operation #run ab_run_marks += #marks ab_tmp")
        # quiver bonus arrows (card 15): 4 per level after each cleared wave
        arrow_entry = None
        for cls in self.game["classes"]:
            for entry in cls["kit"]:
                if entry["item"] == "minecraft:arrow":
                    arrow_entry = entry
                    break
            if arrow_entry:
                break
        if 15 in self.card_by_id:
            if arrow_entry is None:
                raise ConfigError("quiver card requires an arrow entry in a class kit")
            arrow_item = self.item_with_nbt(arrow_entry)
            for lvl in range(1, self.card_by_id[15]["max_level"] + 1):
                lines.append(
                    f"execute if score #run ab_lv15 matches {lvl} run give @s {arrow_item} {4 * lvl}")
        # wave clear heal by fountain level: one Instant Health I per 4 HP
        base_heals = int(self.player["wave_clear_heal_amp"])
        for _ in range(base_heals):
            lines.append("effect give @s minecraft:instant_health 1 0 true")
        if 6 in self.card_by_id:
            for lvl in range(1, self.card_by_id[6]["max_level"] + 1):
                for _ in range(lvl):
                    lines.append(f"execute if score #run ab_lv6 matches {lvl} run effect give @s minecraft:instant_health 1 0 true")
        lines += [
            "execute at @s run particle minecraft:heart ~ ~1.2 ~ 0.5 0.5 0.5 0.02 6 normal",
            tellraw("@s",
                    text("[深渊] ", "gold", bold=True), text("本波肃清！", "green"),
                    text("  金币 +", "gray"), sc("#gold", "ab_tmp"),
                    text("  印记 +", "gray"), sc("#marks", "ab_tmp")),
            "playsound minecraft:entity.experience_orb.pickup master @s ~ ~ ~ 0.7 1.2",
        ]
        # victory check
        lines.append("scoreboard players set #done ab_tmp 0")
        lines.append(
            f"execute if score #run ab_act matches {self.max_acts} if score #run ab_stage matches {self.stages} run function abyss:finish/victory")
        # advance stage / act only if still phase 1
        lines += [
            "execute if score #run ab_phase matches 1 if score #run ab_stage matches 1 run function abyss:run/next_stage",
            "execute if score #run ab_phase matches 1 if score #run ab_stage matches 2 run function abyss:run/next_stage",
            "execute if score #run ab_phase matches 1 if score #run ab_stage matches 3 run function abyss:run/next_act",
        ]
        p.fn("run/cleared", *lines)
        p.fn("run/next_stage",
             "scoreboard players add #run ab_stage 1",
             "scoreboard players set #run ab_dmode 1",
             "function abyss:run/open_draft")
        p.fn("run/next_act",
             "scoreboard players add #run ab_act 1",
             "scoreboard players set #run ab_stage 1",
             "scoreboard players set #run ab_newact 1",
             "scoreboard players set #run ab_dmode 2",
             "scoreboard players set #run ab_heal_used 0",
             'give @s minecraft:arrow{abyss_kit:1b,display:{Name:\'{"text":"悬赏箭矢","color":"gray","italic":false}\'}} 16',
             "function abyss:run/open_draft")

        # finish bank / summary / cleanup
        if 10 in self.card_by_id:
            p.fn(
                "finish/contract_penalty",
                "scoreboard players remove #run ab_run_marks 4",
                "execute if score #run ab_run_marks matches ..0 run scoreboard players set #run ab_run_marks 0",
            )
        p.fn(
            "finish/bank",
            "execute if score #run ab_lv10 matches 1.. run function abyss:finish/contract_penalty"
            if 10 in self.card_by_id else "# no contract penalty",
            "scoreboard players operation #m ab_tmp = #run ab_run_marks",
            "scoreboard players operation #g ab_tmp = #run ab_gold_total",
            "scoreboard players operation #k ab_tmp = #run ab_kills",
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
        )
        p.fn(
            "finish/victory",
            f"scoreboard players add #run ab_run_marks {self.player['victory_bonus_marks']}",
            "function abyss:finish/bank",
            "title @s times 10 70 20",
            "title @s title " + J([text("深渊征服者", "gold", bold=True)]),
            "title @s subtitle " + J([text("三幕皆破，王座上的回响终于沉寂。", "yellow")]),
            "playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1.0 1.0",
            "function abyss:finish/summary",
            "function abyss:run/cleanup",
        )
        p.fn(
            "finish/defeat",
            "function abyss:finish/bank",
            "title @s times 10 60 20",
            "title @s title " + J([text("深渊吞没了你", "red", bold=True)]),
            "title @s subtitle " + J([text("已得印记留了下来，下一次带着构筑回来。", "gray")]),
            "playsound minecraft:entity.wither.death master @s ~ ~ ~ 0.6 1.0",
            "function abyss:finish/summary",
            "function abyss:run/cleanup",
        )
        p.fn(
            "finish/abandon",
            "function abyss:finish/bank",
            "title @s times 5 40 10",
            "title @s title " + J([text("已离开深渊", "gray", bold=True)]),
            "title @s subtitle " + J([text("已获得的印记会保留。", "gray")]),
            "function abyss:finish/summary",
            "function abyss:run/cleanup",
        )
        p.fn(
            "run/cleanup",
            "execute in minecraft:overworld run kill @e[tag=ab_enemy]",
            "execute in minecraft:overworld run kill @e[type=item,x=1985,y=250,z=1985,dx=30,dy=14,dz=30]",
            "bossbar set abyss:boss players",
            "bossbar set abyss:boss visible false",
            "execute in minecraft:overworld run tp @s @e[tag=ab_anchor,sort=nearest,limit=1]",
            "kill @e[tag=ab_anchor]",
            "function abyss:run/clear_kit",
            "function abyss:run/clear_run_effects",
            "effect give @s minecraft:instant_health 1 20 true",
            "scoreboard players set @s ab_gold 0",
            "scoreboard players set @s ab_use 0",
            "scoreboard players operation @s ab_death_seen = @s ab_deaths",
            "tag @s remove ab_owner",
            "function abyss:run/reset_scores",
            "execute store result score @s ab_vita run data get entity @s Health 1",
        )

    # ----- spawning / bosses

    def build_spawns(self) -> None:
        p = self.pack
        disp = []
        for act in sorted(self.game["acts"], key=lambda a: a["id"]):
            for stage_key, stage in act["stages"].items():
                fname = f"spawn/a{act['id']}s{stage_key}"
                disp.append(
                    f"execute if score #run ab_act matches {act['id']} if score #run ab_stage matches {stage_key} "
                    f"run function abyss:{fname}")
                lines = [
                    f"# act {act['id']} stage {stage_key}: {stage['name']} ({sum(int(s.get('count', 1)) for s in stage['spawns'])} enemies)",
                    title("@s", "subtitle", *[text("第 ", "gray"), sc("#run", "ab_stage"), text(" 阶段 · ", "gray"), text(stage["name"], "gold", bold=True)]),
                ]
                # title times are set by act intro / boss; normal waves reuse them
                # wave guard (card 9): 4 absorption HP per level at wave start
                if 9 in self.card_by_id:
                    for lvl in range(1, self.card_by_id[9]["max_level"] + 1):
                        lines.append(
                            f"execute if score #run ab_lv9 matches {lvl} run effect give @s minecraft:absorption 2400 {lvl - 1} true")
                pi = 0
                for group in stage["spawns"]:
                    spawn_lines, pi = self.spawn_group_lines(group, pi)
                    lines += spawn_lines
                lines.append(
                    tellraw("@s", text("▸ ", "gold"),
                            text(f"第 {['一', '二', '三', '四', '五', '六', '七', '八', '九'][act['id'] - 1]}幕 · {stage['name']}", "gold", bold=True),
                            text("  敌潮来袭", "gray")))
                lines.append("playsound minecraft:entity.zombie.ambient master @s ~ ~ ~ 0.5 0.8")
                p.fn(fname, *lines)
        # stage 3 => boss roll
        disp.append(f"execute if score #run ab_stage matches {self.stages} if score #run ab_act matches 1..{self.max_acts} run function abyss:boss/roll")
        p.fn("spawn/current", *disp)

        # boss roll (weighted variants by act; V1 has one per act, code is ready for variants)
        roll = ["scoreboard players set #run ab_bossid 0"]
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
            lines = [
                f"# boss {bid}: {boss['name']}",
                f"scoreboard players set #run ab_bmax {boss['hp']}",
                "scoreboard players set #run ab_bphase 0",
                f"scoreboard players set #run ab_bossid {bid}",
                self.summon_line(enemy, self.arena["boss_spawn"], boss=True),
            ]
            pi = 0
            for add in boss.get("initial_adds", []):
                add_lines, pi = self.spawn_group_lines(add, pi)
                lines += add_lines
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
            p.fn(
                f"boss/bar/{bid}",
                f"bossbar set abyss:boss name {J({'text': boss['name'], 'color': boss['bar_color']})}",
                f"bossbar set abyss:boss color {boss['bar_color']}",
                "bossbar set abyss:boss style notched_10",
                f"bossbar set abyss:boss max {boss['hp']}",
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
            threshold = int(math.floor(boss["hp"] * boss["enrage"]["threshold"]))
            p.fn(
                f"boss/check_{bid}",
                "scoreboard players set #bhp ab_tmp 0",
                "execute in minecraft:overworld store result score #bhp ab_tmp run data get entity @e[tag=ab_boss,limit=1] Health 1",
                f"execute in minecraft:overworld if entity @e[tag=ab_boss] if score #bhp ab_tmp matches ..{threshold} run function abyss:boss/enrage/{bid}",
            )
            enrage = boss["enrage"]
            en = ["scoreboard players set #run ab_bphase 1"]
            for eff in enrage.get("effects", []):
                en.append(f"execute in minecraft:overworld run effect give @e[tag=ab_boss,limit=1] minecraft:{eff['id']} infinite {int(eff.get('amp', 0))} true")
            pi = 0
            for add in enrage.get("adds", []):
                add_lines, pi = self.spawn_group_lines(add, pi)
                en += add_lines
            en += [
                "title @s times 5 40 10",
                "title @s title " + J([text("首领狂暴", "red", bold=True)]),
                "title @s subtitle " + J([text(enrage["announce"], "gold")]),
                tellraw("@s", text("[首领狂暴] ", "red", bold=True), text(enrage["announce"], "gold")),
                "playsound minecraft:entity.wither.spawn master @s ~ ~ ~ 0.8 1.0",
            ]
            p.fn(f"boss/enrage/{bid}", *en)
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
        self.build_tick()
        self.build_lobby()
        self.build_run_lifecycle()
        self.build_draft()
        self.build_advance_and_skills()
        self.build_cleared_and_finish()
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
          f"files={len(files)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
