#!/usr/bin/env python3
"""World structure templates for Bounty Abyss (V4 M1 + C2).

Two template families share this generator (Java 1.20.1 / DataVersion 3465):
  * legacy ``abyss:rooms/<name>``: 10 first-act 27x8x27 rooms kept unchanged as
    the runtime / e2e compatibility layer (ROOM_ORDER / GATES / ROOM_PILLARS /
    ROOM_SIZE / world.rooms are load-bearing constants);
  * C2 ``abyss:zones/<id>``: 31 canonical three-act templates = camp 1 +
    3 acts x 10 rooms (entrance/combat_a/rest/fork/combat_b/event/shop/
    combat_c/elite/boss) with C1 nine-zone dimensions, three palettes
    (叠墙聚落 / 肋穹厅堂 / 白地碑林), static pools, 3x3 gates, 8 spawns,
    boss spawn, touch/slip/stele anchors and full-volume self-checks;
  * B10 ``abyss:word_altar/<effect>``: 3 five-by-three one-inch templates.

Legacy act 1 art theme: **叠墙聚落 · 锈铁斗场** -- rusted copper, deepslate,
blackstone, mossy stone, warm timber, red banners, campfire embers and warm
lanterns.  Every legacy room has its own floor idiom, wall layering, ceiling,
lighting rig and landmark so the ten rooms read as ten places at a glance.
C2 zones live in independent wings and are staged by ``world/zones_*`` functions
(not wired into legacy ``run/start`` yet; see docs/research/2026-12-29-c2-nine-zone-templates.md).

Target: Minecraft Java 1.20.1 (DataVersion 3465), data pack format 15.
Structure ids: legacy ``abyss:rooms/<name>`` for
    camp / entrance / combat_a / combat_b / elite / rest / event / shop / fork / boss
and C2 ``abyss:zones/{camp,act1/...,act2/...,act3/...}``.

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
import math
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
    # C2 三主题（均为 Java 1.20.1 既有方块；tuff 类 1.21 变种仍在 FORBIDDEN）
    "calcite", "diorite", "white_terracotta", "smooth_quartz", "quartz_block",
    "quartz_pillar", "polished_andesite", "birch_log", "stripped_birch_log",
    "white_stained_glass", "light_blue_stained_glass", "gray_wool",
    "light_gray_wool", "snow_block", "ice", "smooth_stone", "water",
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


# =========================================================================== C2 三幕九区 31 模板
# 旧十房（structures/rooms/，27x8x27）保留为当前运行时/e2e 兼容层，常量与坐标一律不动。
# C2 规范模板写到 structures/zones/：营地 1 + 三幕 × 10 房 = 31；尺寸/空间原型取自
# docs/design/2026-12-29-c1-nine-zones.md（九区锚点），离线自检 + 确定性 + 世界布局/forceload 清单。

ZONE_ROOMS = ["entrance", "combat_a", "rest", "fork", "combat_b", "event", "shop",
              "combat_c", "elite", "boss"]
ZONE_ROOM_ZONE = {
    "entrance": "A", "combat_a": "A", "rest": "A",
    "fork": "B", "combat_b": "B", "event": "B", "shop": "B",
    "combat_c": "C", "elite": "C", "boss": "C",
}
ZONE_ROOM_LABELS = {
    "entrance": "入口", "combat_a": "战斗A", "combat_b": "战斗B", "combat_c": "战斗C",
    "fork": "岔路大厅", "elite": "精英", "rest": "休整", "event": "奇遇",
    "shop": "商店", "boss": "Boss", "camp": "营地",
}
ZONE_ACT_NAMES = {1: "叠墙聚落", 2: "肋穹厅堂", 3: "白地碑林"}
ZONE_ACT_KEYS = {1: "stacked_settlement", 2: "ribbed_hall", 3: "white_barren"}
ZONE_ACT_COLORS = {1: "gold", 2: "aqua", 3: "white"}
# (zone_key, 区名, C1 建筑锚点尺寸)
ZONE_ZONE_INFO = {
    1: {"A": ("vertical", "垂直聚落", (27, 16, 27)),
        "B": ("fork", "分叉走廊", (35, 7, 35)),
        "C": ("well", "叠墙井院", (25, 18, 25))},
    2: {"A": ("hall", "高耸厅堂", (21, 18, 41)),
        "B": ("circle", "圆形密室", (31, 13, 31)),
        "C": ("bowl", "碗状空间", (31, 11, 31))},
    3: {"A": ("whitefield", "龟裂白地", (41, 5, 41)),
        "B": ("forest", "扭曲树林", (35, 14, 35)),
        "C": ("water", "停滞水域", (37, 7, 37))},
}
ZONE_CAMP_SIZE = (27, 10, 27)
ZONE_CAMP_LABEL = "营地"
# 门位沿用旧房语义：营地和 Boss 仅南门，岔路四门，其余南北双门。
ZONE_GATES = {
    "camp": ("s",), "entrance": ("n", "s"), "combat_a": ("n", "s"),
    "combat_b": ("n", "s"), "combat_c": ("n", "s"), "elite": ("n", "s"),
    "rest": ("n", "s"), "event": ("n", "s"), "shop": ("n", "s"),
    "fork": ("n", "e", "s", "w"), "boss": ("s",),
}
# 开顶（无顶棚/屋顶）：营地、第一幕井院、第二幕碗场、第三幕全部。
ZONE_OPEN_TOP = frozenset({
    "camp", "act1/combat_c", "act1/elite", "act1/boss",
    "act2/combat_c", "act2/elite", "act2/boss",
    "act3/entrance", "act3/combat_a", "act3/rest", "act3/fork",
    "act3/combat_b", "act3/event", "act3/shop", "act3/combat_c",
    "act3/elite", "act3/boss",
})
# 触石四角锚点的相对中心距离（保证落在各空间原型可走面内）。
ZONE_ANCHOR_D = {
    "camp": 9, "vertical": 9, "fork": 13, "well": 8, "hall": 6,
    "circle": 7, "bowl": 4, "whitefield": 16, "forest": 13, "water": 14,
}
ZONE_LAMPBLOCK = {"camp": "glowstone", 1: "shroomlight", 2: "sea_lantern", 3: "sea_lantern"}
ZONE_GATEFRAME = {"camp": "spruce_log", 1: "oxidized_copper",
                  2: "oxidized_copper", 3: "chiseled_deepslate"}
# 三主题签名方块（每个模板都必须出现；测试按主题断言互异与配色）。
ZONE_THEME_BLOCKS = {
    "camp": ("campfire", "hay_block", "barrel", "oak_fence", "lantern", "mossy_cobblestone"),
    1: ("white_terracotta", "cobblestone", "oxidized_copper", "dark_oak_log", "shroomlight", "lantern"),
    2: ("smooth_quartz", "quartz_pillar", "polished_andesite", "oxidized_copper", "sea_lantern", "candle"),
    3: ("calcite", "white_terracotta", "chiseled_deepslate", "sea_lantern"),
}
ZONE_EXTRA_SIGNATURE = {
    "vertical": ("spruce_planks",),
    "fork": ("redstone_lamp",),
    "well": ("water",),
    "hall": ("light_blue_stained_glass", "white_stained_glass"),
    "circle": ("chiseled_deepslate",),
    "bowl": ("chiseled_deepslate", "calcite"),
    "whitefield": ("diorite", "gray_wool", "smooth_quartz"),
    "forest": ("stripped_birch_log", "stripped_oak_log", "birch_log"),
    "water": ("water", "diorite", "smooth_quartz", "lantern"),
}
ZONE_WATER_TEMPLATES = frozenset({
    "act1/combat_c", "act1/elite", "act1/boss",
    "act3/combat_c", "act3/elite", "act3/boss",
})
ZONE_TEMPLATES = tuple(["camp"] + [f"act{a}/{r}" for a in (1, 2, 3) for r in ZONE_ROOMS])
ZONE_CAMP_TEMPLATE_ID = "camp"

# 三幕展示区布局（独立区域，不碰 legacy rooms / arena）：x 从 2432 起，行内按区块宽度紧凑排布。
ZONE_LAYOUT_BASE_X = 2432
ZONE_LAYOUT_BASE_Y = 251
ZONE_LAYOUT_CAMP_ORIGIN = (2432, 251, 2432)
ZONE_LAYOUT_WINGS = {
    1: {"z": 2496, "rows": [
        ["entrance", "combat_a", "rest", "fork", "combat_b"],
        ["event", "shop", "combat_c", "elite", "boss"],
    ]},
    2: {"z": 2624, "rows": [
        ["entrance", "combat_a", "rest", "fork", "combat_b"],
        ["event", "shop", "combat_c", "elite", "boss"],
    ]},
    3: {"z": 2736, "rows": [
        ["entrance", "combat_a", "rest", "fork", "combat_b"],
        ["event", "shop", "combat_c", "elite", "boss"],
    ]},
}
LEGACY_LEGACY_ROOM_CHUNKS = 40
LEGACY_ARENA_CHUNKS = 4
FORCELOAD_LIMIT_PER_DIM = 256


def zone_template_id(act: int, room: str) -> str:
    return f"act{act}/{room}"


def zone_spec(template_id: str) -> dict:
    """Return the immutable-ish spec dict for a canonical C2 template id."""
    if template_id == "camp":
        return {
            "id": "camp", "act": 0, "room": "camp", "zone": ZONE_CAMP_LABEL,
            "zone_key": "camp", "size": ZONE_CAMP_SIZE, "gates": ZONE_GATES["camp"],
            "open_top": True, "theme": "营地", "theme_key": "camp", "label": "营地",
        }
    if "/" not in template_id:
        raise KeyError(f"unknown zone template {template_id!r}")
    act_part, room = template_id.split("/", 1)
    if act_part not in ("act1", "act2", "act3") or room not in ZONE_ROOMS:
        raise KeyError(f"unknown zone template {template_id!r}")
    act = int(act_part[3:])
    zone_key, zone_name, size = ZONE_ZONE_INFO[act][ZONE_ROOM_ZONE[room]]
    return {
        "id": template_id, "act": act, "room": room, "zone": zone_name,
        "zone_key": zone_key, "size": size, "gates": ZONE_GATES[room],
        "open_top": template_id in ZONE_OPEN_TOP,
        "theme": ZONE_ACT_NAMES[act], "theme_key": ZONE_ACT_KEYS[act],
        "label": f"{zone_name}·{ZONE_ROOM_LABELS[room]}",
    }


def zone_center(spec: dict) -> tuple[int, int]:
    sx, _sy, sz = spec["size"]
    return sx // 2, sz // 2


def zone_anchor_d(spec: dict) -> int:
    return ZONE_ANCHOR_D[spec["zone_key"]]


def zone_touchstones(spec: dict) -> dict[str, tuple[int, int]]:
    cx, cz = zone_center(spec)
    d = zone_anchor_d(spec)
    return {"m": (cx - d, cz - d), "l": (cx + d, cz - d),
            "s": (cx - d, cz + d), "r": (cx + d, cz + d)}


def zone_slip_cells(spec: dict) -> list[tuple[int, int]]:
    cx, cz = zone_center(spec)
    return [(cx - 2, cz + 6), (cx - 1, cz + 6), (cx - 2, cz + 7), (cx - 1, cz + 7)]


def zone_stele_anchors(spec: dict) -> list[tuple[int, int]]:
    if spec["id"] == "camp":
        return [(9, 4), (11, 4), (15, 4), (17, 4),
                (5, 9), (5, 12), (5, 15), (5, 18),
                (22, 9), (22, 12), (22, 15), (22, 18)]
    cx, cz = zone_center(spec)
    d = zone_anchor_d(spec)
    return [(cx + d - 2, cz - d)]


def zone_spawn_points(spec: dict) -> list[tuple[int, int, int]]:
    cx, cz = zone_center(spec)
    return [(cx + dx, 1, cz + dz) for dx, dz in (
        (-3, -3), (3, -3), (-3, 3), (3, 3), (-3, 0), (3, 0), (0, -3), (0, 3))]


def zone_boss_spawn(spec: dict) -> tuple[int, int, int]:
    cx, cz = zone_center(spec)
    return (cx, 1, cz + 7)


def zone_contract(template_id: str) -> dict:
    """Local playable contract for one canonical C2 template (coordinates are template-local)."""
    spec = zone_spec(template_id)
    cx, cz = zone_center(spec)
    touch = zone_touchstones(spec)
    slip = zone_slip_cells(spec)
    return {
        "template": f"abyss:zones/{template_id}",
        "act": spec["act"], "room": spec["room"],
        "zone_key": spec["zone_key"], "theme_key": spec["theme_key"],
        "size": list(spec["size"]), "open_top": spec["open_top"],
        "gates": list(spec["gates"]),
        "center": [cx, 1, cz],
        "spawn_points": [[x, y, z] for x, y, z in zone_spawn_points(spec)],
        "boss_spawn": list(zone_boss_spawn(spec)),
        "touchstones": {k: [x, 1, z] for k, (x, z) in touch.items()},
        "slipstone": {"origin": [cx - 2, 0, cz + 6],
                      "cells": [[x, 0, z] for x, z in slip]},
        "stele_anchors": [[x, 1, z] for x, z in zone_stele_anchors(spec)],
    }


def zone_playable_cells(template_id: str) -> set[tuple[int, int, int]]:
    """Reserved air cells: centre 3x3, gate corridors, spawn pockets, boss spawn/pocket,
    touch/stele anchors and slipstone headroom (y=1..2 unless noted)."""
    spec = zone_spec(template_id)
    sx, _sy, sz = spec["size"]
    cx, cz = zone_center(spec)
    cells: set[tuple[int, int, int]] = set()
    for x in range(cx - 1, cx + 2):
        for z in range(cz - 1, cz + 2):
            for y in (1, 2):
                cells.add((x, y, z))
    for side in spec["gates"]:
        if side == "n":
            cells |= {(x, y, z) for x in range(cx - 1, cx + 2)
                      for z in range(1, cz - 1) for y in (1, 2)}
        elif side == "s":
            cells |= {(x, y, z) for x in range(cx - 1, cx + 2)
                      for z in range(cz + 2, sz - 1) for y in (1, 2)}
        elif side == "w":
            cells |= {(x, y, z) for x in range(1, cx - 1)
                      for z in range(cz - 1, cz + 2) for y in (1, 2)}
        elif side == "e":
            cells |= {(x, y, z) for x in range(cx + 2, sx - 1)
                      for z in range(cz - 1, cz + 2) for y in (1, 2)}
    for x, _, z in zone_spawn_points(spec):
        for y in (1, 2, 3):
            cells.add((x, y, z))
        for y in (1, 2):
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                cells.add((x + dx, y, z + dz))
    bx, by, bz = zone_boss_spawn(spec)
    for y in (1, 2, 3):
        cells.add((bx, y, bz))
    if spec["room"] == "boss":
        for x in range(bx - 2, bx + 3):
            for z in range(bz - 1, bz + 2):
                for y in (1, 2, 3):
                    cells.add((x, y, z))
    for x, z in zone_touchstones(spec).values():
        for y in (1, 2):
            cells.add((x, y, z))
    for x, z in zone_slip_cells(spec):
        for y in (1, 2):
            cells.add((x, y, z))
    for x, z in zone_stele_anchors(spec):
        for y in (1, 2):
            cells.add((x, y, z))
    return cells


def zone_signature_blocks(template_id: str) -> dict[str, int]:
    spec = zone_spec(template_id)
    key = "camp" if spec["act"] == 0 else spec["act"]
    out = {b: 1 for b in ZONE_THEME_BLOCKS[key]}
    for b in ZONE_EXTRA_SIGNATURE.get(spec["zone_key"], ()):
        out[b] = 1
    return out


def _zone_blank(size: tuple[int, int, int]) -> Structure:
    room = Structure(size)
    sx, sy, sz = size
    for x in range(sx):
        for y in range(sy):
            for z in range(sz):
                room.set_block(x, y, z, "air")
    return room


def _zone_state_air(room: Structure, x: int, y: int, z: int) -> bool:
    return _state(room, x, y, z)[0] == "air"


def _zone_closed_shell(room: Structure, spec: dict, floor_fn,
                       wall_base: str, wall_main: str, trim: str,
                       ceiling: str, roof: str) -> None:
    sx, sy, sz = spec["size"]
    for x in range(sx):
        for z in range(sz):
            room.set_block(x, 0, z, floor_fn(x, z))
    for x in range(sx):
        for z in range(sz):
            if x in (0, sx - 1) or z in (0, sz - 1):
                for y in range(1, sy):
                    if y <= 2:
                        block = wall_base
                    elif y == 3:
                        block = trim
                    else:
                        block = wall_main
                    room.set_block(x, y, z, block)
            room.set_block(x, sy - 2, z, ceiling)
            room.set_block(x, sy - 1, z, roof)


def _zone_open_base(room: Structure, spec: dict, floor_fn,
                    rim_block: str | None = None, rim_height: int = 1) -> None:
    sx, _sy, sz = spec["size"]
    for x in range(sx):
        for z in range(sz):
            room.set_block(x, 0, z, floor_fn(x, z))
    if rim_block and rim_height > 0:
        for x in range(sx):
            for z in range(sz):
                if x in (0, sx - 1) or z in (0, sz - 1):
                    for y in range(1, rim_height + 1):
                        room.set_block(x, y, z, rim_block)


def _zone_stand_lantern(room: Structure, x: int, y: int, z: int,
                        block: str = "lantern", props: dict[str, str] | None = None) -> None:
    room.set_block(x, y, z, block,
                   props or {"hanging": "false", "waterlogged": "false"})


def _zone_hang_lantern(room: Structure, x: int, y: int, z: int,
                       block: str = "lantern") -> None:
    room.set_block(x, y, z, block, {"hanging": "true", "waterlogged": "false"})


def _zone_candle(room: Structure, x: int, y: int, z: int, count: int = 2) -> None:
    room.set_block(x, y, z, "candle",
                   {"candles": str(count), "lit": "true", "waterlogged": "false"})


def _zone_lamp_floor(room: Structure, x: int, z: int, block: str) -> None:
    room.set_block(x, 0, z, block)


def _zone_common_finish(room: Structure, spec: dict) -> None:
    """Gates + frames/lintel lamps, clear playable cells, bake floor lamps,
    slipstone floor, and fence/bar-grid connection states."""
    template_id = spec["id"]
    sx, _sy, sz = spec["size"]
    cx, cz = zone_center(spec)
    gate_frame = ZONE_GATEFRAME["camp" if spec["act"] == 0 else spec["act"]]
    lamp_block = ZONE_LAMPBLOCK["camp" if spec["act"] == 0 else spec["act"]]
    for side in spec["gates"]:
        if side in ("n", "s"):
            z = 0 if side == "n" else sz - 1
            for x in range(cx - 2, cx + 3):
                for y in range(1, 5):
                    if abs(x - cx) <= 1 and y <= 3:
                        room.set_block(x, y, z, "iron_bars")
                    elif abs(x - cx) == 2 or y == 4:
                        room.set_block(x, y, z, gate_frame)
            room.set_block(cx, 4, z, lamp_block)
        else:
            x = 0 if side == "w" else sx - 1
            for z in range(cz - 2, cz + 3):
                for y in range(1, 5):
                    if abs(z - cz) <= 1 and y <= 3:
                        room.set_block(x, y, z, "iron_bars")
                    elif abs(z - cz) == 2 or y == 4:
                        room.set_block(x, y, z, gate_frame)
            room.set_block(x, 4, cz, lamp_block)
    for x, y, z in zone_playable_cells(template_id):
        room.set_block(x, y, z, "air")
    # 中心、四个触石锚点、碑锚点脚下嵌可见光源（仅 y=0，保证关键格 block light 充足）
    _zone_lamp_floor(room, cx, cz, lamp_block)
    for x, z in zone_touchstones(spec).values():
        _zone_lamp_floor(room, x, z, lamp_block)
    for x, z in zone_stele_anchors(spec):
        _zone_lamp_floor(room, x, z, lamp_block)
    # 滑石 2x2 地面标记（旧运行时同样用 mossy_stone_bricks）
    for x, z in zone_slip_cells(spec):
        room.set_block(x, 0, z, "mossy_stone_bricks")
    # 沿门廊每 6 格嵌一盏地灯（覆盖 y=1..2 走廊）
    for side in spec["gates"]:
        if side in ("n", "s"):
            lim = cz - 1 if side == "n" else sz - 2 - cz
            for dist in range(6, lim + 1, 6):
                z = cz - dist if side == "n" else cz + dist
                if 1 <= z <= sz - 2:
                    _zone_lamp_floor(room, cx, z, lamp_block)
        else:
            lim = cx - 1 if side == "w" else sx - 2 - cx
            for dist in range(6, lim + 1, 6):
                x = cx - dist if side == "w" else cx + dist
                if 1 <= x <= sx - 2:
                    _zone_lamp_floor(room, x, cz, lamp_block)
    _auto_connect(room, "iron_bars", BARS_ATTACH)
    _auto_connect(room, "oak_fence", FENCE_ATTACH)


def _zone_reserved_sets(spec: dict) -> tuple[set[tuple[int, int, int]], set[tuple[int, int]]]:
    reserved = zone_playable_cells(spec["id"])
    return reserved, {(x, z) for (x, _y, z) in reserved}


# --------------------------------------------------------------------------- C2 builders
def build_zone_camp() -> Structure:
    """三幕共用营地：冷灰外庭，低石墙 + 木柱，营火/草垛/木桶/木栅，12 碑锚点。"""
    spec = zone_spec("camp")
    sx, _sy, sz = spec["size"]
    cx, cz = zone_center(spec)
    room = _zone_blank(spec["size"])
    reserved, rx = _zone_reserved_sets(spec)

    def floor(x, z):
        if x in (0, sx - 1) or z in (0, sz - 1):
            return "cobblestone"
        if 12 <= x <= 14 and 12 <= z <= 14:
            return "stone_bricks"
        if x == 13 or z == 13:
            return "stone_bricks"
        if 10 <= x <= 16 and 10 <= z <= 16:
            return "mossy_cobblestone"
        if (x * 3 + z * 5) % 11 == 0:
            return "mossy_cobblestone"
        return "grass_block"

    for x in range(sx):
        for z in range(sz):
            room.set_block(x, 0, z, floor(x, z))
    # 低石墙：圆石墙裙 + 云杉木檐，开顶
    for x in range(sx):
        for z in range(sz):
            if x in (0, sx - 1) or z in (0, sz - 1):
                for y in (1, 2, 3):
                    block = "cobblestone" if y <= 2 else "spruce_planks"
                    room.set_block(x, y, z, block)
    for px in (6, 20):
        for z in (0, sz - 1):
            for y in range(1, 4):
                room.set_block(px, y, z, "spruce_log")
    for pz in (6, 20):
        for x in (0, sx - 1):
            for y in range(1, 4):
                room.set_block(x, y, pz, "spruce_log")
    # 营火与草垛座位
    _campfire(room, 8, 17)
    for x, z, block in ((8, 16, "spruce_log"), (7, 17, "hay_block"), (8, 18, "hay_block")):
        if (x, z) not in rx:
            room.set_block(x, 1, z, block)
    # 南东供给角：木栅围栏 + 木桶 / 堆肥桶 / 草垛
    for x, z in ((19, 19), (20, 19), (21, 19), (19, 20), (19, 21), (19, 22)):
        if (x, z) not in rx:
            room.set_block(x, 1, z, "oak_fence")
    for x, z, block in ((20, 21, "barrel"), (21, 21, "barrel"),
                        (20, 22, "composter"), (21, 22, "hay_block")):
        if (x, z) not in rx:
            room.set_block(x, 1, z, block)
    # 北西木栅与物资
    for x in range(4, 9):
        if (x, 2) not in rx:
            room.set_block(x, 1, 2, "oak_fence")
    for x, z, block in ((5, 3, "barrel"), (6, 3, "barrel"), (7, 3, "hay_block"), (5, 6, "composter")):
        if (x, z) not in rx:
            room.set_block(x, 1, z, block)
    # 北东木桶与草垛
    for x, z, block in ((20, 5, "barrel"), (21, 5, "barrel"),
                        (20, 6, "barrel"), (21, 6, "hay_block")):
        if (x, z) not in rx:
            room.set_block(x, 1, z, block)
    # 12 碑位：地面深色碑座（碑身/浮字由运行时后续放置）
    for x, z in zone_stele_anchors(spec):
        room.set_block(x, 0, z, "polished_blackstone" if (x + z) % 2 else "deepslate_tiles")
    # 四角与门边立灯
    for lx, lz in ((6, 8), (20, 8), (6, 18), (20, 18), (12, 8), (14, 8)):
        if (lx, lz) not in rx and _zone_state_air(room, lx, 1, lz):
            _zone_stand_lantern(room, lx, 1, lz)
    _zone_common_finish(room, spec)
    return room


def _build_zone_vertical(act: int, room_name: str, spec: dict) -> Structure:
    """第一幕 A · 垂直聚落：27×16×27，东侧四层退台 + 外挂铜檐/木梯巷/暖窗。"""
    sx, sy, sz = spec["size"]
    cx, cz = zone_center(spec)
    ri = ZONE_ROOMS.index(room_name)
    room = _zone_blank(spec["size"])
    reserved, rx = _zone_reserved_sets(spec)

    def floor(x, z):
        if x in (0, sx - 1) or z in (0, sz - 1):
            return "cobblestone"
        if 12 <= x <= 14 and 12 <= z <= 14:
            return "stone_bricks"
        if x == 13 or z == 13:
            return "white_terracotta" if (x + z + ri) % 3 else "stone_bricks"
        if 10 <= x <= 16 and 10 <= z <= 16:
            return "mossy_cobblestone"
        if (x * 2 + z * 3 + ri) % 7 == 0:
            return "cobblestone"
        return "stone_bricks" if (x // 2 + z // 2 + ri) % 2 else "white_terracotta"

    _zone_closed_shell(room, spec, floor, "cobblestone", "white_terracotta",
                       "oxidized_copper", "spruce_planks", "deepslate_tiles")
    # 深色木柱/角柱
    for px in (6, 20):
        for z in (0, sz - 1):
            for y in range(1, sy - 2):
                room.set_block(px, y, z, "dark_oak_log")
    for pz in (6, 20):
        for x in (0, sx - 1):
            for y in range(1, sy - 2):
                room.set_block(x, y, pz, "dark_oak_log")
    for x in (0, sx - 1):
        for z in (0, sz - 1):
            for y in range(1, sy - 2):
                room.set_block(x, y, z, "dark_oak_log")
    # 顶下深色梁与暖光
    for x in (7, 19):
        for z in range(1, sz - 1):
            room.set_block(x, sy - 3, z, "dark_oak_log")
    for z in (7, 19):
        for x in range(1, sx - 1):
            room.set_block(x, sy - 3, z, "dark_oak_log")
    for lx, lz in ((10, 10), (16, 10), (10, 16), (16, 16)):
        room.set_block(lx, sy - 3, lz, "shroomlight")
    # 东侧四层退台（从低到高逐层收一格）
    for lvl, yy in enumerate((3, 5, 7, 9)):
        start = 20 + lvl
        for z in range(2, sz - 1):
            for x in range(start, sx - 1):
                block = "dark_oak_planks" if (x + z + lvl) % 2 else "spruce_planks"
                room.set_block(x, yy, z, block)
            room.set_block(start, yy, z, "oxidized_copper")
            if (z + lvl) % 6 == 0:
                room.set_block(sx - 2, yy, z, "cut_copper")
        # 退台下的吊灯（支撑 = 上一层楼板）
        for hz in (6, 12, 18):
            lx = start + 1
            if (lx, hz) not in rx and (lx, yy - 1, hz) not in reserved:
                _zone_hang_lantern(room, lx, yy - 1, hz)
        # 支撑木柱
        for pz in (3, 11, 23):
            for y in range(1, yy + 1):
                room.set_block(sx - 2, y, pz, "dark_oak_log")
    # 东墙暖窗
    for yy in (4, 6, 8, 10):
        for wz in (5, 13, 21):
            room.set_block(sx - 1, yy, wz, "shroomlight")
    # 西侧地灯/立灯
    for lx, lz in ((6, 9), (6, 17), (8, 5), (8, 21)):
        if (lx, lz) not in rx:
            _zone_stand_lantern(room, lx, 1, lz)
    if room_name == "rest":
        for cx0, cz0 in ((5, 8), (5, 18)):
            if (cx0, cz0) in rx:
                continue
            _campfire(room, cx0, cz0)
            for hx, hz in ((cx0 - 1, cz0), (cx0 + 1, cz0), (cx0, cz0 - 1), (cx0, cz0 + 1)):
                if (hx, hz) not in rx and _zone_state_air(room, hx, 1, hz):
                    room.set_block(hx, 1, hz, "hay_block")
        for bx, bz in ((7, 8), (7, 18)):
            if (bx, bz) not in rx and _zone_state_air(room, bx, 1, bz):
                room.set_block(bx, 1, bz, "barrel")
    elif room_name == "entrance":
        for z in (5, 6, 20, 21):
            room.set_block(13, 0, z, "cut_copper")
    elif room_name == "combat_a":
        for x in range(sx):
            for z in range(sz):
                if max(abs(x - cx), abs(z - cz)) == 6:
                    room.set_block(x, 0, z, "cut_copper")
    _zone_common_finish(room, spec)
    return room


def _build_zone_fork(act: int, room_name: str, spec: dict) -> Structure:
    """第一幕 B · 分叉走廊：35×7×35，低顶、假门框、铜条主道、转角红灯。"""
    sx, _sy, sz = spec["size"]
    cx, cz = zone_center(spec)
    ri = ZONE_ROOMS.index(room_name)
    room = _zone_blank(spec["size"])
    reserved, rx = _zone_reserved_sets(spec)

    def floor(x, z):
        if x in (0, sx - 1) or z in (0, sz - 1):
            return "cobblestone"
        if x == cx or z == cz:
            return "cut_copper" if ((x + z + ri) % 4 == 0) else "stone_bricks"
        if 15 <= x <= 19 and 15 <= z <= 19:
            return "mossy_cobblestone" if (x + z + ri) % 2 else "stone_bricks"
        if (x * 2 + z * 3 + ri) % 9 == 0:
            return "white_terracotta"
        return "stone_bricks" if (x // 2 + z // 2 + ri) % 2 else "white_terracotta"

    _zone_closed_shell(room, spec, floor, "cobblestone", "white_terracotta",
                       "oxidized_copper", "dark_oak_planks", "deepslate_tiles")
    # 顶下深色木梁
    for bz in (8, 26):
        for x in range(1, sx - 1):
            room.set_block(x, 4, bz, "dark_oak_log")

    def wall_col_ok(x: int, z: int) -> bool:
        return (x, z) not in rx and 1 <= x < sx - 1 and 1 <= z < sz - 1

    # 低顶假门群：纵横墙线 + 2 格门洞 + 氧化铜假门框
    for wx in (7, 12, 22, 27):
        for z in range(2, sz - 2):
            if not wall_col_ok(wx, z) or z % 6 in (0, 1):
                continue
            for y in range(1, 5):
                block = "white_terracotta" if y == 4 or (wx + z + y + ri) % 5 else "stone_bricks"
                room.set_block(wx, y, z, block)
            if z % 6 == 3:
                room.set_block(wx, 1, z, "oxidized_copper")
                room.set_block(wx, 2, z, "white_terracotta")
                room.set_block(wx, 3, z, "white_terracotta")
                room.set_block(wx, 4, z, "oxidized_copper")
    for wz in (7, 12, 22, 27):
        for x in range(2, sx - 2):
            if not wall_col_ok(x, wz) or x % 6 in (0, 1):
                continue
            for y in range(1, 5):
                block = "white_terracotta" if y == 4 or (x + wz + y + ri) % 5 else "stone_bricks"
                room.set_block(x, y, wz, block)
            if x % 6 == 3:
                room.set_block(x, 1, wz, "oxidized_copper")
                room.set_block(x, 2, wz, "white_terracotta")
                room.set_block(x, 3, wz, "white_terracotta")
                room.set_block(x, 4, wz, "oxidized_copper")
    # 转角红灯
    for lx, lz in ((8, 8), (26, 8), (8, 26), (26, 26), (cx, 7), (cx, 27), (7, cz), (27, cz)):
        if (lx, lz) not in rx:
            room.set_block(lx, 4, lz, "redstone_lamp", {"lit": "true"})
    # 立灯
    for lx, lz in ((6, 17), (28, 17), (17, 6), (17, 28), (9, 6), (25, 28)):
        if (lx, lz) not in rx and _zone_state_air(room, lx, 1, lz):
            _zone_stand_lantern(room, lx, 1, lz)
    if room_name == "event":
        for lx, lz in ((9, 9), (25, 25)):
            if (lx, lz) not in rx and _zone_state_air(room, lx, 1, lz):
                _zone_candle(room, lx, 1, lz, 2)
    elif room_name == "shop":
        for bx, bz in ((5, 5), (29, 29)):
            if (bx, bz) not in rx and _zone_state_air(room, bx, 1, bz):
                room.set_block(bx, 1, bz, "barrel")
    elif room_name == "combat_b":
        for lx, lz in ((6, 6), (28, 28)):
            if (lx, lz) not in rx and _zone_state_air(room, lx, 1, lz):
                room.set_block(lx, 1, lz, "cut_copper")
    _zone_common_finish(room, spec)
    return room


def _build_zone_well(act: int, room_name: str, spec: dict) -> Structure:
    """第一幕 C · 叠墙井院：25×18×25，四层环廊 + 天井 + 三座错高木桥 + 四角浅池。"""
    sx, sy, sz = spec["size"]
    cx, cz = zone_center(spec)
    ri = ZONE_ROOMS.index(room_name)
    room = _zone_blank(spec["size"])
    reserved, rx = _zone_reserved_sets(spec)

    def floor(x, z):
        if x in (0, sx - 1) or z in (0, sz - 1):
            return "cobblestone"
        if 11 <= x <= 13 and 11 <= z <= 13:
            return "stone_bricks"
        if x == 12 or z == 12:
            return "stone_bricks" if (x + z + ri) % 2 else "white_terracotta"
        if 9 <= x <= 15 and 9 <= z <= 15:
            return "mossy_cobblestone"
        if (x + z) % 5 == 0:
            return "cobblestone"
        return "white_terracotta" if (x // 2 + z // 2 + ri) % 2 else "stone_bricks"

    for x in range(sx):
        for z in range(sz):
            room.set_block(x, 0, z, floor(x, z))
    # 高外墙（开顶）：石砖墙裙 + 白陶瓦 + 氧化铜腰线 + 顶层深色木檐
    for x in range(sx):
        for z in range(sz):
            if x in (0, sx - 1) or z in (0, sz - 1):
                for y in range(1, 14):
                    if y <= 2:
                        block = "cobblestone"
                    elif y in (3, 10):
                        block = "oxidized_copper"
                    elif y == 13:
                        block = "dark_oak_log"
                    else:
                        block = "white_terracotta"
                    room.set_block(x, y, z, block)
    # 四角井底浅池（2×2 水源 + 1 格池沿，y=1；避开出生点口袋清空的外沿）
    for x0, z0 in ((6, 6), (17, 6), (6, 17), (17, 17)):
        for x in range(x0 - 1, x0 + 3):
            for z in range(z0 - 1, z0 + 3):
                if x in (x0 - 1, x0 + 2) or z in (z0 - 1, z0 + 2):
                    block = "stone_bricks" if (x + z) % 2 else "oxidized_copper"
                    room.set_block(x, 1, z, block)
                else:
                    room.set_block(x, 1, z, "water", {"level": "0"})
    # 四层环廊（y=3/6/9/12），内沿用氧化铜收边
    for gy in (3, 6, 9, 12):
        for x in range(2, sx - 2):
            for z in range(2, sz - 2):
                if x <= 5 or x >= sx - 6 or z <= 5 or z >= sz - 6:
                    block = "dark_oak_planks" if ((x + z + gy) // 3) % 2 else "spruce_planks"
                    room.set_block(x, gy, z, block)
        for z in range(6, 19):
            room.set_block(5, gy, z, "oxidized_copper")
            room.set_block(sx - 6, gy, z, "oxidized_copper")
        for x in range(6, 19):
            room.set_block(x, gy, 5, "oxidized_copper")
            room.set_block(x, gy, sz - 6, "oxidized_copper")
        for lx, lz in ((3, 6), (3, 12), (3, 18), (sx - 4, 6), (sx - 4, 12), (sx - 4, 18),
                       (6, 3), (12, 3), (18, 3), (6, sz - 4), (12, sz - 4), (18, sz - 4)):
            if (lx, lz) not in rx:
                room.set_block(lx, gy + 1, lz, "lantern",
                               {"hanging": "false", "waterlogged": "false"})
    for px, pz in ((2, 2), (sx - 3, 2), (2, sz - 3), (sx - 3, sz - 3)):
        for y in range(1, 13):
            room.set_block(px, y, pz, "dark_oak_log")
    # 三座错高木桥（无栏杆）
    for x in range(6, 19):
        for z in (11, 12):
            room.set_block(x, 5, z, "oxidized_copper" if x in (6, 18) else "dark_oak_planks")
    for z in range(6, 19):
        for x in (11, 12):
            room.set_block(x, 8, z, "oxidized_copper" if z in (6, 18) else "dark_oak_planks")
    for x in range(6, 19):
        for z in (15, 16):
            room.set_block(x, 11, z, "oxidized_copper" if x in (6, 18) else "spruce_planks")
    _zone_common_finish(room, spec)
    return room


def _build_zone_hall(act: int, room_name: str, spec: dict) -> Structure:
    """第二幕 A · 高耸厅堂：21×18×41，双排石英柱列 + 高窗冷光 + 尽头侧阶 + 蜡烛。"""
    sx, sy, sz = spec["size"]
    cx, cz = zone_center(spec)
    ri = ZONE_ROOMS.index(room_name)
    room = _zone_blank(spec["size"])
    reserved, rx = _zone_reserved_sets(spec)

    def floor(x, z):
        if x in (0, sx - 1) or z in (0, sz - 1):
            return "deepslate_tiles"
        if 9 <= x <= 11 and 19 <= z <= 21:
            return "quartz_block" if (x + z + ri) % 2 else "chiseled_deepslate"
        if x == 10 or z == 20:
            return "smooth_quartz" if (x + z + ri) % 3 else "oxidized_copper"
        return "polished_andesite" if (x // 2 + z // 3 + ri) % 2 else "smooth_quartz"

    _zone_closed_shell(room, spec, floor, "stone_bricks", "smooth_quartz",
                       "oxidized_copper", "stone_bricks", "deepslate_tiles")
    for z in (5, 15, 25, 35):
        for y in range(1, sy - 2):
            room.set_block(0, y, z, "chiseled_deepslate")
            room.set_block(sx - 1, y, z, "chiseled_deepslate")
    # 高窗：蓝白玻璃 + 内侧海晶窗台灯
    for z in (8, 13, 18, 23, 28, 33):
        for y in (9, 10, 11):
            room.set_block(0, y, z, "white_stained_glass")
            room.set_block(sx - 1, y, z, "white_stained_glass")
        for yy in (8,):
            room.set_block(0, yy, z, "light_blue_stained_glass")
            room.set_block(sx - 1, yy, z, "light_blue_stained_glass")
        room.set_block(1, 8, z, "sea_lantern")
        room.set_block(sx - 2, 8, z, "sea_lantern")
    # 双排七柱
    for px in (5, 15):
        for pz in (6, 11, 16, 21, 26, 31, 36):
            room.set_block(px, 1, pz, "chiseled_deepslate")
            for y in range(2, 14):
                room.set_block(px, y, pz, "quartz_pillar")
            room.set_block(px, 4, pz, "oxidized_copper")
            room.set_block(px, 14, pz, "chiseled_deepslate")
            room.set_block(px, 15, pz, "sea_lantern")
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, nz = px + dx, pz + dz
                if 1 <= nx < sx - 1 and 1 <= nz < sz - 1 and (nx, nz) not in rx \
                        and _zone_state_air(room, nx, 1, nz):
                    _zone_candle(room, nx, 1, nz, 2 if (px + pz) % 2 else 4)
                    break
    # 拱肋与顶灯
    for rz in (8, 18, 28, 38):
        for x in range(1, sx - 1):
            block = "cut_copper" if x in (9, 10, 11) else "stone_bricks"
            room.set_block(x, 15, rz, block)
    for lx, lz in ((5, 8), (15, 18), (5, 28), (15, 38), (10, 10), (10, 30)):
        room.set_block(lx, 16, lz, "sea_lantern")
    # 北端两侧阶台
    for x in list(range(1, 7)) + list(range(13, 20)):
        for z in range(1, 4):
            if (x, z) not in rx:
                room.set_block(x, 1, z, "smooth_quartz" if x % 2 else "polished_andesite")
    if room_name == "rest":
        for cx0, cz0 in ((4, 8), (4, 32), (16, 8), (16, 32)):
            if (cx0, cz0) not in rx and _zone_state_air(room, cx0, 1, cz0):
                _zone_candle(room, cx0, 1, cz0, 4)
    elif room_name == "combat_a":
        for z in (10, 30):
            for x in (5, 15):
                if (x, z) not in rx:
                    room.set_block(x, 0, z, "cut_copper")
    _zone_common_finish(room, spec)
    return room


def _build_zone_circle(act: int, room_name: str, spec: dict) -> Structure:
    """第二幕 B · 圆形密室：31×13×31，厚墙圆室 + 八柱/壁龛微光 + 中央铜环。"""
    sx, sy, sz = spec["size"]
    cx, cz = zone_center(spec)
    ri = ZONE_ROOMS.index(room_name)
    room = _zone_blank(spec["size"])
    reserved, rx = _zone_reserved_sets(spec)

    def floor(x, z):
        dx, dz = x - cx, z - cz
        r2 = dx * dx + dz * dz
        if r2 <= 12:
            return "chiseled_deepslate" if (x + z + ri) % 2 else "quartz_block"
        if r2 <= 25:
            return "quartz_block" if (x + z + ri) % 2 else "calcite"
        if r2 <= 64:
            return "polished_andesite" if (x // 2 + z // 2 + ri) % 2 else "calcite"
        if r2 <= 100:
            return "smooth_quartz" if (x + z + ri) % 3 else "polished_andesite"
        return "smooth_quartz"

    _zone_closed_shell(room, spec, floor, "stone_bricks", "smooth_quartz",
                       "oxidized_copper", "stone_bricks", "deepslate_tiles")
    # 圆室厚壁（r>10 填实至 y=10，四条门廊由 common_finish 打通）
    for x in range(1, sx - 1):
        for z in range(1, sz - 1):
            dx, dz = x - cx, z - cz
            r2 = dx * dx + dz * dz
            if r2 <= 100:
                continue
            for y in range(1, 11):
                if y == 4:
                    block = "oxidized_copper"
                elif y in (3, 8):
                    block = "stone_bricks"
                elif r2 <= 144:
                    block = "smooth_quartz" if (x + y + z) % 3 else "calcite"
                else:
                    block = "stone_bricks" if (x // 2 + z // 2 + y) % 2 else "smooth_quartz"
                room.set_block(x, y, z, block)
    # 中央铜环地面嵌纹
    for x in range(sx):
        for z in range(sz):
            dx, dz = x - cx, z - cz
            if dx * dx + dz * dz in (5, 8, 9, 13):
                room.set_block(x, 0, z, "oxidized_copper")
    # 八柱 + 壁龛烛
    pillars = [(cx - 8, cz - 3), (cx + 8, cz - 3), (cx - 8, cz + 3), (cx + 8, cz + 3),
               (cx - 3, cz - 8), (cx + 3, cz - 8), (cx - 3, cz + 8), (cx + 3, cz + 8)]
    for px, pz in pillars:
        room.set_block(px, 1, pz, "chiseled_deepslate")
        for y in range(2, 10):
            room.set_block(px, y, pz, "quartz_pillar")
        room.set_block(px, 4, pz, "oxidized_copper")
        room.set_block(px, 10, pz, "sea_lantern")
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, nz = px + dx, pz + dz
            if 1 <= nx < sx - 1 and 1 <= nz < sz - 1 and (nx, nz) not in rx \
                    and _zone_state_air(room, nx, 1, nz):
                _zone_candle(room, nx, 1, nz, 2 if (px + pz) % 2 else 4)
                break
    # 八处壁龛（外环处 8 个暗色石台 + 蜡烛）
    for idx in range(8):
        ang = idx * math.pi / 4
        nx = cx + int(round(9 * math.cos(ang)))
        nz = cz + int(round(9 * math.sin(ang)))
        if (nx, nz) in rx:
            continue
        if _zone_state_air(room, nx, 1, nz):
            room.set_block(nx, 1, nz, "chiseled_deepslate")
            if _zone_state_air(room, nx, 2, nz):
                _zone_candle(room, nx, 2, nz, 1)
    if room_name == "shop":
        for bx, bz in ((14, 6), (16, 24)):
            if (bx, bz) not in rx and _zone_state_air(room, bx, 1, bz):
                room.set_block(bx, 1, bz, "barrel")
    elif room_name == "combat_b":
        for lx, lz in ((10, 15), (20, 15)):
            if (lx, lz) not in rx and _zone_state_air(room, lx, 1, lz):
                room.set_block(lx, 1, lz, "calcite")
    _zone_common_finish(room, spec)
    return room


def _build_zone_bowl(act: int, room_name: str, spec: dict) -> Structure:
    """第二幕 C · 碗状空间：31×11×31 开顶，九格深同心石阶 + 铜环 + 碗沿灯柱。"""
    sx, sy, sz = spec["size"]
    cx, cz = zone_center(spec)
    ri = ZONE_ROOMS.index(room_name)
    room = _zone_blank(spec["size"])
    reserved, rx = _zone_reserved_sets(spec)

    def bowl_top(x: int, z: int) -> int:
        dx, dz = x - cx, z - cz
        r2 = dx * dx + dz * dz
        if r2 <= 36:
            return 0
        r = math.isqrt(r2)
        if r * r < r2:
            r += 1
        if r >= 16:
            return 9
        return r - 6

    for x in range(sx):
        for z in range(sz):
            dx, dz = x - cx, z - cz
            r2 = dx * dx + dz * dz
            if r2 <= 36:
                block = "chiseled_deepslate" if (x + z + ri) % 3 else "smooth_quartz"
            else:
                block = "calcite" if (x // 2 + z // 2 + ri) % 2 else "smooth_quartz"
            room.set_block(x, 0, z, block)
    for x in range(sx):
        for z in range(sz):
            top = bowl_top(x, z)
            if top <= 0:
                continue
            dx, dz = x - cx, z - cz
            r2 = dx * dx + dz * dz
            r = math.isqrt(r2)
            if r * r < r2:
                r += 1
            for y in range(1, top + 1):
                if y == top:
                    if r in (8, 11, 14):
                        block = "oxidized_copper"
                    else:
                        block = ("smooth_quartz", "polished_andesite", "calcite")[(r + ri) % 3]
                else:
                    block = "stone_bricks" if (x + y + z) % 2 else "calcite"
                room.set_block(x, y, z, block)
    posts = [(4, 4), (26, 4), (4, 26), (26, 26), (8, 4), (22, 4), (8, 26), (22, 26)]
    for idx, (px, pz) in enumerate(posts):
        top = bowl_top(px, pz)
        for y in range(top + 1, 11):
            room.set_block(px, y, pz, "quartz_pillar")
        if idx % 2 == 0:
            room.set_block(px, 10, pz, "sea_lantern")
        else:
            _zone_candle(room, px, 10, pz, 4)
    for cx0, cz0 in ((10, 4), (20, 4), (10, 26), (20, 26),
                     (5, 10), (25, 10), (5, 20), (25, 20)):
        if (cx0, cz0) in rx:
            continue
        top = bowl_top(cx0, cz0)
        y = top + 1
        if y < 11 and _zone_state_air(room, cx0, y, cz0):
            _zone_candle(room, cx0, y, cz0, 2 if (cx0 + cz0) % 2 else 4)
    if room_name == "boss":
        for x in range(sx):
            for z in range(sz):
                dx, dz = x - cx, z - cz
                if dx * dx + dz * dz in (5, 8, 9):
                    room.set_block(x, 0, z, "cut_copper")
    _zone_common_finish(room, spec)
    return room


def _build_zone_whitefield(act: int, room_name: str, spec: dict) -> Structure:
    """第三幕 A · 龟裂白地：41×5×41 开顶，白壳龟裂地面 + 半埋无字碑 + 低矮测石。"""
    sx, sy, sz = spec["size"]
    cx, cz = zone_center(spec)
    ri = ZONE_ROOMS.index(room_name)
    room = _zone_blank(spec["size"])
    reserved, rx = _zone_reserved_sets(spec)

    def floor(x, z):
        if (x + z) % 11 == 0 or (x - z) % 13 == 0 or (x // 5 + z // 5 + ri) % 7 == 0:
            return "gray_wool" if (x + z + ri) % 2 else "deepslate_tiles"
        if x in (0, sx - 1) or z in (0, sz - 1):
            return "white_terracotta" if (x + z) % 2 else "diorite"
        if x == cx or z == cz:
            return "smooth_stone" if (x + z + ri) % 3 else "smooth_quartz"
        m = (x // 4 + z // 4 + ri) % 3
        if m == 0:
            return "calcite"
        if m == 1:
            return "diorite"
        return "white_terracotta" if (x // 2 + z // 2) % 2 else "smooth_quartz"

    for x in range(sx):
        for z in range(sz):
            room.set_block(x, 0, z, floor(x, z))
    # 低白壳边缘（无高墙）
    for x in range(sx):
        for z in range(sz):
            if x in (0, sx - 1) or z in (0, sz - 1):
                room.set_block(x, 1, z, "white_terracotta" if (x + z) % 2 else "calcite")
    # 半格起伏：散落白壳测石
    for x in range(2, sx - 2):
        for z in range(2, sz - 2):
            if (x, z) in rx:
                continue
            if (x * 7 + z * 11 + ri * 3) % 23 == 0:
                block = ("snow_block", "smooth_quartz", "calcite")[(x + z) % 3]
                room.set_block(x, 1, z, block)
    # 半埋残碑
    stele_positions = [(7, 9), (8, 28), (33, 10), (30, 32), (12, 7), (28, 6),
                       (11, 33), (29, 35), (6, 17), (35, 24), (14, 14), (26, 26),
                       (6, 31), (34, 18), (16, 6), (24, 34)]
    for idx, (px, pz) in enumerate(stele_positions):
        if not (1 <= px < sx - 1 and 1 <= pz < sz - 1) or (px, pz) in rx:
            continue
        room.set_block(px, 0, pz, "deepslate_tiles")
        room.set_block(px, 1, pz, "chiseled_deepslate")
        if idx % 3 == 0 and (px, pz) not in rx:
            room.set_block(px, 2, pz, "chiseled_deepslate")
    if room_name == "rest":
        for lx, lz in ((9, 13), (31, 27)):
            if (lx, lz) not in rx and _zone_state_air(room, lx, 1, lz):
                room.set_block(lx, 1, lz, "snow_block")
    elif room_name == "entrance":
        for x in (8, 9, 10, 11):
            if (x, 18) not in rx:
                room.set_block(x, 0, 18, "deepslate_tiles")
    elif room_name == "combat_a":
        for x, z in ((12, 12), (28, 28)):
            if (x, z) not in rx:
                room.set_block(x, 1, z, "chiseled_deepslate")
    _zone_common_finish(room, spec)
    return room


def _build_zone_forest(act: int, room_name: str, spec: dict) -> Structure:
    """第三幕 B · 扭曲树林：35×14×35 开顶，同向斜生白桦枯林 + 根拱/枝拱 + 暗色残碑。"""
    sx, sy, sz = spec["size"]
    cx, cz = zone_center(spec)
    ri = ZONE_ROOMS.index(room_name)
    room = _zone_blank(spec["size"])
    reserved, rx = _zone_reserved_sets(spec)
    center_col = {(cx, y, cz) for y in range(1, sy)}

    def floor(x, z):
        if x in (0, sx - 1) or z in (0, sz - 1):
            return "white_terracotta" if (x + z) % 2 else "calcite"
        if x == cx or z == cz:
            return "smooth_quartz" if (x + z + ri) % 2 else "smooth_stone"
        if (x + z + ri) % 9 == 0:
            return "gray_wool"
        m = (x // 4 + z // 4 + ri) % 3
        if m == 0:
            return "calcite"
        if m == 1:
            return "diorite"
        return "white_terracotta" if (x // 2 + z // 2) % 2 else "calcite"

    for x in range(sx):
        for z in range(sz):
            room.set_block(x, 0, z, floor(x, z))
    for x in range(sx):
        for z in range(sz):
            if x in (0, sx - 1) or z in (0, sz - 1):
                room.set_block(x, 1, z, "white_terracotta" if (x + z) % 2 else "calcite")

    def can_set(x: int, y: int, z: int) -> bool:
        if not (1 <= x < sx - 1 and 1 <= z < sz - 1 and 1 <= y <= sy - 2):
            return False
        return (x, y, z) not in reserved and (x, y, z) not in center_col

    # 同向斜生枯树：6×6 网格去掉 4 个触石角锚点 → 32 株
    bases = []
    for gx in (4, 8, 12, 22, 26, 30):
        for gz in (4, 9, 14, 20, 25, 30):
            if (gx, gz) in rx:
                continue
            bases.append((gx, gz))
    for ti, (gx, gz) in enumerate(bases):
        base_len = 6 + ((gx * 3 + gz * 5 + ti + ri) % 4)
        trunk_cells = []
        for k in range(base_len):
            tx = gx + k // 2
            tz = gz + k // 3
            ty = 1 + k
            if ty > sy - 2:
                break
            if can_set(tx, ty, tz):
                room.set_block(tx, ty, tz, "stripped_birch_log")
                trunk_cells.append((tx, ty, tz))
        for dx, dz in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            rx0, rz0 = gx + dx, gz + dz
            if can_set(rx0, 1, rz0):
                room.set_block(rx0, 1, rz0, "stripped_oak_log")
        for tx, ty, tz in trunk_cells:
            if ty < 4 or (ty + tx + tz + ti) % 2 != 0:
                continue
            for d in (1, 2, 3):
                bx, bz, by = tx + d, tz + d // 2, ty + d // 2
                if by > sy - 2 or not can_set(bx, by, bz):
                    continue
                if not _zone_state_air(room, bx, by, bz):
                    continue
                if (d + ty) % 3 == 0:
                    block = "birch_log"
                elif (d + ty) % 2 == 0:
                    block = "stripped_oak_log"
                else:
                    block = "stripped_birch_log"
                room.set_block(bx, by, bz, block)
    # 保底：三种木料与暗色残碑
    for bx, bz, block in ((10, 10, "birch_log"), (11, 10, "stripped_oak_log"),
                          (10, 11, "stripped_birch_log")):
        if can_set(bx, 1, bz) and _zone_state_air(room, bx, 1, bz):
            room.set_block(bx, 1, bz, block)
    for px, pz in ((10, 26), (24, 10), (7, 20), (26, 28)):
        for y in (1, 2):
            if can_set(px, y, pz) and _zone_state_air(room, px, y, pz):
                room.set_block(px, y, pz, "chiseled_deepslate")
    for lx, lz in ((8, 17), (26, 17), (15, 8), (19, 26)):
        if (lx, lz) not in rx and _zone_state_air(room, lx, 1, lz):
            _zone_stand_lantern(room, lx, 1, lz)
    if room_name == "shop":
        for x in range(11, 15):
            if can_set(x, 1, 25) and _zone_state_air(room, x, 1, 25):
                room.set_block(x, 1, 25, "stripped_oak_log")
    elif room_name == "event":
        for x, z in ((11, 25), (12, 25), (11, 26), (12, 26)):
            if can_set(x, 1, z) and _zone_state_air(room, x, 1, z):
                room.set_block(x, 1, z, "white_terracotta")
    _zone_common_finish(room, spec)
    return room


def _build_zone_water(act: int, room_name: str, spec: dict) -> Structure:
    """第三幕 C · 停滞水域：37×7×37 开顶，四池静水（双层水源 + 封闭池岸）+ 十字堤道 + 半没碑。"""
    sx, sy, sz = spec["size"]
    cx, cz = zone_center(spec)
    ri = ZONE_ROOMS.index(room_name)
    room = _zone_blank(spec["size"])
    reserved, rx = _zone_reserved_sets(spec)

    def floor(x, z):
        if x <= 3 or x >= sx - 4 or z <= 3 or z >= sz - 4:
            return "white_terracotta" if (x + z + ri) % 2 else "calcite"
        if 16 <= x <= 20 or 16 <= z <= 20:
            return "smooth_quartz" if (x + z + ri) % 2 else "polished_andesite"
        if x == cx or z == cz:
            return "smooth_quartz" if (x + z) % 2 else "smooth_stone"
        m = (x // 4 + z // 4 + ri) % 3
        if m == 0:
            return "calcite"
        if m == 1:
            return "diorite"
        return "white_terracotta" if (x // 2 + z // 2) % 2 else "calcite"

    for x in range(sx):
        for z in range(sz):
            room.set_block(x, 0, z, floor(x, z))
    # 外圈低沿（开顶）
    for x in range(sx):
        for z in range(sz):
            if x in (0, sx - 1) or z in (0, sz - 1):
                room.set_block(x, 1, z, "calcite" if (x + z) % 2 else "white_terracotta")
    # 四池：9×9 池岸（y=1..2）、7×7 双层静水（y=1..2）、池内半没暗碑
    for pi, (x0, z0) in enumerate(((6, 6), (23, 6), (6, 23), (23, 23))):
        for x in range(x0, x0 + 9):
            for z in range(z0, z0 + 9):
                if x in (x0, x0 + 8) or z in (z0, z0 + 8):
                    for y in (1, 2):
                        if (x + y + z + pi) % 3 == 0:
                            block = "smooth_quartz"
                        elif (x + z) % 2:
                            block = "white_terracotta"
                        else:
                            block = "calcite"
                        room.set_block(x, y, z, block)
                else:
                    for y in (1, 2):
                        room.set_block(x, y, z, "water", {"level": "0"})
        offsets = ([(2, 2), (4, 2), (2, 5), (5, 4)] if room_name == "boss" and pi == 2
                   else [(2, 2), (4, 4), (2, 5)])
        for ox, oz in offsets:
            px, pz = x0 + ox, z0 + oz
            room.set_block(px, 2, pz, "chiseled_deepslate")
            room.set_block(px, 3, pz, "chiseled_deepslate")
    for lx, lz in ((8, 18), (28, 18), (18, 8), (18, 28), (4, 18), (32, 18)):
        if (lx, lz) not in rx and _zone_state_air(room, lx, 1, lz):
            _zone_stand_lantern(room, lx, 1, lz)
    if room_name == "elite":
        for lx, lz in ((16, 16), (20, 20)):
            if (lx, lz) not in rx and _zone_state_air(room, lx, 1, lz):
                room.set_block(lx, 1, lz, "smooth_quartz")
    elif room_name == "combat_c":
        for lx, lz in ((18, 15), (18, 21)):
            if (lx, lz) not in rx and _zone_state_air(room, lx, 1, lz):
                room.set_block(lx, 1, lz, "diorite")
    _zone_common_finish(room, spec)
    return room


def build_zone_template(template_id: str) -> Structure:
    if template_id not in ZONE_TEMPLATES:
        raise KeyError(f"unknown zone template {template_id!r}")
    if template_id == "camp":
        return build_zone_camp()
    spec = zone_spec(template_id)
    act, room_name = spec["act"], spec["room"]
    builders = {
        (1, "vertical"): _build_zone_vertical,
        (1, "fork"): _build_zone_fork,
        (1, "well"): _build_zone_well,
        (2, "hall"): _build_zone_hall,
        (2, "circle"): _build_zone_circle,
        (2, "bowl"): _build_zone_bowl,
        (3, "whitefield"): _build_zone_whitefield,
        (3, "forest"): _build_zone_forest,
        (3, "water"): _build_zone_water,
    }
    return builders[(act, spec["zone_key"])](act, room_name, spec)


# --------------------------------------------------------------------------- C2 verify / stats / IO
def _zone_light_levels(room: Structure) -> dict[tuple[int, int, int], int]:
    """Full-volume conservative block-light BFS for variable-size C2 templates."""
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
            if (nx, ny, nz) in air:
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
            if (nx, ny, nz) not in air:
                continue
            cand = lv - 1
            if cand > levels.get((nx, ny, nz), 0):
                levels[(nx, ny, nz)] = cand
                queue.append((nx, ny, nz))
    return levels


def _verify_zone_landmarks(template_id: str, spec: dict, room: Structure) -> list[str]:
    p: list[str] = []
    counts = _block_counts(room)
    zk = spec["zone_key"]
    _sx, _sy, _sz = spec["size"]
    cx, cz = zone_center(spec)
    if template_id == "camp":
        got, props = _state(room, 8, 1, 17)
        if got != "campfire" or props.get("lit") != "true":
            p.append("camp landmark: campfire at (8,1,17) missing/unlit")
    elif zk == "vertical":
        for yy in (3, 5, 7, 9):
            if _state(room, 24, yy, 10)[0] == "air":
                p.append(f"vertical landmark: east terrace level y={yy} missing at (24,{yy},10)")
        if counts.get("shroomlight", 0) < 4:
            p.append("vertical landmark: warm shroomlight windows < 4")
    elif zk == "fork":
        if counts.get("redstone_lamp", 0) < 4:
            p.append("fork landmark: corner redstone lamps < 4")
        if counts.get("dark_oak_log", 0) < 2:
            p.append("fork landmark: dark-oak ceiling beams missing")
    elif zk == "well":
        for gy in (3, 6, 9, 12):
            if _state(room, 3, gy, 12)[0] == "air":
                p.append(f"well landmark: gallery level y={gy} missing at (3,{gy},12)")
        for x, y, z in ((12, 5, 11), (11, 8, 12), (12, 11, 15)):
            if _state(room, x, y, z)[0] == "air":
                p.append(f"well landmark: staggered bridge missing at ({x},{y},{z})")
        if counts.get("water", 0) < 16:
            p.append(f"well landmark: water {counts.get('water', 0)} < 16")
    elif zk == "hall":
        if counts.get("quartz_pillar", 0) < 50:
            p.append(f"hall landmark: quartz_pillar {counts.get('quartz_pillar', 0)} < 50")
        if counts.get("light_blue_stained_glass", 0) < 4 or counts.get("white_stained_glass", 0) < 4:
            p.append("hall landmark: high stained-glass windows missing")
        if _state(room, 5, 8, 11)[0] != "quartz_pillar":
            p.append("hall landmark: column shaft at (5,8,11) is not quartz_pillar")
    elif zk == "circle":
        pillars = [(cx - 8, cz - 3), (cx + 8, cz - 3), (cx - 8, cz + 3), (cx + 8, cz + 3),
                   (cx - 3, cz - 8), (cx + 3, cz - 8), (cx - 3, cz + 8), (cx + 3, cz + 8)]
        bad = [(px, pz) for px, pz in pillars if _state(room, px, 5, pz)[0] != "quartz_pillar"]
        if bad:
            p.append(f"circle landmark: pillar shafts not quartz_pillar at {bad[:3]}")
        if _state(room, 4, 5, 15)[0] == "air":
            p.append("circle landmark: circular thick wall sample (4,5,15) is air")
        if counts.get("candle", 0) < 8:
            p.append(f"circle landmark: candles {counts.get('candle', 0)} < 8")
    elif zk == "bowl":
        if _state(room, cx + 6, 1, cz)[0] != "air":
            p.append("bowl landmark: flat bottom radius<=6 not clear east of centre")
        if _state(room, cx + 7, 1, cz)[0] == "air":
            p.append("bowl landmark: first step r=7 missing east of centre")
        if _state(room, cx + 14, 8, cz)[0] == "air":
            p.append("bowl landmark: ninth step r=14 top y=8 missing east of centre")
        if _state(room, cx + 14, 9, cz)[0] != "air":
            p.append("bowl landmark: step above top y=9 at r=14 is not air")
        if counts.get("quartz_pillar", 0) < 4:
            p.append("bowl landmark: rim quartz_pillar posts < 4")
        if counts.get("candle", 0) < 4:
            p.append("bowl landmark: rim candles < 4")
    elif zk == "whitefield":
        if counts.get("chiseled_deepslate", 0) < 4:
            p.append("whitefield landmark: dark half-buried steles < 4")
        if counts.get("gray_wool", 0) < 10:
            p.append("whitefield landmark: dark crack inlays < 10")
        if counts.get("diorite", 0) < 10 or counts.get("smooth_quartz", 0) < 4:
            p.append("whitefield landmark: white shell materials incomplete")
    elif zk == "forest":
        if counts.get("stripped_birch_log", 0) < 100:
            p.append(f"forest landmark: stripped_birch_log {counts.get('stripped_birch_log', 0)} < 100")
        if counts.get("stripped_oak_log", 0) < 20:
            p.append(f"forest landmark: stripped_oak_log {counts.get('stripped_oak_log', 0)} < 20")
        if counts.get("birch_log", 0) < 1:
            p.append("forest landmark: birch_log branches missing")
        if counts.get("chiseled_deepslate", 0) < 4:
            p.append("forest landmark: dark steles < 4")
    elif zk == "water":
        water_cells = [(x, y, z) for (x, y, z), sid in room._blocks.items()
                       if room._palette[sid][0].split(":", 1)[1] == "water"]
        if len(water_cells) < 300:
            p.append(f"water landmark: water cells {len(water_cells)} < 300")
        for qx, qz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            if not any((x - cx) * qx > 0 and (z - cz) * qz > 0 for x, _y, z in water_cells):
                p.append(f"water landmark: quadrant ({qx},{qz}) has no pool")
        half = sum(1 for (x, y, z), sid in room._blocks.items()
                   if y == 2 and room._palette[sid][0].split(":", 1)[1] == "chiseled_deepslate")
        if half < 4:
            p.append("water landmark: half-submerged steles < 4")
        if counts.get("lantern", 0) < 1:
            p.append("water landmark: warm lanterns missing")
    return p


def verify_zone_template(template_id: str, room: Structure) -> list[str]:
    """Self-check for one C2 canonical template (variable size / open-top / water)."""
    problems: list[str] = []
    if template_id not in ZONE_TEMPLATES:
        return [f"zones/{template_id}: unknown template"]
    spec = zone_spec(template_id)
    sx, sy, sz = spec["size"]
    cx, cz = zone_center(spec)
    if tuple(room.size) != spec["size"]:
        return [f"zones/{template_id}: size {room.size} != {spec['size']}"]
    if room.block_count() != sx * sy * sz:
        problems.append(f"block_count {room.block_count()} != full volume {sx * sy * sz}")
    counts = _block_counts(room)
    used = set(counts)
    forbidden = sorted(used & FORBIDDEN_BLOCKS)
    if forbidden:
        problems.append(f"forbidden blocks used: {forbidden}")
    unknown = sorted(used - ALLOWED_BLOCKS)
    if unknown:
        problems.append(f"blocks outside the 1.20.1 allowed palette: {unknown}")
    if "light" in used:
        problems.append("invisible `light` block is not allowed")
    if "water" in used and template_id not in ZONE_WATER_TEMPLATES:
        problems.append("water found in a template outside the declared pool/well zones")
    # floor solid
    floor_holes = [(x, z) for x in range(sx) for z in range(sz)
                   if _state(room, x, 0, z)[0] == "air"]
    if floor_holes:
        problems.append(f"floor holes: {floor_holes[:5]}")
    # open-top vs closed roof
    top_air = sum(1 for x in range(sx) for z in range(sz)
                  if _state(room, x, sy - 1, z)[0] == "air")
    if spec["open_top"]:
        if _state(room, cx, sy - 1, cz)[0] != "air":
            problems.append("open-top centre top cell is not air")
        if top_air < (sx * sz) // 2:
            problems.append(f"open-top top layer too solid: {top_air}/{sx * sz} air")
    else:
        if top_air:
            problems.append(f"closed room has {top_air} air cells in roof layer")
        ceil_air = sum(1 for x in range(sx) for z in range(sz)
                       if _state(room, x, sy - 2, z)[0] == "air")
        if ceil_air:
            problems.append(f"closed room has {ceil_air} air cells in ceiling layer")
    # gates: 3x3 iron bars + frame + lit lintel
    for side in spec["gates"]:
        if side in ("n", "s"):
            z = 0 if side == "n" else sz - 1
            for x in range(cx - 1, cx + 2):
                for y in (1, 2, 3):
                    if _state(room, x, y, z)[0] != "iron_bars":
                        problems.append(f"gate {side} opening ({x},{y},{z}) is not iron_bars")
                        break
            if _emission(*_state(room, cx, 4, z)) <= 0:
                problems.append(f"gate {side} lintel lamp at (cx,4,z) is not an emitter")
            for x in (cx - 2, cx + 2):
                if _state(room, x, 1, z)[0] == "air":
                    problems.append(f"gate {side} jamb missing at ({x},1,{z})")
        else:
            x = 0 if side == "w" else sx - 1
            for zz in range(cz - 1, cz + 2):
                for y in (1, 2, 3):
                    if _state(room, x, y, zz)[0] != "iron_bars":
                        problems.append(f"gate {side} opening ({x},{y},{zz}) is not iron_bars")
                        break
            if _emission(*_state(room, x, 4, cz)) <= 0:
                problems.append(f"gate {side} lintel lamp at (x,4,cz) is not an emitter")
            for zz in (cz - 2, cz + 2):
                if _state(room, x, 1, zz)[0] == "air":
                    problems.append(f"gate {side} jamb missing at ({x},1,{zz})")
    # playable clearance
    playable = zone_playable_cells(template_id)
    blocked = sorted(c for c in playable if _state(room, *c)[0] != "air")
    if blocked:
        shown = ", ".join(f"({x},{y},{z})={_state(room, x, y, z)[0]}" for x, y, z in blocked[:8])
        problems.append(f"{len(blocked)} reserved clearance cells are not air: {shown}")
    for x, z in zone_slip_cells(spec):
        if _state(room, x, 0, z)[0] != "mossy_stone_bricks":
            problems.append(f"slipstone floor ({x},0,{z}) is not mossy_stone_bricks")
    for x, z in list(zone_touchstones(spec).values()) + zone_stele_anchors(spec):
        if _emission(*_state(room, x, 0, z)) <= 0:
            problems.append(f"anchor floor ({x},0,{z}) has no block-light emitter")
    # support rules (full height)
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
    # fence / iron-bar connection states
    for block, attach in (("iron_bars", BARS_ATTACH), ("oak_fence", FENCE_ATTACH)):
        for (x, y, z), sid in sorted(room._blocks.items()):
            short, props = room._palette[sid]
            if short.split(":", 1)[1] != block:
                continue
            for key, value in _expected_connections(room, x, y, z, attach).items():
                if props.get(key) != value:
                    problems.append(
                        f"{block} at ({x},{y},{z}) {key}={props.get(key)!r}, want {value!r}")
    # static water: source level=0, non-air support below, no horizontal air
    for (x, y, z), sid in sorted(room._blocks.items()):
        short, props = room._palette[sid]
        if short.split(":", 1)[1] != "water":
            continue
        if props.get("level") != "0":
            problems.append(f"water at ({x},{y},{z}) level={props.get('level')!r}, want source 0")
        if _state(room, x, y - 1, z)[0] == "air":
            problems.append(f"water at ({x},{y},{z}) has air below")
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if _state(room, x + dx, y, z + dz)[0] == "air":
                problems.append(f"water at ({x},{y},{z}) has air neighbour ({dx},{dz})")
    # block light: key playable cells + teleport centre
    levels = _zone_light_levels(room)
    dark = sorted(c for c in playable if levels.get(c, 0) < MIN_LIGHT)
    if dark:
        shown = ", ".join(f"({x},{y},{z})={levels.get((x, y, z), 0)}" for x, y, z in dark[:8])
        problems.append(f"{len(dark)} playable cells below block light {MIN_LIGHT}: {shown}")
    centre_lv = levels.get((cx, 1, cz), 0)
    if centre_lv < CENTER_MIN_LIGHT:
        problems.append(f"centre ({cx},1,{cz}) block light {centre_lv} < {CENTER_MIN_LIGHT}")
    # theme / zone signature
    for block, need in zone_signature_blocks(template_id).items():
        have = counts.get(block, 0)
        if have < need:
            problems.append(f"theme signature {block} = {have}, need >= {need}")
    problems.extend(_verify_zone_landmarks(template_id, spec, room))
    return [f"zones/{template_id}: {p}" for p in problems]


def zone_stats(template_id: str, room: Structure) -> dict[str, float | int]:
    counts = _block_counts(room)
    sx, sy, sz = room.size
    levels = _zone_light_levels(room)
    playable = zone_playable_cells(template_id)
    lv = [levels.get(c, 0) for c in sorted(playable)]
    decor = sum(1 for x in range(1, sx - 1) for z in range(1, sz - 1)
                for y in range(1, sy) if _state(room, x, y, z)[0] != "air")
    interior_vol = (sx - 2) * (sz - 2) * (sy - 1)
    return {
        "size": f"{sx}x{sy}x{sz}",
        "nonair": sum(1 for x in range(sx) for y in range(sy) for z in range(sz)
                      if _state(room, x, y, z)[0] != "air"),
        "decor": decor,
        "fill_pct": round(100.0 * decor / interior_vol, 1) if interior_vol else 0.0,
        "light_min": min(lv) if lv else 0,
        "light_avg": round(sum(lv) / len(lv), 1) if lv else 0.0,
        "centre_light": levels.get((sx // 2, 1, sz // 2), 0),
        "water": counts.get("water", 0),
        "palette": len(room._palette),
        "blocks": len(counts),
    }


def default_zones_dir() -> Path:
    return PROJECT_ROOT / "pack" / "data" / NS / "structures" / "zones"


def write_zones(out_dir: Path | None = None) -> dict[str, int]:
    """Write and validate all 31 canonical C2 templates; returns id -> byte size."""
    out_dir = out_dir or default_zones_dir()
    out_dir.mkdir(parents=True, exist_ok=True)
    written: dict[str, int] = {}
    for template_id in ZONE_TEMPLATES:
        room = build_zone_template(template_id)
        problems = verify_zone_template(template_id, room)
        if problems:
            raise ValueError(
                f"zone {template_id} failed self-check ({len(problems)} problem(s)):\n  - "
                + "\n  - ".join(problems))
        data = room.to_gzip()
        if build_zone_template(template_id).to_gzip() != data:
            raise ValueError(f"zone {template_id} is not deterministic")
        target = out_dir / f"{template_id}.nbt"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        name_read, root, raw = read_nbt_file(target)
        if name_read != "" or root.type != 10 or raw != room.to_nbt():
            raise ValueError(f"zone {template_id}: bad NBT round-trip")
        written[template_id] = len(data)
    return written


def _check_zones(out_dir: Path) -> int:
    """Validate existing C2 zone templates: missing / bad NBT / stale / self-check."""
    bad = 0
    for template_id in ZONE_TEMPLATES:
        path = out_dir / f"{template_id}.nbt"
        fresh_room = build_zone_template(template_id)
        problems = verify_zone_template(template_id, fresh_room)
        if not path.exists():
            print(f"ZONE {template_id}: MISSING"
                  + (f" (rebuilt self-check PASS)" if not problems else f" (rebuilt self-check FAIL: {problems[:2]})"))
            bad += 1
            continue
        try:
            name_read, root, raw = read_nbt_file(path)
        except Exception as exc:  # noqa: BLE001
            print(f"ZONE {template_id}: BAD ({exc})")
            bad += 1
            continue
        size = path.stat().st_size
        if name_read != "" or root.type != 10:
            print(f"ZONE {template_id}: BAD (root name={name_read!r}, type={root.type})")
            bad += 1
            continue
        if problems:
            print(f"ZONE {template_id}: BAD self-check ({len(problems)} problem(s)): {problems[:3]}")
            bad += 1
            continue
        fresh = fresh_room.to_gzip()
        if path.read_bytes() != fresh:
            print(f"ZONE {template_id}: STALE ({size} B on disk vs {len(fresh)} B rebuilt; "
                  f"run without --check to regenerate)")
            bad += 1
            continue
        print(f"ZONE {template_id}: OK ({size} B, bytes == fresh build, self-check PASS)")
    if bad:
        print(f"CHECK: {bad}/{len(ZONE_TEMPLATES)} zone templates not OK in {out_dir}")
    else:
        print(f"CHECK: {len(ZONE_TEMPLATES)}/{len(ZONE_TEMPLATES)} zone templates OK in {out_dir} "
              f"(bytes == fresh build, self-check PASS)")
    return bad


def _zone_chunk_box(origin: list[int] | tuple[int, ...], size: tuple[int, int, int]) -> tuple[list[int], int]:
    x, _y, z = origin
    sx, _sy, sz = size
    x2 = ((x + sx - 1) // 16) * 16 + 15
    z2 = ((z + sz - 1) // 16) * 16 + 15
    chunks = ((x2 - x) // 16 + 1) * ((z2 - z) // 16 + 1)
    return [x, z, x2, z2], chunks


def _zone_world_room_entry(template_id: str, origin: list[int]) -> dict:
    spec = zone_spec(template_id)
    contract = zone_contract(template_id)
    fl, chunks = _zone_chunk_box(origin, spec["size"])
    contract["origin"] = list(origin)
    contract["chunks"] = chunks
    contract["forceload"] = fl
    return contract


def zone_world_config() -> dict:
    """Deterministic three-act wing layout + forceload inventory for game.json world.zones."""
    camp_origin = list(ZONE_LAYOUT_CAMP_ORIGIN)
    camp_entry = _zone_world_room_entry("camp", camp_origin)
    regions: list[list[int]] = [list(camp_entry["forceload"])]
    acts: dict[str, dict] = {}
    for act in (1, 2, 3):
        wing = ZONE_LAYOUT_WINGS[act]
        rooms: dict[str, dict] = {}
        z_cursor = wing["z"]
        act_chunks = 0
        for row in wing["rows"]:
            x_cursor = ZONE_LAYOUT_BASE_X
            row_depth = 0
            for room_name in row:
                template_id = zone_template_id(act, room_name)
                spec = zone_spec(template_id)
                origin = [x_cursor, ZONE_LAYOUT_BASE_Y, z_cursor]
                entry = _zone_world_room_entry(template_id, origin)
                rooms[room_name] = entry
                regions.append(list(entry["forceload"]))
                act_chunks += int(entry["chunks"])
                span_w = (int(entry["forceload"][2]) - x_cursor) // 16 + 1
                span_d = (int(entry["forceload"][3]) - z_cursor) // 16 + 1
                x_cursor += span_w * 16
                row_depth = max(row_depth, span_d)
            z_cursor += row_depth * 16
        acts[str(act)] = {
            "id": act, "key": ZONE_ACT_KEYS[act],
            "color": ZONE_ACT_COLORS[act],
            "forceload_chunks": act_chunks,
            "rooms": rooms,
        }
    total_chunks = int(camp_entry["chunks"]) + sum(int(acts[str(a)]["forceload_chunks"]) for a in (1, 2, 3))
    return {
        "version": 1,
        "runtime_wired": False,
        "floor_y": ZONE_LAYOUT_BASE_Y,
        "camp": camp_entry,
        "acts": acts,
        "themes": {
            "camp": {"key": "camp", "color": "gray"},
            "1": {"key": ZONE_ACT_KEYS[1], "color": ZONE_ACT_COLORS[1]},
            "2": {"key": ZONE_ACT_KEYS[2], "color": ZONE_ACT_COLORS[2]},
            "3": {"key": ZONE_ACT_KEYS[3], "color": ZONE_ACT_COLORS[3]},
        },
        "forceload_regions": regions,
        "forceload_chunks_total": total_chunks,
        "forceload_limit_per_dim": FORCELOAD_LIMIT_PER_DIM,
        "legacy_compat": {
            "runtime": "legacy_rooms_compat",
            "legacy_room_chunks": LEGACY_LEGACY_ROOM_CHUNKS,
            "arena_chunks": LEGACY_ARENA_CHUNKS,
            "legacy_forceload_chunks": LEGACY_LEGACY_ROOM_CHUNKS + LEGACY_ARENA_CHUNKS,
            "combined_forceload_chunks": total_chunks + LEGACY_LEGACY_ROOM_CHUNKS + LEGACY_ARENA_CHUNKS,
        },
        "staging": {
            "setup_function": "abyss:world/zones_setup",
            "forceload_function": "abyss:world/zones_forceload",
            "sync_act_function": "abyss:world/zones_sync_act",
            "cleanup_function": "abyss:world/zones_cleanup",
            "setup_places": ["camp", "act1", "act2", "act3"],
            "camp_templates": 1,
            "act_templates": 30,
            "runtime_wired": False,
            "run_start_hook": "not_wired",
            "act_advance_hook": "not_wired",
        },
    }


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
    # ---- C2: world.zones (31 canonical templates, three-act layout, forceload inventory) ----
    zones = world.get("zones")
    if not isinstance(zones, dict):
        problems.append("world.zones must be an object (C2 31 templates / three-act layout)")
        return problems
    canonical = zone_world_config()
    if zones != canonical:
        problems.append("world.zones is stale: regenerate from gen_world.zone_world_config()")
    zone_boxes: list[tuple[str, int, int, int, int]] = []
    zone_chunks: set[tuple[int, int]] = set()
    listed_regions: list[list[int]] = []

    def check_entry(label: str, entry: dict, template_id: str) -> None:
        spec = zone_spec(template_id)
        contract = zone_contract(template_id)
        if entry.get("template") != contract["template"]:
            problems.append(f"world.zones.{label}.template != {contract['template']}")
        if entry.get("size") != list(spec["size"]):
            problems.append(f"world.zones.{label}.size != {list(spec['size'])}")
        origin = entry.get("origin")
        if not (isinstance(origin, list) and len(origin) == 3 and all(
                isinstance(v, int) for v in origin)):
            problems.append(f"world.zones.{label}.origin must be [x,y,z]")
            return
        x, y, z = origin
        if y != floor_y:
            problems.append(f"world.zones.{label} y {y} != floor_y {floor_y}")
        if x % 16 or z % 16:
            problems.append(f"world.zones.{label} origin must be chunk-aligned")
        for key in ("gates", "center", "spawn_points", "boss_spawn",
                    "touchstones", "slipstone", "stele_anchors", "open_top"):
            if entry.get(key) != contract[key]:
                problems.append(f"world.zones.{label}.{key} != local contract")
        fl, chunks = _zone_chunk_box(origin, spec["size"])
        if entry.get("forceload") != fl or entry.get("chunks") != chunks:
            problems.append(f"world.zones.{label} forceload/chunks != computed chunk box")
        listed_regions.append(list(fl))
        for cx_ in range(fl[0] // 16, fl[2] // 16 + 1):
            for cz_ in range(fl[1] // 16, fl[3] // 16 + 1):
                if (cx_, cz_) in zone_chunks:
                    problems.append(f"world.zones.{label} forceload chunk ({cx_},{cz_}) duplicated")
                zone_chunks.add((cx_, cz_))
        zone_boxes.append((label, x, x + spec["size"][0], z, z + spec["size"][2]))

    camp = zones.get("camp")
    if not isinstance(camp, dict):
        problems.append("world.zones.camp must be an object")
    else:
        check_entry("camp", camp, "camp")
    acts = zones.get("acts")
    if not isinstance(acts, dict) or sorted(acts) != ["1", "2", "3"]:
        problems.append("world.zones.acts must have keys 1, 2, 3")
    else:
        for act in (1, 2, 3):
            a_meta = acts[str(act)]
            if not isinstance(a_meta, dict):
                problems.append(f"world.zones.acts.{act} must be an object")
                continue
            if a_meta.get("key") != ZONE_ACT_KEYS[act]:
                problems.append(f"world.zones.acts.{act} theme key mismatch")
            a_rooms = a_meta.get("rooms")
            if not isinstance(a_rooms, dict) or sorted(a_rooms) != sorted(ZONE_ROOMS):
                problems.append(f"world.zones.acts.{act}.rooms must have the 10 C2 rooms")
                continue
            if a_meta.get("forceload_chunks") != sum(
                    int(a_rooms[r].get("chunks", -1)) for r in ZONE_ROOMS):
                problems.append(f"world.zones.acts.{act}.forceload_chunks mismatch")
            for room in ZONE_ROOMS:
                check_entry(f"act{act}.{room}", a_rooms[room], zone_template_id(act, room))
    if zones.get("forceload_regions") != listed_regions:
        problems.append("world.zones.forceload_regions does not match room chunk boxes")
    if zones.get("forceload_chunks_total") != len(zone_chunks):
        problems.append("world.zones.forceload_chunks_total != unique zone chunks")
    # zone-vs-zone and zone-vs-legacy block overlap
    for i, a in enumerate(zone_boxes):
        for b in zone_boxes[i + 1:]:
            if a[1] < b[2] and b[1] < a[2] and a[3] < b[4] and b[3] < a[4]:
                problems.append(f"zones {a[0]} and {b[0]} overlap")
        for b in boxes:
            if a[1] < b[2] and b[1] < a[2] and a[3] < b[4] and b[3] < a[4]:
                problems.append(f"zone {a[0]} overlaps legacy room {b[0]}")
    # forceload cap: legacy 10 rooms + arena (44) + all 31 zones <= 256 chunks/dimension
    legacy_chunks: set[tuple[int, int]] = set()
    legacy_room_chunks = 0
    for name in ROOM_ORDER:
        origin = rooms.get(name)
        if isinstance(origin, list) and len(origin) == 3:
            fl, chunks = _zone_chunk_box(origin, ROOM_SIZE)
            legacy_room_chunks += chunks
            for cx_ in range(fl[0] // 16, fl[2] // 16 + 1):
                for cz_ in range(fl[1] // 16, fl[3] // 16 + 1):
                    legacy_chunks.add((cx_, cz_))
    if legacy_room_chunks != LEGACY_LEGACY_ROOM_CHUNKS:
        problems.append(f"legacy room chunks {legacy_room_chunks} != {LEGACY_LEGACY_ROOM_CHUNKS}")
    if zone_chunks & legacy_chunks:
        problems.append("zone forceload chunks overlap legacy room chunks")
    combined = len(zone_chunks) + legacy_room_chunks + LEGACY_ARENA_CHUNKS
    if combined > FORCELOAD_LIMIT_PER_DIM:
        problems.append(f"combined forceload {combined} > {FORCELOAD_LIMIT_PER_DIM} chunks/dimension")
    if zones.get("legacy_compat", {}).get("combined_forceload_chunks") != combined:
        problems.append("world.zones.legacy_compat.combined_forceload_chunks mismatch")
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
    zones_dir = out_dir.parent / "zones"
    altar_dir = out_dir.parent / "word_altar"
    game = None
    if args.game.exists():
        game = json.loads(args.game.read_text(encoding="utf-8"))
    if args.check:
        rc_rooms = _check_existing(out_dir)
        rc_zones = _check_zones(zones_dir)
        rc_altar = _check_word_altar(altar_dir)
        rc_world = 0
        if game is not None and "world" in game:
            world_problems = validate_world_config(game["world"])
            for p in world_problems:
                print("WORLD-CONFIG:", p)
            rc_world = 1 if world_problems else 0
            if not world_problems:
                print(f"WORLD-CONFIG: 10 legacy rooms + 31 zones chunk-aligned, no overlap, "
                      f"forceload {game['world']['zones']['forceload_chunks_total']}+44="
                      f"{game['world']['zones']['legacy_compat']['combined_forceload_chunks']}"
                      f"/{FORCELOAD_LIMIT_PER_DIM} chunks PASS")
        return 1 if (rc_rooms or rc_zones or rc_altar or rc_world) else 0
    written = write_rooms(out_dir)
    zones_written = write_zones(zones_dir)
    altar_written = write_word_altar(altar_dir)
    print(f"WORD-ALTAR {len(altar_written)}/{len(WORD_ALTAR_EFFECTS)} written to {altar_dir} "
          f"(B10: bridge / water / road, 5x3x3 each)")
    print(f"ROOMS {len(written)}/{len(ROOM_ORDER)} written to {out_dir} "
          f"(legacy act 1 compat: 27x8x27, visible decor light only, no `light` block)")
    print(f"  {'room':9s} {'label':6s} {'theme':26s} {'bytes':>6s} {'nonair':>6s} "
          f"{'decor':>5s} {'fill%':>5s} {'light':>7s} {'ctr':>3s} {'pal':>3s}")
    for name in ROOM_ORDER:
        room = build_room(name)
        st = room_stats(room)
        light = f"{st['light_min']:>2d}/{st['light_avg']:>4.1f}"
        print(f"  {name:9s} {ROOM_LABELS[name]:6s} {ROOM_THEMES[name]:26s} "
              f"{written[name]:6d} {st['nonair']:6d} {st['decor']:5d} "
              f"{st['fill_pct']:5.1f} {light:>7s} {st['centre_light']:3d} {st['palette']:3d}")
    print(f"ZONES {len(zones_written)}/{len(ZONE_TEMPLATES)} written to {zones_dir} "
          f"(C2: camp + 3 acts x 10; 1.20.1 palette; three themes)")
    print(f"  {'template':18s} {'size':9s} {'bytes':>6s} {'nonair':>6s} {'decor':>5s} "
          f"{'fill%':>5s} {'light':>7s} {'ctr':>3s} {'water':>5s} {'pal':>3s}")
    for template_id in ZONE_TEMPLATES:
        room = build_zone_template(template_id)
        st = zone_stats(template_id, room)
        light = f"{st['light_min']:>2d}/{st['light_avg']:>4.1f}"
        print(f"  {template_id:18s} {st['size']:9s} {zones_written[template_id]:6d} "
              f"{st['nonair']:6d} {st['decor']:5d} {st['fill_pct']:5.1f} {light:>7s} "
              f"{st['centre_light']:3d} {st['water']:5d} {st['palette']:3d}")
    if game is not None and "world" in game:
        problems = validate_world_config(game["world"])
        for p in problems:
            print("WORLD-CONFIG:", p)
        if problems:
            return 1
        zones_cfg = game["world"]["zones"]
        print(f"WORLD-CONFIG: 10 legacy rooms + 31 zones chunk-aligned, no overlap, floor_y="
              f"{game['world']['floor_y']} PASS; forceload zones={zones_cfg['forceload_chunks_total']} "
              f"legacy={zones_cfg['legacy_compat']['legacy_forceload_chunks']} "
              f"combined={zones_cfg['legacy_compat']['combined_forceload_chunks']}/"
              f"{FORCELOAD_LIMIT_PER_DIM}")
    labels = " ".join(f"{name}={ROOM_LABELS[name]}" for name in ROOM_ORDER)
    print(f"labels: {labels}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
