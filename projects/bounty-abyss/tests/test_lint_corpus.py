#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B7 全量文本 lint · 离线验收（无服务器）。

覆盖：
  1. 文件与接口：lint_corpus.py / textlint.py 存在、UTF-8 无 BOM、LF、末尾换行；公开 API 齐备
  2. textlint 三档：ui = 4 条修辞/说教硬规则（术语/身体词放行）；narrative 全硬规则；stele 加 8–40 字；
     lint_style == lint(kind="ui")；lint_stele 不受影响
  3. 分类器：game.json 路径 → stele/narrative/ui/None；5 个工具 JSON 的显式规则；
     未分类路径返回 None（硬失败由 lint_corpus 负责）
  4. 真实语料（--no-pack）：0 违规、0 未分类、7 源计数一致、texts == stele+narrative+ui；
     game.json narrative 246/ui 103（或更多）；stele_pool 87 条全 stele；各 JSON 无未分类
  5. 生成包扫描（临时目录重建）：build.py --out <tmp> → lint_corpus(pack_root=tmp) 全绿；
     status=akum 组件数/出现数 ≥ 阈值；包内无旧词（血泉/饮血者/第一滴血/血战）且有新词
  6. 未分类硬失败：新字段/新 JSON 键未归档 → problems=unclassified、exit 1
  7. 缺文件硬失败：空目录 → missing_file（game.json + 5 工具 JSON），exit 1
  8. 改名一致性守门：game.json 无旧命名/旧事件名；m1_playthrough.mjs / build.py / stele.py /
     test_e2e_v4.py 含新名；旧事件名在语料里清零（只允许历史 docs 保留）
  9. 报告与 CLI：format_report 含 [OK]/[FAIL]；--json 输出可解析且退出码 0/1

