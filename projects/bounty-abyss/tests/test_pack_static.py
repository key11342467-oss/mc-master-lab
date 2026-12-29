#!/usr/bin/env python3
"""test_pack_static.py — 静态门禁：datapack .mcfunction 中会让「函数加载失败」或运行期无效的多目标选择器。

背景（C6 P0-1）：Minecraft Java 1.20.1 的 `/damage` 只接受单实体目标；`/damage @a[tag=ab_owner,distance=..4] 2 ...`
会让整个函数加载失败（服务端日志 `Failed to load function abyss:...`），而 e2e_v4 只把它记为 WARN。
`/tp <targets> <location>`、`/data get|modify|merge entity <target>`、`/attribute <target>` 同样只接受单实体。
本测试不启动服务端，直接扫描 pack 全部函数文件（含 build.py 生成物与静态文件），把这类命令挡在提交前。

规则（逐行，跳过注释与空行；选择器 = @字母 + 可选 [参数]）：
  R1 `damage <目标> ...`      目标须为单实体：@s/@p/@r/@n，或 @a/@e 且参数含 limit=1
  R2 `tp <目标> <坐标>`       目标后跟坐标（^ / ~ / 数字）时，目标须为单实体（同上）
  R3 `data get|modify|merge entity <目标>`  目标须为单实体
  R4 `attribute <目标> ...`   目标须为单实体

Run:  python projects/bounty-abyss/tests/test_pack_static.py
Exit: 0 PASS / 1 FAIL
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
PACK = PROJECT / "pack"
FUNCTIONS = PACK / "data" / "abyss" / "functions"

SEL = r"(@[a-z](?:\[[^\]]*\])?)"
RE_DAMAGE = re.compile(r"(?<![A-Za-z_])damage\s+" + SEL)
RE_TP = re.compile(r"(?<![A-Za-z_])tp\s+" + SEL + r"\s+([~^\-\d.])")
RE_DATA = re.compile(r"(?<![A-Za-z_])data\s+(?:get|modify|merge)\s+entity\s+" + SEL)
RE_ATTRIBUTE = re.compile(r"(?<![A-Za-z_])attribute\s+" + SEL)

PASS = 0
FAILS: list[str] = []


def check(cond: bool, msg: str) -> None:
    global PASS
    if cond:
        PASS += 1
    else:
        FAILS.append(msg)


def selector_single(sel: str) -> bool:
    """@s/@p/@r/@n are single; @a/@e need limit=1 in their arguments."""
    if not sel.startswith("@"):
        return False
    if sel[1] in "sprn":
        return True
    if sel[1] in "ae":
        inner = sel[2:-1] if "[" in sel else ""
        return "limit=1" in inner
    return False


def scan_file(path: Path) -> list[tuple[int, str, str, str]]:
    """Return [(lineno, rule, selector, line)] violations for one function file."""
    out: list[tuple[int, str, str, str]] = []
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        out.append((0, "READ", str(exc), ""))
        return out
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("/"):
            line = line[1:].lstrip()
        for m in RE_DAMAGE.finditer(line):
            if not selector_single(m.group(1)):
                out.append((n, "R1 damage", m.group(1), line))
        for m in RE_TP.finditer(line):
            if not selector_single(m.group(1)):
                out.append((n, "R2 tp", m.group(1), line))
        for m in RE_DATA.finditer(line):
            if not selector_single(m.group(1)):
                out.append((n, "R3 data", m.group(1), line))
        for m in RE_ATTRIBUTE.finditer(line):
            if not selector_single(m.group(1)):
                out.append((n, "R4 attribute", m.group(1), line))
    return out


def main() -> int:
    print("=" * 90)
    print("test_pack_static.py — datapack static gate: single-entity selectors for damage/tp/data/attribute")
    print("=" * 90)
    files = sorted(FUNCTIONS.rglob("*.mcfunction")) if FUNCTIONS.is_dir() else []
    check(FUNCTIONS.is_dir(), f"pack 函数目录存在: {FUNCTIONS}")
    check(len(files) >= 500, f"扫描到函数文件: {len(files)}（期望 >= 500）")
    total = 0
    for path in files:
        rel = path.relative_to(FUNCTIONS).as_posix()
        for lineno, rule, sel, line in scan_file(path):
            total += 1
            FAILS.append(f"[{rule}] {rel}:{lineno}: {sel} — {line[:140]}")
    check(total == 0, f"无多目标单实体命令（发现 {total} 处）")
    check(not any("run damage @a[" in p.read_text(encoding="utf-8") for p in files),
          "无 `run damage @a[` 旧写法（必须 `as @a[...] run damage @s ...`）")
    check(not any(re.search(r"run tp @a\[", p.read_text(encoding="utf-8")) for p in files),
          "无 `run tp @a[` 旧写法（必须 `as @a[...] run tp @s ...`）")
    # 已知真实伤害/命中点仍在（防误删）：P3 落点 + 行为命中 + 词缀反伤
    blob = "\n".join(p.read_text(encoding="utf-8") for p in files)
    for needle, label in (
        ("as @a[tag=ab_owner,distance=..2.5] run damage @s 4 minecraft:generic", "P3 101 落石命中"),
        ("as @a[tag=ab_owner,distance=..3] run damage @s 5 minecraft:generic", "P3 201 石柱命中"),
        ("as @a[tag=ab_owner,distance=..3] run damage @s 6 minecraft:generic", "P3 301 碑影命中"),
        ("as @a[tag=ab_owner,distance=..4] run damage @s 2 minecraft:generic", "词缀反伤"),
        ("as @a[tag=ab_owner,distance=..2.5] run damage @s 3 minecraft:generic", "行为命中（3 伤）"),
    ):
        check(needle in blob, f"命中点仍在: {label}")

    print(f"\nPACK STATIC: {len(files)} files scanned; violations={total}; PASS={PASS} FAIL={len(FAILS)}")
    if FAILS:
        for m in FAILS:
            print("  - " + m)
    print(f"RESULT: {'PASS' if not FAILS else 'FAIL'}")
    return 0 if not FAILS else 1


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    raise SystemExit(main())
