"""鲸落 Whale Fall 数据包构建器。

真源：本文件。输出：projects/whalefall/pack/（Minecraft 1.20.1 数据包，pack_format 15）。
运行：python projects/whalefall/tools/build.py
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "pack"
NS = "wf"
VERSION = "0.2.0"
# 原版箱子战利品表原件（取自 Forge 1.20.1 服务端 extra jar，随仓库存放；覆盖前先复制原 pools 再追加残片池）
VANILLA_CHESTS = ROOT / "vanilla" / "loot_tables" / "chests"

# 鲸歌残片：在哪些原版箱子战利品表里追加、每箱掉落概率
SHARD_TABLES = {
    "shipwreck_treasure": 0.5,
    "buried_treasure": 0.6,
    "underwater_ruin_big": 0.5,
    "underwater_ruin_small": 0.25,
}

# ---------------------------------------------------------------------------
# 基础写出工具
# ---------------------------------------------------------------------------


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(rel: str, obj) -> None:
    write_text(PACK / rel, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def fn(name: str, lines: list[str]) -> None:
    for line in lines:
        if not line.strip():
            continue
        if any(ch in line for ch in "\r\n"):
            raise ValueError(f"多行命令: {line!r}")
    write_text(PACK / f"data/{NS}/functions/{name}.mcfunction", "\n".join(lines) + "\n")


def j(obj) -> str:
    """紧凑 JSON（用于 tellraw / title 等命令参数，不能含裸空格）。"""
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def snbt_str(s: str) -> str:
    """SNBT 单引号字符串：转义反斜杠与单引号。"""
    return "'" + s.replace("\\", "\\\\").replace("'", "\\'") + "'"


def tell(raw: str) -> str:
    """把原始 JSON 文本包成 tellraw（raw 已是一段 JSON）。"""
    return raw


# ---------------------------------------------------------------------------
# 自定义物品（NBT 以物品 tag 为准；1.20.1 无组件语法）
# ---------------------------------------------------------------------------

# 潮痕材质包（0.3）：三件自定义物品用 CustomModelData 101/102/103 换图标。
# SHARD_MATCH 不带 CustomModelData：锻造/计数时兼容 0.2 旧世界里已经掉落的残片。
SHARD_CMD = 101
SHARD_TAG = f'{{whalefall:"shard",CustomModelData:{SHARD_CMD}}}'
SHARD_ITEM = f"minecraft:prismarine_crystals{SHARD_TAG}"
SHARD_MATCH = 'minecraft:prismarine_crystals{whalefall:"shard"}'
HORN_CMD = 102
HORN_TAG = '{whalefall:"horn"}'
HORN_ITEM = (
    f'minecraft:goat_horn{{whalefall:"horn",CustomModelData:{HORN_CMD},'
    'instrument:"minecraft:dream_goat_horn",display:{'
    f"Name:{snbt_str(j({'text': '鲸歌号角', 'color': 'aqua', 'bold': True, 'italic': False}))},"
    "Lore:["
    + ",".join(
        snbt_str(j({"text": t, "color": "gray", "italic": False}))
        for t in (
            "握住它，潜入深海（深海 / 冷水深海 / 冻洋深海 / 暖水深海）。",
            "输入 /trigger wf_blow，吹响它。",
        )
    )
    + "]}}"
)
HEART_CMD = 103
HEART_TAG = '{whalefall:"heart"}'
HEART_ITEM = (
    f'minecraft:heart_of_the_sea{{whalefall:"heart",CustomModelData:{HEART_CMD},display:{{'
    f"Name:{snbt_str(j({'text': '鲸灵之心', 'color': 'gold', 'bold': True, 'italic': False}))},"
    "Lore:["
    + ",".join(
        snbt_str(j({"text": t, "color": "gray", "italic": False}))
        for t in (
            "鲸灵沉回海沟前，留在你掌心的那一小片海。",
        )
    )
    + "]}}"
)

BOSS_NAME = "鲸灵"
BOSS_MAX_HP = 300.0
BOSS_NBT = (
    '{Tags:["wf_whale"],'
    f"CustomName:{snbt_str(j({'text': BOSS_NAME, 'color': 'aqua', 'bold': True}))},"
    "CustomNameVisible:1b,"
    f"Health:{BOSS_MAX_HP}f,"
    f'Attributes:[{{Name:"minecraft:generic.max_health",Base:{BOSS_MAX_HP}d}}],'
    "PersistenceRequired:1b}"
)


def shard_loot_pool(chance: float) -> dict:
    """追加到原版箱子战利品表的残片池：每箱按概率掉 1 枚带 NBT 的鲸歌残片。"""
    return {
        "rolls": 1,
        "bonus_rolls": 0,
        "conditions": [{"condition": "minecraft:random_chance", "chance": chance}],
        "entries": [
            {
                "type": "minecraft:item",
                "name": "minecraft:prismarine_crystals",
                "functions": [
                    {"function": "minecraft:set_nbt", "tag": SHARD_TAG},
                    {
                        "function": "minecraft:set_name",
                        "name": {"text": "鲸歌残片", "color": "aqua", "italic": False},
                    },
                    {
                        "function": "minecraft:set_lore",
                        "lore": [
                            {"text": "沉船、废墟与宝藏里，海留下的半句歌。", "color": "gray", "italic": False},
                            {"text": "集齐 4 枚，在背包中执行 /trigger wf_forge。", "color": "dark_aqua", "italic": False},
                        ],
                        "replace": True,
                    },
                ],
            }
        ],
    }


# ---------------------------------------------------------------------------
# 命格
# ---------------------------------------------------------------------------

FATES = {
    1: {
        "name": "潮生",
        "effects": [
            ("minecraft:water_breathing", 0),
            ("minecraft:dolphins_grace", 0),
            ("minecraft:weakness", 0),
        ],
        "desc": "祝福：水下呼吸 + 海豚的恩惠；代价：虚弱 I",
    },
    2: {
        "name": "夜潮",
        "effects": [
            ("minecraft:night_vision", 0),
            ("minecraft:hunger", 0),
        ],
        "desc": "祝福：夜视；代价：饥饿 I",
    },
    3: {
        "name": "盐骨",
        "effects": [
            ("minecraft:resistance", 0),
            ("minecraft:slowness", 0),
        ],
        "desc": "祝福：抗性提升 I；代价：缓慢 I",
    },
    4: {
        "name": "轻身",
        "effects": [
            ("minecraft:speed", 0),
            ("minecraft:jump_boost", 0),
            ("minecraft:weakness", 0),
        ],
        "desc": "祝福：速度 I + 跳跃提升 I；代价：虚弱 I",
    },
    5: {
        "name": "巨力",
        "effects": [
            ("minecraft:strength", 0),
            ("minecraft:slowness", 0),
        ],
        "desc": "祝福：力量 I；代价：缓慢 I",
    },
    6: {
        "name": "贪食",
        "effects": [
            ("minecraft:health_boost", 1),
            ("minecraft:saturation", 0),
            ("minecraft:slowness", 1),
        ],
        "desc": "祝福：生命提升 II + 饱和；代价：缓慢 II",
    },
    7: {
        "name": "暖潮",
        "effects": [
            ("minecraft:fire_resistance", 0),
            ("minecraft:luck", 0),
            ("minecraft:glowing", 0),
        ],
        "desc": "祝福：火焰抗性 + 幸运；代价：发光（怪物能看见你）",
    },
    8: {
        "name": "潜沙",
        "effects": [
            ("minecraft:slow_falling", 0),
            ("minecraft:haste", 0),
            ("minecraft:hunger", 0),
        ],
        "desc": "祝福：缓降 + 急迫 I；代价：饥饿 I",
    },
}

# 祝福概率链：前一个失败才判下一个，因此 chance = 1 / 剩余候选数，8 号兜底。
ROLL_CHANCES = {
    1: "0.125",
    2: "0.142857",
    3: "0.166667",
    4: "0.2",
    5: "0.25",
    6: "0.333333",
    7: "0.5",
}


# ---------------------------------------------------------------------------
# 文本
# ---------------------------------------------------------------------------

WELCOME = [
    {"text": "[鲸落] ", "color": "aqua", "bold": True},
    {"text": "欢迎来到这条海岸。点击 ", "color": "white"},
    {
        "text": "[落潮]",
        "color": "aqua",
        "bold": True,
        "clickEvent": {"action": "run_command", "value": "/trigger wf_tide"},
    },
    {"text": " 或输入 /trigger wf_tide；点击 ", "color": "white"},
    {
        "text": "[手记]",
        "color": "yellow",
        "bold": True,
        "clickEvent": {"action": "run_command", "value": "/trigger wf_help"},
    },
    {"text": " 重读规则。", "color": "white"},
]

WELCOME_HINT = [
    {"text": "[鲸落] ", "color": "aqua", "bold": True},
    {"text": "点击 ", "color": "white"},
    {
        "text": "[落潮]",
        "color": "aqua",
        "bold": True,
        "clickEvent": {"action": "run_command", "value": "/trigger wf_tide"},
    },
    {"text": " 换一条命（把家当留在回潮匣，只带左手物品）；输入 /trigger wf_help 可再看规则。", "color": "white"},
]


def build_book_pages() -> list[str]:
    pages = [
        {
            "text": (
                "海会记住每一世。\n\n"
                "你被冲上这条岸，是上一世落潮的终点，也是这一世的起点。\n\n"
                "身上的东西，生不带来，死不带去——除了你左手握紧的那一件。"
            )
        },
        [
            {"text": "【落潮】\n输入 /trigger wf_tide，或点击“落潮”。\n\n你会：\n"},
            {
                "text": "· 把家当留在原地（回潮匣）\n· 只带走左手物品\n· 被冲上远处的新海岸\n· 抽到新的命格\n· 得到鲸歌",
                "color": "gray",
            },
        ],
        [
            {"text": "【命格】\n每世随机一个：祝福与代价同在。\n\n【鲸歌】\n落潮时结算：基础 2 + 经验等级每 5 级 +1（至多 +6）+ 活满 1 天 +1。\n\n", "color": "gray"},
            {"text": "累计 3 / 8 / 15 点亮永久祝福。", "color": "aqua"},
        ],
        [
            {"text": "【鲸歌残片】\n沉船宝藏、海底废墟、埋藏宝藏的箱子里，偶尔夹着一枚发光的蓝晶体——鲸歌残片。\n\n", "color": "gray"},
            {"text": "集齐 4 枚，在背包里输入 /trigger wf_forge，铸成【鲸歌号角】。", "color": "aqua"},
        ],
        [
            {"text": "【鲸灵】\n握住号角，潜入深海（深海 / 冷水深海 / 冻洋深海 / 暖水深海）。\n输入 /trigger wf_blow，吹响它。\n\n", "color": "gray"},
            {"text": "鲸灵自海沟升起。击败它，海会给你两个回答：留下，或再落潮一次。", "color": "gold"},
        ],
        [
            {"text": "【给你的话】\n第一次，建议先活过一晚，攒点经验，再找片开阔的岸落潮。\n\n"},
            {"text": "别担心丢东西：回潮匣就在你落潮的地方，恢复罗盘会指向你最后倒下之处。", "color": "gold"},
            {"text": "\n\n——去吧，看看这一世你会是谁。"},
        ],
    ]
    out: list[str] = []
    for page in pages:
        if isinstance(page, dict):
            out.append(json.dumps(page, ensure_ascii=False, separators=(",", ":")))
        else:
            out.append(json.dumps(page, ensure_ascii=False, separators=(",", ":")))
    return out


def book_nbt() -> str:
    pages = build_book_pages()
    pages_nbt = "[" + ",".join(snbt_str(p) for p in pages) + "]"
    return (
        "{"
        f"title:{snbt_str('潮汐手记')},"
        f"author:{snbt_str('鲸落')},"
        f"pages:{pages_nbt},"
        "resolved:1b,"
        "generation:0"
        "}"
    )


# ---------------------------------------------------------------------------
# 构建
# ---------------------------------------------------------------------------


def build() -> None:
    if PACK.exists():
        shutil.rmtree(PACK)
    PACK.mkdir(parents=True)

    write_json(
        "pack.mcmeta",
        {
            "pack": {
                "pack_format": 15,
                "description": f"鲸落 Whale Fall v{VERSION} · 换命与鲸灵",
            }
        },
    )

    # ---- 标签 ----
    write_json("data/minecraft/tags/functions/load.json", {"values": [f"{NS}:load"]})
    write_json("data/minecraft/tags/functions/tick.json", {"values": [f"{NS}:tick"]})

    # ---- 进度：首次进服 ----
    write_json(
        f"data/{NS}/advancements/on_join.json",
        {
            "criteria": {"joined": {"trigger": "minecraft:tick"}},
            "rewards": {"function": f"{NS}:join"},
        },
    )

    # ---- 原版箱子战利品表覆盖：原 pools + 残片池 ----
    for table_name, chance in SHARD_TABLES.items():
        vanilla = json.loads((VANILLA_CHESTS / f"{table_name}.json").read_text(encoding="utf-8"))
        vanilla["pools"].append(shard_loot_pool(chance))
        write_json(f"data/minecraft/loot_tables/chests/{table_name}.json", vanilla)

    # ---- 谓词：主手是否握着鲸歌号角 ----
    write_json(
        f"data/{NS}/predicates/holding_horn.json",
        {
            "condition": "minecraft:entity_properties",
            "entity": "this",
            "predicate": {
                "equipment": {
                    "mainhand": {
                        "items": ["minecraft:goat_horn"],
                        "nbt": HORN_TAG,
                    }
                }
            },
        },
    )

    # ---- 谓词：命格抽取（概率链，总和=1） ----
    for idx, chance in ROLL_CHANCES.items():
        write_json(
            f"data/{NS}/predicates/roll/f{idx}.json",
            {"condition": "minecraft:random_chance", "chance": float(chance)},
        )

    # ---- load ----
    fn(
        "load",
        [
            "scoreboard objectives add wf_tide trigger",
            "scoreboard objectives add wf_help trigger",
            "scoreboard objectives add wf_song dummy",
            "scoreboard objectives add wf_lives dummy",
            "scoreboard objectives add wf_fate dummy",
            "scoreboard objectives add wf_pend dummy",
            "scoreboard objectives add wf_hp dummy",
            "scoreboard objectives add wf_state dummy",
            "scoreboard objectives add wf_tmp dummy",
            "scoreboard objectives add wf_const dummy",
            "scoreboard objectives add wf_life_ticks dummy",
            "scoreboard objectives add wf_unlock dummy",
            "scoreboard objectives add wf_gain dummy",
            "scoreboard objectives add wf_deaths deathCount",
            "scoreboard objectives add wf_lvl level",
            "scoreboard objectives add wf_forge trigger",
            "scoreboard objectives add wf_blow trigger",
            "scoreboard objectives add wf_stay trigger",
            "scoreboard objectives add wf_again trigger",
            "scoreboard objectives add wf_kills dummy",
            "scoreboard objectives add wf_ending dummy",
            "scoreboard objectives add wf_bless dummy",
            "scoreboard objectives add wf_fid dummy",
            "scoreboard objectives add wf_boss_hp dummy",
            'scoreboard objectives add wf_show dummy {"text":"鲸落 · Whale Fall","color":"aqua"}',
            "scoreboard players add #lock wf_state 0",
            "scoreboard players add #dir wf_state 0",
            "scoreboard players add #boss wf_state 0",
            "scoreboard players add #boss wf_fid 0",
            "scoreboard players add #now wf_tmp 0",
            "scoreboard players set #c5 wf_const 5",
            "scoreboard players set #c300 wf_const 300",
            "scoreboard players add #hp wf_boss_hp 0",
            "scoreboard players add #pct wf_boss_hp 0",
            "bossbar add wf:whale {\"text\":\"鲸灵\",\"color\":\"aqua\"}",
            "bossbar set wf:whale color blue",
            "bossbar set wf:whale style notched_10",
            "bossbar set wf:whale max 100",
            "bossbar set wf:whale value 100",
            "bossbar set wf:whale visible false",
            "scoreboard objectives setdisplay sidebar wf_show",
            "execute as @a run scoreboard players enable @s wf_tide",
            "execute as @a run scoreboard players enable @s wf_help",
            "execute as @a run scoreboard players enable @s wf_forge",
            "execute as @a run scoreboard players enable @s wf_blow",
        ],
    )

    # ---- tick ----
    fn(
        "tick",
        [
            "scoreboard players add @a wf_life_ticks 1",
            "execute as @a[scores={wf_deaths=1..}] run function wf:life/reset",
            "execute as @a[scores={wf_tide=1..}] run function wf:ritual/request",
            "execute as @a[scores={wf_help=1..}] run function wf:guide/give",
            "execute as @a[scores={wf_forge=1..}] at @s run function wf:forge/request",
            "execute as @a[scores={wf_blow=1..}] at @s run function wf:blow/request",
            "execute as @a[scores={wf_pend=1..}] store result score @s wf_hp run data get entity @s Health 1000",
            "execute as @a[scores={wf_pend=1..,wf_hp=1..}] run function wf:ritual/after_respawn",
            "execute as @a[scores={wf_stay=1..}] at @s run function wf:ending/stay",
            "execute as @a[scores={wf_again=1..}] at @s run function wf:ending/again",
            # 鲸灵战：Boss 所在区块由 forceload 保持加载，所以「加载区内找不到实体」才等于真死；
            # 只给与本次战斗编号（wf_fid == #boss wf_fid）一致的在线战斗者发奖，否则走 win_nobody。
            "execute if score #boss wf_state matches 1 unless entity @e[type=minecraft:elder_guardian,tag=wf_whale] as @a[tag=wf_fighter] if score @s wf_fid = #boss wf_fid at @s run function wf:boss/win",
            "execute if score #boss wf_state matches 1 unless entity @e[type=minecraft:elder_guardian,tag=wf_whale] run function wf:boss/win_nobody",
            # 刷新血条（300 血 → 0..100 分 10 段）；战斗中每 tick 刷新可见玩家列表，后进者也能看到条
            "execute if score #boss wf_state matches 1 store result score #hp wf_boss_hp run data get entity @e[type=minecraft:elder_guardian,tag=wf_whale,limit=1] Health 100",
            "execute if score #boss wf_state matches 1 run scoreboard players operation #pct wf_boss_hp = #hp wf_boss_hp",
            "execute if score #boss wf_state matches 1 run scoreboard players operation #pct wf_boss_hp /= #c300 wf_const",
            "execute if score #boss wf_state matches 1 store result bossbar wf:whale value run scoreboard players get #pct wf_boss_hp",
            "execute if score #boss wf_state matches 1 run bossbar set wf:whale players @a",
            "execute if score #boss wf_state matches 1 as @a[tag=wf_fighter] run effect clear @s minecraft:mining_fatigue",
            # 战斗结束后的清理：撤销战场 forceload、删标记；清理过期战斗者标签（离线残留/旧编号）
            "execute if score #boss wf_state matches 0 at @e[type=minecraft:marker,tag=wf_force] run forceload remove ~-32 ~-32 ~32 ~32",
            "execute if score #boss wf_state matches 0 if entity @e[type=minecraft:marker,tag=wf_force] run kill @e[type=minecraft:marker,tag=wf_force]",
            "execute as @a[tag=wf_fighter] unless score #boss wf_state matches 1 run tag @s remove wf_fighter",
            "execute as @a[tag=wf_fighter] unless score @s wf_fid = #boss wf_fid run tag @s remove wf_fighter",
        ],
    )

    # ---- join（首次进服） ----
    fn(
        "join",
        [
            "scoreboard players add @s wf_song 0",
            "scoreboard players add @s wf_lives 0",
            "scoreboard players add @s wf_fate 0",
            "scoreboard players add @s wf_pend 0",
            "scoreboard players add @s wf_life_ticks 0",
            "scoreboard players add @s wf_unlock 0",
            "scoreboard players add @s wf_gain 0",
            "scoreboard players add @s wf_kills 0",
            "scoreboard players add @s wf_ending 0",
            "scoreboard players add @s wf_bless 0",
            "function wf:fate/draw",
            *[f"execute if score @s wf_fate matches {i} run function wf:fate/apply_{i}" for i in range(1, 9)],
            "function wf:fate/announce",
            "function wf:guide/give",
            "scoreboard players enable @s wf_tide",
            "scoreboard players enable @s wf_forge",
            "scoreboard players enable @s wf_blow",
            "give @s minecraft:bread 4",
            "function wf:ui/update",
        ],
    )

    # ---- life ----
    fn(
        "life/reset",
        [
            "scoreboard players set @s wf_deaths 0",
            "scoreboard players set @s wf_life_ticks 0",
        ],
    )

    # ---- guide ----
    fn("give_book", [f"give @s minecraft:written_book{book_nbt()} 1"])
    fn(
        "guide/give",
        [
            "scoreboard players set @s wf_help 0",
            "scoreboard players enable @s wf_help",
            "function wf:give_book",
            f"tellraw @s {j(WELCOME_HINT)}",
        ],
    )
    fn("guide/welcome", [f"tellraw @s {j(WELCOME)}"])

    # ---- ritual ----
    fn(
        "ritual/request",
        [
            "scoreboard players set @s wf_tide 0",
            "scoreboard players enable @s wf_tide",
            'execute unless dimension minecraft:overworld run tellraw @s {"text":"[鲸落] 只能在主世界的岸上落潮。","color":"red"}',
            'execute if dimension minecraft:overworld if score #lock wf_state matches 1 run tellraw @s {"text":"[鲸落] 潮水还在送你去新岸，稍等片刻。","color":"red"}',
            "execute if dimension minecraft:overworld if score #lock wf_state matches 0 at @s run function wf:ritual/begin",
        ],
    )
    fn(
        "ritual/begin",
        [
            'execute unless block ~ ~ ~ minecraft:air unless block ~ ~ ~ minecraft:water run tellraw @s {"text":"[鲸落] 请站在开阔处（脚下需是空气或水）再落潮。","color":"red"}',
            'execute unless block ~ ~1 ~ minecraft:air unless block ~ ~1 ~ minecraft:water run tellraw @s {"text":"[鲸落] 头顶需要是空气或水（不要站在低矮的洞穴里落潮）。","color":"red"}',
        ]
        + [
            f"execute if block ~ ~ ~ minecraft:{foot} if block ~ ~1 ~ minecraft:{head} run function wf:ritual/do"
            for foot in ("air", "water")
            for head in ("air", "water")
        ],
    )

    do_lines: list[str] = [
        "scoreboard players set #lock wf_state 1",
        "scoreboard players set @s wf_pend 1",
        "scoreboard players add @s wf_lives 1",
        # 鲸歌计算：2 + min(6, level // 5) + (life_ticks >= 24000 ? 1 : 0)
        "scoreboard players set #g wf_tmp 2",
        "scoreboard players operation #l wf_tmp = @s wf_lvl",
        "scoreboard players operation #l wf_tmp /= #c5 wf_const",
        "execute if score #l wf_tmp matches 7.. run scoreboard players set #l wf_tmp 6",
        "scoreboard players operation #g wf_tmp += #l wf_tmp",
        "execute if score @s wf_life_ticks matches 24000.. run scoreboard players add #g wf_tmp 1",
        "scoreboard players operation @s wf_gain = #g wf_tmp",
        "scoreboard players operation @s wf_song += #g wf_tmp",
        # 原地立碑：脚下木桶（快捷栏 9 + 护甲 4），头顶箱子（主背包 27）
        "setblock ~ ~ ~ minecraft:barrel[facing=up]",
        "setblock ~ ~1 ~ minecraft:chest[facing=south]",
        *[f"item replace block ~ ~ ~ container.{i} from entity @s hotbar.{i}" for i in range(9)],
        "item replace block ~ ~ ~ container.9 from entity @s armor.head",
        "item replace block ~ ~ ~ container.10 from entity @s armor.chest",
        "item replace block ~ ~ ~ container.11 from entity @s armor.legs",
        "item replace block ~ ~ ~ container.12 from entity @s armor.feet",
        *[f"item replace block ~ ~1 ~ container.{i} from entity @s inventory.{i}" for i in range(27)],
        # 只留左手：清空其余随身物品（/item 里 hotbar.* 与 inventory.* 是两套槽位，都要清）
        *[f"item replace entity @s hotbar.{i} with air" for i in range(9)],
        *[f"item replace entity @s inventory.{i} with air" for i in range(27)],
        "item replace entity @s armor.head with air",
        "item replace entity @s armor.chest with air",
        "item replace entity @s armor.legs with air",
        "item replace entity @s armor.feet with air",
        # 确定性新岸：四方向循环偏移 900 格，只改出生点不改玩家位置
        # y 固定 310（主世界地表之上必为空气，否则 /spawnpoint 落在实心方块里会失效并回退到世界出生点）
        # 重生后 after_respawn 用小半径 spreadplayers 贴地纠偏，清掉落点头/脚植被，再重设出生点到安全落点
        # 玩家原地死在旧岸：死亡地点=回潮匣位置（恢复罗盘指向它），重生地点=新岸
        "scoreboard players add #dir wf_state 1",
        "execute if score #dir wf_state matches 4.. run scoreboard players set #dir wf_state 0",
        "execute if score #dir wf_state matches 0 positioned ~900 310 ~ run spawnpoint @s ~ ~ ~ 0",
        "execute if score #dir wf_state matches 1 positioned ~ 310 ~900 run spawnpoint @s ~ ~ ~ 0",
        "execute if score #dir wf_state matches 2 positioned ~-900 310 ~ run spawnpoint @s ~ ~ ~ 0",
        "execute if score #dir wf_state matches 3 positioned ~ 310 ~-900 run spawnpoint @s ~ ~ ~ 0",
        "gamerule keepInventory true",
        # 抽命格
        "function wf:fate/draw",
        # 临终字幕与音效
        "title @s times 10 50 20",
        'title @s title {"text":"落潮","color":"aqua","bold":true}',
        'title @s subtitle {"text":"旧的我沉入海底，新的我随潮而上。","color":"gray"}',
        "playsound minecraft:entity.player.levelup master @s ~ ~ ~ 1 0.6",
        "kill @s",
    ]
    fn("ritual/do", do_lines)

    after: list[str] = [
        "scoreboard players set @s wf_pend 0",
        "scoreboard players set #lock wf_state 0",
        # 结束“保留左手”窗口，并把经验归零（模拟普通死亡的等级清零）
        "gamerule keepInventory false",
        "experience set @s 0 levels",
        "experience set @s 0 points",
        "scoreboard players set @s wf_life_ticks 0",
        # 重生后小半径贴地纠偏（≤2×2 区块，不会像大范围 spreadplayers 那样卡服），并把出生点收敛到安全落点
        "execute at @s run spreadplayers ~ ~ 0 16 false @s",
        # spreadplayers 贴地时可能把玩家放进草丛/花/雪层（脚头非空气），会让下一次 /trigger wf_tide 被“请站在开阔处”拒绝
        # 落点两格清成空气，保证新岸起点总是可再次落潮；仅改新落点，不碰回潮匣与旧岸
        "execute at @s run fill ~ ~ ~ ~ ~1 ~ air",
        "execute at @s run spawnpoint @s ~ ~ ~ 0",
        # 清掉上一世命格效果，再挂新命格
        "effect clear @s",
        *[f"execute if score @s wf_fate matches {i} run function wf:fate/apply_{i}" for i in range(1, 9)],
        # 永久解锁效果
        "execute if score @s wf_song matches 3.. run effect give @s minecraft:health_boost infinite 0 true",
        "execute if score @s wf_song matches 8.. run effect give @s minecraft:water_breathing infinite 0 true",
        "execute if score @s wf_song matches 15.. run effect give @s minecraft:speed infinite 0 true",
        # 结局「留下」的鲸灵祝福跨世保留（独立标记，之后改选「再落潮一次」也不会丢）
        "execute if score @s wf_bless matches 1 run effect give @s minecraft:conduit_power infinite 0 true",
        "function wf:unlock/announce",
        "give @s minecraft:recovery_compass 1",
        f"tellraw @s {j([{'text': '[鲸落] ', 'color': 'aqua', 'bold': True}, {'text': '你被冲上了新的海岸。左手之物仍在；家当留在回潮匣，恢复罗盘指向它。', 'color': 'white'}])}",
        f"tellraw @s {j([{'text': '[鲸歌] ', 'color': 'aqua', 'bold': True}, {'text': '本次 +', 'color': 'white'}, {'score': {'name': '@s', 'objective': 'wf_gain'}, 'color': 'yellow'}, {'text': '　累计 ', 'color': 'white'}, {'score': {'name': '@s', 'objective': 'wf_song'}, 'color': 'yellow'}, {'text': '　轮回 ', 'color': 'white'}, {'score': {'name': '@s', 'objective': 'wf_lives'}, 'color': 'yellow'}])}",
        "function wf:fate/announce",
        "function wf:ui/update",
        "playsound minecraft:block.conduit.activate master @s ~ ~ ~ 1 1",
    ]
    fn("ritual/after_respawn", after)

    # ---- 命格 ----
    fn(
        "fate/draw",
        [
            "scoreboard players set @s wf_fate 0",
            *[
                f"execute if score @s wf_fate matches 0 if predicate {NS}:roll/f{i} run scoreboard players set @s wf_fate {i}"
                for i in range(1, 8)
            ],
            "execute if score @s wf_fate matches 0 run scoreboard players set @s wf_fate 8",
        ],
    )
    for i, info in FATES.items():
        fn(
            f"fate/apply_{i}",
            [f"effect give @s {effect} infinite {amp} true" for effect, amp in info["effects"]],
        )
        fn(
            f"fate/name_{i}",
            [
                "title @s times 10 50 20",
                f"title @s title {j({'text': info['name'], 'color': 'aqua', 'bold': True})}",
                f"title @s subtitle {j({'text': info['desc'], 'color': 'gray'})}",
                f"tellraw @s {j([{'text': '[命格] ', 'color': 'gold'}, {'text': info['name'], 'color': 'aqua', 'bold': True}, {'text': ' — ' + info['desc'], 'color': 'gray'}])}",
            ],
        )
    fn(
        "fate/announce",
        [f"execute if score @s wf_fate matches {i} run function wf:fate/name_{i}" for i in range(1, 9)],
    )

    # ---- 永久解锁 ----
    fn(
        "unlock/announce",
        [
            "execute if score @s wf_song matches 3.. unless score @s wf_unlock matches 1.. run function wf:unlock/tier1",
            "execute if score @s wf_song matches 8.. unless score @s wf_unlock matches 2.. run function wf:unlock/tier2",
            "execute if score @s wf_song matches 15.. unless score @s wf_unlock matches 3.. run function wf:unlock/tier3",
            "execute if score @s wf_song matches 25.. unless score @s wf_unlock matches 4.. run function wf:unlock/tier4",
        ],
    )
    tiers = {
        1: ("记忆的潮汐 I", "永久生命提升 I", "您听见了鲸歌，记起如何多承受一口潮水。"),
        2: ("肺的记忆", "永久水下呼吸", "海不再呛你。它开始认得你了。"),
        3: ("归潮者之足", "永久速度 I", "潮水的节奏留在你的脚上。"),
        4: (
            "鲸歌的呼唤",
            "终局线索 · 鲸歌号角",
            "你听见了深海里巨鲸的呼唤……集齐 4 枚鲸歌残片（沉船、海底废墟、埋藏宝藏），用 /trigger wf_forge 铸成鲸歌号角，去深海吹响它。",
        ),
    }
    for t, (title, grant, line) in tiers.items():
        fn(
            f"unlock/tier{t}",
            [
                f"scoreboard players set @s wf_unlock {t}",
                f"tellraw @s {j([{'text': '[鲸歌] ', 'color': 'aqua', 'bold': True}, {'text': '解锁 ', 'color': 'gold'}, {'text': title, 'color': 'yellow', 'bold': True}, {'text': '（' + grant + '）', 'color': 'gray'}])}",
                f"tellraw @s {j({'text': line, 'color': 'gray', 'italic': True})}",
                "playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 1",
            ],
        )

    # ---- 终局（0.2）：残片 → 号角 → 鲸灵 → 结局 ----
    fn(
        "forge/request",
        [
            "scoreboard players set @s wf_forge 0",
            "scoreboard players enable @s wf_forge",
            # clear 计数在 0 匹配时命令失败、store 不会写入，所以先把 wf_tmp 清零
            "scoreboard players set @s wf_tmp 0",
            f"execute store result score @s wf_tmp run clear @s {SHARD_MATCH} 0",
            "execute if score @s wf_tmp matches 4.. run function wf:forge/do",
            "execute if score @s wf_tmp matches ..3 run function wf:forge/lack",
        ],
    )
    fn(
        "forge/lack",
        [
            f"tellraw @s {j([{'text': '[鲸落] ', 'color': 'aqua', 'bold': True}, {'text': '还差一些：你背包里有 ', 'color': 'white'}, {'score': {'name': '@s', 'objective': 'wf_tmp'}, 'color': 'yellow'}, {'text': ' / 4 枚鲸歌残片。去沉船、海底废墟、埋藏宝藏的箱子里找找。', 'color': 'white'}])}",
        ],
    )
    fn(
        "forge/do",
        [
            f"clear @s {SHARD_MATCH} 4",
            f"give @s {HORN_ITEM} 1",
            f"tellraw @s {j([{'text': '[鲸歌号角] ', 'color': 'aqua', 'bold': True}, {'text': '4 枚残片合而为一，号角在你手中发烫。握住它，潜入深海，输入 ', 'color': 'white'}, {'text': '/trigger wf_blow', 'color': 'yellow'}, {'text': ' 吹响它。', 'color': 'white'}])}",
            "title @s times 10 50 20",
            'title @s title {"text":"鲸歌号角","color":"aqua","bold":true}',
            'title @s subtitle {"text":"海的另一半歌，在你手里。","color":"gray"}',
            "playsound minecraft:block.anvil.use master @s ~ ~ ~ 1 0.8",
        ],
    )
    fn(
        "blow/request",
        [
            "scoreboard players set @s wf_blow 0",
            "scoreboard players enable @s wf_blow",
            'execute unless dimension minecraft:overworld run tellraw @s {"text":"[鲸歌号角] 只能在主世界的深海里吹响。","color":"red"}',
            'execute if dimension minecraft:overworld unless predicate wf:holding_horn run tellraw @s {"text":"[鲸歌号角] 你需要把鲸歌号角握在主手里再吹响。","color":"red"}',
            'execute if dimension minecraft:overworld if predicate wf:holding_horn unless biome ~ ~ ~ #minecraft:is_deep_ocean run tellraw @s {"text":"[鲸歌号角] 这里的水太浅。去找深海（深海 / 冷水深海 / 冻洋深海 / 暖水深海）。","color":"red"}',
            'execute if dimension minecraft:overworld if predicate wf:holding_horn if biome ~ ~ ~ #minecraft:is_deep_ocean if score #boss wf_state matches 1 run tellraw @s {"text":"[鲸落] 鲸灵已经在现世了。","color":"red"}',
            "execute if dimension minecraft:overworld if predicate wf:holding_horn if biome ~ ~ ~ #minecraft:is_deep_ocean if score #boss wf_state matches 0 run function wf:boss/spawn",
        ],
    )
    fn(
        "boss/spawn",
        [
            "scoreboard players set #boss wf_state 1",
            # 战斗编号 +1：只有本场战斗者（编号一致）能领奖，离线残留的旧标签不会蹭到下一场
            "scoreboard players add #boss wf_fid 1",
            "tag @a remove wf_fighter",
            "tag @s add wf_fighter",
            "scoreboard players operation @s wf_fid = #boss wf_fid",
            # 5×5 区块临时强制加载：防止走远后 Boss 区块卸载被误判为已击杀；标记实体记录战场位置用于战后撤销
            "execute at @s run forceload add ~-32 ~-32 ~32 ~32",
            "execute at @s run summon minecraft:marker ~ ~ ~ {Tags:[\"wf_force\"]}",
            f"execute at @s run summon minecraft:elder_guardian ~ ~ ~ {BOSS_NBT}",
            "bossbar set wf:whale players @a",
            "bossbar set wf:whale value 100",
            "bossbar set wf:whale visible true",
            "title @s times 10 60 20",
            'title @s title {"text":"鲸灵","color":"aqua","bold":true}',
            'title @s subtitle {"text":"深海之下，有什么醒了。","color":"gray"}',
            f"tellraw @a {j([{'text': '[鲸落] ', 'color': 'aqua', 'bold': True}, {'selector': '@s', 'color': 'yellow'}, {'text': ' 在深海吹响了鲸歌号角——鲸灵自海沟升起！', 'color': 'white'}])}",
            "playsound minecraft:entity.ender_dragon.growl hostile @a ~ ~ ~ 1 0.5",
        ],
    )
    fn(
        "boss/win",
        [
            "scoreboard players set #boss wf_state 0",
            "bossbar set wf:whale visible false",
            "tag @s remove wf_fighter",
            "scoreboard players set @s wf_fid 0",
            "scoreboard players add @s wf_kills 1",
            "scoreboard players set @s wf_ending 0",
            "scoreboard players add @s wf_song 3",
            "scoreboard players set @s wf_gain 3",
            f"give @s {HEART_ITEM} 1",
            "title @s times 10 80 30",
            'title @s title {"text":"鲸灵归海","color":"aqua","bold":true}',
            'title @s subtitle {"text":"它的歌，有一半留在了你心里。","color":"gray"}',
            f"tellraw @s {j([{'text': '[鲸落] ', 'color': 'aqua', 'bold': True}, {'text': '鲸灵沉回海沟，留下【鲸灵之心】与 +3 鲸歌。', 'color': 'white'}])}",
            f"tellraw @s {j([{'text': '[结局] ', 'color': 'gold', 'bold': True}, {'text': '海在等你的回答：', 'color': 'white'}, {'text': '[ 留下 ]', 'color': 'green', 'bold': True, 'clickEvent': {'action': 'run_command', 'value': '/trigger wf_stay'}}, {'text': ' 或 ', 'color': 'white'}, {'text': '[ 再落潮一次 ]', 'color': 'aqua', 'bold': True, 'clickEvent': {'action': 'run_command', 'value': '/trigger wf_again'}}])}",
            "scoreboard players enable @s wf_stay",
            "scoreboard players enable @s wf_again",
            "function wf:unlock/announce",
            "function wf:ui/update",
            "playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 1",
        ],
    )
    fn(
        "boss/win_nobody",
        [
            "scoreboard players set #boss wf_state 0",
            "bossbar set wf:whale visible false",
            "tag @a remove wf_fighter",
            f"tellraw @a {j({'text': '[鲸落] 鲸灵的歌声散去，深海恢复了平静。', 'color': 'gray'})}",
        ],
    )
    chosen_msg = j([{'text': '[鲸落] ', 'color': 'aqua', 'bold': True}, {'text': '这一次的结局已经选过了；等下一次鲸灵胜利后再选。', 'color': 'gray'}])
    fn(
        "ending/stay",
        [
            "scoreboard players set @s wf_stay 0",
            f"execute if score @s wf_ending matches 1.. run tellraw @s {chosen_msg}",
            "execute if score @s wf_ending matches 0 run function wf:ending/stay_do",
        ],
    )
    fn(
        "ending/stay_do",
        [
            "scoreboard players set @s wf_ending 1",
            "scoreboard players set @s wf_bless 1",
            "title @s times 10 80 30",
            'title @s title {"text":"留下","color":"green","bold":true}',
            'title @s subtitle {"text":"你选择留在这条海岸。","color":"gray"}',
            f"tellraw @s {j([{'text': '[鲸落] ', 'color': 'aqua', 'bold': True}, {'text': '你选择留下。鲸灵的歌沉进你的呼吸里——从此深海不再拒绝你（永久潮涌能量，落潮后仍保留）。', 'color': 'white'}])}",
            "effect give @s minecraft:conduit_power infinite 0 true",
            "playsound minecraft:block.conduit.activate master @s ~ ~ ~ 1 0.8",
        ],
    )
    fn(
        "ending/again",
        [
            "scoreboard players set @s wf_again 0",
            # 校验失败时保留可重试：重启用 trigger，玩家换到开阔处还能再选
            "scoreboard players enable @s wf_again",
            f"execute if score @s wf_ending matches 1.. run tellraw @s {chosen_msg}",
            "execute if score @s wf_ending matches 0 run function wf:ending/again_do",
        ],
    )
    fn(
        "ending/again_do",
        [
            'execute unless dimension minecraft:overworld run tellraw @s {"text":"[鲸落] 再落潮只能在主世界的岸上开始。","color":"red"}',
            'execute if dimension minecraft:overworld if score #lock wf_state matches 1 run tellraw @s {"text":"[鲸落] 潮水还在送你去新岸，稍等片刻。","color":"red"}',
            'execute if dimension minecraft:overworld if score #lock wf_state matches 0 unless block ~ ~ ~ minecraft:air unless block ~ ~ ~ minecraft:water run tellraw @s {"text":"[鲸落] 请站在开阔处（脚下需是空气或水）再落潮。","color":"red"}',
            'execute if dimension minecraft:overworld if score #lock wf_state matches 0 unless block ~ ~1 ~ minecraft:air unless block ~ ~1 ~ minecraft:water run tellraw @s {"text":"[鲸落] 头顶需要是空气或水（不要站在低矮的洞穴里落潮）。","color":"red"}',
        ]
        + [
            f"execute if dimension minecraft:overworld if score #lock wf_state matches 0 if block ~ ~ ~ minecraft:{foot} if block ~ ~1 ~ minecraft:{head} run function wf:ending/again_start"
            for foot in ("air", "water")
            for head in ("air", "water")
        ],
    )
    fn(
        "ending/again_start",
        [
            "scoreboard players set @s wf_ending 2",
            f"tellraw @s {j([{'text': '[鲸落] ', 'color': 'aqua', 'bold': True}, {'text': '你选择再落潮一次。海应了一声——+5 鲸歌。', 'color': 'white'}])}",
            "scoreboard players add @s wf_song 5",
            "function wf:ui/update",
            # 位置/维度/锁已在上游校验，与 /trigger wf_tide 走同一套 ritual/begin（含开阔处复核）
            "function wf:ritual/begin",
        ],
    )

    # ---- UI ----
    fn(
        "ui/update",
        [
            "scoreboard players operation §a鲸歌 wf_show = @s wf_song",
            "scoreboard players operation §b轮回 wf_show = @s wf_lives",
            "scoreboard players operation §c鲸灵 wf_show = @s wf_kills",
        ],
    )

    # 欢迎语：join 里通过 guide/give 给了提示；首次进服再加一条完整欢迎
    # （把完整欢迎并入 join 末尾，避免额外函数）
    join_path = PACK / f"data/{NS}/functions/join.mcfunction"
    join_text = join_path.read_text(encoding="utf-8")
    join_text += f"tellraw @s {j(WELCOME)}\n"
    join_path.write_text(join_text, encoding="utf-8", newline="\n")

    write_text(
        PACK / "README.md",
        f"""# 鲸落 Whale Fall 数据包 v{VERSION}

