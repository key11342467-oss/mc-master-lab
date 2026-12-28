#!/usr/bin/env python3
"""Offline invariant tests for the M1-3 Act 1 resource pack (no Minecraft client needed).

Run:  python projects/bounty-abyss/tests/test_resources.py

Independent of tools/build_resources.py for the structural checks (the expected
icon order, codepoints, sounds and zip entry list are hard-coded here; a tiny
stdlib PNG decoder reads the 16x16 RGBA pixels, so Pillow is only needed for the
optional determinism / --check phase).  Covers:
  * zip: root pack.mcmeta, no self-nesting, no nested .zip, CRC, zip == disk tree
  * pack.mcmeta: JSON, pack_format == 15
  * font: independent namespace assets/bounty_abyss/font/icons.json with ONE
    bitmap provider over bounty_abyss:font/icons.png; U+E000..U+E009 in the
    agreed order; atlas 160x16 cells pixel-equal to the 10 single icons;
    assets/minecraft/font/default.json is NOT shipped or overridden
  * icons: 10 files under assets/minecraft/textures/font/bounty_abyss_icons/,
    each 16x16 RGBA, dark corners, >= 8 colors, a bright pixel and a dark pixel
    (i.e. not a flat colour block), 10 distinct images
  * sounds: 1 BGM + 5 SFX, bounty_abyss:<event> names, files exist > 0 B, OggS
    header, byte-identical to the M0-3 audio-probe sources
  * validation.txt: RESULT PASS and every recorded sha256 matches reality
  * determinism: two rebuilds from source are byte-identical and equal to the
    shipped zip + pack tree; `build_resources.py --check` exits 0
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import struct
import subprocess
import sys
import zlib
import zipfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
REPO = PROJECT.parent.parent
PACK = PROJECT / "assets" / "resourcepack"
PROBE_PACK = PROJECT / "assets" / "resourcepack-probe"
AUDIO_PROBE = PROJECT / "assets" / "audio-probe"
ZIP_PATH = PACK / "BountyAbyssResources.zip"
VALIDATION = PACK / "validation.txt"
TOOL = PROJECT / "tools" / "build_resources.py"

# --- Independent oracle (agreed contract; keep in sync with the report) -----
NAMESPACE = "bounty_abyss"
FONT_ID = "bounty_abyss:icons"
FONT_JSON_REL = "assets/bounty_abyss/font/icons.json"
ATLAS_REL = "assets/bounty_abyss/textures/font/icons.png"
ICON_DIR_REL = "assets/minecraft/textures/font/bounty_abyss_icons"
SOUNDS_JSON_REL = "assets/bounty_abyss/sounds.json"
SOUND_DIR_REL = "assets/bounty_abyss/sounds"
PACK_FORMAT = 15

ICONS = [
    ("icon_fury", "狂怒·红"),
    ("icon_shock", "余震·青"),
    ("icon_guard", "壁垒·金"),
    ("icon_hunt", "猎手·绿"),
    ("icon_gold", "金币"),
    ("icon_marks", "印记"),
    ("icon_hp", "生命"),
    ("icon_relic", "遗物"),
    ("icon_event", "奇遇"),
    ("icon_shop", "商店"),
]
ICON_NAMES = [n for n, _ in ICONS]
CODEPOINTS = [0xE000 + i for i in range(10)]
BGM = "bgm_act1"
SFX = ["sfx_card_pick", "sfx_coin", "sfx_relic", "sfx_event", "sfx_hit"]
AUDIO_EVENTS = [BGM] + SFX
ZIP_NAME = "BountyAbyssResources.zip"

_ENTRY_REST = (
    [f"{ICON_DIR_REL}/{n}.png" for n in ICON_NAMES]
    + [ATLAS_REL, FONT_JSON_REL, SOUNDS_JSON_REL]
    + [f"{SOUND_DIR_REL}/{e}.ogg" for e in AUDIO_EVENTS]
)
# Contract: pack.mcmeta first, then every other entry sorted by path (deterministic).
EXPECTED_ZIP_ENTRIES = ["pack.mcmeta"] + sorted(_ENTRY_REST)
assert len(EXPECTED_ZIP_ENTRIES) == 20

FAILS: list[str] = []
SKIPS: list[str] = []


def check(cond: bool, label: str) -> None:
    print(("PASS: " if cond else "FAIL: ") + label)
    if not cond:
        FAILS.append(label)


def skip(label: str) -> None:
    print("SKIP: " + label)
    SKIPS.append(label)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# --- Tiny stdlib PNG decoder: 8-bit RGBA, non-interlaced (what the pack ships) ---

def decode_png_rgba(data: bytes):
    """Return (width, height, rows) where rows[y] is a 4*w bytes RGBA row."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("bad PNG signature")
    pos = 8
    idat = b""
    w = h = None
    seen_ihdr = False
    while pos < len(data):
        if pos + 8 > len(data):
            raise ValueError("truncated PNG chunk header")
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        ctype = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        crc = struct.unpack(">I", data[pos + 8 + length:pos + 12 + length])[0]
        if zlib.crc32(ctype + body) & 0xFFFFFFFF != crc:
            raise ValueError(f"PNG CRC mismatch in chunk {ctype!r}")
        pos += 12 + length
        if ctype == b"IHDR":
            w, h, bit_depth, color_type, compression, filter_method, interlace = struct.unpack(
                ">IIBBBBB", body
            )
            seen_ihdr = True
            if bit_depth != 8 or color_type != 6 or compression != 0 or filter_method != 0 or interlace != 0:
                raise ValueError(
                    f"expected 8-bit RGBA non-interlaced PNG, got bit={bit_depth} "
                    f"color={color_type} interlace={interlace}"
                )
        elif ctype == b"IDAT":
            idat += body
        elif ctype == b"IEND":
            break
    if not seen_ihdr or w is None or h is None:
        raise ValueError("missing IHDR")
    raw = zlib.decompress(idat)
    stride = w * 4
    if len(raw) != h * (stride + 1):
        raise ValueError(f"IDAT size {len(raw)} != {h * (stride + 1)}")
    rows = []
    prev = bytearray(stride)
    p = 0
    for _y in range(h):
        ft = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if ft == 1:      # Sub
            for i in range(4, stride):
                line[i] = (line[i] + line[i - 4]) & 0xFF
        elif ft == 2:    # Up
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif ft == 3:    # Average
            for i in range(stride):
                a = line[i - 4] if i >= 4 else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif ft == 4:    # Paeth
            for i in range(stride):
                a = line[i - 4] if i >= 4 else 0
                b = prev[i]
                c = prev[i - 4] if i >= 4 else 0
                pa = abs(b - c)
                pb = abs(a - c)
                pc = abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 0xFF
        elif ft != 0:
            raise ValueError(f"unsupported PNG filter type {ft}")
        rows.append(bytes(line))
        prev = line
    return w, h, rows


