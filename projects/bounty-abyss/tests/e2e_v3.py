"""RCON end-to-end test for the Bounty Abyss V3 "adventures & relics" release.

Requires a running 1.20.1 Carpet server with the current pack loaded.
Sets up controlled scenarios with a fake player and verifies:

* stage-2 clear opens a 3-way fork (phase 3), three distinct valid nodes
* fight / elite / rest nodes via the real trigger flow (route picks)
* all 12 events open and resolve, plus deterministic and chance branches
* all 8 relics: grant_random uniqueness, each passive effect
* shop: relic box / card page / heal page, costs, once-per-node, guards
* stage-2 clear no longer goes straight to draft; V2 clear rewards still hold

Environment: RCON_PASSWORD (required), ABYSS_RCON_PORT (default 25577),
ABYSS_TEST_PLAYER (default abyss_probe).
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
if not PASSWORD:
    raise SystemExit("set RCON_PASSWORD before running e2e_v3.py")

CHECKS = 0
CARD_IDS = list(range(1, 29))


class Rcon:
    """Small RCON client that also drains trailing response packets."""

    def __init__(self) -> None:
        self.sock = socket.create_connection((HOST, PORT), timeout=10)
        self.sock.settimeout(10)
        self.next_id = 1
        self._send(3, PASSWORD)
        self._recv_packet(5.0)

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

    def _recv_packet(self, wait: float) -> str | None:
        self.sock.settimeout(wait)
        try:
            hdr = self._recv_exact(4)
        except (socket.timeout, TimeoutError):
            return None
        (length,) = struct.unpack("<i", hdr)
        self.sock.settimeout(10)
        data = self._recv_exact(length)
        return data[8:-2].decode("utf-8", errors="replace")

    def cmd(self, command: str) -> str:
        self._send(2, command)
        first = self._recv_packet(10.0)
        if first is None:
            return ""
        parts = [first]
        while True:
            more = self._recv_packet(0.05)
            if more is None:
                break
            parts.append(more)
        return "".join(parts).strip()

    def close(self) -> None:
        self.sock.close()


r = Rcon()


def check(cond: bool, msg: str) -> None:
    global CHECKS
    CHECKS += 1
    if not cond:
        print(f"FAIL: {msg}", flush=True)
        try:
            cleanup()
        finally:
            sys.exit(1)
    print(f"PASS: {msg}", flush=True)


def score(target: str, obj: str) -> int | None:
    out = r.cmd(f"scoreboard players get {target} {obj}")
    m = re.search(r"has (-?\d+)", out)
    return int(m.group(1)) if m else None


def near(a: float | None, b: float, tol: float = 0.75) -> bool:
    return a is not None and abs(a - b) <= tol


def effects(target: str) -> dict[int, tuple[int, int]]:
    out = r.cmd(f"data get entity {target} ActiveEffects")
    found = re.findall(r"Duration: (-?\d+), Id: (\d+), Amplifier: (\d+)b", out)
    return {int(eid): (int(amp), int(dur)) for dur, eid, amp in found}


def count_enemies() -> int:
    r.cmd("scoreboard players set #n ab_tmp 0")
    r.cmd("execute in minecraft:overworld as @e[tag=ab_enemy] run scoreboard players add #n ab_tmp 1")
    return score("#n", "ab_tmp") or 0


def health_of(selector: str) -> float | None:
    out = r.cmd(f"data get entity {selector} Health")
    m = re.search(r"following entity data: ([\d.]+)", out)
    return float(m.group(1)) if m else None


def max_health() -> float:
    out = r.cmd(f"attribute {PLAYER} minecraft:generic.max_health get")
    m = re.search(r"is ([\d.]+)", out)
    return float(m.group(1)) if m else -1.0


def offers() -> list[int | None]:
    return [score(f"#offer{i}", "ab_tmp") for i in (1, 2, 3)]


def valid_distinct(off: list[int | None], lo: int, hi: int) -> bool:
    return all(o is not None and lo <= o <= hi for o in off) and len(set(off)) == 3


def owned_relics() -> int:
    return sum(score("#run", f"ab_relic{rid}") or 0 for rid in range(1, 9))


def total_lv() -> int:
    return sum(score("#run", f"ab_lv{cid}") or 0 for cid in CARD_IDS)


def cleanup() -> None:
    r.cmd(f"player {PLAYER} spawn")
    r.cmd(f"gamemode survival {PLAYER}")
    r.cmd("function abyss:admin/reset")
    r.cmd(f"tag {PLAYER} remove ab_owner")
    r.cmd(f"clear {PLAYER}")
    r.cmd(f"effect clear {PLAYER}")
    r.cmd("function abyss:run/reset_scores")
    r.cmd(f"scoreboard players set {PLAYER} ab_gold 0")
    r.cmd(f"tp {PLAYER} 2000.5 252.0 2000.5 0 0")
    r.cmd("function abyss:player/init")


def dummy(tag: str, extra_tags: list[str], x: float, z: float) -> None:
    tags = ",".join(f'"{t}"' for t in ["ab_enemy", tag, *extra_tags])
    r.cmd(
        f"execute in minecraft:overworld run summon minecraft:villager {x} 252.0 {z} "
        f'{{Tags:[{tags}],NoAI:1b,Silent:1b,PersistenceRequired:1b,Health:500.0f,'
        'Attributes:[{Name:"generic.max_health",Base:500.0d},'
        '{Name:"generic.knockback_resistance",Base:1.0d}],DeathLootTable:"minecraft:empty"}'
    )


def fresh(act: int = 1, stage: int = 1, phase: int = 0, cards: dict[int, int] | None = None,
          gold: int = 0, health: int = 20, relics: tuple[int, ...] = (),
          node: int = 0, event: int = 0, bought: tuple[int, int, int] = (0, 0, 0),
          dmode: int = 0, offers_: tuple[int, int, int] = (0, 0, 0),
          marks: int = 0, kills: int = 0, next_: int = 0, room: int = 0) -> None:
    cleanup()
    r.cmd(f"tag {PLAYER} add ab_owner")
    r.cmd(f"scoreboard players set {PLAYER} ab_class 1")
    r.cmd(f"scoreboard players set {PLAYER} ab_gold {gold}")
    r.cmd(f"scoreboard players set {PLAYER} ab_use 0")
    if phase == 1:
        # keep one living enemy so the fight tick does not auto-clear in the
        # middle of per-command setup; explicit tests kill it themselves.
        dummy("ab_fresh", [], 2002.5, 2002.5)
    r.cmd("scoreboard players set #run ab_phase " + str(phase))
    r.cmd("scoreboard players set #run ab_act " + str(act))
    r.cmd("scoreboard players set #run ab_stage " + str(stage))
    r.cmd("scoreboard players set #run ab_class 1")
    r.cmd("scoreboard players set #run ab_dmode " + str(dmode))
    r.cmd("scoreboard players set #run ab_node " + str(node))
    r.cmd("scoreboard players set #run ab_event " + str(event))
    r.cmd("scoreboard players set #run ab_next " + str(next_))
    r.cmd("scoreboard players set #run ab_room " + str(room))
    r.cmd("scoreboard players set #run ab_run_marks " + str(marks))
    r.cmd("scoreboard players set #run ab_kills " + str(kills))
    for i in (1, 2, 3):
        r.cmd(f"scoreboard players set #offer{i} ab_tmp " + str(offers_[i - 1]))
    for i, v in enumerate(bought, 1):
        r.cmd(f"scoreboard players set #run ab_bought{i} {v}")
    for rid in range(1, 9):
        r.cmd(f"scoreboard players set #run ab_relic{rid} {1 if rid in relics else 0}")
    for cid, level in (cards or {}).items():
        r.cmd(f"scoreboard players set #run ab_lv{cid} {level}")
    deaths = score(PLAYER, "ab_deaths") or 0
    r.cmd(f"scoreboard players set {PLAYER} ab_death_seen {deaths}")
    r.cmd(f"effect give {PLAYER} minecraft:instant_health 1 20 true")
    if health < 20:
        r.cmd(f"damage {PLAYER} {20 - health} minecraft:magic")


def use(path: str) -> None:
    r.cmd(f"execute as {PLAYER} run function abyss:{path}")


def trigger(name: str) -> None:
    r.cmd(f"execute as {PLAYER} run trigger {name} set 1")


def wait_until(pred, timeout: float = 4.0) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        if pred():
            return True
        time.sleep(0.1)
    return bool(pred())


def walk(timeout: float = 6.0) -> bool:
    """Simulate walking through the open gate while ab_phase == 6."""
    end = time.time() + timeout
    while time.time() < end:
        if score("#run", "ab_phase") != 6:
            return True
        r.cmd(f"execute in minecraft:overworld as {PLAYER} at "
              "@e[type=minecraft:marker,tag=ab_gate,limit=1] run tp @s ~ ~ ~")
        time.sleep(0.2)
    return score("#run", "ab_phase") != 6


def player_pos() -> tuple[float, float, float] | None:
    out = r.cmd(f"data get entity {PLAYER} Pos")
    m = re.search(r"following entity data: \[(-?[\d.]+)d, (-?[\d.]+)d, (-?[\d.]+)d\]", out)
    return (float(m.group(1)), float(m.group(2)), float(m.group(3))) if m else None


def kill_all_enemies() -> None:
    r.cmd("execute as @e[tag=ab_enemy] run damage @s 1000 minecraft:generic")
    r.cmd("kill @e[tag=ab_enemy]")


# --------------------------------------------------------------------------- 1. fork

r.cmd("function abyss:world/setup")  # place the ten rooms and the gate markers

# stage-2 clear opens the gate to the fork hall and pays normal clear rewards
fresh(act=1, stage=2, phase=1)
use("run/cleared")
check(score("#run", "ab_phase") == 6 and score("#run", "ab_next") == 8,
      f"clearing stage 2 points the player to the fork hall (phase={score('#run', 'ab_phase')}, next={score('#run', 'ab_next')})")
check(score(PLAYER, "ab_gold") == 10, f"act 1 stage 2 clear pays 10 gold (got {score(PLAYER, 'ab_gold')})")
check(score("#run", "ab_run_marks") == 1, f"act 1 stage 2 clear grants 1 mark (got {score('#run', 'ab_run_marks')})")
check(score("#run", "ab_stage") == 2,
      f"fork route keeps stage 2 (stage={score('#run', 'ab_stage')})")
time.sleep(0.4)
check(score("#run", "ab_phase") == 6, "walk phase waits while the player stands away from any gate")
ok = walk()
check(ok and score("#run", "ab_phase") == 3,
      f"stepping through the gate reaches the fork (phase={score('#run', 'ab_phase')})")
check(score("#run", "ab_room") == 8, f"walking into the fork hall sets ab_room 8 (got {score('#run', 'ab_room')})")
check(score("#run", "ab_dmode") == 1, f"fork draft uses dmode 1 (got {score('#run', 'ab_dmode')})")
pos = player_pos()
check(pos is not None and near(pos[0], 2061.5) and near(pos[1], 252.0) and near(pos[2], 2093.5),
      f"fork hall teleports to its centre (pos={pos})")
check(valid_distinct(offers(), 1, 5), f"fork offers 3 distinct nodes in 1..5 (got {offers()})")

# repeated rolls always give 3 distinct valid nodes
rolls_ok = True
seen_nodes = set()
for _ in range(10):
    fresh(act=1, stage=2, phase=1)
    use("run/open_fork")
    off = offers()
    if not valid_distinct(off, 1, 5) or score("#run", "ab_phase") != 3:
        rolls_ok = False
    seen_nodes.update(o for o in off if o is not None)
check(rolls_ok, "10 consecutive fork rolls all yield 3 distinct valid nodes")
check(seen_nodes == {1, 2, 3, 4, 5}, f"random fork rolls cover all 5 node types (seen {sorted(seen_nodes)})")

# pick guards
fresh(stage=2, phase=3, offers_=(0, 0, 0))
trigger("ab_pick1")
time.sleep(0.3)
check(score("#run", "ab_phase") == 3, "picking an empty fork slot is rejected")
fresh(stage=2, phase=0, offers_=(1, 2, 3))
trigger("ab_pick1")
time.sleep(0.3)
check(score("#run", "ab_phase") == 0, "picking a route outside the fork phase is ignored")
fresh(stage=2, phase=3, offers_=(1, 2, 3))
trigger("ab_leave")
time.sleep(0.3)
check(score("#run", "ab_phase") == 3, "leaving during the fork phase is ignored")

# --------------------------------------------------------------------------- 2. fight node

fresh(stage=2, phase=3, offers_=(1, 2, 3), room=8)
trigger("ab_pick1")
ok = wait_until(lambda: score("#run", "ab_phase") == 6 and score("#run", "ab_next") == 2)
check(ok, f"picking the fight fork points to combat_a (phase={score('#run', 'ab_phase')}, next={score('#run', 'ab_next')})")
check(walk() and score("#run", "ab_phase") == 1 and count_enemies() >= 4,
      f"walking into combat_a starts the fight wave (phase={score('#run', 'ab_phase')}, enemies={count_enemies()})")
check(score("#run", "ab_room") == 2 and score("#run", "ab_node") == 1,
      f"fight room is combat_a with node 1 (room={score('#run', 'ab_room')}, node={score('#run', 'ab_node')})")
check(player_pos() is not None and near(player_pos()[0], 1965.5) and near(player_pos()[2], 2093.5),
      f"fight teleports to combat_a centre (pos={player_pos()})")
kill_all_enemies()
ok = wait_until(lambda: score("#run", "ab_phase") == 2)
check(ok, f"clearing the fight node returns to draft (phase={score('#run', 'ab_phase')})")
check(score(PLAYER, "ab_gold") == 12, f"fight node pays 12 gold (got {score(PLAYER, 'ab_gold')})")
check(score("#run", "ab_run_marks") == 1, f"fight node grants 1 mark (got {score('#run', 'ab_run_marks')})")
check(score("#run", "ab_stage") == 3 and score("#run", "ab_dmode") == 1 and score("#run", "ab_node") == 0,
      f"fight node advances to boss-stage draft (stage={score('#run', 'ab_stage')}, dmode={score('#run', 'ab_dmode')}, node={score('#run', 'ab_node')})")
check(owned_relics() == 0, "fight node never grants a relic")
check(valid_distinct(offers(), 1, 28), f"post-fight draft offers 3 distinct cards (got {offers()})")

# --------------------------------------------------------------------------- 3. elite node via trigger

fresh(stage=2, phase=3, offers_=(2, 1, 3), room=8)
trigger("ab_pick1")
ok = wait_until(lambda: score("#run", "ab_phase") == 6 and score("#run", "ab_next") == 4)
check(ok, f"picking the elite fork points to the elite hall (next={score('#run', 'ab_next')})")
check(walk() and score("#run", "ab_phase") == 1 and count_enemies() >= 1,
      f"walking into the elite hall starts the fight (phase={score('#run', 'ab_phase')}, enemies={count_enemies()})")
check(score("#run", "ab_node") == 2, f"elite fork records node 2 (got {score('#run', 'ab_node')})")
kill_all_enemies()
ok = wait_until(lambda: score("#run", "ab_phase") == 2)
check(ok, f"clearing the elite node returns to draft (phase={score('#run', 'ab_phase')})")
check(score(PLAYER, "ab_gold") == 8, f"elite node pays 8 gold (got {score(PLAYER, 'ab_gold')})")
check(score("#run", "ab_run_marks") == 2, f"elite node grants 2 marks (got {score('#run', 'ab_run_marks')})")
check(owned_relics() == 1, f"elite node grants exactly one relic (owned={owned_relics()})")
check(score("#run", "ab_stage") == 3 and score("#run", "ab_dmode") == 1 and score("#run", "ab_node") == 0,
      "elite node advances to boss-stage draft and clears node state")
check(valid_distinct(offers(), 1, 28), f"post-elite draft offers 3 distinct cards (got {offers()})")

# --------------------------------------------------------------------------- 4. rest node via trigger

fresh(stage=2, phase=3, offers_=(3, 1, 2), health=12, room=8)
trigger("ab_pick1")
ok = wait_until(lambda: score("#run", "ab_phase") == 6 and score("#run", "ab_next") == 5)
check(ok, f"picking the rest fork points to the camp (next={score('#run', 'ab_next')})")
check(walk() and score("#run", "ab_phase") == 2,
      f"resting at the camp returns to draft (phase={score('#run', 'ab_phase')})")
check(near(health_of(PLAYER), 20.0, 0.5), f"rest heals 8 (12 -> {health_of(PLAYER)})")
check(score(PLAYER, "ab_gold") == 0, f"rest grants no gold (got {score(PLAYER, 'ab_gold')})")
check(score("#run", "ab_stage") == 3 and score("#run", "ab_dmode") == 1 and score("#run", "ab_node") == 0,
      "rest advances to boss-stage draft")
check(valid_distinct(offers(), 1, 28), f"post-rest draft offers 3 distinct cards (got {offers()})")

# --------------------------------------------------------------------------- 5. event node

# enter via fork trigger, force event 1 (blood spring) and take option 1 (+8 hp, -5 gold)
fresh(stage=2, phase=3, offers_=(4, 1, 2), gold=10, health=12, room=8)
trigger("ab_pick1")
ok = wait_until(lambda: score("#run", "ab_phase") == 6 and score("#run", "ab_next") == 6)
check(ok, f"picking the event fork points to the event room (next={score('#run', 'ab_next')})")
check(walk() and score("#run", "ab_phase") == 4,
      f"walking into the event room opens the event phase (phase={score('#run', 'ab_phase')})")
eid = score("#run", "ab_event")
check(eid is not None and 1 <= eid <= 12, f"event roll picks an event in 1..12 (got {eid})")
r.cmd("scoreboard players set #run ab_event 1")
trigger("ab_pick1")
ok = wait_until(lambda: score("#run", "ab_phase") == 2)
check(ok, f"resolving an event returns to draft (phase={score('#run', 'ab_phase')})")
check(score(PLAYER, "ab_gold") == 5 and near(health_of(PLAYER), 20.0, 0.5),
      f"blood spring option 1: -5 gold and +8 hp (gold={score(PLAYER, 'ab_gold')}, hp={health_of(PLAYER)})")
check(score("#run", "ab_stage") == 3 and score("#run", "ab_dmode") == 1 and score("#run", "ab_node") == 0,
      "event advances to boss-stage draft")
check(valid_distinct(offers(), 1, 28), f"post-event draft offers 3 distinct cards (got {offers()})")

# every one of the 12 events: option 3 (leave) completes back to draft
for e in range(1, 13):
    fresh(stage=2, phase=4, event=e)
    trigger("ab_pick3")
    ok = wait_until(lambda: score("#run", "ab_phase") == 2)
    check(ok and score("#run", "ab_stage") == 3 and score("#run", "ab_dmode") == 1,
          f"event {e} option 3 completes back to boss-stage draft")

# deterministic branches via direct function calls
fresh(phase=4, event=1)
use("event/opt/1/2")
check(score(PLAYER, "ab_gold") == 0 and score("#run", "ab_run_marks") == 2,
      f"blood spring option 2: gold -8 clamps at 0, marks +2 (gold={score(PLAYER, 'ab_gold')}, marks={score('#run', 'ab_run_marks')})")
fresh(phase=4, event=2)
use("event/opt/2/1/s")
check(score(PLAYER, "ab_gold") == 15 and score("#run", "ab_run_marks") == 1,
      f"lost chest success: +15 gold, +1 mark (gold={score(PLAYER, 'ab_gold')})")
fresh(phase=4, event=2)
use("event/opt/2/1/f")
check(near(health_of(PLAYER), 16.0, 0.5), f"lost chest failure: -4 hp (hp={health_of(PLAYER)})")
fresh(phase=4, event=3, gold=10)
use("event/opt/3/1/f")
check(score(PLAYER, "ab_gold") == 0, f"gamble loss clamps gold at 0 (got {score(PLAYER, 'ab_gold')})")
fresh(phase=4, event=3)
use("event/opt/3/1/s")
check(score(PLAYER, "ab_gold") == 20, f"gamble win pays +20 gold (got {score(PLAYER, 'ab_gold')})")
fresh(phase=4, event=4, health=20)
use("event/opt/4/1")
check(near(health_of(PLAYER), 12.0, 0.5) and total_lv() == 1,
      f"altar option 1: -8 hp and one card level (hp={health_of(PLAYER)}, lv={total_lv()})")
fresh(phase=4, event=6)
use("event/opt/6/1/s")
check(score("#ok", "ab_tmp") == 1 and owned_relics() == 1, "mist chest success grants a relic")
fresh(phase=4, event=6, relics=tuple(range(1, 9)))
use("event/opt/6/1/s")
check(score("#ok", "ab_tmp") == 0 and score(PLAYER, "ab_gold") == 10 and owned_relics() == 8,
      f"mist chest with full collection converts to 10 gold (gold={score(PLAYER, 'ab_gold')})")
fresh(phase=4, event=9)
use("event/opt/9/1")
check(near(health_of(PLAYER), 16.0, 0.5) and owned_relics() == 1,
      f"veteran relic: -4 hp and one relic (hp={health_of(PLAYER)}, relics={owned_relics()})")
fresh(phase=4, event=10, marks=3)
use("event/opt/10/1/f")
check(score("#run", "ab_run_marks") == 1, f"abyss echo failure: -2 marks (got {score('#run', 'ab_run_marks')})")
fresh(phase=4, event=10)
use("event/opt/10/1/s")
check(total_lv() == 1 and score(PLAYER, "ab_gold") == 0, "abyss echo success grants a card upgrade")
fresh(phase=4, event=11, health=4)
use("event/opt/11/1")
check(near(health_of(PLAYER), 4.0, 0.5) and score(PLAYER, "ab_gold") == 16,
      f"thorn gate never kills: 4 hp vs -8 survives and still pays 16 gold (hp={health_of(PLAYER)}, gold={score(PLAYER, 'ab_gold')})")
fresh(phase=4, event=12, health=12)
use("event/opt/12/1")
check(near(health_of(PLAYER), 20.0, 0.5), f"campfire heals 8 (12 -> {health_of(PLAYER)})")

# --------------------------------------------------------------------------- 6. shop

fresh(stage=2, phase=5, gold=50)
trigger("ab_shop1")
ok = wait_until(lambda: score(PLAYER, "ab_gold") == 32)
check(ok and score("#run", "ab_bought1") == 1 and owned_relics() == 1,
      f"shop relic box costs 18 and grants a relic (gold={score(PLAYER, 'ab_gold')}, relics={owned_relics()})")
trigger("ab_shop1")
time.sleep(0.3)
check(score(PLAYER, "ab_gold") == 32 and owned_relics() == 1, "shop relic box cannot be bought twice")
trigger("ab_shop2")
ok = wait_until(lambda: score(PLAYER, "ab_gold") == 20)
check(ok and total_lv() == 1 and score("#run", "ab_bought2") == 1,
      f"shop card page costs 12 and upgrades a card (gold={score(PLAYER, 'ab_gold')}, lv={total_lv()})")
trigger("ab_shop2")
time.sleep(0.3)
check(score(PLAYER, "ab_gold") == 20, "shop card page cannot be bought twice")
# Heal page in a deterministic state: no random relic/card from the other two
# pages, so max HP (and therefore the healed total) cannot drift with the roll.
fresh(stage=2, phase=5, gold=30, bought=(1, 1, 0))
use("run/effects")  # refreshes ab_maxhp from the base player config
r.cmd(f"effect clear {PLAYER}")
r.cmd(f"damage {PLAYER} 8 minecraft:magic")
time.sleep(0.2)
trigger("ab_shop3")
ok = wait_until(lambda: score(PLAYER, "ab_gold") == 20)
check(ok and score("#run", "ab_bought3") == 1 and near(health_of(PLAYER), 20.0, 0.5),
      f"shop heal costs 10 and heals 8 (gold={score(PLAYER, 'ab_gold')}, hp={health_of(PLAYER)})")
trigger("ab_shop3")
time.sleep(0.3)
check(score(PLAYER, "ab_gold") == 20, "shop heal cannot be bought twice")
trigger("ab_leave")
ok = wait_until(lambda: score("#run", "ab_phase") == 2)
check(ok and score("#run", "ab_stage") == 3 and score("#run", "ab_dmode") == 1 and score("#run", "ab_node") == 0,
      "leaving shop returns to boss-stage draft")
check(valid_distinct(offers(), 1, 28), f"post-shop draft offers 3 distinct cards (got {offers()})")

# insufficient gold: nothing is sold
fresh(stage=2, phase=5, gold=5, health=12)
hp_before = health_of(PLAYER) or 0.0
for name, flag in (("ab_shop1", "ab_bought1"), ("ab_shop2", "ab_bought2"), ("ab_shop3", "ab_bought3")):
    trigger(name)
    time.sleep(0.3)
    check(score(PLAYER, "ab_gold") == 5 and score("#run", flag) == 0, f"{name} with 5 gold is refused")
# natural saturation regeneration can tick HP up while we wait; what matters is
# that no purchase deducted HP, gold, relics or cards.
check(owned_relics() == 0 and total_lv() == 0 and (health_of(PLAYER) or 0.0) >= hp_before - 0.6,
      "refused shop purchases left relics/cards/hp untouched")

# full relic collection: relic box is sold out without charge
fresh(stage=2, phase=5, gold=50, relics=tuple(range(1, 9)))
trigger("ab_shop1")
time.sleep(0.3)
check(score(PLAYER, "ab_gold") == 50 and score("#run", "ab_bought1") == 0,
      "relic box is refused when all 8 relics are owned")
check(score("#run", "ab_relic8") == 1 and owned_relics() == 8, "full relic collection is intact")

# all cards maxed: card page is refused without charge
# any level >= max_level is treated as maxed by shop/check_card, so 9 is enough
fresh(stage=2, phase=5, gold=50)
for cid in CARD_IDS:
    r.cmd(f"scoreboard players set #run ab_lv{cid} 9")
trigger("ab_shop2")
time.sleep(0.4)
check(score(PLAYER, "ab_gold") == 50 and score("#run", "ab_bought2") == 0,
      "card page is refused when every card is maxed")

# heal page at full hp: refused without charge
fresh(stage=2, phase=5, gold=50)
trigger("ab_shop3")
time.sleep(0.3)
check(score(PLAYER, "ab_gold") == 50 and score("#run", "ab_bought3") == 0,
      "heal page is refused at full health")

# shop triggers are ignored outside phase 5
fresh(stage=1, phase=1, gold=50)
trigger("ab_shop1")
time.sleep(0.3)
check(score(PLAYER, "ab_gold") == 50 and score("#run", "ab_bought1") == 0,
      "shop trigger is ignored outside the shop phase")

# --------------------------------------------------------------------------- 7. relics

# grant_random gives unique relics until all 8 are owned
fresh()
for i in range(1, 9):
    use("relic/grant_random")
    check(score("#ok", "ab_tmp") == 1 and owned_relics() == i,
          f"relic/grant_random grants unique relic #{i} (owned={owned_relics()})")
use("relic/grant_random")
check(score("#ok", "ab_tmp") == 0 and owned_relics() == 8,
      "relic/grant_random reports ok=0 when the collection is full")

# 1 blood_stone: +4 hp on every clear
fresh(stage=1, phase=0, health=12, relics=(1,))
use("run/cleared_main")
check(near(health_of(PLAYER), 16.0, 0.6), f"blood_stone heals 4 on clear (12 -> {health_of(PLAYER)})")
check(score(PLAYER, "ab_gold") == 8, f"blood_stone does not change clear gold (got {score(PLAYER, 'ab_gold')})")

# 2 gold_magnet: +3 gold on every clear
fresh(stage=1, phase=0, relics=(2,))
use("run/cleared_main")
check(score(PLAYER, "ab_gold") == 11, f"gold_magnet adds 3 gold on clear (got {score(PLAYER, 'ab_gold')})")
check(score("#run", "ab_gold_total") == 11, f"gold total includes relic gold (got {score('#run', 'ab_gold_total')})")

# 3 echo_bell: skill cooldown -10 ticks (min_cooldown still floors at 60)
fresh(phase=0)
use("skill/use/1")
cd0 = score("#cd", "ab_tmp")
fresh(phase=0, relics=(3,))
use("skill/use/1")
cd1 = score("#cd", "ab_tmp")
check(cd0 == 100 and cd1 == 90, f"echo_bell cuts cooldown by 10 (base={cd0}, with relic={cd1})")
fresh(phase=0, cards={12: 1}, relics=(3,))
use("skill/use/1")
cd2 = score("#cd", "ab_tmp")
check(cd2 == 70, f"echo_bell stacks with card 12 (-20): 100-20-10=70 (got {cd2})")

# 4 war_banner: strength I
fresh(phase=0, relics=(4,))
use("run/effects")
p_eff = effects(PLAYER)
check(5 in p_eff and p_eff[5][0] == 0, f"war_banner grants strength I (got {p_eff.get(5)})")

# 5 giant_heart: max hp +4
fresh(phase=0, relics=(5,))
use("run/effects")
check(score("#run", "ab_maxhp") == 24, f"giant_heart raises max HP to 24 (got {score('#run', 'ab_maxhp')})")
check(abs(max_health() - 24.0) < 0.01, f"giant_heart attribute max health is 24.0 (got {max_health()})")

# 6 merchant_seal: +6 gold at act intro
fresh(phase=0, relics=(6,))
use("run/act_intro")
check(score(PLAYER, "ab_gold") == 6, f"merchant_seal grants 6 gold at act intro (got {score(PLAYER, 'ab_gold')})")

# 7 lucky_coin: reroll costs 3 instead of 5
fresh(stage=1, phase=2, dmode=1, gold=10, relics=(7,), offers_=(1, 2, 3))
trigger("ab_reroll")
ok = wait_until(lambda: score(PLAYER, "ab_gold") == 7)
check(ok, f"lucky_coin reroll costs 3 (gold={score(PLAYER, 'ab_gold')})")
check(valid_distinct(offers(), 1, 28), f"discounted reroll still produces 3 distinct cards (got {offers()})")

# 8 hunter_totem: every 8 kills heals 4
fresh(phase=1, health=12, relics=(8,), kills=7)
use("relic/kill_heal_8")
check(near(health_of(PLAYER), 12.0, 0.6), f"hunter_totem does not heal at 7 kills (hp={health_of(PLAYER)})")
r.cmd("scoreboard players set #run ab_kills 8")
use("relic/kill_heal_8")
check(near(health_of(PLAYER), 16.0, 0.6), f"hunter_totem heals 4 at 8 kills (hp={health_of(PLAYER)})")

# --------------------------------------------------------------------------- 8. V2 regression on clear rewards

# base 8 + greed 4 + hunt synergy 3 + finesse 4 - blood pact 4 - glass 3 = 12 (+4 scavenger)
fresh(stage=1, phase=0, cards={7: 2, 14: 1, 15: 2, 17: 2, 24: 1, 25: 3})
use("run/effects")
check(score("#run", "ab_syn4") == 1, "hunt_instinct synergy still activates")
use("run/cleared_main")
gold = score(PLAYER, "ab_gold")
check(gold in (12, 16), f"V2 clear gold formula intact: 12 or 16 with scavenger (got {gold})")
check(score("#run", "ab_stage") == 1, "clear called outside phase 1 pays rewards but does not advance stage")

# stage-1 clear (phase 1) still goes straight to the normal stage-2 draft
fresh(stage=1, phase=1)
use("run/cleared")
check(score("#run", "ab_phase") in (2, 3), f"stage-1 clear still enters draft (phase={score('#run', 'ab_phase')})")
check(score("#run", "ab_stage") == 2 and score("#run", "ab_dmode") == 1,
      "stage-1 clear advances to stage-2 draft (not a fork)")

cleanup()
print(f"RESULT: PASS ({CHECKS} checks)", flush=True)
r.close()
