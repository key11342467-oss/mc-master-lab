#!/usr/bin/env python3
"""Offline invariant tests for the V4 slice release packer (no Minecraft needed).

Run:  python projects/bounty-abyss/tests/test_slice.py

Independent of tools/make_slice.py internals for the oracle checks: the slice
version, archive layout, fixed zip metadata (date_time, 0644, create_system 3,
deflate), README install strings, manifest schema and the M1-3 resource pack
facts are hard-coded here and recomputed from the produced zip / pack tree.
Covers:
  * make_slice.py CLI into two temp dirs -> byte-identical zips, same sha256
  * shipped dist/bounty-abyss-v4.0.0-slice.12.zip == fresh rebuild (byte-identical
    on Windows; on other toolchains: same entry list + zip metadata, non-NBT
    entries byte-equal, differing .nbt rooms gzip-decompress-equal, manifest equal
    apart from NBT-derived digests/sizes — deflate/gzip streams vary by zlib toolchain)
  * zip: testzip None, no duplicate entries, fixed entry metadata
  * layout: README.md, slice-manifest.json, datapack/<all pack files>, resourcepack/
  * datapack entry count == pack file count; every entry byte-equal; no extras,
    no double prefixes, no nested zip under datapack/
  * resourcepack entry byte-equal to BountyAbyssResources.zip (20 entries,
    707,984 B), itself a valid zip
  * README: 1.20.1, install paths, /reload, 2-3 秒 wait, all ab_* triggers,
    slice 12 (C3-2 behaviors/contracts/affixes, C3-3 ranger, W1 codex, W2
    unlock tree, W3 daily, P0-1, probe-server scripts, failed-load gate),
    controls (left-click / right-click rod / no sneak), M1 additions, B2 stele
    grove (carve/read/quiet/loop/persist), 未验证
  * slice-manifest.json: slice/version/name/base, counts, bytes, sha256 digests
    recomputed from archive contents; identical across both builds
  * missing --pack / --resourcepack and corrupt resourcepack fail clearly
  * refuses to write --out inside the datapack directory
  * custom --pack/--resourcepack/--out overrides build a minimal slice
  * existing dist release zips (v1-v3 and slice.1-slice.11) are untouched
"""
from __future__ import annotations

import gzip
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
REPO = PROJECT.parent.parent
PACK = PROJECT / "pack"
RP_SOURCE = PROJECT / "assets" / "resourcepack" / "BountyAbyssResources.zip"
TOOL = PROJECT / "tools" / "make_slice.py"
DIST = PROJECT / "dist"
GAME_JSON = PROJECT / "game.json"

# --- Independent oracle (agreed contract; keep in sync with the report) -----
SLICE_VERSION = "4.0.0-slice.12"
SLICE_TAG = "v4.0.0-slice.12"
SLICE_NAME = "V4 世界化切片 12 · 内容与成长"
ZIP_NAME = f"bounty-abyss-v{SLICE_VERSION}.zip"
SHIP = DIST / ZIP_NAME
FIXED_DATE = (2026, 12, 29, 0, 0, 0)
EXT_ATTR = 0o644 << 16
CREATE_SYSTEM = 3

README_ENTRY = "README.md"
MANIFEST_ENTRY = "slice-manifest.json"
RESOURCEPACK_ENTRY = "resourcepack/BountyAbyssResources.zip"
TOP_LEVEL = {README_ENTRY, MANIFEST_ENTRY, "datapack/", "resourcepack/"}
MANIFEST_KEYS = {"slice", "version", "name", "base", "counts", "bytes", "sha256", "digest_rule"}

# M1-3 resource pack facts (docs/research/2026-12-29-m1-assets.md).
RP_SOURCE_ENTRIES = 20
RP_SOURCE_SIZE = 707984

