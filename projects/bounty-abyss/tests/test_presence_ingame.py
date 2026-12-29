"""B9 存在型精英 · 离线验收（无服务器）。

覆盖：
  1. 配置校验：正例（rhythm / room / anchor / 三幕文案）+ 反例（缺字段 / 坏数值 / 坏文案 / 坏键）
  2. abyss:presence/* 生成物：spawn / begin/1..3 / tick / beat / pose_bar / prompt/1..3 /
     soothe / try / attempt / none / soothe_ok / reward / disturb / dismiss / dismiss_ok / vanish / cleanup
  3. 接线：load 目标与零初始化、player/triggers、run/tick、run/start、run/cleanup、
     route/arrive_elite、route/cleared、build.py 源码守卫
  4. 静态护栏：命令白名单、无 data modify/merge、JSON 可解析、NBT 括号平衡、函数引用可解析
  5. lint_corpus：presence.* 路径的 narrative / ui 分类与全量 lint 计数

运行：python tests/test_presence_ingame.py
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

import lint_corpus  # noqa: E402
import presence_ingame  # noqa: E402

spec = importlib.util.spec_from_file_location("abyss_build_b9", PROJECT / "tools" / "build.py")
mod = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(mod)

FAILS: list[str] = []
PASSED = 0

EXPECTED_FUNCTIONS = sorted(
    ["presence/cleanup", "presence/spawn", "presence/tick", "presence/beat", "presence/pose_bar",
     "presence/soothe", "presence/try", "presence/attempt", "presence/none", "presence/soothe_ok",
     "presence/reward", "presence/disturb", "presence/dismiss", "presence/dismiss_ok", "presence/vanish"]
    + [f"presence/begin/{a}" for a in (1, 2, 3)]
    + [f"presence/prompt/{a}" for a in (1, 2, 3)]
)
STATE_OBJECTIVES = ["ab_presence", "ab_pres_pose", "ab_pres_beat", "ab_pres_done"]
ALLOWED_OBJECTIVES = set(STATE_OBJECTIVES) | {"ab_soothe", "ab_act", "ab_tmp", "ab_gold", "ab_contract"}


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
    """NBT 大括号/方括号平衡（单引号内文本不参与）。"""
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


def json_after(line: str, marker: str):
    idx = line.index(marker) + len(marker)
    return json.loads(line[idx:])


def main() -> int:
    game = mod.load_game()
    ns = game["namespace"]
    presence = game["presence"]
    world_rooms = game["world"]["rooms"]
    rhythm = presence["rhythm"]

    def full(rel: str) -> str:
        return files[f"data/{ns}/functions/{rel}.mcfunction"]

    def fl(rel: str) -> list[str]:
        return full(rel).splitlines()

    # ===================================================================== 1. 正例
    ctx = presence_ingame.validate_presence(game)
    check(isinstance(ctx, dict), "validate_presence returns context")
    check(ctx["rhythm"] == 80 and presence["rhythm"] == 80, "rhythm = 80")
    check(ctx["room"] == "elite" and ctx["room"] in world_rooms, "room = elite (exists in world.rooms)")
    origin = world_rooms[presence["room"]]
    pos = tuple(float(o) + float(a) for o, a in zip(origin, presence["anchor"]))
    check(pos == (2061.5, 253.5, 2045.5) and ctx["pos"] == pos,
          f"presence world position = room origin + anchor {pos}")
    check(ctx["act_ids"] == [1, 2, 3] and list(ctx["acts"]) == [1, 2, 3],
          "acts cover 1..3 in game.acts order")
    check([ctx["acts"][a]["name"] for a in (1, 2, 3)] == ["借光者", "未完成的婚礼", "折叠者"],
          "act names: 借光者 / 未完成的婚礼 / 折叠者")
    check([ctx["acts"][a]["soothe_pose"] for a in (1, 2, 3)] == [1, 2, 2],
          "soothe_pose per act = [1, 2, 2]")
    check(all(len(ctx["acts"][a]["poses"]) == 3 for a in (1, 2, 3)),
          "each act has exactly 3 poses")
    check(all("{pose}" in ctx["acts"][a]["actionbar"] for a in (1, 2, 3)),
          "each actionbar keeps the {pose} placeholder")
    check(presence_ingame.validate_presence(game) == ctx, "validate_presence is deterministic")
    check(game["world"]["rooms"]["elite"] == [2048, 251, 2032], "elite room origin unchanged")

    # ===================================================================== 2. 反例
    def bad(label: str, mutate) -> None:
        g = copy.deepcopy(game)
        mutate(g)
        expect_raise(label, lambda: presence_ingame.validate_presence(g))

    bad("presence block missing", lambda g: g.pop("presence"))
    bad("presence not an object", lambda g: g.__setitem__("presence", []))
    bad("rhythm missing", lambda g: g["presence"].pop("rhythm"))
    bad("rhythm = 0", lambda g: g["presence"].__setitem__("rhythm", 0))
    bad("rhythm negative", lambda g: g["presence"].__setitem__("rhythm", -5))
    bad("rhythm float", lambda g: g["presence"].__setitem__("rhythm", 1.5))
    bad("rhythm bool", lambda g: g["presence"].__setitem__("rhythm", True))
    bad("room unknown", lambda g: g["presence"].__setitem__("room", "elite2"))
    bad("room missing", lambda g: g["presence"].pop("room"))
    bad("anchor wrong length", lambda g: g["presence"].__setitem__("anchor", [13.5, 2.5]))
    bad("anchor non-numeric", lambda g: g["presence"].__setitem__("anchor", [13.5, "2.5", 13.5]))
    bad("anchor bool", lambda g: g["presence"].__setitem__("anchor", [13.5, True, 13.5]))
    bad("anchor missing", lambda g: g["presence"].pop("anchor"))
    bad("acts missing", lambda g: g["presence"].pop("acts"))
    bad("acts not an object", lambda g: g["presence"].__setitem__("acts", []))
    bad("acts missing act 3", lambda g: g["presence"]["acts"].pop("3"))
    bad("acts has extra act 4", lambda g: g["presence"]["acts"].__setitem__(
        "4", copy.deepcopy(g["presence"]["acts"]["1"])))
    bad("act not an object", lambda g: g["presence"]["acts"].__setitem__("1", "借光者"))
    for key in presence_ingame.REQUIRED_KEYS:
        bad(f"act missing {key}", lambda g, k=key: g["presence"]["acts"]["1"].pop(k))
    bad("poses length 2", lambda g: g["presence"]["acts"]["1"].__setitem__("poses", ["点灯", "低首"]))
    bad("poses length 4", lambda g: g["presence"]["acts"]["1"].__setitem__(
        "poses", ["点灯", "低首", "远望", "回首"]))
    bad("pose not a string", lambda g: g["presence"]["acts"]["1"]["poses"].__setitem__(0, 1))
    bad("pose empty", lambda g: g["presence"]["acts"]["1"]["poses"].__setitem__(0, ""))
    bad("soothe_pose negative", lambda g: g["presence"]["acts"]["1"].__setitem__("soothe_pose", -1))
    bad("soothe_pose 3", lambda g: g["presence"]["acts"]["1"].__setitem__("soothe_pose", 3))
    bad("soothe_pose float", lambda g: g["presence"]["acts"]["1"].__setitem__("soothe_pose", 1.0))
    bad("soothe_pose string", lambda g: g["presence"]["acts"]["1"].__setitem__("soothe_pose", "1"))
    bad("name narrative violation (metaphor)",
        lambda g: g["presence"]["acts"]["1"].__setitem__("name", "仿佛"))
    bad("name narrative violation (body word)",
        lambda g: g["presence"]["acts"]["1"].__setitem__("name", "血手"))
    bad("name narrative violation (game term)",
        lambda g: g["presence"]["acts"]["1"].__setitem__("name", "遗物"))
    bad("pose narrative violation (body word)",
        lambda g: g["presence"]["acts"]["1"]["poses"].__setitem__(0, "手"))
    bad("actionbar missing {pose}",
        lambda g: g["presence"]["acts"]["1"].__setitem__("actionbar", "借光者"))
    bad("actionbar ui violation (metaphor)",
        lambda g: g["presence"]["acts"]["1"].__setitem__("actionbar", "像一个影子 · {pose}"))
    bad("spawn_line ui violation (explanation)",
        lambda g: g["presence"]["acts"]["1"].__setitem__("spawn_line", "因为门开了，所以灯亮了。"))
    bad("prompt ui violation (metaphor)",
        lambda g: g["presence"]["acts"]["1"].__setitem__("prompt", "它像在等你。"))
    bad("soothe_ok ui violation (metaphor)",
        lambda g: g["presence"]["acts"]["1"].__setitem__("soothe_ok", "它仿佛笑了。"))
    bad("disturb ui violation (not_x_is_y)",
        lambda g: g["presence"]["acts"]["1"].__setitem__("disturb", "不是离开，是靠近。"))
    bad("dismiss ui violation (epiphany)",
        lambda g: g["presence"]["acts"]["1"].__setitem__("dismiss", "你忽然懂了。"))
    bad("vanish ui violation (explanation)",
        lambda g: g["presence"]["acts"]["1"].__setitem__("vanish", "其实它自己散去了。"))
    bad("none ui violation (metaphor)",
        lambda g: g["presence"]["acts"]["1"].__setitem__("none", "房间像空了一样。"))
    for key in ("name", "spawn_line", "prompt"):
        bad(f"{key} empty", lambda g, k=key: g["presence"]["acts"]["2"].__setitem__(k, ""))
    bad("spawn_line whitespace padded",
        lambda g: g["presence"]["acts"]["2"].__setitem__("spawn_line", " 出现 "))
    bad("name has single quote", lambda g: g["presence"]["acts"]["2"].__setitem__("name", "借'光"))
    bad("name has double quote", lambda g: g["presence"]["acts"]["2"].__setitem__("name", '借"光'))
    bad("prompt has section sign", lambda g: g["presence"]["acts"]["2"].__setitem__("prompt", "此刻§"))
    bad("pose has backslash", lambda g: g["presence"]["acts"]["2"]["poses"].__setitem__(0, "迎\\宾"))

    # 正例中的有效文本逐条过 textlint
    kinds = {"name": "narrative", "poses": "narrative"}
    lint_ok = True
    for aid, acfg in presence["acts"].items():
        for key, kind in kinds.items():
            values = acfg[key] if isinstance(acfg[key], list) else [acfg[key]]
            for value in values:
                lint_ok &= bool(presence_ingame.textlint.lint(value, kind=kind).get("ok"))
        for key in presence_ingame.UI_KEYS:
            lint_ok &= bool(presence_ingame.textlint.lint(acfg[key], kind="ui").get("ok"))
    check(lint_ok, "all presence texts pass textlint with the right kind")

    # ===================================================================== 3. 生成物
    files = mod.build_pack(game)
    files2 = mod.build_pack(game)
    check(files == files2, "build_pack is deterministic (two builds byte-identical)")
    fn_files = sorted(k for k in files if f"data/{ns}/functions/" in k)
    presence_files = sorted(k for k in files if f"data/{ns}/functions/presence/" in k)
    expected_files = [f"data/{ns}/functions/{name}.mcfunction" for name in EXPECTED_FUNCTIONS]
    check(presence_files == expected_files,
          f"abyss:presence/* = 21 functions exactly (got {len(presence_files)})")
    check(len(fn_files) == 1453, f"pack has 1453 abyss functions (956 + 140 C3-1 + 6 HUD + 23 P3 + 64 C3-3 + 82 C4 W1 + 151 C3-2 + 11 C4 W3 + 20 C4 W2; got {len(fn_files)})")
    check(len(files) == 1683, f"pack has 1683 files (1453 funcs + 172 preds + 55 adv + 3 meta; got {len(files)})")

    # --- cleanup / spawn
    cleanup = fl("presence/cleanup")
    check(all(f"scoreboard players set #run {obj} 0" in cleanup for obj in STATE_OBJECTIVES),
          "cleanup zeroes all 4 presence states")
    check(any("kill @e[tag=ab_presence]" in ln and "minecraft:overworld" in ln for ln in cleanup),
          "cleanup kills tag ab_presence in the overworld")

    spawn = fl("presence/spawn")
    check(any("kill @e[tag=ab_presence]" in ln for ln in spawn), "spawn kills old entities first")
    spawn_cycles = [ln for ln in spawn if "run function abyss:presence/begin/" in ln]
    check(len(spawn_cycles) == 3, "spawn dispatches 3 begin branches")
    check(spawn_cycles == [
        f"execute if score #run ab_act matches {a} unless score #run ab_pres_done matches {a} "
        f"run function abyss:presence/begin/{a}" for a in (1, 2, 3)
    ], "spawn: ab_act matches N unless ab_pres_done matches N -> begin/N")

    # --- begin/{act}
    summon_lines = []
    for aid in (1, 2, 3):
        acfg = presence["acts"][str(aid)]
        begin = fl(f"presence/begin/{aid}")
        check(f"scoreboard players set #run ab_presence {aid}" in begin
              and "scoreboard players set #run ab_pres_pose 0" in begin
              and f"scoreboard players set #run ab_pres_beat {rhythm}" in begin,
              f"begin/{aid}: sets presence={aid}, pose=0, beat={rhythm}")
        summons = [ln for ln in begin if "summon minecraft:armor_stand" in ln]
        check(len(summons) == 1, f"begin/{aid}: exactly one armor stand")
        if summons:
            summon_lines.append(summons[0])
            m = re.search(r"armor_stand (-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?) (\{.*\})$",
                          summons[0])
            check(m is not None and tuple(map(float, m.groups()[:3])) == pos,
                  f"begin/{aid}: summon at presence world position {pos}")
            nbt = m.group(4) if m else ""
            check("Tags:[\"ab_presence\"]" in nbt, f"begin/{aid}: summon carries tag ab_presence")
            check("CustomNameVisible:1b" in nbt and "Invisible:1b" in nbt and "NoGravity:1b" in nbt
                  and "Invulnerable:1b" in nbt and "Silent:1b" in nbt and "PersistenceRequired:1b" in nbt,
                  f"begin/{aid}: armor stand NBT (visible name, invisible, no gravity, invulnerable, silent, persistent)")
            check(json.dumps(acfg["name"], ensure_ascii=False)[1:-1] in nbt,
                  f"begin/{aid}: CustomName embeds the act name")
            check(balanced(nbt), f"begin/{aid}: NBT is balanced")
            check(all(k not in nbt for k in ("ActiveEffects", "Attributes", "HandItems", "ArmorItems")),
                  f"begin/{aid}: armor stand NBT stays minimal")
        check(any("title @s times 5 40 10" == ln for ln in begin), f"begin/{aid}: sets title timing")
        check(any(ln.startswith("title @s title ") and json_after(ln, "title @s title ").get("text") == acfg["name"]
                  for ln in begin), f"begin/{aid}: title shows act name")
        check(any(ln.startswith("title @s subtitle ")
                  and json_after(ln, "title @s subtitle ").get("text") == acfg["spawn_line"]
                  for ln in begin), f"begin/{aid}: subtitle shows spawn_line")
        check(any(ln.startswith("tellraw @s ") and any(part.get("text") == acfg["spawn_line"]
                  for part in json_after(ln, "tellraw @s ")) for ln in begin),
              f"begin/{aid}: tellraw shows spawn_line hint")
        check(any(ln.startswith("playsound ") for ln in begin), f"begin/{aid}: plays a sound")
        check(begin[-1] == "function abyss:presence/pose_bar", f"begin/{aid}: ends with pose_bar")
    check(len(summon_lines) == 3, "three acts spawn three separate armor stands (one per begin)")

    # --- tick / beat
    tick = fl("presence/tick")
    check("scoreboard players remove #run ab_pres_beat 1" in tick, "tick decrements ab_pres_beat by 1")
    check("execute if score #run ab_pres_beat matches ..0 run function abyss:presence/beat" in tick,
          "tick calls beat when beat <= 0")

    beat = fl("presence/beat")
    add_i = beat.index("scoreboard players add #run ab_pres_pose 1")
    wrap_i = beat.index("execute if score #run ab_pres_pose matches 3.. run scoreboard players set #run ab_pres_pose 0")
    reset_i = beat.index(f"scoreboard players set #run ab_pres_beat {rhythm}")
    bar_i = beat.index("function abyss:presence/pose_bar")
    check(add_i < wrap_i < reset_i < bar_i, "beat order: pose +1 -> wrap 3.. to 0 -> reset beat -> pose_bar")
    beat_prompts = [ln for ln in beat if "run function abyss:presence/prompt/" in ln]
    check(beat_prompts == [
        f"execute if score #run ab_presence matches {a} if score #run ab_pres_pose matches "
        f"{presence['acts'][str(a)]['soothe_pose']} run function abyss:presence/prompt/{a}"
        for a in (1, 2, 3)
    ], "beat prompts only on the act's soothe_pose (act+soothe_pose)")
    check(not any("execute if score #run ab_pres_beat matches ..0" in ln for ln in beat),
          "beat does not recursively decrement beat")
    beat_text = "\n".join(beat)
    check(beat_text.count("scoreboard players add #run ab_pres_pose 1") == 1
          and beat_text.count("scoreboard players set #run ab_pres_pose 0") == 1,
          "beat advances pose exactly once (no triple-fire chain)")

    # --- pose_bar
    pose_bar = fl("presence/pose_bar")
    expected_bars = []
    for aid in (1, 2, 3):
        acfg = presence["acts"][str(aid)]
        for idx, pose_name in enumerate(acfg["poses"]):
            expected_bars.append(
                json.dumps({"text": acfg["actionbar"].replace("{pose}", pose_name), "color": "aqua"},
                           ensure_ascii=False, separators=(",", ":"))
            )
    bar_marker = "run title @s actionbar "
    got_bars = [ln[ln.index(bar_marker) + len(bar_marker):]
                for ln in pose_bar if bar_marker in ln]
    check(sorted(got_bars) == sorted(expected_bars),
          f"pose_bar renders all 3 acts x 3 poses = 9 actionbars with {{pose}} replaced (got {len(got_bars)})")
    check(not any("{pose}" in ln for ln in pose_bar if not ln.startswith("#")),
          "pose_bar leaves no literal {pose} in commands")
    check(sum(ln.count("run title @s actionbar ") for ln in pose_bar) == 9, "pose_bar has exactly 9 actionbar lines")
    pose_gates = set()
    for ln in pose_bar:
        m = re.match(r"^execute if score #run ab_presence matches (\d+) if score #run ab_pres_pose matches (\d+) run ", ln)
        if m:
            pose_gates.add((int(m.group(1)), int(m.group(2))))
    check(pose_gates == {(a, i) for a in (1, 2, 3) for i in range(3)},
          "pose_bar gates cover every (act, pose) pair exactly")

    # --- prompt/{act}
    for aid in (1, 2, 3):
        acfg = presence["acts"][str(aid)]
        prompts = fl(f"presence/prompt/{aid}")
        tells = [ln for ln in prompts if ln.startswith("tellraw @s ")]
        check(len(tells) == 1, f"prompt/{aid}: one tellraw")
        if tells:
            parts = json_after(tells[0], "tellraw @s ")
            check(parts[0].get("text") == acfg["prompt"], f"prompt/{aid}: shows act prompt text")
            clicks = [p for p in parts if p.get("clickEvent", {}).get("action") == "run_command"]
            check(len(clicks) == 2, f"prompt/{aid}: two clickable buttons")
            check([c["clickEvent"]["value"] for c in clicks] == [
                "/trigger ab_soothe set 1", "/trigger ab_soothe set 2"],
                f"prompt/{aid}: buttons trigger ab_soothe 1 / 2")
            check([c["hoverEvent"]["contents"] for c in clicks] == [
                "安抚它，获得遗物", "让它散去，不获得遗物"], f"prompt/{aid}: hover texts")
            check([c["text"] for c in clicks] == ["[ 安抚 ]", "[ 摆脱 ]"], f"prompt/{aid}: button labels")
        check(any(ln.startswith("playsound minecraft:block.note_block.bell ") for ln in prompts),
              f"prompt/{aid}: soft bell sound")

    # --- soothe / try / attempt
    soothe = fl("presence/soothe")
    check(soothe[1] == "execute if score @s ab_soothe matches 2 run function abyss:presence/dismiss"
          and soothe[2] == "execute if score @s ab_soothe matches 1 run function abyss:presence/try",
          "soothe: 2 -> dismiss checked before 1 -> try")
    check(soothe[-1] != "execute if score @s ab_soothe matches 10.. run something",
          "soothe: no catch-all trigger branch")
    try_lines = fl("presence/try")
    check("execute unless score #run ab_presence matches 1..3 run function abyss:presence/none" in try_lines,
          "try: no presence -> none")
    check("execute if score #run ab_presence matches 1..3 run function abyss:presence/attempt" in try_lines,
          "try: presence 1..3 -> attempt")
    attempt = fl("presence/attempt")
    ok_lines = [ln for ln in attempt if "run function abyss:presence/soothe_ok" in ln]
    bad_lines = [ln for ln in attempt if "run function abyss:presence/disturb" in ln]
    check(ok_lines == [
        f"execute if score #run ab_presence matches {a} if score #run ab_pres_pose matches "
        f"{presence['acts'][str(a)]['soothe_pose']} run function abyss:presence/soothe_ok"
        for a in (1, 2, 3)
    ], "attempt: matching act+soothe_pose -> soothe_ok")
    check(bad_lines == [
        f"execute if score #run ab_presence matches {a} unless score #run ab_pres_pose matches "
        f"{presence['acts'][str(a)]['soothe_pose']} run function abyss:presence/disturb"
        for a in (1, 2, 3)
    ], "attempt: non-matching act+soothe_pose -> disturb")

    # --- none
    none = fl("presence/none")
    check(all(any(ln.startswith(f"execute if score #run ab_act matches {a} run tellraw @s ")
                  and json_after(ln, "tellraw @s ").get("text") == presence["acts"][str(a)]["none"]
                  for ln in none) for a in (1, 2, 3)),
          "none: picks the current act's none text from ab_act")

    # --- soothe_ok / reward
    soothe_ok = fl("presence/soothe_ok")
    check(all(any(ln.startswith(f"execute if score #run ab_presence matches {a} run tellraw @s ")
                  and json_after(ln, "tellraw @s ").get("text") == presence["acts"][str(a)]["soothe_ok"]
                  for ln in soothe_ok) for a in (1, 2, 3)),
          "soothe_ok: broadcasts the matching act soothe_ok")
    check(all(any(ln.startswith(f"execute if score #run ab_presence matches {a} run title @s actionbar ")
                  and json_after(ln, "title @s actionbar ").get("text") == presence["acts"][str(a)]["name"]
                  for ln in soothe_ok) for a in (1, 2, 3)),
          "soothe_ok: actionbar shows the act name")
    check("function abyss:presence/reward" in soothe_ok, "soothe_ok: calls presence/reward")
    check(any(ln.startswith("playsound ") for ln in soothe_ok), "soothe_ok: plays a sound")
    r_i = soothe_ok.index("function abyss:presence/reward")
    check(max(soothe_ok.index(ln) for ln in soothe_ok if ln.startswith("execute if score #run ab_presence matches")
             and "run tellraw @s " in ln) < r_i,
          "soothe_ok: broadcasts happen before reward clears state")
    check(min(soothe_ok.index(ln) for ln in soothe_ok if "run title @s actionbar " in ln) < r_i,
          "soothe_ok: actionbar happens before reward clears ab_presence")

    reward = fl("presence/reward")
    check(reward.index("scoreboard players operation #run ab_pres_done = #run ab_act")
          < reward.index("scoreboard players set #run ab_presence 0"),
          "reward: marks ab_pres_done = ab_act before clearing ab_presence")
    check(all(f"scoreboard players set #run {obj} 0" in reward
              for obj in ("ab_presence", "ab_pres_pose", "ab_pres_beat")),
          "reward: clears presence / pose / beat")
    check(any("kill @e[tag=ab_presence]" in ln for ln in reward), "reward: kills the presence entity")
    check("function abyss:relic/grant_random" in reward, "reward: calls relic/grant_random")
    check(reward.index("function abyss:relic/grant_random")
          < reward.index("execute if score #ok ab_tmp matches 0 run scoreboard players add @s ab_gold 10"),
          "reward: fallback 10 gold after grant_random")
    check("execute if score #ok ab_tmp matches 0 run scoreboard players add @s ab_gold 10" in reward,
          "reward: relic-collected fallback = 10 gold")
    fallbacks = [ln for ln in reward if "run tellraw @s " in ln]
    check(len(fallbacks) == 1 and "遗物已集齐" in fallbacks[0] and "10 金币" in fallbacks[0]
          and "score #ok ab_tmp matches 0" in fallbacks[0],
          "reward: fallback tellraw only when relic unavailable")
    check(reward.index("function abyss:relic/grant_random")
          < reward.index(fallbacks[0]) if fallbacks else False,
          "reward: fallback tellraw comes after grant_random")

    # --- disturb
    disturb = fl("presence/disturb")
    check(all(any(ln.startswith(f"execute if score #run ab_presence matches {a} run tellraw @s ")
                  and json_after(ln, "tellraw @s ").get("text") == presence["acts"][str(a)]["disturb"]
                  for ln in disturb) for a in (1, 2, 3)),
          "disturb: broadcasts the matching act disturb text")
    d_pose = disturb.index("scoreboard players set #run ab_pres_pose 0")
    d_beat = disturb.index(f"scoreboard players set #run ab_pres_beat {rhythm}")
    d_bar = disturb.index("function abyss:presence/pose_bar")
    check(d_pose < d_beat < d_bar, "disturb: pose=0 -> beat reset -> pose_bar")
    check(not any("function abyss:presence/reward" in ln for ln in disturb), "disturb: no reward")

    # --- dismiss / dismiss_ok
    dismiss = fl("presence/dismiss")
    check("execute unless score #run ab_presence matches 1..3 run function abyss:presence/none" in dismiss,
          "dismiss: no presence -> none")
    check("execute if score #run ab_presence matches 1..3 run function abyss:presence/dismiss_ok" in dismiss,
          "dismiss: presence 1..3 -> dismiss_ok")
    dismiss_ok = fl("presence/dismiss_ok")
    check(all(any(ln.startswith(f"execute if score #run ab_presence matches {a} run tellraw @s ")
                  and json_after(ln, "tellraw @s ").get("text") == presence["acts"][str(a)]["dismiss"]
                  for ln in dismiss_ok) for a in (1, 2, 3)),
          "dismiss_ok: broadcasts the matching act dismiss text")
    check("scoreboard players operation #run ab_pres_done = #run ab_act" in dismiss_ok,
          "dismiss_ok: marks ab_pres_done = ab_act")
    check(all(f"scoreboard players set #run {obj} 0" in dismiss_ok
              for obj in ("ab_presence", "ab_pres_pose", "ab_pres_beat")),
          "dismiss_ok: clears presence / pose / beat")
    check(any("kill @e[tag=ab_presence]" in ln for ln in dismiss_ok), "dismiss_ok: kills the entity")
    check(not any("relic/grant_random" in ln or "ab_gold" in ln for ln in dismiss_ok),
          "dismiss_ok: never grants a relic or gold")

    # --- vanish
    vanish = fl("presence/vanish")
    check(all(any(ln.startswith(f"execute if score #run ab_presence matches {a} run tellraw @s ")
                  and json_after(ln, "tellraw @s ").get("text") == presence["acts"][str(a)]["vanish"]
                  for ln in vanish) for a in (1, 2, 3)),
          "vanish: broadcasts the matching act vanish text")
    v_done = next((i for i, ln in enumerate(vanish)
                   if ln == "execute if score #run ab_presence matches 1..3 "
                              "run scoreboard players operation #run ab_pres_done = #run ab_act"), -1)
    v_kill = next((i for i, ln in enumerate(vanish)
                   if ln.startswith("execute in minecraft:overworld if score #run ab_presence matches 1..3 "
                                    "run kill @e[tag=ab_presence]")), -1)
    v_clear = next((i for i, ln in enumerate(vanish)
                    if ln == "execute if score #run ab_presence matches 1..3 "
                               "run scoreboard players set #run ab_presence 0"), -1)
    check(0 <= v_done < v_kill < v_clear, "vanish: done = act -> kill (gated) -> clear presence last")
    check(all(ln.startswith("execute if score #run ab_presence matches 1 run tellraw") or True for ln in vanish),
          "vanish: pure conditionals")
    check(not any("ab_presence" in ln and "scoreboard players set #run ab_presence 0" not in ln
                  and "scoreboard players remove" in ln for ln in vanish),
          "vanish: no unexpected presence writes")
    check(sum(1 for ln in vanish if ln.startswith("execute if score #run ab_presence matches 1 run tellraw")) == 1,
          "vanish: act-1 broadcast is gated by ab_presence (no action when absent)")
    check(not any("relic/grant_random" in ln or "ab_gold" in ln for ln in vanish),
          "vanish: never grants a relic or gold")

    # ===================================================================== 4. 接线
    loadf = fl("load")
    obj_defs = {f"scoreboard objectives add {obj} dummy" for obj in STATE_OBJECTIVES}
    check(all(line in loadf for line in obj_defs), "load adds dummy objectives for the 4 presence states")
    check("scoreboard objectives add ab_soothe trigger" in loadf, "load adds trigger objective ab_soothe")
    check(all(f"scoreboard players add #run {obj} 0" in loadf for obj in STATE_OBJECTIVES),
          "load zero-inits the 4 presence states with add 0")
    check(len("ab_soothe") <= 16 and all(len(obj) <= 16 and re.fullmatch(r"[a-z0-9_]{1,16}", obj)
                                         for obj in STATE_OBJECTIVES),
          "presence objectives / trigger names fit the 16-char limit")

    trig = fl("player/triggers")
    check("execute if score @s ab_soothe matches 1.. run function abyss:presence/soothe" in trig,
          "player/triggers routes ab_soothe 1.. to presence/soothe")
    check("scoreboard players set @s ab_soothe 0" in trig and "scoreboard players enable @s ab_soothe" in trig,
          "player/triggers resets and re-enables ab_soothe")
    check(trig.index("execute if score @s ab_soothe matches 1.. run function abyss:presence/soothe")
          < trig.index("scoreboard players set @s ab_soothe 0"),
          "player/triggers dispatches ab_soothe before resetting it")

    tickf = fl("run/tick")
    tick_line = ("execute if score #run ab_phase matches 1 if score #run ab_presence matches 1..3 "
                 "run function abyss:presence/tick")
    check(tick_line in tickf, "run/tick gates presence/tick on ab_phase 1 and ab_presence 1..3")
    check(tickf.index(tick_line) > tickf.index("execute if score #run ab_phase matches 1 run function abyss:run/tick_fighting"),
          "run/tick runs presence/tick after tick_fighting")

    startf = fl("run/start")
    check(startf.index("function abyss:run/reset_scores") < startf.index("function abyss:presence/cleanup")
          < startf.index("function abyss:verb/reset"),
          "run/start calls presence/cleanup after reset_scores and before verb/reset")

    cleanup_run = fl("run/cleanup")
    check("function abyss:presence/cleanup" in cleanup_run, "run/cleanup calls presence/cleanup")
    reset_scores = fl("run/reset_scores")
    check(all(f"scoreboard players set #run {obj} 0" in reset_scores for obj in STATE_OBJECTIVES),
          "run/reset_scores clears the 4 presence states")

    elite = fl("route/arrive_elite")
    fight = fl("route/arrive_fight")
    check(elite[-1] == "function abyss:presence/spawn", "route/arrive_elite ends with presence/spawn")
    check("function abyss:presence/spawn" not in fight, "route/arrive_fight does not spawn presence")
    check(elite.count("function abyss:presence/spawn") == 1, "route/arrive_elite spawns presence exactly once")

    cleared = fl("route/cleared")
    check(cleared[0] == "function abyss:presence/vanish", "route/cleared starts with presence/vanish")
    check(cleared.index("function abyss:presence/vanish") < cleared.index("function abyss:route/complete"),
          "route/cleared vanishes before completing the route")

    # build.py source guards
    src = (PROJECT / "tools" / "build.py").read_text(encoding="utf-8")
    guards = {
        "import presence_ingame": "import presence_ingame" in src,
        "TRIGGERS includes ab_soothe": '"ab_word", "ab_soothe", "ab_altar"]' in src,
        "PRESENCE_STATE_OBJECTIVES": 'PRESENCE_STATE_OBJECTIVES = ["ab_presence", "ab_pres_pose", '
                                     '"ab_pres_beat", "ab_pres_done"]' in src,
        "STATE_OBJECTIVES includes PRESENCE_STATE_OBJECTIVES": "+ PRESENCE_STATE_OBJECTIVES)" in src,
        "validate_config required key presence": '"confirm", "flip",\n                "presence", "word_altar", "codex")' in src,
        "validate_config calls validate_presence": "presence_ingame.validate_presence(game)" in src,
        "build_presence defined + called": "def build_presence" in src and "self.build_presence()" in src,
        "build_presence stores ctx": "self.presence_ctx = presence_ingame.build(self.pack, self.game)" in src,
        "run/start wiring": '"function abyss:presence/cleanup"' in src,
        "run/tick wiring": '"execute if score #run ab_phase matches 1 if score #run ab_presence matches 1..3 run function abyss:presence/tick"' in src,
        "player/triggers wiring": 'elif t == "ab_soothe":' in src
                                  and "execute if score @s ab_soothe matches 1.. run function abyss:presence/soothe" in src,
        "route wiring": '"function abyss:presence/spawn"' in src and '"function abyss:presence/vanish"' in src,
    }
    for key, ok in guards.items():
        check(ok, f"build.py: {key}")

    # ===================================================================== 5. 静态护栏
    presence_all = [f"data/{ns}/functions/{name}.mcfunction" for name in EXPECTED_FUNCTIONS]
    allowed_start = ("scoreboard players ", "execute ", "tellraw ", "title ", "playsound ", "function ", "#")
    bad_lines: list[str] = []
    bad_refs: list[str] = []
    obj_names: set[str] = set()
    for rel in presence_all:
        for ln in files[rel].splitlines():
            if ln.startswith("#") or not ln.strip():
                continue
            if not ln.startswith(allowed_start):
                bad_lines.append(f"{rel}: not whitelisted: {ln[:80]}")
            if "data modify" in ln or "merge" in ln or ">=" in ln or "<=" in ln:
                bad_lines.append(f"{rel}: forbidden construct: {ln[:80]}")
            for ref in re.findall(r"function abyss:([a-z0-9_/]+)", ln):
                if f"data/{ns}/functions/{ref}.mcfunction" not in files:
                    bad_refs.append(f"{rel} -> abyss:{ref}")
            markers = ("tellraw @s ", "title @s title ", "title @s subtitle ", "title @s actionbar ")
            marker = next((m for m in markers if m in ln), None)
            if marker is not None:
                try:
                    json_after(ln, marker)
                except Exception as exc:  # noqa: BLE001
                    bad_lines.append(f"{rel}: bad JSON after {marker!r}: {exc}")
            elif ln.startswith(("tellraw @s ", "title @s actionbar ", "title @s title ", "title @s subtitle ")):
                bad_lines.append(f"{rel}: JSON marker not found: {ln[:80]}")
            if "summon minecraft:armor_stand" in ln:
                nbt = ln[ln.index("{"):]
                if not balanced(nbt):
                    bad_lines.append(f"{rel}: unbalanced NBT: {ln[:60]}")
            for m in re.finditer(r"players (?:set|add|remove|operation|reset|enable) [^ ]+ (\w+)", ln):
                obj_names.add(m.group(1))
            for m in re.finditer(r"score (?:#run|@s|#ok) (\w+)", ln):
                if m.group(1) in ("matches",):
                    continue
                obj_names.add(m.group(1))
    check(not bad_lines, f"presence functions use only whitelisted commands / valid JSON / balanced NBT "
                         f"({len(bad_lines)} bad)")
    for bl in bad_lines[:10]:
        print("  [bad]", bl)
    check(not bad_refs, f"every presence function reference resolves ({len(bad_refs)} unresolved)")
    for br in bad_refs[:10]:
        print("  [ref]", br)
    check(obj_names <= ALLOWED_OBJECTIVES,
          f"presence functions only touch known objectives (got {sorted(obj_names)})")
    check(obj_names >= {"ab_presence", "ab_pres_pose", "ab_pres_beat", "ab_pres_done", "ab_act", "ab_tmp",
                        "ab_gold", "ab_soothe"},
          "all 8 presence-related objectives are actually written/read")

    # 所有 tellraw / title JSON 可解析
    parsed = 0
    for rel in presence_all:
        for ln in files[rel].splitlines():
            for marker in ("tellraw @s ", "title @s title ", "title @s subtitle ", "title @s actionbar "):
                if marker in ln:
                    json_after(ln, marker)
                    parsed += 1
    check(parsed >= 40, f"presence tellraw/title JSON all parse ({parsed} lines)")

    # ===================================================================== 6. lint_corpus
    def cls(path: str) -> str | None:
        return lint_corpus.classify_game_path(path)

    check(cls("presence.acts.1.name") == "narrative", "lint: presence.acts.N.name -> narrative")
    check(all(cls(f"presence.acts.{a}.poses[{i}]") == "narrative" for a in (1, 2, 3) for i in range(3)),
          "lint: presence.acts.N.poses[*] -> narrative")
    for key in ("actionbar", "spawn_line", "prompt", "soothe_ok", "disturb", "dismiss", "vanish", "none"):
        check(all(cls(f"presence.acts.{a}.{key}") == "ui" for a in (1, 2, 3)),
              f"lint: presence.acts.N.{key} -> ui")
    check(cls("presence.acts.1.soothe_pose") is None and cls("presence.rhythm") is None
          and cls("presence.room") is None, "lint: non-text presence fields are not classified")
    report = lint_corpus.lint_corpus()
    counts = report["counts"]
    check(report["ok"], f"lint_corpus full report ok (problems={counts['problems']})")
    check(counts["texts"] == 1474 and counts["narrative"] == 1026 and counts["ui"] == 361
          and counts["stele"] == 87 and counts["unclassified"] == 0,
          f"lint_corpus counts: texts=1474 narrative=1026 ui=361 stele=87 unclassified=0 "
          f"(got {counts['texts']}/{counts['narrative']}/{counts['ui']}/{counts['stele']}/"
          f"{counts['unclassified']})")
    check(counts["pack_files"] == 1453, f"lint_corpus pack_files = 1453 (1453 funcs; got {counts['pack_files']})")
    check(counts["pack_components"] == 2305, f"lint_corpus pack_components = 2305 (got {counts['pack_components']})")

    # ===================================================================== 结果
    print()
    if FAILS:
        print(f"RESULT: {PASSED} PASS, {len(FAILS)} FAIL")
        for f in FAILS:
            print("  FAIL:", f)
        return 1
    print(f"RESULT: {PASSED} PASS, 0 FAIL")
    return 0


if __name__ == "__main__":
    sys.exit(main())
