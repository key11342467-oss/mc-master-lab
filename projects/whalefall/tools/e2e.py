"""鲸落《换命》E2E：真实 mineflayer 客户端 + RCON 服务端断言。

前提：Forge 1.20.1 测试服已启动，且 datapack `wf` 已部署到 world/datapacks/whalefall。
运行：python -X utf8 projects/whalefall/tools/e2e.py
输出：projects/whalefall/evidence/2026-12-31/（events.jsonl / transcript.jsonl / result.json / result.txt）

流程：
  Phase A 首次进服（on_join 进度 → wf:join）：欢迎语、命格、书与面包
  Phase B 第一次落潮：/trigger wf_tide → 标题/死亡/重生 → 回潮匣/左手物/新岸/鲸歌/命格/解锁
  Phase C /trigger wf_help 重领手记
  Phase D 第二次落潮（可重复性、锁释放、死亡重置）
"""
from __future__ import annotations

import json
import math
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from harness import Harness  # noqa: E402
import build  # noqa: E402

EVID = ROOT / "projects" / "whalefall" / "evidence" / "2026-12-31"
OUT = ROOT / ".tools" / "whalefall-test" / "e2e-run"
GAME_PORT = 25568
RCON_PORT = 25578
SERVER_DIR = ROOT / ".tools" / "forge-server"
USERNAME = "WhaleBot"


class Run:
    def __init__(self) -> None:
        EVID.mkdir(parents=True, exist_ok=True)
        self.h = Harness(
            EVID, game_port=GAME_PORT, rcon_port=RCON_PORT, username=USERNAME,
            timeout_sec=420, server_dir=SERVER_DIR, log_name="events.jsonl",
        )
        self.checks: list[dict] = []
        self.notes: dict = {}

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

    # ---- run -------------------------------------------------------------
    def run(self) -> int:
        h = self.h
        h.start()
        try:
            sp = h.wait_event(lambda e: e.get("type") == "spawn", 90, "spawn")
            if not self.check("S0", "mineflayer 登录 Forge 服并 spawn", sp is not None, str((sp or {}).get("position"))):
                return 1
            # 预清理：把测试机器人拉回世界出生地、清掉历史探针残留与旧回潮匣，避免上一轮状态污染
            for c in (
                "setblock 32 71 -192 air",
                "setblock 32 72 -192 air",
                "spawnpoint WhaleBot 32 72 -192 0",
                f"tp {USERNAME} 32.5 72 -191.5",
                "kill @e[type=minecraft:armor_stand,tag=wf_probe]",
                "kill @e[type=minecraft:armor_stand,tag=wf_anchor]",
                "kill @e[type=minecraft:armor_stand,tag=wf_dest]",
                "gamerule keepInventory false",
            ):
                h.try_command(c)
            time.sleep(1.5)
            self.phase_a_join()
            self.phase_b_first_tide()
            self.phase_c_help()
            self.phase_d_second_tide()
        finally:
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
            print(f"\nRESULT: PASS {passed}/{total} -> {EVID / 'result.txt'}")
        return 0 if all(c["pass"] for c in self.checks) else 1


if __name__ == "__main__":
    raise SystemExit(Run().run())