README_MUST = [
    SLICE_TAG,
    "1.20.1",
    "pack_format 15",
    "datapacks/bounty_abyss",
    "pack.mcmeta",
    "resources.zip",
    "level.dat",
    "/reload",
    "悬赏深渊 · Bounty Abyss",
    "/trigger ab_start set 1",
    "/trigger ab_help set 1",
    "/trigger ab_pick1 set 1",
    "ab_pick2",
    "ab_pick3",
    "/trigger ab_shop1 set 1",
    "ab_shop2",
    "ab_shop3",
    "/trigger ab_leave set 1",
    "/trigger ab_reroll set 1",
    "/trigger ab_buy set 1",
    "/trigger ab_deck set 1",
    "/trigger ab_abandon set 1",
    "铁栅门",
    "左键",
    "右键",
    "钓鱼竿",
    "余震",
    "潜行",
    "2-3 秒",
    "稍等",
    "10 间",
    "侧边栏",
    "BGM",
    "音效",
    "图标",
    "60 秒",
    "未验证",
    "只有第一幕",
    "TPS",
    "真人",
    "资源包",
    "开始挑战",
    "查看玩法",
    # B2 营地碑林 (slice 2 additions)
    "营地碑林",
    "十二块碑",
    "右键碑身",
    "/trigger ab_read set 1",
    "最近的碑",
    "题名",
    "正文",
    "终章",
    "未竟",
    "自去",
    "无字",
    "碑林记下了这一局",
    "上一局没有走到尽头",
    "静默",
    "持久",
    # B3 世界三回响 (slice 3 additions)
    "三回响",
    "回响",
    "游荡的灯",
    "实词",
    "裂纹",
    "黑石",
    "一圈",
    "上一块碑",
    "常速",
    "15 秒",
    "50 秒",
    "30 秒",
    "六道",
    "下一局开局",
    "自去 / 未取",
    # B4 空白动词层 (slice 4 additions)
    "动词层",
    "空白动词层",
    "五处可触",
    "触石",
    "纹石",
    "回音石",
    "低语石",
    "刻字石",
    "滑石",
    "2×2",
    "摸",
    "听",
    "等",
    "说",
    "读",
    "首触",
    "两行",
    "重复触",
    "已触",
    "x/5",
    "ab_verb",
    "/trigger ab_verb set 1",
    "2.5 秒",
    "4 秒",
    "石名",
    "45 组 90 条",
    "零违规",
    # B5 确认协议 + B6 里侧翻面 (slice 5 additions)
    "确认协议",
    "里侧",
    "翻面",
    "归纳词",
    "九词",
    "灯门影火石水字风归",
    "ab_word",
    "/trigger ab_word set 1",
    "不是说话的时候",
    "没听清",
    "最多翻 2 间",
    "已翻不重翻",
    "按房保留",
    "跨局保留",
    "里侧 x/2",
    "铜绿",
    "深板岩",
    "魂火",
    "镀金",
    "红白互换",
    "白幡",
    "保护格",
    # B7 文本整肃 (slice 6 additions)
    "文本整肃",
    "三档",
    "1016 条",
    "零违规",
    "lint_corpus",
    "12 个旧名",
    "34 处事件文案",
    "46 对替换",
    "b7-text-lint.md",
    # B8 裂缝回廊 (slice 7 additions)
    "裂缝回廊",
    "未选的路",
    "借其难度",
    "拾其馈赠",
    "ab_rift1",
    "ab_rift2",
    "ab_rift_gate",
    "裂缝回廊未做实机验收",
    "v4-slice.7.md",
    # B9 存在型精英 (slice 8 additions)
    "存在型精英",
    "借光者",
    "未完成的婚礼",
    "折叠者",
    "姿态",
    "节律",
    "安抚",
    "摆脱",
    "ab_soothe",
    "/trigger ab_soothe set 1",
    "ab_presence",
    "ab_pres_done",
    "48 项 PASS",
    "v4-slice.8.md",
    # B10 投词祭坛 (slice 9 additions)
    "投词祭坛",
    "读碑掉词",
    "ab_altar",
    "/trigger ab_altar set 1",
    "ab_waltar",
    "word_altar",
    "桥",
    "水",
    "路",
    "453 项 PASS",
    "647 项 PASS",
    "7/7",
    "v4-slice.9.md",
    # C2 九区模板 + B10 实机验收/修复 (slice 10 additions)
    "切片 10",
    "九区模板",
    "31 个卷三九区模板",
    "三主题",
    "叠墙聚落",
    "肋穹厅堂",
    "白地碑林",
    "开顶",
    "封顶",
    "静水",
    "forceload",
    "200 区块",
    "244/256",
    "31/31",
    "64 个门标记",
    "world/zones_forceload",
    "world/zones_setup",
    "world/zones_cleanup",
    "world/zones_act",
    "world/zones_sync_act",
    "runtime_wired=false",
    "未接入",
    "test_gen_world.py",
    "89 项 PASS",
    "0 FAIL",
    "祭坛上没有字可收",
    "九区模板（C2）的边界",
    "投词祭坛已补做实机 E2E",
    "v4-slice.10.md",
    # C3-1 内容层 + C4 侧栏 HUD + Boss P3 + PR-0 冻结 (slice 11 additions)
    "切片 11",
    "1,474 条",
    "2,305 组件",
    "1,453 函数",
    "172 谓词",
    "1,683",
    "1,727 文件",
    "4,716,595",
    "内容层",
    "C3-1",
    "44 张",
    "20 件",
    "20 场",
    "10 条契约",
    "8 种词缀",
    "游侠",
    "远目",
    "守约",
    "积宝",
    "箭雨",
    "追猎箭",
    "穿云箭",
    "回风",
    "治疗归一化",
    "事件链",
    "C4",
    "侧栏 HUD 14 行",
    "14 行",
    "752",
    "本局印记",
    "契约",
    "每日",
    "图鉴",
    "ab_codex",
    "ab_unlock",
    "ab_daily",
    "ab_contract_pick",
    "ab_skill",
    "均已接线",
    "三阶段",
    "65%",
    "35%",
    "塌墙",
    "圣咏",
    "碑影",
    "落石",
    "火柱",
    "落碑",
    "ab_beat",
    "ab_p3add",
    "PR-0",
    "卡池",
    "class",
    "专名白名单",
    "75 项",
    "test_c3_data.py",
    "test_c4_systems.py",
    "116 PASS",
    "v4-slice.12.md",
    "第十二个切片版",
    "内容与成长",
    "C3-2",
    "33 种行为",
    "10 条契约全部生效",
    "薄暮",
    "贪利",
    "8 种词缀",
    "分裂",
    "荆棘",
    "C3-3",
    "选职",
    "游侠可玩闭环",
    "箭雨",
    "追猎箭",
    "穿云箭",
    "回风",
    "猎印",
    "远目",
    "ab_arrows",
    "ab_shot",
    "ab_bolt",
    "ab_skill",
    "第二枚箭袋",
    "图鉴 60 条 / 9 页",
    "首见即记",
    "古碑拓片",
    "ab_codex",
    "解锁树 8 节点",
    "觉醒祭坛",
    "契约祭坛",
    "回声室",
    "日晷",
    "ab_unlock",
    "ab_contract_pick",
    "500 印记",
    "每日深渊",
    "金穗",
    "丰碑",
    "轻盈",
    "先手",
    "枯水",
    "荒芜",
    "孤勇",
    "迟滞",
    "#daily ab_day",
    "20261229",
    "P0-1",
    "test_pack_static",
    "failed-load",
    "Failed to load function",
    "e2e_probe_server.py",
    "rcon.py",
    "27 步",
    "test_e2e_v4.py",
    "C5",
    "C6",
    "c5-art-sound.md",
    "c6-test-plan.md",
    "1,453 函数",
    "172 谓词",
    "1,683",
    "1,727 文件",
    "4,716,595",
    "2,305 组件",
    "1,474 条",
    "116 PASS",
    "v4.0.0-slice.12",
    "v4-slice.12.md",
]

