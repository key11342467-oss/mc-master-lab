#!/usr/bin/env python3
"""B2 营地碑林（Stele Grove）：数据包侧生成与校验。

输入：`tools/stele_pool.json`（b2-pool 产出的 87 条碑文，60 个桶）+ `game.json["stele"]`。
输出（经 build.Pack 写入数据包）：
- `abyss:stele/*`：选碑（roll / choose / quiet_pick）、刻碑（carve）、重绘（paint_ready /
  paint_all / paint/K）、读碑（read_request / read/K / read_show / read_newest）、
  提示（notify / quiet_greet）；
- `data/abyss/advancements/stele_read_{1..12}.json`：右键碑身 interaction 触发读碑（每块碑一个单 criterion 进度，奖励调 `read/{K}` 后撤销；12 条 criteria 合在一个进度里时奖励函数永不触发，探针实测后拆开）；
- `world/setup` 追加行：12 座碑身方块 + interaction 命中箱 + 重绘调用。

设计要点（详见 docs/research/2026-12-29-b2-stele-grove.md）：
- 碑文全量重建：paint_all 先清 `ab_stele_txt` 再按槽位 summon，不做 data modify；
  load 不直接重绘（区块实体载入竞态，见 build.py load 注释）：置 ab_paint_wait=1，
  tick 等 4 个角点 interaction 都出现后调 paint_ready（清标记 + paint_all）；
- 随机选择用「前缀和 + 谓词」：n 选 1 时第 i 个概率 1/(n-i+1)，最后一个兜底；
- 静默：无 owner 但有进行中 run（phase 1..7 或 8）满 200 tick（或 /reload 时发现）刻一块；
  phase 8（死亡待重生）记作 death_{幕}，其余记作 abandon；
- 生成器不含自由碑文：所有可见碑文只来自池；game.json 只提供标题/家族/提示语。

本模块不 import build.py（避免循环依赖）；build.py 负责把本模块接进 finish / relic / route /
event / shop / tick / load / world/setup，并把自己的 ConfigError 统一抛出。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import stele as _stele  # B2 碑文池基线圈（12 事件 / 8 遗物）；C3 新内容扩池后同步 stele.EVENT_KEYS/RELIC_KEYS

NS = "abyss"
SLOT_COUNT = 12
DEFAULT_ROOT = Path(__file__).resolve().parent.parent

MAX_LINE_CHARS = 16
MAX_TEXT_CHARS = 32
MAX_TITLE_CHARS = 24
MAX_FAMILY_CHARS = 3
QUIET_TICKS = 200

FACINGS = {"n": (0.0, -1.0), "s": (0.0, 1.0), "e": (1.0, 0.0), "w": (-1.0, 0.0)}
FAMILY_TAGS = ("white", "death", "abandon", "boss", "avoid", "event", "relic", "shop", "elite", "rest", "fight")
FORBIDDEN_CHARS = ("'", "\\", '"', "{", "}", "§", "\n", "\r", "\t")
COLORS = {
    "black", "dark_blue", "dark_green", "dark_aqua", "dark_red", "dark_purple",
    "gold", "gray", "dark_gray", "blue", "green", "aqua", "red", "light_purple", "yellow", "white",
}
# 与 stele.py 的 AVOID_LABELS 同源：无效果且（标签在表内 或 是第 3 项）即回避项。
AVOID_LABELS = {"离开", "绕开", "不赌", "无视", "不拿", "不碰", "继续赶路"}

REQUIRED_KEYS = (
    "pool", "slots", "ring", "offset", "title_y", "line_ys", "single_y", "scale",
    "title_color", "body_color", "title_format", "families", "messages",
)
REQUIRED_MESSAGES = ("read_hint", "read_empty", "newest_none", "notify", "notify_btn", "notify_hover", "quiet_greet", "help_line")


class SteleConfigError(Exception):
    """碑林配置或池校验失败。"""


def _require(cond: bool, message: str) -> None:
    if not cond:
        raise SteleConfigError(message)


# --------------------------------------------------------------------------- game-level helpers

def clean_effects(fx: Any) -> dict:
    """去掉 0/False/空串后的有效效果字典。"""
    if not isinstance(fx, dict):
        return {}
    return {k: v for k, v in fx.items() if v not in (0, False, None, 0.0, "")}


def is_avoidance(opt: dict, index: int) -> bool:
    """事件选项是否为回避项（无有效效果，且标签属于回避表或是第 3 项）。"""
    return not clean_effects(opt.get("effects")) and (opt.get("label") in AVOID_LABELS or index == 3)


def family_for_bucket(bucket: str) -> str:
    """桶 → 碑额家族（与 FAMILY_TAGS 对应）。"""
    if bucket == "white":
        return "white"
    for tag in ("death", "abandon", "avoid", "event", "relic"):
        if bucket.startswith(tag + "_"):
            return tag
    return bucket  # boss / shop / elite / rest / fight


# --------------------------------------------------------------------------- pool

def load_pool(game: dict, root: Path | str = DEFAULT_ROOT) -> dict:
    stele = game["stele"]
    root = Path(root).resolve()
    rel = stele["pool"]
    _require(isinstance(rel, str) and rel != "" and not Path(rel).is_absolute(),
             "stele.pool 必须是相对项目根的路径")
    path = (root / rel).resolve()
    _require(path == root or root in path.parents, f"stele.pool 越出项目根：{rel}")
    _require(path.is_file(), f"找不到碑文池：{rel}（先跑 b2-pool 的 stele_pool.py --build）")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SteleConfigError(f"碑文池不是合法 JSON：{rel}: {exc}") from exc


def covered_events(game: dict) -> list[dict]:
    """B2 碑文池覆盖的事件（stele.EVENT_KEYS，基线 12 条）。

    C3 新事件（id 13..20）尚未扩碑文池：静默刻碑时它们不进池（回退白碑）；
    扩池时把 key 加进 stele.SIM_EVENTS / stele_pool.EVENT_ENTRY_PLAN 后自动纳入。
    """
    keys = set(_stele.EVENT_KEYS)
    return [ev for ev in sorted(game["events"], key=lambda e: e["id"]) if ev["key"] in keys]


def covered_relics(game: dict) -> list[dict]:
    """B2 碑文池覆盖的遗物（stele.RELIC_KEYS，基线 8 件）；C3 新遗物 9..20 待扩池。"""
    keys = set(_stele.RELIC_KEYS)
    return [r for r in sorted(game["relics"], key=lambda r: r["id"]) if r["key"] in keys]


def expected_bucket_sizes(game: dict) -> dict[str, int]:
    """B2 契约：60 桶 87 条（覆盖基线 12 事件 / 8 遗物）。"""
    events = covered_events(game)
    relics = covered_relics(game)
    sizes: dict[str, int] = {"white": 4, "boss": 3, "shop": 2, "elite": 2, "rest": 2, "fight": 2}
    for act in range(1, int(game["max_acts"]) + 1):
        sizes[f"death_{act}"] = 2
        sizes[f"abandon_{act}"] = 2
    for ev in events:
        sizes[f"avoid_{ev['key']}"] = 1
        sizes[f"event_{ev['key']}"] = 2
    for rel in relics:
        for suffix in ("1", "2", "many"):
            sizes[f"relic_{rel['key']}_{suffix}"] = 1
    return sizes


def _check_text(value: Any, where: str, max_chars: int | None = None) -> None:
    _require(isinstance(value, str) and value != "", f"{where}: 必须是非空字符串")
    for bad in FORBIDDEN_CHARS:
        _require(bad not in value, f"{where}: 含禁用字符 {bad!r}")
    _require(value.strip() == value, f"{where}: 首尾不能有空白")
    if max_chars is not None:
        _require(len(value) <= max_chars, f"{where}: 超过 {max_chars} 字（{len(value)} 字）")


def validate_pool(game: dict, pool: dict) -> None:
    _require(isinstance(pool, dict), "stele_pool.json: 顶层必须是对象")
    _require(pool.get("schema") == 1, "stele_pool.json: schema 必须为 1")
    entries = pool.get("entries")
    buckets = pool.get("buckets")
    _require(isinstance(entries, list), "stele_pool.json: entries 必须是列表")
    _require(isinstance(buckets, dict), "stele_pool.json: buckets 必须是对象")
    _require(pool.get("count") == len(entries),
             f"stele_pool.json: count={pool.get('count')} 与 entries={len(entries)} 不一致")

    expected = expected_bucket_sizes(game)
    _require(set(buckets) == set(expected),
             f"stele 桶集合不符：缺 {sorted(set(expected) - set(buckets))}，多 {sorted(set(buckets) - set(expected))}")
    _require([e.get("id") for e in entries] == list(range(1, len(entries) + 1)),
             "stele_pool.json: entries 必须按 id 1..N 升序连续")

    by_id = {e["id"]: e for e in entries}
    for bucket, want in expected.items():
        got = buckets[bucket]
        _require(isinstance(got, list), f"桶 {bucket}: 必须是 id 列表")
        _require(len(got) == want, f"桶 {bucket}: 期望 {want} 条，实际 {len(got)} 条")
        _require(len(set(got)) == len(got), f"桶 {bucket}: id 重复")
        _require(all(i in by_id for i in got), f"桶 {bucket}: 引用了不存在的 id")
        for pid in got:
            _require(by_id[pid].get("bucket") == bucket,
                     f"条目 {pid} 的 bucket={by_id[pid].get('bucket')!r} 与桶 {bucket} 不符")
    all_ids = [i for ids_ in buckets.values() for i in ids_]
    _require(sorted(all_ids) == list(range(1, len(entries) + 1)), "stele 桶未覆盖全部条目或重复引用")

    events_by_key = {ev["key"]: ev for ev in game["events"]}
    for ev in covered_events(game):
        avoids = [s for s, opt in enumerate(ev["options"], start=1) if is_avoidance(opt, s)]
        _require(len(avoids) >= 1, f"事件 {ev['key']}: 缺少回避项（avoid 桶需要）")

    for e in entries:
        eid = e["id"]
        bucket = e.get("bucket")
        where = f"条目 {eid}（{bucket}）"
        _require(isinstance(bucket, str) and bucket in expected, f"{where}: bucket 非法")
        _check_text(e.get("text"), where, MAX_TEXT_CHARS + 6)
        lines = e.get("lines")
        _require(isinstance(lines, list) and 1 <= len(lines) <= 2, f"{where}: lines 必须是 1..2 行")
        for j, line in enumerate(lines, start=1):
            _check_text(line, f"{where} 第 {j} 行", MAX_LINE_CHARS + 2)
        _require("".join(lines) == e["text"], f"{where}: lines 拼接必须等于 text")
        _require(e.get("chars") == len(e["text"]), f"{where}: chars 必须等于 len(text)={len(e['text'])}")
        _require(e.get("white") is (bucket == "white"), f"{where}: white 标记应为 {bucket == 'white'}")

        if bucket.startswith("event_"):
            key = bucket[len("event_"):]
            ev = events_by_key.get(key)
            _require(ev is not None, f"{where}: 未知事件 key {key!r}")
            opt_i = e.get("option")
            branch = e.get("branch")
            _require(isinstance(opt_i, int) and not isinstance(opt_i, bool) and 1 <= opt_i <= len(ev["options"]),
                     f"{where}: option 必须是 1..{len(ev['options'])} 的整数")
            opt = ev["options"][opt_i - 1]
            if branch == "effects":
                _require("chance" not in opt and not is_avoidance(opt, opt_i) and bool(clean_effects(opt.get("effects"))),
                         f"{where}: branch=effects 要求非概率、非回避且有效果的选项")
            elif branch in ("success", "fail"):
                _require("chance" in opt and bool(clean_effects(opt.get(branch))),
                         f"{where}: branch={branch} 要求概率选项且该分支有效果")
            else:
                _require(False, f"{where}: branch 必须是 effects / success / fail")


# --------------------------------------------------------------------------- config validation

def validate_config(game: dict, root: Path | str = DEFAULT_ROOT) -> dict:
    """校验 game.json["stele"] 与碑文池；返回池。失败抛 SteleConfigError。"""
    _require("stele" in game, "game.json missing key: stele")
    stele = game["stele"]
    _require(isinstance(stele, dict), "stele 必须是对象")
    for key in REQUIRED_KEYS:
        _require(key in stele, f"stele 缺少键: {key}")
    _require(stele["slots"] == SLOT_COUNT, f"stele.slots 必须为 {SLOT_COUNT}")

    world = game["world"]
    camp = world["rooms"].get("camp")
    _require(isinstance(camp, (list, tuple)) and len(camp) == 3, "world.rooms.camp 必须是 [x,y,z]")
    ox, oy, oz = (int(v) for v in camp)
    rw, rh, rd = (int(v) for v in world["room_size"])

    ring = stele["ring"]
    _require(isinstance(ring, list) and len(ring) == SLOT_COUNT, f"stele.ring 必须是 {SLOT_COUNT} 项")
    seen_slots: set[int] = set()
    seen_cells: set[tuple[int, int]] = set()
    for pos in ring:
        _require(isinstance(pos, dict), "stele.ring 每项必须是对象")
        for key in ("slot", "x", "z", "facing"):
            _require(key in pos, f"stele.ring 项缺少 {key}")
        slot = pos["slot"]
        _require(isinstance(slot, int) and not isinstance(slot, bool) and 1 <= slot <= SLOT_COUNT,
                 f"stele.ring slot 必须是 1..{SLOT_COUNT}")
        _require(slot not in seen_slots, f"stele.ring slot {slot} 重复")
        seen_slots.add(slot)
        x, z = pos["x"], pos["z"]
        _require(isinstance(x, int) and not isinstance(x, bool) and isinstance(z, int) and not isinstance(z, bool),
                 f"stele.ring slot {slot}: x/z 必须是整数局部坐标")
        _require(0 <= x < rw and 0 <= z < rd, f"stele.ring slot {slot}: ({x},{z}) 越出营地房间 {rw}×{rd}")
        _require((x, z) not in seen_cells, f"stele.ring slot {slot}: 坐标 ({x},{z}) 重复")
        seen_cells.add((x, z))
        _require(pos["facing"] in FACINGS, f"stele.ring slot {slot}: facing 必须是 n/s/e/w")
        cx, cz = rw / 2.0, rd / 2.0
        _require((x + 0.5 - cx) ** 2 + (z + 0.5 - cz) ** 2 >= 9.0,
                 f"stele.ring slot {slot}: 离营地中心太近（会挡住出生点/步道）")
    _require(seen_slots == set(range(1, SLOT_COUNT + 1)), "stele.ring 必须恰好覆盖 slot 1..12")

    offset = stele["offset"]
    _require(isinstance(offset, (int, float)) and not isinstance(offset, bool) and 0.5 < float(offset) <= 1.0,
             "stele.offset 必须在 (0.5, 1.0]（文本挂在碑身朝向营地一侧）")
    title_y = stele["title_y"]
    _require(isinstance(title_y, (int, float)) and not isinstance(title_y, bool), "stele.title_y 必须是数字")
    title_y = float(title_y)
    line_ys = stele["line_ys"]
    _require(isinstance(line_ys, list) and len(line_ys) == 2
             and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in line_ys),
             "stele.line_ys 必须是两个数字 [上, 下]")
    y_hi, y_lo = float(line_ys[0]), float(line_ys[1])
    _require(y_hi > y_lo, "stele.line_ys 必须从高到低")
    single_y = stele["single_y"]
    _require(isinstance(single_y, (int, float)) and not isinstance(single_y, bool), "stele.single_y 必须是数字")
    single_y = float(single_y)
    _require(oy + 1 < y_lo and y_lo < single_y < y_hi and y_hi < title_y < oy + rh,
             f"stele 文本高度必须落在碑身范围内：{oy + 1} < line_y2 < single_y < line_y1 < title_y < {oy + rh}")
    scale = stele["scale"]
    _require(isinstance(scale, (int, float)) and not isinstance(scale, bool) and 0.5 <= float(scale) <= 1.5,
             "stele.scale 必须在 [0.5, 1.5]")
    for key in ("title_color", "body_color"):
        _require(stele[key] in COLORS, f"stele.{key} 不是合法颜色名：{stele[key]!r}")

    families = stele["families"]
    _require(isinstance(families, dict), "stele.families 必须是对象")
    _require(set(families) == set(FAMILY_TAGS),
             f"stele.families 键集合不符：缺 {sorted(set(FAMILY_TAGS) - set(families))}，多 {sorted(set(families) - set(FAMILY_TAGS))}")
    for tag in FAMILY_TAGS:
        val = families[tag]
        _check_text(val, f"stele.families.{tag}", MAX_FAMILY_CHARS)
        _require(len(val) <= MAX_FAMILY_CHARS, f"stele.families.{tag} 最多 {MAX_FAMILY_CHARS} 字")

    title_format = stele["title_format"]
    # 模板本身含 {slot}/{family} 占位，不能用 _check_text（它禁花括号）；改为模板级检查 + 渲染后长度检查
    _require(isinstance(title_format, str) and title_format != "", "stele.title_format: 必须是非空字符串")
    for bad in ("'", "\\", '"', "§", "\n", "\r", "\t"):
        _require(bad not in title_format, f"stele.title_format: 含禁用字符 {bad!r}")
    _require(title_format.strip() == title_format, "stele.title_format: 首尾不能有空白")
    _require(title_format.count("{slot}") == 1 and title_format.count("{family}") == 1,
             "stele.title_format 必须恰好含一个 {slot} 和一个 {family}")
    rest = title_format.replace("{slot}", "").replace("{family}", "")
    _require("{" not in rest and "}" not in rest, "stele.title_format 不能含其它花括号占位")
    for tag in FAMILY_TAGS:
        title = title_format.format(slot=12, family=families[tag])
        _require(len(title) <= MAX_TITLE_CHARS, f"碑题过长（{len(title)} 字 > {MAX_TITLE_CHARS}）：{title!r}")

    messages = stele["messages"]
    _require(isinstance(messages, dict), "stele.messages 必须是对象")
    for key in REQUIRED_MESSAGES:
        _require(key in messages, f"stele.messages 缺少 {key}")
        limit = 120 if key == "help_line" else 40
        if key == "read_empty":
            # 模板含 {slot} 占位：模板级检查 + 渲染后检查
            value = messages[key]
            _require(isinstance(value, str) and value != "", "stele.messages.read_empty: 必须是非空字符串")
            for bad in ("'", "\\", '"', "§", "\n", "\r", "\t"):
                _require(bad not in value, f"stele.messages.read_empty: 含禁用字符 {bad!r}")
            _require(value.strip() == value, "stele.messages.read_empty: 首尾不能有空白")
            _require(value.count("{slot}") == 1, "stele.messages.read_empty 必须恰好含一个 {slot}")
            rest = value.replace("{slot}", "")
            _require("{" not in rest and "}" not in rest, "stele.messages.read_empty 不能含其它花括号占位")
            _check_text(value.format(slot=12), "stele.messages.read_empty（渲染后）", 48)
        else:
            _check_text(messages[key], f"stele.messages.{key}", limit)

    pool = load_pool(game, root)
    validate_pool(game, pool)
    return pool


# --------------------------------------------------------------------------- command building helpers

def _J(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _q(value: str) -> str:
    """SNBT 单引号字符串（JSON 文本组件不含单引号/反斜杠，由校验保证）。"""
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


def _fmt(value: float) -> str:
    s = f"{float(value):.4f}".rstrip("0").rstrip(".")
    return s if "." in s else s + ".0"


def _float_literal(value: float) -> str:
    s = f"{float(value):.2f}".rstrip("0").rstrip(".")
    return s if "." in s else s + ".0"


def _tr(parts: list) -> str:
    return f"tellraw @s {_J(parts)}"


def _click(label: str, color: str, command: str, hover: str) -> dict:
    return {
        "text": label, "color": color, "bold": True,
        "clickEvent": {"action": "run_command", "value": command},
        "hoverEvent": {"action": "show_text", "contents": hover},
    }


def merge_lines(*groups: str | list[str] | None) -> list[str]:
    """拼接建碑函数名列表，保持顺序去重（build.py 拼 finish 用）。"""
    out: list[str] = []
    for group in groups:
        if not group:
            continue
        for item in ([group] if isinstance(group, str) else group):
            if item not in out:
                out.append(item)
    return out


def _ring_by_slot(stele: dict) -> dict[int, dict]:
    return {int(pos["slot"]): pos for pos in stele["ring"]}


def _title(stele: dict, slot: int, family_tag: str) -> str:
    return stele["title_format"].format(slot=slot, family=stele["families"][family_tag])


def _display_nbt(text_json: str, scale: float, tags: list[str]) -> str:
    """text_display NBT（M0-4 探针验证过字段；全量 summon 重建，不用 data modify）。

    tags 约定：所有碑文实体都有 `ab_stele_txt` 与 `ab_stele_s{K}`；题名另带 `ab_stele_title`，
    第 i 行正文另带 `ab_stele_l{i}`（供实机 e2e 按角色精确取实体）。
    """
    scale_s = _float_literal(scale)
    tag_s = ",".join(f'"{t}"' for t in tags)
    return (
        '{Tags:[' + tag_s + '],text:' + _q(text_json) +
        ',background:0,alignment:"center",billboard:"center",line_width:300,'
        'view_range:1.0f,shadow:1b,see_through:0b,'
        'transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],'
        # 注意：f-string 里 `}}` 只输出一个 `}`；NBT 需要 `]}}`（transformation 收尾 + 根收尾）→ 源码写 4 个
        f'scale:[{scale_s}f,{scale_s}f,{scale_s}f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}}}'
    )


def _text_anchor(stele: dict, pos: dict, camp: tuple[int, int, int]) -> tuple[float, float]:
    """碑文实体的水平位置：碑心沿 facing 方向（朝向营地中心）偏移 offset。"""
    ox, _oy, oz = camp
    dx, dz = FACINGS[pos["facing"]]
    return ox + pos["x"] + 0.5 + dx * float(stele["offset"]), oz + pos["z"] + 0.5 + dz * float(stele["offset"])


def _entries_of(pool: dict, bucket: str) -> list[dict]:
    want = set(pool["buckets"][bucket])
    return [e for e in pool["entries"] if e["id"] in want]


def _pick_lines(pool: dict, bucket: str, ns: str, cond: str) -> list[str]:
    """选桶内一条：n=1 直接 set；n>1 调 roll/{bucket}。cond 为空或 'if ...' 链。"""
    ids = pool["buckets"][bucket]
    prefix = f"execute {cond} run " if cond else ""
    if len(ids) == 1:
        return [f"{prefix}scoreboard players set #st_sel ab_stele {ids[0]}"]
    return [f"{prefix}function {ns}:stele/roll/{bucket}"]


# --------------------------------------------------------------------------- generation

def _roll_lines(pool: dict, bucket: str, ns: str) -> list[str]:
    ids = pool["buckets"][bucket]
    n = len(ids)
    lines = [f"# {bucket}：{n} 选 1（前缀和；第 i 个概率 1/(n-i+1)）", "scoreboard players set #t1 ab_tmp 0"]
    for i in range(1, n):
        lines.append(f"execute if score #t1 ab_tmp matches 0 if predicate {ns}:stele/pick/{n}/{i} "
                     f"run scoreboard players set #t1 ab_tmp {ids[i - 1]}")
    lines.append(f"execute if score #t1 ab_tmp matches 0 run scoreboard players set #t1 ab_tmp {ids[-1]}")
    lines.append("scoreboard players operation #st_sel ab_stele = #t1 ab_tmp")
    return lines


def _choose_lines(stele: dict, pool: dict, game: dict, ns: str) -> list[str]:
    acts = sorted(int(k.split("_", 1)[1]) for k in pool["buckets"] if k.startswith("death_"))
    lines = ["# 按 #st_mode 选碑：1 胜利→boss；2 败北→death_{幕}；3 放弃→abandon_{幕}；4 静默→quiet_pick"]
    lines += _pick_lines(pool, "boss", ns, "if score #st_mode ab_stele matches 1")
    for act in acts:
        lines += _pick_lines(pool, f"death_{act}", ns,
                             f"if score #st_mode ab_stele matches 2 if score #run ab_act matches {act}")
    for act in acts:
        lines += _pick_lines(pool, f"abandon_{act}", ns,
                             f"if score #st_mode ab_stele matches 3 if score #run ab_act matches {act}")
    lines.append(f"execute if score #st_mode ab_stele matches 4 run function {ns}:stele/quiet_pick")
    return lines


def _quiet_pick_lines(stele: dict, pool: dict, game: dict, ns: str) -> list[str]:
    events = covered_events(game)
    relics = covered_relics(game)
    base = "if score #st_sel ab_stele matches 0"
    lines = [
        "# 静默局选碑（只选与事实精确吻合的条目）",
        "# 优先级：商店 > 回避的事件 > 所选事件（精确到选项+分支）> 遗物 > 岔路节点 > 到访 > 白碑",
    ]
    # 1) 商店：ab_bought=1 买过遗物 → shop[0]；=2 买过秘卷 → shop[1]
    shop_ids = pool["buckets"]["shop"]
    lines.append(f"execute {base} if score #run ab_bought matches 1 run scoreboard players set #st_sel ab_stele {shop_ids[0]}")
    lines.append(f"execute {base} if score #run ab_bought matches 2 run scoreboard players set #st_sel ab_stele {shop_ids[1]}")
    # 2) 回避的事件（每个事件只有一条 avoid 碑文）
    for ev in events:
        lines += _pick_lines(pool, f"avoid_{ev['key']}", ns,
                             f"{base} if score #run ab_avoid_ev matches {ev['id']}")
    # 3) 所选事件：按池内条目的 option/branch 审计字段精确匹配
    for ev in events:
        for entry in _entries_of(pool, f"event_{ev['key']}"):
            br = 0 if entry["branch"] == "fail" else 1
            cond = (f"{base} if score #run ab_choose_ev matches {ev['id']} "
                    f"if score #run ab_choose_opt matches {entry['option']} if score #run ab_choose_br matches {br}")
            lines.append(f"execute {cond} run scoreboard players set #st_sel ab_stele {entry['id']}")
    # 4) 遗物：最后一件 + 持有件数（1 / 2 / 3+）
    for rel in relics:
        rid, key = int(rel["id"]), rel["key"]
        for cond, suffix in (("matches 1", "1"), ("matches 2", "2"), ("matches 3..", "many")):
            pid = pool["buckets"][f"relic_{key}_{suffix}"][0]
            lines.append(f"execute {base} if score #run ab_last_relic matches {rid} if score #run ab_relic_cnt {cond} "
                         f"run scoreboard players set #st_sel ab_stele {pid}")
    # 5) 岔路节点（1 战斗 / 2 精英 / 3 休整）
    for nid, bucket in ((1, "fight"), (2, "elite"), (3, "rest")):
        lines += _pick_lines(pool, bucket, ns, f"{base} if score #run ab_node matches {nid}")
    # 6) 到访过的房间（节点已清零时的兜底）
    for bucket in ("elite", "rest", "fight"):
        lines += _pick_lines(pool, bucket, ns, f"{base} if score #run ab_visit_{bucket} matches 1")
    # 7) 白碑
    lines += _pick_lines(pool, "white", ns, base)
    return lines


def _carve_lines(pool: dict, ns: str) -> list[str]:
    white0 = pool["buckets"]["white"][0]
    lines = [
        "# 刻碑：按 #st_mode 选碑（choose）→ 兜底白碑 → 最新槽 #run ab_head 推进（1..12 循环）→ 写入 #stK → 全量重绘",
        "scoreboard players set #st_sel ab_stele 0",
        f"function {ns}:stele/choose",
        f"execute if score #st_sel ab_stele matches 0 run scoreboard players set #st_sel ab_stele {white0}",
        "scoreboard players add #run ab_head 1",
        "execute if score #run ab_head matches 13.. run scoreboard players set #run ab_head 1",
    ]
    for slot in range(1, SLOT_COUNT + 1):
        lines.append(f"execute if score #run ab_head matches {slot} "
                     f"run scoreboard players operation #st{slot} ab_stele = #st_sel ab_stele")
    lines += [
        "scoreboard players operation #run ab_last_stele = #run ab_head",
        # B3 三回响：趁 #st_sel / ab_hit_fork 未清，记下上一碑 pid 与岔路痕（echo/record 由 echo_ingame 生成）
        f"function {ns}:echo/record",
        f"function {ns}:stele/paint_all",
    ]
    return lines


def _paint_all_lines(ns: str) -> list[str]:
    lines = [
        "# 全量重绘：先清旧碑文实体，再按槽位重绘（槽位为空则不 summon）",
        "execute in minecraft:overworld run kill @e[type=minecraft:text_display,tag=ab_stele_txt]",
    ]
    for slot in range(1, SLOT_COUNT + 1):
        lines.append(f"execute if score #st{slot} ab_stele matches 1.. run function {ns}:stele/paint/{slot}")
    return lines


def _paint_lines(stele: dict, pool: dict, slot: int, camp: tuple[int, int, int]) -> list[str]:
    pos = _ring_by_slot(stele)[slot]
    px, pz = _text_anchor(stele, pos, camp)
    title_y = float(stele["title_y"])
    single_y = float(stele["single_y"])
    line_ys = [float(v) for v in stele["line_ys"]]
    scale = float(stele["scale"])
    body_color = stele["body_color"]
    lines = [f"# 第 {slot} 碑：{len(pool['entries'])} 条池条目逐条匹配后重绘（题名 + 1~2 行正文）"]
    for entry in pool["entries"]:
        eid = entry["id"]
        cond = f"execute in minecraft:overworld if score #st{slot} ab_stele matches {eid} run summon minecraft:text_display"
        title_json = _J({"text": _title(stele, slot, family_for_bucket(entry["bucket"])),
                         "color": stele["title_color"], "bold": True})
        title_tags = ["ab_stele_txt", "ab_stele_title", f"ab_stele_s{slot}"]
        lines.append(f"{cond} {_fmt(px)} {_fmt(title_y)} {_fmt(pz)} {_display_nbt(title_json, scale, title_tags)}")
        ys = [single_y] if len(entry["lines"]) == 1 else line_ys
        for i, line in enumerate(entry["lines"]):
            body_json = _J({"text": line, "color": body_color})
            body_tags = ["ab_stele_txt", f"ab_stele_l{i + 1}", f"ab_stele_s{slot}"]
            lines.append(f"{cond} {_fmt(px)} {_fmt(ys[i])} {_fmt(pz)} {_display_nbt(body_json, scale, body_tags)}")
    return lines


def _read_show_lines(stele: dict, pool: dict) -> list[str]:
    body_color = stele["body_color"]
    lines = ["# 碑文正文（题名与空碑提示由 read/{K} 先行输出；这里只按 #st_read 匹配正文行）"]
    for entry in pool["entries"]:
        eid = entry["id"]
        for line in entry["lines"]:
            lines.append(f"execute if score #st_read ab_stele matches {eid} run "
                         + _tr([{"text": "  " + line, "color": body_color}]))
    return lines


def _read_slot_lines(stele: dict, pool: dict, slot: int) -> list[str]:
    msg = stele["messages"]
    empty = msg["read_empty"].format(slot=slot)
    lines = [
        f"# 读第 {slot} 碑（/trigger ab_read set {slot} 或右键第 {slot} 座碑身）",
        "scoreboard players set #st_read ab_stele 0",
        f"execute if score #st{slot} ab_stele matches 1.. run scoreboard players operation #st_read ab_stele = #st{slot} ab_stele",
        "execute if score #st_read ab_stele matches 0 run " + _tr([{"text": empty, "color": "gray"}]),
    ]
    for entry in pool["entries"]:
        eid = entry["id"]
        title = _title(stele, slot, family_for_bucket(entry["bucket"]))
        lines.append(f"execute if score #st_read ab_stele matches {eid} run "
                     + _tr([{"text": f"【{title}】", "color": stele["title_color"], "bold": True}]))
    # B10 读碑掉词：非空碑在题名之后、正文之前挂 word_altar/read/{slot}（#st_read 仍为该碑条目号）
    lines.append(f"execute if score #st_read ab_stele matches 1.. run function abyss:word_altar/read/{slot}")
    lines.append("execute if score #st_read ab_stele matches 1.. run function abyss:stele/read_show")
    return lines


def _read_request_lines(stele: dict, ns: str) -> list[str]:
    msg = stele["messages"]
    lines = ["# /trigger ab_read 入口：1..12 读指定碑；13 读最近的碑（碑林提示按钮用 13）"]
    for slot in range(1, SLOT_COUNT + 1):
        lines.append(f"execute if score @s ab_read matches {slot} run function {ns}:stele/read/{slot}")
    lines.append(f"execute if score @s ab_read matches 13 run function {ns}:stele/read_newest")
    lines.append("execute unless score @s ab_read matches 1..13 run " + _tr([{"text": msg["read_hint"], "color": "yellow"}]))
    return lines


def _read_newest_lines(stele: dict, ns: str) -> list[str]:
    msg = stele["messages"]
    lines = ["# 读最近的碑：按 #run ab_last_stele 分派到 read/{K}"]
    for slot in range(1, SLOT_COUNT + 1):
        lines.append(f"execute if score #run ab_last_stele matches {slot} run function {ns}:stele/read/{slot}")
    lines.append("execute unless score #run ab_last_stele matches 1..12 run "
                 + _tr([{"text": msg["newest_none"], "color": "gray"}]))
    return lines


def _adv_id(slot: int) -> str:
    return f"abyss:stele_read_{slot}"


def _read_adv_lines(ns: str) -> list[str]:
    lines = ["# 右键碑身 interaction 的进度奖励：12 个单 criterion 进度各自完成后按槽位读碑，再撤销该进度以便再次触发"]
    for slot in range(1, SLOT_COUNT + 1):
        lines.append(f"execute as @s[advancements={{{_adv_id(slot)}={{c=true}}}}] run function {ns}:stele/read/{slot}")
    for slot in range(1, SLOT_COUNT + 1):
        lines.append(f"advancement revoke @s only {_adv_id(slot)}")
    return lines


def advancement_body(slot: int) -> dict:
    """单块碑（slot）的单 criterion 进度；奖励统一走 stele/read_adv 分派。"""
    return {
        "criteria": {
            "c": {
                "trigger": "minecraft:player_interacted_with_entity",
                "conditions": {
                    "entity": {
                        "type": "minecraft:interaction",
                        "nbt": f'{{Tags:["ab_stele_int_{slot}"]}}',
                    },
                },
            }
        },
        "rewards": {"function": f"{NS}:stele/read_adv"},
    }


def _notify_lines(stele: dict) -> list[str]:
    msg = stele["messages"]
    btn = _click(f"[ {msg['notify_btn']} ]", "gold", "/trigger ab_read set 13", msg["notify_hover"])
    return [
        "# 刻碑后的提示（在 run/cleanup 之后调用：玩家已回营地、回合已清场）",
        _tr([{"text": "◆ ", "color": stele["title_color"]}, {"text": msg["notify"], "color": "gray"}, {"text": " "}, btn]),
        "playsound minecraft:block.grindstone.use master @s ~ ~ ~ 0.55 0.9",
    ]


def _quiet_greet_lines(stele: dict, ns: str) -> list[str]:
    msg = stele["messages"]
    btn = _click(f"[ {msg['notify_btn']} ]", "gold", "/trigger ab_read set 13", msg["notify_hover"])
    return [
        "# 重进后（静默刻碑之后）：清场回营、重绘碑林、告知上一局已刻碑",
        "scoreboard players set #run ab_quiet 0",
        "function abyss:run/cleanup",
        f"function {ns}:stele/paint_all",
        _tr([{"text": "◆ ", "color": stele["title_color"]}, {"text": msg["quiet_greet"], "color": "gray"}, {"text": " "}, btn]),
        "playsound minecraft:block.grindstone.use master @s ~ ~ ~ 0.55 0.9",
    ]


def _quiet_tick_lines(ns: str) -> list[str]:
    return [
        "# 无主进行中（无 ab_owner 但有 run）：phase 1..7 或 8 累计 200 tick 即静默刻碑；有主/其它阶段清零",
        "execute if entity @a[tag=ab_owner] run scoreboard players set #run ab_orphan 0",
        "execute unless entity @a[tag=ab_owner] if score #run ab_phase matches 1..7 run scoreboard players add #run ab_orphan 1",
        "execute unless entity @a[tag=ab_owner] if score #run ab_phase matches 8 run scoreboard players add #run ab_orphan 1",
        "execute unless entity @a[tag=ab_owner] unless score #run ab_phase matches 1..7 unless score #run ab_phase matches 8 "
        "run scoreboard players set #run ab_orphan 0",
        f"execute if score #run ab_orphan matches {QUIET_TICKS}.. run function {ns}:stele/quiet",
    ]


def _quiet_lines(ns: str) -> list[str]:
    return [
        "# 静默刻碑：phase 8（死亡待重生）记作 death_{幕}（mode 2），phase 1..7 记作 abandon（mode 4）",
        "# 不提示；玩家回来时由 quiet_greet 告知（/reload 后由 load 调 quiet_greet via player/tick）",
        "scoreboard players set #st_mode ab_stele 0",
        "execute if score #run ab_phase matches 8 run scoreboard players set #st_mode ab_stele 2",
        "execute if score #run ab_phase matches 1..7 run scoreboard players set #st_mode ab_stele 4",
        f"execute if score #st_mode ab_stele matches 1.. run function {ns}:stele/carve",
        f"execute if score #st_mode ab_stele matches 1.. run function abyss:run/reset_scores",
        f"execute if score #st_mode ab_stele matches 1.. run scoreboard players set #run ab_quiet 1",
    ]


def world_setup_lines(game: dict) -> list[str]:
    """world/setup 追加行：12 座碑身（深板岩柱 + 灯笼）+ interaction 命中箱 + 重绘调用。"""
    stele = game["stele"]
    ox, oy, oz = (int(v) for v in game["world"]["rooms"]["camp"])
    # 注意：Minecraft 标签选择器是精确匹配，`tag=ab_stele_int` 不会命中 `ab_stele_int_1`；
    # 而 1.20.1 的 advancement `nbt` 列表是严格匹配，不能给命中箱再叠公共 tag，
    # 所以旧命中箱按 12 个精确 tag 逐个清除。
    lines = [
        "# B2 碑林：12 座碑（抛光深板岩 + 錾制深板岩 + 灯笼）、interaction 命中箱、碑文重绘",
    ]
    for pos in sorted(stele["ring"], key=lambda p: p["slot"]):
        lines.append(
            f"execute in minecraft:overworld run kill @e[type=minecraft:interaction,tag=ab_stele_int_{int(pos['slot'])}]"
        )
    for pos in sorted(stele["ring"], key=lambda p: p["slot"]):
        slot = int(pos["slot"])
        wx, wz = ox + int(pos["x"]), oz + int(pos["z"])
        lines += [
            f"execute in minecraft:overworld run setblock {wx} {oy + 1} {wz} minecraft:polished_deepslate",
            f"execute in minecraft:overworld run setblock {wx} {oy + 2} {wz} minecraft:chiseled_deepslate",
            f"execute in minecraft:overworld run setblock {wx} {oy + 3} {wz} minecraft:lantern[hanging=false]",
            # 命中箱：Pos 中心；x/z ±0.8，y ∈ [oy+1, oy+3.8]（M0-4 探针：y ∈ [pos.y, pos.y+height]）
            f"execute in minecraft:overworld run summon minecraft:interaction {_fmt(wx + 0.5)} {_fmt(oy + 1)} {_fmt(wz + 0.5)} "
            f'{{Tags:["ab_stele_int_{slot}"],width:1.6f,height:2.8f,response:1b}}',
        ]
    lines.append(f"function {NS}:stele/paint_all")
    return lines


def build(pack: Any, game: dict, root: Path | str = DEFAULT_ROOT) -> dict:
    """生成 abyss:stele/* 函数、读碑进度与谓词，并挂到 pack 上；返回池。"""
    pool = validate_config(game, root)
    stele = game["stele"]
    ns = game.get("namespace", NS)
    camp = tuple(int(v) for v in game["world"]["rooms"]["camp"])
    msg = stele["messages"]

    # --- 选碑 / 刻碑 / 静默
    pack.fn("stele/choose", *_choose_lines(stele, pool, game, ns))
    pack.fn("stele/quiet_pick", *_quiet_pick_lines(stele, pool, game, ns))
    pack.fn("stele/carve", *_carve_lines(pool, ns))
    pack.fn("stele/quiet_tick", *_quiet_tick_lines(ns))
    pack.fn("stele/quiet", *_quiet_lines(ns))
    pack.fn("stele/quiet_greet", *_quiet_greet_lines(stele, ns))

    # --- 随机 roll + 谓词
    for bucket, ids in pool["buckets"].items():
        if len(ids) >= 2:
            pack.fn(f"stele/roll/{bucket}", *_roll_lines(pool, bucket, ns))
    for n in sorted({len(ids) for ids in pool["buckets"].values() if len(ids) >= 2}):
        for i in range(1, n):
            pack.pred(f"stele/pick/{n}/{i}", 1.0 / (n - i + 1))

    # --- 重绘
    # paint_ready：tick 确认 4 个角点命中箱载入后清标记，并在 2s / 4s 后各重绘一次。
    # 实测 interaction 约在 Done 后 1.7s 可见、碑文 text_display 约 2.6s 才可见（载入有先后），
    # 触发瞬间 kill 仍可能扑空 → 旧实体稍后载入叠加；两次延迟重绘把「旧实体 + 排队实体」清成一份。
    # 两次用不同函数名（同名 schedule 会互相覆盖/冲突）；paint_all 幂等。
    pack.fn("stele/paint_ready",
            "scoreboard players set #run ab_paint_wait 0",
            f"schedule function {ns}:stele/paint_late 2s",
            f"schedule function {ns}:stele/paint_late2 4s")
    pack.fn("stele/paint_late", f"function {ns}:stele/paint_all")
    pack.fn("stele/paint_late2", f"function {ns}:stele/paint_all")
    pack.fn("stele/paint_all", *_paint_all_lines(ns))
    for slot in range(1, SLOT_COUNT + 1):
        pack.fn(f"stele/paint/{slot}", *_paint_lines(stele, pool, slot, camp))

    # --- 读碑
    pack.fn("stele/read_request", *_read_request_lines(stele, ns))
    pack.fn("stele/read_show", *_read_show_lines(stele, pool))
    pack.fn("stele/read_newest", *_read_newest_lines(stele, ns))
    pack.fn("stele/read_adv", *_read_adv_lines(ns))
    for slot in range(1, SLOT_COUNT + 1):
        pack.fn(f"stele/read/{slot}", *_read_slot_lines(stele, pool, slot))

    # --- 提示 + 进度
    pack.fn("stele/notify", *_notify_lines(stele))
    for slot in range(1, SLOT_COUNT + 1):
        pack.data_file(f"advancements/stele_read_{slot}.json", advancement_body(slot))
    return pool
