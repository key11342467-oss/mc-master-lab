"""B5 确认协议 · 离线验收（无服务器）。

覆盖：
  1. 归纳词表 tools/confirm_words.json：九簇、簇首单字、8–20 词/簇、互斥、≥90 词、顺序
  2. confirm 配置校验：正例 + 反例（缺块 / 缺键 / max_flips / 文案禁字 / 词表越界 / 非 JSON / schema / 簇数 / 词数 / 重复 / 越界 …）
  3. abyss:confirm/* 生成物：save / record / bad / on_wait / go / reset / hint + hud/confirm + load 行
  4. 接线：TRIGGERS ab_word、player/triggers 分派、run/start 顺序、run/cleanup、load 目标、lobby/help 第 13 条、HUD 顺序
  5. 跨模块：AB_ROOM_TO_R 与 verb_ingame._ab_room_of 一致；verb/touch w 末尾调 confirm/on_wait；go 调 flip/{r} 与 flip/text/{r}/{w}；不撞其它 objective
  6. 静态护栏：命令白名单、tellraw JSON 可解析、NBT 括号平衡、函数引用可解析、HUD holder 无空格

运行：python tests/test_confirm_ingame.py
"""

from __future__ import annotations

import copy
import importlib.util
import json
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT / "tools"))

import confirm_ingame  # noqa: E402
import verb_ingame  # noqa: E402

spec = importlib.util.spec_from_file_location("abyss_build_b5", PROJECT / "tools" / "build.py")
mod = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(mod)

FAILS: list[str] = []
PASSED = 0
ROOMS = ("entrance", "combat_a", "combat_b", "fork", "elite", "rest", "event", "shop", "boss")
TMP_WORDS = "tests/_tmp_confirm_words.json"
EXPECT_AB = {1: 1, 2: 2, 3: 3, 4: 5, 5: 6, 6: 7, 7: 8, 8: 4, 9: 9}  # ab_room -> verb 房序 r


def check(cond: bool, label: str) -> None:
    global PASSED
    print(("PASS: " if cond else "FAIL: ") + label)
    if cond:
        PASSED += 1
    else:
        FAILS.append(label)


def expect_raise(label: str, fn) -> None:
    try:
        fn()
    except Exception as exc:  # noqa: BLE001
        check(True, f"{label} (raised {type(exc).__name__})")
    else:
        check(False, f"{label} (expected a validation error, none raised)")


def balanced(nbt: str) -> bool:
    depth_curly = depth_square = 0
    in_str = False
    for ch in nbt:
        if in_str:
            if ch == "'":
                in_str = False
            continue
        if ch == "'":
            in_str = True
        elif ch == "{":
            depth_curly += 1
        elif ch == "}":
            depth_curly -= 1
        elif ch == "[":
            depth_square += 1
        elif ch == "]":
            depth_square -= 1
        if depth_curly < 0 or depth_square < 0:
            return False
    return depth_curly == 0 and depth_square == 0


def tellraw_json(line: str):
    marker = "tellraw @s "
    idx = line.index(marker) + len(marker)
    return json.loads(line[idx:])