由 `projects/whalefall/tools/build.py` 生成，勿手改。

## 是什么
每次死亡就是一次「落潮」：旧岸留下回潮匣（木桶=快捷栏+护甲、箱子=主背包），只带左手物品，
被冲上 900 格之外的新岸，抽到新的命格（8 种，祝福与代价同在），按等级/存活天数结算鲸歌。
鲸歌累积解锁永久祝福（3 / 8 / 15 / 25）。

## 0.3 潮痕：资源包与落点
- 三件终局物品的 NBT 追加 `CustomModelData`：鲸歌残片 101、鲸歌号角 102、鲸灵之心 103；配合配套资源包（`whalefall-<版本>-tide-skins.zip`，pack_format 15）显示专属图标
- 资源包随整理包（.mrpack）的 `overrides/resourcepacks/` 分发；只装数据包时需单独安装资源包，并在「选项 → 资源包」中启用
- 落潮重生贴地后，清除落点脚部与头部的草、蕨等可替换植被，避免 `spreadplayers` 落在高草中导致下一次落潮被拒绝
- 0.3 仍以数据包规则为核心；0.2 的终局流程与数值不变

## 0.2 终局：鲸落
- 鲸歌残片：追加到 4 张原版箱子战利品表（沉船宝藏 50%、埋藏宝藏 60%、海底废墟大 50%、海底废墟小 25%）
- `/trigger wf_forge`：背包 ≥4 枚残片 → 消耗 4 枚，铸成【鲸歌号角】（山羊角，梦之歌音色）
- `/trigger wf_blow`：主世界 + 主手握着号角 + 站在 #minecraft:is_deep_ocean → 召唤【鲸灵】（远古守卫者，300 血，Boss 条）
- 击败鲸灵：获得【鲸灵之心】+3 鲸歌，出现结局二选一（每场胜利只能选一次）
  - 留下（`/trigger wf_stay`）：永久潮涌能量（跨世保留）
  - 再落潮一次（`/trigger wf_again`）：校验主世界 / 无落潮占用 / 脚下头顶开阔后，+5 鲸歌并立刻落潮；不满足时提示原因且不消耗本次选择

