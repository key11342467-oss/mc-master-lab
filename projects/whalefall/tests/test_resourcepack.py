# -*- coding: utf-8 -*-
"""《鲸落》潮痕材质包静态校验（不启客户端）：
pack_format、原创图标尺寸/格式、原版模型 base 保留与 CustomModelData override 映射、
以及资源包 CMD 与数据包 build.py 的 NBT 常量一致。
运行：python -X utf8 projects/whalefall/tests/test_resourcepack.py
"""
from __future__ import annotations

import importlib.util
import json
import pathlib
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
PROJ = ROOT / "projects" / "whalefall"
RP = PROJ / "resourcepack"
_spec = importlib.util.spec_from_file_location("wf_build", PROJ / "tools" / "build.py")
wfbuild = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(wfbuild)

FAILS: list[str] = []
PASSES = 0


def ok(cond: bool, msg: str) -> None:
    global PASSES
    if cond:
        PASSES += 1
        print(f"[PASS] {msg}")
    else:
        FAILS.append(msg)
        print(f"[FAIL] {msg}")


def png_info(path: pathlib.Path) -> tuple[int, int, int, int]:
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        raise ValueError("not a PNG")
    width, height, bit_depth, color_type = struct.unpack(">IIBB", data[16:26])
    return width, height, bit_depth, color_type


# 物品名 -> (CustomModelData, 原版物品 id)
ITEMS = {
    "shard": (wfbuild.SHARD_CMD, "prismarine_crystals"),
    "horn": (wfbuild.HORN_CMD, "goat_horn"),
    "heart": (wfbuild.HEART_CMD, "heart_of_the_sea"),
}


def main() -> int:
    ok(RP.is_dir(), f"resourcepack 目录存在：{RP}")

    meta = json.loads((RP / "pack.mcmeta").read_text(encoding="utf-8"))
    pack = meta.get("pack", {})
    ok(pack.get("pack_format") == 15, "pack.mcmeta pack_format=15（1.20.1）")
    ok(bool(pack.get("description")), "pack.mcmeta 含中文描述")

    # 图标：16x16 RGBA（color_type=6），逐项存在
    tex_problems: list[str] = []
    for name in ITEMS:
        tex = RP / "assets" / "whalefall" / "textures" / "item" / f"{name}.png"
        if not tex.exists():
            tex_problems.append(f"{name}: 缺图标")
            continue
        try:
            w, h, depth, ctype = png_info(tex)
        except Exception as exc:  # noqa: BLE001
            tex_problems.append(f"{name}: {exc}")
            continue
        if (w, h) != (16, 16) or ctype != 6 or depth != 8:
            tex_problems.append(f"{name}: {w}x{h} depth={depth} color_type={ctype}")
    ok(not tex_problems, "3 张原创图标：16x16、8-bit RGBA PNG" + (f"：{tex_problems}" if tex_problems else ""))

    # pack.png / 预览图 / README
    pack_png = RP / "pack.png"
    pack_png_ok = False
    if pack_png.exists():
        try:
            w, h, _, ctype = png_info(pack_png)
            pack_png_ok = (w, h) == (128, 128) and ctype in (2, 6)
        except Exception:  # noqa: BLE001
            pack_png_ok = False
    ok(pack_png_ok, "pack.png 为 128x128 图标")
    preview = PROJ / "assets" / "preview-tide-skins.png"
    preview_ok = False
    if preview.exists():
        try:
            w, h, _, _ = png_info(preview)
            preview_ok = w >= 128 and h >= 64
        except Exception:  # noqa: BLE001
            preview_ok = False
    ok(preview_ok, "projects/whalefall/assets/preview-tide-skins.png 预览图存在")
    ok((RP / "README.md").exists(), "resourcepack/README.md 安装说明存在")

    # 自定义物品模型
    model_problems: list[str] = []
    for name in ITEMS:
        path = RP / "assets" / "whalefall" / "models" / "item" / f"{name}.json"
        if not path.exists():
            model_problems.append(f"{name}: 缺模型")
            continue
        model = json.loads(path.read_text(encoding="utf-8"))
        parent = str(model.get("parent", "")).removeprefix("minecraft:")
        layer0 = str(model.get("textures", {}).get("layer0", "")).removeprefix("minecraft:")
        if parent != "item/generated":
            model_problems.append(f"{name}: parent={parent}")
        if layer0 != f"whalefall:item/{name}":
            model_problems.append(f"{name}: layer0={layer0}")
    ok(not model_problems, "3 个 whalefall:item/* 模型：item/generated + 自绘 layer0" + (f"：{model_problems}" if model_problems else ""))

    # 原版物品模型：保留 base 与原 overrides，把自定义 CMD override 放到最前
    override_problems: list[str] = []
    for name, (cmd, vanilla_name) in ITEMS.items():
        vpath = PROJ / "vanilla" / "models" / "item" / f"{vanilla_name}.json"
        rpath = RP / "assets" / "minecraft" / "models" / "item" / f"{vanilla_name}.json"
        if not vpath.exists() or not rpath.exists():
            override_problems.append(f"{vanilla_name}: 缺原版或覆盖模型")
            continue
        van = json.loads(vpath.read_text(encoding="utf-8"))
        cur = json.loads(rpath.read_text(encoding="utf-8"))
        for key in van:
            if key != "overrides" and cur.get(key) != van[key]:
                override_problems.append(f"{vanilla_name}: base 字段 {key} 被改动")
        overrides = cur.get("overrides", [])
        target = f"whalefall:item/{name}"
        hits = [o for o in overrides if o.get("predicate", {}).get("custom_model_data") == cmd]
        if len(hits) != 1 or hits[0].get("model") != target:
            override_problems.append(f"{vanilla_name}: CMD {cmd} -> {target} 映射缺失或重复")
        custom_idx = [i for i, o in enumerate(overrides) if "custom_model_data" in o.get("predicate", {})]
        if not custom_idx or custom_idx[0] != 0:
            override_problems.append(f"{vanilla_name}: 自定义 override 未置于最前")
        for old in van.get("overrides", []):
            if old not in overrides:
                override_problems.append(f"{vanilla_name}: 原版 override 丢失 {old}")
    ok(not override_problems, "3 个原版物品模型：原 base/overrides 保留，CustomModelData override 置顶且唯一"
       + (f"：{override_problems[:4]}" if override_problems else ""))

    # CMD 与数据包 NBT 一致
    nbt_problems: list[str] = []
    for name, (cmd, _) in ITEMS.items():
        attr = {"shard": "SHARD_ITEM", "horn": "HORN_ITEM", "heart": "HEART_ITEM"}[name]
        snbt = getattr(wfbuild, attr)
        if f"CustomModelData:{cmd}" not in snbt:
            nbt_problems.append(f"{attr} 缺 CustomModelData:{cmd}")
    ok(sorted(c for c, _ in ITEMS.values()) == [101, 102, 103] and not nbt_problems,
       "资源包 CMD 101/102/103 与数据包物品 NBT 常量一致" + (f"：{nbt_problems}" if nbt_problems else ""))

    print(f"\nRESULT: {'PASS' if not FAILS else 'FAIL'}  {PASSES} passed, {len(FAILS)} failed")
    return 0 if not FAILS else 1


if __name__ == "__main__":
    sys.exit(main())
