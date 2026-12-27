#!/usr/bin/env python3
"""Generate the 1.20.1 '每日悬赏令' datapack from targets.json.

Usage:
    python tools/build.py                 # writes ./pack
    python tools/build.py --out test-pack
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OBJ_RE = re.compile(r"^[a-z][a-z0-9_]*$")


def j(value) -> str:
    """Compact JSON for a command argument (UTF-8 untouched)."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def validate(config: dict) -> None:
    tiers = config["tiers"]
    targets = config["targets"]
    ids = [t["id"] for t in targets]
    if len(ids) < 2 or len(set(ids)) != len(ids):
        raise ValueError("targets must have at least 2 entries and unique ids")
    if config["fallback_id"] not in ids:
        raise ValueError("fallback_id must name an existing target")
    if config["day_ticks"] < 20:
        raise ValueError("day_ticks must be >= 20")

    common = [
        "bounty_clock", "bounty_gday", "bounty_target", "bounty_track",
        "bounty_done", "bounty_day", "bounty_points", "bounty_rerolled",
        "bounty_reroll",
    ]
    kill_objectives = [t["kill_objective"] for t in targets]
    all_objectives = common + kill_objectives
    if len(set(all_objectives)) != len(all_objectives):
        raise ValueError("objective names must be unique")
    for name in all_objectives:
        if len(name) > 16 or not OBJ_RE.match(name):
            raise ValueError(f"bad objective name: {name!r}")
    for target in targets:
        if target["tier"] not in tiers:
            raise ValueError(f"unknown tier {target['tier']!r} on target {target['id']}")
        chance = target["chance"]
        if not isinstance(chance, (int, float)) or not 0 < chance <= 1:
            raise ValueError(f"chance must be in (0, 1] on target {target['id']}")
        if not target["entity"].startswith("minecraft:") or not target["kill_objective"]:
            raise ValueError(f"target {target['id']} needs a minecraft: entity and kill_objective")


def probabilities(config: dict) -> dict[int, float]:
    """Effective selection probability of each id, including the fallback tail."""
    remaining = 1.0
    result = {t["id"]: 0.0 for t in config["targets"]}
    for target in config["targets"]:
        result[target["id"]] += remaining * target["chance"]
        remaining *= 1.0 - target["chance"]
    result[config["fallback_id"]] += remaining
    return result


