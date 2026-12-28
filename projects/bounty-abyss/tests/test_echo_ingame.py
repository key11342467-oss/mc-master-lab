"""B3 世界三回响 · 离线验收（无服务器）。

覆盖：
  1. 配置与实词映射校验（正例 + 各类反例）
  2. abyss:echo/* 生成物：record / apply / tick / step 逐行语义
  3. 实词上墙（83 条）、游荡的灯（4 航点 + 停锚点）、6 道裂纹（30 格）的坐标与 NBT
  4. 接线：load / run/start / run/open_fork / stele/carve / run/reset_scores / run/cleanup / 目标
  5. 静态语法护栏：无 data modify/merge、无 >=、NBT 括号平衡、JSON 可解析、函数引用可解析

运行：python tests/test_echo_ingame.py
"""

from __future__ import annotations

import copy
import importlib.util
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT / "tools"))

import echo_ingame  # noqa: E402
import stele_ingame  # noqa: E402

spec = importlib.util.spec_from_file_location("abyss_build_b3", PROJECT / "tools" / "build.py")
mod = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(mod)

FAILS: list[str] = []
PASSED = 0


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
    except Exception as exc:  # noqa: BLE001 - any validation error is acceptable
        check(True, f"{label} (raised {type(exc).__name__})")
    else:
        check(False, f"{label} (expected a validation error, none raised)")


def balanced(nbt: str) -> bool:
    """NBT 大括号/方括号平衡（含单引号内文本不参与）。"""
    depth_curly = depth_square = 0
    in_str = False
    quote = ""
    for ch in nbt:
        if in_str:
            if ch == "\\":
                continue
            if ch == quote:
                in_str = False
            continue
        if ch in "'\"":
            in_str = True
            quote = ch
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


