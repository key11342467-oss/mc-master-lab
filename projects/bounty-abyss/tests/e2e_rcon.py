"""RCON end-to-end smoke test for Bounty Abyss V1 (temporary harness).

Drives a Carpet fake player through a full run: start -> every draft -> every
wave/boss -> victory.  Also verifies kit no-duplication, reroll, heal and the
first boss enrage trigger.  Uses only vanilla commands + Carpet fake player.
"""
from __future__ import annotations

import os
import re
import socket
import struct
import sys
import time

HOST = "127.0.0.1"
PORT = int(os.environ.get("ABYSS_RCON_PORT", "25577"))
PASSWORD = os.environ.get("RCON_PASSWORD", "")
PLAYER = os.environ.get("ABYSS_TEST_PLAYER", "abyss_probe")


class Rcon:
    def __init__(self) -> None:
        self.sock = socket.create_connection((HOST, PORT), timeout=10)
        self.sock.settimeout(10)
        self.next_id = 1
        self._send(3, PASSWORD)
        self._recv()

    def _send(self, kind: int, body: str) -> int:
        rid = self.next_id
        self.next_id += 1
        payload = struct.pack("<ii", rid, kind) + body.encode("utf-8") + b"\x00\x00"
        self.sock.sendall(struct.pack("<i", len(payload)) + payload)
        return rid

    def _recv_exact(self, n: int) -> bytes:
        buf = b""
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise ConnectionError("RCON connection closed")
            buf += chunk
        return buf

    def _recv(self) -> str:
        (length,) = struct.unpack("<i", self._recv_exact(4))
        data = self._recv_exact(length)
        _rid, _kind = struct.unpack("<ii", data[:8])
        return data[8:-2].decode("utf-8", errors="replace")

    def cmd(self, command: str) -> str:
        self._send(2, command)
        return self._recv().strip()

    def close(self) -> None:
        self.sock.close()


def check(cond: bool, msg: str) -> None:
    if not cond:
        print(f"FAIL: {msg}", flush=True)
        sys.exit(1)
    print(f"PASS: {msg}", flush=True)


