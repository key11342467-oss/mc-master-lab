#!/usr/bin/env python3
"""把 pack/ 打成可直接放进 <world>/datapacks/ 的发布 zip。

zip 根目录就是数据包根目录（pack.mcmeta 与 data/ 在顶层），
放进 datapacks/bounty-board-1.0.0.zip 即可被 1.20.1 直接加载。
"""
from __future__ import annotations

import argparse
import zipfile
from pathlib import Path


def main() -> int:
    project = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Package the datapack as a release zip")
    parser.add_argument("--pack", type=Path, default=project / "pack")
    parser.add_argument("--out", type=Path, default=project / "dist" / "bounty-board-1.0.0.zip")
    args = parser.parse_args()

    files = sorted(p for p in args.pack.rglob("*") if p.is_file())
    if not (args.pack / "pack.mcmeta").is_file():
        parser.error(f"pack.mcmeta not found under {args.pack}")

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