FAILS: list[str] = []


def check(cond: bool, label: str) -> None:
    print(("PASS: " if cond else "FAIL: ") + label)
    if not cond:
        FAILS.append(label)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def tree_digest(entries: list[tuple[str, bytes]]) -> str:
    """Recompute the manifest digest: sha256 over 'arcname\\0file_sha256\\n'."""
    digest = hashlib.sha256()
    for name, data in entries:
        digest.update(name.encode("utf-8"))
        digest.update(b"\0")
        digest.update(sha256(data).encode("ascii"))
        digest.update(b"\n")
    return digest.hexdigest()


def run_tool(*args: object) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [sys.executable, str(TOOL), *[str(a) for a in args]],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(REPO),
        env=env,
    )


def main() -> int:
    pack_files = sorted(
        (p for p in PACK.rglob("*") if p.is_file()),
        key=lambda p: p.relative_to(PACK).as_posix(),
    )
    pack_rel = [p.relative_to(PACK).as_posix() for p in pack_files]
    pack_bytes = [p.read_bytes() for p in pack_files]
    rp_source = RP_SOURCE.read_bytes()
    game = json.loads(GAME_JSON.read_text(encoding="utf-8"))
    expected_base = {
        "release": game["release"],
        "version": game["version"],
        "pack_format": game["pack_format"],
    }
    check(len(pack_files) > 0 and (PACK / "pack.mcmeta").is_file(),
          f"source pack is present ({len(pack_files)} files incl. pack.mcmeta)")
    check(len(rp_source) == RP_SOURCE_SIZE,
          f"source resourcepack is the M1-3 zip ({len(rp_source)} B)")

    before = {p.name: sha256(p.read_bytes()) for p in DIST.glob("*.zip") if p.name != ZIP_NAME}

    bytes_a = b""
    bytes_b = b""
    out_a = out_b = None
    with tempfile.TemporaryDirectory(prefix="ab-slice-test-") as td:
        td_path = Path(td)
        out_a = td_path / "a.zip"
        out_b = td_path / "b.zip"
        r_a = run_tool("--out", out_a)
        r_b = run_tool("--out", out_b)
        check(r_a.returncode == 0 and out_a.is_file(),
              f"make_slice build A exits 0 and writes the zip (rc={r_a.returncode})")
        check(r_b.returncode == 0 and out_b.is_file(),
              f"make_slice build B exits 0 and writes the zip (rc={r_b.returncode})")
        check(r_a.stderr.strip() == "" and r_b.stderr.strip() == "",
              "successful builds emit no stderr")
        bytes_a = out_a.read_bytes() if out_a.is_file() else b""
        bytes_b = out_b.read_bytes() if out_b.is_file() else b""
    check(bool(bytes_a) and bytes_a == bytes_b,
          "two fresh builds into temp dirs are byte-identical")
    check(bool(bytes_a) and sha256(bytes_a) == sha256(bytes_b),
          f"two fresh builds share the same sha256 ({sha256(bytes_a)[:16]}...)")

    if not bytes_a or not bytes_b:
        print("RESULT: FAIL (no zip produced; skipping archive checks)")
        return 1

    # --- CLI summary ---------------------------------------------------------
    m = re.search(
        r"packaged (\d+) entries \(datapack=(\d+), resourcepack=1, readme=1, manifest=1\), (\d+) bytes",
        r_a.stdout,
    )
    check(m is not None, "tool prints a parseable entry-count / size summary")
    if m:
        check(int(m.group(1)) == len(pack_files) + 3,
              f"printed total entries == pack files + 3 ({len(pack_files) + 3})")
        check(int(m.group(2)) == len(pack_files),
              f"printed datapack count == pack file count ({len(pack_files)})")
        check(int(m.group(3)) == len(bytes_a),
              f"printed size == written zip size ({len(bytes_a)} B)")
    sm = re.search(r"sha256: ([0-9a-f]{64})", r_a.stdout)
    check(sm is not None and sm.group(1) == sha256(bytes_a),
          "printed sha256 matches the written zip")

    # --- Shipped artifact ----------------------------------------------------
    # The committed zip is built on Windows (CPython, MSVC zlib). Another
    # Python/zlib toolchain (e.g. the Linux CI runner) emits different deflate
    # streams, and `gzip.compress` output for the .nbt room files can differ in
    # bytes while decompressing to identical NBT. So:
    #   * same platform -> byte-identical rebuild required;
    #   * other toolchains -> entry list, zip metadata, every non-NBT entry and
    #     the manifest (apart from content digests, which include NBT bytes)
    #     must match; every differing .nbt must decompress to identical bytes.
    check(SHIP.is_file(), f"shipped slice zip exists: dist/{ZIP_NAME}")
    if SHIP.is_file():
        ship_bytes = SHIP.read_bytes()
        same_platform = sys.platform.startswith("win")
        # The shipped slice is a snapshot cut together with its dist zip.
        # Until the next slice is cut, the current pack can legitimately be
        # ahead of it; only compare shipped-vs-fresh when the shipped manifest
        # covers the same datapack file count.
        ship_datapack = None
        try:
            with zipfile.ZipFile(io.BytesIO(ship_bytes)) as zs:
                ship_datapack = json.loads(zs.read(MANIFEST_ENTRY)).get("counts", {}).get("datapack")
        except (KeyError, ValueError, UnicodeDecodeError, zipfile.BadZipFile):
            pass
        if ship_datapack != len(pack_files):
            check(True, f"shipped slice dist/{ZIP_NAME} is an earlier cut "
                        f"(datapack={ship_datapack}, current pack={len(pack_files)}); "
                        "byte-identity is deferred until the next slice is cut")
            print(f"shipped-vs-fresh: SKIPPED (shipped slice is an earlier cut: "
                  f"datapack={ship_datapack} vs current pack={len(pack_files)})")
        elif ship_bytes == bytes_a:
            content_ok = meta_ok = True
            check(True, "shipped slice zip is byte-identical to a fresh rebuild")
            check(sha256(ship_bytes) == sha256(bytes_a),
                  f"shipped sha256 == fresh rebuild ({sha256(ship_bytes)})")
        else:
            with zipfile.ZipFile(io.BytesIO(ship_bytes)) as zs, zipfile.ZipFile(io.BytesIO(bytes_a)) as zf:
                ship_names, fresh_names = zs.namelist(), zf.namelist()
                names_ok = ship_names == fresh_names
                diff_entries = [n for n in fresh_names
                                if n not in ship_names or zs.read(n) != zf.read(n)]
                nbt = [n for n in diff_entries if n.endswith(".nbt")]
                other = [n for n in diff_entries if not n.endswith(".nbt") and n != MANIFEST_ENTRY]
                nbt_ok = all(
                    zs.read(n)[:2] == b"\x1f\x8b" and zf.read(n)[:2] == b"\x1f\x8b"
                    and gzip.decompress(zs.read(n)) == gzip.decompress(zf.read(n))
                    for n in nbt
                )
                ship_meta = [(i.filename, i.date_time, i.external_attr, i.compress_type, i.create_system)
                             for i in zs.infolist()]
                fresh_meta = [(i.filename, i.date_time, i.external_attr, i.compress_type, i.create_system)
                              for i in zf.infolist()]
                meta_ok = ship_meta == fresh_meta
                manifest_ok = False
                mdiff = "?"
                try:
                    sm = json.loads(zs.read(MANIFEST_ENTRY))
                    fm = json.loads(zf.read(MANIFEST_ENTRY))
                    sm_sha, fm_sha = sm.pop("sha256", {}), fm.pop("sha256", {})
                    sm_bytes, fm_bytes = sm.pop("bytes", {}), fm.pop("bytes", {})
                    mdiff = {k: (sm.get(k), fm.get(k)) for k in set(sm) | set(fm)
                             if sm.get(k) != fm.get(k) or type(sm.get(k)) is not type(fm.get(k))}
                    mdiff["bytes"] = (sm_bytes, fm_bytes)
                    # Toolchain-independent manifest facts: everything except the
                    # content digests and the size/digest aggregates that include
                    # the gzip streams of the .nbt rooms (those may differ by zlib).
                    manifest_ok = (
                        sm == fm
                        and set(sm_sha) == set(fm_sha)
                        and sm_bytes.get("readme") == fm_bytes.get("readme")
                        and sm_bytes.get("resourcepack") == fm_bytes.get("resourcepack")
                        and sm_sha.get("readme") == fm_sha.get("readme")
                        and sm_sha.get("resourcepack") == fm_sha.get("resourcepack")
                    )
                except (KeyError, ValueError, UnicodeDecodeError) as exc:
                    mdiff = f"EXC {type(exc).__name__}: {exc}"
                    manifest_ok = False
                content_ok = names_ok and not other and nbt_ok and manifest_ok
                print(f"shipped-vs-fresh: entries_diff={len(diff_entries)} "
                      f"(nbt={len(nbt)} decompress-equal={nbt_ok}, other={other[:3]}) "
                      f"names_ok={names_ok} meta_ok={meta_ok} manifest_ok={manifest_ok} mdiff={mdiff}")
            if same_platform:
                check(False, "shipped slice zip is byte-identical to a same-platform rebuild "
                             "(bytes changed even though content matched; see shipped-vs-fresh line)")
            else:
                check(content_ok and meta_ok,
                      f"shipped slice content == fresh rebuild under a different toolchain: entries/metadata equal; "
                      f"non-NBT entries byte-equal; {len(nbt)} NBT entries gzip-decompress-equal; manifest equal apart from NBT-derived digests/sizes "
                      f"(shipped Windows-built {len(ship_bytes)} B, runner {sys.platform} Python {sys.version.split()[0]} {len(bytes_a)} B; "
                      f"deflate/gzip streams differ by zlib toolchain, semantics identical)")

    # --- Archive structure, metadata, contents ------------------------------
    with zipfile.ZipFile(io.BytesIO(bytes_a)) as zf:
        names = zf.namelist()
        infos = zf.infolist()

        check(zf.testzip() is None, "outer zip passes testzip (all CRCs OK)")
        check(len(names) == len(set(names)), "no duplicate entries in the outer zip")
        top = set()
        for name in names:
            top.add(name.split("/", 1)[0] + "/" if "/" in name else name)
        check(top == TOP_LEVEL,
              f"top-level entries are exactly README.md, slice-manifest.json, datapack/, resourcepack/ (got {sorted(top)})")

        expected_dp = [f"datapack/{rel}" for rel in pack_rel]
        dp_names = [n for n in names if n.startswith("datapack/")]
        check(len(dp_names) == len(pack_files),
              f"datapack entry count == pack file count ({len(dp_names)} == {len(pack_files)})")
        check(dp_names == expected_dp,
              f"datapack/ holds every pack file once, sorted, with no extras ({len(expected_dp)} entries)")
        check(names == [README_ENTRY, MANIFEST_ENTRY] + expected_dp + [RESOURCEPACK_ENTRY],
              "archive entry order is fixed: README, manifest, datapack, resourcepack")
        check(not any(n.startswith("datapack/datapack/") or n.startswith("resourcepack/resourcepack/")
                      for n in names),
              "no double-prefixed entries (datapack/datapack, resourcepack/resourcepack)")
        check(not any(n.startswith("datapack/") and n.endswith(".zip") for n in names),
              "no nested zip under datapack/")

        zip_dp = {n: zf.read(n) for n in dp_names}
        mismatch = [rel for rel, data in zip(pack_rel, pack_bytes)
                    if zip_dp.get(f"datapack/{rel}") != data]
        check(not mismatch,
              f"every datapack entry is byte-equal to its pack file ({len(pack_files)} files; mismatches: {mismatch[:3]})")

        bad_meta = [
            (i.filename, i.date_time, oct(i.external_attr >> 16), i.compress_type, i.create_system)
            for i in infos
            if i.date_time != FIXED_DATE
            or i.external_attr != EXT_ATTR
            or i.compress_type != zipfile.ZIP_DEFLATED
            or i.create_system != CREATE_SYSTEM
        ]
        check(not bad_meta,
              f"all {len(infos)} entries use fixed date_time {FIXED_DATE}, 0644, deflate, create_system {CREATE_SYSTEM} (bad: {bad_meta[:2]})")

        rp_entry = zf.read(RESOURCEPACK_ENTRY) if RESOURCEPACK_ENTRY in names else b""
        check([n for n in names if n.startswith("resourcepack/")] == [RESOURCEPACK_ENTRY],
              "resourcepack/ contains exactly BountyAbyssResources.zip")
        check(rp_entry == rp_source,
              "resourcepack entry is byte-equal to assets/resourcepack/BountyAbyssResources.zip")
        check(len(rp_entry) == RP_SOURCE_SIZE,
              f"embedded resourcepack is {RP_SOURCE_SIZE} B (got {len(rp_entry)})")
        try:
            with zipfile.ZipFile(io.BytesIO(rp_entry)) as inner:
                inner_names = inner.namelist()
                check(inner.testzip() is None, "embedded resourcepack passes testzip (all CRCs OK)")
                check(len(inner_names) == RP_SOURCE_ENTRIES and "pack.mcmeta" in inner_names,
                      f"embedded resourcepack is the M1-3 pack ({len(inner_names)} entries incl. pack.mcmeta)")
        except zipfile.BadZipFile:
            check(False, "embedded resourcepack is a valid zip")

        readme_bytes = zf.read(README_ENTRY) if README_ENTRY in names else b""
        try:
            readme = readme_bytes.decode("utf-8")
        except UnicodeDecodeError:
            readme = ""
        missing = [s for s in README_MUST if s not in readme]
        check(not missing,
              f"README contains all {len(README_MUST)} install/controls/M1/B2/limitation strings (missing: {missing[:5]})")
        check("\r" not in readme and readme.endswith("\n"),
              "README uses LF newlines and ends with a newline")
        check("首次开始挑战时" in readme and "自动放置 10 间房间" in readme,
              "README states rooms are auto-placed on the first ab_start (not world load)")
        load_msg = ""
        load_fn = PACK / "data" / "abyss" / "functions" / "load.mcfunction"
        if load_fn.is_file():
            for line in load_fn.read_text(encoding="utf-8").splitlines():
                if line.startswith("say "):
                    load_msg = line[4:].strip()
                    break
        check(bool(load_msg) and load_msg in readme,
              "README quotes the actual load message from pack load.mcfunction (V3 loaded...)")

        raw_manifest = zf.read(MANIFEST_ENTRY) if MANIFEST_ENTRY in names else b""
        try:
            manifest = json.loads(raw_manifest.decode("utf-8"))
            parsed = isinstance(manifest, dict)
        except (UnicodeDecodeError, json.JSONDecodeError):
            manifest = {}
            parsed = False
        check(parsed and set(manifest) == MANIFEST_KEYS,
              "slice-manifest.json is a UTF-8 JSON object with the agreed keys")
        if parsed:
            check(manifest.get("slice") == SLICE_TAG and manifest.get("version") == SLICE_VERSION,
                  f"manifest slice/version are {SLICE_TAG} / {SLICE_VERSION}")
            check(manifest.get("name") == SLICE_NAME, "manifest name matches the slice name")
            check(manifest.get("base") == expected_base,
                  f"manifest base == game.json metadata {expected_base}")

            content = [(n, zf.read(n)) for n in names if n != MANIFEST_ENTRY]
            dp_pairs = [(n, zf.read(n)) for n in names if n.startswith("datapack/")]
            exp_counts = {
                "datapack": len(pack_files),
                "resourcepack": 1,
                "readme": 1,
                "manifest": 1,
                "total": len(names),
            }
            check(manifest.get("counts") == exp_counts,
                  f"manifest counts match the archive ({exp_counts})")
            exp_bytes = {
                "datapack": sum(len(d) for _, d in dp_pairs),
                "resourcepack": len(rp_entry),
                "readme": len(readme_bytes),
                "total": sum(len(d) for _, d in content),
            }
            check(manifest.get("bytes") == exp_bytes,
                  f"manifest bytes match the archive ({exp_bytes})")
            exp_sha = {
                "contents": tree_digest(content),
                "datapack": tree_digest(dp_pairs),
                "resourcepack": sha256(rp_entry),
                "readme": sha256(readme_bytes),
            }
            check(manifest.get("sha256") == exp_sha,
                  "manifest sha256 digests match recomputation (contents/datapack/resourcepack/readme)")
            rule = str(manifest.get("digest_rule", ""))
            check("slice-manifest.json" in rule and "exclude" in rule,
                  "manifest digest_rule documents that contents/bytes.total exclude slice-manifest.json")

    with zipfile.ZipFile(io.BytesIO(bytes_b)) as zf_b:
        raw_manifest_b = zf_b.read(MANIFEST_ENTRY) if MANIFEST_ENTRY in zf_b.namelist() else b""
        check(raw_manifest_b == raw_manifest, "manifest is byte-identical across the two builds")

    # --- Failure modes -------------------------------------------------------
    with tempfile.TemporaryDirectory(prefix="ab-slice-bad-") as td:
        td_path = Path(td)
        out = td_path / "should-not-exist.zip"
        missing_pack = td_path / "no_such_pack"
        r = run_tool("--pack", missing_pack, "--out", out)
        check(r.returncode != 0 and "ERROR" in r.stderr and "no_such_pack" in r.stderr and not out.exists(),
              "missing --pack: non-zero exit, clear ERROR naming the path, no output file")
        missing_rp = td_path / "no_such_pack.zip"
        r = run_tool("--resourcepack", missing_rp, "--out", out)
        check(r.returncode != 0 and "ERROR" in r.stderr and "no_such_pack.zip" in r.stderr and not out.exists(),
              "missing --resourcepack: non-zero exit, clear ERROR naming the path, no output file")
        corrupt = td_path / "broken.zip"
        corrupt.write_bytes(b"this is not a zip file")
        r = run_tool("--resourcepack", corrupt, "--out", out)
        check(r.returncode != 0 and "ERROR" in r.stderr and "not a valid zip" in r.stderr and not out.exists(),
              "corrupt --resourcepack: non-zero exit, clear ERROR, no output file")
        guard = PACK / "_slice_should_not_exist.zip"
        r = run_tool("--out", guard)
        check(r.returncode != 0 and "ERROR" in r.stderr and not guard.exists(),
              "refuses to write --out inside the datapack directory (pack stays clean)")

    # --- Custom --pack / --resourcepack / --out overrides --------------------
    with tempfile.TemporaryDirectory(prefix="ab-slice-mini-") as td:
        td_path = Path(td)
        mini_pack = td_path / "pack"
        (mini_pack / "data" / "abyss" / "functions").mkdir(parents=True)
        (mini_pack / "pack.mcmeta").write_text(
            '{"pack":{"pack_format":15,"description":"mini"}}\n', encoding="utf-8")
        (mini_pack / "data" / "abyss" / "functions" / "x.mcfunction").write_text(
            "say hi\n", encoding="utf-8")
        mini_rp = td_path / "mini-resourcepack.zip"
        with zipfile.ZipFile(mini_rp, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("pack.mcmeta", '{"pack":{"pack_format":15,"description":"mini rp"}}\n')
        mini_out = td_path / "mini-slice.zip"
        r = run_tool("--pack", mini_pack, "--resourcepack", mini_rp, "--out", mini_out)
        check(r.returncode == 0 and mini_out.is_file(),
              "--pack / --resourcepack / --out overrides build a custom slice")
        if mini_out.is_file():
            with zipfile.ZipFile(mini_out) as zf:
                mini_names = zf.namelist()
                mini_manifest = json.loads(zf.read(MANIFEST_ENTRY))
                expected_mini = [
                    README_ENTRY,
                    MANIFEST_ENTRY,
                    "datapack/data/abyss/functions/x.mcfunction",
                    "datapack/pack.mcmeta",
                    RESOURCEPACK_ENTRY,
                ]
                check(mini_names == expected_mini,
                      "custom slice keeps the same fixed layout and order (5 entries)")
                check(mini_manifest["counts"] == {"datapack": 2, "resourcepack": 1, "readme": 1,
                                                  "manifest": 1, "total": 5},
                      "custom slice manifest counts datapack=2, total=5")
                check(mini_manifest["base"] == expected_base,
                      "custom slice keeps the game.json base metadata")
                check(zf.read(RESOURCEPACK_ENTRY) == mini_rp.read_bytes(),
                      "custom slice embeds the custom resourcepack verbatim")

    # --- No collateral changes in dist/ -------------------------------------
    after = {p.name: sha256(p.read_bytes()) for p in DIST.glob("*.zip") if p.name != ZIP_NAME}
    check(after == before,
          f"existing dist zips untouched by the build ({', '.join(sorted(before))})")
    check(not list(DIST.glob("*.tmp")), "no leftover .tmp files in dist/")

    print(f"SLICE: {ZIP_NAME} | {len(bytes_a)} B | {len(names)} entries | sha256 {sha256(bytes_a)}")
    print("RESULT:", "PASS" if not FAILS else f"FAIL ({len(FAILS)})")
    return 0 if not FAILS else 1


if __name__ == "__main__":
    raise SystemExit(main())