## 命令
- `/trigger wf_tide` — 落潮（主世界、脚下与头顶都是空气或水；同服同时只允许一场）
- `/trigger wf_help` — 重发规则提示与《潮汐手记》
- `/trigger wf_forge` — 用 4 枚鲸歌残片铸号角
- `/trigger wf_blow` — 在深海吹响号角
- `/trigger wf_stay` / `/trigger wf_again` — 鲸灵战后的结局选择（胜利时才会启用）

## 安装
把 `pack/` 整体放到存档 `datapacks/whalefall/`，`/reload` 或首次加载即可。
首次进服会收到《潮汐手记》与面包。落潮瞬间临时打开 `keepInventory`，重生后还原为 false。
使用潮痕材质包时，另装 `whalefall-<版本>-tide-skins.zip` 到 `resourcepacks/` 或直接使用 `.mrpack`（已含于 `overrides/resourcepacks/`），并在「选项 → 资源包」启用。

## 验证
- 0.1：E2E 38/38 PASS（forge 1.20.1-47.3.1），证据 `projects/whalefall/evidence/2026-12-31/`
- 0.2：E2E 67/67 PASS，证据 `projects/whalefall/evidence/2027-01-01/`
- 0.3：E2E 67/67 PASS（含 101/102/103 三件物品的 CMD 校验）；静态 14/14、资源包 10/10；证据 `projects/whalefall/evidence/2027-01-02/`
- 资源包图标在真实客户端中的显示效果尚未人工验证；E2E 只验证了物品 NBT 的 CMD 值

