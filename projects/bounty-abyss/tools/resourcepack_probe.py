#!/usr/bin/env python3
"""Generate and validate the M0-2 resource pack probe (Java 1.20.1).

Output directory: projects/bounty-abyss/assets/resourcepack-probe/
  pack.mcmeta                                   pack_format 15
  assets/minecraft/font/default.json            bitmap provider, U+E000..U+E009
  assets/minecraft/textures/font/probe_icons.png  80x32 atlas (5x2 cells of 16x16)
  assets/minecraft/textures/font/probe_icons/icon_00..09.png  individual 16x16 icons
  assets/minecraft/models/item/paper.json       base item with custom_model_data 1/2 overrides
  assets/minecraft/models/item/probe_token.json
  assets/minecraft/models/item/probe_blade.json
  assets/minecraft/textures/item/probe_token.png
  assets/minecraft/textures/item/probe_blade.png
  resources.zip                                 pack root zip for <world>/resources.zip
  validation.txt                                latest validation log

Usage:
    python projects/bounty-abyss/tools/resourcepack_probe.py
    python projects/bounty-abyss/tools/resourcepack_probe.py --validate-only

Generation needs Pillow (`python -c "import PIL"`); validation uses stdlib only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
import zipfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROBE_DIR = PROJECT_ROOT / "assets" / "resourcepack-probe"
PACK_META = PROBE_DIR / "pack.mcmeta"
ZIP_PATH = PROBE_DIR / "resources.zip"
VALIDATION_TXT = PROBE_DIR / "validation.txt"

PACK_FORMAT = 15
CELL = 16
COLS = 5
ROWS = 2
ICON_COUNT = COLS * ROWS
ICON_FIRST = 0xE000
ATLAS_FILE = "minecraft:font/probe_icons.png"
ATLAS_REL = Path("assets/minecraft/textures/font/probe_icons.png")
ATLAS_PATH = PROBE_DIR / ATLAS_REL
ICON_DIR_REL = Path("assets/minecraft/textures/font/probe_icons")
ICON_DIR = PROBE_DIR / ICON_DIR_REL
FONT_REL = Path("assets/minecraft/font/default.json")
MODEL_DIR_REL = Path("assets/minecraft/models/item")
TEXTURE_DIR_REL = Path("assets/minecraft/textures/item")
ITEM_TEXTURES = ("probe_token", "probe_blade")

INK = (24, 20, 32, 255)
GOLD = (244, 197, 66, 255)
GOLD_DARK = (176, 124, 24, 255)
RED = (224, 62, 62, 255)
ORANGE = (232, 90, 40, 255)
YELLOW = (255, 214, 72, 255)
BLUE = (70, 120, 220, 255)
PURPLE = (148, 86, 214, 255)
CYAN = (86, 214, 220, 255)
STEEL = (214, 226, 240, 255)
BROWN = (134, 88, 48, 255)
BONE = (236, 230, 214, 255)


def write_json(path: Path, data: object, *, ensure_ascii: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=ensure_ascii, indent=2) + "\n"
    path.write_text(text, encoding="utf-8")


def write_static_files() -> None:
    write_json(
        PACK_META,
        {
            "pack": {
                "pack_format": PACK_FORMAT,
                "description": "Bounty Abyss M0-2 Resource Pack Probe (MC Java 1.20.1)",
            }
        },
    )
    chars = []
    for row in range(ROWS):
        chars.append("".join(chr(ICON_FIRST + row * COLS + col) for col in range(COLS)))
    write_json(
        PROBE_DIR / FONT_REL,
        {
            "providers": [
                {
                    "type": "bitmap",
                    "file": ATLAS_FILE,
                    "ascent": 8,
                    "height": CELL,
                    "chars": chars,
                },
                {
                    "type": "legacy_unicode",
                    "sizes": "minecraft:font/glyph_sizes.bin",
                    "template": "minecraft:font/unicode_page_%s.png",
                },
            ]
        },
        ensure_ascii=True,
    )
    write_json(
        PROBE_DIR / MODEL_DIR_REL / "paper.json",
        {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": "minecraft:item/paper"},
            "overrides": [
                {"predicate": {"custom_model_data": 1}, "model": "minecraft:item/probe_token"},
                {"predicate": {"custom_model_data": 2}, "model": "minecraft:item/probe_blade"},
            ],
        },
    )
    write_json(
        PROBE_DIR / MODEL_DIR_REL / "probe_token.json",
        {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": "minecraft:item/probe_token"},
        },
    )
    write_json(
        PROBE_DIR / MODEL_DIR_REL / "probe_blade.json",
        {
            "parent": "minecraft:item/handheld",
            "textures": {"layer0": "minecraft:item/probe_blade"},
        },
    )


def _poly(draw, points, fill, outline=INK, width=1) -> None:
    draw.polygon(points, fill=fill)
    draw.line(list(points) + [points[0]], fill=outline, width=width)


def draw_icon(index: int):
    from PIL import Image, ImageDraw

    img = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    if index == 0:  # coin
        d.ellipse((2, 2, 13, 13), fill=GOLD, outline=INK)
        d.ellipse((4, 4, 11, 11), outline=GOLD_DARK)
        d.arc((5, 5, 10, 10), 50, 310, fill=GOLD_DARK)
    elif index == 1:  # flame
        _poly(d, [(8, 1), (12, 5), (13, 9), (11, 13), (9, 15), (6, 15), (3, 12), (2, 8), (5, 9), (5, 5)], ORANGE)
        d.polygon([(8, 7), (10, 10), (9, 13), (7, 14), (5, 12), (6, 9)], fill=YELLOW)
    elif index == 2:  # shield
        _poly(d, [(3, 2), (12, 2), (13, 6), (8, 14), (3, 6)], BLUE)
        d.line((5, 4, 8, 11, 11, 4), fill=(190, 220, 255, 255))
        d.line((8, 3, 8, 12), fill=(190, 220, 255, 255))
    elif index == 3:  # sword
        _poly(d, [(11, 2), (13, 4), (7, 10), (5, 8)], STEEL)
        d.line((4, 7, 9, 12), fill=GOLD, width=2)
        d.line((2, 14, 5, 11), fill=BROWN, width=2)
        d.line((5, 8, 7, 6), fill=(245, 250, 255, 255))
    elif index == 4:  # heart
        d.ellipse((2, 3, 7, 8), fill=RED, outline=INK)
        d.ellipse((8, 3, 13, 8), fill=RED, outline=INK)
        _poly(d, [(2, 6), (13, 6), (8, 14)], RED)
        d.ellipse((4, 5, 5, 6), fill=(255, 160, 160, 255))
    elif index == 5:  # eye / core
        _poly(d, [(8, 1), (14, 8), (8, 15), (2, 8)], PURPLE)
        d.ellipse((5, 5, 10, 10), fill=CYAN, outline=INK)
        d.ellipse((7, 7, 8, 8), fill=INK)
    elif index == 6:  # scroll
        d.rectangle((3, 2, 12, 13), fill=(222, 196, 148, 255), outline=INK)
        d.line((3, 4, 12, 4), fill=BROWN)
        d.line((3, 11, 12, 11), fill=BROWN)
        for y in (6, 8, 10):
            d.line((5, y, 10, y), fill=BROWN)
    elif index == 7:  # key
        d.ellipse((2, 2, 7, 7), fill=GOLD, outline=INK)
        d.ellipse((3, 3, 5, 5), fill=(0, 0, 0, 0))
        d.line((6, 6, 12, 12), fill=GOLD, width=2)
        d.line((10, 10, 13, 7), fill=GOLD, width=2)
        d.line((12, 12, 14, 10), fill=GOLD, width=2)
    elif index == 8:  # star
        _poly(d, [(8, 1), (10, 6), (15, 8), (10, 10), (8, 15), (6, 10), (1, 8), (6, 6)], YELLOW)
        d.ellipse((7, 7, 8, 8), fill=(255, 245, 190, 255))
    elif index == 9:  # skull
        d.ellipse((3, 2, 12, 11), fill=BONE, outline=INK)
        d.rectangle((4, 10, 11, 14), fill=BONE, outline=INK)
        d.rectangle((5, 5, 6, 7), fill=INK)
        d.rectangle((9, 5, 10, 7), fill=INK)
        d.rectangle((7, 8, 8, 9), fill=INK)
        d.line((6, 11, 6, 13), fill=INK)
        d.line((9, 11, 9, 13), fill=INK)

    return img


def draw_token():
    from PIL import Image, ImageDraw

    img = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    _poly(d, [(8, 1), (13, 6), (8, 15), (3, 6)], CYAN)
    _poly(d, [(8, 4), (10, 6), (8, 11), (6, 6)], (196, 250, 250, 255), outline=(46, 140, 160, 255))
    d.line((8, 5, 8, 9), fill=(255, 255, 255, 220))
    return img


def draw_blade():
    from PIL import Image, ImageDraw

    img = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.line((2, 14, 4, 12), fill=BROWN, width=2)
    d.line((3, 8, 8, 13), fill=GOLD, width=2)
    _poly(d, [(12, 1), (14, 3), (6, 11), (4, 9)], STEEL)
    d.line((11, 3, 6, 8), fill=(245, 250, 255, 255))
    return img


def generate() -> int:
    try:
        import PIL  # noqa: F401
    except ImportError:
        print('ERROR: Pillow is not installed. Check `python -c "import PIL"` or another Python under D:\\Workspace.', file=sys.stderr)
        return 2

    write_static_files()

    ICON_DIR.mkdir(parents=True, exist_ok=True)
    ATLAS_PATH.parent.mkdir(parents=True, exist_ok=True)

    from PIL import Image

    atlas = Image.new("RGBA", (CELL * COLS, CELL * ROWS), (0, 0, 0, 0))
    for index in range(ICON_COUNT):
        icon = draw_icon(index)
        icon.save(ICON_DIR / f"icon_{index:02d}.png")
        col, row = index % COLS, index // COLS
        atlas.paste(icon, (col * CELL, row * CELL))
    atlas.save(ATLAS_PATH)

    tex_dir = PROBE_DIR / TEXTURE_DIR_REL
    tex_dir.mkdir(parents=True, exist_ok=True)
    draw_token().save(tex_dir / "probe_token.png")
    draw_blade().save(tex_dir / "probe_blade.png")

    build_zip()
    return validate(print_result=True)


def build_zip() -> None:
    files = [PACK_META]
    assets = PROBE_DIR / "assets"
    if assets.is_dir():
        files.extend(sorted(p for p in assets.rglob("*") if p.is_file()))
    ZIP_PATH.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in files:
            arcname = path.relative_to(PROBE_DIR).as_posix()
            info = zipfile.ZipInfo(arcname, date_time=(2026, 12, 29, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, path.read_bytes())


def png_size(path: Path) -> tuple[int, int]:
    head = path.read_bytes()[:24]
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        raise ValueError(f"not a PNG file: {path}")
    width, height = struct.unpack(">II", head[16:24])
    return int(width), int(height)


def validate(*, print_result: bool = True) -> int:
    checks: list[tuple[bool, str, str]] = []

    def check(name: str, ok: bool, detail: str) -> None:
        checks.append((bool(ok), name, detail))

    # 1) pack.mcmeta
    try:
        meta = json.loads(PACK_META.read_text(encoding="utf-8"))
        fmt = meta.get("pack", {}).get("pack_format")
        check("pack.mcmeta", fmt == PACK_FORMAT, f"pack_format={fmt}")
    except Exception as exc:  # noqa: BLE001
        check("pack.mcmeta", False, f"{type(exc).__name__}: {exc}")

    # 2) every JSON parses
    json_files = sorted(PROBE_DIR.rglob("*.json")) if PROBE_DIR.is_dir() else []
    bad_json = []
    for path in json_files:
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            bad_json.append(f"{path.name}: {exc}")
    check("JSON parse", bool(json_files) and not bad_json, f"{len(json_files)} files, errors={bad_json}")

    # 3) font bitmap provider
    try:
        font = json.loads((PROBE_DIR / FONT_REL).read_text(encoding="utf-8"))
        providers = font.get("providers", [])
        bitmap = next((p for p in providers if p.get("type") == "bitmap" and p.get("file") == ATLAS_FILE), None)
        ok = False
        detail = "bitmap provider not found"
        if bitmap is not None:
            rows = bitmap.get("chars", [])
            flat = [ord(ch) for row in rows for ch in row]
            expected = list(range(ICON_FIRST, ICON_FIRST + ICON_COUNT))
            shape_ok = (
                len(rows) == ROWS
                and all(len(row) == COLS for row in rows)
                and bitmap.get("height") == CELL
                and isinstance(bitmap.get("ascent"), int)
            )
            ok = shape_ok and flat == expected
            detail = (
                f"file={bitmap.get('file')} height={bitmap.get('height')} ascent={bitmap.get('ascent')} "
                f"grid={len(rows)}x{len(rows[0]) if rows else 0} codepoints=U+{flat[0]:04X}..U+{flat[-1]:04X}"
                if flat
                else f"shape_ok={shape_ok}"
            )
        check("font/default.json bitmap", ok, detail)
    except Exception as exc:  # noqa: BLE001
        check("font/default.json bitmap", False, f"{type(exc).__name__}: {exc}")

    # 4) atlas PNG dimensions
    try:
        dims = png_size(ATLAS_PATH)
        check("atlas PNG", dims == (CELL * COLS, CELL * ROWS), f"{ATLAS_PATH.name} {dims[0]}x{dims[1]}")
    except Exception as exc:  # noqa: BLE001
        check("atlas PNG", False, f"{type(exc).__name__}: {exc}")

    # 5) ten individual icons
    bad_icons = []
    present = 0
    for index in range(ICON_COUNT):
        path = ICON_DIR / f"icon_{index:02d}.png"
        try:
            dims = png_size(path)
            present += 1
            if dims != (CELL, CELL):
                bad_icons.append(f"{path.name}={dims}")
        except Exception as exc:  # noqa: BLE001
            bad_icons.append(f"{path.name}: {exc}")
    check("icon PNGs", present == ICON_COUNT and not bad_icons, f"{present}/{ICON_COUNT} 16x16, errors={bad_icons}")

    # 6) item textures
    bad_tex = []
    for name in ITEM_TEXTURES:
        path = PROBE_DIR / TEXTURE_DIR_REL / f"{name}.png"
        try:
            dims = png_size(path)
            if dims != (CELL, CELL):
                bad_tex.append(f"{name}={dims}")
        except Exception as exc:  # noqa: BLE001
            bad_tex.append(f"{name}: {exc}")
    check("item textures", not bad_tex, f"{len(ITEM_TEXTURES)} files 16x16, errors={bad_tex}")

    # 7) custom_model_data models and their local textures
    try:
        model_dir = PROBE_DIR / MODEL_DIR_REL
        paper = json.loads((model_dir / "paper.json").read_text(encoding="utf-8"))
        overrides = paper.get("overrides", [])
        mapped = {
            o.get("predicate", {}).get("custom_model_data"): o.get("model")
            for o in overrides
        }
        expected_models = {1: "minecraft:item/probe_token", 2: "minecraft:item/probe_blade"}
        refs_ok = True
        missing = []
        for cmd, model in expected_models.items():
            if mapped.get(cmd) != model:
                refs_ok = False
                missing.append(f"cmd{cmd}!={model}")
                continue
            local_model = PROBE_DIR / MODEL_DIR_REL / f"{model.rsplit('/', 1)[-1]}.json"
            if not local_model.is_file():
                refs_ok = False
                missing.append(f"model file missing: {local_model.name}")
                continue
            m = json.loads(local_model.read_text(encoding="utf-8"))
            layer0 = m.get("textures", {}).get("layer0", "")
            if layer0.startswith("minecraft:item/"):
                tex = PROBE_DIR / TEXTURE_DIR_REL / f"{layer0.rsplit('/', 1)[-1]}.png"
                if not tex.is_file():
                    refs_ok = False
                    missing.append(f"texture missing: {tex.name}")
        check("custom_model_data models", refs_ok, f"overrides={sorted(k for k in mapped if k is not None)}, issues={missing}")
    except Exception as exc:  # noqa: BLE001
        check("custom_model_data models", False, f"{type(exc).__name__}: {exc}")

    # 8) resources.zip readability and contents
    try:
        with zipfile.ZipFile(ZIP_PATH, "r") as zf:
            names = zf.namelist()
            corrupt = zf.testzip()
            zip_meta = json.loads(zf.read("pack.mcmeta").decode("utf-8"))
            zip_fmt = zip_meta.get("pack", {}).get("pack_format")
            expected = {
                "pack.mcmeta",
                FONT_REL.as_posix(),
                f"{MODEL_DIR_REL.as_posix()}/paper.json",
                f"{MODEL_DIR_REL.as_posix()}/probe_token.json",
                f"{MODEL_DIR_REL.as_posix()}/probe_blade.json",
                ATLAS_REL.as_posix(),
                f"{TEXTURE_DIR_REL.as_posix()}/probe_token.png",
                f"{TEXTURE_DIR_REL.as_posix()}/probe_blade.png",
            }
            expected.update(f"{ICON_DIR_REL.as_posix()}/icon_{i:02d}.png" for i in range(ICON_COUNT))
            missing = sorted(expected - set(names))
            unsafe = [n for n in names if n.startswith("/") or ".." in Path(n).parts]
            ok = corrupt is None and not missing and not unsafe and zip_fmt == PACK_FORMAT
            detail = (
                f"entries={len(names)} testzip={corrupt} pack_format={zip_fmt} "
                f"missing={missing} unsafe={unsafe}"
            )
            check("resources.zip", ok, detail)
    except Exception as exc:  # noqa: BLE001
        check("resources.zip", False, f"{type(exc).__name__}: {exc}")

    passed = sum(1 for ok, _, _ in checks if ok)
    total = len(checks)
    lines = [f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}" for ok, name, detail in checks]
    zip_note = ""
    if ZIP_PATH.is_file():
        digest = hashlib.sha256(ZIP_PATH.read_bytes()).hexdigest()
        zip_note = f"resources.zip bytes={ZIP_PATH.stat().st_size} sha256={digest}"
    lines.append(f"SUMMARY {passed}/{total} PASS")
    if zip_note:
        lines.append(zip_note)
    lines.append("RESULT " + ("PASS" if passed == total else "FAIL"))

    output = "\n".join(lines)
    try:
        VALIDATION_TXT.write_text(output + "\n", encoding="utf-8")
    except OSError:
        pass
    if print_result:
        print(output)
    return 0 if passed == total else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate and validate the M0-2 resource pack probe")
    parser.add_argument("--validate-only", action="store_true", help="skip generation, validate existing files")
    args = parser.parse_args()
    if args.validate_only:
        return validate(print_result=True)
    return generate()


if __name__ == "__main__":
    raise SystemExit(main())