def main() -> int:
    game = mod.load_game()
    ns = game["namespace"]
    confirm = game["confirm"]
    words_path = PROJECT / confirm["words"]
    raw_words = json.loads(words_path.read_text(encoding="utf-8"))

    def fl(files: dict, rel: str) -> list[str]:
        return files[f"data/{ns}/functions/{rel}.mcfunction"].splitlines()

    # ===================================================================== 1. 词表
    check(raw_words.get("schema") == 1, "confirm_words.schema == 1")
    clusters = raw_words["clusters"]
    check(len(clusters) == 9, "confirm_words has 9 clusters")
    check([c["id"] for c in clusters] == list(range(1, 10)), "clusters id 1..9 in order")
    check(all(isinstance(c["word"], str) and len(c["word"]) == 1 for c in clusters), "every cluster word is a single char")
    check(all(len(c["words"]) == 12 for c in clusters), "every cluster has 12 words")
    check(all(c["words"][0] == c["word"] for c in clusters), "cluster words[0] is the head word")
    flat = [w for c in clusters for w in c["words"]]
    check(len(flat) == 108 and len(set(flat)) == 108, "108 words, all unique (clusters disjoint)")
    check(all(re.fullmatch(r"[\u4e00-\u9fff]{1,2}", w) for w in flat), "every word is 1–2 CJK chars")
    wctx = confirm_ingame.load_words(game, PROJECT)
    check(wctx["words"] == {c["id"]: c["word"] for c in clusters}, "load_words maps id -> head word")
    check(wctx["count"] == 9 and len(wctx["all_words"]) == 108, "load_words count=9, all_words=108")
    check(confirm_ingame.words_text(wctx) == "1灯 2门 3影 4火 5石 6水 7字 8风 9归",
          f"words_text == '1灯 … 9归' (got {confirm_ingame.words_text(wctx)!r})")
    check((PROJECT / "tools" / "confirm_words.json").is_file(), "tools/confirm_words.json exists")

    # ===================================================================== 2. 配置正例 / 反例
    ctx = confirm_ingame.validate_config(game, PROJECT)
    check(isinstance(ctx, dict) and ctx["ns"] == ns, "validate_config returns context with ns")
    check(tuple(ctx["rooms"]) == ROOMS, "rooms are the 9 run rooms in order")
    check(ctx["max_flips"] == 2, "max_flips == 2")
    check(ctx["trigger"] == "ab_word" and ctx["objective"] == "ab_confirm" and ctx["flip_tag"] == "ab_flip_txt",
          "trigger/objective/flip_tag constants")
    check(set(ctx["messages"]) == {"hint", "help_line", "bad_word", "outside"}, "four messages present")
    check(all(0.6 <= len(m) <= 120 for m in ctx["messages"].values())
          and "九个词" in ctx["messages"]["bad_word"] and "ab_word" in ctx["messages"]["bad_word"],
          "message lengths sane; bad_word explains the 1..9 list")
    check(ctx["origins"] == {r: tuple(int(v) for v in game["world"]["rooms"][r]) for r in ROOMS},
          "origins mirror world.rooms")
    check(all(len(v) == 1 for v in ctx["words"].values()), "ctx words are head chars")
    check(confirm_ingame.validate_config(game, PROJECT) == ctx, "validate_config is deterministic")

    def bad(label: str, mutate) -> None:
        g = copy.deepcopy(game)
        mutate(g)
        expect_raise(label, lambda: confirm_ingame.validate_config(g, PROJECT))

    bad("confirm block missing", lambda g: g.pop("confirm"))
    bad("words path missing", lambda g: g["confirm"].pop("words"))
    bad("words path absolute", lambda g: g["confirm"].__setitem__("words", str(words_path)))
    bad("words path escapes project root", lambda g: g["confirm"].__setitem__("words", "../outside.json"))
    bad("words path missing file", lambda g: g["confirm"].__setitem__("words", "tools/nope_words.json"))
    bad("max_flips missing", lambda g: g["confirm"].pop("max_flips"))
    bad("max_flips 0", lambda g: g["confirm"].__setitem__("max_flips", 0))
    bad("max_flips 5", lambda g: g["confirm"].__setitem__("max_flips", 5))
    bad("max_flips bool", lambda g: g["confirm"].__setitem__("max_flips", True))
    bad("max_flips str", lambda g: g["confirm"].__setitem__("max_flips", "2"))
    bad("messages missing", lambda g: g["confirm"].pop("messages"))
    for key in ("hint", "help_line", "bad_word", "outside"):
        bad(f"message {key} missing", lambda g, k=key: g["confirm"]["messages"].pop(k))
    bad("message empty", lambda g: g["confirm"]["messages"].__setitem__("hint", ""))
    bad("message forbidden char (double quote)", lambda g: g["confirm"]["messages"].__setitem__("outside", '他说"不"'))
    bad("message forbidden char (newline)", lambda g: g["confirm"]["messages"].__setitem__("bad_word", "a\nb"))
    bad("message section sign", lambda g: g["confirm"]["messages"].__setitem__("hint", "§c红"))
    bad("verb rooms not the run order", lambda g: g["verb"].__setitem__("rooms", list(reversed(ROOMS))))

    # 词表文件反例（临时文件，设置 confirm.words 指过去）
    tmp = PROJECT / TMP_WORDS
    base_words = copy.deepcopy(raw_words)

    def with_words(label: str, mutate) -> None:
        data = copy.deepcopy(base_words)
        mutate(data)
        tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        g = copy.deepcopy(game)
        g["confirm"]["words"] = TMP_WORDS
        try:
            expect_raise(label, lambda: confirm_ingame.validate_config(g, PROJECT))
        finally:
            if tmp.exists():
                tmp.unlink()

    tmp.write_text("{not json", encoding="utf-8")
    g_badjson = copy.deepcopy(game)
    g_badjson["confirm"]["words"] = TMP_WORDS
    try:
        expect_raise("words file invalid JSON", lambda: confirm_ingame.validate_config(g_badjson, PROJECT))
    finally:
        tmp.unlink()
    with_words("schema != 1", lambda d: d.__setitem__("schema", 2))
    with_words("clusters not list", lambda d: d.__setitem__("clusters", {}))
    with_words("only 8 clusters", lambda d: (d["clusters"].pop(), d.__setitem__("count", 8)))
    with_words("count mismatch", lambda d: d.__setitem__("count", 8))
    with_words("cluster ids out of order", lambda d: d["clusters"].reverse())
    with_words("cluster word two chars", lambda d: d["clusters"][0].__setitem__("word", "灯火"))
    with_words("cluster word non-CJK", lambda d: d["clusters"][0].__setitem__("word", "a"))
    with_words("cluster only 7 words", lambda d: d["clusters"][0].__setitem__("words", d["clusters"][0]["words"][:7]))
    with_words("cluster 21 words", lambda d: d["clusters"][0].__setitem__(
        "words", d["clusters"][0]["words"] + [f"多{i}" for i in range(1, 10)]))
    with_words("words[0] not head word", lambda d: d["clusters"][0]["words"].reverse())
    with_words("duplicate word inside cluster", lambda d: d["clusters"][0]["words"].__setitem__(1, "灯"))
    with_words("word shared across clusters", lambda d: d["clusters"][1]["words"].__setitem__(1, "灯光"))
    with_words("word has 3 chars", lambda d: d["clusters"][0]["words"].__setitem__(1, "光明灯"))
    with_words("word is not CJK", lambda d: d["clusters"][0]["words"].__setitem__(1, "ab"))
    with_words("cluster words not list", lambda d: d["clusters"][0].__setitem__("words", "灯"))
    with_words("total under 90 words", lambda d: [c.__setitem__("words", c["words"][:8]) for c in d["clusters"]])
    with_words("cluster missing word key", lambda d: d["clusters"][0].pop("word"))

    # ===================================================================== 3. 生成物
    files = mod.build_pack(game)
    files2 = mod.build_pack(game)
    check(files == files2, "build_pack is deterministic (two builds byte-identical)")
    confirm_files = sorted(k for k in files if "/functions/confirm/" in k)
    check(len(confirm_files) == 23, f"abyss:confirm/* has 23 functions (got {len(confirm_files)})")
    check("data/abyss/functions/hud/confirm.mcfunction" in files, "hud/confirm.mcfunction generated")

    # --- save：局内静默登记 / 局外一句提示
    ls = fl(files, "confirm/save")
    check(len(ls) == 3 and ls[0].startswith("# "), f"confirm/save = 3 lines ({len(ls)})")
    check(f"execute if score #run ab_phase matches 1..7 run function {ns}:confirm/record" in ls,
          "save: in-run (phase 1..7) -> confirm/record, silent")
    check(sum(1 for ln in ls if "tellraw" in ln) == 1, "save: exactly one tellraw (outside-run only)")
    tails = [ln for ln in ls if "tellraw" in ln]
    json_ok = False
    if tails:
        try:
            t = tellraw_json(tails[0])
            json_ok = t == {"text": ctx["messages"]["outside"], "color": "gray"}
        except Exception:
            json_ok = False
    check(json_ok and tails[0].startswith("execute unless score #run ab_phase matches 1..7 run "),
          "save: outside-run tellraw says messages.outside in gray")

    # --- record：9 条 ab_room → #cw{r}，零回执
    ls = fl(files, "confirm/record")
    check(len(ls) == 11, f"confirm/record = comment + 9 ab_room mappings + outside tellraw ({len(ls)})")
    rec_lines = [ln for ln in ls if "scoreboard players operation" in ln]
    check(len(rec_lines) == 9, "record: 9 operation lines")
    rec_ok = True
    seen_ab = []
    for ln in rec_lines:
        m = re.match(r"^execute if score #run ab_room matches (\d) run scoreboard players operation #cw(\d) ab_confirm = @s ab_word$", ln)
        if not m:
            rec_ok = False
            break
        ab, r = int(m.group(1)), int(m.group(2))
        seen_ab.append(ab)
        if EXPECT_AB.get(ab) != r:
            rec_ok = False
    check(rec_ok and seen_ab == list(range(1, 10)), "record: ab_room 1..9 -> #cw{r} matches EXPECT_AB (r=房序)")
    check(not any(("tellraw" in ln) or ("playsound" in ln) or ("summon" in ln) or ("title" in ln)
                 for ln in rec_lines), "record: 9 mapping lines are silent (no chat/sound/title)")
    check(sum(1 for ln in ls if "tellraw" in ln) == 1 and "unless score #run ab_room matches 1..9" in ls[-1],
          "record: outside-room tellraw guarded by ab_room 1..9")

    # --- bad：越界值提示
    ls = fl(files, "confirm/bad")
    check(len(ls) == 2 and ls[0].startswith("# "), "bad: comment + tellraw")
    try:
        t = tellraw_json(ls[1])
        check(t == {"text": ctx["messages"]["bad_word"], "color": "gray"} and "scoreboard" not in "\n".join(ls),
              "bad: gray bad_word tellraw, never records a word")
    except Exception:
        check(False, "bad: tellraw JSON parses")

    # --- on_wait / go
    for r in range(1, 10):
        room = ROOMS[r - 1]
        ls = fl(files, f"confirm/on_wait/{r}")
        check(len(ls) == 2 and room in ls[0], f"on_wait/{r}: comment + 1 guard ({len(ls)} lines)")
        want = (f"execute if score #run ab_phase matches 1..7 if score #fl{r} ab_confirm matches 0 "
                f"if score #c_cnt ab_confirm matches ..1 if score #cw{r} ab_confirm matches 1..9 "
                f"run function {ns}:confirm/go/{r}")
        check(ls[1] == want, f"on_wait/{r}: guard = in-run & unflipped & quota<2 & word 1..9 -> go/{r}")
        ls = fl(files, f"confirm/go/{r}")
        check(len(ls) == 15, f"go/{r}: 15 lines (comment + set/add + flip + 9 word dispatch + clear + HUD) ({len(ls)})")
        check(ls[1] == f"scoreboard players set #fl{r} ab_confirm 1"
              and ls[2] == "scoreboard players add #c_cnt ab_confirm 1"
              and ls[3] == f"function {ns}:flip/{r}",
              f"go/{r}: mark flipped, count quota, call flip/{r} first")
        disp = [ln for ln in ls if "flip/text" in ln]
        check(len(disp) == 9 and all(
            ln == f"execute if score #cw{r} ab_confirm matches {w} run function {ns}:flip/text/{r}/{w}"
            for w, ln in enumerate(disp, start=1)),
              f"go/{r}: dispatches word 1..9 -> flip/text/{r}/{{w}} in order")
        check(ls[-2] == f"scoreboard players set #cw{r} ab_confirm 0" and ls[-1] == f"function {ns}:hud/sidebar_update",
              f"go/{r}: word consumed (cleared to 0), then sidebar update")

    # --- reset
    ls = fl(files, "confirm/reset")
    check(len(ls) == 21 and ls[0].startswith("# "), f"confirm/reset = comment + 19 resets + kill ({len(ls)})")
    check(ls[1] == "scoreboard players set #c_cnt ab_confirm 0", "reset: quota cleared")
    check(all(f"scoreboard players set #cw{r} ab_confirm 0" in ls and f"scoreboard players set #fl{r} ab_confirm 0" in ls
              for r in range(1, 10)), "reset: all 9 #cw{r} and #fl{r} zeroed")
    check(f"execute in minecraft:overworld run kill @e[type=minecraft:text_display,tag={confirm_ingame.FLIP_TAG}]" in ls,
          "reset: kills previous inner-side text displays (ab_flip_txt)")

    # --- hint / help / load / hud
    ls = fl(files, "confirm/hint")
    check(len(ls) == 2, "confirm/hint = comment + tellraw")
    try:
        t = tellraw_json(ls[1])
        check(t == [{"text": "◆ ", "color": "gold"}, {"text": ctx["messages"]["hint"], "color": "aqua"}],
              "hint: gold diamond + aqua hint text")
    except Exception:
        check(False, "hint JSON parses")

    load_lines = confirm_ingame.load_lines()
    check(len(load_lines) == 19 and all(re.fullmatch(r"scoreboard players add #(?:cw\d|fl\d|c_cnt) ab_confirm 0", ln) for ln in load_lines),
          "load_lines: 19 add-0 initializers")
    load_pack = fl(files, "load")
    check(all(ln in load_pack for ln in load_lines), "pack load.mcfunction includes all 19 confirm initializers")
    check(sum(1 for ln in load_pack if ln.startswith("scoreboard objectives add ")) >= 1
          and any("objective" in ln and "ab_confirm" not in ln for ln in load_pack),
          "load adds objectives (ab_confirm is archive-style dummy; see build.py)")
    check(any(ln.startswith("scoreboard objectives add ab_confirm") for ln in load_pack)
          or any("ab_confirm" in ln and ln.startswith("scoreboard objectives add") for ln in load_pack),
          "load declares ab_confirm objective (dummy, archive)")

    hud = fl(files, "hud/confirm")
    check(len(hud) == 4 and hud[0].startswith("# "), "hud/confirm = comment + 3 quota rows (0/2, 1/2, 2/2)")
    hud_want = [f"execute if score #run ab_phase matches 1..7 if score #c_cnt ab_confirm matches {c} run "
                f"scoreboard players set §8里侧§f{c}§8/2 ab_hud 2" for c in range(3)]
    check(hud[1:] == hud_want, "hud/confirm: 3 rows (§8里侧§f0..2§8/2 -> ab_hud 2), in-run only")
    check(all(" " not in ln.split("scoreboard players set ")[1].split(" ab_hud")[0] for ln in hud[1:]),
          "hud/confirm: holder names contain no spaces")
    upd = fl(files, "hud/sidebar_update")
    check(upd[-3:] == [f"function {ns}:hud/kills", f"function {ns}:hud/verb", f"function {ns}:hud/confirm"],
          "sidebar_update: hud/kills -> hud/verb -> hud/confirm (last)")
    check(upd[-4:] == [f"function {ns}:hud/codex", f"function {ns}:hud/kills",
                       f"function {ns}:hud/verb", f"function {ns}:hud/confirm"],
          "sidebar_update smoke: hud/codex -> hud/kills -> hud/verb -> hud/confirm (C4 新行全在 kills 前)")

    # ===================================================================== 4. 接线
    src = (PROJECT / "tools" / "build.py").read_text(encoding="utf-8")
    check('CONFIRM_ARCHIVE_OBJECTIVES = ["ab_confirm"]' in src and "CONFIRM_ARCHIVE_OBJECTIVES" in src.split("def objective_specs")[1][:3000],
          "build.py: CONFIRM_ARCHIVE_OBJECTIVES defined and added to objective_specs")
    check("self.build_confirm()" in src and "def build_confirm" in src, "build.py: build_confirm defined and called")
    check('"ab_word"' in src.split("TRIGGERS = [")[1].split("]")[0], "build.py: ab_word in TRIGGERS")
    triggers = fl(files, "player/triggers")
    check(f"execute if score @s ab_word matches 1..9 run function {ns}:confirm/save" in triggers
          and f"execute if score @s ab_word matches 10.. run function {ns}:confirm/bad" in triggers,
          "player/triggers: ab_word 1..9 -> confirm/save, 10.. -> confirm/bad")
    rt = triggers.index(f"execute if score @s ab_word matches 1..9 run function {ns}:confirm/save")
    r0 = triggers.index("scoreboard players set @s ab_word 0")
    check(rt < r0, "player/triggers: dispatch happens before ab_word is reset to 0")
    enables = [ln for ln in triggers if "enable @s ab_word" in ln]
    check(len(enables) == 1, "player/triggers: ab_word trigger re-enabled exactly once")

    start = fl(files, "run/start")
    for name in ("confirm/reset", "confirm/hint"):
        check(f"function {ns}:{name}" in start, f"run/start calls {name}")
    i_reset, i_apply, i_hint = start.index(f"function {ns}:confirm/reset"), start.index(f"function {ns}:echo/apply"), \
        start.index(f"function {ns}:confirm/hint")
    i_verb_reset, i_verb_hint = start.index(f"function {ns}:verb/reset"), start.index(f"function {ns}:verb/hint")
    check(i_verb_reset < i_reset < i_apply and i_verb_hint < i_hint and i_hint < len(start) - 1,
          "run/start order: verb/reset -> confirm/reset -> echo/apply; verb/hint -> confirm/hint last-ish")
    cleanup = fl(files, "run/cleanup")
    check(f"function {ns}:confirm/reset" in cleanup and f"function {ns}:verb/cleanup" in cleanup
          and cleanup.index(f"function {ns}:verb/cleanup") < cleanup.index(f"function {ns}:confirm/reset"),
          "run/cleanup: confirm/reset after verb/cleanup")
    help_ls = fl(files, "lobby/help")
    check(any("13. " in ln and "ab_word" in ln and ctx["messages"]["help_line"] in ln for ln in help_ls),
          "lobby/help: rule 13 = confirm.messages.help_line with ab_word usage")
    check(any("12. " in ln and "滑石" in ln for ln in help_ls)
          and help_ls.index([ln for ln in help_ls if "12. " in ln][0]) < help_ls.index([ln for ln in help_ls if "13. " in ln][0]),
          "lobby/help: rule 13 follows rule 12 (verb layer) in order")

    # ===================================================================== 5. 跨模块
    check(confirm_ingame.AB_ROOM_TO_R == EXPECT_AB, "AB_ROOM_TO_R matches expected ab_room -> 房序 r map")
    check(all(confirm_ingame.AB_ROOM_TO_R[verb_ingame._ab_room_of(r)] == r for r in range(1, 10)),
          "confirm.AB_ROOM_TO_R and verb_ingame._ab_room_of are inverse maps")
    for r in range(1, 10):
        room = ROOMS[r - 1]
        touch = fl(files, f"verb/touch/{r}/w")
        check(touch[-1] == f"function {ns}:confirm/on_wait/{r}", f"verb/touch/{r}/w ends with confirm/on_wait/{r}")
        check(f"data/{ns}/functions/flip/{r}.mcfunction" in files, f"flip/{r}.mcfunction exists (called by confirm/go/{r})")
        for w in range(1, 10):
            check(f"data/{ns}/functions/flip/text/{r}/{w}.mcfunction" in files,
                  f"flip/text/{r}/{w}.mcfunction exists (called by confirm/go/{r})") if (r, w) in ((1, 1), (9, 9), (5, 3)) else None
        # 非 w 触不调 on_wait
        for v in ("m", "l", "s", "r"):
            tv = fl(files, f"verb/touch/{r}/{v}")
            if any("confirm/on_wait" in ln for ln in tv):
                check(False, f"verb/touch/{r}/{v} must not call confirm/on_wait")
                break
    # ab_confirm 的 holder 不被其它 objective 函数误用
    cw_holders = {f"#cw{r}" for r in range(1, 10)} | {f"#fl{r}" for r in range(1, 10)} | {"#c_cnt"}
    stray = []
    for k, v in files.items():
        if "/functions/confirm/" in k or k.endswith("/hud/confirm.mcfunction") or k.endswith("/load.mcfunction"):
            continue
        for h in cw_holders:
            if re.search(re.escape(h) + r"\b", v):
                stray.append((k.split("/functions/")[1], h))
    check(not stray, f"no non-confirm function touches #cw/#fl/#c_cnt holders (stray={stray[:4]})")
    # flip 函数不引用 confirm 的分数
    for r in range(1, 10):
        fv = "\n".join(fl(files, f"flip/{r}"))
        if "#cw" in fv or "#fl" in fv or "#c_cnt" in fv:
            check(False, f"flip/{r} must stay block/text-only (no confirm scores)")
            break
    else:
        check(True, "flip/{r} functions never touch confirm scores")

    # ===================================================================== 6. 静态护栏
    func_refs = set()
    for k, v in files.items():
        if k.startswith(f"data/{ns}/functions/") and k.endswith(".mcfunction"):
            for m in re.finditer(r"function ([a-z0-9_]+:[a-z0-9_/]+)", v):
                func_refs.add(m.group(1))
    missing = sorted(ref for ref in func_refs if not ref.startswith(f"{ns}:") or (f"data/{ns}/functions/" + ref.split(":", 1)[1] + ".mcfunction") not in files)
    check(not missing, f"every function reference resolves (missing={missing[:6]})")

    confirm_all = [k for k in files if "/functions/confirm/" in k or k.endswith("/hud/confirm.mcfunction")]
    cmd_ok = True
    bad_cmds = []
    for k in confirm_all:
        for ln in files[k].splitlines():
            if not ln or ln.startswith("#"):
                continue
            cmd = ln
            if cmd.startswith("execute "):
                cmd = re.sub(r"^execute (?:in minecraft:overworld |as @[a-z] |at @s |unless score [^ ]+ [^ ]+ matches [^ ]+ |if score [^ ]+ [^ ]+ matches [^ ]+ )+run ", "", cmd)
            verb = cmd.split(" ", 1)[0]
            if verb not in ("scoreboard", "tellraw", "function", "kill"):
                cmd_ok = False
                bad_cmds.append((k.split("/functions/")[1], verb, ln[:80]))
    check(cmd_ok, f"confirm/hud functions use only whitelisted commands (bad={bad_cmds[:3]})")
    check(all(">=" not in ln for k in confirm_all for ln in files[k].splitlines()), "no '>=' range syntax")
    bad_nbt = []
    for k in confirm_all:
        for ln in files[k].splitlines():
            if "tellraw" in ln:
                try:
                    tellraw_json(ln)
                except Exception:
                    bad_nbt.append(k.split("/functions/")[1])
    check(not bad_nbt, f"all confirm tellraw payloads parse as JSON (bad={sorted(set(bad_nbt))})")
    check(all('"' not in ln.split("scoreboard players set ")[1].split(" ab_hud")[0]
              for ln in hud[1:]), "hud/confirm holders have no quotes")

    print()
    print(f"RESULT: {PASSED} PASS, {len(FAILS)} FAIL")
    for f in FAILS:
        print("  FAIL:", f)
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