def pixel(rows, x: int, y: int):
    i = x * 4
    r, g, b, a = rows[y][i:i + 4]
    return r, g, b, a


def lum(r: int, g: int, b: int) -> int:
    return (2126 * r + 7152 * g + 722 * b) // 10000


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    # ------------------------------------------------------------------ 1) presence
    check(ZIP_PATH.is_file() and ZIP_PATH.stat().st_size > 0, f"zip exists: {ZIP_PATH.name}")
    check(VALIDATION.is_file(), "validation.txt exists")
    check(PACK.is_dir(), "resourcepack dir exists")

    if not ZIP_PATH.is_file():
        print("RESULT: FAIL (zip missing; run tools/build_resources.py first)")
        return 1
    zip_bytes = ZIP_PATH.read_bytes()

    # ------------------------------------------------------------------ 2) zip structure
    zf = zipfile.ZipFile(ZIP_PATH)
    names = zf.namelist()
    try:
        crc_ok = zf.testzip() is None
    except Exception:
        crc_ok = False
    try:
        zdata = {n: zf.read(n) for n in names}
    except Exception as exc:
        zdata = {}
        print(f"  (zip read error: {exc})")
    check(
        crc_ok and len(zdata) == len(names),
        f"zip CRC: all {len(names)} entries readable and CRC-valid",
    )
    check(
        names == EXPECTED_ZIP_ENTRIES,
        f"zip entries == 20 expected in deterministic order (pack.mcmeta first; got {len(names)})",
    )
    check(
        names[0] == "pack.mcmeta",
        "zip root starts with pack.mcmeta (no wrapping folder)",
    )
    check(
        not any(n.lower().endswith(".zip") for n in names),
        "no nested .zip inside the zip (no self-nesting)",
    )
    check(
        not any(n.startswith("/") or ".." in n.split("/") or "\\" in n for n in names),
        "zip entries are clean relative forward-slash paths",
    )
    check(
        all(n == "pack.mcmeta" or n.startswith("assets/") for n in names),
        "zip entries are pack.mcmeta + assets/... only",
    )
    check(
        "validation.txt" not in names and ZIP_NAME not in names,
        "zip does not contain validation.txt or itself",
    )

    # ------------------------------------------------------------------ 3) zip == disk tree
    disk = {}
    for p in sorted(PACK.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(PACK).as_posix()
        if rel in (ZIP_NAME, "validation.txt"):
            continue
        disk[rel] = p.read_bytes()
    check(
        set(disk) == set(names),
        f"pack tree == zip entries ({len(disk)} files, no stray/missing files)",
    )
    check(
        all(disk.get(n) == zdata.get(n) for n in names),
        "every zip entry byte-equals the file on disk",
    )
    check(
        all((PACK / n).is_file() for n in names),
        "all 20 expected files exist on disk under assets/resourcepack/",
    )

    # ------------------------------------------------------------------ 4) pack.mcmeta
    try:
        mc = json.loads(zdata["pack.mcmeta"].decode("utf-8"))
        check(
            isinstance(mc.get("pack"), dict)
            and mc["pack"].get("pack_format") == PACK_FORMAT
            and isinstance(mc["pack"].get("description"), str)
            and bool(mc["pack"]["description"]),
            f"pack.mcmeta: JSON, pack_format={PACK_FORMAT}, description non-empty",
        )
    except Exception as exc:
        check(False, f"pack.mcmeta parses: {exc}")

    # ------------------------------------------------------------------ 5) font namespace (independent of vanilla default.json)
    check(
        "assets/minecraft/font/default.json" not in names
        and not (PACK / "assets/minecraft/font/default.json").exists(),
        "vanilla assets/minecraft/font/default.json is NOT shipped/overridden",
    )
    check(
        not (PACK / "assets/minecraft/font").exists(),
        "no assets/minecraft/font/ directory in the pack (independent namespace only)",
    )
    check(
        FONT_JSON_REL in zdata and ATLAS_REL in zdata,
        "namespace font json + atlas present: assets/bounty_abyss/font/icons.json -> bounty_abyss:font/icons.png",
    )
    font_ok = False
    if FONT_JSON_REL in zdata:
        try:
            fj = json.loads(zdata[FONT_JSON_REL].decode("utf-8"))
            provs = fj.get("providers")
            prov = provs[0] if isinstance(provs, list) and len(provs) == 1 else {}
            # Minecraft bitmap provider: "chars" is an array of row strings
            # (one row here); each char occupies one 16px cell of the atlas.
            chars = prov.get("chars", [])
            want_row = "".join(chr(cp) for cp in CODEPOINTS)
            font_ok = (
                isinstance(provs, list)
                and len(provs) == 1
                and prov.get("type") == "bitmap"
                and prov.get("file") == f"{NAMESPACE}:font/icons.png"
                and prov.get("ascent") == 8
                and prov.get("height") == 16
                and isinstance(chars, list)
                and chars == [want_row]
                and len(want_row) == 10
            )
            check(
                font_ok,
                "font/icons.json: 1 bitmap provider, file=bounty_abyss:font/icons.png, "
                "ascent=8 height=16, chars=[U+E000..U+E009] one row in order",
            )
        except Exception as exc:
            check(False, f"font/icons.json parses: {exc}")
    if not font_ok:
        check(False, "font mapping contract (bitmap provider + 10 codepoints)")

    # ------------------------------------------------------------------ 6) icons: 16x16 + not flat blocks
    icon_pixels = {}
    icon_hashes = {}
    for name, _label in ICONS:
        rel = f"{ICON_DIR_REL}/{name}.png"
        raw = zdata.get(rel)
        if raw is None:
            check(False, f"{name}: file present in zip")
            continue
        try:
            w, h, rows = decode_png_rgba(raw)
        except Exception as exc:
            check(False, f"{name}: PNG decodes ({exc})")
            continue
        icon_pixels[name] = (w, h, rows)
        icon_hashes[name] = sha256(raw)
        colors = set()
        bright = dark_fg = 0
        for y in range(h):
            for x in range(w):
                r, g, b, a = pixel(rows, x, y)
                colors.add((r, g, b, a))
                if a > 0:
                    L = lum(r, g, b)
                    if L >= 150:
                        bright += 1
                    if L <= 70:
                        dark_fg += 1
        corners = [pixel(rows, x, y) for x, y in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1))]
        corners_dark = all(a > 0 and lum(r, g, b) <= 60 for r, g, b, a in corners)
        ok = (
            (w, h) == (16, 16)
            and len(colors) >= 8
            and bright >= 12
            and dark_fg >= 10
            and corners_dark
        )
        check(
            ok,
            f"{name}: 16x16 RGBA, {len(colors)} colors, bright(L>=150)={bright}px, "
            f"dark(L<=70)={dark_fg}px, dark corners",
        )
    check(
        len(icon_hashes) == 10 and len(set(icon_hashes.values())) == 10,
        "10 icons are 10 distinct images (no duplicated PNG bytes)",
    )
    check(
        set(n for n in names if n.startswith(ICON_DIR_REL + "/"))
        == {f"{ICON_DIR_REL}/{n}.png" for n in ICON_NAMES},
        "icon dir contains exactly the 10 agreed icon_*.png names",
    )

    # ------------------------------------------------------------------ 7) atlas cells == icons
    if ATLAS_REL in zdata and len(icon_pixels) == 10:
        try:
            aw, ah, arows = decode_png_rgba(zdata[ATLAS_REL])
            ok = (aw, ah) == (160, 16)
            detail = f"{aw}x{ah}"
            if ok:
                for i, name in enumerate(ICON_NAMES):
                    _w, _h, irows = icon_pixels[name]
                    for y in range(16):
                        if arows[y][i * 64:(i + 1) * 64] != irows[y]:
                            ok = False
                            detail = f"cell {i} ({name}) differs at row {y}"
                            break
                    if not ok:
                        break
            check(ok, f"atlas 160x16 with 10 cells pixel-equal to individual icons ({detail})")
        except Exception as exc:
            check(False, f"atlas decodes: {exc}")

    # ------------------------------------------------------------------ 8) sounds.json + ogg files
    try:
        sj = json.loads(zdata[SOUNDS_JSON_REL].decode("utf-8"))
        s_ok = set(sj) == set(AUDIO_EVENTS)
        detail = []
        for ev in AUDIO_EVENTS:
            meta = sj.get(ev, {})
            snds = meta.get("sounds") if isinstance(meta, dict) else None
            snd = snds[0] if isinstance(snds, list) and len(snds) == 1 else {}
            good = (
                isinstance(snd, dict)
                and snd.get("name") == f"{NAMESPACE}:{ev}"
                and isinstance(snd.get("volume"), (int, float))
            )
            if ev == BGM:
                good = good and meta.get("category") == "music" and snd.get("stream") is False
            else:
                good = good and meta.get("category") == "master"
            if not good:
                s_ok = False
                detail.append(f"{ev}:BAD")
            else:
                detail.append(f"{ev}->{snd['name']}")
        check(
            s_ok,
            "sounds.json: BGM (music, stream=false) + 5 SFX (master), names bounty_abyss:<event> :: "
            + ", ".join(detail),
        )
    except Exception as exc:
        check(False, f"sounds.json parses: {exc}")

    audio_ok = True
    audio_detail = []
    for ev in AUDIO_EVENTS:
        rel = f"{SOUND_DIR_REL}/{ev}.ogg"
        data = zdata.get(rel, b"")
        probe = AUDIO_PROBE / f"{ev}.ogg"
        probe_bytes = probe.read_bytes() if probe.is_file() else b""
        good = (
            len(data) > 0
            and data[:4] == b"OggS"
            and probe.is_file()
            and data == probe_bytes
        )
        audio_ok = audio_ok and good
        audio_detail.append(f"{ev}:{len(data)}B")
    check(
        audio_ok,
        "1 BGM + 5 SFX in zip: >0 B, OggS header, byte-identical to audio-probe sources :: "
        + ", ".join(audio_detail),
    )
    check(
        set(n for n in names if n.startswith(SOUND_DIR_REL + "/"))
        == {f"{SOUND_DIR_REL}/{ev}.ogg" for ev in AUDIO_EVENTS},
        "sounds dir contains exactly bgm_act1.ogg + 5 sfx_*.ogg",
    )

    # ------------------------------------------------------------------ 9) validation.txt consistency
    vtext = VALIDATION.read_text(encoding="utf-8") if VALIDATION.is_file() else ""
    v_ok = True
    v_detail = []
    try:
        m = re.search(r"^ZIP " + re.escape(ZIP_NAME) + r" entries=(\d+) bytes=(\d+) sha256=([0-9a-f]{64})$", vtext, re.M)
        v_ok = v_ok and bool(m) and int(m.group(1)) == len(names) and int(m.group(2)) == len(zip_bytes) and m.group(3) == sha256(zip_bytes)
        if not m:
            v_detail.append("ZIP summary line missing")
        entries = re.findall(r"^ZIP-ENTRY (\S+) bytes=(\d+) sha256=([0-9a-f]{64})$", vtext, re.M)
        v_ok = v_ok and len(entries) == len(names)
        for arc, b, h in entries:
            if arc not in zdata or len(zdata[arc]) != int(b) or sha256(zdata[arc]) != h:
                v_ok = False
                v_detail.append(f"entry mismatch {arc}")
        for name, _label in ICONS:
            rel = f"{ICON_DIR_REL}/{name}.png"
            mm = re.search(r"^ICON " + re.escape(rel) + r" 16x16 bytes=(\d+) sha256=([0-9a-f]{64})$", vtext, re.M)
            if not mm or int(mm.group(1)) != len(zdata.get(rel, b"")) or mm.group(2) != sha256(zdata.get(rel, b"")):
                v_ok = False
                v_detail.append(f"icon mismatch {name}")
        for cp, (name, _label) in zip(CODEPOINTS, ICONS):
            pat = r"^FONT-MAP U\+%04X %s \S+ %s$" % (cp, re.escape(name), re.escape(chr(cp)))
            if not re.search(pat, vtext, re.M):
                v_ok = False
                v_detail.append(f"font-map missing U+{cp:04X} {name}")
        for ev in AUDIO_EVENTS:
            rel = f"{SOUND_DIR_REL}/{ev}.ogg"
            mm = re.search(r"^SOUND " + re.escape(ev) + r" .* file=" + re.escape(rel) + r" bytes=(\d+) sha256=([0-9a-f]{64})$", vtext, re.M)
            if not mm or int(mm.group(1)) != len(zdata.get(rel, b"")) or mm.group(2) != sha256(zdata.get(rel, b"")):
                v_ok = False
                v_detail.append(f"sound mismatch {ev}")
        if "RESULT PASS" not in vtext or re.search(r"^\[FAIL\]", vtext, re.M):
            v_ok = False
            v_detail.append("RESULT PASS / no [FAIL] line")
        sm = re.search(r"^SUMMARY (\d+)/(\d+) PASS$", vtext, re.M)
        if not sm or sm.group(1) != sm.group(2):
            v_ok = False
            v_detail.append("SUMMARY line missing or not all-pass")
    except Exception as exc:
        v_ok = False
        v_detail.append(str(exc))
    check(v_ok, "validation.txt: RESULT PASS, ZIP/ICON/SOUND/FONT-MAP lines match actual bytes and sha256" + ("" if not v_detail else " :: " + "; ".join(v_detail[:4])))

    # ------------------------------------------------------------------ 10) determinism + tool --check (needs Pillow)
    try:
        import PIL  # noqa: F401
        have_pil = True
    except Exception:
        have_pil = False
    if not have_pil:
        skip("Pillow unavailable: determinism rebuild and `--check` CLI skipped")
    else:
        try:
            spec = importlib.util.spec_from_file_location("abyss_build_resources", TOOL)
            mod = importlib.util.module_from_spec(spec)
            assert spec.loader is not None
            spec.loader.exec_module(mod)
            exp1 = mod.expected_files()
            z1 = mod.make_zip_bytes(exp1)
            exp2 = mod.expected_files()
            z2 = mod.make_zip_bytes(exp2)
            check(
                exp1 == exp2 and z1 == z2,
                "determinism: two source rebuilds render identical PNG/JSON bytes and identical zip bytes",
            )
            check(z1 == zip_bytes, "determinism: rebuilt zip byte-equals shipped BountyAbyssResources.zip")
            check(exp1 == disk, "determinism: rebuilt pack tree byte-equals files on disk")
        except Exception as exc:
            check(False, f"determinism rebuild: {exc}")
        try:
            proc = subprocess.run(
                [sys.executable, str(TOOL), "--check"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=180,
            )
            out = (proc.stdout or "") + (proc.stderr or "")
            check(
                proc.returncode == 0 and "RESULT PASS" in out,
                f"build_resources.py --check exits 0 with RESULT PASS (rc={proc.returncode})",
            )
        except Exception as exc:
            check(False, f"build_resources.py --check subprocess: {exc}")

    # ------------------------------------------------------------------ summary
    print(f"RESOURCES: {len(EXPECTED_ZIP_ENTRIES)} zip entries, {len(ICON_NAMES)} icons, {len(AUDIO_EVENTS)} audio events")
    if SKIPS:
        print(f"SKIPPED: {len(SKIPS)}")
    print("RESULT:", "PASS" if not FAILS else f"FAIL ({len(FAILS)})")
    return 0 if not FAILS else 1


if __name__ == "__main__":
    raise SystemExit(main())