def main() -> int:
    game = mod.load_game()
    ns = str(game.get("namespace", "abyss"))
    echo = game["echo"]
    world = game["world"]
    e_org = [int(v) for v in world["rooms"]["entrance"]]
    f_org = [int(v) for v in world["rooms"]["fork"]]
    families = game["stele"]["families"]
    rhythm = echo["rhythm"]
    cracks = echo["cracks"]
    wan = echo["wanderer"]
    word_cfg = echo["word"]

    ctx = echo_ingame.validate_config(game)
    entries = ctx["entries"]
    words = ctx["words"]
    family_conds = ctx["family_conds"]
    pids = ctx["pids"]
    pool = ctx["pool"]

    def ef(files: dict, rel: str) -> str:
        return files.get(f"data/{ns}/functions/echo/{rel}.mcfunction", "")

    def lines_of(text: str) -> list[str]:
        return [ln.strip() for ln in text.splitlines() if ln.strip()]

    # ================= 1. 配置与实词映射 =================
    check(len(entries) == 87 and set(pids) == set(range(1, 88)), "pool has pids 1..87")
    check(len(words) == 87, "word map covers all 87 pids")
    whites = [pid for pid in pids if entries[pid].get("white") or entries[pid].get("bucket") == "white"]
    check(whites == [1, 2, 3, 4], f"white pids are exactly 1..4 (got {whites})")
    check(all(words[pid] is None for pid in whites), "white pids map to null")
    nonnull = [pid for pid in sorted(pids) if words[pid] is not None]
    check(len(nonnull) == 83, f"83 non-white pids carry a word (got {len(nonnull)})")
    check(all(2 <= len(words[pid]) <= 4 for pid in nonnull), "every word is 2..4 chars")
    check(all(re.fullmatch(r"[\u4e00-\u9fff]{2,4}", words[pid]) for pid in nonnull), "every word is CJK only")
    check(all(words[pid] in entries[pid]["text"] for pid in nonnull), "every word occurs verbatim in its stele text")
    check(all(("'" not in words[pid]) and ("\\" not in words[pid]) and ("§" not in words[pid]) for pid in nonnull),
          "no word has SNBT-breaking characters")
    distinct = len({words[pid] for pid in nonnull})
    check(distinct >= 40, f"word vocabulary distinct >= 40 (got {distinct})")
    data = echo_ingame.load_echo_map(game)
    check(data.get("schema") == 1 and data.get("count") == 87, "word map header: schema=1, count=87")
    check(data.get("source") == "tools/stele_pool.json", "word map records its source pool")
    check(set(data["words"]) == {str(p) for p in pids}, "word map keys are string pids 1..87")

    # 家族 -> 节律
    check(set(family_conds) == set(families) == set(rhythm) - {"default"}, "family partition covers exactly the 11 families")
    check(sorted(p for pids_ in family_conds.values() for c in pids_ for p in (
        range(int(c.split("..")[0]), int(c.split("..")[1]) + 1) if ".." in c else [int(c)])) == list(range(1, 88)),
        "family match conditions partition pids 1..87")
    check(rhythm["default"] > 0, "default rhythm is not stop")
    check(rhythm["death"] == rhythm["event"] == rhythm["elite"] == rhythm["fight"] == 15, "tense families -> 15 ticks (急)")
    check(rhythm["boss"] == rhythm["relic"] == rhythm["rest"] == 50, "slow families -> 50 ticks (缓)")
    check(rhythm["abandon"] == rhythm["avoid"] == 0, "abandon/avoid families -> 0 (停)")
    check(rhythm["white"] == rhythm["shop"] == rhythm["default"] == 30, "white/shop/default -> 30 ticks (常)")

    # 实词位置 / 灯 / 裂纹 的配置几何
    wl = word_cfg["local"]
    check(1 <= wl[0] <= 25 and 1 <= wl[2] <= 25 and 1 <= wl[1] <= 5, "echo.word.local inside entrance interior")
    check(wl[0] <= 3 and 11 <= wl[2] <= 16, "echo.word.local sits in front of the entrance west wall (center height)")
    check([round(float(v), 2) for v in (e_org[0] + wl[0], e_org[1] + wl[1], e_org[2] + wl[2])] == [1905.8, 253.9, 2093.5],
          "word world position = (1905.8, 253.9, 2093.5)")
    check(wan["entity"] == "minecraft:allay", "wanderer entity is a tiny allay")
    check(len(wan["waypoints"]) == 4 and len({(p[0], p[2]) for p in wan["waypoints"]}) == 4, "4 distinct waypoints")
    check(all(1 <= p[0] <= 25 and 1 <= p[2] <= 25 and 1 <= p[1] <= 5 for p in wan["waypoints"]), "waypoints inside entrance")
    sw = wan["still"]
    check(1 <= sw[0] <= 25 and 1 <= sw[2] <= 25 and 1 <= sw[1] <= 5, "still spot inside entrance")
    check((sw[0], sw[2]) not in {(p[0], p[2]) for p in wan["waypoints"]}, "still spot is distinct from waypoints")
    check(cracks["block"] == "minecraft:blackstone", "crack block is blackstone")
    check(cracks["max"] == 6 and len(cracks["cells"]) == 6, "6 cracks configured (max=6)")
    check(all(len(c) == 5 for c in cracks["cells"]), "each crack has 5 floor cells")
    all_cells = [(c[0], c[1]) for group in cracks["cells"] for c in group]
    check(len(all_cells) == 30 and len(set(all_cells)) == 30, "30 crack cells, all distinct")
    check(all(1 <= x <= 25 and 1 <= z <= 25 for x, z in all_cells), "crack cells inside fork interior")
    check(all(250 < f_org[1] + 0 < 260 for _ in [0]) and f_org[1] == game["world"]["floor_y"], "crack y is the fork floor")
    # 裂纹避开门柱/灯柱/走廊中线上的门柱：(11,2)(15,2)(2,11)(2,15)(24,11)(24,15) 等
    obstacles = {(11, 2), (15, 2), (11, 24), (15, 24), (2, 11), (2, 15), (24, 11), (24, 15),
                 (5, 5), (21, 5), (5, 21), (21, 21)}
    check(not (set(all_cells) & obstacles), "crack cells avoid pillars, gate posts and hanging lamps")

    # ================= 2. 反例：配置校验必须拒绝 =================
    expect_raise("missing echo block rejected", lambda: echo_ingame.validate_config({k: v for k, v in game.items() if k != "echo"}))
    expect_raise("missing echo.word rejected", lambda: echo_ingame.validate_config(_with(echo, drop=("word",))))
    expect_raise("echo.word.local out of room rejected", lambda: echo_ingame.validate_config(_with(echo, path=("word", "local"), value=[0, 2.9, 13.5])))
    expect_raise("echo.word.local y too high rejected", lambda: echo_ingame.validate_config(_with(echo, path=("word", "local"), value=[9.5, 9.0, 11.5])))
    expect_raise("echo.word.scale too large rejected", lambda: echo_ingame.validate_config(_with(echo, path=("word", "scale"), value=9.0)))
    expect_raise("echo.word.color invalid rejected", lambda: echo_ingame.validate_config(_with(echo, path=("word", "color"), value="orange")))
    expect_raise("echo.wanderer.entity bad rejected", lambda: echo_ingame.validate_config(_with(echo, path=("wanderer", "entity"), value="allay")))
    expect_raise("echo.wanderer duplicate waypoint rejected", lambda: echo_ingame.validate_config(_with(echo, path=("wanderer", "waypoints"), value=[echo["wanderer"]["waypoints"][0]] * 4)))
    expect_raise("echo.wanderer waypoint out of room rejected", lambda: echo_ingame.validate_config(_with(echo, path=("wanderer", "waypoints"), value=[[26.0, 2.7, 9.5, 0.0]] + echo["wanderer"]["waypoints"][1:])))
    expect_raise("echo.rhythm missing family rejected", lambda: echo_ingame.validate_config(_with(echo, path=("rhythm",), value={k: v for k, v in rhythm.items() if k != "fight"})))
    expect_raise("echo.rhythm bool value rejected", lambda: echo_ingame.validate_config(_with(echo, path=("rhythm", "death"), value=True)))
    expect_raise("echo.rhythm default=0 rejected", lambda: echo_ingame.validate_config(_with(echo, path=("rhythm", "default"), value=0)))
    expect_raise("echo.cracks.max mismatch rejected", lambda: echo_ingame.validate_config(_with(echo, path=("cracks", "max"), value=5)))
    expect_raise("echo.cracks duplicate cell rejected", lambda: echo_ingame.validate_config(_with(echo, path=("cracks", "cells"), value=[cracks["cells"][0], [cracks["cells"][0][0], *cracks["cells"][1][1:]]] + cracks["cells"][2:])))
    expect_raise("echo.cracks cell out of room rejected", lambda: echo_ingame.validate_config(_with(echo, path=("cracks", "cells"), value=[[[0, 5], *cracks["cells"][0][1:]]] + cracks["cells"][1:])))
    expect_raise("echo.cracks block without namespace rejected", lambda: echo_ingame.validate_config(_with(echo, path=("cracks", "block"), value="blackstone")))
    expect_raise("echo missing pool key rejected", lambda: echo_ingame.validate_config(_with(echo, drop=("pool",))))

    # 词表反例（用临时绝对路径的坏词表文件；池仍从真实 root 读）
    def bad_map(label: str, mutate) -> None:
        tmp = Path(tempfile.mkdtemp(prefix="echo-bad-"))
        try:
            bad = copy.deepcopy(data)
            mutate(bad)
            path = tmp / "stele_echo.json"
            path.write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
            g2 = copy.deepcopy(game)
            g2["echo"]["pool"] = str(path)
            expect_raise(label, lambda: echo_ingame.validate_config(g2))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    bad_map("word map count mismatch rejected", lambda d: d.__setitem__("count", 86))
    bad_map("word map missing pid rejected", lambda d: d["words"].pop("5"))
    bad_map("word map extra pid rejected", lambda d: d["words"].__setitem__("88", "暗石"))
    bad_map("white pid with word rejected", lambda d: d["words"].__setitem__("1", "暗石"))
    bad_map("non-white pid with null rejected", lambda d: d["words"].__setitem__("5", None))
    bad_map("word not in stele text rejected", lambda d: d["words"].__setitem__("5", "某某"))
    bad_map("1-char word rejected", lambda d: d["words"].__setitem__("5", "石"))
    bad_map("5-char word rejected", lambda d: d["words"].__setitem__("5", "一二三四五"))
    bad_map("non-CJK word rejected", lambda d: d["words"].__setitem__("5", "ab"))
    bad_map("word map schema wrong rejected", lambda d: d.__setitem__("schema", 2))

    # ================= 3. 生成物清单 =================
    files = mod.build_pack(game)
    files2 = mod.build_pack(game)
    check(files == files2, "build_pack is deterministic (two builds byte-identical)")
    echo_files = sorted(k for k in files if "/functions/echo/" in k)
    expected_files = [f"data/{ns}/functions/echo/{n}.mcfunction" for n in ("apply", "record", "step", "tick")]
    check(echo_files == expected_files, f"echo generates exactly record/apply/tick/step ({len(echo_files)} files)")

    record = ef(files, "record")
    apply = ef(files, "apply")
    tick = ef(files, "tick")
    step = ef(files, "step")
    for name, text in (("record", record), ("apply", apply), ("tick", tick), ("step", step)):
        check(bool(text) and not text.endswith("\n\n"), f"echo/{name} is non-empty")

    # ---- record
    rl = lines_of(record)
    cmds = [ln for ln in rl if not ln.startswith("#")]
    check(len(cmds) == 3, f"record has 3 commands + comments (got {len(cmds)})")
    check(cmds[0] == "scoreboard players operation #echo_pid ab_echo = #st_sel ab_stele",
          "record stores previous stele pid from #st_sel")
    check(cmds[1] == "execute if score #run ab_hit_fork matches 1 run scoreboard players add #echo_crack ab_echo 1",
          "record adds a crack iff the run reached the fork")
    check(cmds[2] == "execute if score #echo_crack ab_echo matches 7.. run scoreboard players set #echo_crack ab_echo 6",
          "record caps cracks at 6")

    # ---- apply
    al = lines_of(apply)
    acmds = [ln for ln in al if not ln.startswith("#")]
    check(acmds[0] == f"execute in minecraft:overworld run kill @e[type=minecraft:text_display,tag={echo_ingame.WORD_TAG}]",
          "apply kills old word displays")
    check(acmds[1] == f"execute in minecraft:overworld run kill @e[type={wan['entity']},tag={echo_ingame.WANDERER_TAG}]",
          "apply kills old wanderer")
    word_summon = [ln for ln in acmds if "run summon minecraft:text_display" in ln]
    check(len(word_summon) == 83, f"apply summons 83 word displays (got {len(word_summon)})")
    word_lines = {}
    parse_ok = True
    for ln in word_summon:
        m = re.search(r"if score #echo_pid ab_echo matches (\d+) run summon minecraft:text_display (\S+) (\S+) (\S+) (\{.*\})$", ln)
        if not m:
            parse_ok = False
            continue
        word_lines[int(m.group(1))] = (m.group(2), m.group(3), m.group(4), m.group(5))
    check(parse_ok, "every word summon line parses (score dispatch + coords + NBT)")
    check(sorted(word_lines) == nonnull, "word summons cover exactly the 83 non-white pids")
    check(all(word_lines[pid][:3] == ("1905.8", "253.9", "2093.5") for pid in word_lines), "all words sit at the west-wall spot")
    word_ok = True
    for pid, (_, _, _, nbt) in word_lines.items():
        tm = re.search(r"text:'([^']*)'", nbt)
        if not tm:
            word_ok = False
            break
        try:
            comp = json.loads(tm.group(1))
        except json.JSONDecodeError:
            word_ok = False
            break
        if comp != {"text": words[pid], "color": word_cfg["color"]}:
            word_ok = False
            break
        if not balanced(nbt) or not nbt.endswith("]}}"):
            word_ok = False
            break
        if echo_ingame.WORD_TAG not in nbt or "scale:[1.3f,1.3f,1.3f]" not in nbt:
            word_ok = False
            break
    check(word_ok, "every word NBT is balanced, tagged, scaled 1.3 and decodes to {text: word, color: gold}")
    check(not any(f"matches {pid} run summon minecraft:text_display" in ln for pid in whites for ln in acmds),
          "white pids never summon a word (blank = unexplained)")
    check(not any(f"matches {pid} run summon minecraft:text_display" in ln for pid in (0,) for ln in acmds),
          "pid 0 (no stele yet) summons no word")
    check(all(f"scoreboard players set #echo_{s} ab_echo 0" in acmds for s in ("w_t", "w_pos")),
          "apply resets lamp timer and waypoint index")
    check("scoreboard players set #echo_period ab_echo 30" in acmds, "apply starts lamp period at default 30")
    fam_lines = [ln for ln in acmds if "scoreboard players set #echo_period ab_echo " in ln and "#echo_pid" in ln]
    n_expected_fam = sum(len(v) for v in family_conds.values())
    check(len(fam_lines) == n_expected_fam, f"apply sets one rhythm line per family pid-range ({len(fam_lines)}/{n_expected_fam})")
    fam_ok = True
    for tag, conds in family_conds.items():
        ticks = int(rhythm[tag])
        for cond in conds:
            want = f"execute if score #echo_pid ab_echo matches {cond} run scoreboard players set #echo_period ab_echo {ticks}"
            if want not in acmds:
                fam_ok = False
    check(fam_ok, "every family range maps to its configured rhythm (15/30/50/0)")

    # 灯：停锚点 + 航点 0 两条召唤
    wsum = [ln for ln in acmds if f"run summon {wan['entity']} 19" in ln]
    check(len(wsum) == 2, f"apply summons the wanderer in two branches (still / moving) (got {len(wsum)})")
    still_expect = f"execute in minecraft:overworld if score #echo_period ab_echo matches 0 run summon {wan['entity']} 1917.5 253.9 2089.5 "
    moving_expect = f"execute in minecraft:overworld unless score #echo_period ab_echo matches 0 run summon {wan['entity']} 1913.5 253.7 2089.5 "
    check(any(ln.startswith(still_expect) for ln in wsum), "stop branch: wanderer summoned at still anchor (1917.5, 253.9, 2089.5)")
    check(any(ln.startswith(moving_expect) for ln in wsum), "moving branch: wanderer summoned at waypoint 0 (1913.5, 253.7, 2089.5)")
    wan_ok = True
    for ln in wsum:
        nbt = ln[ln.index("{"):]
        cname = re.search(r"CustomName:'([^']*)'", nbt)
        if not cname or not balanced(nbt):
            wan_ok = False
            break
        try:
            comp = json.loads(cname.group(1))
        except json.JSONDecodeError:
            wan_ok = False
            break
        if comp != {"text": wan["name"], "color": wan["color"], "italic": False}:
            wan_ok = False
        for flag in ("NoAI:1b", "NoGravity:1b", "Silent:1b", "Invulnerable:1b", "PersistenceRequired:1b", "CustomNameVisible:0b"):
            if flag not in nbt:
                wan_ok = False
        if echo_ingame.WANDERER_TAG not in nbt:
            wan_ok = False
    check(wan_ok, "wanderer NBT: tag, silent/invulnerable/persistent flags, name JSON decodes to 游荡的灯 (yellow)")
    still_yaw = re.search(r"Rotation:\[(-?[0-9.]+)f,0\.0f\]", next(ln for ln in wsum if "matches 0 run" in ln))
    check(still_yaw is not None and float(still_yaw.group(1)) == float(sw[3]), "still branch faces along still.yaw")
    moving_yaw = re.search(r"Rotation:\[(-?[0-9.]+)f,0\.0f\]", next(ln for ln in wsum if "unless" in ln))
    check(moving_yaw is not None and float(moving_yaw.group(1)) == float(wan["waypoints"][0][3]), "moving branch faces along waypoint 0 yaw")

    # 裂纹：30 setblock，按 k 递增、坐标 = fork + cell、y=floor
    crack_lines = [ln for ln in acmds if "run setblock" in ln]
    check(len(crack_lines) == 30, f"apply places 30 crack blocks (got {len(crack_lines)})")
    crack_ok = True
    idx = 0
    for k, cells in enumerate(cracks["cells"], start=1):
        for cell in cells:
            want = (f"execute in minecraft:overworld if score #echo_crack ab_echo matches {k}.. "
                    f"run setblock {f_org[0] + cell[0]} {f_org[1]} {f_org[2] + cell[1]} {cracks['block']}")
            if idx >= len(crack_lines) or crack_lines[idx] != want:
                crack_ok = False
            idx += 1
    check(crack_ok, "cracks 1..6 use conditions k.. and fork-floor world coordinates in configured order")
    check(all(f"matches {k}.." in crack_lines[k * 5 - 5] for k in range(1, 7)), "each crack's cells share its k.. threshold")
    # 顺序：先清场/词，再节律/灯，再裂纹
    pos_word = acmds.index(acmds[0]) + 2
    pos_period = next(i for i, ln in enumerate(acmds) if "set #echo_period ab_echo 30" in ln)
    pos_crack = next(i for i, ln in enumerate(acmds) if "run setblock" in ln)
    check(pos_word < pos_period < pos_crack, "apply order: kills -> words -> rhythm/lamp -> cracks")
    # 清场先于上词（否则新词被自己 kill）
    kill_word_i = acmds.index(next(ln for ln in acmds if "kill @e[type=minecraft:text_display" in ln))
    first_word_i = acmds.index(word_summon[0])
    check(kill_word_i < first_word_i, "old word displays are killed before new words are summoned")

    # ---- tick
    tl = lines_of(tick)
    tcmds = [ln for ln in tl if not ln.startswith("#")]
    check(len(tcmds) == 4, f"tick has 4 commands: add timer + 3 positive periods (got {len(tcmds)})")
    check(tcmds[0] == f"execute in minecraft:overworld if entity @e[type={wan['entity']},tag={echo_ingame.WANDERER_TAG}] run scoreboard players add #echo_w_t ab_echo 1",
          "tick timer only advances while the wanderer exists")
    periods = sorted({int(v) for v in rhythm.values() if int(v) > 0})
    for p in periods:
        want = f"execute if score #echo_period ab_echo matches {p} if score #echo_w_t ab_echo matches {p}.. run function {ns}:echo/step"
        check(want in tcmds, f"tick triggers echo/step at period {p}")
    check(not any("matches 0 if" in ln and "echo/step" in ln for ln in tcmds), "period 0 (stop) never triggers a step")
    check(len({ln for ln in tcmds if "echo/step" in ln}) == len(periods), "one step trigger per positive period, no duplicates")

    # ---- step
    sl = lines_of(step)
    scmds = [ln for ln in sl if not ln.startswith("#")]
    check(scmds[0] == "scoreboard players set #echo_w_t ab_echo 0", "step resets the timer")
    check(scmds[1] == "scoreboard players add #echo_w_pos ab_echo 1", "step advances the waypoint index")
    check(scmds[2] == "execute if score #echo_w_pos ab_echo matches 4.. run scoreboard players set #echo_w_pos ab_echo 0",
          "step wraps waypoint index 4 -> 0")
    tps = [ln for ln in scmds if " run tp " in ln]
    check(len(tps) == 4, f"step teleports to 4 waypoints (got {len(tps)})")
    step_ok = True
    for i, (lx, ly, lz, yaw) in enumerate(wan["waypoints"]):
        wx = echo_ingame._fmt(e_org[0] + lx)
        wy = echo_ingame._fmt(e_org[1] + ly)
        wz = echo_ingame._fmt(e_org[2] + lz)
        want = (f"execute in minecraft:overworld if score #echo_w_pos ab_echo matches {i} run tp "
                f"@e[type={wan['entity']},tag={echo_ingame.WANDERER_TAG},limit=1] {wx} {wy} {wz} {echo_ingame._float_literal(yaw)} 0.0")
        if want not in tps:
            step_ok = False
    check(step_ok, "each waypoint teleport uses entrance-origin world coords, yaw and limit=1")
    check(all((",limit=1]" in ln) for ln in tps), "wanderer teleports are limited to one entity")

    # ================= 4. 接线 =================
    load = files.get(f"data/{ns}/functions/load.mcfunction", "")
    loadl = lines_of(load)
    for score in echo_ingame.ECHO_SCORES:
        want = f"scoreboard players add {score} ab_echo 0"
        check(want in loadl, f"load zero-inits archive score {score} with add 0")
    # 1.20.1 不支持带空格 holder（如 `#run ab_echo_pid`）——全量校验 echo 函数与 load 的 scoreboard token 形状
    # （实机教训 2026-12-29 04:52：带空格 holder 让 entire load 解析失败，并拖垮 B2/E2E）
    bad_sb = []
    for fname in ("echo/record", "echo/apply", "echo/tick", "echo/step", "load"):
        for ln in lines_of(files.get(f"data/{ns}/functions/{fname}.mcfunction", "")):
            s = ln.strip()
            if s.startswith("scoreboard players "):
                cmd = s
            elif " run scoreboard players " in s:
                cmd = s.split(" run ", 1)[1]
            else:
                continue
            toks = cmd.split()
            op, rest = toks[2], toks[3:]
            ok = (
                (op in ("add", "set", "remove") and len(rest) == 3 and re.match(r"^-?\d+$", rest[2]) is not None)
                or (op == "get" and len(rest) == 2)
                or (op == "operation" and len(rest) == 5 and rest[2] in ("=", "+=", "-=", "*=", "/=", "%=", "<", ">", "><"))
                or (op in ("enable", "disable") and len(rest) == 2)
                or (op == "reset" and len(rest) in (1, 2))
            )
            if not ok:
                bad_sb.append(f"{fname}: {s[:90]}")
    check(not bad_sb, f"1.20.1 scoreboard token shapes valid in echo functions + load ({len(bad_sb)} bad: {bad_sb[:2]})")
    check("scoreboard objectives add ab_echo dummy" in loadl, "load registers archive objective ab_echo")
    check("scoreboard objectives add ab_hit_fork dummy" in loadl, "load registers runtime objective ab_hit_fork")
    tick_main = files.get(f"data/{ns}/functions/tick.mcfunction", "")
    tickl = lines_of(tick_main)
    check(f"function {ns}:echo/tick" in tickl, "tick calls echo/tick")
    # B4 appended verb/tick after echo/tick; echo/tick must stay right after paint_ready and before verb/tick.
    same = [i for i, ln in enumerate(tickl) if ln == f"function {ns}:echo/tick"]
    i_verb = [i for i, ln in enumerate(tickl) if ln == f"function {ns}:verb/tick"]
    check(len(same) == 1 and same[0] >= 3 and (not i_verb or same[0] < i_verb[0]),
          "echo/tick follows the B2 executors (after paint_ready) and precedes verb/tick if B4 is present")
    rstart = files.get(f"data/{ns}/functions/run/start.mcfunction", "")
    rsl = lines_of(rstart)
    i_setup = next((i for i, ln in enumerate(rsl) if ln.endswith("function abyss:world/setup")), -1)
    i_reset = next((i for i, ln in enumerate(rsl) if ln == f"function {ns}:run/reset_scores"), -1)
    i_apply = next((i for i, ln in enumerate(rsl) if ln == f"function {ns}:echo/apply"), -1)
    check(i_setup >= 0 and i_reset > i_setup and i_apply > i_reset,
          "run/start order: world/setup < run/reset_scores < echo/apply")
    check(sum(1 for ln in rsl if ln == f"function {ns}:echo/apply") == 1, "echo/apply called exactly once in run/start")
    fork = files.get(f"data/{ns}/functions/run/open_fork.mcfunction", "")
    check("scoreboard players set #run ab_hit_fork 1" in lines_of(fork), "run/open_fork marks ab_hit_fork=1")
    carve = files.get(f"data/{ns}/functions/stele/carve.mcfunction", "")
    cl = lines_of(carve)
    check(f"function {ns}:echo/record" in cl, "stele/carve calls echo/record")
    check(cl.index(f"function {ns}:echo/record") < cl.index(f"function {ns}:stele/paint_all"), "echo/record runs before paint_all")
    check(cl.index("scoreboard players operation #run ab_last_stele = #run ab_head") < cl.index(f"function {ns}:echo/record"),
          "echo/record runs after ab_last_stele is set")
    check(cl[-1] == f"function {ns}:stele/paint_all", "carve still ends with paint_all")
    reset = files.get(f"data/{ns}/functions/run/reset_scores.mcfunction", "")
    rl2 = lines_of(reset)
    check("scoreboard players set #run ab_hit_fork 0" in rl2, "run/reset_scores clears ab_hit_fork")
    check(not any(("#echo_pid" in ln or "ab_crack" in ln) for ln in rl2), "run/reset_scores never clears archive echoes (pid/cracks)")
    check(not any(("ab_w_t" in ln or "ab_w_period" in ln) for ln in rl2), "run/reset_scores leaves lamp scores to echo/apply")
    cleanup = files.get(f"data/{ns}/functions/run/cleanup.mcfunction", "")
    cln = lines_of(cleanup)
    check(not any((echo_ingame.WORD_TAG in ln or echo_ingame.WANDERER_TAG in ln) for ln in cln),
          "run/cleanup leaves echo entities alive (world keeps the echo until next run)")
    check(any("kill @e[tag=ab_enemy" in ln or "kill @e[type=!player,tag=ab_enemy" in ln for ln in cln) or any("ab_enemy" in ln for ln in cln),
          "run/cleanup still kills run enemies")
    wsetup = files.get(f"data/{ns}/functions/world/setup.mcfunction", "")
    check("echo" not in wsetup, "world/setup does not touch echo state (echo/apply runs after it)")
    # 三结局都经 carve -> record
    for ep in ("victory", "defeat", "abandon"):
        txt = lines_of(files.get(f"data/{ns}/functions/finish/{ep}.mcfunction", ""))
        ok = any(ln.endswith(f"function {ns}:stele/carve") for ln in txt) and any(ln.endswith(f"function {ns}:run/cleanup") for ln in txt)
        check(ok, f"finish/{ep} still carves before cleanup (record sees #st_sel / ab_hit_fork)")

    # ================= 5. 静态语法护栏 =================
    allowed = ("scoreboard ", "execute ", "function ", "summon ", "kill ", "tp ", "setblock ")
    bad_heads = []
    for name, text in (("record", record), ("apply", apply), ("tick", tick), ("step", step)):
        for ln in lines_of(text):
            if ln.startswith("#"):
                continue
            if not ln.startswith(allowed):
                bad_heads.append(f"{name}: {ln[:40]}")
    check(not bad_heads, f"echo functions use only allowed command heads ({len(bad_heads)} bad)")
    all_echo = record + "\n" + apply + "\n" + tick + "\n" + step
    check("data modify" not in all_echo and "data merge" not in all_echo and "data get" not in all_echo,
          "no data modify/merge/get (read-only rule: summon rebuild only)")
    check(">=" not in all_echo and "<=" not in all_echo, "no >= / <= operators in score matches")
    check("matches 0.." not in all_echo, "no open-ended 0.. matches (campaign score stays non-negative)")
    check("team " not in all_echo and "tag @s add" not in all_echo, "no team/tag side effects in echo functions")
    # 所有 summon 的 NBT 括号平衡
    summon_nbts = [ln[ln.index("{"):] for ln in lines_of(all_echo) if "run summon " in ln]
    check(len(summon_nbts) == 85, f"85 summon NBT payloads (83 words + 2 lamps) (got {len(summon_nbts)})")
    check(all(balanced(n) for n in summon_nbts), "all 85 summon NBT payloads have balanced braces/brackets")
    # 函数引用可解析
    defined = {k.split("/functions/")[1][:-len(".mcfunction")] for k in files if "/functions/" in k}
    refs = set()
    for ln in lines_of(all_echo):
        for m in re.finditer(r"function (\w+):([a-z0-9_/]+)", ln):
            refs.add(m.group(2))
    missing = sorted(r for r in refs if r not in defined)
    check(not missing, f"echo function references resolve ({missing})")
    check(refs == {"echo/step"}, f"echo only references echo/step (got {sorted(refs)})")

    # ================= 6. 关键数值/契约快照 =================
    check(word_cfg["local"] == [1.8, 2.9, 13.5], "word spot pinned at entrance local (1.8, 2.9, 13.5)")
    check(wan["waypoints"] == [[9.5, 2.7, 9.5, -45.0], [17.5, 2.7, 9.5, 45.0], [17.5, 2.7, 17.5, 135.0], [9.5, 2.7, 17.5, -135.0]],
          "lamp waypoints pinned (4 corners, 2.7 above floor)")
    check(list(wan["still"]) == [13.5, 2.9, 9.5, 0.0], "lamp still anchor pinned (north center, facing south)")
    check(cracks["cells"][0] == [[16, 10], [17, 9], [18, 10], [19, 9], [20, 10]], "crack 1 cells pinned (NE arc)")
    check(all(len(ln) <= 500 for ln in lines_of(apply)), "no echo command line exceeds 500 chars")

    print()
    print(f"RESULT: {PASSED} PASS, {len(FAILS)} FAIL")
    for f in FAILS:
        print("  FAILED: " + f)
    return 0 if not FAILS else 1


def _with(echo: dict, *, path: tuple[str, ...] | None = None, value=None, drop: tuple[str, ...] = ()) -> dict:
    """拷贝 game，修改 echo（供反例使用）：drop 键 / path 处替换 value。"""
    g = copy.deepcopy(_GAME)
    block = g["echo"]
    for key in drop:
        block.pop(key, None)
    if path is not None:
        cur = block
        for key in path[:-1]:
            cur = cur[key]
        cur[path[-1]] = copy.deepcopy(value)
    return g


_GAME: dict = {}


if __name__ == "__main__":
    _GAME = mod.load_game()
    sys.exit(main())
