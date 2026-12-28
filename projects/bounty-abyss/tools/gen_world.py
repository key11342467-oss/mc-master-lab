#!/usr/bin/env python3
"""First-act world rooms (V4 M1-1): 10 themed 27x8x27 structure templates.

Target: Minecraft Java 1.20.1 (DataVersion 3465), data pack format 15.
Structure ids: ``abyss:rooms/<name>`` for
    camp / entrance / combat_a / combat_b / elite / rest / event / shop / fork / boss

Every room is a closed 27x8x27 shell: floor y=0, interior air y=1..5, ceiling
y=6, roof y=7.  Walls are complete except for iron-bar gates (so players and
enemies never leave a room), and each room has ceiling + wall lamps.  World
origins (chunk-aligned, 2x2 chunks per room) live in game.json ``world``;
this script only builds, writes and validates the templates.

Usage:
    python projects/bounty-abyss/tools/gen_world.py
    python projects/bounty-abyss/tools/gen_world.py --check
    python projects/bounty-abyss/tools/gen_world.py --out <pack>/data/abyss/structures/rooms
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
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
DEFAULT_CEILING_LAMPS = [(6, 6), (20, 6), (6, 20), (20, 20),
                         (13, 6), (13, 20), (6, 13), (20, 13)]
DEFAULT_PILLARS = [(6, 6), (20, 6), (6, 20), (20, 20)]

WALL_BASE = "deepslate_bricks"
WALL_MAIN = "stone_bricks"
TRIM = "chiseled_deepslate"
CEILING = "deepslate_tiles"
PILLAR = "polished_blackstone"
PILLAR_BASE = "chiseled_polished_blackstone"

# --------------------------------------------------------------------------- helpers


def _fill(room: Structure, x0: int, y0: int, z0: int, x1: int, y1: int, z1: int,
          block: str, props: dict[str, str] | None = None) -> None:
    for y in range(y0, y1 + 1):
        for z in range(z0, z1 + 1):
            for x in range(x0, x1 + 1):
                room.set_block(x, y, z, block, props)


def _cross_floor(grid: str = "chiseled_deepslate", border: str = "deepslate_tiles"):
    """Perimeter border + a cross along x=13 / z=13 over a 2x2-block grid."""
    def fn(x: int, z: int) -> str:
        if x in (0, 26) or z in (0, 26):
            return border
        if x == 13 or z == 13:
            return grid
        return None  # type: ignore[return-value]
    return fn


def _checker(a: str, b: str, grid: str = "chiseled_deepslate",
             border: str = "deepslate_tiles"):
    def fn(x: int, z: int) -> str:
        if x in (0, 26) or z in (0, 26):
            return border
        if x == 13 or z == 13:
            return grid
        return a if ((x // 2 + z // 2) % 2 == 0) else b
    return fn


def _gate(room: Structure, side: str, lamp_block: str = "sea_lantern") -> None:
    """3x3 iron-bar gate with a chiseled frame, centred in the wall."""
    sx, _, sz = ROOM_SIZE
    if side in ("n", "s"):
        z = 0 if side == "n" else sz - 1
        for x in range(11, 16):
            for y in range(1, 5):
                if 12 <= x <= 14 and y <= 3:
                    room.set_block(x, y, z, "iron_bars")
                elif x in (11, 15):
                    room.set_block(x, y, z, "chiseled_deepslate")
        room.set_block(13, 4, z, lamp_block)
        for x in (11, 12, 14, 15):
            room.set_block(x, 4, z, "chiseled_deepslate")
    else:
        x = 0 if side == "w" else sx - 1
        for z in range(11, 16):
            for y in range(1, 5):
                if 12 <= z <= 14 and y <= 3:
                    room.set_block(x, y, z, "iron_bars")
                elif z in (11, 15):
                    room.set_block(x, y, z, "chiseled_deepslate")
        room.set_block(x, 4, 13, lamp_block)
        for z in (11, 12, 14, 15):
            room.set_block(x, 4, z, "chiseled_deepslate")


def _shell(room: Structure, floor_fn, gates: tuple[str, ...],
           pillars: list[tuple[int, int]] | None = None,
           lamp_block: str = "shroomlight",
           lamp_props: dict[str, str] | None = None,
           ceiling_lamps: list[tuple[int, int]] | None = None,
           wall_base: str = WALL_BASE, wall_main: str = WALL_MAIN,
           trim: str = TRIM, ceiling: str = CEILING,
           pillar_block: str = PILLAR, pillar_base: str = PILLAR_BASE) -> Structure:
    sx, _, sz = ROOM_SIZE
    pillars = DEFAULT_PILLARS if pillars is None else pillars
    ceiling_lamps = DEFAULT_CEILING_LAMPS if ceiling_lamps is None else ceiling_lamps
    for x in range(sx):
        for z in range(sz):
            room.set_block(x, 0, z, floor_fn(x, z))
            room.set_block(x, 6, z, ceiling)
            room.set_block(x, 7, z, ceiling)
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
            continue
        pos = {"n": (13, 4, 0), "s": (13, 4, sz - 1),
               "w": (0, 4, 13), "e": (sx - 1, 4, 13)}[side]
        room.set_block(*pos, lamp_block, lamp_props)
    for side in gates:
        _gate(room, side, lamp_block if lamp_props is None else "sea_lantern")
    for px, pz in pillars:
        for y in range(1, 6):
            room.set_block(px, y, pz, pillar_base if y == 1 else pillar_block)
    for lx, lz in ceiling_lamps:
        room.set_block(lx, 6, lz, lamp_block, lamp_props)
    return room


def _hanging_lantern(room: Structure, x: int, z: int) -> None:
    room.set_block(x, 5, z, "lantern", {"hanging": "true", "waterlogged": "false"})


# --------------------------------------------------------------------------- rooms


def build_camp() -> Structure:
    """营地: grass court, paving around the centre, stele pedestal, campfire."""
    room = Structure(ROOM_SIZE)

    def floor(x: int, z: int) -> str:
        if x in (0, 26) or z in (0, 26):
            return "deepslate_tiles"
        if 10 <= x <= 16 and 10 <= z <= 16:
            return "stone_bricks"
        if 12 <= x <= 14 and z >= 22:
            return "stone_bricks"
        if (x + z) % 9 == 0:
            return "mossy_stone_bricks"
        return "grass_block"

    _shell(room, floor, GATES["camp"], pillars=[(3, 3), (23, 3), (3, 23), (23, 23)],
           pillar_block="stripped_spruce_log", pillar_base="spruce_log",
           ceiling_lamps=[(7, 7), (19, 7), (7, 19), (19, 19)])
    # stele pedestal (center-north, out of the walkway)
    room.set_block(13, 1, 8, "chiseled_deepslate")
    room.set_block(13, 2, 8, "lodestone")
    _hanging_lantern(room, 11, 9)
    _hanging_lantern(room, 15, 9)
    # campfire and seating (south-west)
    room.set_block(9, 1, 17, "campfire", {"lit": "true", "signal_fire": "true"})
    room.set_block(9, 1, 16, "hay_block")
    room.set_block(9, 1, 18, "hay_block")
    room.set_block(8, 1, 17, "spruce_log")
    # supply corner
    room.set_block(18, 1, 8, "barrel")
    room.set_block(19, 1, 8, "barrel")
    room.set_block(20, 1, 8, "composter")
    return room


def build_entrance() -> Structure:
    """入口: polished-deepslate hall with gold inlays and two gates."""
    room = Structure(ROOM_SIZE)
    _shell(room, _checker("stone_bricks", "polished_deepslate",
                          grid="gold_block"), GATES["entrance"],
           lamp_block="sea_lantern")
    for x, z in ((11, 11), (15, 11), (11, 15), (15, 15)):
        room.set_block(x, 1, z, "lantern")
    for x in (11, 15):
        for z in range(21, 25):
            room.set_block(x, 1, z, "red_carpet")
    for x, z in ((5, 5), (21, 5), (5, 21), (21, 21)):
        room.set_block(x, 1, z, "barrel")
    return room


def build_combat_a() -> Structure:
    room = Structure(ROOM_SIZE)
    _shell(room, _checker("stone_bricks", "cracked_stone_bricks",
                          grid="polished_deepslate"), GATES["combat_a"],
           lamp_block="shroomlight")
    _hanging_lantern(room, 13, 13)
    for x, z in ((8, 13), (18, 13), (13, 8), (13, 18)):
        room.set_block(x, 0, z, "shroomlight")
    return room


def build_combat_b() -> Structure:
    room = Structure(ROOM_SIZE)
    _shell(room, _checker("polished_blackstone", "blackstone",
                          grid="deepslate_tiles"), GATES["combat_b"],
           pillars=[(8, 8), (18, 8), (8, 18), (18, 18)],
           lamp_block="sea_lantern")
    _hanging_lantern(room, 13, 13)
    return room


def build_elite() -> Structure:
    """精英: gilded pit, cage corners, red lamps."""
    room = Structure(ROOM_SIZE)
    _shell(room, _checker("gilded_blackstone", "polished_blackstone",
                          grid="deepslate_tiles"), GATES["elite"],
           pillars=[(5, 5), (21, 5), (5, 21), (21, 21)],
           lamp_block="redstone_lamp", lamp_props={"lit": "true"},
           ceiling_lamps=[(7, 7), (19, 7), (7, 19), (19, 19), (13, 13)])
    _hanging_lantern(room, 13, 13)
    for x, z in ((2, 2), (24, 2), (2, 24), (24, 24)):
        room.set_block(x, 1, z, "iron_bars")
        room.set_block(x, 2, z, "iron_bars")
    room.set_block(13, 0, 13, "gold_block")
    return room


def build_rest() -> Structure:
    """休整: wooden floor, warm campfire and benches."""
    room = Structure(ROOM_SIZE)

    def floor(x: int, z: int) -> str:
        if x in (0, 26) or z in (0, 26):
            return "deepslate_bricks"
        if 11 <= x <= 15 and 11 <= z <= 15:
            return "stone_bricks"
        if x == 13 or z == 13:
            return "stripped_oak_log"
        return "dark_oak_planks" if (x + z) % 2 == 0 else "spruce_planks"

    _shell(room, floor, GATES["rest"], pillars=[(4, 4), (22, 4), (4, 22), (22, 22)],
           pillar_block="stripped_spruce_log", pillar_base="spruce_log",
           ceiling_lamps=[(7, 7), (19, 7), (7, 19), (19, 19)])
    room.set_block(13, 1, 8, "campfire", {"lit": "true", "signal_fire": "true"})
    for x in (11, 15):
        room.set_block(x, 1, 8, "hay_block")
    for x, z in ((8, 19), (18, 19)):
        room.set_block(x, 1, z, "barrel")
    for x, z in ((9, 9), (17, 9), (9, 17), (17, 17)):
        room.set_block(x, 1, z, "lantern")
    return room


def build_event() -> Structure:
    """事件: three stelae with sea-lantern tops, cool floor."""
    room = Structure(ROOM_SIZE)
    _shell(room, _checker("polished_deepslate", "deepslate_bricks",
                          grid="deepslate_tiles"), GATES["event"],
           lamp_block="sea_lantern")
    for x in (9, 13, 17):
        for y in range(1, 4):
            room.set_block(x, y, 5, "chiseled_deepslate")
        room.set_block(x, 4, 5, "sea_lantern")
    room.set_block(13, 1, 10, "soul_lantern")
    for x, z in ((8, 9), (18, 9)):
        room.set_block(x, 1, z, "candle", {"candles": "4", "lit": "true",
                                           "waterlogged": "false"})
    return room


def build_shop() -> Structure:
    """商店: plank floor, two stalls with striped wool awnings."""
    room = Structure(ROOM_SIZE)

    def floor(x: int, z: int) -> str:
        if x in (0, 26) or z in (0, 26):
            return "stone_bricks"
        if x == 13 or z == 13:
            return "stripped_oak_log"
        return "spruce_planks" if ((x // 2 + z // 2) % 2 == 0) else "oak_planks"

    _shell(room, floor, GATES["shop"], pillars=[(4, 4), (22, 4), (4, 22), (22, 22)],
           pillar_block="stripped_oak_log", pillar_base="spruce_log",
           ceiling_lamps=[(7, 7), (19, 7), (7, 19), (19, 19)])
    for x0, x1 in ((7, 10), (16, 19)):
        for x in range(x0, x1 + 1):
            room.set_block(x, 1, 8, "oak_planks")
            room.set_block(x, 4, 8, "red_wool" if x % 2 == 0 else "white_wool")
        room.set_block(x0, 1, 9, "barrel")
        room.set_block(x1, 1, 9, "barrel")
    _hanging_lantern(room, 8, 10)
    _hanging_lantern(room, 18, 10)
    room.set_block(13, 1, 9, "bell")
    return room


def build_fork() -> Structure:
    """岔路大厅: four gates, gold compass rose, central hanging lamp."""
    room = Structure(ROOM_SIZE)
    _shell(room, _checker("polished_deepslate", "stone_bricks",
                          grid="chiseled_deepslate"), GATES["fork"],
           lamp_block="sea_lantern")
    for x, z in ((13, 10), (13, 16), (10, 13), (16, 13)):
        room.set_block(x, 0, z, "gold_block")
    _hanging_lantern(room, 13, 13)
    for x, z in ((6, 6), (20, 6), (6, 20), (20, 20)):
        room.set_block(x, 1, z, "lantern")
    return room


def build_boss() -> Structure:
    """Boss: blackstone hall, ember floor strips, throne dais on the north wall."""
    room = Structure(ROOM_SIZE)
    _shell(room, _checker("blackstone", "polished_blackstone",
                          grid="deepslate_tiles"), GATES["boss"],
           pillars=[(3, 3), (23, 3), (3, 23), (23, 23)],
           lamp_block="shroomlight")
    # ember strips
    for z in (8, 18):
        for x in list(range(4, 9)) + list(range(19, 24)):
            room.set_block(x, 0, z, "shroomlight")
    # throne dais
    for x in range(10, 17):
        for z in range(2, 5):
            room.set_block(x, 1, z, "polished_blackstone")
    for x in (12, 13, 14):
        room.set_block(x, 2, 2, "chiseled_deepslate")
    room.set_block(13, 3, 2, "gold_block")
    room.set_block(13, 4, 2, "gold_block")
    for x, y, z in ((11, 2, 2), (15, 2, 2)):
        room.set_block(x, y, z, "lantern")
    _hanging_lantern(room, 13, 13)
    return room


_BUILDERS = {
    "camp": build_camp, "entrance": build_entrance,
    "combat_a": build_combat_a, "combat_b": build_combat_b,
    "elite": build_elite, "rest": build_rest, "event": build_event,
    "shop": build_shop, "fork": build_fork, "boss": build_boss,
}


def build_room(name: str) -> Structure:
    room = _BUILDERS[name]()
    # Invisible light blocks at y=5 (3x3 grid) keep every interior corner lit so
    # hostile mobs never spawn outside the ab_enemy wave system (1.18+: monsters
    # require block light 0).  They have no collision box and cannot be targeted.
    for lx in (4, 13, 22):
        for lz in (4, 13, 22):
            room.set_block(lx, 5, lz, "light")
    return room


def build_all_rooms() -> dict[str, Structure]:
    return {name: build_room(name) for name in ROOM_ORDER}


# --------------------------------------------------------------------------- validation


def _block(room: Structure, x: int, y: int, z: int) -> str:
    state = room._blocks.get((x, y, z))
    if state is None:
        return "<unset>"
    return room._palette[state][0]


def verify_room(name: str, room: Structure) -> list[str]:
    sx, sy, sz = ROOM_SIZE
    problems: list[str] = []
    if room.size != ROOM_SIZE:
        problems.append(f"size {room.size}")
        return problems
    if len(room._blocks) != sx * sy * sz:
        problems.append(f"cell count {len(room._blocks)} != {sx * sy * sz}")
    # floor, ceiling, roof: filled
    for z in range(sz):
        for x in range(sx):
            for y in (0, 6, 7):
                b = _block(room, x, y, z)
                if b in ("minecraft:air", "<unset>"):
                    problems.append(f"open shell cell at {(x, y, z)}: {b}")
    # walls: filled except gate openings, which must be iron bars
    gate_cells = set()
    for side in GATES[name]:
        if side in ("n", "s"):
            z = 0 if side == "n" else sz - 1
            for x in range(12, 15):
                for y in range(1, 4):
                    gate_cells.add((x, y, z))
        else:
            x = 0 if side == "w" else sx - 1
            for z in range(12, 15):
                for y in range(1, 4):
                    gate_cells.add((x, y, z))
    for y in range(1, 6):
        for x in range(sx):
            for z in (0, sz - 1):
                edge = (x in (0, sx - 1))
                cell = (x, y, z)
                b = _block(room, x, y, z)
                if cell in gate_cells:
                    if b != "minecraft:iron_bars":
                        problems.append(f"gate cell {cell} is {b}, not iron_bars")
                elif b in ("minecraft:air", "<unset>"):
                    problems.append(f"hole in wall at {cell}")
                if edge:
                    continue
        for z in range(sz):
            for x in (0, sx - 1):
                cell = (x, y, z)
                b = _block(room, x, y, z)
                if cell in gate_cells:
                    if b != "minecraft:iron_bars":
                        problems.append(f"gate cell {cell} is {b}, not iron_bars")
                elif b in ("minecraft:air", "<unset>"):
                    problems.append(f"hole in wall at {cell}")
    # interior must be air at the centre; spawn points only matter in rooms
    # that actually spawn enemies (the decorative rooms may place props there).
    cells = [(13, 1, 13), (13, 2, 13), BOSS_SPAWN]
    if name in ("combat_a", "combat_b", "elite"):
        cells += [(x, 1, z) for x, _, z in DEFAULT_SPAWNS]
    for cell in cells:
        b = _block(room, *cell)
        if b != "minecraft:air":
            problems.append(f"playable cell {cell} is {b}, expected air")
    # one block inside each gate must be air
    for side in GATES[name]:
        if side == "n":
            cells = [(x, 1, 1) for x in (12, 13, 14)]
        elif side == "s":
            cells = [(x, 1, sz - 2) for x in (12, 13, 14)]
        elif side == "w":
            cells = [(1, 1, z) for z in (12, 13, 14)]
        else:
            cells = [(sx - 2, 1, z) for z in (12, 13, 14)]
        for cell in cells:
            if _block(room, *cell) != "minecraft:air":
                problems.append(f"gate approach {cell} blocked by {_block(room, *cell)}")
    # interior light grid: every corner must stay lit (no stray hostile spawns)
    for lx in (4, 13, 22):
        for lz in (4, 13, 22):
            if _block(room, lx, 5, lz) != "minecraft:light":
                problems.append(f"missing light at {(lx, 5, lz)}")
    return problems


# --------------------------------------------------------------------------- io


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
            raise ValueError(f"room {name} failed self-check: {problems[:6]}")
        data = room.to_gzip()
        # deterministic: rebuilding must give identical bytes
        if build_room(name).to_gzip() != data:
            raise ValueError(f"room {name} is not deterministic")
        target = out_dir / f"{name}.nbt"
        target.write_bytes(data)
        name_read, root, _raw = read_nbt_file(target)
        if name_read != "" or root.type != 10:
            raise ValueError(f"room {name}: bad NBT root")
        written[name] = len(data)
    return written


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


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--check", action="store_true", help="validate existing files only")
    ap.add_argument("--game", type=Path, default=PROJECT_ROOT / "game.json")
    args = ap.parse_args(argv)
    out_dir = args.out or default_out_dir()
    if args.check:
        bad = 0
        for name in ROOM_ORDER:
            path = out_dir / f"{name}.nbt"
            if not path.exists():
                print(f"ROOM {name}: MISSING")
                bad += 1
                continue
            name_read, root, raw = read_nbt_file(path)
            ok = (name_read == "" and root.type == 10 and raw[:2] == b"\x1f\x8b")
            print(f"ROOM {name}: {'OK' if ok else 'BAD'} ({path.stat().st_size} B)")
            bad += 0 if ok else 1
        return 1 if bad else 0
    written = write_rooms(out_dir)
    labels = " ".join(f"{name}={ROOM_LABELS[name]}" for name in ROOM_ORDER)
    print(f"ROOMS {len(written)}/{len(ROOM_ORDER)} written to {out_dir}")
    for name in ROOM_ORDER:
        print(f"  {name:9s} {ROOM_LABELS[name]:6s} {written[name]:6d} B")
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
    print(f"labels: {labels}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
