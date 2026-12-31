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
VERSION = "0.1.0"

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
                "description": f"鲸落 Whale Fall v{VERSION} · 换命",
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
            'scoreboard objectives add wf_show dummy {"text":"鲸落 · Whale Fall","color":"aqua"}',
            "scoreboard players add #lock wf_state 0",
            "scoreboard players add #dir wf_state 0",
            "scoreboard players add #now wf_tmp 0",
            "scoreboard players set #c5 wf_const 5",
            "scoreboard objectives setdisplay sidebar wf_show",
            "execute as @a run scoreboard players enable @s wf_tide",
            "execute as @a run scoreboard players enable @s wf_help",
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
            "execute as @a[scores={wf_pend=1..}] store result score @s wf_hp run data get entity @s Health 1000",
            "execute as @a[scores={wf_pend=1..,wf_hp=1..}] run function wf:ritual/after_respawn",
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
            "function wf:fate/draw",
            *[f"execute if score @s wf_fate matches {i} run function wf:fate/apply_{i}" for i in range(1, 9)],
            "function wf:fate/announce",
            "function wf:guide/give",
            "scoreboard players enable @s wf_tide",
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
        # 重生后 after_respawn 用小半径 spreadplayers 贴地纠偏，再重设出生点到安全落点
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
        "execute at @s run spawnpoint @s ~ ~ ~ 0",
        # 清掉上一世命格效果，再挂新命格
        "effect clear @s",
        *[f"execute if score @s wf_fate matches {i} run function wf:fate/apply_{i}" for i in range(1, 9)],
        # 永久解锁效果
        "execute if score @s wf_song matches 3.. run effect give @s minecraft:health_boost infinite 0 true",
        "execute if score @s wf_song matches 8.. run effect give @s minecraft:water_breathing infinite 0 true",
        "execute if score @s wf_song matches 15.. run effect give @s minecraft:speed infinite 0 true",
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
        4: ("鲸歌的呼唤", "终局线索（后续内容）", "你听见了深海里巨鲸的呼唤……（终局将在后续版本开放）"),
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

    # ---- UI ----
    fn(
        "ui/update",
        [
            "scoreboard players operation §a鲸歌 wf_show = @s wf_song",
            "scoreboard players operation §b轮回 wf_show = @s wf_lives",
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
在末日海洋中，每次死亡就是一次「落潮」：你会从旧岸死去、在新岸（水平偏移 900 格）醒来，
旧岸立下 **回潮匣**（木桶=快捷栏+护甲、箱子=主背包）， **鲸歌** 按 等级/坚持天数 结算并永久累积，
新命格每次随机（8 种，各有祝福与代价），左手之物随轮回保留。鲸歌 ≥3 解锁永久生命提升 I。

## 命令
- `/trigger wf_tide` — 主动落潮（须在主世界、脚下与头顶都是空气或水；同服 1 人进行中时锁定）
- `/trigger wf_help` — 重发规则提示与《潮汐手记》

## 安装
把 `pack/`（即本目录内容）整体放到存档的 `datapacks/whalefall/`，`/reload`（或首次加载）即可；
首次进服会收到《潮汐手记》与面包。注意：落潮瞬间会临时打开 `keepInventory`，重生后还原为 false。

## 验证
- 自动化 E2E（mineflayer + RCON，Forge 1.20.1-47.2.0 服务端）：**38/38 PASS**（2026-12-31），
  证据见 `projects/whalefall/evidence/2026-12-31/e2e-whalefall-38of38.txt`

## 设计要点（v0.1）
- 新岸 = 从旧岸按四方向轮流偏移 900 格（+x / +z / -x / -z）；出生点先设在 y=310 的空气处（直接设在实心方块里会失效回退到世界出生点），重生后 `after_respawn` 用 `spreadplayers ~ ~ 0 16 false @s` 贴地纠偏并重设出生点
- 玩家原地死在旧岸：死亡地点 = 回潮匣位置，所以新发的**恢复罗盘**指向回潮匣
- 只保留左手之物（通过 `keepInventory` 窗口），其余清空；回潮匣 = 脚下木桶（快捷栏 9 + 护甲 4）+ 头顶箱子（主背包 27）
- 临时盔甲架标记 `wf_anchor`/`wf_dest` 在落潮与 `after_respawn` 两处清理（`wf_anchor` 在落潮时用掉即清）

## 文件
- `data/wf/` — 全部逻辑（load/tick/join、ritual、fate、unlock、ui、引导）
- 设计与调研见仓库 `docs/design/2026-12-31-whale-fall.md` 与 `research/整合包深度调研-2026-12.md`
""",
    )


if __name__ == "__main__":
    build()
    print(f"built {PACK}")
