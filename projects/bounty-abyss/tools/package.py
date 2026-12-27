#!/usr/bin/env python3
"""Package the built Bounty Abyss datapack as a release zip.

The zip root is the datapack root (pack.mcmeta + data/); drop it into
<world>/datapacks/ or upload it to a release.  Output is deterministic.
"""
from __future__ import annotations

import argparse
import json
import zipfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent


def main() -> int:
    game = json.loads((PROJECT / "game.json").read_text(encoding="utf-8"))
    default_out = PROJECT / "dist" / f"bounty-abyss-v{game['version']}.zip"
    parser = argparse.ArgumentParser(description="Package the Bounty Abyss datapack")
    parser.add_argument("--pack", type=Path, default=PROJECT / "pack")
    parser.add_argument("--out", type=Path, default=default_out)
    args = parser.parse_args()

    if not (args.pack / "pack.mcmeta").is_file():
        parser.error(f"pack.mcmeta not found under {args.pack}")
    files = sorted(p for p in args.pack.rglob("*") if p.is_file())
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in files:
            arcname = path.relative_to(args.pack).as_posix()
            info = zipfile.ZipInfo(arcname, date_time=(2026, 12, 27, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, path.read_bytes())
    print(f"packaged {len(files)} files -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
