"""B3 世界三回响：措辞回响 + 存在转向 + 路径记痕。

只做三件（任务板 B3）：
  1. 措辞回响：上一块碑的实词，下一局出现在入口房间西墙（金色浮字）。
  2. 存在转向：入口里一盏「游荡的灯」按上一碑的家族改变节律（急/常/缓/停）。
  3. 路径记痕：每有一局走到过岔路，岔路大厅地板多一道裂纹（上限 6 道）。

数据：
  game.json["echo"]      配置（实词位置/灯与航点/节律表/裂纹位置/颜色）
  tools/stele_echo.json  pid -> 实词（无字碑为 null）
  tools/stele_pool.json  复用 B2 碑文池（pid -> bucket；家族由 bucket 判定）

函数（abyss:echo/*）：
  record  刻碑时由 stele/carve 调用：ab_echo_pid = #st_sel；到过岔路则 ab_crack += 1（上限）
  apply   开局时由 run/start 在 world/setup + reset_scores 之后调用：清旧回响、放实词、定节律、放裂纹、召灯
  tick    tick 调用：灯在场时累计 ab_w_t；到周期触发 step
  step    沿 4 个航点走一格（节律 0 = 停，不触发）

记分板（objective `ab_echo`，档案分数，跨局保留；load 用 add 0 零初始化；
1.20.1 不支持带空格 holder，故 holder 用单 token 的 `#echo_*`）：
  #echo_pid   上一块碑的 pid（0 = 还没有碑）
  #echo_crack      到达过岔路的局数（1..6，上限）
  #echo_w_t / ab_w_pos / ab_w_period   灯的计时/航点/周期（apply 重置）
运行时 `ab_hit_fork`（在 STATE 里，随 run/reset_scores 清零；run/open_fork 置 1）。
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import stele_ingame

DEFAULT_ROOT = Path(__file__).resolve().parent.parent
NS = "abyss"
WORD_TAG = "ab_echo_word"
WANDERER_TAG = "ab_echo_wanderer"
WORD_RE = re.compile(r"^[\u4e00-\u9fff]{2,4}$")
ENTITY_RE = re.compile(r"^[a-z_]+:[a-z_]+$")
BLOCK_RE = re.compile(r"^[a-z_]+:[a-z_]+$")
COLORS = {
    "black", "dark_blue", "dark_green", "dark_aqua", "dark_red", "dark_purple",
    "gold", "gray", "dark_gray", "blue", "green", "aqua", "red",
    "light_purple", "yellow", "white",
}
# load 用 add 0 零初始化的档案分数（/reload 不覆盖已有回响）
ECHO_SCORES = ("#echo_pid", "#echo_crack", "#echo_w_t", "#echo_w_pos", "#echo_period")


class EchoConfigError(Exception):
    """echo 配置/实词映射校验失败（build.py 转成 ConfigError）。"""


def _require(cond: bool, message: str) -> None:
    if not cond:
        raise EchoConfigError("echo config: " + message)


def _J(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _q(value: str) -> str:
    """SNBT 单引号字符串（CN 文本不含单引号/反斜杠，由校验保证）。"""
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


def _fmt(value: float) -> str:
    s = f"{float(value):.4f}".rstrip("0").rstrip(".")
    return s if "." in s else s + ".0"


def _float_literal(value: float) -> str:
    s = f"{float(value):.2f}".rstrip("0").rstrip(".")
    return s if "." in s else s + ".0"


# --------------------------------------------------------------------------- config

def _room_origin(game: dict, name: str) -> tuple[int, int, int]:
    origin = game["world"]["rooms"][name]
    return int(origin[0]), int(origin[1]), int(origin[2])


def _world(origin: tuple[int, int, int], local: tuple[float, float, float]) -> tuple[float, float, float]:
    return (origin[0] + float(local[0]), origin[1] + float(local[1]), origin[2] + float(local[2]))


def _check_point(value: Any, where: str, *, yaw: bool = False, lo: float = 1.0, hi: float = 25.0) -> None:
    n = 4 if yaw else 3
    _require(isinstance(value, (list, tuple)) and len(value) == n
             and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in value),
             f"{where} must be {n} numbers")
    x, y, z = (float(v) for v in value[:3])
    _require(lo <= x <= hi and lo <= z <= hi and 1.0 <= y <= 5.0,
             f"{where} must stay inside the 25x25x5 room interior")
    if yaw:
        _require(-360.0 <= float(value[3]) <= 360.0, f"{where} yaw out of range")


def load_echo_map(game: dict, root: Path | str = DEFAULT_ROOT) -> dict:
    echo = game["echo"]
    path = Path(root) / echo["pool"]
    _require(path.exists(), f"word map not found: {path}")
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        raise EchoConfigError(f"word map unreadable: {exc}") from exc
    _require(isinstance(data, dict), "word map must be a JSON object")
    _require(data.get("schema") == 1, "word map schema must be 1")
    _require(isinstance(data.get("words"), dict), "word map missing 'words' object")
    return data


def _family_conds(pool: dict) -> dict[str, list[str]]:
    """家族 -> matches 条件列表（pid 连续段压成 lo..hi；单值写 pid）。"""
    fam: dict[str, list[int]] = {}
    for bucket, ids in pool["buckets"].items():
        tag = stele_ingame.family_for_bucket(bucket)
        fam.setdefault(tag, []).extend(int(i) for i in ids)
    out: dict[str, list[str]] = {}
    for tag, pids in fam.items():
        runs: list[list[int]] = []
        for pid in sorted(set(pids)):
            if runs and pid == runs[-1][1] + 1:
                runs[-1][1] = pid
            else:
                runs.append([pid, pid])
        out[tag] = [str(lo) if lo == hi else f"{lo}..{hi}" for lo, hi in runs]
    return out


def validate_config(game: dict, root: Path | str = DEFAULT_ROOT) -> dict:
    _require("echo" in game, "game.json missing echo block")
    echo = game["echo"]
    _require(isinstance(echo, dict), "echo must be an object")
    for key in ("pool", "word", "wanderer", "rhythm", "cracks"):
        _require(key in echo, f"echo missing key: {key}")
    stele = game["stele"]
    try:
        pool = stele_ingame.load_pool(game, root)
    except stele_ingame.SteleConfigError as exc:
        raise EchoConfigError(str(exc)) from exc
    entries = {int(e["id"]): e for e in pool["entries"]}
    pids = set(entries)
    ns = str(game.get("namespace", NS))

    # ---- 实词映射
    data = load_echo_map(game, root)
    _require(int(data.get("count", -1)) == len(entries),
             f"word map count {data.get('count')!r} != {len(entries)} entries")
    raw_words = data["words"]
    words: dict[int, str | None] = {}
    for key, value in raw_words.items():
        _require(isinstance(key, str) and key.isdigit(), f"word map key not a pid: {key!r}")
        words[int(key)] = value
    _require(set(words) == pids, "word map pids must be exactly 1..N")
    for pid in sorted(pids):
        entry = entries[pid]
        is_white = bool(entry.get("white")) or entry.get("bucket") == "white"
        word = words[pid]
        if is_white:
            _require(word is None, f"white stele pid {pid} must map to null")
        else:
            _require(isinstance(word, str) and bool(WORD_RE.match(word)),
                     f"pid {pid}: word must be 2-4 CJK chars, got {word!r}")
            _require(word in entry["text"], f"pid {pid}: word {word!r} not in stele text")
            _require("'" not in word and "\\" not in word and "§" not in word,
                     f"pid {pid}: word has forbidden characters")

    # ---- 实词上墙位置 / 样式
    word_cfg = echo["word"]
    _require(isinstance(word_cfg, dict), "echo.word must be an object")
    for key in ("local", "scale", "color"):
        _require(key in word_cfg, f"echo.word missing key: {key}")
    _check_point(word_cfg["local"], "echo.word.local")
    _require(isinstance(word_cfg["scale"], (int, float)) and not isinstance(word_cfg["scale"], bool)
             and 0.5 <= float(word_cfg["scale"]) <= 2.5, "echo.word.scale must be 0.5..2.5")
    _require(word_cfg["color"] in COLORS, f"echo.word.color invalid: {word_cfg['color']!r}")

    # ---- 游荡的灯
    wan = echo["wanderer"]
    _require(isinstance(wan, dict), "echo.wanderer must be an object")
    for key in ("entity", "name", "color", "waypoints", "still"):
        _require(key in wan, f"echo.wanderer missing key: {key}")
    _require(isinstance(wan["entity"], str) and bool(ENTITY_RE.match(wan["entity"])),
             f"echo.wanderer.entity invalid: {wan['entity']!r}")
    _require(isinstance(wan["name"], str) and 1 <= len(wan["name"]) <= 20, "echo.wanderer.name must be 1-20 chars")
    _require("'" not in wan["name"] and "\\" not in wan["name"], "echo.wanderer.name forbidden chars")
    _require(wan["color"] in COLORS, f"echo.wanderer.color invalid: {wan['color']!r}")
    waypoints = wan["waypoints"]
    _require(isinstance(waypoints, list) and len(waypoints) == 4, "echo.wanderer.waypoints must have 4 points")
    for i, pt in enumerate(waypoints):
        _check_point(pt, f"echo.wanderer.waypoints[{i}]", yaw=True)
    _require(len({(float(p[0]), float(p[2])) for p in waypoints}) == 4, "waypoints must be 4 distinct spots")
    _check_point(wan["still"], "echo.wanderer.still", yaw=True)

    # ---- 节律表（家族 -> ticks；0 = 停）
    rhythm = echo["rhythm"]
    _require(isinstance(rhythm, dict), "echo.rhythm must be an object")
    families = set(stele["families"])
    _require(set(rhythm) == families | {"default"}, "echo.rhythm keys must be families + default")
    for key, value in rhythm.items():
        _require(isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 100,
                 f"echo.rhythm[{key}] must be an int 0..100")
    _require(rhythm["default"] > 0, "echo.rhythm.default must be > 0")

    # ---- 路径记痕
    cracks = echo["cracks"]
    _require(isinstance(cracks, dict), "echo.cracks must be an object")
    for key in ("block", "max", "cells"):
        _require(key in cracks, f"echo.cracks missing key: {key}")
    _require(isinstance(cracks["block"], str) and bool(BLOCK_RE.match(cracks["block"])),
             f"echo.cracks.block invalid: {cracks['block']!r}")
    cells_list = cracks["cells"]
    _require(isinstance(cells_list, list) and 1 <= len(cells_list) <= 12, "echo.cracks.cells must list 1..12 cracks")
    _require(isinstance(cracks["max"], int) and not isinstance(cracks["max"], bool) and cracks["max"] == len(cells_list),
             "echo.cracks.max must equal the number of crack cell lists")
    seen_cells: set[tuple[int, int]] = set()
    for k, cells in enumerate(cells_list, start=1):
        _require(isinstance(cells, list) and 1 <= len(cells) <= 7, f"echo.cracks.cells[{k}] must list 1..7 floor cells")
        for cell in cells:
            _require(isinstance(cell, (list, tuple)) and len(cell) == 2
                     and all(isinstance(v, int) and not isinstance(v, bool) for v in cell),
                     f"echo.cracks.cells[{k}] cell must be [x, z] ints")
            x, z = int(cell[0]), int(cell[1])
            _require(1 <= x <= 25 and 1 <= z <= 25, f"echo.cracks.cells[{k}] cell ({x},{z}) out of fork interior")
            _require((x, z) not in seen_cells, f"echo.cracks: duplicate cell ({x},{z})")
            seen_cells.add((x, z))

    # ---- 家族覆盖：每个 pid 必须恰好落在一个家族（period 才能定下来）
    family_conds = _family_conds(pool)
    covered: list[int] = []
    for tag, conds in family_conds.items():
        _require(tag in families, f"pool family {tag!r} missing from stele.families")
        for cond in conds:
            if ".." in cond:
                lo, hi = (int(v) for v in cond.split(".."))
                covered.extend(range(lo, hi + 1))
            else:
                covered.append(int(cond))
    _require(sorted(covered) == sorted(pids), "echo: pool pids must be partitioned by families")

    return {
        "ns": ns,
        "pool": pool,
        "entries": entries,
        "words": words,
        "family_conds": family_conds,
        "pids": pids,
    }


# --------------------------------------------------------------------------- NBT

def _word_nbt(word: str, color: str, scale: float) -> str:
    text_json = _J({"text": word, "color": color})
    scale_s = _float_literal(scale)
    return (
        '{Tags:["' + WORD_TAG + '"],text:' + _q(text_json)
        + ',background:0,alignment:"center",billboard:"center",line_width:200,'
        'view_range:1.0f,shadow:1b,see_through:0b,'
        'transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],'
        + f'scale:[{scale_s}f,{scale_s}f,{scale_s}f],right_rotation:[0.0f,0.0f,0.0f,1.0f]'
        + '}}'
    )


def _wanderer_nbt(wanderer: dict, yaw: float) -> str:
    cname = _J({"text": wanderer["name"], "color": wanderer["color"], "italic": False})
    return (
        '{Tags:["' + WANDERER_TAG + '"],NoAI:1b,NoGravity:1b,Silent:1b,Invulnerable:1b,'
        'PersistenceRequired:1b,CustomNameVisible:0b,CustomName:' + _q(cname)
        + ',Rotation:[' + _float_literal(yaw) + 'f,0.0f]}'
    )


# --------------------------------------------------------------------------- functions

def load_lines() -> list[str]:
    """load 零初始化：档案分数用 add 0（/reload 不覆盖已有回响）。"""
    return [f"scoreboard players add {holder} ab_echo 0" for holder in ECHO_SCORES]


def _record_lines(game: dict, ctx: dict) -> list[str]:
    cap = int(game["echo"]["cracks"]["max"])
    return [
        "# B3 刻碑记录（stele/carve 末尾调用）：上一碑 pid + 到过岔路记一道痕（上限 {0}）".format(cap),
        "scoreboard players operation #echo_pid ab_echo = #st_sel ab_stele",
        "execute if score #run ab_hit_fork matches 1 run scoreboard players add #echo_crack ab_echo 1",
        f"execute if score #echo_crack ab_echo matches {cap + 1}.. run scoreboard players set #echo_crack ab_echo {cap}",
    ]


def _apply_lines(game: dict, ctx: dict) -> list[str]:
    echo = game["echo"]
    ns = ctx["ns"]
    ent = echo["wanderer"]["entity"]
    e_org = _room_origin(game, "entrance")
    f_org = _room_origin(game, "fork")
    word_cfg = echo["word"]
    wp = _world(e_org, word_cfg["local"])

    lines = [
        "# B3 三回响 · apply（run/start 在 world/setup + reset_scores 之后调用；必须先于本函数重放房间方块）",
        "# 1) 措辞回响：清旧字；按上一碑实词上墙（无字碑 / 无上一碑则留空，不解释）",
        f"execute in minecraft:overworld run kill @e[type=minecraft:text_display,tag={WORD_TAG}]",
        f"execute in minecraft:overworld run kill @e[type={ent},tag={WANDERER_TAG}]",
    ]
    for pid in sorted(ctx["pids"]):
        word = ctx["words"][pid]
        if word is None:
            continue
        lines.append(
            f"execute in minecraft:overworld if score #echo_pid ab_echo matches {pid} "
            f"run summon minecraft:text_display {_fmt(wp[0])} {_fmt(wp[1])} {_fmt(wp[2])} "
            + _word_nbt(word, word_cfg["color"], float(word_cfg["scale"]))
        )

    lines += [
        "# 2) 存在转向：清计时；按上一碑家族定周期（0=停、15=急、30=常、50=缓）；召灯",
        "scoreboard players set #echo_w_t ab_echo 0",
        "scoreboard players set #echo_w_pos ab_echo 0",
        f"scoreboard players set #echo_period ab_echo {int(echo['rhythm']['default'])}",
    ]
    for tag in sorted(ctx["family_conds"]):
        ticks = int(echo["rhythm"][tag])
        for cond in ctx["family_conds"][tag]:
            lines.append(
                f"execute if score #echo_pid ab_echo matches {cond} "
                f"run scoreboard players set #echo_period ab_echo {ticks}"
            )
    still = echo["wanderer"]["still"]
    w0 = echo["wanderer"]["waypoints"][0]
    sp = _world(e_org, (still[0], still[1], still[2]))
    p0 = _world(e_org, (w0[0], w0[1], w0[2]))
    lines += [
        # 停：固定在锚点（面朝出生点）；其余：从航点 0 起步，由 echo/tick + echo/step 绕行
        f"execute in minecraft:overworld if score #echo_period ab_echo matches 0 "
        f"run summon {ent} {_fmt(sp[0])} {_fmt(sp[1])} {_fmt(sp[2])} " + _wanderer_nbt(echo["wanderer"], float(still[3])),
        f"execute in minecraft:overworld unless score #echo_period ab_echo matches 0 "
        f"run summon {ent} {_fmt(p0[0])} {_fmt(p0[1])} {_fmt(p0[2])} " + _wanderer_nbt(echo["wanderer"], float(w0[3])),
    ]

    cracks = echo["cracks"]
    lines.append("# 3) 路径记痕：到过岔路 1..N 次 → 依次在岔路地板落第 1..N 道裂纹")
    for k, cells in enumerate(cracks["cells"], start=1):
        for cell in cells:
            wx = f_org[0] + int(cell[0])
            wz = f_org[2] + int(cell[1])
            lines.append(
                f"execute in minecraft:overworld if score #echo_crack ab_echo matches {k}.. "
                f"run setblock {wx} {f_org[1]} {wz} {cracks['block']}"
            )
    return lines


def _tick_lines(game: dict, ctx: dict) -> list[str]:
    ent = game["echo"]["wanderer"]["entity"]
    lines = [
        "# B3 存在转向：灯在场时累计计时；到该家族周期触发一步",
        f"execute in minecraft:overworld if entity @e[type={ent},tag={WANDERER_TAG}] "
        "run scoreboard players add #echo_w_t ab_echo 1",
    ]
    periods = sorted({int(v) for v in game["echo"]["rhythm"].values() if int(v) > 0})
    for p in periods:
        lines.append(
            f"execute if score #echo_period ab_echo matches {p} "
            f"if score #echo_w_t ab_echo matches {p}.. run function {ctx['ns']}:echo/step"
        )
    return lines


def _step_lines(game: dict, ctx: dict) -> list[str]:
    e_org = _room_origin(game, "entrance")
    ent = game["echo"]["wanderer"]["entity"]
    lines = [
        "scoreboard players set #echo_w_t ab_echo 0",
        "scoreboard players add #echo_w_pos ab_echo 1",
        "execute if score #echo_w_pos ab_echo matches 4.. run scoreboard players set #echo_w_pos ab_echo 0",
    ]
    for i, (lx, ly, lz, yaw) in enumerate(game["echo"]["wanderer"]["waypoints"]):
        wx, wy, wz = _world(e_org, (lx, ly, lz))
        lines.append(
            f"execute in minecraft:overworld if score #echo_w_pos ab_echo matches {i} run tp "
            f"@e[type={ent},tag={WANDERER_TAG},limit=1] {_fmt(wx)} {_fmt(wy)} {_fmt(wz)} {_float_literal(yaw)} 0.0"
        )
    return lines


def build(pack: Any, game: dict, root: Path | str = DEFAULT_ROOT) -> dict:
    """生成 abyss:echo/* 函数并挂到 pack 上；返回校验后的上下文。"""
    ctx = validate_config(game, root)
    pack.fn("echo/record", *_record_lines(game, ctx))
    pack.fn("echo/apply", *_apply_lines(game, ctx))
    pack.fn("echo/tick", *_tick_lines(game, ctx))
    pack.fn("echo/step", *_step_lines(game, ctx))
    return ctx
