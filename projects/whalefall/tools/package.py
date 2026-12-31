# -*- coding: utf-8 -*-
"""打包《鲸落》0.1.0 交付物：.mrpack（Modrinth 整合包）+ 纯数据包 zip + 校验和。

不联网：只读本地 modpack/modrinth.index.json 与 .tools/mods-stage 的已下载 jar（若存在）做哈希核对。
运行：python -X utf8 projects/whalefall/tools/package.py
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[3]
PROJ = ROOT / "projects" / "whalefall"
PACK = PROJ / "pack"
MODPACK = PROJ / "modpack"
DIST = PROJ / "dist"
STAGE = ROOT / ".tools" / "mods-stage"

INDEX_FILE = "modrinth.index.json"
STAMP = (1980, 1, 1, 0, 0, 0)


def add(zf: zipfile.ZipFile, src: pathlib.Path, arcname: str) -> None:
    zi = zipfile.ZipInfo(arcname, STAMP)
    zi.compress_type = zipfile.ZIP_DEFLATED
    zi.external_attr = 0o644 << 16
    zf.writestr(zi, src.read_bytes())


def main() -> int:
    errors: list[str] = []
    warns: list[str] = []
    DIST.mkdir(parents=True, exist_ok=True)

    index = json.loads((MODPACK / INDEX_FILE).read_text(encoding="utf-8"))
    ver = index["versionId"]
    mrpack = DIST / f"whalefall-{ver}.mrpack"
    dpzip = DIST / f"whalefall-{ver}-datapack.zip"

    # ---- 1) 校验 jar 哈希（本地有 jar 时逐字节核对；无 jar 仅记录） ----
    checked = 0
    missing: list[str] = []
    for f in index["files"]:
        fn = f["path"].split("/")[-1]
        jar = STAGE / fn
        if not jar.exists():
            missing.append(fn)
            continue
        data = jar.read_bytes()
        h1 = hashlib.sha1(data).hexdigest()
        h512 = hashlib.sha512(data).hexdigest()
        if h1 != f["hashes"]["sha1"] or h512 != f["hashes"]["sha512"] or len(data) != f["fileSize"]:
            errors.append(f"hash mismatch: {fn}")
        else:
            checked += 1
    if missing:
        warns.append(f"{len(missing)} jar(s) not staged locally (hash not re-checked): {missing[:3]}...")
    print(f"mods: {len(index['files'])} files, hash-verified local jars: {checked}")

    # ---- 2) 纯数据包 zip（pack.mcmeta 位于 zip 根，可直接拖进 datapacks/） ----
    pack_files = sorted(p for p in PACK.rglob("*") if p.is_file())
    with zipfile.ZipFile(dpzip, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in pack_files:
            add(zf, p, p.relative_to(PACK).as_posix())
    print(f"wrote {dpzip}  ({len(pack_files)} files, {dpzip.stat().st_size} bytes)")

    # ---- 3) .mrpack ----
    readme = MODPACK / "README.md"
    guide = (
        "《鲸落 Whale Fall》0.1.0 导入与启用\n"
        "====================================\n"
        "1) 用 PCL / Prism / Modrinth App 导入 whalefall-0.1.0.mrpack（Minecraft 1.20.1 + Forge 47.3.1）。\n"
        "2) 整合包已带好 27 个模组（由模组仓库下载）与 overrides/datapacks/whalefall 数据包。\n"
        "3) 进游戏后新建一个【创造/生存都可】新世界：数据包在存档目录 datapacks/ 里；\n"
        "   若整合包导入器没把它放进世界，请手动把 overrides/datapacks/whalefall 复制到\n"
        "   .minecraft/saves/<世界名>/datapacks/whalefall，再进游戏执行 /reload。\n"
        "4) 进服后：/trigger wf_tide 落潮（主世界、脚下与头顶是空气/水、同服无进行中的落潮）；\n"
        "   /trigger wf_help 重发规则与《潮汐手记》。\n"
        "5) 注意：落潮用 keepInventory 窗口 + /kill，重生到 900 格外的方向新岸；家当留在原地回潮匣；\n"
        "   恢复罗盘指向回潮匣。已故意排除墓碑类模组以免冲突。\n"
    )
    with zipfile.ZipFile(mrpack, "w", zipfile.ZIP_DEFLATED) as zf:
        add(zf, MODPACK / INDEX_FILE, INDEX_FILE)
        for p in pack_files:
            add(zf, p, "overrides/datapacks/whalefall/" + p.relative_to(PACK).as_posix())
        zi = zipfile.ZipInfo("overrides/鲸落-使用说明.txt", STAMP)
        zi.compress_type = zipfile.ZIP_DEFLATED
        zi.external_attr = 0o644 << 16
        zf.writestr(zi, guide.encode("utf-8"))
        add(zf, readme, "overrides/鲸落-模组清单说明.md")
    print(f"wrote {mrpack}  ({mrpack.stat().st_size} bytes)")

    # ---- 4) 回读校验 + SHA256SUMS ----
    with zipfile.ZipFile(mrpack) as zf:
        names = zf.namelist()
        if INDEX_FILE not in names or "overrides/datapacks/whalefall/pack.mcmeta" not in names:
            errors.append("mrpack missing index or datapack override")
        bad = zf.testzip()
        if bad:
            errors.append(f"corrupt zip entry: {bad}")
    with zipfile.ZipFile(dpzip) as zf:
        if "pack.mcmeta" not in zf.namelist():
            errors.append("datapack zip missing root pack.mcmeta")
        bad = zf.testzip()
        if bad:
            errors.append(f"corrupt zip entry: {bad}")

    sums = []
    for p in (mrpack, dpzip):
        sums.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}")
    sums_path = DIST / "SHA256SUMS.txt"
    sums_path.write_text("\n".join(sums) + "\n", encoding="utf-8")
    print(f"wrote {sums_path}")

    for w in warns:
        print("WARN:", w)
    for e in errors:
        print("ERROR:", e)
    print("RESULT:", "PASS" if not errors else "FAIL")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