def build(config: dict, out: Path) -> dict:
    validate(config)
    ns = config["namespace"]
    targets = config["targets"]
    tiers = config["tiers"]
    fallback = config["fallback_id"]
    pack_format = config["pack_format"]

    if out.exists():
        shutil.rmtree(out)
    files: dict[str, str] = {}

    def json_file(rel: str, data) -> None:
        files[rel] = json.dumps(data, ensure_ascii=False, indent=2) + "\n"

    def fn(rel: str, *lines: str) -> None:
        files[f"data/{ns}/functions/{rel}.mcfunction"] = "\n".join(lines) + "\n"

    # ---- pack metadata + load/tick hooks ----
    json_file("pack.mcmeta", {
        "pack": {
            "pack_format": pack_format,
            "description": f"{config['title']}\n{config['description']}\n适用：Minecraft Java 1.20.1（pack_format {pack_format}）",
        }
    })
    json_file("data/minecraft/tags/functions/load.json", {"values": [f"{ns}:load"]})
    json_file("data/minecraft/tags/functions/tick.json", {"values": [f"{ns}:tick"]})

    # ---- load ----
    load_lines = [
        "# 每日悬赏令 · load",
        "# 重复 /reload 不会重置全局计时；add 0 只在分数缺失时创建分数。",
    ]
    for obj in ["bounty_clock", "bounty_gday", "bounty_target", "bounty_track",
                "bounty_done", "bounty_day", "bounty_points", "bounty_rerolled"]:
        load_lines.append(f"scoreboard objectives add {obj} dummy")
    load_lines.append("scoreboard objectives add bounty_reroll trigger")
    for target in targets:
        # 1.20.1 实测：在函数文件里用带命名空间的实体 id 会触发
        # “Non [a-z0-9/._-] character in path of location” 解析错误（至少对部分目标名），
        # 而省略命名空间的短形式可正常加载（等价于 minecraft:zombie 等原版实体）。
        short_entity = target["entity"].split(":", 1)[1]
        load_lines.append(
            f"scoreboard objectives add {target['kill_objective']} "
            f"minecraft.killed:{short_entity}"
        )
    load_lines += [
        'scoreboard objectives modify bounty_points displayname {"text":"悬赏积分","color":"gold"}',
        "scoreboard objectives setdisplay sidebar bounty_points",
        "scoreboard players add #clock bounty_clock 0",
        "scoreboard players add #day bounty_gday 0",
        "",
    ]
    fn("load", *load_lines)

    # ---- tick ----
    fn(
        "tick",
        "# 每日悬赏令 · tick",
        "scoreboard players add #clock bounty_clock 1",
        f"execute if score #clock bounty_clock matches {config['day_ticks']}.. run function {ns}:new_day",
        f"execute as @a[tag=!bounty.init] run function {ns}:player_init",
        f"execute as @a unless score @s bounty_day = #day bounty_gday run function {ns}:assign",
        f"execute as @a[scores={{bounty_done=0}}] run function {ns}:check",
        f"execute as @a[scores={{bounty_reroll=1..}}] run function {ns}:reroll",
    )

    # ---- player_init / new_day ----
    fn(
        "player_init",
        "# 新玩家初始化：积分清零，标记已初始化；接单由 tick 里的日期差检查完成。",
        "tag @s add bounty.init",
        "scoreboard players set @s bounty_points 0",
        "scoreboard players set @s bounty_target 0",
        "scoreboard players set @s bounty_track 0",
        "scoreboard players set @s bounty_done 1",
        "scoreboard players set @s bounty_rerolled 0",
        "scoreboard players set @s bounty_reroll 0",
        "scoreboard players set @s bounty_day -1",
    )
    fn(
        "new_day",
        "# 进入下一个游戏日；在线玩家由 tick 的日期差检查重新接单，离线玩家上线时补接。",
        "scoreboard players set #clock bounty_clock 0",
        "scoreboard players add #day bounty_gday 1",
    )

    # ---- weighted roll (predicate chain) ----
    roll_lines = [
        "# 顺序执行随机谓词：前面的失败才轮到后面；全部失败则落入 fallback。",
        "scoreboard players set @s bounty_target 0",
    ]
    for index, target in enumerate(targets):
        tid = target["id"]
        predicate = f"{ns}:roll/{tid}"
        json_file(f"data/{ns}/predicates/roll/{tid}.json", {
            "condition": "minecraft:random_chance", "chance": target["chance"],
        })
        cond = "if predicate " + predicate
        if index > 0:
            cond = "if score @s bounty_target matches 0 " + cond
        roll_lines.append(f"execute {cond} run scoreboard players set @s bounty_target {tid}")
    roll_lines.append(
        f"execute if score @s bounty_target matches 0 run scoreboard players set @s bounty_target {fallback}"
    )
    fn("roll", *roll_lines)

    # ---- bind: snapshot the stat at assignment; target = kill count above this snapshot ----
    rows = ["# 接单时保存当前累计击杀数，避免把接单前的击杀算进悬赏。"]
    for target in targets:
        rows.append(
            f"execute if score @s bounty_target matches {target['id']} run "
            f"scoreboard players operation @s bounty_track = @s {target['kill_objective']}"
        )
    fn("bind", *rows)

    # ---- assign ----
    fn(
        "assign",
        "# 发一个新悬赏：重掷目标、快照统计、允许 /trigger 重选。",
        "scoreboard players set @s bounty_done 0",
        "scoreboard players set @s bounty_rerolled 0",
        f"function {ns}:roll",
        f"function {ns}:bind",
        "scoreboard players enable @s bounty_reroll",
        f"function {ns}:announce",
        "scoreboard players operation @s bounty_day = #day bounty_gday",
    )

    # ---- check ----
    check_lines = ["# 击杀数 > 接单时快照 即完成；done 置 1 后不再检查。"]
    for target in targets:
        check_lines.append(
            f"execute if score @s bounty_target matches {target['id']} "
            f"if score @s {target['kill_objective']} > @s bounty_track "
            f"run function {ns}:complete/{target['id']}"
        )
    fn("check", *check_lines)

    # ---- announce + complete per target ----
    for target in targets:
        tid = target["id"]
        tier = tiers[target["tier"]]
        name = target["name"]
        reward_text = f"+{tier['points']} 积分、{tier['emeralds']} 绿宝石、{tier['xp_points']} 经验"
        announce_tellraw = [
            {"text": "[每日悬赏] ", "color": "gold", "bold": True},
            {"text": "今日目标：", "color": "white"},
            {"text": name, "color": "yellow", "bold": True},
            {"text": f"（{tier['label']}）", "color": tier["color"]},
            {"text": f" — 击杀后奖励 {reward_text}。", "color": "gray"},
            {"text": " 不喜欢？输入 ", "color": "dark_gray"},
            {"text": "/trigger bounty_reroll set 1", "color": "aqua"},
            {"text": " 重选一次。", "color": "dark_gray"},
        ]
        fn(
            f"announce/{tid}",
            f"tellraw @s {j(announce_tellraw)}",
            "title @s actionbar "
            + j([
                {"text": "悬赏目标：", "color": "gold"},
                {"text": name, "color": "yellow", "bold": True},
                {"text": f" · 完成 +{tier['points']} 积分", "color": "gray"},
            ]),
            "playsound minecraft:entity.experience_orb.pickup player @s ~ ~ ~ 0.5 1.2",
        )
        complete_tellraw = [
            {"text": "[悬赏完成] ", "color": "green", "bold": True},
            {"text": "击杀 ", "color": "gray"},
            {"text": name, "color": "yellow"},
            {"text": f"，奖励 {reward_text}。", "color": "gray"},
        ]
        title_json = j({"text": "悬赏完成", "color": "green", "bold": True})
        subtitle_json = j([
            {"text": name, "color": "yellow"},
            {"text": f" · +{tier['points']} 积分", "color": "gray"},
        ])
        fn(
            f"complete/{tid}",
            "# 先置 done，保证同一 tick / 同一玩家只结算一次。",
            "scoreboard players set @s bounty_done 1",
            f"scoreboard players add @s bounty_points {tier['points']}",
            f"give @s minecraft:emerald {tier['emeralds']}",
            f"xp add @s {tier['xp_points']} points",
            f"title @s title {title_json}",
            f"title @s subtitle {subtitle_json}",
            f"tellraw @s {j(complete_tellraw)}",
            "playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.7 1",
        )

    # ---- announce wrapper ----
    announce_calls = []
    for target in targets:
        announce_calls.append(
            f"execute if score @s bounty_target matches {target['id']} run function {ns}:announce/{target['id']}"
        )
    fn("announce", "# 按目标 id 分发提示。", *announce_calls)

    # ---- reroll trigger flow ----
    fn(
        "reroll",
        "# 玩家用 /trigger bounty_reroll set 1 请求重选；计分板触发后需重新 enable。",
        "scoreboard players set @s bounty_reroll 0",
        "scoreboard players enable @s bounty_reroll",
        f"execute if score @s bounty_done matches 1 run tellraw @s {j([{'text': '[悬赏] ', 'color': 'gold', 'bold': True}, {'text': '今天的悬赏已经完成，明天再重选吧。', 'color': 'gray'}])}",
        f"execute if score @s bounty_done matches 0 if score @s bounty_rerolled matches 1 run tellraw @s {j([{'text': '[悬赏] ', 'color': 'gold', 'bold': True}, {'text': '今天已经重选过一次了，明天再来。', 'color': 'gray'}])}",
        f"execute if score @s bounty_done matches 0 if score @s bounty_rerolled matches 0 run function {ns}:reroll_do",
    )
    fn(
        "reroll_do",
        "# 今日第一次重选：只换目标，不重置重选额度；保留当前任务日。",
        f"function {ns}:roll",
        f"function {ns}:bind",
        "scoreboard players set @s bounty_rerolled 1",
        "scoreboard players enable @s bounty_reroll",
        f"tellraw @s {j([{'text': '[悬赏] ', 'color': 'gold', 'bold': True}, {'text': '已使用今日唯一一次重选，目标已更新。', 'color': 'gray'}])}",
        f"function {ns}:announce",
        "playsound minecraft:ui.button.click master @s ~ ~ ~ 0.6 1",
    )

    # ---- admin / uninstall ----
    fn(
        "admin/skip_day",
        "# 管理员 / 测试：跳过剩余计时，立刻进入下一个游戏日（在线玩家下一刻领取新悬赏）。",
        f"function {ns}:new_day",
        f"tellraw @a {j([{'text': '[每日悬赏] ', 'color': 'gold', 'bold': True}, {'text': '管理员跳过了今天，新的悬赏即将发放。', 'color': 'gray'}])}",
    )
    uninstall_objs = ["bounty_clock", "bounty_gday", "bounty_target", "bounty_track",
                      "bounty_done", "bounty_day", "bounty_points", "bounty_rerolled",
                      "bounty_reroll"] + [t["kill_objective"] for t in targets]
    fn(
        "uninstall",
        "# 卸载：在数据包仍在时执行本函数，再移除数据包；或手动移除下列 objective。",
        *[f"scoreboard objectives remove {obj}" for obj in uninstall_objs],
        "tag @a remove bounty.init",
    )

    # ---- write ----
    for rel, text in files.items():
        path = out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")

    return {
        "output": str(out.resolve()),
        "targets": len(targets),
        "functions": sum(1 for p in files if p.endswith(".mcfunction")),
        "predicates": sum(1 for p in files if "/predicates/" in p),
        "json_files": sum(1 for p in files if p.endswith(".json") or p.endswith(".mcmeta")),
        "selection_probabilities": {
            str(tid): round(p, 8) for tid, p in probabilities(config).items()
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--targets", type=Path, default=ROOT / "targets.json")
    parser.add_argument("--out", type=Path, default=ROOT / "pack")
    args = parser.parse_args()
    config = json.loads(args.targets.read_text(encoding="utf-8"))
    summary = build(config, args.out)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