## 设计要点
- 新岸 = 四方向轮流偏移 900 格；出生点先设在 y=310 空气处，重生后 spreadplayers 贴地纠偏，并清掉落点脚部/头部的可替换植被（高草曾导致占位检查失败）
- 玩家原地死在旧岸：死亡地点 = 回潮匣位置，恢复罗盘指向回潮匣
- 只保留左手之物；回潮匣 = 脚下木桶（快捷栏 9 + 护甲 4）+ 头顶箱子（主背包 27）
- 鲸歌号角：1.20.1 的山羊角乐器是内置注册表（不能由数据包新增），故用原版 dream_goat_horn 音色 + `whalefall:"horn"` NBT 标记；吹响用 `/trigger wf_blow`（山羊角使用不触发 using_item 进度）
- 鲸灵 = 带 `wf_whale` 标签的远古守卫者（300 血，PersistenceRequired，Boss 条 wf:whale，战斗期间持续清除战斗者挖掘疲劳）；吹号时以 `wf_force` 标记 + `forceload` 强制加载战场 5×5 区块，走远不会因区块卸载被误判胜利，战后自动撤销
- 鲸灵战只认同时通过标签 `wf_fighter` 与战斗编号 `wf_fid == #boss wf_fid` 校验的吹号者发奖；吹号者离线或编号过期时不发奖，由 `boss/win_nobody` 播报收尾
- 潮痕外观：三件物品带 `CustomModelData`（101/102/103），资源包用原版物品模型 override 指向 `whalefall:item/{{shard,horn,heart}}`；模型基于项目 `vanilla/models/item/` 中的原版 JSON，不改原版贴图

## 文件
- `data/wf/` — 全部逻辑（load/tick/join、ritual、fate、unlock、forge、blow、boss、ending、ui、引导）
- `data/minecraft/loot_tables/chests/` — 4 张原版箱子表覆盖（原版原件见 `projects/whalefall/vanilla/`）
- `resourcepack/`（仓库）：潮痕资源包源文件（pack_format 15，12 个文件）
- 设计见仓库 `docs/design/2026-12-31-whale-fall.md` 与 `docs/research/整合包深度调研-2026-12.md`
""",
    )


if __name__ == "__main__":
    build()
    print(f"built {PACK}")
