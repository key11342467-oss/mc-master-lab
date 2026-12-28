#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""bounty-abyss M1-3 首幕资源包构建 + 校验脚本。

产物（全部落在 projects/bounty-abyss/assets/resourcepack/）：
  pack.mcmeta                                        pack_format 15
  assets/bounty_abyss/font/icons.json               独立字体命名空间 bounty_abyss:icons（仅 1 个 bitmap provider）
  assets/bounty_abyss/textures/font/icons.png       160x16 图集（10 个 16x16 图标横排）
  assets/minecraft/textures/font/bounty_abyss_icons/<name>.png   10 个 16x16 单图
  assets/bounty_abyss/sounds.json                   1 BGM + 5 SFX 事件
  assets/bounty_abyss/sounds/*.ogg                  从 assets/audio-probe/ 复制
  BountyAbyssResources.zip                          zip 根 = pack.mcmeta + assets/...（世界 resources.zip 直接可用）
  validation.txt                                    校验证据（条目、JSON、尺寸、码点、音频、sha256）

用法：
  python projects/bounty-abyss/tools/build_resources.py          # 一键重建 + 校验
  python projects/bounty-abyss/tools/build_resources.py --check  # 只校验，不写文件

设计要点：
  - 不覆盖 assets/minecraft/font/default.json（避免丢掉原版 ASCII / 空格 / legacy_unicode）；
    改由 `{"text":"\\ue000","font":"bounty_abyss:icons"}` 显式引用独立字体。
  - 图标全部由 Python + Pillow 程序化绘制（16x16 调色板像素图 + 渐变暗底 + 顶部亮边 + 右下投影），
    确定性：同一输入重复构建得到相同字节。
  - zip 时间戳固定为 1980-01-01 00:00:00，条目顺序固定（pack.mcmeta 优先，其后按路径排序）。
  - 依赖 Pillow：若当前 `python` 没有 Pillow，脚本会自动发现带 Pillow 的解释器并重定向执行。
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

# ---------------------------------------------------------------------------
# 路径与常量
# ---------------------------------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parents[3]          # D:\Workspace\Mcproj
PROJECT = Path(__file__).resolve().parents[1]             # projects/bounty-abyss
ASSETS = PROJECT / "assets"
PACK = ASSETS / "resourcepack"
PROBE_PACK = ASSETS / "resourcepack-probe"                # 仅作结构/口径参考，不修改
AUDIO_PROBE = ASSETS / "audio-probe"                      # M0-3 音频探针产物（只读来源）

ZIP_NAME = "BountyAbyssResources.zip"
PACK_FORMAT = 15
NAMESPACE = "bounty_abyss"
FONT_ID = "bounty_abyss:icons"
FONT_FILE = "bounty_abyss:font/icons.png"
FONT_JSON_REL = "assets/bounty_abyss/font/icons.json"
ATLAS_REL = "assets/bounty_abyss/textures/font/icons.png"
ICON_DIR_REL = "assets/minecraft/textures/font/bounty_abyss_icons"
SOUNDS_JSON_REL = "assets/bounty_abyss/sounds.json"
SOUND_DIR_REL = "assets/bounty_abyss/sounds"

# 顺序固定：U+E000..U+E009，文件名与字符映射在报告/测试中同样固定。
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
FIRST_CODEPOINT = 0xE000
ICON_CODEPOINTS = [FIRST_CODEPOINT + i for i in range(len(ICONS))]
ICON_BY_NAME = {name: (i, label) for i, (name, label) in enumerate(ICONS)}

# 音频：1 首 BGM + 5 个 SFX，来源固定为 assets/audio-probe/*.ogg。
BGM_NAME = "bgm_act1"
BGM_CATEGORY = "music"
BGM_VOLUME = 0.4
BGM_STREAM = False
SFX_NAMES = ["sfx_card_pick", "sfx_coin", "sfx_relic", "sfx_event", "sfx_hit"]
SFX_CATEGORY = "master"
SFX_VOLUME = 0.8
AUDIO_EVENTS = [BGM_NAME] + SFX_NAMES

PACK_MCMETA = {
    "pack": {
        "pack_format": PACK_FORMAT,
        "description": "Bounty Abyss - Act 1 Resources (M1-3)",
    }
}

# 调色板：暗底亮边像素风。k=描边（不直接绘制，转为右下投影）；其余为图标/背景色。
PALETTE = {
    "K": "#000000",
    "k": "#0b0a12",
    # 红（fury / hp）
    "r": "#b81f2f", "o": "#e63946", "q": "#ff6b6b", "p": "#ff9f9f",
    # 青（shock）
    "c": "#0f7490", "t": "#22c7e0", "h": "#3be8ff", "i": "#9af6ff",
    # 金（guard / coin / relic 底座）
    "g": "#b8860b", "y": "#f2c230", "Y": "#ffe08a", "W": "#fff7cf",
    # 绿（hunt）
    "e": "#168a4a", "n": "#34c46a", "N": "#a8f0c0",
    # 蓝（shop 顶棚 / relic 暗面）
    "b": "#2f6fd0", "u": "#6aa8ff", "v": "#b8d8ff",
    # 紫（marks）
    "4": "#6a2aa0", "5": "#8f4fd0", "6": "#bd8cff", "7": "#e2ccff", "a": "#c4b5fd",
    # 银（hunt 箭杆 / 弓弦 / relic 宝石）
    "L": "#8d86b0", "8": "#555c6c", "9": "#9aa3b8", "A": "#c9d1e0", "F": "#f2f6ff",
    "H": "#ffffff",
    # 木（shop）
    "w": "#8a5a2b", "x": "#5a3518", "z": "#b07a3c",
    # 粉（event）
    "P": "#ff66b3", "Q": "#ffb3d9", "X": "#b81f6e",
}

BG_TOP = (28, 24, 44)       # 渐变暗底：左上
BG_BOT = (12, 11, 20)       # 渐变暗底：右下
BG_GLOW = (70, 60, 110)     # 中心微光
SHADOW_ALPHA = 140

# ---------------------------------------------------------------------------
# 10 个 16x16 图标像素图
#   '.' = 背景；'k' = 描边（渲染为右下 1px 投影）；其余 = PALETTE 颜色
#   每行恰好 16 字符、恰好 16 行；脚本启动时自检。
# ---------------------------------------------------------------------------

ICON_ART = {
    # 狂怒：三舌火焰 + 亮黄火芯（红）
    "icon_fury": [
        "....k......k....",
        "...kpo....opk...",
        "..kpoq.oo.qopk..",
        "..koqo.pp.oqok..",
        "..kpoo.oo.oopk..",
        "..kooqqooqqook..",
        "..kqqoqqqqoqqk..",
        "..kqoqYYYYqoqk..",
        "..koqYYYYYYqok..",
        "..kqYYWWWWYYqk..",
        "...kqYYWWYYqk...",
        "...kqqYYYYqqk...",
        "....kqqqqqqk....",
        ".....kqqqqk.....",
        "......kqqk......",
        ".......kk.......",
    ],
    # 余震：锯齿闪电（青）+ 电火花
    "icon_shock": [
        ".........kk.....",
        "........khhk....",
        ".......kihk.....",
        "......kihk..t...",
        ".....kihk.......",
        "....kihk.....t..",
        "...kihk.........",
        "..kttthhhtttk...",
        ".........ktttk..",
        "..t.....kthtk...",
        ".......ktttk....",
        "......kthtk.....",
        ".....ktttk......",
        "....ktttk.......",
        "...kttk.........",
        "...kk...........",
    ],
    # 壁垒：金边盾牌 + 十字（金）
    "icon_guard": [
        "..kkkkkkkkkkkk..",
        "..kYWWYYYYYYYk..",
        "..kYWWyyyyyyYk..",
        "..kYyWgyyyygYk..",
        "..kYygyYYYygYk..",
        "..kYygYYWYYgYk..",
        "..kYygYYWYYgYk..",
        "..kYygyYYYygYk..",
        "..kYygyYYYygYk..",
        "..kYygyyyygyYk..",
        "...kYygyygyYk...",
        "....kYyyyyYk....",
        ".....kYyyYk.....",
        "......kYYk......",
        ".......kk.......",
        "................",
    ],
    # 猎手：绿弓 + 弓弦 + 银箭杆 + 金箭头
    "icon_hunt": [
        "................",
        ".....kkL........",
        "....knkL........",
        "...knekL........",
        "..knek.L........",
        ".knek..L...yy...",
        ".knek..L...gYy..",
        ".knek..AAAAgYYy.",
        ".knek..9999gYYy.",
        ".knek..L...gYy..",
        "..knek.L...yy...",
        "...knekL........",
        "....knkL........",
        ".....kkL........",
        ".....kkL........",
        "................",
    ],
    # 金币：金色圆币 + 高光 + 中央菱形暗纹
    "icon_gold": [
        "................",
        ".....kkkkkk.....",
        "....kyYYYYyk....",
        "...kyyWWYYYyk...",
        "..kyYWWYYYYYyk..",
        ".kyYWWWWYYYYYyk.",
        ".kyYWWyggyyyYyk.",
        ".kyYWyggggyyYyk.",
        ".kyYWyggggyyYyk.",
        ".kyYyyyggyyyYyk.",
        ".kyYyyyyyyyyYyk.",
        "..kyYyyyyyyYyk..",
        "...kyggyyggyk...",
        "....kygyygyk....",
        ".....kkkkkk.....",
        "................",
    ],
    # 印记：四角星符印（紫）+ 四角小星芒
    "icon_marks": [
        "................",
        ".......55.......",
        "...a...66...a...",
        "..aaa..66..aaa..",
        "...a..5665..a...",
        "......6776......",
        "....56677665....",
        ".56666777766665.",
        ".56666777766665.",
        "....56677665....",
        "......6776......",
        "...a..5665..a...",
        "..aaa..66..aaa..",
        "...a...66...a...",
        ".......55.......",
        "................",
    ],
    # 生命：红心 + 左上高光 + 右下暗部
    "icon_hp": [
        "................",
        "..kkkk....kkkk..",
        ".kqppqkkkkqqqqk.",
        "kqppqqqqqqqqqqqk",
        "kqppqqqqqqqqqoqk",
        "kqqqqqqqqqqqooqk",
        "kqqqqqqqqqqoooqk",
        ".kqqqqqqqqoooqk.",
        "..kqqqqqqoooqk..",
        "...kqqqooooqk...",
        "....kqqoooqk....",
        ".....kqooqk.....",
        "......kqqk......",
        ".......kk.......",
        "................",
        "................",
    ],
    # 遗物：银白切面宝石 + 金座
    "icon_relic": [
        "......kkkk......",
        ".....kFFFuk.....",
        "....kFFvvuuk....",
        "...kFFvvvvuuk...",
        "..kFFvvvvvvuuk..",
        ".kFFvvvvvvvvuuk.",
        ".kFvvvvvvvvvvuk.",
        "..kFvvvvvvuuuk..",
        "...kFvvvvuuuk...",
        "....kFvvvuuk....",
        ".....kFvvuk.....",
        "......kFuk......",
        "....kYyyyyYk....",
        "....kgyyyygk....",
        "....kkkkkkkk....",
        "................",
    ],
    # 奇遇：亮粉问号 + 点
    "icon_event": [
        "................",
        ".....kkkkkk.....",
        "....kPQQQQPk....",
        "...kPQkkkkQPk...",
        "...kPk....kPk...",
        "...kk.....kPk...",
        ".........kPPk...",
        "........kPPk....",
        ".......kPPk.....",
        ".......kPPk.....",
        ".......kPPk.....",
        ".......kkkk.....",
        "................",
        "......kPQQPk....",
        "......kkkkkk....",
        "................",
    ],
    # 商店：蓝白条纹顶棚 + 木摊 + 金色招牌
    "icon_shop": [
        "................",
        "..kkkkkkkkkkkk..",
        ".kFbFbFbFbFbFbk.",
        ".kbFbFbFbFbFbFk.",
        "..kkkkkkkkkkkk..",
        "..kzzzzzzzzzzk..",
        "..kwwwwwwwwwwk..",
        "..kwwkkkkkkwwk..",
        "..kwwkYyyYkwwk..",
        "..kwwkyyyykwwk..",
        "..kwwkkkkkkwwk..",
        "..kwwwwwwwwwwk..",
        "..kwwwwwwwwwwk..",
        "..kxxxxxxxxxxk..",
        "..kkkkkkkkkkkk..",
        "................",
    ],
}


# ---------------------------------------------------------------------------
# Pillow 发现（`python` 无 Pillow 时自动重定向到带 Pillow 的解释器）
# ---------------------------------------------------------------------------

def _pillow_ok() -> bool:
    try:
        import PIL  # noqa: F401
        return True
    except Exception:
        return False


def ensure_pillow() -> None:
    """确保当前解释器可 import PIL；否则寻找带 Pillow 的解释器并重定向执行本脚本。"""
    if _pillow_ok():
        return
    if os.environ.get("BOUNTY_ABYSS_REEXEC") == "1":
        raise SystemExit(
            "[FAIL] 当前解释器没有 Pillow，且重定向后的解释器仍不可用。\n"
            "       请安装: python -m pip install pillow\n"
            "       或改用带 Pillow 的解释器: <python.exe> tools/build_resources.py"
        )
    script = str(Path(__file__).resolve())
    candidates = []
    seen = set()

    def add(exe, prefix=()):
        if not exe:
            return
        exe = str(exe)
        if not (Path(exe).exists() or shutil.which(exe)):
            return
        key = (os.path.normcase(exe), tuple(prefix))
        if key in seen:
            return
        seen.add(key)
        candidates.append((exe, list(prefix)))

    add(shutil.which("python"))
    add(shutil.which("python3"))
    add(shutil.which("py"), ["-3"])
    add(sys.executable)
    patterns = [
        r"C:\Program Files\Python*\python.exe",
        r"C:\Program Files (x86)\Python*\python.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Python\Python*\python.exe"),
        os.path.expandvars(r"%USERPROFILE%\Miniconda3\python.exe"),
        os.path.expandvars(r"%USERPROFILE%\Anaconda3\python.exe"),
    ]
    for pat in patterns:
        for hit in sorted(glob.glob(pat), reverse=True):
            add(hit)

    for exe, prefix in candidates:
        try:
            probe = subprocess.run(
                [exe, *prefix, "-c", "import PIL, sys; sys.stdout.write(PIL.__version__)"],
                capture_output=True, timeout=30, text=True,
            )
        except Exception:
            continue
        if probe.returncode == 0:
            env = dict(os.environ)
            env["BOUNTY_ABYSS_REEXEC"] = "1"
            print(
                "[info] 当前解释器无 Pillow，改用带 Pillow 的解释器: "
                f"{exe} {' '.join(prefix)} (Pillow {probe.stdout.strip()})",
                flush=True,
            )
            rc = subprocess.call([exe, *prefix, script, *sys.argv[1:]], env=env)
            raise SystemExit(rc)

    raise SystemExit(
        "[FAIL] 找不到带 Pillow 的 Python 解释器（已尝试: python / python3 / py -3 / "
        "Program Files\\Python* / %LOCALAPPDATA%\\Programs\\Python\\Python*）。\n"
        "       请安装: python -m pip install pillow"
    )


def pillow_version() -> str:
    try:
        import PIL
        return str(PIL.__version__)
    except Exception:  # pragma: no cover
        return "?"


# ---------------------------------------------------------------------------
# 图标渲染
# ---------------------------------------------------------------------------

def _hex_rgb(value: str):
    value = value.lstrip("#")
    return (int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))


PAL_RGB = {k: _hex_rgb(v) for k, v in PALETTE.items()}


def _mix(a, b, t: float):
    return (
        int(round(a[0] + (b[0] - a[0]) * t)),
        int(round(a[1] + (b[1] - a[1]) * t)),
        int(round(a[2] + (b[2] - a[2]) * t)),
    )


def validate_art() -> None:
    """自检 10 张像素图：16 行 * 16 列，字符 ∈ '.'/'k'/PALETTE；并校验图标表。"""
    if len(ICONS) != 10:
        raise ValueError(f"ICONS 必须为 10 个，实际 {len(ICONS)}")
    names = [n for n, _ in ICONS]
    if len(set(names)) != 10:
        raise ValueError("ICONS 名称重复")
    if set(ICON_ART) != set(names):
        raise ValueError(f"ICON_ART 与 ICONS 不一致: {sorted(set(ICON_ART) ^ set(names))}")
    errors = []
    for name, _label in ICONS:
        rows = ICON_ART[name]
        if len(rows) != 16:
            errors.append(f"{name}: 需要 16 行，实际 {len(rows)} 行")
        for y, row in enumerate(rows):
            if len(row) != 16:
                errors.append(f"{name} 第 {y} 行长度 {len(row)} != 16: {row!r}")
            for x, ch in enumerate(row):
                if ch != "." and ch != "k" and ch not in PAL_RGB:
                    errors.append(f"{name} 第 {y} 行第 {x} 列含未知字符 {ch!r}: {row!r}")
    if errors:
        raise ValueError("像素图自检失败:\n  " + "\n  ".join(errors))


def _bg_pixel(x: int, y: int):
    t = (x + y) / 30.0
    base = _mix(BG_TOP, BG_BOT, t)
    d = ((x - 7.5) ** 2 + (y - 7.5) ** 2) ** 0.5
    lift = max(0.0, 1.0 - d / 9.5) * 0.22
    return _mix(base, BG_GLOW, lift)


def render_icon_image(name: str):
    """渲染单个 16x16 RGBA 图标（Pillow Image）。

    层次：渐变暗底 -> 1px 右下投影（来自 'k'）-> 前景像素；
    前景像素若正上方无前景则加亮（顶部亮边），若正下方无前景则压暗（底部收边）。
    """
    from PIL import Image

    validate_art()
    art = ICON_ART[name]
    cells = {}
    for y, row in enumerate(art):
        for x, ch in enumerate(row):
            if ch != ".":
                cells[(x, y)] = ch

    def is_fg(x: int, y: int) -> bool:
        ch = cells.get((x, y))
        return ch is not None and ch != "k"

    base = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    bp = base.load()
    for y in range(16):
        for x in range(16):
            r, g, b = _bg_pixel(x, y)
            bp[x, y] = (r, g, b, 255)

    shadow = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    sp = shadow.load()
    for (x, y), ch in cells.items():
        if ch == "k" and x + 1 < 16 and y + 1 < 16:
            sp[x + 1, y + 1] = (0, 0, 0, SHADOW_ALPHA)

    fg = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    fp = fg.load()
    for (x, y), ch in cells.items():
        if ch == "k":
            continue
        r, g, b = PAL_RGB[ch]
        if not is_fg(x, y - 1):
            # 顶部（或描边下方）亮边
            r, g, b = _mix((r, g, b), (255, 255, 255), 0.28)
        elif not is_fg(x, y + 1):
            # 底部收边
            r, g, b = _mix((r, g, b), (0, 0, 0), 0.20)
        fp[x, y] = (r, g, b, 255)

    out = Image.alpha_composite(Image.alpha_composite(base, shadow), fg)
    return out.convert("RGBA")


def png_bytes(img) -> bytes:
    """确定性 PNG 编码（同输入 -> 同字节；不含时间戳等易变元数据）。"""
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True, compress_level=9)
    return buf.getvalue()


def render_icon_png(name: str) -> bytes:
    return png_bytes(render_icon_image(name))


def render_atlas_image():
    from PIL import Image

    validate_art()
    atlas = Image.new("RGBA", (16 * len(ICONS), 16), (0, 0, 0, 0))
    for i, (name, _label) in enumerate(ICONS):
        atlas.paste(render_icon_image(name), (i * 16, 0))
    return atlas


def render_atlas_png() -> bytes:
    return png_bytes(render_atlas_image())


# ---------------------------------------------------------------------------
# JSON 产物
# ---------------------------------------------------------------------------

def font_json() -> dict:
    chars = "".join(chr(cp) for cp in ICON_CODEPOINTS)
    return {
        "providers": [
            {
                "type": "bitmap",
                "file": FONT_FILE,
                "ascent": 8,
                "height": 16,
                "chars": [chars],
            }
        ]
    }


def sounds_json() -> dict:
    data = {}
    data[BGM_NAME] = {
        "category": BGM_CATEGORY,
        "sounds": [
            {"name": f"{NAMESPACE}:{BGM_NAME}", "stream": BGM_STREAM, "volume": BGM_VOLUME}
        ],
    }
    for name in SFX_NAMES:
        data[name] = {
            "category": SFX_CATEGORY,
            "sounds": [{"name": f"{NAMESPACE}:{name}", "volume": SFX_VOLUME}],
        }
    return data


def _json_bytes(obj, *, ascii_only: bool = True) -> bytes:
    text = json.dumps(obj, ensure_ascii=ascii_only, indent=2) + "\n"
    return text.encode("utf-8")


PACK_MCMETA_BYTES = _json_bytes(PACK_MCMETA)
FONT_JSON_BYTES = _json_bytes(font_json(), ascii_only=True)
SOUNDS_JSON_BYTES = _json_bytes(sounds_json())


# ---------------------------------------------------------------------------
# 期望产物集合（构建写入 & --check 比对 & zip 确定性重建 共用）
# ---------------------------------------------------------------------------

def expected_files() -> "dict[str, bytes]":
    """按固定顺序返回 pack 内全部文件（不含 zip 与 validation.txt）。"""
    validate_art()
    files = {}
    files["pack.mcmeta"] = PACK_MCMETA_BYTES
    for name, _label in ICONS:
        files[f"{ICON_DIR_REL}/{name}.png"] = render_icon_png(name)
    files[ATLAS_REL] = render_atlas_png()
    files[FONT_JSON_REL] = FONT_JSON_BYTES
    files[SOUNDS_JSON_REL] = SOUNDS_JSON_BYTES
    for event in AUDIO_EVENTS:
        src = AUDIO_PROBE / f"{event}.ogg"
        if not src.exists():
            raise FileNotFoundError(f"缺少音频探针来源: {src}")
        files[f"{SOUND_DIR_REL}/{event}.ogg"] = src.read_bytes()
    return files


# ---------------------------------------------------------------------------
# zip 构建（确定性：固定时间戳/顺序/属性）
# ---------------------------------------------------------------------------

ZIP_DATE_TIME = (1980, 1, 1, 0, 0, 0)


def zip_entry_order(files: "dict[str, bytes]"):
    arcs = sorted(files.keys())
    # pack.mcmeta 放最前，方便人工检查 zip 根；其余按路径升序。
    if "pack.mcmeta" in arcs:
        arcs.remove("pack.mcmeta")
        arcs.insert(0, "pack.mcmeta")
    return arcs


def make_zip_bytes(files: "dict[str, bytes]") -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for arc in zip_entry_order(files):
            zi = zipfile.ZipInfo(arc, date_time=ZIP_DATE_TIME)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.create_system = 3
            zi.external_attr = 0o644 << 16
            zf.writestr(zi, files[arc])
    return buf.getvalue()


# ---------------------------------------------------------------------------
# 校验（返回 [(ok, label, detail), ...]；--check 与 build 后校验共用）
# ---------------------------------------------------------------------------

def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _check(ok: bool, label: str, detail: str):
    return (bool(ok), label, detail)


def collect_pack_disk() -> "dict[str, bytes]":
    """读取 PACK 目录下除 zip / validation.txt 之外的全部文件。"""
    out = {}
    if not PACK.exists():
        return out
    for p in sorted(PACK.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(PACK).as_posix()
        if rel in (ZIP_NAME, "validation.txt"):
            continue
        out[rel] = p.read_bytes()
    return out


def validate_text(expected: "dict[str, bytes]", zip_bytes: bytes) -> str:
    """生成确定性 validation.txt 文本（不依赖时间/机器）。"""
    lines = []
    lines.append("# Bounty Abyss - Act 1 Resources (M1-3) validation")
    lines.append("# pack_format=15; font=bounty_abyss:icons; 10 icons + 1 BGM + 5 SFX")
    lines.append("# generated by: python projects/bounty-abyss/tools/build_resources.py")
    lines.append("")
    lines.append("== PACK ==")
    lines.append(
        "pack.mcmeta pack_format=15 description="
        + PACK_MCMETA["pack"]["description"]
        + f" bytes={len(expected['pack.mcmeta'])} sha256={_sha256(expected['pack.mcmeta'])}"
    )
    lines.append("")
    lines.append("== FONT ==")
    lines.append(
        f"assets/bounty_abyss/font/icons.json provider=bitmap file={FONT_FILE} "
        f"ascent=8 height=16 glyphs={len(ICONS)} sha256={_sha256(expected[FONT_JSON_REL])}"
    )
    for i, (name, label) in enumerate(ICONS):
        lines.append(f"FONT-MAP U+{ICON_CODEPOINTS[i]:04X} {name} {label} {chr(ICON_CODEPOINTS[i])}")
    lines.append(
        f"ATLAS {ATLAS_REL} 160x16 cells={len(ICONS)} "
        f"bytes={len(expected[ATLAS_REL])} sha256={_sha256(expected[ATLAS_REL])}"
    )
    for name, _label in ICONS:
        rel = f"{ICON_DIR_REL}/{name}.png"
        lines.append(
            f"ICON {rel} 16x16 bytes={len(expected[rel])} sha256={_sha256(expected[rel])}"
        )
    lines.append("")
    lines.append("== SOUNDS ==")
    lines.append(
        f"assets/bounty_abyss/sounds.json events={len(AUDIO_EVENTS)} bgm=1 sfx={len(SFX_NAMES)} "
        f"sha256={_sha256(expected[SOUNDS_JSON_REL])}"
    )
    for event in AUDIO_EVENTS:
        rel = f"{SOUND_DIR_REL}/{event}.ogg"
        meta = sounds_json()[event]
        snd = meta["sounds"][0]
        extra = ""
        if event == BGM_NAME:
            extra = f" stream={str(snd.get('stream')).lower()}"
        lines.append(
            f"SOUND {event} category={meta['category']}{extra} volume={snd['volume']} "
            f"name={snd['name']} file={rel} bytes={len(expected[rel])} "
            f"sha256={_sha256(expected[rel])}"
        )
    lines.append("")
    lines.append("== ZIP ==")
    lines.append(
        f"ZIP {ZIP_NAME} entries={len(zip_entry_order(expected))} bytes={len(zip_bytes)} "
        f"sha256={_sha256(zip_bytes)}"
    )
    for arc in zip_entry_order(expected):
        lines.append(f"ZIP-ENTRY {arc} bytes={len(expected[arc])} sha256={_sha256(expected[arc])}")
    lines.append("")
    lines.append("== CHECKS ==")
    checks = run_checks(expected, zip_bytes, disk_files=None, validation_on_disk=None)
    for ok, label, detail in checks:
        lines.append(f"[{'PASS' if ok else 'FAIL'}] {label}: {detail}")
    passed = sum(1 for ok, _l, _d in checks if ok)
    total = len(checks)
    lines.append(f"SUMMARY {passed}/{total} PASS")
    lines.append(f"RESULT {'PASS' if passed == total else 'FAIL'}")
    lines.append("")
    return "\n".join(lines)


def run_checks(
    expected: "dict[str, bytes]",
    zip_bytes: bytes,
    *,
    disk_files=None,
    validation_on_disk=None,
):
    """核心校验。expected 为按当前源码生成的期望产物；zip_bytes 为期望 zip 字节。

    当 disk_files 非 None 时（build 后 / --check），额外比对落盘文件与 zip。
    """
    checks = []
    from PIL import Image

    # ---- 1) pack.mcmeta ----
    try:
        mc = json.loads(expected["pack.mcmeta"].decode("utf-8"))
        ok = (
            isinstance(mc, dict)
            and isinstance(mc.get("pack"), dict)
            and mc["pack"].get("pack_format") == PACK_FORMAT
            and bool(mc["pack"].get("description"))
        )
        checks.append(
            _check(
                ok,
                "pack.mcmeta",
                f"JSON ok, pack_format={mc['pack'].get('pack_format')}, "
                f"description={mc['pack'].get('description')!r}",
            )
        )
    except Exception as exc:
        checks.append(_check(False, "pack.mcmeta", f"JSON 解析失败: {exc}"))

    # ---- 2) 字体命名空间：不覆盖 default.json ----
    bad_font = [n for n in expected if n == "assets/minecraft/font/default.json"]
    checks.append(
        _check(
            not bad_font,
            "font-namespace",
            "不覆盖 assets/minecraft/font/default.json；独立字体 id=bounty_abyss:icons "
            "(聊天引用 {\"text\":\"\\ue000\",\"font\":\"bounty_abyss:icons\"})",
        )
    )

    # ---- 3) font/icons.json ----
    try:
        fj = json.loads(expected[FONT_JSON_REL].decode("utf-8"))
        provs = fj.get("providers")
        ok = isinstance(provs, list) and len(provs) == 1
        p = provs[0] if ok else {}
        cps = []
        rows = []
        if ok and isinstance(p.get("chars"), list):
            rows = p["chars"]
            for row in rows:
                if not isinstance(row, str):
                    ok = False
                    break
                cps.extend(ord(c) for c in row)
        ok = (
            ok
            and p.get("type") == "bitmap"
            and p.get("file") == FONT_FILE
            and p.get("ascent") == 8
            and p.get("height") == 16
            and cps == ICON_CODEPOINTS
            and len(rows) == 1
        )
        checks.append(
            _check(
                ok,
                "font/icons.json",
                f"JSON ok, providers=1 bitmap, file={p.get('file')}, ascent={p.get('ascent')}, "
                f"height={p.get('height')}, rows={len(rows)}, glyphs={len(cps)} "
                f"(U+{cps[0]:04X}..U+{cps[-1]:04X})" if cps else "JSON ok, providers/glyphs 不符",
            )
        )
    except Exception as exc:
        checks.append(_check(False, "font/icons.json", f"JSON 解析失败: {exc}"))

    # ---- 4) 图集 ----
    try:
        atlas = Image.open(io.BytesIO(expected[ATLAS_REL]))
        ok = atlas.size == (160, 16) and atlas.mode == "RGBA"
        if ok:
            for i, (name, _label) in enumerate(ICONS):
                icon = Image.open(io.BytesIO(expected[f"{ICON_DIR_REL}/{name}.png"]))
                cell = atlas.crop((i * 16, 0, i * 16 + 16, 16))
                if icon.size != (16, 16) or icon.mode != "RGBA":
                    ok = False
                    break
                if cell.tobytes() != icon.tobytes():
                    ok = False
                    break
        checks.append(
            _check(
                ok,
                "font-atlas",
                f"{ATLAS_REL}: {atlas.size[0]}x{atlas.size[1]} {atlas.mode}, "
                f"10/10 cells pixel-equal individual icons" if ok else f"尺寸/像素不符: {atlas.size} {atlas.mode}",
            )
        )
    except Exception as exc:
        checks.append(_check(False, "font-atlas", f"读取失败: {exc}"))

    # ---- 5) 10 个图标：尺寸 / 颜色数 / 非纯色方块 ----
    icon_ok = True
    icon_details = []
    for i, (name, _label) in enumerate(ICONS):
        rel = f"{ICON_DIR_REL}/{name}.png"
        try:
            img = Image.open(io.BytesIO(expected[rel]))
            # 用 tobytes() 拆像素：不依赖 getdata()（Pillow 13 起弃用，14 将移除）。
            raw = img.convert("RGBA").tobytes()
            px = [tuple(raw[i:i + 4]) for i in range(0, len(raw), 4)]
            colors = set(px)
            bright = sum(1 for r, g, b, a in px if max(r, g, b) >= 110)
            good = (
                img.size == (16, 16)
                and img.mode == "RGBA"
                and len(colors) >= 8
                and 25 <= bright <= 240
            )
            if not good:
                icon_ok = False
            icon_details.append(
                f"{name}:{img.size[0]}x{img.size[1]}/{len(colors)}c/{bright}px"
            )
        except Exception as exc:
            icon_ok = False
            icon_details.append(f"{name}:ERR({exc})")
    checks.append(
        _check(
            icon_ok,
            "icons",
            f"10/10 PNG 16x16 RGBA, distinct colors>=8, bright px 25..240 :: " + ", ".join(icon_details),
        )
    )

    # ---- 6) sounds.json ----
    try:
        sj = json.loads(expected[SOUNDS_JSON_REL].decode("utf-8"))
        ok = isinstance(sj, dict) and list(sj.keys()) == AUDIO_EVENTS
        details = []
        if ok:
            for event in AUDIO_EVENTS:
                meta = sj[event]
                snds = meta.get("sounds") if isinstance(meta, dict) else None
                if not (isinstance(snds, list) and len(snds) == 1):
                    ok = False
                    details.append(f"{event}:bad-sounds")
                    continue
                snd = snds[0]
                want_name = f"{NAMESPACE}:{event}"
                if snd.get("name") != want_name:
                    ok = False
                target = f"{SOUND_DIR_REL}/{event}.ogg"
                if target not in expected:
                    ok = False
                if event == BGM_NAME:
                    if (
                        meta.get("category") != BGM_CATEGORY
                        or snd.get("stream") is not BGM_STREAM
                        or snd.get("volume") != BGM_VOLUME
                    ):
                        ok = False
                else:
                    if (
                        meta.get("category") != SFX_CATEGORY
                        or snd.get("volume") != SFX_VOLUME
                    ):
                        ok = False
                details.append(f"{event}->{snd.get('name')}")
        checks.append(
            _check(
                ok,
                "sounds.json",
                f"JSON ok, 1 BGM (music, stream={BGM_STREAM}, volume={BGM_VOLUME}) + "
                f"{len(SFX_NAMES)} SFX (master, volume={SFX_VOLUME}) :: " + ", ".join(details),
            )
        )
    except Exception as exc:
        checks.append(_check(False, "sounds.json", f"JSON 解析失败: {exc}"))

    # ---- 7) 音频文件：存在、>0、OggS、与 audio-probe 源一致 ----
    audio_ok = True
    audio_details = []
    for event in AUDIO_EVENTS:
        rel = f"{SOUND_DIR_REL}/{event}.ogg"
        data = expected.get(rel, b"")
        src = AUDIO_PROBE / f"{event}.ogg"
        src_bytes = src.read_bytes() if src.exists() else b""
        good = (
            len(data) > 0
            and data[:4] == b"OggS"
            and src.exists()
            and data == src_bytes
        )
        if not good:
            audio_ok = False
        audio_details.append(
            f"{rel}:{len(data)}B/{'OggS' if data[:4] == b'OggS' else 'BAD'}/"
            f"{'same-as-probe' if data == src_bytes and src.exists() else 'DIFF'}"
        )
    checks.append(
        _check(
            audio_ok,
            "audio",
            f"1 BGM + {len(SFX_NAMES)} SFX 存在且 >0B、OggS 头、与 audio-probe 源逐字节一致 :: "
            + ", ".join(audio_details),
        )
    )

    # ---- 8) zip 结构 / 内容 / 确定性 ----
    try:
        zf = zipfile.ZipFile(io.BytesIO(zip_bytes))
        names = zf.namelist()
        want = zip_entry_order(expected)
        crc_ok = zf.testzip() is None
        z_ok = (
            crc_ok
            and names == want
            and "pack.mcmeta" in names
            and names[0] == "pack.mcmeta"
            and not any(n.lower().endswith(".zip") for n in names)
            and not any(n.startswith("/") or ".." in n.split("/") for n in names)
            and all(zf.read(n) == expected[n] for n in names)
        )
        rebuild_ok = make_zip_bytes(expected) == zip_bytes
        checks.append(
            _check(
                z_ok and rebuild_ok,
                "zip",
                f"{ZIP_NAME}: entries={len(names)}, root pack.mcmeta, no nested zip, "
                f"CRC ok, entries match pack files, deterministic rebuild="
                f"{'byte-identical' if rebuild_ok else 'DIFF'}",
            )
        )
    except Exception as exc:
        checks.append(_check(False, "zip", f"解析失败: {exc}"))

    # ---- 9) 落盘比对（仅 build 后 / --check） ----
    if disk_files is not None:
        same_keys = set(disk_files) == set(expected)
        missing = sorted(set(expected) - set(disk_files))
        extra = sorted(set(disk_files) - set(expected))
        diff = sorted(k for k in expected if k in disk_files and disk_files[k] != expected[k])
        checks.append(
            _check(
                same_keys and not diff,
                "disk-files",
                f"pack 目录 {len(disk_files)} 个文件与期望一致"
                + (f"; missing={missing}" if missing else "")
                + (f"; extra={extra}" if extra else "")
                + (f"; diff={diff}" if diff else ""),
            )
        )
        zip_path = PACK / ZIP_NAME
        try:
            disk_zip = zip_path.read_bytes()
        except Exception as exc:
            disk_zip = b""
            checks.append(_check(False, "disk-zip", f"读取失败: {exc}"))
        else:
            checks.append(
                _check(
                    disk_zip == zip_bytes,
                    "disk-zip",
                    f"{ZIP_NAME} 与确定性重建逐字节一致 (bytes={len(disk_zip)}, "
                    f"sha256={_sha256(disk_zip)})",
                )
            )
        if validation_on_disk is not None:
            expected_text = validate_text(expected, zip_bytes)
            checks.append(
                _check(
                    validation_on_disk == expected_text,
                    "validation.txt",
                    f"与重算文本一致 (bytes={len(expected_text)}, sha256={_sha256(expected_text.encode('utf-8'))})"
                    if validation_on_disk == expected_text
                    else "validation.txt 过期或内容不一致（重新运行构建脚本）",
                )
            )

    return checks


# ---------------------------------------------------------------------------
# 构建 / 校验入口
# ---------------------------------------------------------------------------

def build() -> int:
    ensure_pillow()
    validate_art()
    print(f"[info] python: {sys.executable}")
    print(f"[info] Pillow: {pillow_version()}")
    print(f"[info] pack:   {PACK}")

    expected = expected_files()
    zip_bytes = make_zip_bytes(expected)

    # 防回归：同一输入两次编码必须得到相同字节（图标 PNG + zip 均确定性）。
    expected_again = expected_files()
    if expected_again != expected:
        raise SystemExit("[FAIL] 非确定性：两次渲染字节不一致（图标 PNG 或 JSON 编码不稳定）")
    if make_zip_bytes(expected_again) != zip_bytes:
        raise SystemExit("[FAIL] 非确定性：两次 zip 构建字节不一致")

    # 重建输出目录（只清本项目专用产物目录）
    assert PACK.name == "resourcepack" and PACK.parent == ASSETS, f"拒绝清理非预期目录: {PACK}"
    if PACK.exists():
        shutil.rmtree(PACK)
    PACK.mkdir(parents=True, exist_ok=True)

    for arc, data in expected.items():
        out = PACK / arc
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
    (PACK / ZIP_NAME).write_bytes(zip_bytes)

    disk_files = collect_pack_disk()
    checks = run_checks(expected, zip_bytes, disk_files=disk_files, validation_on_disk=None)

    # validation.txt 由期望产物 + 校验结果生成；写入前先验证校验本身全部 PASS。
    text = validate_text(expected, zip_bytes)
    # validate_text 内部会跑一遍 run_checks（无 disk 比对）；确保与本次 disk 校验的结论一致。
    disk_checks = run_checks(expected, zip_bytes, disk_files=disk_files, validation_on_disk=text)
    all_checks = checks + disk_checks
    failed = [c for c in all_checks if not c[0]]
    if failed:
        for ok, label, detail in all_checks:
            print(f"[{'PASS' if ok else 'FAIL'}] {label}: {detail}")
        print(f"[FAIL] 校验失败 {len(failed)} 项；未写入 validation.txt")
        return 1

    (PACK / "validation.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)
    print(f"[info] wrote: {PACK / ZIP_NAME} ({len(zip_bytes)} bytes, sha256={_sha256(zip_bytes)})")
    print(f"[info] wrote: {PACK / 'validation.txt'}")
    print("[info] build + validate: RESULT PASS")
    return 0


def check() -> int:
    ensure_pillow()
    validate_art()
    print(f"[info] python: {sys.executable}")
    print(f"[info] Pillow: {pillow_version()}")
    print(f"[info] check (read-only): {PACK}")

    expected = expected_files()
    zip_bytes = make_zip_bytes(expected)
    disk_files = collect_pack_disk()
    validation_on_disk = None
    vpath = PACK / "validation.txt"
    if vpath.exists():
        validation_on_disk = vpath.read_text(encoding="utf-8")
    checks = run_checks(expected, zip_bytes, disk_files=disk_files, validation_on_disk=validation_on_disk)
    if not vpath.exists():
        checks.append(_check(False, "validation.txt", "文件不存在"))
    for ok, label, detail in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {label}: {detail}")
    passed = sum(1 for ok, _l, _d in checks if ok)
    total = len(checks)
    print(f"SUMMARY {passed}/{total} PASS")
    print(f"RESULT {'PASS' if passed == total else 'FAIL'}")
    return 0 if passed == total else 1


def _configure_stdio() -> None:
    """Windows 下管道输出统一 UTF-8（避免中文在捕获/重定向时乱码）。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def main(argv=None) -> int:
    _configure_stdio()
    parser = argparse.ArgumentParser(
        description="Bounty Abyss M1-3 首幕资源包构建/校验（10 图标 + 1 BGM + 5 SFX）"
    )
    parser.add_argument("--check", action="store_true", help="只校验，不写文件")
    args = parser.parse_args(argv)
    return check() if args.check else build()


if __name__ == "__main__":
    sys.exit(main())
