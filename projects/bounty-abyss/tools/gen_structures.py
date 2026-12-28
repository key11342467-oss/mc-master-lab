#!/usr/bin/env python3
"""Generate Minecraft Java 1.20.1 structure templates (.nbt) with the stdlib only.

Target: Minecraft Java Edition 1.20.1 (DataVersion 3465), data pack format 15.

A structure template is a gzip-compressed NBT file stored at
``data/<namespace>/structures/<name>.nbt`` and consumed by ``/place template``.

Root compound layout (1.20.1):
    DataVersion : TAG_Int                  = 3465
    size        : TAG_List<TAG_Int>[3]     block counts on x, y, z
    palette     : TAG_List<TAG_Compound>   block states, index = "state"
    blocks      : TAG_List<TAG_Compound>   {pos:[x,y,z], state:<index>, nbt?:{...}}
    entities    : TAG_List<TAG_Compound>   optional; empty here

Coordinates are 0-based offsets inside ``size``.  ``/place template <id> <pos>``
anchors the template's (0,0,0) cell at ``pos``, so the template occupies
``pos .. pos + size - 1`` on each axis.

Air is written explicitly into ``blocks`` so placing the template over an
existing build clears the interior (clean overwrite on repeat placement).

Usage:
    python projects/bounty-abyss/tools/gen_structures.py
    python projects/bounty-abyss/tools/gen_structures.py --sync <world>/datapacks/bounty_abyss
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import struct
import zlib
from pathlib import Path

DATA_VERSION = 3465  # Minecraft Java 1.20.1
NS = "abyss"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT_DIR = PROJECT_ROOT / "pack" / "data" / NS / "structures"

# --------------------------------------------------------------------------- NBT tags
TAG_END = 0
TAG_BYTE = 1
TAG_SHORT = 2
TAG_INT = 3
TAG_LONG = 4
TAG_FLOAT = 5
TAG_DOUBLE = 6
TAG_BYTE_ARRAY = 7
TAG_STRING = 8
TAG_LIST = 9
TAG_COMPOUND = 10
TAG_INT_ARRAY = 11
TAG_LONG_ARRAY = 12

_VALUE_TYPES = frozenset({
    TAG_BYTE, TAG_SHORT, TAG_INT, TAG_LONG, TAG_FLOAT, TAG_DOUBLE,
    TAG_BYTE_ARRAY, TAG_STRING, TAG_LIST, TAG_COMPOUND, TAG_INT_ARRAY, TAG_LONG_ARRAY,
})


class Tag:
    """A typed NBT tag: ``type`` is a TAG_* id, ``value`` is the payload."""

    __slots__ = ("type", "value")

    def __init__(self, tag_type: int, value):
        self.type = tag_type
        self.value = value


def tag_byte(v: int) -> Tag:
    return Tag(TAG_BYTE, v)


def tag_short(v: int) -> Tag:
    return Tag(TAG_SHORT, v)


def tag_int(v: int) -> Tag:
    return Tag(TAG_INT, v)


def tag_long(v: int) -> Tag:
    return Tag(TAG_LONG, v)


def tag_float(v: float) -> Tag:
    return Tag(TAG_FLOAT, v)


def tag_double(v: float) -> Tag:
    return Tag(TAG_DOUBLE, v)


def tag_byte_array(v: bytes) -> Tag:
    return Tag(TAG_BYTE_ARRAY, bytes(v))


def tag_string(v: str) -> Tag:
    return Tag(TAG_STRING, v)


def tag_list(elem_type: int, items: list[Tag]) -> Tag:
    return Tag(TAG_LIST, (elem_type, list(items)))


def tag_compound(fields: dict[str, Tag]) -> Tag:
    return Tag(TAG_COMPOUND, dict(fields))


# --------------------------------------------------------------------------- NBT writer
def _encode_string(value: str) -> bytes:
    raw = value.encode("utf-8")
    if len(raw) > 0xFFFF:
        raise ValueError("NBT string exceeds 65535 bytes")
    return struct.pack(">H", len(raw)) + raw


def _encode_payload(out: bytearray, tag: Tag) -> None:
    t, v = tag.type, tag.value
    if t == TAG_BYTE:
        out += struct.pack(">b", v)
    elif t == TAG_SHORT:
        out += struct.pack(">h", v)
    elif t == TAG_INT:
        out += struct.pack(">i", v)
    elif t == TAG_LONG:
        out += struct.pack(">q", v)
    elif t == TAG_FLOAT:
        out += struct.pack(">f", v)
    elif t == TAG_DOUBLE:
        out += struct.pack(">d", v)
    elif t == TAG_BYTE_ARRAY:
        out += struct.pack(">i", len(v)) + bytes(v)
    elif t == TAG_STRING:
        out += _encode_string(v)
    elif t == TAG_LIST:
        elem_type, items = v
        if not items:
            elem_type = TAG_END  # canonical empty list
        out.append(elem_type)
        out += struct.pack(">i", len(items))
        for item in items:
            if item.type != elem_type:
                raise ValueError(f"list element type {item.type} != declared {elem_type}")
            _encode_payload(out, item)
    elif t == TAG_COMPOUND:
        for name, child in v.items():
            out.append(child.type)
            out += _encode_string(name)
            _encode_payload(out, child)
        out.append(TAG_END)
    elif t == TAG_INT_ARRAY:
        out += struct.pack(">i", len(v))
        for item in v:
            out += struct.pack(">i", item)
    elif t == TAG_LONG_ARRAY:
        out += struct.pack(">i", len(v))
        for item in v:
            out += struct.pack(">q", item)
    else:
        raise ValueError(f"cannot encode tag type {t}")


def encode_nbt(name: str, root: Tag) -> bytes:
    """Encode a root tag (type, name, payload) as uncompressed NBT bytes."""
    out = bytearray()
    out.append(root.type)
    out += _encode_string(name)
    _encode_payload(out, root)
    return bytes(out)


# --------------------------------------------------------------------------- NBT reader
class NBTError(ValueError):
    """Raised when NBT bytes are malformed."""


class NBTReader:
    """Minimal big-endian NBT reader that keeps tag types for self-checks."""

    def __init__(self, data: bytes, pos: int = 0):
        self.data = data
        self.pos = pos

    def remaining(self) -> int:
        return len(self.data) - self.pos

    def read_root(self) -> tuple[str, Tag]:
        root_type = self._u8()
        if root_type != TAG_COMPOUND:
            raise NBTError(f"root tag must be TAG_Compound, got {root_type}")
        name = self._string()
        root = Tag(TAG_COMPOUND, self._payload(TAG_COMPOUND))
        if self.remaining():
            raise NBTError(f"{self.remaining()} trailing bytes after root tag")
        return name, root

    def _take(self, n: int) -> bytes:
        if n < 0 or self.pos + n > len(self.data):
            raise NBTError(f"truncated NBT at offset {self.pos}, need {n} bytes")
        chunk = self.data[self.pos:self.pos + n]
        self.pos += n
        return chunk

    def _u8(self) -> int:
        return self._take(1)[0]

    def _i8(self) -> int:
        return struct.unpack(">b", self._take(1))[0]

    def _i16(self) -> int:
        return struct.unpack(">h", self._take(2))[0]

    def _i32(self) -> int:
        return struct.unpack(">i", self._take(4))[0]

    def _i64(self) -> int:
        return struct.unpack(">q", self._take(8))[0]

    def _f32(self) -> float:
        return struct.unpack(">f", self._take(4))[0]

    def _f64(self) -> float:
        return struct.unpack(">d", self._take(8))[0]

    def _string(self) -> str:
        n = struct.unpack(">H", self._take(2))[0]
        raw = self._take(n)
        try:
            return raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise NBTError(f"invalid UTF-8 string at offset {self.pos - n}") from exc

    def _payload(self, tag_type: int) -> object:
        if tag_type == TAG_BYTE:
            return self._i8()
        if tag_type == TAG_SHORT:
            return self._i16()
        if tag_type == TAG_INT:
            return self._i32()
        if tag_type == TAG_LONG:
            return self._i64()
        if tag_type == TAG_FLOAT:
            return self._f32()
        if tag_type == TAG_DOUBLE:
            return self._f64()
        if tag_type == TAG_BYTE_ARRAY:
            n = self._i32()
            if n < 0:
                raise NBTError("negative byte-array length")
            return self._take(n)
        if tag_type == TAG_STRING:
            return self._string()
        if tag_type == TAG_LIST:
            elem_type = self._u8()
            n = self._i32()
            if n < 0:
                raise NBTError("negative list length")
            if n and elem_type not in _VALUE_TYPES:
                raise NBTError(f"bad list element type {elem_type}")
            return (elem_type, [Tag(elem_type, self._payload(elem_type)) for _ in range(n)])
        if tag_type == TAG_COMPOUND:
            fields: dict[str, Tag] = {}
            while True:
                child_type = self._u8()
                if child_type == TAG_END:
                    return fields
                if child_type not in _VALUE_TYPES:
                    raise NBTError(f"bad tag type {child_type} in compound")
                name = self._string()
                if name in fields:
                    raise NBTError(f"duplicate compound key {name!r}")
                fields[name] = Tag(child_type, self._payload(child_type))
        if tag_type == TAG_INT_ARRAY:
            n = self._i32()
            if n < 0:
                raise NBTError("negative int-array length")
            return [struct.unpack(">i", self._take(4))[0] for _ in range(n)]
        if tag_type == TAG_LONG_ARRAY:
            n = self._i32()
            if n < 0:
                raise NBTError("negative long-array length")
            return [struct.unpack(">q", self._take(8))[0] for _ in range(n)]
        raise NBTError(f"unknown tag type {tag_type}")


def read_nbt(data: bytes) -> tuple[str, Tag]:
    """Parse uncompressed NBT bytes; returns the (root name, root Tag)."""
    return NBTReader(data).read_root()


def read_nbt_file(path: Path) -> tuple[str, Tag, bytes]:
    """Read a gzip-compressed NBT file; returns (root name, root Tag, raw NBT)."""
    raw = path.read_bytes()
    if raw[:2] != b"\x1f\x8b":
        raise NBTError(f"{path}: not a gzip stream")
    try:
        data = gzip.decompress(raw)
    except (OSError, EOFError, zlib.error) as exc:
        raise NBTError(f"{path}: bad gzip stream: {exc}") from exc
    name, root = read_nbt(data)
    return name, root, data


# --------------------------------------------------------------------------- structures
BlockState = tuple[str, dict[str, str]]


class Structure:
    """Mutable 1.20.1 structure template; block coordinates are 0-based offsets."""

    def __init__(self, size: tuple[int, int, int]):
        if len(size) != 3 or any(not isinstance(d, int) or d <= 0 for d in size):
            raise ValueError(f"size must be three positive ints, got {size!r}")
        self.size = tuple(size)
        self._palette: list[BlockState] = []
        self._palette_ids: dict[tuple, int] = {}
        self._blocks: dict[tuple[int, int, int], int] = {}

    def set_block(self, x: int, y: int, z: int, name: str,
                  properties: dict[str, str] | None = None) -> None:
        sx, sy, sz = self.size
        if not (0 <= x < sx and 0 <= y < sy and 0 <= z < sz):
            raise ValueError(f"block {(x, y, z)} outside structure size {self.size}")
        if ":" not in name:
            name = f"minecraft:{name}"
        props = {str(k): str(v) for k, v in (properties or {}).items()}
        key = (name, tuple(sorted(props.items())))
        state = self._palette_ids.get(key)
        if state is None:
            state = len(self._palette)
            self._palette_ids[key] = state
            self._palette.append((name, dict(sorted(props.items()))))
        self._blocks[(x, y, z)] = state

    def block_count(self) -> int:
        return len(self._blocks)

    def build_root(self) -> Tag:
        palette_tags = []
        for name, props in self._palette:
            entry: dict[str, Tag] = {"Name": tag_string(name)}
            if props:
                entry["Properties"] = tag_compound({k: tag_string(v) for k, v in props.items()})
            palette_tags.append(tag_compound(entry))
        block_tags = []
        for x, y, z in sorted(self._blocks):
            block_tags.append(tag_compound({
                "pos": tag_list(TAG_INT, [tag_int(x), tag_int(y), tag_int(z)]),
                "state": tag_int(self._blocks[(x, y, z)]),
            }))
        return tag_compound({
            "DataVersion": tag_int(DATA_VERSION),
            "size": tag_list(TAG_INT, [tag_int(v) for v in self.size]),
            "palette": tag_list(TAG_COMPOUND, palette_tags),
            "blocks": tag_list(TAG_COMPOUND, block_tags),
            "entities": tag_list(TAG_END, []),
        })

    def to_nbt(self) -> bytes:
        return encode_nbt("", self.build_root())

    def to_gzip(self) -> bytes:
        # mtime=0 + fixed level -> byte-identical output across runs.
        return gzip.compress(self.to_nbt(), compresslevel=9, mtime=0)


# --------------------------------------------------------------------------- probe room
PROBE_ROOM_NAME = "probe_room"
PROBE_ROOM_SIZE = (10, 8, 10)
# 2x2 doorway on the north wall (z=0): world x 104..105, y 101..102, z 100.
PROBE_ROOM_DOOR = ((4, 1, 0), (5, 1, 0), (4, 2, 0), (5, 2, 0))
PROBE_ROOM_LANTERN = (4, 6, 4)


def build_probe_room() -> Structure:
    """10x8x10 stone-brick room: floor y=0, walls+ceiling, 2x2 doorway, hanging lantern.

    Every cell of the 10x8x10 box is written explicitly (air included), so the
    template replaces whatever occupied the volume before placement.
    """
    sx, sy, sz = PROBE_ROOM_SIZE
    door = set(PROBE_ROOM_DOOR)
    room = Structure(PROBE_ROOM_SIZE)
    for y in range(sy):
        for z in range(sz):
            for x in range(sx):
                edge = x in (0, sx - 1) or z in (0, sz - 1)
                if y in (0, sy - 1):
                    room.set_block(x, y, z, "stone_bricks")  # floor + ceiling
                elif edge:
                    room.set_block(x, y, z, "air" if (x, y, z) in door else "stone_bricks")
                elif (x, y, z) == PROBE_ROOM_LANTERN:
                    room.set_block(x, y, z, "lantern",
                                   {"hanging": "true", "waterlogged": "false"})
                else:
                    room.set_block(x, y, z, "air")
    return room


class StructureCheckError(ValueError):
    """Raised when a generated structure fails its self-check."""


def _expect(condition: bool, message: str) -> None:
    if not condition:
        raise StructureCheckError(message)


def verify_probe_room(path: Path) -> dict:
    """Re-read a probe_room.nbt and assert the full 1.20.1 structure contract."""
    raw = path.read_bytes()
    name, root, data = read_nbt_file(path)
    _expect(name == "", f"{path}: root compound must be unnamed, got {name!r}")
    _expect(root.type == TAG_COMPOUND, f"{path}: root must be TAG_Compound")
    fields = root.value
    _expect(
        set(fields) == {"DataVersion", "size", "palette", "blocks", "entities"},
        f"{path}: unexpected root keys {sorted(fields)}",
    )

    dv = fields["DataVersion"]
    _expect(dv.type == TAG_INT and dv.value == DATA_VERSION,
            f"{path}: DataVersion must be TAG_Int {DATA_VERSION}, got {dv.type}/{dv.value!r}")

    size_tag = fields["size"]
    _expect(size_tag.type == TAG_LIST and size_tag.value[0] == TAG_INT,
            f"{path}: size must be TAG_List<TAG_Int>")
    size_items = size_tag.value[1]
    _expect(len(size_items) == 3 and all(t.type == TAG_INT for t in size_items),
            f"{path}: size must hold exactly 3 ints")
    size = tuple(t.value for t in size_items)
    _expect(size == PROBE_ROOM_SIZE, f"{path}: size {size} != {PROBE_ROOM_SIZE}")

    palette_tag = fields["palette"]
    _expect(palette_tag.type == TAG_LIST and palette_tag.value[0] == TAG_COMPOUND,
            f"{path}: palette must be TAG_List<TAG_Compound>")
    palette: list[BlockState] = []
    for entry in palette_tag.value[1]:
        e = entry.value
        _expect(entry.type == TAG_COMPOUND, f"{path}: palette entry must be a compound")
        _expect("Name" in e and set(e) <= {"Name", "Properties"},
                f"{path}: bad palette keys {sorted(e)}")
        _expect(e["Name"].type == TAG_STRING, f"{path}: palette Name must be TAG_String")
        props: dict[str, str] = {}
        if "Properties" in e:
            props_tag = e["Properties"]
            _expect(props_tag.type == TAG_COMPOUND, f"{path}: Properties must be a compound")
            for key, value in props_tag.value.items():
                _expect(value.type == TAG_STRING, f"{path}: property {key} must be TAG_String")
                props[key] = value.value
        palette.append((e["Name"].value, props))

    brick: BlockState = ("minecraft:stone_bricks", {})
    air: BlockState = ("minecraft:air", {})
    lantern: BlockState = ("minecraft:lantern", {"hanging": "true", "waterlogged": "false"})
    _expect(palette == [brick, air, lantern],
            f"{path}: palette mismatch: {palette}")

    blocks_tag = fields["blocks"]
    _expect(blocks_tag.type == TAG_LIST and blocks_tag.value[0] == TAG_COMPOUND,
            f"{path}: blocks must be TAG_List<TAG_Compound>")
    grid: dict[tuple[int, int, int], int] = {}
    for entry in blocks_tag.value[1]:
        e = entry.value
        _expect(entry.type == TAG_COMPOUND, f"{path}: block entry must be a compound")
        _expect({"pos", "state"} <= set(e) <= {"pos", "state", "nbt"},
                f"{path}: bad block keys {sorted(e)}")
        pos_tag = e["pos"]
        _expect(pos_tag.type == TAG_LIST and pos_tag.value[0] == TAG_INT,
                f"{path}: pos must be TAG_List<TAG_Int>")
        pos_items = pos_tag.value[1]
        _expect(len(pos_items) == 3 and all(t.type == TAG_INT for t in pos_items),
                f"{path}: pos must hold exactly 3 ints")
        pos = tuple(t.value for t in pos_items)
        state_tag = e["state"]
        _expect(state_tag.type == TAG_INT, f"{path}: state must be TAG_Int")
        _expect(0 <= state_tag.value < len(palette),
                f"{path}: block {pos} has out-of-range state {state_tag.value}")
        _expect(pos not in grid, f"{path}: duplicate block position {pos}")
        grid[pos] = state_tag.value
        if "nbt" in e:
            _expect(e["nbt"].type == TAG_COMPOUND, f"{path}: nbt must be a compound")

    sx, sy, sz = PROBE_ROOM_SIZE
    _expect(len(grid) == sx * sy * sz,
            f"{path}: expected all {sx * sy * sz} cells present, got {len(grid)}")
    _expect(all(0 <= x < sx and 0 <= y < sy and 0 <= z < sz for x, y, z in grid),
            f"{path}: block position outside structure bounds")

    def state_at(x: int, y: int, z: int) -> BlockState:
        return palette[grid[(x, y, z)]]

    # Floor (y=0) and ceiling (y=7): solid stone bricks everywhere.
    for z in range(sz):
        for x in range(sx):
            _expect(state_at(x, 0, z) == brick, f"{path}: floor cell {(x, 0, z)} is not stone_bricks")
            _expect(state_at(x, sy - 1, z) == brick,
                    f"{path}: ceiling cell {(x, sy - 1, z)} is not stone_bricks")

    # Perimeter walls y=1..6: stone bricks except the 2x2 doorway (air).
    door = set(PROBE_ROOM_DOOR)
    for y in range(1, sy - 1):
        for i in range(sx):
            for x, z in ((i, 0), (i, sz - 1), (0, i), (sx - 1, i)):
                want = air if (x, y, z) in door else brick
                _expect(state_at(x, y, z) == want, f"{path}: wall cell {(x, y, z)} mismatch")

    # Interior y=1..6: air everywhere except the hanging lantern.
    for y in range(1, sy - 1):
        for z in range(1, sz - 1):
            for x in range(1, sx - 1):
                want = lantern if (x, y, z) == PROBE_ROOM_LANTERN else air
                _expect(state_at(x, y, z) == want, f"{path}: interior cell {(x, y, z)} mismatch")

    # Explicitly pin the headline cells the live RCON checks target.
    _expect(state_at(5, 0, 5) == brick, f"{path}: floor sample (5,0,5) mismatch")
    _expect(state_at(0, 3, 5) == brick, f"{path}: wall sample (0,3,5) mismatch")
    _expect(state_at(4, 6, 4) == lantern, f"{path}: lantern cell (4,6,4) mismatch")
    _expect(state_at(4, 1, 0) == air, f"{path}: doorway cell (4,1,0) mismatch")
    _expect(state_at(4, 3, 4) == air, f"{path}: interior sample (4,3,4) mismatch")

    entities_tag = fields["entities"]
    _expect(entities_tag.type == TAG_LIST and entities_tag.value[1] == [],
            f"{path}: entities must be an empty list")

    # Determinism + round-trip: decoded bytes and gzip container must be reproducible.
    fresh = build_probe_room()
    _expect(encode_nbt("", root) == fresh.to_nbt(),
            f"{path}: re-encoded NBT differs from freshly built template")
    _expect(fresh.to_gzip() == raw, f"{path}: gzip output is not reproducible")

    return {
        "path": str(path),
        "data_version": DATA_VERSION,
        "size": PROBE_ROOM_SIZE,
        "palette": len(palette),
        "blocks": len(grid),
        "gzip_bytes": len(raw),
        "nbt_bytes": len(data),
        "sha256": hashlib.sha256(raw).hexdigest(),
    }


# --------------------------------------------------------------------------- CLI
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate 1.20.1 structure templates for Bounty Abyss")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_DIR,
                        help=f"output directory (default: {DEFAULT_OUT_DIR})")
    parser.add_argument("--sync", type=Path, default=None, metavar="DATAPACK_ROOT",
                        help="also write into another datapack root, e.g. <world>/datapacks/bounty_abyss")
    args = parser.parse_args(argv)

    if args.sync is not None and not (args.sync / "pack.mcmeta").is_file():
        parser.error(f"--sync expects a datapack root containing pack.mcmeta: {args.sync}")

    blob = build_probe_room().to_gzip()
    targets = [args.out / f"{PROBE_ROOM_NAME}.nbt"]
    if args.sync is not None:
        targets.append(args.sync / "data" / NS / "structures" / f"{PROBE_ROOM_NAME}.nbt")

    for target in targets:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(blob)
        info = verify_probe_room(target)
        print(f"PASS {info['path']}")
        print(f"     DataVersion={info['data_version']} size={list(info['size'])} "
              f"palette={info['palette']} blocks={info['blocks']} "
              f"gzip={info['gzip_bytes']}B nbt={info['nbt_bytes']}B sha256={info['sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
