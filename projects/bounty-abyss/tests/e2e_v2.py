"""RCON end-to-end test for the Bounty Abyss V2 "builds" release.

Requires a running 1.20.1 Carpet server with the current pack loaded.
Sets up controlled scenarios with the fake player and verifies:

* spawn variants and elite affixes
* passive card effects, tag synergies, wave-start buffs, absorption duration
* capped shockwave damage/radius/cooldown, echo, slayer, overload, venom
* clear rewards: greed/finesse/scavenger/blood pact/glass cannon/quiver/hunt synergy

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
    raise SystemExit("set RCON_PASSWORD before running e2e_v2.py")

CHECKS = 0


class Rcon:
    """Small RCON client that also drains trailing response packets."""

    def __init__(self) -> None:
        self.sock = socket.create_connection((HOST, PORT), timeout=10)
        self.sock.settimeout(10)
        self.next_id = 1
        self._send(3, PASSWORD)
        self._recv_packet(5.0)
        self._before = None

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
    """Return {effect id: (amplifier, duration_ticks)} from ActiveEffects NBT."""
    out = r.cmd(f"data get entity {target} ActiveEffects")
    found = re.findall(r"Duration: (-?\d+), Id: (\d+), Amplifier: (\d+)b", out)
    return {int(eid): (int(amp), int(dur)) for dur, eid, amp in found}


def arrow_total() -> int:
    inv = r.cmd(f"data get entity {PLAYER} Inventory")
    return sum(int(n) for n in re.findall(r'id: "minecraft:arrow", Count: (\d+)b', inv))


def count_enemies() -> int:
    r.cmd("scoreboard players set #n ab_tmp 0")
    r.cmd("execute in minecraft:overworld as @e[tag=ab_enemy] run scoreboard players add #n ab_tmp 1")
    return score("#n", "ab_tmp") or 0


def health_of(selector: str) -> float | None:
    out = r.cmd(f"data get entity {selector} Health")
    m = re.search(r"following entity data: ([\d.]+)", out)
    return float(m.group(1)) if m else None


def health_at(x: float, z: float) -> float | None:
    out = r.cmd(
        f"execute in minecraft:overworld positioned {x} 252 {z} as @e[tag=ab_enemy,distance=..1,limit=1] "
        "run data get entity @s Health"
    )
    m = re.search(r"following entity data: ([\d.]+)", out)
    return float(m.group(1)) if m else None


def cleanup() -> None:
    r.cmd(f"player {PLAYER} spawn")
    r.cmd(f"gamemode survival {PLAYER}")
    r.cmd("function abyss:admin/reset")
    r.cmd(f"tag {PLAYER} remove ab_owner")
    r.cmd(f"clear {PLAYER}")
    r.cmd(f"effect clear {PLAYER}")
    r.cmd(f"function abyss:run/reset_scores")
    r.cmd(f"scoreboard players set {PLAYER} ab_gold 0")
    r.cmd(f"tp {PLAYER} 2000.5 252.0 2000.5 0 0")
    r.cmd(f"function abyss:player/init")


def fresh(act: int = 1, stage: int = 1, phase: int = 0, cards: dict[int, int] | None = None,
          gold: int = 0, health: int = 20) -> None:
    cleanup()
    r.cmd(f"scoreboard players set {PLAYER} ab_class 1")
    r.cmd(f"scoreboard players set {PLAYER} ab_gold {gold}")
    r.cmd(f"scoreboard players set {PLAYER} ab_use 0")
    r.cmd("scoreboard players set #run ab_phase " + str(phase))
    r.cmd("scoreboard players set #run ab_act " + str(act))
    r.cmd("scoreboard players set #run ab_stage " + str(stage))
    r.cmd("scoreboard players set #run ab_class 1")
    for cid, level in (cards or {}).items():
        r.cmd(f"scoreboard players set #run ab_lv{cid} {level}")
    r.cmd(f"effect give {PLAYER} minecraft:instant_health 1 20 true")
    if health < 20:
        r.cmd(f"damage {PLAYER} {20 - health} minecraft:magic")


def use(path: str) -> None:
    r.cmd(f"execute as {PLAYER} run function abyss:{path}")


def dummy(tag: str, extra_tags: list[str], x: float, z: float) -> None:
    tags = ",".join(f'"{t}"' for t in ["ab_enemy", tag, *extra_tags])
    r.cmd(
        f"execute in minecraft:overworld run summon minecraft:villager {x} 252.0 {z} "
        f'{{Tags:[{tags}],NoAI:1b,Silent:1b,PersistenceRequired:1b,Health:500.0f,'
        'Attributes:[{Name:"generic.max_health",Base:500.0d},'
        '{Name:"generic.knockback_resistance",Base:1.0d}],DeathLootTable:"minecraft:empty"}'
    )


# --------------------------------------------------------------------------- tests

# 1. Spawn variants and elite affixes
fresh(act=1, stage=2)
use("spawn/a1s2/v1")
check(count_enemies() == 4, "a1s2 variant 1 spawns 4 enemies")
v1_hp = sorted(v for v in (health_at(2010.0, 2090.0), health_at(2016.0, 2090.0),
                           health_at(2010.0, 2096.0), health_at(2016.0, 2096.0)) if v is not None)
check(len(v1_hp) == 4 and all(abs(a - b) < 0.01 for a, b in zip(v1_hp, [14.0, 14.0, 24.0, 40.0])),
      f"variant 1 health pool is 14/14/24/40 (got {v1_hp})")
armor = float(re.search(r"is ([\d.]+)", r.cmd("attribute @e[tag=ab_elite,limit=1] minecraft:generic.armor get")).group(1))
check(abs(armor - 8.0) < 0.01, f"variant 1 elite has armored+berserk (armor={armor})")

fresh(act=1, stage=2)
use("spawn/a1s2/v2")
check(count_enemies() == 4, "a1s2 variant 2 spawns 4 enemies")
v2_hp = sorted(v for v in (health_at(2010.0, 2090.0), health_at(2016.0, 2090.0),
                           health_at(2010.0, 2096.0), health_at(2016.0, 2096.0)) if v is not None)
check(len(v2_hp) == 4 and all(abs(a - b) < 0.01 for a, b in zip(v2_hp, [16.0, 20.0, 20.0, 36.0])),
      f"variant 2 health pool is 16/20/20/36 (got {v2_hp})")
elite_eff = effects("@e[tag=ab_elite,limit=1]")
check(1 in elite_eff and 10 in elite_eff, f"variant 2 elite has swift+regenerating ({sorted(elite_eff)})")

fresh(act=1, stage=2)
use("spawn/a1s2")
variant = score("#variant", "ab_tmp")
check(variant in (1, 2) and count_enemies() == 4, f"random a1s2 wrapper picks a variant (variant={variant})")

# 2. Passives, synergy, wave-start buffs, card 9 duration
cards = {1: 3, 2: 1, 3: 2, 4: 3, 8: 2, 13: 1, 17: 2, 18: 1, 19: 1, 20: 1}
fresh(cards=cards)
use("run/effects")
check(score("#run", "ab_tag_fury") == 11, f"fury tag total is 11 (got {score('#run', 'ab_tag_fury')})")
check(score("#run", "ab_syn1") == 1, "fury_tide synergy activates at 8 fury")
check(score("#run", "ab_maxhp") == 28, f"max HP is 28 (got {score('#run', 'ab_maxhp')})")
attr_out = r.cmd(f"attribute {PLAYER} minecraft:generic.max_health get")
maxhp = float(re.search(r"is ([\d.]+)", attr_out).group(1))
check(abs(maxhp - 28.0) < 0.01, f"attribute max health is 28.0 (got {maxhp})")
p_eff = effects(PLAYER)
check(5 in p_eff and p_eff[5][0] == 5, f"strength amp 6 -> level 5 (got {p_eff.get(5)})")
check(21 in p_eff and p_eff[21][0] == 1, f"health_boost amp 1 from +8 max HP (got {p_eff.get(21)})")
check(11 in p_eff and p_eff[11][0] == 1, f"resistance II from iron skin 2 (got {p_eff.get(11)})")
check(1 in p_eff and p_eff[1][0] == 2, f"speed III from swift 3 (got {p_eff.get(1)})")

r.cmd("scoreboard players set #run ab_lv9 2")
r.cmd("scoreboard players set #run ab_lv26 2")
r.cmd("scoreboard players set #run ab_lv20 2")
r.cmd(f"clear {PLAYER}")
use("run/wave_start")
p_eff = effects(PLAYER)
check(22 in p_eff and p_eff[22][0] == 1, f"wave_guard 2 grants absorption II (got {p_eff.get(22)})")
abs_dur = p_eff.get(22, (0, 0))[1]
check(2200 <= abs_dur <= 2400, f"absorption lasts 120 s / 2400 ticks, not 2400 s (duration={abs_dur})")
check(arrow_total() == 8, f"arrow_cache 2 grants 8 arrows at wave start (got {arrow_total()})")

fresh(cards={20: 2})
use("run/effects")
use("run/wave_start")
p_eff = effects(PLAYER)
check(5 in p_eff and p_eff[5][0] == 1, f"war_drum 2 grants timed strength II (got {p_eff.get(5)})")
check(5 in p_eff and 150 <= p_eff[5][1] <= 200, f"war_drum 2 lasts 10 s / 200 ticks (got {p_eff.get(5)})")
check(22 not in p_eff, "no absorption without wave_guard")

# 3. Shockwave caps, echo, slayer, overload, venom
shock_cards = {5: 2, 12: 1, 16: 1, 21: 1, 22: 1, 23: 2, 24: 1, 27: 1}
fresh(cards=shock_cards)
use("run/effects")
check(score("#run", "ab_syn2") == 1, "resonance_field synergy activates")
r.cmd(f"tag {PLAYER} add ab_owner")
dummy("ab_t_e", ["ab_elite"], 2002.5, 2000.5)
dummy("ab_t_b", ["ab_boss"], 1997.5, 2000.5)
dummy("ab_t_n", [], 2000.5, 2003.5)
check(count_enemies() == 3, "three test dummies spawned")
use("skill/use/1")
check(score("#hits", "ab_tmp") == 3, f"shockwave hit 3 enemies (got {score('#hits', 'ab_tmp')})")
check(score("#dmg", "ab_tmp") == 10, f"shockwave damage is capped at 10 (got {score('#dmg', 'ab_tmp')})")
check(score("#rad", "ab_tmp") == 6, f"shockwave radius is capped at 6 (got {score('#rad', 'ab_tmp')})")
cd_temp = score("#cd", "ab_tmp")
cd_run = score("#run", "ab_cooldown")
check(cd_temp == 60 and cd_run is not None and 50 <= cd_run <= 60,
      f"shockwave cooldown is floored at 60 ticks (temp={cd_temp}, run={cd_run})")
he = health_of("@e[tag=ab_t_e,limit=1]")
hb = health_of("@e[tag=ab_t_b,limit=1]")
hn = health_of("@e[tag=ab_t_n,limit=1]")
check(near(he, 486.0, 1.5), f"elite takes 10 + 2 echo + 2 slayer = 14 (hp={he})")
check(near(hb, 486.0, 1.5), f"boss takes 10 + 2 echo + 2 slayer = 14 (hp={hb})")
check(near(hn, 488.0, 1.5), f"normal enemy takes 10 + 2 echo = 12 (hp={hn})")
p_eff = effects(PLAYER)
check(22 in p_eff and p_eff[22][0] == 0 and 1 <= p_eff[22][1] <= 100,
      f"echo_core grants 5 s absorption on 3+ hits (got {p_eff.get(22)})")
for tag, label in (("ab_t_e", "elite"), ("ab_t_b", "boss"), ("ab_t_n", "normal")):
    deff = effects(f"@e[tag={tag},limit=1]")
    check(19 in deff and deff[19][0] == 1 and 1 <= deff[19][1] <= 100,
          f"venom_wave 2 puts poison II on {label} (got {deff.get(19)})")

# Single target: echo must not trigger, overload costs 1 HP
fresh(cards={5: 2, 12: 1, 16: 1, 21: 1, 22: 1, 23: 1, 24: 1, 27: 1})
use("run/effects")
r.cmd(f"tag {PLAYER} add ab_owner")
dummy("ab_t_n", [], 2002.5, 2000.5)
check(count_enemies() == 1, "single test dummy spawned")
hp_before = health_of(PLAYER)
use("skill/use/1")
check(score("#hits", "ab_tmp") == 1, f"single-target shockwave hits 1 enemy (got {score('#hits', 'ab_tmp')})")
check(score("#dmg", "ab_tmp") == 10 and score("#rad", "ab_tmp") == 6,
      f"caps still hold vs one enemy (dmg={score('#dmg', 'ab_tmp')}, rad={score('#rad', 'ab_tmp')})")
p_eff = effects(PLAYER)
check(22 not in p_eff, "echo_core does not trigger below 3 hits")
hp_after = health_of(PLAYER)
check(hp_before is not None and hp_after is not None and near(hp_after, hp_before - 1.0, 0.4),
      f"overload_core costs 1 HP ({hp_before} -> {hp_after})")
hn = health_of("@e[tag=ab_t_n,limit=1]")
check(near(hn, 490.0, 1.5), f"single normal enemy takes 10 damage (hp={hn})")
deff = effects("@e[tag=ab_t_n,limit=1]")
check(19 in deff and deff[19][0] == 0, f"venom_wave 1 puts poison I (got {deff.get(19)})")

# 4. Clear rewards: base 8 + greed 4 + hunt synergy 3 + finesse 4 - blood pact 4 - glass 3
gold_cards = {7: 2, 14: 1, 15: 2, 17: 2, 24: 1, 25: 3}
fresh(cards=gold_cards)
use("run/effects")
check(score("#run", "ab_syn4") == 1, "hunt_instinct synergy activates")
r.cmd("scoreboard players set #run ab_phase 1")
use("run/cleared")
gold = score(PLAYER, "ab_gold")
arrows = arrow_total()
check(gold in (12, 16), f"clear gold is 12 or 16 depending on scavenger roll (got {gold})")
scav = 1 if gold == 16 else 0
expected_arrows = 12 + 4 * scav
check(arrows == expected_arrows, f"clear arrows = 12 + 4*scav ({arrows}, expected {expected_arrows})")
check(score("#run", "ab_gold_total") == gold, f"gold total tracks clear gold ({score('#run', 'ab_gold_total')})")
check(score("#run", "ab_phase") == 2 and score("#run", "ab_stage") == 2 and score("#run", "ab_dmode") == 1,
      f"clear advances to stage 2 draft (phase={score('#run', 'ab_phase')}, stage={score('#run', 'ab_stage')}, dmode={score('#run', 'ab_dmode')})")
check(score("#run", "ab_run_marks") == 1, f"act 1 stage 1 clear grants 1 mark (got {score('#run', 'ab_run_marks')})")

# Finesse must not pay out below 90% HP
fresh(cards={14: 2}, health=12)
use("run/effects")
r.cmd("scoreboard players set #run ab_phase 1")
use("run/cleared")
gold_low = score(PLAYER, "ab_gold")
check(gold_low == 8, f"at 60% HP, finesse 2 does not pay out (got gold={gold_low})")

cleanup()
print(f"RESULT: PASS ({CHECKS} checks)", flush=True)
r.close()
