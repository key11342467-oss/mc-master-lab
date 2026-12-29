#!/usr/bin/env python3
"""lint_corpus.py — V4 全量文本 lint（B7）：三档显式分类 + 未分类硬失败 + 生成包组件扫描。

三档（与 textlint.py 的 kind 对应）
-----------------------------------
stele      碑文：全部硬规则 + 字数 8–40。扫描 `tools/stele_pool.json` 的 `entries[*].text`。
narrative  里侧叙事/世界语：全部硬规则（不查字数）。扫描 game.json 的叙事字段，以及
           `stele_echo.json` / `verb_texts.json` / `confirm_words.json` / `flip_texts.json`
           的展示文本（里侧文本不出现游戏术语与身体词）。
ui         UI 文案：只查 4 条修辞/说教硬规则（metaphor / not_x_is_y / epiphany / explanation）；
           机制术语（金币/遗物/战斗/冷却/首领…）与身体词在 UI 档放行。扫描 game.json 的
           desc / help / 路由标签 / Boss 喊话 / 生成注记，以及生成包 `pack/**/*.mcfunction`
           里所有 `"text":"…"` 组件（HUD、tellraw、title、按钮、浮字标签）。

分类表是**显式**的：任何 CJK 文本叶（或包内文本组件找不到规则）未命中规则 → 记
`unclassified`（硬失败）。新增文本字段必须在本文件的模式表里归档，不能悄悄绕开检查。

用法
----
    python tools/lint_corpus.py [--json] [--quiet] [--no-prompt]
    python tools/lint_corpus.py [--json] [--quiet] [--no-pack] [--root DIR] [--pack-root DIR]
退出码：0 = 全部通过；1 = 有违规 / 未分类 / 文本文件缺失 / 包缺失。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
ROOT = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))
import textlint  # noqa: E402  (本目录模块)

CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")
PACK_TEXT_RE = re.compile(r'"text"\s*:\s*"((?:[^"\\]|\\.)*)"')
ESCAPE_RE = re.compile(r"\\(.)")
MASK_CHAR = "山"  # 既非肉体/术语/解释/比喻词根，又保留 CJK 字数与 span（专名掩蔽用）

# ---- 专名白名单（C1 已决 2 / PR-0 冻结） ---------------------------------------- #
# 叙事/碑文档先掩蔽这些专名再送 textlint（textlint.py 规则本身不改）。
# 覆盖：C1 三幕/九区、现有三幕/三 Boss、C3 契约 10、C3 新遗物 12、C3 新事件 8、
# C3 新卡 16、游侠套件名、C3-3 选职解锁门槛「觉醒·第二枚箭袋」；C3 不新增敌人（无新怪名）。
PROPER_NOUNS = (
    # C1 三幕 / 九区（C4 W1 补入 C1 首区区名「垂直聚落」，此前漏列）
    "叠墙聚落", "垂直聚落", "分叉走廊", "叠墙井院", "高耸厅堂", "圆形密室", "碗状空间",
    "龟裂白地", "扭曲树林", "停滞水域", "肋穹厅堂", "白地碑林",
    # 现有三幕 / 三 Boss
    "锈铁斗场", "余烬回廊", "永夜王座", "劫掠督军", "烈焰君王", "深渊领主",
    "锈铁斗场之主", "余烬回廊之主", "永夜王座之主",
    # C3 契约 10（C3 §4.2 / C4 §4.3）
    "薄暮", "丰饶", "贫困", "猎杀", "复苏", "重赏", "轻装", "增援", "偷闲", "贪利",
    # C3 新遗物 12（C3 §2）
    "弦音盒", "猎获袋", "砺石", "风铃", "鹰羽", "赤铜哨", "铜弦匣", "猎印钉", "回风匣",
    "守夜灯", "悬赏令残页", "备份弦",
    # C3 新事件 8（C3 §3：E13–E20）
    "井台绳结", "井底回音", "烛台余温", "铜环下的名字", "白地车辙", "碑背的刻痕",
    "无人收的灯", "池边的空舟",
    # C3 新卡 16（C3 §1.2）
    "猎印", "箭雨铭文", "追猎铭文", "续弦", "猎风", "踏风", "逆鳞", "穿云",
    "鹰眼", "回风铭文", "连珠", "长弦", "百步", "密雨", "守约", "积宝",
    # C3 游侠套件 / Boss P3 标题（C3 §7.2 / §8）
    "游侠", "剑士", "猎风长弓", "回风轻弩", "箭雨符文", "塌墙", "圣咏", "碑影",
    # C3-3 游侠解锁门槛（选职石台拒绝提示：觉醒·第二枚箭袋）
    "觉醒·第二枚箭袋",
)


def mask_proper_nouns(text: str, nouns: tuple[str, ...] = PROPER_NOUNS) -> str:
    """把白名单专名逐字替换为安全字（等长）：保留字数/span，只放行专名内部字根。"""
    if not text:
        return text
    for noun in sorted(set(nouns), key=len, reverse=True):
        if noun and noun in text:
            text = text.replace(noun, MASK_CHAR * len(noun))
    return text


def lint_text(profile: str, text: str) -> dict:
    """按档位 lint；叙事/碑文档先掩蔽白名单专名（C1 已决 2：textlint 规则不改）。"""
    probe = mask_proper_nouns(text) if profile in ("narrative", "stele") else text
    return textlint.lint(probe, kind=profile)


# ---- game.json 显式分类表（路径先归一化：索引 → [*]） -------------------------- #
NARRATIVE_PATTERNS = (
    r"title",
    r"acts\[\*\]\.(name|subtitle)",
    r"acts\[\*\]\.stages\.[^.]+\.name",
    r"acts\[\*\]\.stages\.[^.]+\.variants\[\*\]\.name",
    r"bestiary\.[^.]+\.name",
    r"bestiary\.[^.]+\.behaviors\[\*\]\.name",
    r"bosses\[\*\]\.(name|title|enrage\.announce)",
    r"bosses\[\*\]\.p3\.(title|announce)",
    r"cards\[\*\]\.name",
    r"classes\[\*\]\.(name|kit\[\*\]\.name)",
    # C3-1 游侠被动（远目）：名称归叙事档
    r"classes\[\*\]\.passive\.name",
    r"contracts\[\*\]\.name",
    r"behaviors\[\*\]\.name",
    # C4 图鉴条目：名称从来源块取，desc/source 进行叙事档（C4 §6.5）
    r"codex\.entries\[\*\]\.(desc|source)",
    r"events\[\*\]\.(name|text|options\[\*\]\.(label|result|result_fail))",
    r"stele\.(families\.[^.]+|messages\.[^.]+|title_format)",
    r"echo\.wanderer\.name",
    r"verb\.(messages\.[^.]+|verbs\.[^.]+\.(name|label))",
    r"confirm\.messages\.[^.]+",
    r"flip\.rooms\.[^.]+\.extra_texts\[\*\]\.lines\[\*\]",
    r"presence\.acts\.[^.]+\.name",
    r"presence\.acts\.[^.]+\.poses\[\*\]",
    r"word_altar\.effects\.[^.]+\.label",
    r"routes\.nodes\[\*\]\.name",
    r"relics\[\*\]\.name",
    r"synergies\[\*\]\.name",
    r"skills\[\*\]\.name",
)
UI_PATTERNS = (
    r"description",
    r"release_name",
    r"cards\[\*\]\.desc",
    r"relics\[\*\]\.desc",
    r"synergies\[\*\]\.desc",
    r"routes\.nodes\[\*\]\.(label|desc)",
    r"events\[\*\]\.options\[\*\]\.desc",
    r"classes\[\*\]\.kit\[\*\]\.lore\[\*\]",
    # C3-1 游侠被动说明 / 游侠技能说明 / 新词缀规则文本（界面档）
    r"classes\[\*\]\.passive\.desc",
    r"skills\[\*\]\.desc",
    r"affixes\.[^.]+\.(name|prefix|desc)",
    r"presence\.acts\.[^.]+\.(actionbar|spawn_line|prompt|soothe_ok|disturb|dismiss|vanish|none)",
    r"word_altar\.messages\.[^.]+",
    # C3 契约规则 / 行为描述（名称归叙事、规则/描述归界面，C3 D21）
    r"contracts\[\*\]\.(rule|desc)",
    r"behaviors\[\*\]\.desc",
    r"bestiary\.[^.]+\.behaviors\[\*\]\.desc",
    # C4 解锁树 / 每日（C4 §6.5：短文案归界面档）
    r"unlock\.nodes\[\*\]\.(effect_text|name)",
    r"daily\.boons\[\*\]\.(name|rule)",
    r"daily\.burdens\[\*\]\.(name|rule)",
)
_NARRATIVE_RE = tuple(re.compile("^" + p + "$") for p in NARRATIVE_PATTERNS)
_UI_RE = tuple(re.compile("^" + p + "$") for p in UI_PATTERNS)

# 文本 JSON 文件的显式分类：归一化路径 → 档位；未命中 → unclassified
_TOOL_JSON_RULES: dict[str, list[tuple[re.Pattern, str]]] = {
    "stele_pool.json": [
        (re.compile(r"^entries\[\*\]\.text$"), "stele"),
        (re.compile(r"^entries\[\*\]\.lines\[\*\]$"), "narrative"),
        # 生成注记 / 素材快照（非玩家展示）：仅风格档
        (re.compile(r"^entries\[\*\]\.(reachable_note|template_state|run_log\..+)$"), "ui"),
    ],
    "stele_echo.json": [(re.compile(r"^words\.[^.]+$"), "narrative")],
    "verb_texts.json": [
        (re.compile(r"^entries\[\*\]\.(first\[\*\]|text|repeat)$"), "narrative"),
        (re.compile(r"^verbs\.[^.]+$"), "narrative"),
    ],
    "confirm_words.json": [
        (re.compile(r"^clusters\[\*\]\.(word|words\[\*\]|words)$"), "narrative"),
    ],
    "flip_texts.json": [
        (re.compile(r"^texts\.[^.]+\[\*\]$"), "narrative"),
        (re.compile(r"^(title|note)$"), "ui"),
    ],
}
TOOL_JSON_NAMES = tuple(_TOOL_JSON_RULES)


def normalize_path(path: str) -> str:
    """把路径里的数字索引归一化成 [*]（acts.stages.1.name 保留数字键）。"""
    p = re.sub(r"\[\d+\]", "[*]", path)
    return re.sub(r"(?<=\.stages)\.\d+(?=\.)", ".N", p)


def classify_game_path(path: str) -> str | None:
    p = normalize_path(path)
    for rx in _NARRATIVE_RE:
        if rx.match(p):
            return "narrative"
    for rx in _UI_RE:
        if rx.match(p):
            return "ui"
    return None


def classify_tool_path(filename: str, path: str) -> str | None:
    p = normalize_path(path)
    for rx, profile in _TOOL_JSON_RULES[filename]:
        if rx.match(p):
            return profile
    return None


def _cjk_leaves(obj, prefix: str = ""):
    """产出 (path, text)：所有含 CJK 的字符串叶。"""
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from _cjk_leaves(v, f"{prefix}.{k}" if prefix else str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _cjk_leaves(v, f"{prefix}[{i}]")
    elif isinstance(obj, str) and CJK_RE.search(obj):
        yield prefix, obj


def _unescape_pack_text(raw: str) -> str:
    def repl(m: re.Match) -> str:
        c = m.group(1)
        return c if c in ('"', "\\") else "\\" + c

    return ESCAPE_RE.sub(repl, raw)


def _lint_report(profile: str, path: str, text: str, source: str, problems: list[dict]) -> dict:
    """对单个文本按档位 lint；违规写入 problems。返回 {"ok":..., "violations": n}。"""
    result = lint_text(profile, text)
    for v in result["violations"]:
        problems.append({
            "source": source,
            "path": path,
            "profile": profile,
            "rule": v["rule"],
            "detail": v["detail"],
            "text": text,
            "span": list(v["span"]) if v.get("span") else None,
        })
    return {"violations": len(result["violations"]), "ok": result["ok"]}


def _scan_sources(root: Path, problems: list[dict], sources: dict, counts: dict) -> None:
    """扫描 game.json + 5 个文本 JSON。"""
    game_path = root / "game.json"
    game = None
    if not game_path.is_file():
        problems.append({"source": "game.json", "path": "(file)", "profile": "-", "rule": "missing_file",
                         "detail": f"找不到 {game_path}", "text": "", "span": None})
    else:
        game = json.loads(game_path.read_text(encoding="utf-8"))
    stat = {"stele": 0, "narrative": 0, "ui": 0, "unclassified": 0, "problems": 0}
    for path, text in _cjk_leaves(game if game is not None else {}):
        profile = classify_game_path(path)
        if profile is None:
            stat["unclassified"] += 1
            problems.append({"source": "game.json", "path": path, "profile": "-", "rule": "unclassified",
                             "detail": "未分类的 CJK 文本叶——请在 lint_corpus.py 的分类表里归档",
                             "text": text, "span": None})
            continue
        stat[profile] += 1
        before = len(problems)
        _lint_report(profile, path, text, "game.json", problems)
        stat["problems"] += len(problems) - before
    sources["game.json"] = stat
    for key in ("stele", "narrative", "ui", "unclassified"):
        counts[key] += stat[key]

    for fn in TOOL_JSON_NAMES:
        fp = root / "tools" / fn
        stat = {"stele": 0, "narrative": 0, "ui": 0, "unclassified": 0, "problems": 0}
        if not fp.is_file():
            problems.append({"source": fn, "path": "(file)", "profile": "-", "rule": "missing_file",
                             "detail": f"找不到 {fp}", "text": "", "span": None})
            sources[fn] = stat
            continue
        data = json.loads(fp.read_text(encoding="utf-8"))
        for path, text in _cjk_leaves(data):
            profile = classify_tool_path(fn, path)
            if profile is None:
                stat["unclassified"] += 1
                problems.append({"source": fn, "path": path, "profile": "-", "rule": "unclassified",
                                 "detail": "未分类的 CJK 文本叶——请在 lint_corpus.py 的分类表里归档",
                                 "text": text, "span": None})
                continue
            stat[profile] += 1
            before = len(problems)
            _lint_report(profile, path, text, fn, problems)
            stat["problems"] += len(problems) - before
        sources[fn] = stat
        for key in ("stele", "narrative", "ui", "unclassified"):
            counts[key] += stat[key]


def _scan_pack(pack_root: Path, problems: list[dict], counts: dict) -> None:
    """扫描生成包 mcfunction 里的所有 `"text":"…"` 组件（ui 档：仅 4 条修辞/说教规则）。"""
    fn_dir = pack_root / "data" / "abyss" / "functions"
    if not fn_dir.is_dir():
        problems.append({"source": "pack", "path": str(fn_dir), "profile": "-", "rule": "pack_missing",
                         "detail": "生成包函数目录不存在——先跑 tools/build.py 或 --no-pack",
                         "text": "", "span": None})
        return
    seen: dict[str, str] = {}
    occurrences = 0
    files = 0
    for f in sorted(fn_dir.rglob("*.mcfunction")):
        files += 1
        raw = f.read_text(encoding="utf-8", errors="replace")
        if '"text"' not in raw:
            continue
        for m in PACK_TEXT_RE.finditer(raw):
            t = _unescape_pack_text(m.group(1))
            if not CJK_RE.search(t):
                continue
            occurrences += 1
            if t not in seen:
                seen[t] = str(f.relative_to(pack_root)).replace("\\", "/")
    for t, src in seen.items():
        result = textlint.lint_style(t)
        for v in result["violations"]:
            problems.append({"source": "pack", "path": src, "profile": "ui", "rule": v["rule"],
                             "detail": v["detail"], "text": t,
                             "span": list(v["span"]) if v.get("span") else None})
    counts["pack_files"] = files
    counts["pack_components"] = len(seen)
    counts["pack_occurrences"] = occurrences


def lint_corpus(root: Path | str = ROOT, pack_root: Path | str | None = None,
                include_pack: bool = True) -> dict:
    """全量文本 lint。返回报告 dict（见模块 docstring / 测试）。"""
    root = Path(root)
    pack_root = Path(pack_root) if pack_root is not None else root / "pack"
    problems: list[dict] = []
    sources: dict[str, dict] = {}
    counts = {"texts": 0, "stele": 0, "narrative": 0, "ui": 0, "unclassified": 0,
              "violations": 0, "pack_files": 0, "pack_components": 0, "pack_occurrences": 0}
    _scan_sources(root, problems, sources, counts)
    counts["texts"] = counts["stele"] + counts["narrative"] + counts["ui"]
    if include_pack:
        _scan_pack(pack_root, problems, counts)
    counts["violations"] = sum(1 for p in problems if p["rule"] not in ("unclassified", "pack_missing", "missing_file"))
    counts["problems"] = len(problems)
    return {"ok": not problems, "problems": problems, "counts": counts, "sources": sources}


def format_report(report: dict, root: Path, quiet: bool = False) -> str:
    lines: list[str] = []
    c = report["counts"]
    if not quiet:
        lines.append(f"lint_corpus root={root}")
        for src, st in report["sources"].items():
            lines.append(
                f"  {src:<22} stele={st['stele']:<3} narrative={st['narrative']:<3} ui={st['ui']:<3} "
                f"unclassified={st['unclassified']:<2} problems={st['problems']}")
        if c["pack_files"]:
            lines.append(f"  {'pack/*.mcfunction':<22} files={c['pack_files']} components={c['pack_components']} "
                         f"occurrences={c['pack_occurrences']} (ui)")
        for p in report["problems"]:
            lines.append(f"  FAIL {p['source']} :: {p['path']} [{p['profile']}/{p['rule']}] {p['detail']}")
            if p.get("text"):
                lines.append(f"       text: {p['text']}")
    status = "OK" if report["ok"] else "FAIL"
    lines.append(f"[{status}] texts={c['texts']} (stele={c['stele']} narrative={c['narrative']} ui={c['ui']}) "
                 f"violations={c['violations']} unclassified={c['unclassified']} problems={c['problems']} "
                 f"pack_components={c['pack_components']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="悬赏深渊 V4 全量文本 lint（B7）：stele/narrative/ui 三档 + 包组件扫描")
    ap.add_argument("--json", action="store_true", help="输出机器可读 JSON")
    ap.add_argument("--quiet", action="store_true", help="只输出汇总行")
    ap.add_argument("--no-pack", action="store_true", help="跳过生成包组件扫描（未 build 时用）")
    ap.add_argument("--root", type=Path, default=ROOT, help="bounty-abyss 项目根（含 game.json/tools）")
    ap.add_argument("--pack-root", type=Path, default=None, help="生成包目录（默认 <root>/pack）")
    args = ap.parse_args(argv)
    report = lint_corpus(args.root, pack_root=args.pack_root, include_pack=not args.no_pack)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(format_report(report, args.root, quiet=args.quiet))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
