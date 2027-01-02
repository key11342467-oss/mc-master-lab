"""鲸落《换命》E2E：真实 mineflayer 客户端 + RCON 服务端断言。

前提：Forge 1.20.1 测试服已启动，且 datapack `wf` 已部署到 world/datapacks/whalefall。
运行：python -X utf8 projects/whalefall/tools/e2e.py
输出：projects/whalefall/evidence/<当天日期>/（events.jsonl / transcript.jsonl / result.json / result.txt）
      可用环境变量 WF_EVID_DATE 覆盖日期目录名。

流程（0.3.0）：
  Phase A 首次进服（on_join 进度 → wf:join）：欢迎语、命格、书与面包
  Phase B 第一次落潮：/trigger wf_tide → 标题/死亡/重生 → 回潮匣/左手物/新岸/鲸歌/命格/解锁
  Phase C /trigger wf_help 重领手记
  Phase D 第二次落潮（可重复性、锁释放、死亡重置）
  Phase E 战利品与锻造：实机抽原版箱子表掉残片（带 NBT/名字）→ 2 枚提示不足 → 4 枚铸成鲸歌号角
  Phase F 深海吹号与鲸灵战：错手/浅水拒绝 → 定位深海点 → 召唤远古守卫者 300 血 + Boss 条 → 重复吹号拒绝
          → 血量→Boss条同步 → 走远不误判（forceload 保活）→ 击杀结算（+3 鲸歌 / 鲸灵之心 / 结局二选一）
  Phase G 结局：留下（永久潮涌能量）→ 双结局互斥 → 再战鲸灵 → 再落潮校验（#lock 拒绝）→
          再落潮一次（+5 鲸歌 + 落潮 + 潮涌祝福跨世保留）→ win_nobody（无战斗者时不发奖、清理战场）
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from harness import Harness  # noqa: E402
import build  # noqa: E402

EVID = ROOT / "projects" / "whalefall" / "evidence" / os.environ.get("WF_EVID_DATE", time.strftime("%Y-%m-%d"))
OUT = ROOT / ".tools" / "whalefall-test" / "e2e-run"
GAME_PORT = 25568
RCON_PORT = 25578
SERVER_DIR = ROOT / ".tools" / "forge-server"
USERNAME = "WhaleBot"


def flatten_chat_text(ev: dict) -> str:
    """把 mineflayer 聊天事件扁平化为纯文本。

    system_chat(raw_packet) 的 data.content 是一段 JSON 字符串，tellraw 的分数/多段
    文本会拆成 {"text": ...} / {"score": ...} / extra 子组件，直接子串匹配会失败。
    """
    content = (ev.get("data") or {}).get("content")
    if content is None:
        content = ev.get("text")
    out: list[str] = []

    def walk(node) -> None:
        if isinstance(node, str):
            try:
                node = json.loads(node)
            except Exception:
                out.append(node)
                return
        if isinstance(node, dict):
            if isinstance(node.get("text"), str):
                out.append(node["text"])
            for key in ("extra", "with"):
                for child in node.get(key) or []:
                    walk(child)
        elif isinstance(node, list):
            for child in node:
                walk(child)

    walk(content)
    return "".join(out)


class Run:
    def __init__(self) -> None:
        EVID.mkdir(parents=True, exist_ok=True)
        self.h = Harness(
            EVID, game_port=GAME_PORT, rcon_port=RCON_PORT, username=USERNAME,
            timeout_sec=420, server_dir=SERVER_DIR, log_name="events.jsonl",
        )
        self.checks: list[dict] = []
        self.notes: dict = {}
        self.deep_load: tuple[int, int] | None = None
        self.deep_spot: tuple[int, int, int] | None = None

    # ---- helpers ---------------------------------------------------------
    def check(self, cid: str, desc: str, ok: bool, detail: str = "") -> bool:
        self.checks.append({"id": cid, "desc": desc, "pass": bool(ok), "detail": detail})
        self.h.log("check", cid, {"ok": bool(ok), "desc": desc, "detail": detail})
        print(f"[{'PASS' if ok else 'FAIL'}] {cid} {desc} {detail}")
        return bool(ok)

    def reset_player(self) -> None:
        h = self.h
        h.try_command(f"scoreboard players reset {USERNAME}")
        h.try_command(f"clear {USERNAME}")
        h.try_command(f"effect clear {USERNAME}")
        h.try_command("kill @e[type=minecraft:armor_stand,tag=wf_dest]")
        h.try_command("kill @e[type=minecraft:armor_stand,tag=wf_anchor]")
        h.try_command(f"advancement revoke {USERNAME} only wf:on_join")
        h.try_command(f"tag {USERNAME} remove wf_pending")
        h.try_command(f"tag {USERNAME} remove wf_restore")
        h.try_command(f"tag {USERNAME} remove wf_fighter")

    def get_pos(self) -> tuple[float, float, float] | None:
        out = self.h.try_command(f"data get entity {USERNAME} Pos")
        m = re.search(r"\[(-?[\d.]+)d, (-?[\d.]+)d, (-?[\d.]+)d\]", out)
        if not m:
            m = re.search(r"\[(-?[\d.]+), (-?[\d.]+), (-?[\d.]+)\]", out)
        return tuple(float(x) for x in m.groups()) if m else None

    def get_score(self, obj: str) -> int | None:
        out = self.h.try_command(f"scoreboard players get {USERNAME} {obj}")
        m = re.search(r"has (-?\d+) \[", out)
        return int(m.group(1)) if m else None

    def inventory(self) -> str:
        return self.h.try_command(f"data get entity {USERNAME} Inventory")

    def effects(self) -> str:
        return self.h.try_command(f"data get entity {USERNAME} ActiveEffects")

    def count_effects(self, text: str, effect_id: str) -> int:
        return text.count(f'"forge:id": "{effect_id}"')

    def wait_any(self, pred, timeout: float, desc: str, since: int = 0):
        return self.h.wait_event(pred, timeout, desc, since=since)

    def msg_contains(self, text: str, timeout: float, since: int, types=("message", "title", "raw_packet")):
        def pred(ev: dict) -> bool:
            if ev.get("type") not in types:
                return False
            blob = json.dumps(ev, ensure_ascii=False)
            return text in blob
        return self.h.wait_event(pred, timeout, f"contains:{text}", since=since)

    def wait_title(self, text: str, timeout: float, since: int):
        """只认 title 事件 / set_title_text 原始包，避免被聊天里的“落潮”字样误匹配。"""
        def pred(ev: dict) -> bool:
            t = ev.get("type")
            if t == "title":
                return text in (ev.get("text") or "")
            if t == "raw_packet" and ev.get("name") == "set_title_text":
                return text in json.dumps(ev.get("data"), ensure_ascii=False)
            return False
        return self.h.wait_event(pred, timeout, f"title:{text}", since=since)

    def score(self, holder: str, obj: str) -> int | None:
        out = self.h.try_command(f"scoreboard players get {holder} {obj}")
        m = re.search(r"has (-?\d+) \[", out)
        return int(m.group(1)) if m else None

    def entity_exists(self, selector: str) -> bool:
        return "Test passed" in self.h.try_command(f"execute if entity {selector}")

    def bossbar_get(self, prop: str) -> str:
        return self.h.try_command(f"bossbar get wf:whale {prop}")

    def bossbar_value(self) -> int | None:
        m = re.search(r"value of (\d+)", self.bossbar_get("value"))
        return int(m.group(1)) if m else None

    def bossbar_visible(self) -> bool | None:
        out = self.bossbar_get("visible")
        # 1.20.1 原文：有在线玩家显示 "is currently shown"，否则 "is currently hidden"
        if "currently shown" in out or "currently visible" in out:
            return True
        if "currently hidden" in out:
            return False
        return None

    def safe_reset(self) -> None:
        """回到世界出生地并清理 0.2 终局状态（Boss、bossbar、标记），再触发一次 join。"""
        h = self.h
        self.reset_player()
        for c in (
            "execute at @e[type=minecraft:marker,tag=wf_force] run forceload remove ~-32 ~-32 ~32 ~32",
            "kill @e[type=minecraft:marker,tag=wf_force]",
            "scoreboard players set #boss wf_state 0",
            "tag @a remove wf_fighter",
            "kill @e[type=minecraft:elder_guardian,tag=wf_whale]",
            "bossbar set wf:whale visible false",
            f"tp {USERNAME} 32.5 72 -191.5",
            "gamerule keepInventory false",
        ):
            h.try_command(c)
        mark = h.mark()
        h.try_command(f"advancement revoke {USERNAME} only wf:on_join")
        self.msg_contains("欢迎来到这条海岸", 20, mark)
        time.sleep(0.5)

    def find_deep_spot(self) -> tuple[int, int, int] | None:
        """找一处「玩家站立层是深海群系 + 脚/头都泡在水里」的柱。

        locate biome 返回的 y 不能直接用（1.18+ 群系是三维噪声：同一列海平面常是 ocean，
        深海只占部分 y 层），所以要 forceload 后逐层检查。
        """
        h = self.h
        out = h.try_command("locate biome minecraft:deep_ocean")
        self.notes.setdefault("deep_search", {})["locate"] = out
        m = re.search(r"\[(-?\d+), (-?\d+), (-?\d+)\]", out)
        if not m:
            return None
        x0, z0 = int(m.group(1)), int(m.group(3))
        candidates = [(x0, z0)]
        for d in (16, -16, 32, -32):
            candidates += [
                (x0 + d, z0), (x0, z0 + d), (x0 - d, z0 + d),
                (x0 + d, z0 + d), (x0 + d, z0 - d),
            ]
        tried = 0
        for cx, cz in candidates:
            h.try_command(f"forceload add {cx} {cz}")
            time.sleep(0.4)
            tried += 1
            for y in range(63, 39, -1):
                r = h.try_command(
                    f"execute positioned {cx} {y} {cz} if biome ~ ~ ~ #minecraft:is_deep_ocean "
                    "if block ~ ~ ~ minecraft:water if block ~ ~1 ~ minecraft:water"
                )
                if "Test passed" in r:
                    self.deep_load = (cx, cz)
                    self.notes["deep_search"].update({"spot": [cx, y, cz], "tried": tried})
                    return (cx, y, cz)
            h.try_command(f"forceload remove {cx} {cz}")
        self.notes["deep_search"]["tried"] = tried
        return None

    def trigger_tide(self, label: str) -> dict:
        """发起一次落潮并等待完整链路，返回关键事件与位置。"""
        h = self.h
        pos_before = self.get_pos()
        mark = h.mark()
        h.chat("/trigger wf_tide")
        title = self.wait_title("落潮", 15, mark)
        death = self.wait_any(lambda e: e.get("type") == "death", 15, f"{label}-death", since=mark)
        respawn = self.wait_any(lambda e: e.get("type") == "respawn", 20, f"{label}-respawn", since=mark)
        landed = self.msg_contains("你被冲上了新的海岸", 20, mark)
        # 等服务器把 after_respawn 的结算与给物执行完
        time.sleep(1.5)
        return {
            "pos_before": pos_before, "title": title, "death": death,
            "respawn": respawn, "landed": landed, "mark": mark,
            "pos_after": self.get_pos(),
        }

    # ---- flow ------------------------------------------------------------
    def phase_a_join(self) -> None:
        h = self.h
        h.try_command(f"op {USERNAME}")
        self.reset_player()
        mark = h.mark()
        # revoke 后 tick 触发重新授予，rewards.function → wf:join
        out = h.try_command(f"advancement revoke {USERNAME} only wf:on_join")
        self.notes["revoke_out"] = out
        welcome = self.msg_contains("欢迎来到这条海岸", 20, mark)
        fate_msg = self.msg_contains("[命格]", 20, mark)
        hint = self.msg_contains("换一条命", 20, mark)
        time.sleep(0.8)
        fate = self.get_score("wf_fate")
        song = self.get_score("wf_song")
        lives = self.get_score("wf_lives")
        inv = self.inventory()
        eff = self.effects()
        self.notes["join"] = {"fate": fate, "song": song, "lives": lives, "effects": eff}
        self.check("A1", "on_join 进度奖励触发 wf:join（欢迎语到达）", welcome is not None)
        self.check("A2", "抽到命格 1..8 且 [命格] 播报", isinstance(fate, int) and 1 <= fate <= 8 and fate_msg is not None, f"fate={fate}")
        self.check("A3", "初始 wf_song=0 wf_lives=0", song == 0 and lives == 0, f"song={song} lives={lives}")
        self.check("A4", "报到礼：written_book + bread", "minecraft:written_book" in inv and "minecraft:bread" in inv)
        self.check("A5", "规则提示含“换一条命”", hint is not None)
        if isinstance(fate, int):
            info = build.FATES[fate]
            missing = [e for e, _ in info["effects"] if self.count_effects(eff, e) == 0]
            self.notes["fate_effects_missing"] = missing
            self.check(
                "A6", f"命格 {fate}《{info['name']}》效果已挂上（infinite）",
                not missing and all(self.count_effects(eff, e) >= 1 for e, _ in info["effects"]),
                f"effects={[e for e, _ in info['effects']]} missing={missing}",
            )

    def phase_b_first_tide(self) -> None:
        h = self.h
        self.reset_player()
        # 清掉后重新给测试装备（join 不再触发；直接用 RCON 摆装备）
        setup = [
            f"item replace entity {USERNAME} hotbar.0 with minecraft:diamond 5",
            f"item replace entity {USERNAME} hotbar.1 with minecraft:iron_pickaxe",
            f"item replace entity {USERNAME} hotbar.8 with minecraft:torch 16",
            f"item replace entity {USERNAME} armor.head with minecraft:leather_helmet",
            f"item replace entity {USERNAME} armor.chest with minecraft:iron_chestplate",
            f"item replace entity {USERNAME} armor.legs with minecraft:leather_leggings",
            f"item replace entity {USERNAME} armor.feet with minecraft:leather_boots",
            f"item replace entity {USERNAME} inventory.0 with minecraft:iron_ingot 10",
            f"item replace entity {USERNAME} inventory.26 with minecraft:cobblestone 32",
            f"item replace entity {USERNAME} weapon.offhand with minecraft:golden_apple 2",
            f"experience add {USERNAME} 12 levels",
            f"scoreboard players set {USERNAME} wf_life_ticks 24000",
        ]
        for c in setup:
            h.try_command(c)
        # 记下实际等级（level 准则是否工作）
        time.sleep(0.5)
        lvl = self.get_score("wf_lvl")
        self.notes["pre_tide_lvl"] = lvl
        lvl0 = lvl if isinstance(lvl, int) else 0
        expected_gain = 2 + min(6, lvl0 // 5) + 1  # 模拟活满 1 天 → +1
        pre_inv = self.inventory()
        self.check("B0", "测试装备已就位（含副手金苹果 2）", "minecraft:diamond" in pre_inv and "minecraft:golden_apple" in pre_inv and "minecraft:iron_chestplate" in pre_inv, pre_inv[:200])

        res = self.trigger_tide("B")
        pos0, pos1 = res["pos_before"], res["pos_after"]
        self.notes["tide1"] = {
            "pos_before": pos0, "pos_after": pos1, "expected_gain": expected_gain,
            "lvl_before": lvl, "title_ev": res["title"], "death_ev": res["death"],
            "respawn_ev": res["respawn"],
        }
        self.check("B1", "落潮标题到达", res["title"] is not None)
        self.check("B2", "玩家死亡并自动重生", res["death"] is not None and res["respawn"] is not None)
        self.check("B3", "重生后到达新岸提示", res["landed"] is not None)
        self.check("B4", "位置已刷新", pos0 is not None and pos1 is not None and pos0 != pos1, f"{pos0} -> {pos1}")

        # 计数
        lives = self.get_score("wf_lives")
        gain = self.get_score("wf_gain")
        song = self.get_score("wf_song")
        fate = self.get_score("wf_fate")
        pend = self.get_score("wf_pend")
        lvl_after = self.get_score("wf_lvl")
        self.notes["tide1"]["scores"] = {"lives": lives, "gain": gain, "song": song, "fate": fate, "pend": pend, "lvl_after": lvl_after}
        self.check("B5", "wf_lives=1", lives == 1, f"lives={lives}")
        self.check("B6", f"鲸歌结算 = 2 + min(6,floor(等级/5)) + 1天 = {expected_gain}", gain == expected_gain and song == expected_gain, f"gain={gain} song={song} lvl={lvl}")
        self.check("B7", "wf_pend 归零", pend == 0, f"pend={pend}")
        self.check("B8", "新命格 1..8", isinstance(fate, int) and 1 <= fate <= 8, f"fate={fate}")

        # 距离
        if pos0 and pos1:
            dx, dz = pos1[0] - pos0[0], pos1[2] - pos0[2]
            dist_planned = math.hypot(dx, dz)
            # spreadplayers 以命令执行点为圆心；水平直线距离会略小于半径（圆心到点的直线距离 ≥ spreadDistance）
            self.notes["tide1"]["dist_from_old"] = dist_planned
            # 实际是二维/三维？spreadplayers 用三维距离（sqrt(dx^2+dy^2+dz^2)）
            dy = pos1[1] - pos0[1]
            dist3 = math.sqrt(dx * dx + dy * dy + dz * dz)
            self.notes["tide1"]["dist3_from_old"] = dist3
            self.check("B9", "新岸水平距离在 [870, 930]（四向偏移 900 + 贴地纠偏 ≤16）", 870.0 <= dist_planned <= 930.0, f"horiz={dist_planned:.1f} dist3={dist3:.1f}")

        # 原地回潮匣
        if pos0:
            bx, by, bz = math.floor(pos0[0]), math.floor(pos0[1]), math.floor(pos0[2])
            self.notes["tide1"]["grave"] = [bx, by, bz]
            ok_barrel = "Test passed" in h.try_command(f"execute if block {bx} {by} {bz} minecraft:barrel")
            ok_chest = "Test passed" in h.try_command(f"execute if block {bx} {by + 1} {bz} minecraft:chest")
            self.check("B10", "脚下木桶 + 头顶箱子已生成", ok_barrel and ok_chest, f"({bx},{by},{bz})")
            barrel = h.try_command(f"data get block {bx} {by} {bz}")
            chest = h.try_command(f"data get block {bx} {by + 1} {bz}")
            self.notes["tide1"]["barrel"] = barrel
            self.notes["tide1"]["chest"] = chest
            barrel_need = ["minecraft:diamond", "minecraft:iron_pickaxe", "minecraft:torch", "minecraft:leather_helmet", "minecraft:iron_chestplate", "minecraft:leather_leggings", "minecraft:leather_boots"]
            chest_need = ["minecraft:iron_ingot", "minecraft:cobblestone"]
            self.check("B11", "木桶含快捷栏(9)与护甲(4)物品", all(x in barrel for x in barrel_need) and "Count: 5b" in barrel, f"missing={[x for x in barrel_need if x not in barrel]}")
            self.check("B12", "箱子含主背包物品", all(x in chest for x in chest_need) and "Count: 32b" in chest, f"missing={[x for x in chest_need if x not in chest]}")
            self.check("B13", "两类容器物品分离（木桶无主背包物，箱子无快捷栏物）", "minecraft:iron_ingot" not in barrel and "minecraft:diamond" not in chest)

        # 新背包：左手物保留、旧物品清空、发恢复罗盘
        inv = self.inventory()
        self.notes["tide1"]["inventory_after"] = inv
        self.check("B14", "左手金苹果 2 保留", "minecraft:golden_apple" in inv and "Count: 2b" in inv.split("minecraft:golden_apple")[-1][:40], inv[-300:])
        self.check("B15", "旧背包已清空（钻石/铁锭不在身上）", "minecraft:diamond" not in inv and "minecraft:iron_ingot" not in inv)
        self.check("B16", "发放恢复罗盘", "minecraft:recovery_compass" in inv)

        # 效果：新命格 + 累计≥3 的永久生命提升
        eff = self.effects()
        self.notes["tide1"]["effects_after"] = eff
        if isinstance(fate, int):
            info = build.FATES[fate]
            missing = [e for e, _ in info["effects"] if self.count_effects(eff, e) == 0]
            self.check("B17", f"新命格 {fate}《{info['name']}》效果已挂上", not missing, f"missing={missing}")
        if isinstance(song, int) and song >= 3:
            self.check("B18", "鲸歌≥3 永久生命提升 I", '"forge:id": "minecraft:health_boost"' in eff and "Amplifier: 0b" in eff)

        # 文字反馈
        mark = res["mark"]
        gain_msg = self.wait_any(lambda e: e.get("type") == "message" and "[鲸歌] 本次 +" in (e.get("text") or ""), 5, "gain_msg", since=mark)
        fate_ann = self.wait_any(lambda e: e.get("type") == "message" and "[命格]" in (e.get("text") or ""), 5, "fate_ann", since=mark)
        unlock_msg = self.wait_any(lambda e: e.get("type") == "message" and "解锁" in (e.get("text") or ""), 3, "unlock_msg", since=mark) if (isinstance(song, int) and song >= 3) else None
        self.check("B19", "聊天播报鲸歌结算", gain_msg is not None, (gain_msg or {}).get("text", ""))
        self.check("B20", "聊天播报新命格", fate_ann is not None, (fate_ann or {}).get("text", ""))
        if isinstance(song, int) and song >= 3:
            self.check("B21", "解锁播报（鲸歌≥3）", unlock_msg is not None, (unlock_msg or {}).get("text", ""))

        # 出生点记录
        spx = h.try_command(f"data get entity {USERNAME} SpawnX")
        spy = h.try_command(f"data get entity {USERNAME} SpawnY")
        spz = h.try_command(f"data get entity {USERNAME} SpawnZ")
        self.notes["tide1"]["spawnpoint_raw"] = [spx, spy, spz]
        if pos1:
            m1 = re.search(r"(-?\d+)", spx)
            m3 = re.search(r"(-?\d+)", spz)
            sx = int(m1.group(1)) if m1 else None
            sz = int(m3.group(1)) if m3 else None
            self.check("B22", "出生点已设到新岸（SpawnX/Z 接近落点）", sx is not None and sz is not None and abs(sx - pos1[0]) <= 2 and abs(sz - pos1[2]) <= 2, f"spawn=({sx},{sz}) pos=({pos1[0]:.1f},{pos1[2]:.1f})")
        # 清理
        no_anchor = "Test passed" in h.try_command("execute unless entity @e[type=armor_stand,tag=wf_anchor]")
        no_dest = "Test passed" in h.try_command("execute unless entity @e[type=armor_stand,tag=wf_dest]")
        self.check("B23", "临时标记盔甲架已清理", no_anchor and no_dest, f"anchor_gone={no_anchor} dest_gone={no_dest}")

    def phase_c_help(self) -> None:
        h = self.h
        mark = h.mark()
        h.chat("/trigger wf_help")
        hint = self.msg_contains("换一条命", 10, mark)
        time.sleep(0.5)
        inv = self.inventory()
        self.notes["help"] = {"hint": bool(hint), "inv": inv}
        self.check("C1", "/trigger wf_help 触发并重发提示+手记", hint is not None and "minecraft:written_book" in inv)

    def phase_d_second_tide(self) -> None:
        h = self.h
        res = self.trigger_tide("D")
        pos2, pos3 = res["pos_before"], res["pos_after"]
        self.notes["tide2"] = {"pos_before": pos2, "pos_after": pos3}
        self.check("D1", "第二次落潮完整走通（死亡→重生→新岸）", res["death"] is not None and res["respawn"] is not None and res["landed"] is not None)
        lives = self.get_score("wf_lives")
        gain = self.get_score("wf_gain")
        song = self.get_score("wf_song")
        pend = self.get_score("wf_pend")
        lvl = self.get_score("wf_lvl")
        self.notes["tide2"].update({"lives": lives, "gain": gain, "song": song, "pend": pend, "lvl": lvl})
        self.check("D2", "wf_lives=2", lives == 2, f"lives={lives}")
        # 死后等级归零 → 基础 2
        self.check("D3", "第二次鲸歌仅基础 2（等级归零、未满一天）", gain == 2, f"gain={gain} lvl={lvl}")
        if pos2 and pos3:
            dx, dy, dz = pos3[0] - pos2[0], pos3[1] - pos2[1], pos3[2] - pos2[2]
            d3 = math.sqrt(dx * dx + dy * dy + dz * dz)
            dh = math.hypot(dx, dz)
            self.notes["tide2"]["dist3"] = d3
            self.notes["tide2"]["dist_horiz"] = dh
            self.check("D4", "第二次新岸水平距离在 [870, 930]", 870.0 <= dh <= 930.0, f"horiz={dh:.1f} dist3={d3:.1f}")
        self.check("D5", "wf_pend 归零", pend == 0, f"pend={pend}")
        no_stand = "Test passed" in h.try_command("execute unless entity @e[type=armor_stand,tag=wf_anchor]") and "Test passed" in h.try_command("execute unless entity @e[type=armor_stand,tag=wf_dest]")
        self.check("D6", "无残留标记盔甲架", no_stand)

    def phase_e_loot_forge(self) -> None:
        h = self.h
        self.safe_reset()
        self.notes["loot"] = {}

        def draw_until_hit(table: str, max_draws: int = 30):
            hit_at = None
            inv_text = ""
            for i in range(1, max_draws + 1):
                h.try_command(f"clear {USERNAME}")
                loot_out = h.try_command(f"loot give {USERNAME} loot minecraft:chests/{table}")
                h.try_command("scoreboard players set #e2e wf_tmp -1")
                h.try_command(f"execute store result score #e2e wf_tmp run clear {USERNAME} {build.SHARD_ITEM} 0")
                n = self.score("#e2e", "wf_tmp")
                if isinstance(n, int) and n >= 1:
                    hit_at = i
                    inv_text = self.inventory()
                    self.notes["loot"][table] = {"draws": i, "loot_out": loot_out, "inv": inv_text}
                    break
            return hit_at, inv_text

        ship_at, ship_inv = draw_until_hit("shipwreck_treasure")
        self.check("E1", "shipwreck_treasure 实机抽到鲸歌残片（≤30 箱）", ship_at is not None, f"draws={ship_at}")
        self.check(
            "E2", "残片带 whalefall:\"shard\" 标记、CustomModelData:101 与“鲸歌残片”名字",
            'id: "minecraft:prismarine_crystals"' in ship_inv and 'whalefall: "shard"' in ship_inv
            and "CustomModelData: 101" in ship_inv and "鲸歌残片" in ship_inv,
            ship_inv[:220],
        )
        buried_at, _ = draw_until_hit("buried_treasure")
        self.check("E3", "buried_treasure 实机抽到鲸歌残片（≤30 箱）", buried_at is not None, f"draws={buried_at}")

        h.try_command(f"clear {USERNAME}")
        h.try_command(f"give {USERNAME} {build.SHARD_ITEM} 2")
        time.sleep(0.4)
        mark = h.mark()
        h.chat("/trigger wf_forge")
        lack = self.msg_contains("还差一些：你背包里有", 8, mark)
        time.sleep(0.5)
        forge0 = self.get_score("wf_forge")
        h.try_command("scoreboard players set #e2e wf_tmp -1")
        h.try_command(f"execute store result score #e2e wf_tmp run clear {USERNAME} {build.SHARD_ITEM} 0")
        shards_left = self.score("#e2e", "wf_tmp")
        inv = self.inventory()
        lack_text = flatten_chat_text(lack or {}) or json.dumps(lack or {}, ensure_ascii=False)
        self.check(
            "E4", "2 枚残片 → 提示还差一些（2 / 4），不铸号角且 2 枚残片仍在背包",
            lack is not None and "2 / 4" in lack_text and forge0 == 0 and "minecraft:goat_horn" not in inv
            and shards_left == 2,
            f"shards_left={shards_left} {lack_text[:140]}",
        )

        h.try_command(f"give {USERNAME} {build.SHARD_ITEM} 2")
        time.sleep(0.4)
        mark = h.mark()
        h.chat("/trigger wf_forge")
        forge_title = self.wait_title("鲸歌号角", 8, mark)
        forge_msg = self.msg_contains("4 枚残片合而为一", 8, mark)
        time.sleep(0.6)
        forge1 = self.get_score("wf_forge")
        inv = self.inventory()
        self.notes["forge"] = {"inv": inv}
        horn_ok = (
            'id: "minecraft:goat_horn"' in inv and 'whalefall: "horn"' in inv
            and 'instrument: "minecraft:dream_goat_horn"' in inv and "CustomModelData: 102" in inv
            and "鲸歌号角" in inv
        )
        self.check("E5", "4 枚残片 → 铸成鲸歌号角（标题+聊天）", forge_title is not None and forge_msg is not None, f"title={bool(forge_title)} msg={bool(forge_msg)}")
        self.check("E6", "号角 NBT：whalefall:horn + CustomModelData:102 + dream_goat_horn + 名字“鲸歌号角”，残片已消耗", horn_ok and "prismarine_crystals" not in inv and forge1 == 0, inv[:300])

    def phase_f_deep_boss(self) -> None:
        h = self.h
        # F1 错手
        h.try_command(f"item replace entity {USERNAME} weapon.mainhand with minecraft:bread 1")
        time.sleep(0.3)
        mark = h.mark()
        h.chat("/trigger wf_blow")
        wrong_hand = self.msg_contains("你需要把鲸歌号角握在主手里再吹响", 8, mark)
        time.sleep(0.4)
        self.check(
            "F1", "主手不是号角 → 拒绝并提示",
            wrong_hand is not None and not self.entity_exists("@e[type=minecraft:elder_guardian,tag=wf_whale]")
            and self.get_score("wf_blow") == 0,
            (wrong_hand or {}).get("text", "")[:120],
        )

        # F2 浅水（陆地出生点）
        h.try_command(f"item replace entity {USERNAME} weapon.mainhand with {build.HORN_ITEM}")
        time.sleep(0.3)
        held = "Test passed" in h.try_command(f"execute as {USERNAME} if predicate wf:holding_horn")
        mark = h.mark()
        h.chat("/trigger wf_blow")
        shallow = self.msg_contains("这里的水太浅", 8, mark)
        time.sleep(0.4)
        self.check(
            "F2", "主手号角但不在深海 → 拒绝并提示“水太浅”",
            held and shallow is not None and not self.entity_exists("@e[type=minecraft:elder_guardian,tag=wf_whale]"),
            f"held={held}",
        )

        spot = self.find_deep_spot()
        self.check(
            "F3", "定位可站立的深海群系水层（locate + forceload + 逐层检测）",
            spot is not None, f"spot={spot} locate={self.notes.get('deep_search', {}).get('locate')}",
        )
        if spot is None:
            return
        self.deep_spot = spot
        x, y, z = spot
        h.try_command(f"fill {x-1} {y-1} {z-1} {x+1} {y-1} {z+1} minecraft:stone replace minecraft:water")
        h.try_command(f"effect give {USERNAME} minecraft:water_breathing 900 0 true")
        h.try_command(f"effect give {USERNAME} minecraft:resistance 900 4 true")
        h.try_command(f"tp {USERNAME} {x+0.5} {y} {z+0.5}")
        time.sleep(1.2)
        pos = self.get_pos()
        here = h.try_command(f"execute at {USERNAME} if biome ~ ~ ~ #minecraft:is_deep_ocean")
        held = "Test passed" in h.try_command(f"execute as {USERNAME} if predicate wf:holding_horn")
        self.check(
            "F4", "已传送到深海站立点（群系=#is_deep_ocean，水中平台承托，主手号角）",
            "Test passed" in here and held and pos is not None and abs(pos[1] - y) < 0.2,
            f"pos={pos} biome={here}",
        )

        boss_sel = "@e[type=minecraft:elder_guardian,tag=wf_whale]"
        boss_one = "@e[type=minecraft:elder_guardian,tag=wf_whale,limit=1]"
        mark = h.mark()
        h.chat("/trigger wf_blow")
        boss_title = self.wait_title("鲸灵", 8, mark)
        boss_msg = self.msg_contains("鲸灵自海沟升起", 8, mark)
        time.sleep(0.8)
        exists = self.entity_exists(boss_sel)
        health = h.try_command(f"data get entity {boss_one} Health")
        cname = h.try_command(f"data get entity {boss_one} CustomName")
        state = self.score("#boss", "wf_state")
        blow0 = self.get_score("wf_blow")
        fighter = self.entity_exists("@a[tag=wf_fighter]")
        bar_val = self.bossbar_value()
        bar_vis = self.bossbar_visible()
        self.notes["boss_spawn"] = {
            "title": bool(boss_title), "msg": bool(boss_msg), "health": health, "cname": cname,
            "bar": self.bossbar_get("value"), "bar_players": self.bossbar_get("players"),
            "bar_visible": self.bossbar_get("visible"), "pos": self.get_pos(),
        }
        self.check(
            "F5", "深海吹号 → 鲸灵（远古守卫者）现身：标题+广播，#boss=1，wf_blow 归零",
            exists and boss_title is not None and boss_msg is not None and state == 1 and blow0 == 0 and fighter,
            f"state={state} blow={blow0} fighter={fighter}",
        )
        self.check(
            "F6", "鲸灵 300 血、名字“鲸灵”，Boss 条可见且 100",
            "300.0" in health and "鲸灵" in cname and bar_vis is True and bar_val == 100,
            f"health={health[:90]} cname={cname[:90]} bar={bar_val}/{bar_vis}",
        )

        # F7 重复吹号
        mark = h.mark()
        h.chat("/trigger wf_blow")
        dup_msg = self.msg_contains("鲸灵已经在现世了", 8, mark)
        time.sleep(0.5)
        h.try_command("scoreboard players set #e2e wf_tmp -1")
        h.try_command(f"execute store result score #e2e wf_tmp if entity {boss_sel}")
        cnt = self.score("#e2e", "wf_tmp")
        self.check("F7", "Boss 在场时二次吹号 → 拒绝（鲸灵已经在现世了），不重复召唤", dup_msg is not None and cnt == 1, f"cnt={cnt}")

        # F8 血量 → Boss 条同步
        h.try_command(f"data merge entity {boss_one} {{Health:150.0f}}")
        time.sleep(1.0)
        hp_score = self.score("#hp", "wf_boss_hp")
        pct_score = self.score("#pct", "wf_boss_hp")
        bar_val = self.bossbar_value()
        self.notes["boss_sync"] = {"hp": hp_score, "pct": pct_score, "bar": self.bossbar_get("value")}
        self.check(
            "F8", "鲸灵血量 150 → #hp=15000/#pct=50 → Boss 条 50",
            hp_score == 15000 and pct_score == 50 and bar_val == 50,
            f"hp={hp_score} pct={pct_score} bar={bar_val}",
        )

        # F8b 走远不误判：吹号后把机器人传送到 ~300 格外的出生点（没有 forceload 时 Boss 区块会卸载）
        kills_keep = self.get_score("wf_kills")
        ending_keep = self.get_score("wf_ending")
        h.try_command(f"tp {USERNAME} 32.5 72 -191.5")
        time.sleep(2.0)
        far_state = self.score("#boss", "wf_state")
        far_kills = self.get_score("wf_kills")
        far_ending = self.get_score("wf_ending")
        far_alive = self.entity_exists(boss_sel)
        far_marker = self.entity_exists("@e[type=minecraft:marker,tag=wf_force]")
        h.try_command(f"tp {USERNAME} {x+0.5} {y} {z+0.5}")
        time.sleep(1.2)
        back_alive = self.entity_exists(boss_sel)
        back_hp = self.score("#hp", "wf_boss_hp")
        self.notes["boss_far"] = {
            "far_state": far_state, "far_kills": far_kills, "far_ending": far_ending,
            "far_alive": far_alive, "far_marker": far_marker,
            "back_alive": back_alive, "back_hp": back_hp,
        }
        self.check(
            "F8b", "吹号后远离战场到区块卸载距离外：forceload 保活 Boss，不误判胜利、不重复发奖",
            far_state == 1 and far_kills == kills_keep and far_ending == ending_keep
            and far_alive and far_marker and back_alive and back_hp == 15000,
            f"far_state={far_state} far_kills={far_kills} far_ending={far_ending} "
            f"far_alive={far_alive} back_alive={back_alive} back_hp={back_hp}",
        )

        # F9 击杀 → 结算
        song_before = self.get_score("wf_song")
        kills_before = self.get_score("wf_kills")
        mark = h.mark()
        h.try_command(f"kill {boss_sel}")
        win_title = self.wait_title("鲸灵归海", 10, mark)
        win_msg = self.msg_contains("鲸灵沉回海沟", 10, mark)
        choice_msg = self.msg_contains("海在等你的回答", 10, mark)
        time.sleep(1.0)
        state = self.score("#boss", "wf_state")
        kills = self.get_score("wf_kills")
        song = self.get_score("wf_song")
        gain = self.get_score("wf_gain")
        ending = self.get_score("wf_ending")
        inv = self.inventory()
        bar_vis = self.bossbar_visible()
        fighter = self.entity_exists("@a[tag=wf_fighter]")
        boss_gone = not self.entity_exists(boss_sel)
        self.notes["boss_win"] = {"kills": kills, "song": song, "gain": gain, "ending": ending, "bar_visible": bar_vis, "inv": inv[:600]}
        heart_ok = (
            'id: "minecraft:heart_of_the_sea"' in inv and 'whalefall: "heart"' in inv
            and "CustomModelData: 103" in inv and "鲸灵之心" in inv
        )
        self.check("F9", "击杀鲸灵 → 结算：标题/广播/结局二选一提示", win_title is not None and win_msg is not None and choice_msg is not None, f"title={bool(win_title)} win={bool(win_msg)} choice={bool(choice_msg)}")
        self.check("F10", "鲸灵消失，#boss=0，Boss 条隐藏，wf_fighter 移除", boss_gone and state == 0 and bar_vis is False and not fighter, f"state={state} vis={bar_vis} fighter={fighter}")
        self.check(
            "F11", "奖励：wf_kills+1、+3 鲸歌、wf_gain=3、wf_ending=0",
            isinstance(kills, int) and kills == (kills_before or 0) + 1
            and song == (song_before or 0) + 3 and gain == 3 and ending == 0,
            f"kills={kills} song={song} gain={gain} ending={ending}",
        )
        self.check("F12", "获得【鲸灵之心】（heart_of_the_sea + whalefall:heart + CustomModelData:103）", heart_ok, inv[:260])

    def phase_g_endings(self) -> None:
        h = self.h
        # G1 留下
        mark = h.mark()
        h.chat("/trigger wf_stay")
        stay_title = self.wait_title("留下", 8, mark)
        stay_msg = self.msg_contains("你选择留下", 8, mark)
        time.sleep(0.6)
        ending = self.get_score("wf_ending")
        bless = self.get_score("wf_bless")
        stay = self.get_score("wf_stay")
        eff = self.effects()
        self.notes["stay"] = {"effects": eff[:800]}
        self.check(
            "G1", "/trigger wf_stay → 结局「留下」：ending=1/bless=1/stay=0，标题+提示",
            stay_title is not None and stay_msg is not None and ending == 1 and bless == 1 and stay == 0,
            f"ending={ending} bless={bless} stay={stay}",
        )
        self.check("G2", "留下后获得永久潮涌能量（conduit_power）", "conduit_power" in eff, eff[:200])

        # G8 双结局互斥：已选「留下」后再触发「再落潮一次」不得生效
        lives_keep = self.get_score("wf_lives")
        mark = h.mark()
        h.chat("/trigger wf_again")
        again_blocked = self.msg_contains("这一次的结局已经选过了", 8, mark)
        death_blocked = self.wait_any(lambda e: e.get("type") == "death", 2, "g8-death", since=mark)
        ending_b = self.get_score("wf_ending")
        bless_b = self.get_score("wf_bless")
        lives_b = self.get_score("wf_lives")
        self.notes["ending_mutex"] = {
            "msg": bool(again_blocked), "ending": ending_b, "bless": bless_b, "lives": lives_b,
        }
        self.check(
            "G8", "双结局互斥：选过「留下」后再 /trigger wf_again 被拒（无死亡、ending 仍 1）",
            again_blocked is not None and death_blocked is None and ending_b == 1
            and bless_b == 1 and lives_b == lives_keep,
            f"ending={ending_b} bless={bless_b} lives={lives_b}",
        )

        spot = self.deep_spot
        if spot is None:
            return
        x, y, z = spot
        # G3 再战鲸灵
        h.try_command(f"effect give {USERNAME} minecraft:water_breathing 900 0 true")
        h.try_command(f"effect give {USERNAME} minecraft:resistance 900 4 true")
        h.try_command(f"item replace entity {USERNAME} weapon.mainhand with {build.HORN_ITEM}")
        h.try_command(f"tp {USERNAME} {x+0.5} {y} {z+0.5}")
        time.sleep(1.0)
        song_pre = self.get_score("wf_song")
        kills_pre = self.get_score("wf_kills")
        mark = h.mark()
        h.chat("/trigger wf_blow")
        boss_title2 = self.wait_title("鲸灵", 8, mark)
        time.sleep(0.8)
        boss2 = self.entity_exists("@e[type=minecraft:elder_guardian,tag=wf_whale]")
        mark = h.mark()
        h.try_command("kill @e[type=minecraft:elder_guardian,tag=wf_whale]")
        win_title2 = self.wait_title("鲸灵归海", 10, mark)
        time.sleep(1.0)
        kills_mid = self.get_score("wf_kills")
        song_mid = self.get_score("wf_song")
        self.notes["boss2"] = {"kills": kills_mid, "song": song_mid}
        self.check(
            "G3", "第二次深海吹号 → 鲸灵再临并击杀（wf_kills=2）",
            boss2 and boss_title2 is not None and win_title2 is not None
            and kills_mid == (kills_pre or 0) + 1 and song_mid == (song_pre or 0) + 3,
            f"kills={kills_mid} song={song_mid}",
        )

        # G9 再落潮校验：潮水锁定时被拒，不扣选择、不加鲸歌
        h.try_command("scoreboard players set #lock wf_state 1")
        song_lock = self.get_score("wf_song")
        lives_lock = self.get_score("wf_lives")
        mark = h.mark()
        h.chat("/trigger wf_again")
        lock_msg = self.msg_contains("潮水还在送你去新岸", 8, mark)
        time.sleep(1.0)
        ending_l = self.get_score("wf_ending")
        song_l = self.get_score("wf_song")
        lives_l = self.get_score("wf_lives")
        h.try_command("scoreboard players set #lock wf_state 0")
        self.notes["again_lock"] = {
            "msg": bool(lock_msg), "ending": ending_l, "song": song_l, "lives": lives_l,
        }
        self.check(
            "G9", "#lock 占用时 /trigger wf_again 被拒：不改 ending、不加鲸歌、不落潮",
            lock_msg is not None and ending_l == 0 and song_l == song_lock and lives_l == lives_lock,
            f"ending={ending_l} song {song_lock}->{song_l}",
        )

        # G4 再落潮一次
        pos_before = self.get_pos()
        lives_pre = self.get_score("wf_lives")
        mark = h.mark()
        h.chat("/trigger wf_again")
        again_msg = self.msg_contains("你选择再落潮一次", 8, mark)
        death = self.wait_any(lambda e: e.get("type") == "death", 15, "again-death", since=mark)
        respawn = self.wait_any(lambda e: e.get("type") == "respawn", 20, "again-respawn", since=mark)
        landed = self.msg_contains("你被冲上了新的海岸", 20, mark)
        time.sleep(1.6)
        pos_after = self.get_pos()
        ending = self.get_score("wf_ending")
        lives = self.get_score("wf_lives")
        again = self.get_score("wf_again")
        song_end = self.get_score("wf_song")
        eff = self.effects()
        self.notes["again"] = {
            "pos_before": pos_before, "pos_after": pos_after, "lives": lives,
            "song": song_end, "ending": ending, "effects": eff[:600],
        }
        self.check(
            "G4", "/trigger wf_again → +5 鲸歌并立即落潮（死亡→重生→新岸）",
            again_msg is not None and death is not None and respawn is not None and landed is not None
            and ending == 2 and again == 0,
            f"ending={ending} again={again}",
        )
        dist_h = None
        d_ok = False
        if pos_before and pos_after:
            dist_h = math.hypot(pos_after[0] - pos_before[0], pos_after[2] - pos_before[2])
            d_ok = 870.0 <= dist_h <= 930.0
        self.check("G5", "再落潮新岸水平距离在 [870, 930]", d_ok, f"horiz={dist_h}")
        self.check(
            "G6", "wf_lives+1，鲸歌 = 再战结算 +5 + 本次落潮结算 2（等级 0、存活 < 1 天：精确值）",
            lives == (lives_pre or 0) + 1 and isinstance(song_end, int) and isinstance(song_mid, int)
            and song_end == song_mid + 5 + 2,
            f"lives {lives_pre}->{lives} song {song_mid}->{song_end}",
        )
        self.check("G7", "“留下”的潮涌能量跨世保留（落潮重生后仍在）", "conduit_power" in eff, eff[:200])

        # G10 win_nobody：无人领战时击杀鲸灵 → 只播报收尾、不发奖、清理战场标记
        boss_sel = "@e[type=minecraft:elder_guardian,tag=wf_whale]"
        spot10 = self.deep_spot
        if spot10 is not None:
            x10, y10, z10 = spot10
            h.try_command(f"effect give {USERNAME} minecraft:water_breathing 900 0 true")
            h.try_command(f"effect give {USERNAME} minecraft:resistance 900 4 true")
            h.try_command(f"item replace entity {USERNAME} weapon.mainhand with {build.HORN_ITEM}")
            h.try_command(f"tp {USERNAME} {x10+0.5} {y10} {z10+0.5}")
            time.sleep(1.0)
            song_pre10 = self.get_score("wf_song")
            kills_pre10 = self.get_score("wf_kills")
            ending_pre10 = self.get_score("wf_ending")
            mark = h.mark()
            h.chat("/trigger wf_blow")
            t10 = self.wait_title("鲸灵", 8, mark)
            time.sleep(0.8)
            spawned10 = self.entity_exists(boss_sel)
            # 模拟吹号者离线：移除 wf_fighter 标签
            h.try_command(f"tag {USERNAME} remove wf_fighter")
            h.try_command("tag @a remove wf_fighter")
            mark = h.mark()
            h.try_command(f"kill {boss_sel}")
            nobody_msg = self.msg_contains("深海恢复了平静", 8, mark)
            time.sleep(1.2)
            state10 = self.score("#boss", "wf_state")
            kills10 = self.get_score("wf_kills")
            song10 = self.get_score("wf_song")
            ending10 = self.get_score("wf_ending")
            marker_gone = not self.entity_exists("@e[type=minecraft:marker,tag=wf_force]")
            bar_vis10 = self.bossbar_visible()
            self.notes["win_nobody"] = {
                "state": state10, "kills": kills10, "song": song10, "ending": ending10,
                "marker_gone": marker_gone, "bar_visible": bar_vis10,
            }
            self.check(
                "G10", "无人领战时击杀鲸灵 → win_nobody 播报、#boss=0、Boss 条隐藏、不发奖、清掉战场标记",
                spawned10 and t10 is not None and nobody_msg is not None and state10 == 0
                and kills10 == kills_pre10 and song10 == song_pre10 and ending10 == ending_pre10
                and marker_gone and bar_vis10 is False,
                f"state={state10} kills={kills10} song={song10} ending={ending10} marker_gone={marker_gone}",
            )

    # ---- run -------------------------------------------------------------
    def run(self) -> int:
        h = self.h
        h.start()
        err = None
        try:
            sp = h.wait_event(lambda e: e.get("type") == "spawn", 90, "spawn")
            if not self.check("S0", "mineflayer 登录 Forge 服并 spawn", sp is not None, str((sp or {}).get("position"))):
                return 1
            # 预清理：把测试机器人拉回世界出生地、清掉历史探针残留与旧回潮匣，避免上一轮状态污染
            for c in (
                # 固定测试垫：地面固定 y=70，玩家站在 y=71（曾因清掉旧落潮匣把地面越清越低，导致回潮匣差一格、旧箱子残留）
                "setblock 32 70 -192 minecraft:stone",
                "setblock 32 71 -192 air",
                "setblock 32 72 -192 air",
                "setblock 32 73 -192 air",
                "spawnpoint WhaleBot 32 71 -192 0",
                f"tp {USERNAME} 32.5 71 -191.5",
                "kill @e[type=minecraft:armor_stand,tag=wf_probe]",
                "kill @e[type=minecraft:armor_stand,tag=wf_anchor]",
                "kill @e[type=minecraft:armor_stand,tag=wf_dest]",
                "execute at @e[type=minecraft:marker,tag=wf_force] run forceload remove ~-32 ~-32 ~32 ~32",
                "kill @e[type=minecraft:marker,tag=wf_force]",
                "scoreboard players set #boss wf_state 0",
                "tag @a remove wf_fighter",
                "kill @e[type=minecraft:elder_guardian,tag=wf_whale]",
                "bossbar set wf:whale visible false",
                "gamerule keepInventory false",
            ):
                h.try_command(c)
            time.sleep(1.5)
            self.phase_a_join()
            self.phase_b_first_tide()
            self.phase_c_help()
            self.phase_d_second_tide()
            self.phase_e_loot_forge()
            self.phase_f_deep_boss()
            self.phase_g_endings()
        except Exception as exc:  # noqa: BLE001
            err = exc
            self.check("X", "E2E 流程异常中断", False, repr(exc))
        finally:
            # 收尾：清掉测试用 forceload 与残留 Boss 状态，避免污染后续运行
            try:
                if self.deep_load:
                    h.try_command(f"forceload remove {self.deep_load[0]} {self.deep_load[1]}")
                h.try_command("execute at @e[type=minecraft:marker,tag=wf_force] run forceload remove ~-32 ~-32 ~32 ~32")
                h.try_command("kill @e[type=minecraft:marker,tag=wf_force]")
                h.try_command("scoreboard players set #boss wf_state 0")
                h.try_command("tag @a remove wf_fighter")
                h.try_command("kill @e[type=minecraft:elder_guardian,tag=wf_whale]")
                h.try_command("bossbar set wf:whale visible false")
            except Exception:  # noqa: BLE001
                pass
            h.close()
            passed = sum(1 for c in self.checks if c["pass"])
            total = len(self.checks)
            result = {
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "server": {"game_port": GAME_PORT, "rcon_port": RCON_PORT, "browser": "forge 1.20.1-47.3.1"},
                "passed": passed, "total": total,
                "checks": self.checks, "notes": self.notes,
            }
            (EVID / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            lines = [f"鲸落《换命》E2E 证据 · {result['timestamp']} · PASS {passed}/{total}", ""]
            for c in self.checks:
                lines.append(f"[{'PASS' if c['pass'] else 'FAIL'}] {c['id']} {c['desc']}" + (f"  | {c['detail']}" if c["detail"] else ""))
            lines += ["", "--- 备注（原始数据摘录） ---", json.dumps(self.notes, ensure_ascii=False, indent=2)[:12000]]
            (EVID / "result.txt").write_text("\n".join(lines), encoding="utf-8")
            verdict = "PASS" if all(c["pass"] for c in self.checks) else "FAIL"
            print(f"\nRESULT: {verdict} {passed}/{total} -> {EVID / 'result.txt'}")
        return 0 if err is None and all(c["pass"] for c in self.checks) else 1


if __name__ == "__main__":
    raise SystemExit(Run().run())
