"""B9 存在型精英：精英房中央的「存在」，随节律换姿态。

每幕精英房（route/arrive_elite）出现一位存在（armor_stand，tag ab_presence）：

  1. presence/spawn 先清旧实体，再按 ab_act 调 presence/begin/{act}
     （unless ab_pres_done matches <act>，已在本幕处理过就不重生）。
  2. begin/{act}：本幕名与 spawn_line 播报，动作条显示当前姿态；
     之后每 rhythm tick 走一拍（presence/tick → presence/beat），姿态
     0 → 1 → 2 → 0 轮转；进入该幕的 soothe_pose 时出现「安抚 / 摆脱」两个按钮。
  3. 按钮走 `/trigger ab_soothe set 1|2`（1 安抚 2 摆脱），player/triggers 调 presence/soothe：
       * 安抚（soothe → try → attempt）：姿态对 → soothe_ok → reward（随机遗物；
         遗物已集齐则 10 金币）；姿态不对 → disturb（姿态回到 0，节律重新开始）。
       * 摆脱（dismiss → dismiss_ok）：存在散去，不获得遗物。
       * 当前没有存在 → none。
  4. 没被处理就清场（route/cleared 开头）→ presence/vanish：按幕播报消散，
     记 ab_pres_done = ab_act，清状态与实体。
  5. 每局开始（run/start 的 reset_scores 之后）与清场（run/cleanup）→ presence/cleanup。

记分板（objective 见 build.py 的 PRESENCE_STATE_OBJECTIVES，load 用 add 0 零初始化）：
  ab_presence    0 无存在 / 1..3 当前存在属于第几幕
  ab_pres_pose   0..2 当前姿态下标
  ab_pres_beat   距离下一拍的剩余 tick
  ab_pres_done   最近一次被处理（安抚 / 摆脱 / 清场消散）的存在所属幕

数据：game.json["presence"]（rhythm / room / anchor / acts）。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import textlint

DEFAULT_ROOT = Path(__file__).resolve().parent.parent
NS = "abyss"
TAG = "ab_presence"
PRESENCE_TRIGGER = 1
DISMISS_TRIGGER = 2
POSE_COUNT = 3
FORBIDDEN = ("'", '"', "\\", "§", "\n", "\r", "\t")
REQUIRED_KEYS = ("name", "poses", "soothe_pose", "actionbar", "spawn_line", "prompt",
                 "soothe_ok", "disturb", "dismiss", "vanish", "none")
UI_KEYS = ("actionbar", "spawn_line", "prompt", "soothe_ok", "disturb", "dismiss", "vanish", "none")


class PresenceConfigError(ValueError):
    """presence 配置 / 文案校验失败（build.py 转成 ConfigError）。"""


def _require(cond: bool, message: str) -> None:
    if not cond:
        raise PresenceConfigError("presence config: " + message)


def _J(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _q(value: str) -> str:
    """SNBT 单引号字符串（文本不含单引号/反斜杠，由校验保证）。"""
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


def _fmt(value: float) -> str:
    s = f"{float(value):.4f}".rstrip("0").rstrip(".")
    return s if "." in s else s + ".0"


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_num(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _text(value: Any, color: str | None = None, bold: bool = False) -> dict:
    out: dict = {"text": value}
    if color:
        out["color"] = color
    if bold:
        out["bold"] = True
    return out


def _click(label: str, color: str, command: str, hover: str) -> dict:
    return {
        "text": label, "color": color, "bold": True,
        "clickEvent": {"action": "run_command", "value": command},
        "hoverEvent": {"action": "show_text", "contents": hover},
    }


def _check_text(value: Any, where: str, kind: str) -> str:
    _require(isinstance(value, str) and value != "", f"{where} must be a non-empty string")
    _require(value == value.strip(), f"{where} must not have leading/trailing whitespace")
    for ch in FORBIDDEN:
        _require(ch not in value, f"{where} has forbidden character {ch!r}")
    report = textlint.lint(value, kind=kind)
    _require(bool(report.get("ok")),
             f"{where} fails textlint ({kind}): {report.get('violations')}")
    return value


# --------------------------------------------------------------------------- config

def validate_presence(game: dict) -> dict:
    """校验 game.json["presence"]，返回生成用的上下文（含世界坐标）。"""
    _require(isinstance(game, dict) and "presence" in game, "game.json missing key: presence")
    cfg = game["presence"]
    _require(isinstance(cfg, dict), "presence must be an object")
    for key in ("rhythm", "room", "anchor", "acts"):
        _require(key in cfg, f"presence missing key: {key}")
    rhythm = cfg["rhythm"]
    _require(_is_int(rhythm) and rhythm > 0, "presence.rhythm must be a positive integer")
    room = cfg["room"]
    rooms = game.get("world", {}).get("rooms", {})
    _require(isinstance(room, str) and room in rooms, f"presence.room unknown room: {room!r}")
    origin = rooms[room]
    _require(isinstance(origin, list) and len(origin) == 3 and all(_is_num(v) for v in origin),
             f"presence.room {room!r} origin must be [x, y, z] numbers")
    anchor = cfg["anchor"]
    _require(isinstance(anchor, list) and len(anchor) == 3 and all(_is_num(v) for v in anchor),
             "presence.anchor must be [x, y, z] numbers")

    acts = cfg["acts"]
    _require(isinstance(acts, dict), "presence.acts must be an object")
    game_acts = game.get("acts", [])
    ground = [a for a in game_acts if isinstance(a, dict) and _is_int(a.get("id"))]
    _require(len(ground) == len(game_acts) and ground, "game.acts must be objects with integer ids")
    act_ids = [int(a["id"]) for a in ground]
    _require(set(acts) == {str(i) for i in act_ids},
             f"presence.acts keys must match acts {act_ids}, got {sorted(acts)}")

    ctx_acts: dict[int, dict] = {}
    for aid in act_ids:
        raw = acts[str(aid)]
        where = f"presence.acts.{aid}"
        _require(isinstance(raw, dict), f"{where} must be an object")
        for key in REQUIRED_KEYS:
            _require(key in raw, f"{where} missing {key}")
        poses = raw["poses"]
        _require(isinstance(poses, list) and len(poses) == POSE_COUNT,
                 f"{where}.poses must have exactly {POSE_COUNT} items")
        clean = {
            "name": _check_text(raw["name"], f"{where}.name", "narrative"),
            "poses": [_check_text(p, f"{where}.poses[{i}]", "narrative") for i, p in enumerate(poses)],
        }
        soothe = raw["soothe_pose"]
        _require(_is_int(soothe) and 0 <= soothe < POSE_COUNT,
                 f"{where}.soothe_pose must be 0..{POSE_COUNT - 1}")
        for key in UI_KEYS:
            clean[key] = _check_text(raw[key], f"{where}.{key}", "ui")
        _require("{pose}" in clean["actionbar"], f"{where}.actionbar must contain {{pose}}")
        ctx_acts[aid] = {"id": aid, "soothe_pose": int(soothe), **clean}

    pos = tuple(float(o) + float(a) for o, a in zip(origin, anchor))
    return {
        "ns": NS,
        "rhythm": int(rhythm),
        "room": room,
        "origin": [float(v) for v in origin],
        "anchor": [float(v) for v in anchor],
        "pos": pos,
        "acts": ctx_acts,
        "act_ids": act_ids,
    }


# --------------------------------------------------------------------------- functions

def _cleanup_lines() -> list[str]:
    return [
        "# B9 存在型精英：清状态与实体（run/start 与 run/cleanup）",
        "scoreboard players set #run ab_presence 0",
        "scoreboard players set #run ab_pres_pose 0",
        "scoreboard players set #run ab_pres_beat 0",
        "scoreboard players set #run ab_pres_done 0",
        f"execute in minecraft:overworld run kill @e[tag={TAG}]",
    ]


def _spawn_lines(ctx: dict) -> list[str]:
    ns = ctx["ns"]
    lines = [
        "# B9 存在型精英：清旧实体，按 ab_act 出现（已在本幕处理过则不重生）",
        f"execute in minecraft:overworld run kill @e[tag={TAG}]",
        "scoreboard players set #run ab_presence 0",
        "scoreboard players set #run ab_pres_pose 0",
        "scoreboard players set #run ab_pres_beat 0",
    ]
    for aid in ctx["act_ids"]:
        lines.append(
            f"execute if score #run ab_act matches {aid} unless score #run ab_pres_done matches {aid} "
            f"run function {ns}:presence/begin/{aid}"
        )
    return lines


def _begin_lines(ctx: dict, aid: int) -> list[str]:
    ns = ctx["ns"]
    acfg = ctx["acts"][aid]
    x, y, z = ctx["pos"]
    nbt = (
        f'{{Tags:["{TAG}"],'
        f"CustomName:{_q(_J(_text(acfg['name'], 'gold', bold=True)))},"
        "CustomNameVisible:1b,Invisible:1b,NoGravity:1b,Invulnerable:1b,Silent:1b,"
        "PersistenceRequired:1b}"
    )
    return [
        f"# B9 存在型精英：第 {aid} 幕「{acfg['name']}」出现",
        f"scoreboard players set #run ab_presence {aid}",
        "scoreboard players set #run ab_pres_pose 0",
        f"scoreboard players set #run ab_pres_beat {ctx['rhythm']}",
        f"execute in minecraft:overworld run summon minecraft:armor_stand "
        f"{_fmt(x)} {_fmt(y)} {_fmt(z)} {nbt}",
        "title @s times 5 40 10",
        f"title @s title {_J(_text(acfg['name'], 'gold', bold=True))}",
        f"title @s subtitle {_J(_text(acfg['spawn_line'], 'yellow'))}",
        f"tellraw @s {_J([_text(acfg['spawn_line'], 'yellow')])}",
        "playsound minecraft:block.amethyst_block.chime master @s ~ ~ ~ 0.7 1.2",
        f"function {ns}:presence/pose_bar",
    ]


def _tick_lines() -> list[str]:
    return [
        "# B9 存在型精英：节律计时，到点走一拍",
        "scoreboard players remove #run ab_pres_beat 1",
        "execute if score #run ab_pres_beat matches ..0 run function abyss:presence/beat",
    ]


def _beat_lines(ctx: dict) -> list[str]:
    ns = ctx["ns"]
    lines = [
        "# B9 存在型精英：走一拍（姿态 0→1→2→0）",
        "scoreboard players add #run ab_pres_pose 1",
        "execute if score #run ab_pres_pose matches 3.. run scoreboard players set #run ab_pres_pose 0",
        f"scoreboard players set #run ab_pres_beat {ctx['rhythm']}",
        f"function {ns}:presence/pose_bar",
    ]
    for aid in ctx["act_ids"]:
        soothe = ctx["acts"][aid]["soothe_pose"]
        lines.append(
            f"execute if score #run ab_presence matches {aid} "
            f"if score #run ab_pres_pose matches {soothe} run function {ns}:presence/prompt/{aid}"
        )
    return lines


def _pose_bar_lines(ctx: dict) -> list[str]:
    lines = ["# B9 存在型精英：按 幕+姿态 显示动作条（{pose} 替换为姿态名）"]
    for aid in ctx["act_ids"]:
        acfg = ctx["acts"][aid]
        for pose_idx, pose_name in enumerate(acfg["poses"]):
            bar = acfg["actionbar"].replace("{pose}", pose_name)
            lines.append(
                f"execute if score #run ab_presence matches {aid} "
                f"if score #run ab_pres_pose matches {pose_idx} run "
                f"title @s actionbar {_J(_text(bar, 'aqua'))}"
            )
    return lines


def _prompt_lines(ctx: dict, aid: int) -> list[str]:
    acfg = ctx["acts"][aid]
    buttons = [
        _text(acfg["prompt"], "yellow"),
        _text("  "),
        _click("[ 安抚 ]", "green", f"/trigger ab_soothe set {PRESENCE_TRIGGER}",
               "安抚它，获得遗物"),
        _text("  "),
        _click("[ 摆脱 ]", "red", f"/trigger ab_soothe set {DISMISS_TRIGGER}",
               "让它散去，不获得遗物"),
    ]
    return [
        f"# B9 存在型精英：第 {aid} 幕可安抚提示",
        f"tellraw @s {_J(buttons)}",
        "playsound minecraft:block.note_block.bell master @s ~ ~ ~ 0.7 1.5",
    ]


def _soothe_lines() -> list[str]:
    return [
        "# B9 存在型精英：ab_soothe 2=摆脱 / 1=安抚",
        f"execute if score @s ab_soothe matches {DISMISS_TRIGGER} run function {NS}:presence/dismiss",
        f"execute if score @s ab_soothe matches {PRESENCE_TRIGGER} run function {NS}:presence/try",
    ]


def _try_lines() -> list[str]:
    ns = NS
    return [
        "# B9 存在型精英：有存在才尝试安抚",
        f"execute unless score #run ab_presence matches 1..3 run function {ns}:presence/none",
        f"execute if score #run ab_presence matches 1..3 run function {ns}:presence/attempt",
    ]


def _attempt_lines(ctx: dict) -> list[str]:
    ns = ctx["ns"]
    lines = ["# B9 存在型精英：按 幕+soothe_pose 判定安抚成功 / 扰动"]
    for aid in ctx["act_ids"]:
        soothe = ctx["acts"][aid]["soothe_pose"]
        lines.append(
            f"execute if score #run ab_presence matches {aid} "
            f"if score #run ab_pres_pose matches {soothe} run function {ns}:presence/soothe_ok"
        )
    for aid in ctx["act_ids"]:
        soothe = ctx["acts"][aid]["soothe_pose"]
        lines.append(
            f"execute if score #run ab_presence matches {aid} "
            f"unless score #run ab_pres_pose matches {soothe} run function {ns}:presence/disturb"
        )
    return lines


def _none_lines(ctx: dict) -> list[str]:
    lines = ["# B9 存在型精英：当前幕没有可安抚的存在"]
    for aid in ctx["act_ids"]:
        lines.append(
            f"execute if score #run ab_act matches {aid} run tellraw @s "
            + _J(_text(ctx["acts"][aid]["none"], "gray"))
        )
    return lines


def _soothe_ok_lines(ctx: dict) -> list[str]:
    ns = ctx["ns"]
    lines = ["# B9 存在型精英：安抚成功（播报 → 动作条 → reward）"]
    for aid in ctx["act_ids"]:
        acfg = ctx["acts"][aid]
        lines.append(
            f"execute if score #run ab_presence matches {aid} run tellraw @s "
            + _J(_text(acfg["soothe_ok"], "green"))
        )
    for aid in ctx["act_ids"]:
        acfg = ctx["acts"][aid]
        lines.append(
            f"execute if score #run ab_presence matches {aid} run title @s actionbar "
            + _J(_text(acfg["name"], "gold"))
        )
    lines += [
        f"function {ns}:presence/reward",
        "playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.7 1.0",
    ]
    return lines


def _reward_lines(ctx: dict) -> list[str]:
    ns = ctx["ns"]
    return [
        "# B9 存在型精英：奖励（记 done → 清状态/实体 → 随机遗物，集齐则 10 金币）",
        "scoreboard players operation #run ab_pres_done = #run ab_act",
        "scoreboard players set #run ab_presence 0",
        "scoreboard players set #run ab_pres_pose 0",
        "scoreboard players set #run ab_pres_beat 0",
        f"execute in minecraft:overworld run kill @e[tag={TAG}]",
        f"function {ns}:relic/grant_random",
        # C3-2 契约·丰饶（2）：存在安抚的遗物回报 +1 件（保留 #ok 语义）
        f"execute if score #run ab_contract matches 2 run function {ns}:relic/grant_extra",
        "execute if score #ok ab_tmp matches 0 run scoreboard players add @s ab_gold 10",
        "execute if score #ok ab_tmp matches 0 run tellraw @s "
        + _J([_text("[存在] ", "gold", bold=True), _text("遗物已集齐，改为获得 10 金币。", "yellow")]),
    ]


def _disturb_lines(ctx: dict) -> list[str]:
    ns = ctx["ns"]
    lines = ["# B9 存在型精英：安抚时机不对（姿态回到 0，节律重新开始）"]
    for aid in ctx["act_ids"]:
        lines.append(
            f"execute if score #run ab_presence matches {aid} run tellraw @s "
            + _J(_text(ctx["acts"][aid]["disturb"], "red"))
        )
    lines += [
        "scoreboard players set #run ab_pres_pose 0",
        f"scoreboard players set #run ab_pres_beat {ctx['rhythm']}",
        f"function {ns}:presence/pose_bar",
    ]
    return lines


def _dismiss_lines() -> list[str]:
    ns = NS
    return [
        "# B9 存在型精英：摆脱（无存在 → none）",
        f"execute unless score #run ab_presence matches 1..3 run function {ns}:presence/none",
        f"execute if score #run ab_presence matches 1..3 run function {ns}:presence/dismiss_ok",
    ]


def _dismiss_ok_lines(ctx: dict) -> list[str]:
    ns = ctx["ns"]
    lines = ["# B9 存在型精英：让它散去（不获得遗物）"]
    for aid in ctx["act_ids"]:
        lines.append(
            f"execute if score #run ab_presence matches {aid} run tellraw @s "
            + _J(_text(ctx["acts"][aid]["dismiss"], "gray"))
        )
    lines += [
        "scoreboard players operation #run ab_pres_done = #run ab_act",
        "scoreboard players set #run ab_presence 0",
        "scoreboard players set #run ab_pres_pose 0",
        "scoreboard players set #run ab_pres_beat 0",
        f"execute in minecraft:overworld run kill @e[tag={TAG}]",
        "playsound minecraft:block.beacon.deactivate master @s ~ ~ ~ 0.5 1.2",
    ]
    return lines


def _vanish_lines(ctx: dict) -> list[str]:
    """清场时若存在未被处理：按幕播报消散，记 done、清状态并 kill。"""
    lines = ["# B9 存在型精英：清场消散（未被安抚 / 摆脱）"]
    for aid in ctx["act_ids"]:
        lines.append(
            f"execute if score #run ab_presence matches {aid} run tellraw @s "
            + _J(_text(ctx["acts"][aid]["vanish"], "gray"))
        )
    lines += [
        "execute if score #run ab_presence matches 1..3 run scoreboard players set #run ab_pres_pose 0",
        "execute if score #run ab_presence matches 1..3 run scoreboard players set #run ab_pres_beat 0",
        "execute if score #run ab_presence matches 1..3 run scoreboard players operation #run ab_pres_done = #run ab_act",
        f"execute in minecraft:overworld if score #run ab_presence matches 1..3 run kill @e[tag={TAG}]",
        "execute if score #run ab_presence matches 1..3 run scoreboard players set #run ab_presence 0",
    ]
    return lines


# --------------------------------------------------------------------------- build

def build(pack: Any, game: dict, root: Path | str = DEFAULT_ROOT) -> dict:
    """生成 abyss:presence/* 并挂到 pack 上，返回上下文。"""
    del root  # 与其它 ingame 模块签名一致；presence 只读 game.json
    ctx = validate_presence(game)
    ns = ctx["ns"]
    pack.fn("presence/cleanup", *_cleanup_lines())
    pack.fn("presence/spawn", *_spawn_lines(ctx))
    for aid in ctx["act_ids"]:
        pack.fn(f"presence/begin/{aid}", *_begin_lines(ctx, aid))
    pack.fn("presence/tick", *_tick_lines())
    pack.fn("presence/beat", *_beat_lines(ctx))
    pack.fn("presence/pose_bar", *_pose_bar_lines(ctx))
    for aid in ctx["act_ids"]:
        pack.fn(f"presence/prompt/{aid}", *_prompt_lines(ctx, aid))
    pack.fn("presence/soothe", *_soothe_lines())
    pack.fn("presence/try", *_try_lines())
    pack.fn("presence/attempt", *_attempt_lines(ctx))
    pack.fn("presence/none", *_none_lines(ctx))
    pack.fn("presence/soothe_ok", *_soothe_ok_lines(ctx))
    pack.fn("presence/reward", *_reward_lines(ctx))
    pack.fn("presence/disturb", *_disturb_lines(ctx))
    pack.fn("presence/dismiss", *_dismiss_lines())
    pack.fn("presence/dismiss_ok", *_dismiss_ok_lines(ctx))
    pack.fn("presence/vanish", *_vanish_lines(ctx))
    return ctx