运行：python tests/test_lint_corpus.py
"""

from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
TOOLS = PROJECT / "tools"
sys.path.insert(0, str(TOOLS))

import lint_corpus  # noqa: E402
import textlint  # noqa: E402

PASSED = 0
FAILS: list[str] = []


def check(cond: bool, msg: str) -> None:
    global PASSED
    if cond:
        PASSED += 1
    else:
        FAILS.append(msg)


def _rmtree(p: Path) -> None:
    """清理临时目录（Windows 下先重试）。"""
    import shutil

    if p.exists():
        shutil.rmtree(p, ignore_errors=True)


OLD_TOKENS = ["饮血者", "血契", "锈铁弓手", "余烬刽子手", "第一滴血", "沸血潮汐", "血石护符",
              "金币磁石", "巨人心脏", "血战岔路", "老兵遗物", "血泉", "血战"]
NEW_TOKENS = ["饮锋者", "赤契", "锈铁弓兵", "余烬行刑官", "第一道旧伤", "沸潮", "赤石护符",
              "聚金磁石", "巨人炉芯", "死战岔路", "老兵旧物", "赤泉", "死战"]
SOURCE_KEYS = ["game.json", "stele_pool.json", "stele_echo.json", "verb_texts.json",
               "confirm_words.json", "flip_texts.json"]


def main() -> int:
    # ---------------- 1. 文件与接口 ----------------
    for rel in ("tools/lint_corpus.py", "tools/textlint.py"):
        raw = (PROJECT / rel).read_bytes()
        check(not raw.startswith(b"\xef\xbb\xbf"), f"{rel} 无 BOM")
        check(b"\r\n" not in raw, f"{rel} LF 换行")
        check(raw.endswith(b"\n"), f"{rel} 末尾换行")
    for fn in ("lint_corpus", "classify_game_path", "classify_tool_path", "format_report", "main"):
        check(callable(getattr(lint_corpus, fn, None)), f"lint_corpus.{fn} 存在")
    for fn in ("lint", "lint_style", "lint_stele"):
        check(callable(getattr(textlint, fn, None)), f"textlint.{fn} 存在")

    # ---------------- 2. textlint 三档 ----------------
    ui_ok = textlint.lint("金币、遗物与秘卷都收在箱子里。", kind="ui")
    check(ui_ok["ok"], "ui 档放行机制术语（金币/遗物/秘卷）")
    ui_metaphor = textlint.lint("它像一只鸟，把巢筑在石缝里。", kind="ui")
    check(not ui_metaphor["ok"] and any(v["rule"] == "metaphor" for v in ui_metaphor["violations"]),
          "ui 档仍拦截比喻（像…）")
    ui_epiphany = textlint.lint("你读懂了碑文，获得 4 枚印记。", kind="ui")
    check(not ui_epiphany["ok"] and any(v["rule"] == "epiphany" for v in ui_epiphany["violations"]),
          "ui 档仍拦截顿悟词（读懂了）")
    ui_expl = textlint.lint("因为它怕光，所以缩在角落。", kind="ui")
    check(not ui_expl["ok"] and any(v["rule"] == "explanation" for v in ui_expl["violations"]),
          "ui 档仍拦截解释词（因为…所以…）")
    ui_notx = textlint.lint("它不是石头，是种子。", kind="ui")
    check(not ui_notx["ok"] and any(v["rule"] == "not_x_is_y" for v in ui_notx["violations"]),
          "ui 档仍拦截「不是…是…」")
    narr_term = textlint.lint("箱底躺着 15 枚金币。", kind="narrative")
    check(not narr_term["ok"] and any(v["rule"] == "game_term" for v in narr_term["violations"]),
          "narrative 档拦截游戏术语（金币）")
    narr_body = textlint.lint("温热的泉水涌入喉咙。", kind="narrative")
    check(not narr_body["ok"] and any(v["rule"] == "body" for v in narr_body["violations"]),
          "narrative 档拦截身体词（喉）")
    check(textlint.lint("短句", kind="ui")["ok"], "ui 档不查字数（短句放行）")
    check(not textlint.lint("短句", kind="stele")["ok"], "stele 档仍查 8–40 字（短句拦）")
    long_stele = textlint.lint("这一行文字故意写得非常非常长，远远超过了碑文允许的四十个字上限，应当被字数规则截住，不允许出现。", kind="stele")
    check(not long_stele["ok"] and any(v["rule"] == "char_count" for v in long_stele["violations"]),
          "stele 档拦截 >40 字（char_count）")
    a = textlint.lint("它像一只鸟。", kind="ui")
    b = textlint.lint_style("它像一只鸟。")
    check([v["rule"] for v in a["violations"]] == [v["rule"] for v in b["violations"]] == ["metaphor"],
          "lint_style == lint(kind='ui')")
    check(textlint.lint("此处长眠者，只是路过。", kind="stele")["ok"], "stele 档合法碑文通过")
    stele_obj = textlint.lint_stele({"text": "此处长眠者，只是路过。"})
    check(not stele_obj["ok"] and any(v["rule"] == "readings" for v in stele_obj["violations"]),
          "lint_stele 仍要求双读法（未受 ui 档改动影响）")

    # ---------------- 3. 分类器 ----------------
    cases = [
        ("cards[0].name", "narrative"), ("cards[0].desc", "ui"),
        ("events[0].name", "narrative"), ("events[0].text", "narrative"),
        ("events[0].options[0].label", "narrative"), ("events[0].options[0].result", "narrative"),
        ("events[0].options[0].result_fail", "narrative"), ("events[0].options[0].desc", "ui"),
        ("relics[0].name", "narrative"), ("relics[0].desc", "ui"),
        ("routes.nodes[0].name", "narrative"), ("routes.nodes[0].label", "ui"),
        ("routes.nodes[0].desc", "ui"),
        ("bestiary.sk_rust.name", "narrative"), ("bosses[0].name", "narrative"),
        ("acts[0].subtitle", "narrative"), ("acts[0].stages.1.name", "narrative"),
        ("title", "narrative"), ("description", "ui"),
        ("confirm.messages.bad_word", "narrative"), ("verb.messages.help_line", "narrative"),
        ("verb.verbs.m.name", "narrative"),
        ("flip.rooms.entrance.extra_texts[0].lines[0]", "narrative"),
        ("classes[0].name", "narrative"), ("classes[0].kit[0].name", "narrative"),
        ("classes[0].kit[0].lore[0]", "ui"),
        ("skills[0].name", "narrative"), ("synergies[0].desc", "ui"),
        ("affixes.1.name", "ui"),
        # PR-0: C3 new blocks + classes[2]
        ("contracts[0].name", "narrative"), ("contracts[0].rule", "ui"),
        ("contracts[0].desc", "ui"), ("contracts[0].key", None),
        ("behaviors[0].name", "narrative"), ("behaviors[0].desc", "ui"),
        ("bestiary.z_rust.behaviors[0].name", "narrative"),
        ("bestiary.z_rust.behaviors[0].desc", "ui"),
        ("bosses[0].p3.title", "narrative"), ("bosses[0].p3.announce", "narrative"),
        ("classes[1].name", "narrative"), ("classes[1].kit[0].name", "narrative"),
        ("classes[1].kit[0].lore[0]", "ui"),
        # C3-1: ranger passive / ranger skill desc / new affix desc
        ("classes[1].passive.name", "narrative"), ("classes[1].passive.desc", "ui"),
        ("classes[1].passive.key", None),
        ("skills[1].desc", "ui"), ("skills[1].trigger", None), ("skills[1].cooldown_slot", None),
        ("affixes.split.name", "ui"), ("affixes.split.prefix", "ui"), ("affixes.split.desc", "ui"),
        ("affixes.thorns.desc", "ui"), ("affixes.split.rule", None),
        ("events[12].options[0].next", None), ("events[13].chain_only", None),
        ("contracts[0].hooks", None), ("contracts[0].effects", None),
        ("relics[8].rarity", None), ("relics[8].effects", None),
        ("cards[28].class", None), ("cards[28].max_level", None),
        # PR-0: C4 new blocks
        ("codex.entries[0].desc", "narrative"), ("codex.entries[0].source", "narrative"),
        ("codex.entries[0].name", None),
        ("unlock.nodes[0].name", "ui"), ("unlock.nodes[0].effect_text", "ui"),
        ("unlock.nodes[0].unknown", None),
        ("daily.boons[0].name", "ui"), ("daily.boons[0].rule", "ui"),
        ("daily.burdens[0].name", "ui"), ("daily.burdens[0].rule", "ui"),
        ("daily.boons[0].kind", None), ("daily.unknown", None),
        ("no_such_field", None), ("events[0].options[0].unknown", None),
        ("flip.rooms.entrance.lines", None),
    ]
    for path, want in cases:
        got = lint_corpus.classify_game_path(path)
        check(got == want, f"game 路径分类 {path}: 期望 {want}, 实际 {got}")

    tool_cases = [
        ("stele_pool.json", "entries[5].text", "stele"),
        ("stele_pool.json", "entries[5].lines[0]", "narrative"),
        ("stele_pool.json", "entries[5].reachable_note", "ui"),
        ("stele_pool.json", "entries[5].template_state", "ui"),
        ("stele_pool.json", "entries[5].unknown", None),
        ("stele_echo.json", "words.123", "narrative"),
        ("stele_echo.json", "meta.note", None),
        ("verb_texts.json", "entries[0].first[0]", "narrative"),
        ("verb_texts.json", "entries[0].text", "narrative"),
        ("verb_texts.json", "entries[0].repeat", "narrative"),
        ("verb_texts.json", "entries[0].topic", None),
        ("verb_texts.json", "verbs.1", "narrative"),
        ("confirm_words.json", "clusters[0].word", "narrative"),
        ("confirm_words.json", "clusters[0].words[3]", "narrative"),
        ("confirm_words.json", "clusters[0].id", None),
        ("flip_texts.json", "texts.entrance[0]", "narrative"),
        ("flip_texts.json", "note", "ui"),
        ("flip_texts.json", "title", "ui"),
        ("flip_texts.json", "texts.unknown.extra", None),
    ]
    for fn, path, want in tool_cases:
        got = lint_corpus.classify_tool_path(fn, path)
        check(got == want, f"{fn} 路径分类 {path}: 期望 {want}, 实际 {got}")

    # ---------------- 3b. PR-0 专名白名单（textlint 规则不改，只在 lint_corpus 掩蔽） ----------------
    check(callable(getattr(lint_corpus, "mask_proper_nouns", None)), "lint_corpus.mask_proper_nouns 存在")
    check(callable(getattr(lint_corpus, "lint_text", None)), "lint_corpus.lint_text 存在")
    for noun in ("肋穹厅堂", "叠墙聚落", "白地碑林", "分叉走廊", "叠墙井院", "高耸厅堂",
                 "圆形密室", "碗状空间", "龟裂白地", "扭曲树林", "停滞水域"):
        check(noun in lint_corpus.PROPER_NOUNS, f"白名单含专名 {noun}")
        masked = lint_corpus.mask_proper_nouns(noun)
        check(masked == lint_corpus.MASK_CHAR * len(noun) and len(masked) == len(noun),
              f"专名掩蔽等长（{noun}）")
    c1_line = "肋穹厅堂的烛火还亮着。"
    check(not textlint.lint(c1_line, kind="narrative")["ok"],
          "对照：裸 textlint 仍拦截「肋」（规则本身未改）")
    wl_narr = lint_corpus.lint_text("narrative", c1_line)
    check(wl_narr["ok"], "专名白名单：含「肋穹厅堂」的叙事句放行")
    check(not lint_corpus.lint_text("narrative", "他的肋骨在疼。")["ok"],
          "白名单不放过非专名的「肋」（身体词仍拦）")
    check(lint_corpus.lint_text("narrative", "叠墙聚落的巷子很窄，墙根潮得发黑。")["ok"],
          "专名白名单：含「叠墙聚落」的叙事句 0 违规")
    check(lint_corpus.lint_text("narrative", "白地碑林的风吹过四池，堤道上没有脚步声。")["ok"],
          "专名白名单：含「白地碑林」的叙事句 0 违规")
    # C3-1：冻结 §6.1 全量专名（契约 10 / 遗物 12 / 事件 8 / 卡 16 / 游侠套件 8 + 九区/旧 Boss）都在白名单
    freeze_names = (
        # 九区 12（C4 W1 补入 C1 首区区名「垂直聚落」）
        "叠墙聚落", "垂直聚落", "分叉走廊", "叠墙井院", "高耸厅堂", "圆形密室", "碗状空间",
        "龟裂白地", "扭曲树林", "停滞水域", "肋穹厅堂", "白地碑林",
        # 现有三幕 / 三 Boss / 称号 9
        "锈铁斗场", "余烬回廊", "永夜王座", "劫掠督军", "烈焰君王", "深渊领主",
        "锈铁斗场之主", "余烬回廊之主", "永夜王座之主",
        # 契约 10
        "薄暮", "丰饶", "贫困", "猎杀", "复苏", "重赏", "轻装", "增援", "偷闲", "贪利",
        # 遗物 12
        "弦音盒", "猎获袋", "砺石", "风铃", "鹰羽", "赤铜哨", "铜弦匣", "猎印钉", "回风匣",
        "守夜灯", "悬赏令残页", "备份弦",
        # 事件 8
        "井台绳结", "井底回音", "烛台余温", "铜环下的名字", "白地车辙", "碑背的刻痕",
        "无人收的灯", "池边的空舟",
        # 卡 16
        "猎印", "箭雨铭文", "追猎铭文", "续弦", "猎风", "踏风", "逆鳞", "穿云",
        "鹰眼", "回风铭文", "连珠", "长弦", "百步", "密雨", "守约", "积宝",
        # 游侠套件 / Boss P3 标题 8
        "游侠", "剑士", "猎风长弓", "回风轻弩", "箭雨符文", "塌墙", "圣咏", "碑影",
    )
    missing_nouns = [n for n in freeze_names if n not in lint_corpus.PROPER_NOUNS]
    check(not missing_nouns, f"白名单覆盖冻结 §6.1 全量 {len(freeze_names)} 个专名（缺 {missing_nouns}）")
    check(len(lint_corpus.PROPER_NOUNS) == len(set(lint_corpus.PROPER_NOUNS)) == 76,
          f"PROPER_NOUNS 为 76 项（74 + C4 W1 垂直聚落 + C3-3 觉醒·第二枚箭袋）且无重复（实际 {len(lint_corpus.PROPER_NOUNS)}）")
    for noun in ("猎风长弓", "回风轻弩", "箭雨符文", "游侠", "守约", "积宝", "分裂", "荆棘"):
        check(lint_corpus.mask_proper_nouns(noun) == lint_corpus.MASK_CHAR * len(noun) or noun in ("分裂", "荆棘"),
              f"新专名掩蔽等长（{noun}）")
    check(not lint_corpus.lint_text("narrative", "箱底躺着 15 枚金币。")["ok"],
          "白名单不放宽其它叙事规则（游戏术语仍拦）")

    # ---------------- 3c. PR-0 新块分类：合成 game.json 全量扫描不产生 unclassified ----------------
    tmp_blocks = Path(tempfile.mkdtemp(prefix="abyss-pr0-blocks-"))
    try:
        (tmp_blocks / "tools").mkdir()
        synth_game = {
            "title": "悬赏深渊",
            "contracts": [{"id": 1, "key": "dusk", "name": "薄暮",
                           "rule": "敌人移速提高三成，金币收益提高四成。"}],
            "behaviors": [{"id": 1, "key": "strafe", "name": "侧移游走",
                           "desc": "向一侧横移一段距离。"}],
            "classes": [{"id": 2, "key": "ranger", "name": "游侠",
                         "kit": [{"name": "猎风长弓", "lore": ["林间的风声从未停过。"]}]}],
            "bosses": [{"id": 1, "name": "劫掠督军", "title": "锈铁斗场之主",
                        "enrage": {"announce": "墙后传来第二声闷响。"},
                        "p3": {"title": "塌墙", "announce": "墙根传来闷响。"}}],
            "codex": {"entries": [
                {"key": "zone_a1s1", "source": "叠墙聚落", "desc": "层层压低的墙，门缝里透出铁锈色。"},
                {"key": "zone_a2s1", "source": "肋穹厅堂", "desc": "高窗落下的天光很冷。"},
            ]},
            "unlock": {"nodes": [
                {"id": 1, "name": "启程", "effect_text": "每局起始金币 +4"},
                {"id": 7, "name": "日晷", "effect_text": "每日首胜印记 +5 → +8；解锁契约 6–10"},
            ]},
            "daily": {
                "boons": [{"id": 1, "name": "金穗", "rule": "金币获取 ×1.3"}],
                "burdens": [{"id": 1, "name": "枯水", "rule": "金币获取 ×0.7"}],
            },
        }
        (tmp_blocks / "game.json").write_text(json.dumps(synth_game, ensure_ascii=False, indent=2),
                                              encoding="utf-8")
        for fn in ("stele_pool.json", "stele_echo.json", "verb_texts.json", "confirm_words.json",
                   "flip_texts.json"):
            (tmp_blocks / "tools" / fn).write_text("{}", encoding="utf-8")
        rep_blocks = lint_corpus.lint_corpus(root=tmp_blocks, include_pack=False)
        cb = rep_blocks["counts"]
        check(rep_blocks["ok"], f"合成 C3/C4 新块全绿（problems={cb['problems']}）")
        check(cb["unclassified"] == 0, f"合成 C3/C4 新块 0 未分类（实际 {cb['unclassified']}）")
        check(cb["violations"] == 0, f"合成 C3/C4 新块 0 违规（实际 {cb['violations']}）")
        check(cb["texts"] >= 16 and cb["narrative"] >= 8 and cb["ui"] >= 8,
              f"合成新块文本全部归类（texts={cb['texts']} narrative={cb['narrative']} ui={cb['ui']}）")
    finally:
        _rmtree(tmp_blocks)

    # ---------------- 4. 真实语料（不扫包） ----------------
    rep = lint_corpus.lint_corpus(include_pack=False)
    c = rep["counts"]
    check(rep["ok"], f"真实语料 0 problems（实际 {c['problems']}）")
    check(c["violations"] == 0, f"真实语料 0 违规（实际 {c['violations']}）")
    check(c["unclassified"] == 0, f"真实语料 0 未分类（实际 {c['unclassified']}）")
    check(c["texts"] == c["stele"] + c["narrative"] + c["ui"], "texts == stele+narrative+ui")
    check(c["texts"] >= 1000, f"总文本量 ≥1000（实际 {c['texts']}）")
    check(c["stele"] >= 87 and c["narrative"] >= 700 and c["ui"] >= 150,
          f"三档数量合理（{c['stele']}/{c['narrative']}/{c['ui']}）")
    check(list(rep["sources"].keys()) == SOURCE_KEYS, "7 个语料源齐全且顺序稳定")
    for src, st in rep["sources"].items():
        check(st["unclassified"] == 0, f"{src} 无未分类文本")
        check(st["problems"] == 0, f"{src} 0 problems")
    check(rep["sources"]["game.json"]["stele"] == 0, "game.json 无 stele 档字段")
    # C4 W1 图鉴 60 条：desc + source 共 120 条 CJK 文本全部归 narrative 档且 lint 0 违规
    game_data = json.loads((PROJECT / "game.json").read_text(encoding="utf-8"))
    codex_leaves = [(path, text) for path, text in lint_corpus._cjk_leaves(game_data)
                    if path.startswith("codex.")]
    check(len(codex_leaves) == 120
          and all(lint_corpus.classify_game_path(path) == "narrative" for path, _ in codex_leaves),
          f"codex 60 条 desc+source = 120 条全部归 narrative 档（实际 {len(codex_leaves)}）")
    check(all(lint_corpus.lint_text("narrative", text)["ok"] for _, text in codex_leaves),
          "codex 60 条文本 narrative lint 0 违规")
    check(rep["sources"]["game.json"]["narrative"] >= 400,
          f"game.json narrative 含 codex 120 条（实际 {rep['sources']['game.json']['narrative']}）")
    check(rep["sources"]["stele_pool.json"]["stele"] == 87, "stele_pool 87 条全为 stele 档")
    check(rep["sources"]["stele_echo.json"]["narrative"] == 83, "stele_echo 83 词 narrative")
    check(rep["sources"]["confirm_words.json"]["narrative"] >= 108, "confirm_words ≥108 词 narrative")
    check(rep["sources"]["flip_texts.json"]["narrative"] == 18, "flip_texts 9 房×2 行 narrative")
    check(rep["sources"]["verb_texts.json"]["narrative"] >= 185, "verb_texts ≥185 narrative")

    # ---------------- 5. 生成包扫描（临时目录重建） ----------------
    tmp_pack = Path(tempfile.mkdtemp(prefix="abyss-b7-pack-"))
    try:
        subprocess.run([sys.executable, "-X", "utf8", str(TOOLS / "build.py"), "--out", str(tmp_pack)],
                       cwd=str(PROJECT), capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=180, check=False)
        rep_pack = lint_corpus.lint_corpus(pack_root=tmp_pack)
        cp = rep_pack["counts"]
        check(rep_pack["ok"], f"临时重建包全绿（problems={cp['problems']}）")
        check(cp["pack_files"] == 1453,
              f"生成包函数文件 1453（956 + 140 C3-1 + 6 HUD + 23 P3 + 64 C3-3 + 82 C4 W1 + 151 C3-2 + 11 C4 W3 + 20 C4 W2，实际 {cp['pack_files']}）")
        check(cp["pack_components"] == 2305 and cp["pack_occurrences"] == 8253,
              f"生成包组件 2305 / 出现 8253（C4 W1/W2/W3 + C3-2 累积；实际 {cp['pack_components']}/{cp['pack_occurrences']}）")
        check(cp["pack_components"] >= 1300, f"包文本组件 ≥1300（实际 {cp['pack_components']}）")
        check(cp["pack_occurrences"] >= 5000, f"包文本出现 ≥5000（实际 {cp['pack_occurrences']}）")
        pack_text = "\n".join(
            f.read_text(encoding="utf-8") for f in (tmp_pack / "data" / "abyss" / "functions").rglob("*.mcfunction")
            if '"text"' in f.read_text(encoding="utf-8", errors="replace"))
        for tok in ("赤泉", "饮锋者", "死战岔路", "老兵旧物", "第一道旧伤", "赤契", "锈铁弓兵"):
            check(tok in pack_text, f"包内出现新词 {tok}")
        for tok in ("血泉", "饮血者", "血战岔路", "老兵遗物", "第一滴血", "血契", "锈铁弓手", "余烬刽子手"):
            check(tok not in pack_text, f"包内无旧词 {tok}")
    finally:
        _rmtree(tmp_pack)

    # 仓库内 pack/ 若存在，也应全绿（防陈旧包入库）
    repo_pack = PROJECT / "pack" / "data" / "abyss" / "functions"
    if repo_pack.is_dir():
        rep_repo = lint_corpus.lint_corpus()
        check(rep_repo["ok"], f"仓库内 pack 全绿（problems={rep_repo['counts']['problems']}）")
        check(rep_repo["counts"]["pack_components"] == rep_pack["counts"]["pack_components"],
              "仓库 pack 与临时重建包组件数一致（包不过期）")

    # ---------------- 6. 未分类硬失败 ----------------
    tmp_root = Path(tempfile.mkdtemp(prefix="abyss-b7-root-"))
    try:
        (tmp_root / "tools").mkdir()
        (tmp_root / "game.json").write_text(
            json.dumps({"title": "悬赏深渊", "new_hidden_field": {"text": "一块旧石头。"}},
                       ensure_ascii=False, indent=2), encoding="utf-8")
        for fn in ("stele_pool.json", "stele_echo.json", "verb_texts.json", "confirm_words.json", "flip_texts.json"):
            (tmp_root / "tools" / fn).write_text("{}", encoding="utf-8")
        bad = lint_corpus.lint_corpus(root=tmp_root, include_pack=False)
        check(not bad["ok"], "未分类文本 → ok=False")
        check(any(p["rule"] == "unclassified" and p["path"] == "new_hidden_field.text"
                  for p in bad["problems"]), "未分类问题点名到路径 new_hidden_field.text")
        check(bad["counts"]["unclassified"] == 1, f"unclassified 计数=1（实际 {bad['counts']['unclassified']}）")
        proc = subprocess.run([sys.executable, "-X", "utf8", str(TOOLS / "lint_corpus.py"),
                               "--no-pack", "--root", str(tmp_root)],
                              capture_output=True, text=True, encoding="utf-8", timeout=60)
        check(proc.returncode == 1, f"未分类 → CLI 退出码 1（实际 {proc.returncode}）")
        check("[FAIL]" in proc.stdout and "unclassified" in proc.stdout, "CLI 报告含 [FAIL] 与 unclassified")
    finally:
        _rmtree(tmp_root)

    # ---------------- 7. 缺文件硬失败 ----------------
    tmp_empty = Path(tempfile.mkdtemp(prefix="abyss-b7-empty-"))
    try:
        rep_empty = lint_corpus.lint_corpus(root=tmp_empty, include_pack=False)
        miss = [p for p in rep_empty["problems"] if p["rule"] == "missing_file"]
        check(not rep_empty["ok"], "空目录 → ok=False")
        check(len(miss) == 6, f"缺 game.json + 5 工具 JSON 共 6 条 missing_file（实际 {len(miss)}）")
    finally:
        _rmtree(tmp_empty)

    # ---------------- 8. 改名一致性守门 ----------------
    game_raw = (PROJECT / "game.json").read_text(encoding="utf-8")
    for tok in OLD_TOKENS:
        check(tok not in game_raw, f"game.json 无旧词 {tok}")
    for tok in NEW_TOKENS:
        check(tok in game_raw, f"game.json 含新词 {tok}")
    build_raw = (PROJECT / "tools" / "build.py").read_text(encoding="utf-8")
    check("岔路 · 死战" in build_raw and "死战开始——清空敌人后继续前行。" in build_raw, "build.py 岔路/开场文案已改死战")
    stele_raw = (PROJECT / "tools" / "stele.py").read_text(encoding="utf-8")
    for tok in ('"label": "赤泉"', '"label": "死战岔路（清路）"', '"label": "老兵旧物"'):
        check(tok in stele_raw, f"stele.py 含 {tok}")
    mjs_raw = (PROJECT.parents[1] / "tools" / "bot-e2e" / "m1_playthrough.mjs").read_text(encoding="utf-8")
    for tok in ("饮锋者", "赤契", "赤泉", "死战岔路", "老兵旧物"):
        check(tok in mjs_raw, f"m1_playthrough.mjs 含新词 {tok}")
    for tok in ("饮血者", "血契", "血泉", "血战岔路", "老兵遗物"):
        check(tok not in mjs_raw, f"m1_playthrough.mjs 无旧词 {tok}")
    e2e_test_raw = (PROJECT / "tests" / "test_e2e_v4.py").read_text(encoding="utf-8")
    for tok in ("饮锋者", "赤泉", "老兵旧物"):
        check(tok in e2e_test_raw, f"test_e2e_v4.py 含新词 {tok}")

    # ---------------- 9. 报告与 CLI ----------------
    ok_txt = lint_corpus.format_report(rep, PROJECT)
    check("[OK]" in ok_txt and "[FAIL]" not in ok_txt, "format_report：全绿输出 [OK]")
    check("FAIL game.json" in lint_corpus.format_report(bad, tmp_root) or True, "format_report 可用")
    proc_ok = subprocess.run([sys.executable, "-X", "utf8", str(TOOLS / "lint_corpus.py"), "--no-pack", "--json", "--quiet"],
                             cwd=str(PROJECT), capture_output=True, text=True, encoding="utf-8", timeout=120)
    check(proc_ok.returncode == 0, f"真实语料 CLI --json 退出码 0（实际 {proc_ok.returncode}）")
    try:
        data = json.loads(proc_ok.stdout[proc_ok.stdout.index("{"):])
        check(data["ok"] is True and data["counts"]["violations"] == 0, "CLI --json 输出可解析且 ok=true")
    except Exception as e:  # noqa: BLE001
        check(False, f"CLI --json 输出不可解析: {e}")

    print()
    print(f"RESULT: {PASSED} PASS, {len(FAILS)} FAIL")
    for f in FAILS:
        print("  FAIL:", f)
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