def main() -> None:
    r = Rcon()
    if not PASSWORD:
        raise SystemExit("set RCON_PASSWORD")

    def score(target: str, obj: str) -> int | None:
        m = re.search(r"has (-?\d+)", r.cmd(f"scoreboard players get {target} {obj}"))
        return int(m.group(1)) if m else None

    def test(cond_cmd: str) -> bool:
        return r.cmd(cond_cmd).startswith("Test passed")

    def wait_for(predicate, timeout=4.0, label="condition"):
        end = time.time() + timeout
        last = None
        while time.time() < end:
            last = predicate()
            if last:
                return last
            time.sleep(0.15)
        raise AssertionError(f"timeout waiting for {label} (last={last!r})")

    def kill_all() -> None:
        r.cmd("execute as @e[tag=ab_enemy] run damage @s 1000 minecraft:player_attack by " + PLAYER)

    def walk(timeout: float = 6.0) -> None:
        """Simulate walking through the open gate while ab_phase == 6."""
        end = time.time() + timeout
        while time.time() < end:
            if score("#run", "ab_phase") != 6:
                return
            r.cmd(f"execute in minecraft:overworld as {PLAYER} at "
                  "@e[type=minecraft:marker,tag=ab_gate,limit=1] run tp @s ~ ~ ~")
            time.sleep(0.2)
        raise AssertionError(f"timeout waiting for the walk phase to end (phase={score('#run', 'ab_phase')})")

    # ---------- clean slate ----------
    r.cmd("function abyss:admin/reset")
    r.cmd(f"gamemode survival {PLAYER}")
    r.cmd(f"clear {PLAYER}")
    r.cmd(f"effect clear {PLAYER}")
    r.cmd(f"tag {PLAYER} remove ab_owner")
    r.cmd(f"function abyss:player/init")
    marks_before = score(PLAYER, "ab_marks") or 0
    r.cmd(f"execute as {PLAYER} run trigger ab_start set 1")
    wait_for(lambda: score("#run", "ab_phase") == 2, label="start draft")
    offers = [score(f"#offer{i}", "ab_tmp") for i in (1, 2, 3)]
    check(all(o and o > 0 for o in offers), f"start draft offers are populated: {offers}")
    # Even with enough gold, the rest button must be refused outside a boss-reward draft.
    r.cmd(f"scoreboard players set {PLAYER} ab_gold 20")
    r.cmd(f"execute as {PLAYER} run trigger ab_buy set 1")
    time.sleep(0.30)
    check((score(PLAYER, "ab_gold") or 0) == 20 and (score("#run", "ab_heal_used") or 0) == 0,
          "heal refused at the opening draft even with 20 gold (not a boss reward)")
    r.cmd(f"scoreboard players set {PLAYER} ab_gold 0")
    heal_locked_checked = True

    def arrow_total() -> int:
        inv = r.cmd(f"data get entity {PLAYER} Inventory")
        return sum(int(n) for n in re.findall(r'id: "minecraft:arrow", Count: (\d+)b', inv))

    inv = r.cmd(f"data get entity {PLAYER} Inventory")
    for item, want in (("iron_sword", 1), ("shield", 1), ("bow", 1), ("fishing_rod", 1),
                       ("iron_boots", 1), ("iron_leggings", 1), ("iron_chestplate", 1),
                       ("iron_helmet", 1)):
        got = inv.count(f'id: "minecraft:{item}"')
        check(got == want, f"kit item {item} granted exactly {want} time(s), got {got}")
    check("Count: 24b" in inv and "Count: 2b" in inv and "Count: 8b" in inv,
          "kit stack sizes are 24 arrows / 2 apples / 8 beef")
    check(arrow_total() == 24, f"starting arrows are exactly 24 (got {arrow_total()})")
    check('Slot: -106b, id: "minecraft:shield"' in inv, "shield sits in offhand slot -106 only")

    rerolled = False
    healed = False
    heal_second_checked = False
    enrage = False
    arrows_checked: set[int] = set()
    arrows_before_last_pick: int | None = None
    events: list[str] = []
    kills_before = score("#run", "ab_kills") or 0

    for step in range(120):
        phase = score("#run", "ab_phase")
        act, stage = score("#run", "ab_act"), score("#run", "ab_stage")
        dmode = score("#run", "ab_dmode")
        gold = score(PLAYER, "ab_gold")
        if phase == 0:
            events.append("victory")
            break
        if phase == 2:
            offers = [score(f"#offer{i}", "ab_tmp") for i in (1, 2, 3)]
            check(all(o and o > 0 for o in offers), f"draft offers populated at act {act} stage {stage}: {offers}")
            if not rerolled and (gold or 0) >= 5:
                before, g0 = offers, gold
                r.cmd(f"execute as {PLAYER} run trigger ab_reroll set 1")
                wait_for(lambda: score(PLAYER, "ab_gold") == g0 - 5, label="reroll cost")
                new = [score(f"#offer{i}", "ab_tmp") for i in (1, 2, 3)]
                check(new != before, f"reroll changed offers {before} -> {new}")
                rerolled = True
                gold = score(PLAYER, "ab_gold")
                offers = new
                events.append(f"reroll@{act}-{stage}")
            if (dmode == 2 and stage == 1 and act and act >= 2 and act not in arrows_checked
                    and arrows_before_last_pick is not None):
                got_arrows = arrow_total()
                check(got_arrows >= arrows_before_last_pick + 16,
                      f"act {act} first draft: act-clear arrow refill adds at least 16 arrows "
                      f"(before previous pick: {arrows_before_last_pick}, now: {got_arrows})")
                arrows_checked.add(act)
            if not healed and dmode == 2 and (gold or 0) >= 20:
                r.cmd(f"execute as {PLAYER} run damage @s 8 minecraft:magic")
                m = re.search(r"following entity data: ([\d.]+)f", r.cmd(f"data get entity {PLAYER} Health"))
                hp0 = float(m.group(1)) if m else None
                check(hp0 is not None and hp0 <= 18.0, f"damage lowered health before heal (hp={hp0})")
                r.cmd(f"execute as {PLAYER} run trigger ab_buy set 1")
                wait_for(lambda: score(PLAYER, "ab_gold") == gold - 20 and score("#run", "ab_heal_used") == 1,
                         label="heal cost + once-per-act flag")
                m = re.search(r"following entity data: ([\d.]+)f", r.cmd(f"data get entity {PLAYER} Health"))
                hp1 = float(m.group(1)) if m else None
                cur_maxhp = score("#run", "ab_maxhp") or 20
                check(hp1 is not None and abs(hp1 - min(float(cur_maxhp), hp0 + 8.0)) < 0.01,
                      f"heal restored up to 8 HP ({hp0} -> {hp1}, max {cur_maxhp}) for 20 gold")
                healed = True
                g_before_second = score(PLAYER, "ab_gold") or 0
                r.cmd(f"scoreboard players set {PLAYER} ab_gold 99")
                r.cmd(f"execute as {PLAYER} run damage @s 8 minecraft:magic")
                r.cmd(f"execute as {PLAYER} run trigger ab_buy set 1")
                time.sleep(0.30)
                check((score(PLAYER, "ab_gold") or 0) == 99 and (score("#run", "ab_heal_used") or 0) == 1,
                      "second heal in the same act is rejected even with 99 gold")
                heal_second_checked = True
                r.cmd(f"scoreboard players set {PLAYER} ab_gold {g_before_second}")
                events.append(f"heal@{act}-{stage}")
            arrows_before_last_pick = arrow_total()
            r.cmd(f"execute as {PLAYER} run trigger ab_pick1 set 1")
            wait_for(lambda: score("#run", "ab_phase") == 6, label="pick -> walk")
            walk()
            wait_for(lambda: score("#run", "ab_phase") == 1, label="walk -> fight")
            wait_for(lambda: test("execute in minecraft:overworld if entity @e[tag=ab_enemy]"),
                     label="enemy wave spawned")
            continue
        if phase == 1:
            boss_present = test("execute in minecraft:overworld if entity @e[tag=ab_boss]")
            if boss_present and not enrage:
                bossid = score("#run", "ab_bossid")
                bmax = score("#run", "ab_bmax") or 0
                # knock the boss to ~45% of max: inside C3 P2 band (35% < hp <= 65%) ->
                # ab_bphase==1 and P2 adds; P3 (<=35%) is intentionally not reached by this probe
                hit = max(1, int(bmax * 0.55))
                hp_before = score("#alive", "ab_tmp")
                r.cmd(f"execute as @e[tag=ab_boss,limit=1] run damage @s {hit} minecraft:player_attack by {PLAYER}")
                wait_for(lambda: score("#run", "ab_bphase") == 1, label="boss enrage phase")
                adds = score("#alive", "ab_tmp") or 0
                check(adds >= 1, f"boss {bossid} enrage adds spawned (alive={adds} from {hp_before})")
                enrage = True
                events.append(f"enrage-{bossid}@{act}-{stage}")
            kill_all()
            wait_for(lambda: score("#run", "ab_phase") in (0, 2, 3, 6), label="wave cleared -> draft/fork/walk/victory")
            continue
        if phase == 3:
            offers = [score(f"#offer{i}", "ab_tmp") for i in (1, 2, 3)]
            check(all(o and 1 <= o <= 5 for o in offers) and len(set(offers)) == 3,
                  f"fork at act {act} offers 3 distinct route nodes: {offers}")
            r.cmd(f"execute as {PLAYER} run trigger ab_pick1 set 1")
            wait_for(lambda: score("#run", "ab_phase") == 6, label="route picked -> walk")
            walk()
            wait_for(lambda: score("#run", "ab_phase") in (1, 2, 4, 5), label="route room entered")
            events.append(f"route{offers[0]}@{act}")
            continue
        if phase == 6:
            walk()
            events.append(f"walk@{act}-{stage}")
            continue
        if phase == 4:
            ev = score("#run", "ab_event")
            check(ev is not None and 1 <= ev <= 12, f"event id is in 1..12 (got {ev})")
            r.cmd(f"execute as {PLAYER} run trigger ab_pick1 set 1")
            wait_for(lambda: score("#run", "ab_phase") == 2, label="event resolved -> draft")
            events.append(f"event{ev}@{act}")
            continue
        if phase == 5:
            for name, cost in (("ab_shop1", 18), ("ab_shop2", 12), ("ab_shop3", 10)):
                if (score(PLAYER, "ab_gold") or 0) >= cost:
                    r.cmd(f"execute as {PLAYER} run trigger {name} set 1")
                    time.sleep(0.2)
            r.cmd(f"execute as {PLAYER} run trigger ab_leave set 1")
            wait_for(lambda: score("#run", "ab_phase") == 2, label="shop -> draft")
            events.append(f"shop@{act}")
            continue
        raise AssertionError(f"unexpected phase={phase} at act {act} stage {stage}")

    check(phase == 0, "run ended (phase 0)")
    check(rerolled, "reroll was exercised")
    check(heal_locked_checked, "heal was rejected outside a boss-reward draft")
    check(healed, "heal was exercised after a boss")
    check(heal_second_checked, "second heal in the same act was rejected")
    check(enrage, "a boss enrage was exercised")
    check(arrows_checked == {2, 3}, f"arrow refill checked at both act 2 and act 3 first drafts ({sorted(arrows_checked)})")
    marks = score(PLAYER, "ab_marks") or 0
    check(marks > marks_before, f"run marks increased above pre-run value (before={marks_before}, after={marks})")
    check((score("#run", "ab_phase") or 0) == 0, "run phase reset to 0 after cleanup")
    check(not test(f"execute as {PLAYER} if entity @s[tag=ab_owner]"),
          "owner tag cleared after finish")
    check(not test("execute in minecraft:overworld if entity @e[tag=ab_enemy]"),
          "no ab_enemy left after run")
    bar = r.cmd("bossbar get abyss:boss players")
    check("has no players" in bar or "has 0 player(s)" in bar,
          "bossbar has no players after finish")
    print("EVENTS:", ", ".join(events), flush=True)
    print(f"RESULT: PASS (marks {marks_before} -> {marks}, steps={step + 1})", flush=True)
    r.close()


if __name__ == "__main__":
    main()
