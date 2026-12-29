#!/usr/bin/env python3
"""First-act world rooms (V4 M1-3): 10 themed 27x8x27 structure templates.

Act 1 art theme: **叠墙聚落 · 锈铁斗场** (Stacked-Wall Settlement / Rust-Iron Arena)
-- rusted copper, deepslate, blackstone, mossy stone, warm timber, red banners,
campfire embers and warm lanterns.  Every room has its own floor idiom, wall
layering, ceiling, lighting rig and landmark so the ten rooms read as ten
places at a glance.

Target: Minecraft Java 1.20.1 (DataVersion 3465), data pack format 15.
Structure ids: ``abyss:rooms/<name>`` for
    camp / entrance / combat_a / combat_b / elite / rest / event / shop / fork / boss

Every room is a closed 27x8x27 shell: floor y=0, interior air y=1..5, ceiling
y=6, roof y=7.  Four walls are complete; a gate is a 3x3 iron-bar opening
(x/z 12..14, y 1..3) framed in chiseled stone / copper.  Gates never move
(``GATES``), and the following cells are always air and never decorated:

* centre 3x3 (x,z 12..14) at y=1..2, including (13,1,13)/(13,2,13);
* every gate corridor, 3 wide, from the gate to the centre, y=1..2;
* the 8 ``DEFAULT_SPAWNS``: each spawn cell air at y=1..3 and its 4-neighbours
  air at y=1..2 (all rooms; boss adds reuse ``world.spawn_points``);
* ``BOSS_SPAWN`` (13,1..3,20) in all rooms; in the boss room additionally the
  3x3x3 pocket x,z 11..15 / 19..21, y=1..3;
* interior pillars (``ROOM_PILLARS``) keep Chebyshev distance >= 3 from every
  spawn and never sit in a corridor / spawn pocket.

Lighting is *visible decor* only: sea_lantern / glowstone / shroomlight /
redstone_lamp (lit) / campfire / candle / lantern / soul_lantern.  There is no
``light`` block, no spawner and no 1.21-only block (see ``ALLOWED_BLOCKS`` /
``FORBIDDEN_BLOCKS``).  A block-light BFS over the interior air checks that
every walkable/visible air cell has block light >= MIN_LIGHT (default 2; hostile
spawns need 0 in 1.18+), and that the teleport centre is well lit.

Self-checks live in ``verify_room``: geometry + palette + clearances + pillar
rules + support rules + block-light + act-1 landmark contract (``_verify_landmarks``)
+ interior decoration budget.  ``--check`` validates an existing directory:
missing / bad NBT / stale bytes (differs from a fresh build) / self-check
failures are listed per room.

Usage:
    python projects/bounty-abyss/tools/gen_world.py --out <dir>   # write + verify
    python projects/bounty-abyss/tools/gen_world.py --check --out <dir>
    python projects/bounty-abyss/tools/gen_world.py --check       # check the pack
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import deque
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from gen_structures import Structure, read_nbt_file  # noqa: E402

PROJECT_ROOT = TOOLS_DIR.parent
NS = "abyss"
ROOM_ORDER = ["camp", "entrance", "combat_a", "combat_b", "elite",
              "rest", "event", "shop", "fork", "boss"]
ROOM_LABELS = {
    "camp": "营地", "entrance": "入口", "combat_a": "战斗A", "combat_b": "战斗B",
    "elite": "精英", "rest": "休整", "event": "事件", "shop": "商店",
    "fork": "岔路大厅", "boss": "Boss",
}
ROOM_THEMES = {
    "camp": "营火广场 · 木栅木桶",
    "entrance": "锈铁门廊 · 金币十字",
    "combat_a": "锈铁斗场 · 叠墙",
    "combat_b": "黑石斗场 · 四柱",
    "elite": "红石灯角斗场 · 铁笼",
    "rest": "深色橡木 · 营火长廊",
    "event": "三阶蜡烛祭坛",
    "shop": "木板摊位 · 红白棚",
    "fork": "四向门 · 中心圆盘",
    "boss": "黑石王座 · 金块环 · 余烬",
}
ROOM_SIZE = (27, 8, 27)
GATES = {
    "camp": ("s",),
    "entrance": ("n", "s"),
    "combat_a": ("n", "s"),
    "combat_b": ("n", "s"),
    "elite": ("n", "s"),
    "rest": ("n", "s"),
    "event": ("n", "s"),
    "shop": ("n", "s"),
    "fork": ("n", "e", "s", "w"),
    "boss": ("s",),
}
DEFAULT_SPAWNS = [(10, 1, 10), (16, 1, 10), (10, 1, 16), (16, 1, 16),
                  (10, 1, 13), (16, 1, 13), (13, 1, 10), (13, 1, 16)]
BOSS_SPAWN = (13, 1, 20)

# Interior pillars per room (x, z); y=1..5 is pillar body (top may be a lamp).
# 3x3 / 4x4 away from the 10/13/16 spawn grid, never on a gate corridor.
ROOM_PILLARS = {
    "camp": [(4, 4), (22, 4), (4, 22), (22, 22)],
    "entrance": [(6, 6), (20, 6), (6, 20), (20, 20)],
    "combat_a": [],
    "combat_b": [(7, 7), (19, 7), (7, 19), (19, 19)],
    "elite": [(6, 6), (20, 6), (6, 20), (20, 20)],
    "rest": [(5, 8), (21, 8), (5, 18), (21, 18)],
    "event": [(4, 4), (22, 4), (4, 22), (22, 22)],
    "shop": [(4, 4), (22, 4), (4, 22), (22, 22)],
    "fork": [(5, 5), (21, 5), (5, 21), (21, 21)],
    "boss": [(5, 5), (21, 5), (5, 21), (21, 21)],
}

# --- palette contract ---------------------------------------------------------
# Every block below was checked against the 1.20.1 block registry (server jar
# 1.20.1, DataVersion 3465).  Nothing newer than 1.20.1 and no spawners.
ALLOWED_BLOCKS = frozenset({
    "air", "iron_bars", "chain",
    # deepslate family
    "deepslate_tiles", "polished_deepslate", "deepslate_bricks",
    "cobbled_deepslate", "chiseled_deepslate",
    # stone / mossy
    "cobblestone", "mossy_cobblestone", "stone_bricks",
    "cracked_stone_bricks", "mossy_stone_bricks",
    # blackstone family
    "blackstone", "polished_blackstone", "polished_blackstone_bricks",
    "chiseled_polished_blackstone", "gilded_blackstone",
    # metals
    "gold_block", "cut_copper", "exposed_copper", "weathered_copper",
    "oxidized_copper",
    # ground + timber
    "grass_block",
    "spruce_planks", "spruce_log", "stripped_spruce_log",
    "dark_oak_planks", "dark_oak_log", "stripped_dark_oak_log",
    "oak_planks", "oak_log", "stripped_oak_log", "oak_fence",
    # props
    "barrel", "composter", "hay_block", "lodestone", "bell",
    # light sources (visible decor only; no `light` block)
    "campfire", "soul_campfire", "lantern", "soul_lantern", "sea_lantern",
    "glowstone", "shroomlight", "redstone_lamp", "candle",
    # cloth
    "red_wool", "white_wool", "red_carpet", "red_banner", "white_banner",
    "amethyst_block",
})
FORBIDDEN_BLOCKS = frozenset({
    # quest rule: no invisible light block even though Java 1.17+ registers it
    "light",
    # 1.21-only blocks (must not be used on a 1.20.1 server)
    "tuff_bricks", "tuff_stairs", "tuff_slab", "tuff_wall", "chiseled_tuff",
    "polished_tuff", "tuff_brick_stairs", "tuff_brick_slab", "tuff_brick_wall",
    "chiseled_copper", "copper_bulb", "copper_grate", "copper_door",
    "copper_trapdoor", "heavy_core", "crafter", "trial_spawner", "vault",
    "pale_oak_planks", "pale_oak_log", "resin_block", "creaking_heart",
    # never place spawners; rooms are lit by decor instead
    "spawner", "trial_spawner",
})

# --- B10 投词祭坛：三块「一寸」结构（奇遇房祭坛东侧的桥 / 水 / 路地块）----------
# 5x3x3（x, y, z）：本地 y=0 落在奇遇房地板相对 y=1（房间 floor 在 y=0）；
# 全部格子显式写入（含 air），place template 时整块覆盖。只用 1.20.1 既有方块。
WORD_ALTAR_EFFECTS = ("bridge", "water", "road")
WORD_ALTAR_SIZE = (5, 3, 3)
WORD_ALTAR_BLOCKS = frozenset({
    "air", "oak_planks", "oak_fence", "chiseled_deepslate", "water", "dirt_path",
    "cobblestone", "mossy_cobblestone", "stone_bricks",
})
WORD_ALTAR_LANDMARK = {
    "bridge": {"oak_planks": 15, "oak_fence": 10},
    "water": {"chiseled_deepslate": 12, "water": 3},
    "road": {"dirt_path": 5, "cobblestone": 3, "mossy_cobblestone": 5, "stone_bricks": 2},
}

# Block-light emitters used by the BFS.  Values are vanilla light levels;
# stateful blocks (lit=false, unlit candle) are handled in `_emission`.
LIGHT_EMITTERS = {
    "sea_lantern": 15, "glowstone": 15, "shroomlight": 15, "lantern": 15,
    "redstone_lamp": 15, "campfire": 15, "soul_campfire": 10,
    "soul_lantern": 10, "candle": 3,
}
# Support rules: hanging lanterns + chains need a block above; standing
# lanterns, candles, campfires, banners and bells need a block below.
HANGING_BLOCKS = frozenset({"lantern", "soul_lantern"})
SUPPORT_BELOW = frozenset({"candle", "campfire", "bell", "red_banner", "white_banner"})
NEEDS_ABOVE = frozenset({"chain"})

MIN_LIGHT = 2          # all interior air (y=1..5); 1.18+ hostiles need block light 0
CENTER_MIN_LIGHT = 8   # (13,1,13) teleport landing pad must be clearly lit
MAX_INTERIOR_DECOR = 600   # out of 3125 interior cells (19.2%) -- decor, not a maze
CENTER_CELLS = [(x, y, z) for x in range(12, 15) for z in range(12, 15) for y in (1, 2)]

# Landmark minimum block counts per room (the "read it at a glance" signature).
# Exact landmark positions are asserted in `_verify_landmark_structure`.
ROOM_LANDMARK_MIN = {
    "camp": {"campfire": 1, "hay_block": 5, "barrel": 7, "oak_fence": 11,
             "composter": 2, "lodestone": 1, "glowstone": 4, "lantern": 8,
             "dark_oak_log": 104, "mossy_cobblestone": 20},
    "entrance": {"gold_block": 130, "cut_copper": 70, "oxidized_copper": 30,
                 "red_carpet": 32, "red_banner": 4, "chain": 8,
                 "sea_lantern": 9, "lantern": 5, "chiseled_deepslate": 60},
    "combat_a": {"shroomlight": 5, "weathered_copper": 12, "exposed_copper": 12,
                 "chain": 8, "cobbled_deepslate": 100, "deepslate_bricks": 100,
                 "lantern": 13, "cracked_stone_bricks": 20},
    "combat_b": {"sea_lantern": 17, "polished_blackstone_bricks": 16,
                 "chiseled_polished_blackstone": 30, "polished_blackstone": 20,
                 "chain": 8, "blackstone": 20},
    "elite": {"redstone_lamp": 20, "gilded_blackstone": 40, "gold_block": 5,
              "iron_bars": 48, "lantern": 5, "chiseled_polished_blackstone": 20},
    "rest": {"dark_oak_log": 60, "stripped_dark_oak_log": 16, "campfire": 4,
             "hay_block": 8, "barrel": 4, "red_carpet": 32, "glowstone": 4,
             "lantern": 11, "dark_oak_planks": 20},
    "event": {"candle": 17, "soul_lantern": 4, "sea_lantern": 9,
              "deepslate_tiles": 40, "chiseled_deepslate": 20},
    "shop": {"red_wool": 14, "white_wool": 14, "oak_fence": 24,
             "oak_planks": 10, "barrel": 11, "bell": 1, "red_banner": 1,
             "white_banner": 1, "hay_block": 3, "candle": 1, "lantern": 7},
    "fork": {"gold_block": 21, "sea_lantern": 13, "cut_copper": 40,
             "chiseled_deepslate": 30, "lantern": 13, "stone_bricks": 20},
    "boss": {"gold_block": 28, "gilded_blackstone": 40, "shroomlight": 30,
             "polished_blackstone": 20, "chiseled_polished_blackstone": 20,
             "red_banner": 2, "chain": 8, "lantern": 5},
}

# Default shell materials (each builder overrides what its theme needs).
WALL_BASE = "deepslate_bricks"
WALL_MAIN = "stone_bricks"
TRIM = "chiseled_deepslate"
CEILING = "deepslate_tiles"
ROOF = "deepslate_tiles"
PILLAR = "polished_blackstone"
PILLAR_BASE = "chiseled_polished_blackstone"


# --------------------------------------------------------------------------- helpers
def _state(room: Structure, x: int, y: int, z: int) -> tuple[str, dict[str, str]]:
    """(short block id, properties) at a cell; out-of-range/missing reads air."""
    sid = room._blocks.get((x, y, z))
    if sid is None:
        return "air", {}
    name, props = room._palette[sid]
    return name.split(":", 1)[1], props


def _fill(room: Structure, x0: int, y0: int, z0: int, x1: int, y1: int, z1: int,
          block: str, props: dict[str, str] | None = None) -> None:
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                room.set_block(x, y, z, block, props)


def _gate(room: Structure, side: str, lamp_block: str = "sea_lantern",
          lamp_props: dict[str, str] | None = None,
          frame_block: str = "chiseled_deepslate") -> None:
    """3x3 iron-bar gate at the wall plane, framed by 1-wide stone/copper
    jambs and a lintel whose centre is a full-cube lamp (never a lantern:
    the cell under the lintel is the iron-bar opening)."""
    sx, _, sz = ROOM_SIZE
    if side in ("n", "s"):
        z = 0 if side == "n" else sz - 1
        for x in range(11, 16):
            for y in range(1, 5):
                if 12 <= x <= 14 and y <= 3:
                    room.set_block(x, y, z, "iron_bars")
                elif x in (11, 15) or y == 4:
                    room.set_block(x, y, z, frame_block)
        room.set_block(13, 4, z, lamp_block, lamp_props)
    else:
        x = 0 if side == "w" else sx - 1
        for z in range(11, 16):
            for y in range(1, 5):
                if 12 <= z <= 14 and y <= 3:
                    room.set_block(x, y, z, "iron_bars")
                elif z in (11, 15) or y == 4:
                    room.set_block(x, y, z, frame_block)
        room.set_block(x, 4, 13, lamp_block, lamp_props)


def _shell(room: Structure, floor_fn, gates, pillars=(),
           lamp_block: str = "shroomlight", lamp_props: dict[str, str] | None = None,
           gate_frame: str | None = None,
           wall_base: str = WALL_BASE, wall_main: str = WALL_MAIN,
           trim: str = TRIM, ceiling: str = CEILING, roof: str = ROOF,
           pillar_base: str = PILLAR_BASE, pillar_block: str = PILLAR) -> Structure:
    """Closed 27x8x27 room: floor, interior air, ceiling, roof, 5-high walls,
    gates / wall-centre lamps and interior pillars."""
    sx, _, sz = ROOM_SIZE
    gate_frame = gate_frame or trim
    for x in range(sx):
        for z in range(sz):
            room.set_block(x, 0, z, floor_fn(x, z))
            room.set_block(x, 6, z, ceiling)
            room.set_block(x, 7, z, roof)
            for y in range(1, 6):
                edge = x in (0, sx - 1) or z in (0, sz - 1)
                if not edge:
                    room.set_block(x, y, z, "air")
                elif y <= 2:
                    room.set_block(x, y, z, wall_base)
                elif y == 3:
                    room.set_block(x, y, z, trim)
                else:
                    room.set_block(x, y, z, wall_main)
    for side in ("n", "s", "e", "w"):
        if side in gates:
            _gate(room, side, lamp_block, lamp_props, gate_frame)
        elif side in ("n", "s"):
            room.set_block(13, 4, 0 if side == "n" else sz - 1, lamp_block, lamp_props)
        else:
            room.set_block(0 if side == "w" else sx - 1, 4, 13, lamp_block, lamp_props)
    for px, pz in pillars:
        for y in range(1, 6):
            room.set_block(px, y, pz, pillar_base if y == 1 else pillar_block)
    return room


def _wall_pilasters(room: Structure, xs=(7, 19), zs=(7, 19),
                    block: str = "chiseled_deepslate", y0: int = 1, y1: int = 5) -> None:
    """Vertical pilaster strips on the four walls (outside the gate frames)."""
    for x in xs:
        for z in (0, 26):
            for y in range(y0, y1 + 1):
                room.set_block(x, y, z, block)
    for z in zs:
        for x in (0, 26):
            for y in range(y0, y1 + 1):
                room.set_block(x, y, z, block)


def _wall_corners(room: Structure, block: str, y0: int = 1, y1: int = 5) -> None:
    for x in (0, 26):
        for z in (0, 26):
            for y in range(y0, y1 + 1):
                room.set_block(x, y, z, block)


def _hang(room: Structure, coords, block: str = "lantern", y: int = 5) -> None:
    """Hanging lanterns/soul lanterns (`hanging=true`); support above is
    checked by verify."""
    for x, z in coords:
        room.set_block(x, y, z, block, {"hanging": "true", "waterlogged": "false"})


def _chain(room: Structure, coords, ys=(5, 4)) -> None:
    for x, z in coords:
        for y in ys:
            room.set_block(x, y, z, "chain")


def _banner(room: Structure, x: int, z: int, block: str = "red_banner",
            rotation: int = 0) -> None:
    """Standing banner at y=1 (renders 2 tall, non-solid).  rotation:
    0 = faces south (+z), 4 = west, 8 = north, 12 = east."""
    room.set_block(x, 1, z, block, {"rotation": str(rotation)})


def _candle(room: Structure, x: int, y: int, z: int, count: int = 4) -> None:
    room.set_block(x, y, z, "candle",
                   {"candles": str(count), "lit": "true", "waterlogged": "false"})


def _campfire(room: Structure, x: int, z: int) -> None:
    # 只写 lit：1.20.1 放置时会把 signal_fire 按「下方是否干草块」重置为 false，
    # 模板里写 true 只是假象（B5 实机探针证实 campfire[lit=true,signal_fire=true] 查不到）。
    room.set_block(x, 1, z, "campfire", {"lit": "true"})


def _floor_lamp(room: Structure, x: int, z: int) -> None:
    room.set_block(x, 0, z, "redstone_lamp", {"lit": "true"})


# Blocks fences / iron bars do NOT attach to (everything else in the palette is
# a full solid cube they connect to); bars attach to bars, fences to fences.
NON_ATTACH = frozenset({
    "air", "lantern", "soul_lantern", "campfire", "candle", "chain",
    "red_carpet", "red_banner", "white_banner", "bell", "iron_bars", "oak_fence",
})
BARS_ATTACH = frozenset(ALLOWED_BLOCKS - NON_ATTACH) | {"iron_bars"}
FENCE_ATTACH = frozenset(ALLOWED_BLOCKS - NON_ATTACH) | {"oak_fence"}


def _expected_connections(room: Structure, x: int, y: int, z: int,
                          attach: frozenset[str]) -> dict[str, str]:
    props: dict[str, str] = {}
    for key, (dx, dz) in (("north", (0, -1)), ("east", (1, 0)),
                          ("south", (0, 1)), ("west", (-1, 0))):
        props[key] = "true" if _state(room, x + dx, y, z + dz)[0] in attach else "false"
    return props


def _auto_connect(room: Structure, block: str, attach: frozenset[str]) -> None:
    """Bake explicit n/e/s/w connection states into fences and iron bars so
    they render as connected rails / grates even if template placement does
    not trigger neighbour shape updates; vanilla recomputation agrees with
    these states because the neighbours are fixed."""
    for (x, y, z), sid in list(room._blocks.items()):
        short = room._palette[sid][0].split(":", 1)[1]
        if short != block:
            continue
        new = _expected_connections(room, x, y, z, attach)
        new["waterlogged"] = "false"
        room.set_block(x, y, z, block, new)


# --------------------------------------------------------------------------- builders
def build_camp() -> Structure:
    """营火广场: grass + mossy stone plaza, cobble campfire ring, lodestone
    stele, timber posts, fences / barrels / hay / composters."""
    def floor(x, z):
        if 7 <= x <= 9 and 16 <= z <= 18:
            return "cobblestone"                 # campfire circle
        if x in (8, 9, 15, 16) and 16 <= z <= 19:
            return "cobblestone"                 # path from centre to fire
        if 12 <= x <= 14 and 12 <= z <= 14:
            return "stone_bricks"                # teleport landing pad
        if x == 13 or z == 13:
            return "stone_bricks"                # cross path to spawns
        if 10 <= x <= 16 and 10 <= z <= 16:
            return "mossy_cobblestone"           # inner ring
        if (x * 3 + z * 5) % 11 == 0:
            return "mossy_cobblestone"
        return "grass_block"

    room = Structure(ROOM_SIZE)
    _shell(room, floor, GATES["camp"], pillars=ROOM_PILLARS["camp"],
           lamp_block="glowstone", gate_frame="spruce_log",
           wall_base="cobblestone", wall_main="spruce_planks", trim="spruce_log",
           ceiling="spruce_planks", pillar_base="spruce_log",
           pillar_block="stripped_spruce_log")
    # mossy patches on the lower wall (outside the gate frame zone)
    for x in range(27):
        for z in (0, 26):
            if 10 <= x <= 16:
                continue
            for y in (1, 2):
                if (x * 2 + z) % 7 == 0:
                    room.set_block(x, y, z, "mossy_cobblestone")
    for z in range(27):
        for x in (0, 26):
            if 10 <= z <= 16:
                continue
            for y in (1, 2):
                if (x * 2 + z) % 7 == 0:
                    room.set_block(x, y, z, "mossy_cobblestone")
    # timber frame: posts on the wall plane + corner posts
    _wall_pilasters(room, xs=(7, 19), zs=(7, 19), block="spruce_log")
    _wall_corners(room, "spruce_log")
    # ceiling: dark-oak beam grid (flush at y=6), flush beams at x/z 7,19
    for i in range(27):
        for z in (7, 19):
            room.set_block(i, 6, z, "dark_oak_log")
        for x in (7, 19):
            room.set_block(x, 6, i, "dark_oak_log")
    # pillar tops: standing lanterns on the 4 stripped posts
    for px, pz in ROOM_PILLARS["camp"]:
        room.set_block(px, 5, pz, "lantern")
    # lodestone stele on the north axis (outside the spawn grid / path)
    room.set_block(13, 1, 8, "chiseled_deepslate")
    room.set_block(13, 2, 8, "lodestone")
    for x in (11, 15):
        room.set_block(x, 1, 8, "stone_bricks")
        room.set_block(x, 2, 8, "lantern")
    # campfire circle: campfire + log / hay seats
    _campfire(room, 8, 17)
    room.set_block(8, 1, 16, "spruce_log")
    room.set_block(7, 1, 17, "hay_block")
    room.set_block(8, 1, 18, "hay_block")
    # south-east: fenced supply pen
    for x, z in ((19, 19), (20, 19), (21, 19), (19, 20), (19, 21), (19, 22)):
        room.set_block(x, 1, z, "oak_fence")
    for x, z in ((20, 21), (21, 21)):
        room.set_block(x, 1, z, "barrel")
    room.set_block(20, 1, 22, "composter")
    room.set_block(21, 1, 22, "hay_block")
    # north-west: fence row, barrels and hay
    for x in range(4, 9):
        room.set_block(x, 1, 2, "oak_fence")
    room.set_block(5, 1, 3, "barrel")
    room.set_block(6, 1, 3, "barrel")
    room.set_block(7, 1, 3, "hay_block")
    room.set_block(5, 1, 6, "composter")
    # north-east: barrel / hay stack
    room.set_block(20, 1, 5, "barrel")
    room.set_block(21, 1, 5, "barrel")
    room.set_block(20, 1, 6, "barrel")
    room.set_block(21, 1, 6, "hay_block")
    # warm hanging lanterns: centre chandelier + one over the campfire
    _hang(room, [(13, 13), (8, 17)])
    return room


def build_entrance() -> Structure:
    """锈铁门廊 · 金币十字: gold cross inlaid in a deepslate floor, copper
    ring frame, copper-green pillars with cut-copper caps, gold wall band, red
    carpet runners, red banners and chains flanking both gates."""
    def floor(x, z):
        if x in (0, 26) or z in (0, 26):
            return "deepslate_tiles"
        if 12 <= x <= 14 and 12 <= z <= 14:
            return "gold_block"                  # gold landing pad (centre 3x3)
        if x == 13 or z == 13:
            return "gold_block"                  # gold coin cross
        if 10 <= x <= 16 and 10 <= z <= 16:
            return "polished_deepslate"
        if x in (9, 17) or z in (9, 17):
            return "cut_copper"                  # copper ring frame
        return "deepslate_tiles" if (x // 2 + z // 2) % 2 == 0 else "polished_deepslate"

    room = Structure(ROOM_SIZE)
    _shell(room, floor, GATES["entrance"], pillars=ROOM_PILLARS["entrance"],
           lamp_block="sea_lantern", gate_frame="oxidized_copper",
           wall_base="deepslate_tiles", wall_main="polished_deepslate",
           trim="gold_block", ceiling="deepslate_tiles",
           pillar_base="chiseled_deepslate", pillar_block="oxidized_copper")
    # green-copper pillars with cut-copper caps
    for px, pz in ROOM_PILLARS["entrance"]:
        room.set_block(px, 5, pz, "cut_copper")
    # chiseled pilasters + corner quoins
    _wall_pilasters(room, xs=(6, 20), zs=(6, 20), block="chiseled_deepslate")
    _wall_corners(room, "chiseled_deepslate")
    # ceiling: cut-copper cross, chiseled centre square, sea lantern hub,
    # four sea-lantern corner lamps
    for i in range(27):
        room.set_block(13, 6, i, "cut_copper")
        room.set_block(i, 6, 13, "cut_copper")
    for x in range(12, 15):
        for z in range(12, 15):
            room.set_block(x, 6, z, "chiseled_deepslate")
    room.set_block(13, 6, 13, "sea_lantern")
    for x, z in ((8, 8), (18, 8), (8, 18), (18, 18)):
        room.set_block(x, 6, z, "sea_lantern")
    # red carpet runners along both gate corridors (spawn cross excluded)
    for x in (11, 15):
        for z in list(range(2, 10)) + list(range(17, 25)):
            room.set_block(x, 1, z, "red_carpet")
    # red banners flanking each gate, facing the room centre
    for x in (10, 16):
        _banner(room, x, 2, "red_banner", rotation=0)     # faces south (center)
        _banner(room, x, 24, "red_banner", rotation=8)    # faces north (center)
    # rusted iron chains flanking both gates (from the ceiling)
    _chain(room, [(11, 1), (15, 1), (11, 25), (15, 25)])
    # hanging lanterns: 4 corners + centre
    _hang(room, [(5, 5), (21, 5), (5, 21), (21, 21), (13, 13)])
    return room


def build_combat_a() -> Structure:
    """锈铁斗场 · 叠墙: stone / cracked-stone arena floor with a weathered
    copper ring and shroomlight embers, layered walls (cobbled plinth, rust
    band, chiseled pilasters, deepslate-brick cornice), chandeliers and gate
    chains."""
    def floor(x, z):
        if x in (0, 26) or z in (0, 26):
            return "deepslate_tiles"
        if 11 <= x <= 15 and 11 <= z <= 15:
            if (x, z) == (13, 13):
                return "chiseled_deepslate"
            return "cobbled_deepslate"
        if max(abs(x - 13), abs(z - 13)) == 7:
            if (x, z) in ((6, 6), (20, 6), (6, 20), (20, 20)):
                return "chiseled_deepslate"
            return "cut_copper" if (x == 13 or z == 13) else "weathered_copper"
        if x == 13 or z == 13:
            return "polished_deepslate"
        return "stone_bricks" if (x // 2 + z // 2) % 2 == 0 else "cracked_stone_bricks"

    room = Structure(ROOM_SIZE)
    _shell(room, floor, GATES["combat_a"], pillars=(),
           lamp_block="shroomlight", gate_frame="exposed_copper",
           wall_base="cobbled_deepslate", wall_main="stone_bricks",
           trim="weathered_copper", ceiling="deepslate_tiles")
    # "layered wall": plinth (y=1) + cornice (y=5) one block proud of the wall,
    # leaving the 3-wide gate approaches open (x=11..15 at z=1/25)
    for z in range(1, 26):
        for x in (1, 25):
            room.set_block(x, 1, z, "cobbled_deepslate")
            room.set_block(x, 5, z, "deepslate_bricks")
    for x in list(range(1, 11)) + list(range(16, 26)):
        for z in (1, 25):
            room.set_block(x, 1, z, "cobbled_deepslate")
            room.set_block(x, 5, z, "deepslate_bricks")
    # chiseled pilasters + corner quoins on the wall plane
    _wall_pilasters(room, xs=(7, 19), zs=(7, 19), block="chiseled_deepslate")
    _wall_corners(room, "chiseled_deepslate")
    # ceiling: deepslate-brick ring, chiseled cross, centre chandelier
    for x in range(27):
        for z in range(27):
            if max(abs(x - 13), abs(z - 13)) == 6:
                room.set_block(x, 6, z, "deepslate_bricks")
    for i in range(27):
        room.set_block(13, 6, i, "chiseled_deepslate")
        room.set_block(i, 6, 13, "chiseled_deepslate")
    # rusted chains flanking both gates
    _chain(room, [(11, 1), (15, 1), (11, 25), (15, 25)])
    # lanterns: 4 corners + centre chandelier + 8 under the cornice
    _hang(room, [(5, 5), (21, 5), (5, 21), (21, 21), (13, 13)])
    _hang(room, [(7, 1), (19, 1), (7, 25), (19, 25),
                 (1, 7), (1, 19), (25, 7), (25, 19)], y=4)
    # shroomlight embers inlaid in the arena floor
    for x, z in ((8, 13), (18, 13), (13, 8), (13, 18)):
        room.set_block(x, 0, z, "shroomlight")
    return room


def build_combat_b() -> Structure:
    """黑石斗场 · 四柱: blackstone / polished-blackstone checker, a square
    polished-brick ring linking four sea-lantern-topped pillars, chiseled
    cross, blackstone walls with chiseled pilasters."""
    def floor(x, z):
        if x in (0, 26) or z in (0, 26):
            return "deepslate_tiles"
        if max(abs(x - 13), abs(z - 13)) == 6:
            if x == 13 or z == 13:
                return "sea_lantern"
            return "polished_blackstone_bricks"
        if 11 <= x <= 15 and 11 <= z <= 15:
            if (x, z) == (13, 13):
                return "chiseled_polished_blackstone"
            if (x, z) in ((11, 11), (15, 11), (11, 15), (15, 15)):
                return "sea_lantern"
            return "polished_blackstone"
        if x == 13 or z == 13:
            return "chiseled_polished_blackstone"
        return "blackstone" if (x // 2 + z // 2) % 2 == 0 else "polished_blackstone"

    room = Structure(ROOM_SIZE)
    _shell(room, floor, GATES["combat_b"], pillars=ROOM_PILLARS["combat_b"],
           lamp_block="sea_lantern", gate_frame="chiseled_polished_blackstone",
           wall_base="blackstone", wall_main="polished_blackstone_bricks",
           trim="chiseled_polished_blackstone", ceiling="deepslate_tiles",
           pillar_base="chiseled_polished_blackstone",
           pillar_block="polished_blackstone")
    # four pillars: chiseled base, polished shaft, chiseled band, sea-lantern lamp
    for px, pz in ROOM_PILLARS["combat_b"]:
        room.set_block(px, 4, pz, "chiseled_polished_blackstone")
        room.set_block(px, 5, pz, "sea_lantern")
    _wall_pilasters(room, xs=(7, 19), zs=(7, 19), block="chiseled_polished_blackstone")
    _wall_corners(room, "chiseled_polished_blackstone")
    # ceiling: polished ring + chiseled cross + sea-lantern hub
    for x in range(27):
        for z in range(27):
            if max(abs(x - 13), abs(z - 13)) == 6:
                room.set_block(x, 6, z, "polished_blackstone")
    for i in range(27):
        room.set_block(13, 6, i, "chiseled_polished_blackstone")
        room.set_block(i, 6, 13, "chiseled_polished_blackstone")
    room.set_block(13, 6, 13, "sea_lantern")
    _chain(room, [(11, 1), (15, 1), (11, 25), (15, 25)])
    _hang(room, [(5, 5), (21, 5), (5, 21), (21, 21), (13, 13)])
    return room


def build_elite() -> Structure:
    """红石灯角斗场: gilded / polished-blackstone floor with a gilded ring and
    eight lit redstone lamps, four pillars with gold bands and redstone-lamp
    tops, iron-bar beast cages in the corners, redstone lamps under the
    ceiling."""
    def floor(x, z):
        if x in (0, 26) or z in (0, 26):
            return "deepslate_tiles"
        if max(abs(x - 13), abs(z - 13)) == 5:
            return "gilded_blackstone"
        if 11 <= x <= 15 and 11 <= z <= 15:
            return "polished_blackstone"
        if x == 13 or z == 13:
            return "deepslate_tiles"
        return "gilded_blackstone" if (x // 2 + z // 2) % 2 == 0 else "polished_blackstone"

    room = Structure(ROOM_SIZE)
    _shell(room, floor, GATES["elite"], pillars=ROOM_PILLARS["elite"],
           lamp_block="redstone_lamp", lamp_props={"lit": "true"},
           gate_frame="gilded_blackstone",
           wall_base="blackstone", wall_main="polished_blackstone",
           trim="gilded_blackstone", ceiling="deepslate_tiles",
           pillar_base="chiseled_polished_blackstone",
           pillar_block="polished_blackstone")
    # pillars: gold band at y=4, lit redstone lamp on top
    for px, pz in ROOM_PILLARS["elite"]:
        room.set_block(px, 4, pz, "gold_block")
        room.set_block(px, 5, pz, "redstone_lamp", {"lit": "true"})
    _wall_pilasters(room, xs=(6, 20), zs=(6, 20), block="chiseled_polished_blackstone")
    _wall_corners(room, "chiseled_polished_blackstone")
    # ceiling: gilded ring, redstone-lamp cross lamps + centre lamp
    for x in range(27):
        for z in range(27):
            if max(abs(x - 13), abs(z - 13)) == 4:
                room.set_block(x, 6, z, "gilded_blackstone")
    for x, z in ((8, 8), (18, 8), (8, 18), (18, 18), (13, 13)):
        room.set_block(x, 6, z, "redstone_lamp", {"lit": "true"})
    # floor: lit redstone lamps on the ring cardinals + centre-square corners
    for x, z in ((13, 8), (13, 18), (8, 13), (18, 13),
                 (11, 11), (15, 11), (11, 15), (15, 15)):
        _floor_lamp(room, x, z)
    room.set_block(13, 0, 13, "gold_block")
    # corner beast cages: 2x2x3 iron-bar boxes
    for ox, oz in ((2, 2), (23, 2), (2, 23), (23, 23)):
        for x in (ox, ox + 1):
            for z in (oz, oz + 1):
                for y in (1, 2, 3):
                    room.set_block(x, y, z, "iron_bars")
    _hang(room, [(5, 5), (21, 5), (5, 21), (21, 21), (13, 13)])
    return room


def build_rest() -> Structure:
    """深色橡木 · 营火长廊: dark-oak / spruce floor with stripped-log runners,
    four dark-oak posts carrying two long beams, six lanterns under the beams,
    four campfires with hay seats and supply barrels, red carpet at both
    approaches."""
    def floor(x, z):
        if x in (0, 26) or z in (0, 26):
            return "deepslate_bricks"
        if 11 <= x <= 15 and 11 <= z <= 15:
            if (x, z) == (13, 13):
                return "chiseled_deepslate"
            return "dark_oak_planks"
        if x == 13 or z == 13:
            return "stripped_dark_oak_log"
        return "dark_oak_planks" if (x // 2 + z // 2) % 2 == 0 else "spruce_planks"

    room = Structure(ROOM_SIZE)
    _shell(room, floor, GATES["rest"], pillars=ROOM_PILLARS["rest"],
           lamp_block="glowstone", gate_frame="dark_oak_log",
           wall_base="deepslate_bricks", wall_main="dark_oak_planks",
           trim="dark_oak_log", ceiling="spruce_planks",
           pillar_base="dark_oak_log", pillar_block="stripped_dark_oak_log")
    # timber posts on the wall plane + corner posts
    _wall_pilasters(room, xs=(7, 19), zs=(7, 19), block="dark_oak_log")
    _wall_corners(room, "dark_oak_log")
    # long dark-oak beams at y=5 (z=8,18) carried by the four posts; flush
    # ceiling beams above them at y=6
    for x in range(5, 22):
        for z in (8, 18):
            room.set_block(x, 5, z, "dark_oak_log")
            room.set_block(x, 6, z, "dark_oak_log")
    # four hearths: campfire + hay seats + supply barrel
    for x in (7, 19):
        for z in (8, 18):
            _campfire(room, x, z)
            room.set_block(x, 1, z - 1, "hay_block")
            room.set_block(x, 1, z + 1, "hay_block")
    for x, z in ((9, 8), (17, 8), (9, 18), (17, 18)):
        room.set_block(x, 1, z, "barrel")
    # red carpet runners at both approaches
    for x in (11, 15):
        for z in list(range(2, 10)) + list(range(17, 25)):
            room.set_block(x, 1, z, "red_carpet")
    # lanterns: 4 corners, centre chandelier, 6 under the beams
    _hang(room, [(5, 5), (21, 5), (5, 21), (21, 21), (13, 13)])
    _hang(room, [(8, 8), (13, 8), (18, 8), (8, 18), (13, 18), (18, 18)], y=4)
    return room


def build_event() -> Structure:
    """三阶蜡烛祭坛: deepslate floor with sea-lantern inlays, a three-tier
    deepslate altar on the west side stacked with 17 candle clusters and a soul
    lantern, two candle shrines and a soul-lantern way-shrine to the east."""
    def floor(x, z):
        if x in (0, 26) or z in (0, 26):
            return "deepslate_tiles"
        if 11 <= x <= 15 and 11 <= z <= 15:
            if (x, z) in ((11, 11), (15, 11), (11, 15), (15, 15)):
                return "sea_lantern"
            if (x, z) in ((12, 13), (14, 13), (13, 12), (13, 14), (13, 13)):
                return "chiseled_deepslate"
            return "deepslate_tiles"
        if x == 13 or z == 13:
            return "deepslate_tiles"
        return "polished_deepslate" if (x // 2 + z // 2) % 2 == 0 else "deepslate_bricks"

    room = Structure(ROOM_SIZE)
    _shell(room, floor, GATES["event"], pillars=ROOM_PILLARS["event"],
           lamp_block="sea_lantern", gate_frame="chiseled_deepslate",
           wall_base="deepslate_bricks", wall_main="polished_deepslate",
           trim="chiseled_deepslate", ceiling="deepslate_tiles",
           pillar_base="chiseled_deepslate", pillar_block="polished_blackstone")
    _wall_pilasters(room, xs=(7, 19), zs=(7, 19), block="chiseled_deepslate")
    _wall_corners(room, "chiseled_deepslate")
    # ceiling: chiseled ring, sea-lantern hub + 4 corner lamps
    for x in range(27):
        for z in range(27):
            if max(abs(x - 13), abs(z - 13)) == 4:
                room.set_block(x, 6, z, "chiseled_deepslate")
    for x, z in ((8, 8), (18, 8), (8, 18), (18, 18), (13, 13)):
        room.set_block(x, 6, z, "sea_lantern")
    # three-tier altar on the west side (x=5..8, z=10..16)
    for x in range(5, 9):
        for z in range(10, 17):
            room.set_block(x, 1, z, "deepslate_tiles")
    for x in range(5, 8):
        for z in range(11, 16):
            room.set_block(x, 2, z, "polished_deepslate")
    for x in range(5, 7):
        for z in range(12, 15):
            room.set_block(x, 3, z, "chiseled_deepslate")
    # tier 1 top (y=2): candle clusters on the exposed rim
    _candle(room, 8, 2, 10, 2)
    _candle(room, 8, 2, 13, 4)
    _candle(room, 8, 2, 16, 2)
    _candle(room, 5, 2, 10, 1)
    _candle(room, 5, 2, 16, 1)
    # tier 2 top (y=3): candle clusters on the exposed rim
    _candle(room, 7, 3, 11, 3)
    _candle(room, 7, 3, 13, 4)
    _candle(room, 7, 3, 15, 3)
    _candle(room, 5, 3, 11, 2)
    _candle(room, 5, 3, 15, 2)
    # tier 3 top (y=4): soul lantern + candle crowns
    room.set_block(5, 4, 13, "soul_lantern")
    _candle(room, 5, 4, 12, 4)
    _candle(room, 5, 4, 14, 4)
    _candle(room, 6, 4, 12, 2)
    _candle(room, 6, 4, 14, 2)
    _candle(room, 6, 4, 13, 4)
    # floor-level soul lanterns at the altar's back corners
    room.set_block(4, 1, 10, "soul_lantern")
    room.set_block(4, 1, 16, "soul_lantern")
    # east side: two candle shrines + a soul-lantern way-shrine
    for z in (9, 17):
        room.set_block(21, 1, z, "chiseled_deepslate")
        _candle(room, 21, 2, z, 4)
    room.set_block(22, 1, 13, "chiseled_deepslate")
    room.set_block(22, 2, 13, "soul_lantern")
    _hang(room, [(5, 5), (21, 5), (5, 21), (21, 21), (13, 13)])
    return room


def build_shop() -> Structure:
    """木板摊位 · 红白棚: two timber market stalls with red/white wool
    awnings, fence-post frames and counters full of goods, under-awning
    lanterns, a bell post, crate/hay stacks, red + white banners at the south
    approach."""
    def floor(x, z):
        if x in (0, 26) or z in (0, 26):
            return "stone_bricks"
        if 11 <= x <= 15 and 11 <= z <= 15:
            if (x, z) == (13, 13):
                return "chiseled_deepslate"
            return "dark_oak_planks"
        if x == 13 or z == 13:
            return "stripped_oak_log"
        return "spruce_planks" if (x // 2 + z // 2) % 2 == 0 else "oak_planks"

    room = Structure(ROOM_SIZE)
    _shell(room, floor, GATES["shop"], pillars=ROOM_PILLARS["shop"],
           lamp_block="glowstone", gate_frame="oak_log",
           wall_base="stone_bricks", wall_main="oak_planks",
           trim="stripped_oak_log", ceiling="spruce_planks",
           pillar_base="spruce_log", pillar_block="stripped_oak_log")
    _wall_pilasters(room, xs=(7, 19), zs=(7, 19), block="spruce_log")
    _wall_corners(room, "oak_log")
    # two stalls: x=5..11 (west) and x=15..21 (east), z=6..9
    for x0 in (5, 15):
        for x in range(x0, x0 + 7):
            for z in range(6, 10):
                # red / white striped awning at y=4
                room.set_block(x, 4, z, "red_wool" if x % 2 == 0 else "white_wool")
        # fence-post frame (4 corners, y=1..3)
        for px in (x0, x0 + 6):
            for pz in (6, 9):
                for y in (1, 2, 3):
                    room.set_block(px, y, pz, "oak_fence")
        # counter at z=8
        for x in range(x0 + 1, x0 + 6):
            room.set_block(x, 1, 8, "oak_planks")
    # west stall goods: cloth, hay, barrel, candle
    room.set_block(6, 2, 8, "barrel")
    room.set_block(7, 2, 8, "hay_block")
    room.set_block(8, 2, 8, "red_wool")
    room.set_block(9, 2, 8, "white_wool")
    _candle(room, 10, 2, 8, 2)
    for x, z in ((6, 6), (7, 6), (9, 6), (8, 7)):
        room.set_block(x, 1, z, "barrel")
    # east stall goods: grain, barrels, cloth
    room.set_block(16, 2, 8, "hay_block")
    room.set_block(17, 2, 8, "hay_block")
    room.set_block(18, 2, 8, "barrel")
    room.set_block(19, 2, 8, "barrel")
    room.set_block(20, 2, 8, "red_wool")
    for x, z in ((16, 6), (17, 6), (19, 6)):
        room.set_block(x, 1, z, "barrel")
    room.set_block(18, 1, 7, "hay_block")
    # under-awning hanging lanterns (supported by the awnings at y=4)
    _hang(room, [(8, 8), (18, 8)], y=3)
    # bell post south-west of centre
    room.set_block(8, 1, 20, "stripped_oak_log")
    room.set_block(8, 2, 20, "bell",
                   {"attachment": "floor", "facing": "north", "powered": "false"})
    # crate / hay stacks in the south-east corner
    room.set_block(20, 1, 21, "barrel")
    room.set_block(21, 1, 21, "barrel")
    room.set_block(20, 1, 22, "hay_block")
    room.set_block(21, 1, 22, "hay_block")
    # red + white banners facing the south gate (rotation 0 = faces south)
    _banner(room, 10, 23, "red_banner", rotation=0)
    _banner(room, 16, 23, "white_banner", rotation=0)
    _hang(room, [(5, 5), (21, 5), (5, 21), (21, 21), (13, 13)])
    return room


def build_fork() -> Structure:
    """四向门 · 中心圆盘: stone / polished-deepslate floor, a gold ring compass
    disc with sea-lantern cross, four gates each flanked by two chiseled posts
    with standing lanterns, four sea-lantern-topped copper-capped pillars."""
    def floor(x, z):
        if x in (0, 26) or z in (0, 26):
            return "deepslate_tiles"
        dx, dz = x - 13, z - 13
        r2 = dx * dx + dz * dz
        if r2 <= 13:
            if r2 in (0, 9, 10, 13):
                return "gold_block"             # outer gold ring + centre stud
            if r2 == 1:
                return "sea_lantern"            # inner cross inlay
            return "chiseled_deepslate"
        if x == 13 or z == 13:
            return "deepslate_tiles"
        return "stone_bricks" if (x // 2 + z // 2) % 2 == 0 else "polished_deepslate"

    room = Structure(ROOM_SIZE)
    _shell(room, floor, GATES["fork"], pillars=ROOM_PILLARS["fork"],
           lamp_block="sea_lantern", gate_frame="cut_copper",
           wall_base="polished_deepslate", wall_main="stone_bricks",
           trim="cut_copper", ceiling="deepslate_tiles",
           pillar_base="chiseled_deepslate", pillar_block="polished_blackstone")
    # pillars: copper band at y=4, sea-lantern lamp on top
    for px, pz in ROOM_PILLARS["fork"]:
        room.set_block(px, 4, pz, "cut_copper")
        room.set_block(px, 5, pz, "sea_lantern")
    _wall_pilasters(room, xs=(7, 19), zs=(7, 19), block="chiseled_deepslate")
    _wall_corners(room, "chiseled_deepslate")
    # ceiling: cut-copper cross, chiseled ring, sea-lantern hub
    for i in range(27):
        room.set_block(13, 6, i, "cut_copper")
        room.set_block(i, 6, 13, "cut_copper")
    for x in range(27):
        for z in range(27):
            if max(abs(x - 13), abs(z - 13)) == 4:
                room.set_block(x, 6, z, "chiseled_deepslate")
    room.set_block(13, 6, 13, "sea_lantern")
    # 8 gate posts: chiseled base + standing lantern, 1 cell beside each gate
    for x, z in ((11, 2), (15, 2), (11, 24), (15, 24),
                 (2, 11), (2, 15), (24, 11), (24, 15)):
        room.set_block(x, 1, z, "chiseled_deepslate")
        room.set_block(x, 2, z, "lantern")
    _hang(room, [(8, 8), (18, 8), (8, 18), (18, 18), (13, 13)])
    return room


def build_boss() -> Structure:
    """黑石王座 · 金块环 · 余烬: blackstone / deepslate-tiles floor with a
    gold-block ring, ember strips and embers flanking the boss spawn, a
    chiseled blackstone throne with gold crown and ember braziers on a raised
    dais, red banners, chains and a shroomlight-lit ceiling."""
    def floor(x, z):
        if x in (0, 26) or z in (0, 26):
            return "deepslate_tiles"
        if max(abs(x - 13), abs(z - 13)) == 6:
            return "gold_block"                 # gold-block ring
        if 11 <= x <= 15 and 11 <= z <= 15:
            if (x, z) == (13, 13):
                return "gilded_blackstone"
            if (x, z) in ((11, 11), (15, 11), (11, 15), (15, 15)):
                return "chiseled_polished_blackstone"
            return "polished_blackstone"
        if x == 13 or z == 13:
            return "deepslate_tiles"
        return "blackstone" if (x // 2 + z // 2) % 2 == 0 else "deepslate_tiles"

    room = Structure(ROOM_SIZE)
    _shell(room, floor, GATES["boss"], pillars=ROOM_PILLARS["boss"],
           lamp_block="shroomlight", gate_frame="gilded_blackstone",
           wall_base="blackstone", wall_main="polished_blackstone_bricks",
           trim="chiseled_polished_blackstone", ceiling="deepslate_tiles",
           pillar_base="chiseled_polished_blackstone",
           pillar_block="polished_blackstone")
    # pillars: gilded band at y=4, shroomlight ember brazier on top
    for px, pz in ROOM_PILLARS["boss"]:
        room.set_block(px, 4, pz, "gilded_blackstone")
        room.set_block(px, 5, pz, "shroomlight")
    _wall_pilasters(room, xs=(5, 21), zs=(5, 21), block="gilded_blackstone")
    _wall_corners(room, "chiseled_polished_blackstone")
    # north wall throne backdrop: gilded blackstone panel with chiseled cap,
    # keeping the wall lamp at (13,4,0) as a hidden shroomlight
    for x in range(10, 17):
        for y in (2, 3, 4):
            room.set_block(x, y, 0, "gilded_blackstone")
        room.set_block(x, 5, 0, "chiseled_polished_blackstone")
    room.set_block(13, 4, 0, "shroomlight")
    # ceiling: polished ring, chiseled ring, shroomlight hub
    for x in range(27):
        for z in range(27):
            if max(abs(x - 13), abs(z - 13)) == 6:
                room.set_block(x, 6, z, "polished_blackstone")
            elif max(abs(x - 13), abs(z - 13)) == 4:
                room.set_block(x, 6, z, "chiseled_polished_blackstone")
    room.set_block(13, 6, 13, "shroomlight")
    # raised dais (y=1, x=10..16, z=2..4); gold dais corners, chiseled front step
    for x in range(10, 17):
        for z in range(2, 5):
            if z == 4:
                room.set_block(x, 1, z, "chiseled_polished_blackstone")
            elif (x, z) in ((10, 2), (16, 2)):
                room.set_block(x, 1, z, "gilded_blackstone")
            else:
                room.set_block(x, 1, z, "polished_blackstone")
    # throne: chiseled back, polished mid, gilded crown bar, gold centre crest
    for x in (12, 13, 14):
        room.set_block(x, 2, 2, "chiseled_polished_blackstone")
        room.set_block(x, 3, 2, "polished_blackstone")
        room.set_block(x, 4, 2, "gilded_blackstone")
    room.set_block(12, 5, 2, "gilded_blackstone")
    room.set_block(13, 5, 2, "gold_block")
    room.set_block(14, 5, 2, "gilded_blackstone")
    room.set_block(13, 2, 3, "gilded_blackstone")       # seat
    room.set_block(12, 2, 3, "polished_blackstone")      # armrests
    room.set_block(14, 2, 3, "polished_blackstone")
    room.set_block(11, 2, 2, "shroomlight")              # ember braziers
    room.set_block(15, 2, 2, "shroomlight")
    # red banners flanking the dais, facing the arena
    _banner(room, 9, 2, "red_banner", rotation=0)
    _banner(room, 17, 2, "red_banner", rotation=0)
    # embers inlaid in the floor: strips at z=8/18 + 4 embers beside the boss spawn
    for z in (8, 18):
        for x in (2, 3, 4, 5, 21, 22, 23, 24):
            room.set_block(x, 0, z, "shroomlight")
    for x, z in ((11, 20), (15, 20), (11, 22), (15, 22)):
        room.set_block(x, 0, z, "shroomlight")
    # chains: behind the dais, mid-arena and flanking the south gate
    _chain(room, [(10, 1), (16, 1), (7, 13), (19, 13), (11, 25), (15, 25)])
    _hang(room, [(8, 8), (18, 8), (8, 18), (18, 18), (13, 13)])
    return room


BUILDERS = {
    "camp": build_camp,
    "entrance": build_entrance,
    "combat_a": build_combat_a,
    "combat_b": build_combat_b,
    "elite": build_elite,
    "rest": build_rest,
    "event": build_event,
    "shop": build_shop,
    "fork": build_fork,
    "boss": build_boss,
}


def build_room(name: str) -> Structure:
    if name not in BUILDERS:
        raise KeyError(f"unknown room {name!r}")
    room = BUILDERS[name]()
    # explicit connection states for gates (iron bars) and fences
    _auto_connect(room, "iron_bars", BARS_ATTACH)
    _auto_connect(room, "oak_fence", FENCE_ATTACH)
    return room


def build_all_rooms() -> dict[str, Structure]:
    return {name: build_room(name) for name in ROOM_ORDER}


# --------------------------------------------------------------------------- clearances
def _path_cells(name: str) -> set[tuple[int, int, int]]:
    """Centre 3x3 + every gate corridor (3 wide, gate -> centre), y=1..2."""
    cells: set[tuple[int, int, int]] = set(CENTER_CELLS)
    for side in GATES[name]:
        if side == "n":
            cells |= {(x, y, z) for x in range(12, 15) for z in range(1, 12) for y in (1, 2)}
        elif side == "s":
            cells |= {(x, y, z) for x in range(12, 15) for z in range(15, 26) for y in (1, 2)}
        elif side == "w":
            cells |= {(x, y, z) for x in range(1, 12) for z in range(12, 15) for y in (1, 2)}
        elif side == "e":
            cells |= {(x, y, z) for x in range(15, 26) for z in range(12, 15) for y in (1, 2)}
    return cells


def _spawn_pockets() -> set[tuple[int, int, int]]:
    """Every DEFAULT_SPAWNS cell at y=1..3 + 4-neighbours at y=1..2."""
    cells: set[tuple[int, int, int]] = set()
    for x, _, z in DEFAULT_SPAWNS:
        for y in (1, 2, 3):
            cells.add((x, y, z))
        for y in (1, 2):
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                cells.add((x + dx, y, z + dz))
    return cells


def _boss_pocket() -> set[tuple[int, int, int]]:
    """3x3x3 clear pocket around BOSS_SPAWN (boss room; boss adds reuse spawns)."""
    return {(x, y, z) for x in range(11, 16) for z in range(19, 22) for y in (1, 2, 3)}


def _playable_cells(name: str) -> set[tuple[int, int, int]]:
    cells = _path_cells(name) | _spawn_pockets()
    cells.add((13, 3, 20))                     # BOSS_SPAWN headroom (all rooms)
    if name == "boss":
        cells |= _boss_pocket()
    return cells


def _block_counts(room: Structure) -> dict[str, int]:
    counts: dict[str, int] = {}
    for sid in room._blocks.values():
        short = room._palette[sid][0].split(":", 1)[1]
        counts[short] = counts.get(short, 0) + 1
    return counts


def _emission(short: str, props: dict[str, str]) -> int:
    if short == "redstone_lamp":
        return 15 if props.get("lit") == "true" else 0
    if short == "campfire":
        return 15 if props.get("lit", "true") == "true" else 0
    if short == "candle":
        return 3 if props.get("lit") == "true" else 0
    return LIGHT_EMITTERS.get(short, 0)


def _light_levels(room: Structure) -> dict[tuple[int, int, int], int]:
    """Conservative block-light BFS: non-air cells are opaque, only y=1..5 air
    propagates; emitters sit in floor/ceiling/decor.  Returns levels for air
    cells (those at 0 are simply absent)."""
    air: set[tuple[int, int, int]] = set()
    emitters: list[tuple[int, int, int, int]] = []
    for (x, y, z), sid in room._blocks.items():
        short, props = room._palette[sid]
        short = short.split(":", 1)[1]
        if short == "air":
            air.add((x, y, z))
            continue
        em = _emission(short, props)
        if em > 0:
            emitters.append((x, y, z, em))
    levels: dict[tuple[int, int, int], int] = {}
    queue: deque[tuple[int, int, int]] = deque()
    for x, y, z, em in emitters:
        for nx, ny, nz in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z),
                           (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
            if 1 <= ny <= 5 and (nx, ny, nz) in air:
                cand = em - 1
                if cand > levels.get((nx, ny, nz), 0):
                    levels[(nx, ny, nz)] = cand
                    queue.append((nx, ny, nz))
    while queue:
        x, y, z = queue.popleft()
        lv = levels[(x, y, z)]
        if lv <= 1:
            continue
        for nx, ny, nz in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z),
                           (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
            if not (1 <= ny <= 5) or (nx, ny, nz) not in air:
                continue
            cand = lv - 1
            if cand > levels.get((nx, ny, nz), 0):
                levels[(nx, ny, nz)] = cand
                queue.append((nx, ny, nz))
    return levels


# --------------------------------------------------------------------------- verify
def _expect(room: Structure, x: int, y: int, z: int, block: str,
            problems: list[str]) -> None:
    got, _ = _state(room, x, y, z)
    if got != block:
        problems.append(f"landmark ({x},{y},{z}) is {got}, want {block}")


def _expect_props(room: Structure, x: int, y: int, z: int, block: str,
                  want: dict[str, str], problems: list[str]) -> None:
    got, props = _state(room, x, y, z)
    if got != block:
        problems.append(f"landmark ({x},{y},{z}) is {got}, want {block}")
        return
    for key, value in want.items():
        if props.get(key) != value:
            problems.append(
                f"landmark ({x},{y},{z}) {block} {key}={props.get(key)!r}, want {value!r}")


def _verify_landmark_structure(name: str, room: Structure) -> list[str]:
    p: list[str] = []
    if name == "camp":
        for x in range(4, 9):
            _expect(room, x, 1, 2, "oak_fence", p)
        for x, z in ((19, 19), (20, 19), (21, 19), (19, 20), (19, 21), (19, 22)):
            _expect(room, x, 1, z, "oak_fence", p)
        _expect_props(room, 8, 1, 17, "campfire", {"lit": "true"}, p)
        for x, z in ((7, 17), (8, 18)):
            _expect(room, x, 1, z, "hay_block", p)
        _expect(room, 8, 1, 16, "spruce_log", p)
        _expect(room, 13, 1, 8, "chiseled_deepslate", p)
        _expect(room, 13, 2, 8, "lodestone", p)
        for px, pz in ROOM_PILLARS["camp"]:
            _expect(room, px, 5, pz, "lantern", p)
    elif name == "entrance":
        for i in range(1, 26):
            _expect(room, 13, 0, i, "gold_block", p)
            _expect(room, i, 0, 13, "gold_block", p)
        for x in (11, 15):
            for z in list(range(2, 10)) + list(range(17, 25)):
                _expect(room, x, 1, z, "red_carpet", p)
        for x in (10, 16):
            _expect_props(room, x, 1, 2, "red_banner", {"rotation": "0"}, p)
            _expect_props(room, x, 1, 24, "red_banner", {"rotation": "8"}, p)
        for px, pz in ROOM_PILLARS["entrance"]:
            _expect(room, px, 1, pz, "chiseled_deepslate", p)
            _expect(room, px, 2, pz, "oxidized_copper", p)
            _expect(room, px, 5, pz, "cut_copper", p)
        for x, z in ((11, 1), (15, 1), (11, 25), (15, 25)):
            for y in (4, 5):
                _expect(room, x, y, z, "chain", p)
    elif name == "combat_a":
        for z in range(1, 26):
            for x in (1, 25):
                _expect(room, x, 1, z, "cobbled_deepslate", p)
                _expect(room, x, 5, z, "deepslate_bricks", p)
        for x in list(range(1, 11)) + list(range(16, 26)):
            for z in (1, 25):
                _expect(room, x, 1, z, "cobbled_deepslate", p)
                _expect(room, x, 5, z, "deepslate_bricks", p)
        for x, z in ((7, 1), (19, 1), (7, 25), (19, 25),
                     (1, 7), (1, 19), (25, 7), (25, 19)):
            _expect_props(room, x, 4, z, "lantern", {"hanging": "true"}, p)
        for x, z in ((8, 13), (18, 13), (13, 8), (13, 18)):
            _expect(room, x, 0, z, "shroomlight", p)
        for x, z in ((11, 1), (15, 1), (11, 25), (15, 25)):
            for y in (4, 5):
                _expect(room, x, y, z, "chain", p)
    elif name == "combat_b":
        for x in range(7, 20):
            for z in range(7, 20):
                if max(abs(x - 13), abs(z - 13)) != 6:
                    continue
                want = "sea_lantern" if (x == 13 or z == 13) else "polished_blackstone_bricks"
                _expect(room, x, 0, z, want, p)
        for px, pz in ROOM_PILLARS["combat_b"]:
            _expect(room, px, 1, pz, "chiseled_polished_blackstone", p)
            _expect(room, px, 2, pz, "polished_blackstone", p)
            _expect(room, px, 4, pz, "chiseled_polished_blackstone", p)
            _expect(room, px, 5, pz, "sea_lantern", p)
        for x, z in ((11, 11), (15, 11), (11, 15), (15, 15)):
            _expect(room, x, 0, z, "sea_lantern", p)
        _expect(room, 13, 0, 13, "chiseled_polished_blackstone", p)
    elif name == "elite":
        for x in range(8, 19):
            for z in range(8, 19):
                if max(abs(x - 13), abs(z - 13)) != 5:
                    continue
                if (x, z) in ((8, 13), (18, 13), (13, 8), (13, 18)):
                    _expect_props(room, x, 0, z, "redstone_lamp", {"lit": "true"}, p)
                else:
                    _expect(room, x, 0, z, "gilded_blackstone", p)
        for x, z in ((11, 11), (15, 11), (11, 15), (15, 15)):
            _expect_props(room, x, 0, z, "redstone_lamp", {"lit": "true"}, p)
        _expect(room, 13, 0, 13, "gold_block", p)
        for px, pz in ROOM_PILLARS["elite"]:
            _expect(room, px, 1, pz, "chiseled_polished_blackstone", p)
            _expect(room, px, 4, pz, "gold_block", p)
            _expect_props(room, px, 5, pz, "redstone_lamp", {"lit": "true"}, p)
        for ox, oz in ((2, 2), (23, 2), (2, 23), (23, 23)):
            for x in (ox, ox + 1):
                for z in (oz, oz + 1):
                    for y in (1, 2, 3):
                        _expect(room, x, y, z, "iron_bars", p)
        for x, z in ((8, 8), (18, 8), (8, 18), (18, 18), (13, 13)):
            _expect_props(room, x, 6, z, "redstone_lamp", {"lit": "true"}, p)
    elif name == "rest":
        for x in range(5, 22):
            for z in (8, 18):
                _expect(room, x, 5, z, "dark_oak_log", p)
                _expect(room, x, 6, z, "dark_oak_log", p)
        for x in (7, 19):
            for z in (8, 18):
                _expect_props(room, x, 1, z, "campfire", {"lit": "true"}, p)
        for x, z in ((7, 7), (7, 9), (19, 7), (19, 9),
                     (7, 17), (7, 19), (19, 17), (19, 19)):
            _expect(room, x, 1, z, "hay_block", p)
        for px, pz in ROOM_PILLARS["rest"]:
            _expect(room, px, 1, pz, "dark_oak_log", p)
            for y in (2, 3, 4):
                _expect(room, px, y, pz, "stripped_dark_oak_log", p)
        for x, z in ((8, 8), (13, 8), (18, 8), (8, 18), (13, 18), (18, 18)):
            _expect_props(room, x, 4, z, "lantern", {"hanging": "true"}, p)
    elif name == "event":
        for x in range(5, 9):
            for z in range(10, 17):
                _expect(room, x, 1, z, "deepslate_tiles", p)
        for x in range(5, 8):
            for z in range(11, 16):
                _expect(room, x, 2, z, "polished_deepslate", p)
        for x in range(5, 7):
            for z in range(12, 15):
                _expect(room, x, 3, z, "chiseled_deepslate", p)
        _expect(room, 5, 4, 13, "soul_lantern", p)
        for x, z in ((21, 9), (21, 17)):
            _expect(room, x, 1, z, "chiseled_deepslate", p)
        _expect_props(room, 21, 2, 9, "candle", {"lit": "true", "candles": "4"}, p)
        _expect_props(room, 21, 2, 17, "candle", {"lit": "true", "candles": "4"}, p)
        _expect(room, 22, 1, 13, "chiseled_deepslate", p)
        _expect(room, 22, 2, 13, "soul_lantern", p)
        for x, z in ((5, 5), (21, 5), (5, 21), (21, 21)):
            _expect_props(room, x, 5, z, "lantern", {"hanging": "true"}, p)
    elif name == "shop":
        for x0 in (5, 15):
            for x in range(x0, x0 + 7):
                for z in range(6, 10):
                    want = "red_wool" if x % 2 == 0 else "white_wool"
                    _expect(room, x, 4, z, want, p)
            for px in (x0, x0 + 6):
                for pz in (6, 9):
                    for y in (1, 2, 3):
                        _expect(room, px, y, pz, "oak_fence", p)
            for x in range(x0 + 1, x0 + 6):
                _expect(room, x, 1, 8, "oak_planks", p)
        _expect(room, 8, 1, 20, "stripped_oak_log", p)
        _expect_props(room, 8, 2, 20, "bell",
                      {"attachment": "floor", "facing": "north", "powered": "false"}, p)
        _expect_props(room, 10, 1, 23, "red_banner", {"rotation": "0"}, p)
        _expect_props(room, 16, 1, 23, "white_banner", {"rotation": "0"}, p)
        for x, z in ((8, 8), (18, 8)):
            _expect_props(room, x, 3, z, "lantern", {"hanging": "true"}, p)
    elif name == "fork":
        for x in range(10, 17):
            for z in range(10, 17):
                dx, dz = x - 13, z - 13
                r2 = dx * dx + dz * dz
                if r2 > 13:
                    continue
                if r2 in (0, 9, 10, 13):
                    want = "gold_block"
                elif r2 == 1:
                    want = "sea_lantern"
                else:
                    want = "chiseled_deepslate"
                _expect(room, x, 0, z, want, p)
        for x, z in ((11, 2), (15, 2), (11, 24), (15, 24),
                     (2, 11), (2, 15), (24, 11), (24, 15)):
            _expect(room, x, 1, z, "chiseled_deepslate", p)
            _expect(room, x, 2, z, "lantern", p)
        for px, pz in ROOM_PILLARS["fork"]:
            _expect(room, px, 4, pz, "cut_copper", p)
            _expect(room, px, 5, pz, "sea_lantern", p)
    elif name == "boss":
        for x in range(7, 20):
            for z in range(7, 20):
                if max(abs(x - 13), abs(z - 13)) == 6:
                    _expect(room, x, 0, z, "gold_block", p)
        for x in range(10, 17):
            for z in range(2, 5):
                if z == 4:
                    want = "chiseled_polished_blackstone"
                elif (x, z) in ((10, 2), (16, 2)):
                    want = "gilded_blackstone"
                else:
                    want = "polished_blackstone"
                _expect(room, x, 1, z, want, p)
        for x in (12, 13, 14):
            _expect(room, x, 2, 2, "chiseled_polished_blackstone", p)
            _expect(room, x, 3, 2, "polished_blackstone", p)
            _expect(room, x, 4, 2, "gilded_blackstone", p)
        _expect(room, 12, 5, 2, "gilded_blackstone", p)
        _expect(room, 13, 5, 2, "gold_block", p)
        _expect(room, 14, 5, 2, "gilded_blackstone", p)
        _expect(room, 13, 2, 3, "gilded_blackstone", p)
        for x in (12, 14):
            _expect(room, x, 2, 3, "polished_blackstone", p)
        for x in (11, 15):
            _expect(room, x, 2, 2, "shroomlight", p)
        for x in (9, 17):
            _expect_props(room, x, 1, 2, "red_banner", {"rotation": "0"}, p)
        for z in (8, 18):
            for x in (2, 3, 4, 5, 21, 22, 23, 24):
                _expect(room, x, 0, z, "shroomlight", p)
        for x, z in ((11, 20), (15, 20), (11, 22), (15, 22)):
            _expect(room, x, 0, z, "shroomlight", p)
        for px, pz in ROOM_PILLARS["boss"]:
            _expect(room, px, 4, pz, "gilded_blackstone", p)
            _expect(room, px, 5, pz, "shroomlight", p)
        for x in range(10, 17):
            for y in (2, 3, 4):
                if (x, y) == (13, 4):
                    _expect(room, x, y, 0, "shroomlight", p)
                else:
                    _expect(room, x, y, 0, "gilded_blackstone", p)
    return p


def _verify_landmarks(name: str, room: Structure) -> list[str]:
    problems = _verify_landmark_structure(name, room)
    counts = _block_counts(room)
    for block, need in ROOM_LANDMARK_MIN[name].items():
        have = counts.get(block, 0)
        if have < need:
            problems.append(f"landmark count {block} = {have}, need >= {need}")
    return problems


def verify_room(name: str, room: Structure) -> list[str]:
    """Full self-check for one room; returns a list of human-readable problems
    (empty == PASS).  Covers size/fill, walls + 3x3 gate openings, palette,
    clearances (centre / corridors / spawns / BOSS_SPAWN), pillars, support
    rules, block light, interior decor budget and the act-1 landmark contract."""
    problems: list[str] = []
    sx, sy, sz = ROOM_SIZE
    if name not in BUILDERS:
        return [f"{name}: unknown room name"]
    if room.size != ROOM_SIZE:
        return [f"{name}: size {room.size} != {ROOM_SIZE}"]
    if room.block_count() != sx * sy * sz:
        problems.append(f"room has {room.block_count()} block cells, want {sx * sy * sz}")
    # --- palette -------------------------------------------------------------
    counts = _block_counts(room)
    used = set(counts)
    forbidden = sorted(used & FORBIDDEN_BLOCKS)
    if forbidden:
        problems.append(f"forbidden blocks used: {forbidden}")
    unknown = sorted(used - ALLOWED_BLOCKS)
    if unknown:
        problems.append(f"blocks outside the 1.20.1 allowed palette: {unknown}")
    if "light" in used:
        problems.append("invisible `light` block is not allowed; use visible decor lamps")
    # --- shell: floor / ceiling / roof solid ---------------------------------
    for x in range(sx):
        for z in range(sz):
            for y, layer in ((0, "floor"), (6, "ceiling"), (7, "roof")):
                if _state(room, x, y, z)[0] == "air":
                    problems.append(f"{layer} hole at ({x},{y},{z})")
    # --- walls + 3x3 iron-bar gates ------------------------------------------
    gate_open: set[tuple[int, int, int]] = set()
    for side in GATES[name]:
        if side == "n":
            gate_open |= {(x, y, 0) for x in range(12, 15) for y in (1, 2, 3)}
        elif side == "s":
            gate_open |= {(x, y, 26) for x in range(12, 15) for y in (1, 2, 3)}
        elif side == "w":
            gate_open |= {(0, y, z) for z in range(12, 15) for y in (1, 2, 3)}
        elif side == "e":
            gate_open |= {(26, y, z) for z in range(12, 15) for y in (1, 2, 3)}
    wall_cells = [(x, z) for x in range(sx) for z in range(sz)
                  if x in (0, sx - 1) or z in (0, sz - 1)]
    for x, z in wall_cells:
        for y in range(1, 6):
            block = _state(room, x, y, z)[0]
            if (x, y, z) in gate_open:
                if block != "iron_bars":
                    problems.append(f"gate opening ({x},{y},{z}) is {block}, want iron_bars")
            elif block == "air":
                problems.append(f"wall hole at ({x},{y},{z})")
            elif block == "iron_bars":
                problems.append(f"stray iron_bars in wall at ({x},{y},{z})")
    # --- clearances: centre, corridors, spawns, BOSS_SPAWN --------------------
    playable = _playable_cells(name)
    blocked = sorted(c for c in playable if _state(room, *c)[0] != "air")
    if blocked:
        shown = ", ".join(f"({x},{y},{z})={_state(room, x, y, z)[0]}" for x, y, z in blocked[:10])
        problems.append(f"{len(blocked)} reserved clearance cells are not air: {shown}")
    for x, y, z in CENTER_CELLS:
        if _state(room, x, y, z)[0] != "air":
            problems.append(f"centre ({x},{y},{z}) must be air")
    for x, y, z in ((13, 1, 20), (13, 2, 20), (13, 3, 20)):
        if _state(room, x, y, z)[0] != "air":
            problems.append(f"BOSS_SPAWN ({x},{y},{z}) must be air")
    # --- interior pillars -----------------------------------------------------
    for px, pz in ROOM_PILLARS[name]:
        for y in range(1, 6):
            if _state(room, px, y, pz)[0] == "air":
                problems.append(f"pillar ({px},{pz}) missing body at y={y}")
        for sx_, sy_, sz_ in DEFAULT_SPAWNS:
            dist = max(abs(px - sx_), abs(pz - sz_))
            if dist < 3:
                problems.append(
                    f"pillar ({px},{pz}) is only {dist} cells (Chebyshev) from spawn ({sx_},{sz_}); need >= 3")
        for y in (1, 2):
            for dx, dz in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                cell = (px + dx, y, pz + dz)
                if cell in playable:
                    problems.append(f"pillar ({px},{pz}) blocks reserved cell {cell}")
    # --- support rules for hanging / standing decor ---------------------------
    for (x, y, z), sid in sorted(room._blocks.items()):
        short, props = room._palette[sid]
        short = short.split(":", 1)[1]
        if short in HANGING_BLOCKS:
            if props.get("hanging") == "true":
                if _state(room, x, y + 1, z)[0] == "air":
                    problems.append(f"hanging {short} at ({x},{y},{z}) has air above")
            elif _state(room, x, y - 1, z)[0] == "air":
                problems.append(f"standing {short} at ({x},{y},{z}) has air below")
        elif short in NEEDS_ABOVE and _state(room, x, y + 1, z)[0] == "air":
            problems.append(f"{short} at ({x},{y},{z}) has air above")
        elif short in SUPPORT_BELOW and _state(room, x, y - 1, z)[0] == "air":
            problems.append(f"{short} at ({x},{y},{z}) has air below")
    # --- fence / iron-bar connection states match neighbours -------------------
    for block, attach in (("iron_bars", BARS_ATTACH), ("oak_fence", FENCE_ATTACH)):
        for (x, y, z), sid in sorted(room._blocks.items()):
            short, props = room._palette[sid]
            if short.split(":", 1)[1] != block:
                continue
            for key, value in _expected_connections(room, x, y, z, attach).items():
                if props.get(key) != value:
                    problems.append(
                        f"{block} at ({x},{y},{z}) {key}={props.get(key)!r}, want {value!r}")
    # --- interior decoration budget -------------------------------------------
    decor = sum(1 for x in range(1, 26) for z in range(1, 26) for y in range(1, 6)
                if _state(room, x, y, z)[0] != "air")
    if decor > MAX_INTERIOR_DECOR:
        problems.append(f"interior decor {decor} > budget {MAX_INTERIOR_DECOR} (rooms must stay mostly open)")
    # --- block light ----------------------------------------------------------
    levels = _light_levels(room)
    air = [(x, y, z) for x in range(1, 26) for z in range(1, 26) for y in range(1, 6)
           if _state(room, x, y, z)[0] == "air"]
    dark = [c for c in air if levels.get(c, 0) < MIN_LIGHT]
    if dark:
        shown = ", ".join(f"({x},{y},{z})={levels.get((x, y, z), 0)}" for x, y, z in dark[:10])
        problems.append(f"{len(dark)} interior air cells below block light {MIN_LIGHT}: {shown}")
    centre_lv = levels.get((13, 1, 13), 0)
    if centre_lv < CENTER_MIN_LIGHT:
        problems.append(
            f"centre (13,1,13) block light {centre_lv} < {CENTER_MIN_LIGHT}")
    # --- landmark contract -----------------------------------------------------
    problems.extend(_verify_landmarks(name, room))
    return [f"{name}: {p}" for p in problems]


# --------------------------------------------------------------------------- stats / IO
def room_stats(room: Structure) -> dict[str, float | int]:
    counts = _block_counts(room)
    levels = _light_levels(room)
    air = [(x, y, z) for x in range(1, 26) for z in range(1, 26) for y in range(1, 6)
           if _state(room, x, y, z)[0] == "air"]
    lv = [levels.get(c, 0) for c in air]
    decor = sum(1 for x in range(1, 26) for z in range(1, 26) for y in range(1, 6)
                if _state(room, x, y, z)[0] != "air")
    nonair = sum(1 for x in range(27) for y in range(8) for z in range(27)
                 if _state(room, x, y, z)[0] != "air")
    return {
        "nonair": nonair,
        "decor": decor,
        "fill_pct": round(100.0 * decor / 3125.0, 1),
        "light_min": min(lv),
        "light_avg": round(sum(lv) / len(lv), 1),
        "light_zero": sum(1 for v in lv if v == 0),
        "centre_light": levels.get((13, 1, 13), 0),
        "palette": len(room._palette),
        "blocks": len(counts),
    }


def default_out_dir() -> Path:
    return PROJECT_ROOT / "pack" / "data" / NS / "structures" / "rooms"


def write_rooms(out_dir: Path | None = None) -> dict[str, int]:
    """Write and validate all 10 room templates; returns name -> byte size."""
    out_dir = out_dir or default_out_dir()
    out_dir.mkdir(parents=True, exist_ok=True)
    written: dict[str, int] = {}
    for name in ROOM_ORDER:
        room = build_room(name)
        problems = verify_room(name, room)
        if problems:
            raise ValueError(
                f"room {name} failed self-check ({len(problems)} problem(s)):\n  - "
                + "\n  - ".join(problems))
        data = room.to_gzip()
        # deterministic: rebuilding must give identical bytes
        if build_room(name).to_gzip() != data:
            raise ValueError(f"room {name} is not deterministic")
        target = out_dir / f"{name}.nbt"
        target.write_bytes(data)
        name_read, root, raw = read_nbt_file(target)
        if name_read != "" or root.type != 10 or raw != room.to_nbt():
            raise ValueError(f"room {name}: bad NBT round-trip")
        written[name] = len(data)
    return written


# --------------------------------------------------------------------------- B10 投词祭坛

def _altar_blank() -> Structure:
    """5x3x3 全显式 air 底稿（保证 NBT blocks 覆盖整个地块体积）。"""
    room = Structure(WORD_ALTAR_SIZE)
    sx, sy, sz = WORD_ALTAR_SIZE
    for x in range(sx):
        for y in range(sy):
            for z in range(sz):
                room.set_block(x, y, z, "air")
    return room


def build_word_altar(effect: str) -> Structure:
    """B10 一寸结构：bridge 木板桥 + 木栏；water 錾制深板岩池沿 + 3 格水；road 土径 + 石缘。"""
    if effect not in WORD_ALTAR_EFFECTS:
        raise ValueError(f"unknown word altar effect: {effect!r}")
    room = _altar_blank()
    if effect == "bridge":
        for x in range(5):
            for z in range(3):
                room.set_block(x, 0, z, "oak_planks")
        for x in range(5):
            for z in (0, 2):
                room.set_block(x, 1, z, "oak_fence")
        _auto_connect(room, "oak_fence", FENCE_ATTACH)
    elif effect == "water":
        for x in range(5):
            for z in range(3):
                if x in (0, 4) or z in (0, 2):
                    room.set_block(x, 0, z, "chiseled_deepslate")
                else:
                    room.set_block(x, 0, z, "water", {"level": "0"})
    else:  # road
        for x in range(5):
            room.set_block(x, 0, 1, "dirt_path")
            room.set_block(x, 0, 0, "cobblestone" if x % 2 == 0 else "mossy_cobblestone")
            room.set_block(x, 0, 2, "mossy_cobblestone" if (x + 1) % 2 == 1 else "stone_bricks")
    return room


def verify_word_altar(effect: str, room: Structure) -> list[str]:
    """自检一块一寸结构：尺寸、调色板、地标数量、层次（y=1..2 只允许桥栏）。"""
    problems: list[str] = []
    if tuple(room.size) != WORD_ALTAR_SIZE:
        problems.append(f"size {room.size} != {WORD_ALTAR_SIZE}")
        return problems
    counts: dict[str, int] = {}
    for (x, y, z), sid in room._blocks.items():
        name, props = room._palette[sid]
        short = name.split(":", 1)[1]
        if short not in WORD_ALTAR_BLOCKS:
            problems.append(f"block {short} at {(x, y, z)} not in WORD_ALTAR_BLOCKS")
        counts[short] = counts.get(short, 0) + 1
        if y >= 1 and short != "air":
            if not (effect == "bridge" and y == 1 and short == "oak_fence" and z in (0, 2)):
                problems.append(f"unexpected block {short} at upper cell {(x, y, z)}")
        if short == "water":
            if effect != "water" or props.get("level") != "0":
                problems.append(f"water only allowed in water plot at level=0 ({(x, y, z)}, {props})")
        if short == "oak_fence":
            need = {"north", "east", "south", "west", "waterlogged"}
            if set(props) != need:
                problems.append(f"oak_fence at {(x, y, z)} missing connection states: {props}")
    # 显式 air 网格必须完整
    if len(room._blocks) != WORD_ALTAR_SIZE[0] * WORD_ALTAR_SIZE[1] * WORD_ALTAR_SIZE[2]:
        problems.append(f"blocks {len(room._blocks)} != full volume")
    for short, minimum in WORD_ALTAR_LANDMARK[effect].items():
        if counts.get(short, 0) < minimum:
            problems.append(f"landmark {short}: {counts.get(short, 0)} < {minimum}")
    if effect == "bridge":
        if any(room._palette[sid][0].split(":", 1)[1] in ("water", "dirt_path")
               for sid in room._blocks.values()):
            problems.append("bridge contains foreign material")
    elif effect == "water":
        water_cells = sorted((x, y, z) for (x, y, z), sid in room._blocks.items()
                             if room._palette[sid][0].split(":", 1)[1] == "water")
        if water_cells != [(1, 0, 1), (2, 0, 1), (3, 0, 1)]:
            problems.append(f"water cells {water_cells} != center 3x1 pool")
    elif effect == "road":
        paths = sorted((x, y, z) for (x, y, z), sid in room._blocks.items()
                       if room._palette[sid][0].split(":", 1)[1] == "dirt_path")
        if paths != [(x, 0, 1) for x in range(5)]:
            problems.append(f"road dirt_path cells {paths} != z=1 strip")
    return problems


def default_word_altar_dir() -> Path:
    return PROJECT_ROOT / "pack" / "data" / NS / "structures" / "word_altar"


def write_word_altar(out_dir: Path | None = None) -> dict[str, int]:
    """Write and validate the 3 B10 one-inch templates; returns effect -> byte size."""
    out_dir = out_dir or default_word_altar_dir()
    out_dir.mkdir(parents=True, exist_ok=True)
    written: dict[str, int] = {}
    for effect in WORD_ALTAR_EFFECTS:
        room = build_word_altar(effect)
        problems = verify_word_altar(effect, room)
        if problems:
            raise ValueError(
                f"word altar {effect} failed self-check ({len(problems)} problem(s)):\n  - "
                + "\n  - ".join(problems))
        data = room.to_gzip()
        if build_word_altar(effect).to_gzip() != data:
            raise ValueError(f"word altar {effect} is not deterministic")
        target = out_dir / f"{effect}.nbt"
        target.write_bytes(data)
        name_read, root, raw = read_nbt_file(target)
        if name_read != "" or root.type != 10 or raw != room.to_nbt():
            raise ValueError(f"word altar {effect}: bad NBT round-trip")
        written[effect] = len(data)
    return written


def _check_word_altar(out_dir: Path) -> int:
    """Validate existing B10 word-altar templates (same rules as write_word_altar)."""
    bad = 0
    for effect in WORD_ALTAR_EFFECTS:
        path = out_dir / f"{effect}.nbt"
        fresh_room = build_word_altar(effect)
        problems = verify_word_altar(effect, fresh_room)
        if not path.exists():
            print(f"WORD-ALTAR {effect}: MISSING")
            bad += 1
            continue
        try:
            name_read, root, raw = read_nbt_file(path)
        except Exception as exc:  # noqa: BLE001
            print(f"WORD-ALTAR {effect}: BAD ({exc})")
            bad += 1
            continue
        if name_read != "" or root.type != 10:
            print(f"WORD-ALTAR {effect}: BAD (root name={name_read!r}, type={root.type})")
            bad += 1
            continue
        if problems:
            print(f"WORD-ALTAR {effect}: BAD self-check ({len(problems)}): {problems}")
            bad += 1
            continue
        if path.read_bytes() != fresh_room.to_gzip():
            print(f"WORD-ALTAR {effect}: STALE (run without --check to regenerate)")
            bad += 1
            continue
        print(f"WORD-ALTAR {effect}: OK ({path.stat().st_size} B, bytes == fresh build, self-check PASS)")
    if bad:
        print(f"CHECK: {bad}/{len(WORD_ALTAR_EFFECTS)} word-altar templates not OK in {out_dir}")
    else:
        print(f"CHECK: {len(WORD_ALTAR_EFFECTS)}/{len(WORD_ALTAR_EFFECTS)} word-altar templates OK in {out_dir}")
    return bad


def validate_world_config(world: dict) -> list[str]:
    problems: list[str] = []
    if not isinstance(world, dict):
        return ["world must be an object"]
    size = world.get("room_size")
    if not isinstance(size, list) or len(size) != 3 or any(
            not isinstance(v, int) or v <= 0 for v in size):
        return ["world.room_size must be three positive ints"]
    if tuple(size) != ROOM_SIZE:
        problems.append(f"world.room_size {size} != generator {list(ROOM_SIZE)}")
    rooms = world.get("rooms")
    if not isinstance(rooms, dict) or sorted(rooms) != sorted(ROOM_ORDER):
        problems.append("world.rooms must have exactly the 10 first-act rooms")
        return problems
    floor_y = world.get("floor_y")
    if not isinstance(floor_y, int):
        problems.append("world.floor_y must be an int")
    boxes: list[tuple[str, int, int, int, int]] = []
    for name in ROOM_ORDER:
        origin = rooms[name]
        if not (isinstance(origin, list) and len(origin) == 3 and all(
                isinstance(v, int) for v in origin)):
            problems.append(f"world.rooms.{name} must be [x,y,z]")
            continue
        x, y, z = origin
        if origin[1] != floor_y:
            problems.append(f"world.rooms.{name} y {y} != floor_y {floor_y}")
        if x % 16 or z % 16:
            problems.append(f"world.rooms.{name} origin must be chunk-aligned")
        if size[0] > 32 or size[2] > 32:
            problems.append("room must fit in 2x2 chunks")
        boxes.append((name, x, x + ROOM_SIZE[0], z, z + ROOM_SIZE[2]))
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            if a[1] < b[2] and b[1] < a[2] and a[3] < b[4] and b[3] < a[4]:
                problems.append(f"rooms {a[0]} and {b[0]} overlap")
    return problems


def _check_existing(out_dir: Path) -> int:
    """Validate existing room files: missing / bad NBT / stale bytes /
    self-check failures are listed per room; returns process exit code."""
    bad = 0
    fresh_rooms = {name: build_room(name) for name in ROOM_ORDER}
    for name in ROOM_ORDER:
        path = out_dir / f"{name}.nbt"
        problems = verify_room(name, fresh_rooms[name])
        if not path.exists():
            print(f"ROOM {name}: MISSING (rebuilt room self-check "
                  f"{'PASS' if not problems else f'FAIL: {problems[:3]}'})")
            bad += 1
            continue
        try:
            name_read, root, raw = read_nbt_file(path)
        except Exception as exc:  # noqa: BLE001 - report any NBT/gzip damage
            print(f"ROOM {name}: BAD ({exc})")
            bad += 1
            continue
        size = path.stat().st_size
        if name_read != "" or root.type != 10:
            print(f"ROOM {name}: BAD (root name={name_read!r}, type={root.type})")
            bad += 1
            continue
        if problems:
            bad += 1
            print(f"ROOM {name}: BAD self-check ({len(problems)} problem(s)): {problems}")
            continue
        fresh = fresh_rooms[name].to_gzip()
        if path.read_bytes() != fresh:
            bad += 1
            print(f"ROOM {name}: STALE ({size} B on disk vs {len(fresh)} B rebuilt; "
                  f"run without --check to regenerate)")
            continue
        print(f"ROOM {name}: OK ({size} B, bytes == fresh build, self-check PASS)")
    if bad:
        print(f"CHECK: {bad}/{len(ROOM_ORDER)} rooms not OK in {out_dir}")
        return 1
    print(f"CHECK: {len(ROOM_ORDER)}/{len(ROOM_ORDER)} rooms OK in {out_dir} "
          f"(bytes == fresh build, self-check PASS)")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--check", action="store_true",
                    help="validate existing files only (missing/stale/BAD + self-check)")
    ap.add_argument("--game", type=Path, default=PROJECT_ROOT / "game.json")
    args = ap.parse_args(argv)
    out_dir = args.out or default_out_dir()
    altar_dir = out_dir.parent / "word_altar"
    if args.check:
        rc_rooms = _check_existing(out_dir)
        rc_altar = _check_word_altar(altar_dir)
        return 1 if (rc_rooms or rc_altar) else 0
    written = write_rooms(out_dir)
    altar_written = write_word_altar(altar_dir)
    print(f"WORD-ALTAR {len(altar_written)}/{len(WORD_ALTAR_EFFECTS)} written to {altar_dir} "
          f"(B10: bridge / water / road, 5x3x3 each)")
    print(f"ROOMS {len(written)}/{len(ROOM_ORDER)} written to {out_dir} "
          f"(act 1: 叠墙聚落 · 锈铁斗场; visible decor light only, no `light` block)")
    print(f"  {'room':9s} {'label':6s} {'theme':26s} {'bytes':>6s} {'nonair':>6s} "
          f"{'decor':>5s} {'fill%':>5s} {'light':>7s} {'ctr':>3s} {'pal':>3s}")
    for name in ROOM_ORDER:
        room = build_room(name)
        st = room_stats(room)
        light = f"{st['light_min']:>2d}/{st['light_avg']:>4.1f}"
        print(f"  {name:9s} {ROOM_LABELS[name]:6s} {ROOM_THEMES[name]:26s} "
              f"{written[name]:6d} {st['nonair']:6d} {st['decor']:5d} "
              f"{st['fill_pct']:5.1f} {light:>7s} {st['centre_light']:3d} {st['palette']:3d}")
    game = None
    if args.game.exists():
        game = json.loads(args.game.read_text(encoding="utf-8"))
    if game is not None and "world" in game:
        problems = validate_world_config(game["world"])
        for p in problems:
            print("WORLD-CONFIG:", p)
        if problems:
            return 1
        print(f"WORLD-CONFIG: 10 rooms chunk-aligned, no overlap, floor_y="
              f"{game['world']['floor_y']} PASS")
    labels = " ".join(f"{name}={ROOM_LABELS[name]}" for name in ROOM_ORDER)
    print(f"labels: {labels}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
