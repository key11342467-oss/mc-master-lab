#!/usr/bin/env python3
"""Map / fork generation simulator for Bounty Abyss V3 (offline, no server).

Mirrors the generated datapack algorithm:
  * route/roll_slot{s}: weighted draw among route nodes, up to routes.attempts tries;
    a node already present in any offer slot is discarded and the draw is retried.
  * route/fallback/{s}: if every try missed, the lowest-id node not used by any
    slot is taken instead (always possible with >= 3 nodes).
  * relic/grant_random: random start index, then walk circularly to the first
    unowned relic.
  * event/roll: uniform pick among events; every event offers at least one
    deterministic (no-chance) option, so an event is never a dead end.

Run:  python projects/bounty-abyss/tools/map_sim.py [--runs 10000] [--seed 20261228]
Exit code 0 means: no dead ends, every node/event/relic reachable, deterministic seeds.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent


def load_game(path: Path | None = None) -> dict:
    return json.loads((path or PROJECT / "game.json").read_text(encoding="utf-8"))


def roll_fork(nodes: list[dict], attempts: int, rng: random.Random) -> list[int]:
    """One fork of 3 distinct node ids. Mirrors route/roll_slot + route/fallback."""
    chosen: list[int] = []
    weights = [float(n["weight"]) for n in nodes]
    ids = [int(n["id"]) for n in nodes]
    for _slot in range(3):
        node = 0
        for _ in range(attempts):
            pick = rng.choices(ids, weights=weights, k=1)[0]
            if pick not in chosen:
                node = pick
                break
        if node == 0:
            for nid in ids:
                if nid not in chosen:
                    node = nid
                    break
        if node == 0:
            raise AssertionError("dead end: no route node left for a slot")
        chosen.append(node)
    return chosen


def grant_relic(owned: set[int], relic_ids: list[int], rng: random.Random) -> int:
    """Mirror relic/grant_random: random start, then circular first unowned."""
    n = len(relic_ids)
    start = rng.randrange(n)
    for k in range(n):
        candidate = relic_ids[(start + k) % n]
        if candidate not in owned:
            return candidate
    raise AssertionError("dead end: grant_relic called with every relic owned")


def roll_event(events: list[dict], rng: random.Random) -> dict:
    """Regular pool = events without chain_only (C3 §3: chain tails never enter the random pool)."""
    pool = [e for e in events if not e.get("chain_only")]
    return pool[rng.randrange(len(pool))]


def verify_config(game: dict) -> None:
    nodes = sorted(game["routes"]["nodes"], key=lambda n: n["id"])
    assert [n["id"] for n in nodes] == [1, 2, 3, 4, 5], "route nodes must be 1..5"
    assert game["routes"]["slots"] == 3, "fork shows 3 choices"
    assert int(game["routes"]["attempts"]) >= 1
    events = sorted(game["events"], key=lambda e: e["id"])
    assert [e["id"] for e in events] == list(range(1, 21)), "events must be 1..20"
    for e in events:
        assert 2 <= len(e["options"]) <= 3, f"event {e['key']} options"
        assert any("chance" not in o for o in e["options"]), f"event {e['key']} has no safe option"
        for o in e["options"]:
            assert "label" in o and "desc" in o and "result" in o, f"event {e['key']} option fields"
            if "chance" in o:
                assert 0 < float(o["chance"]) < 1, f"event {e['key']} chance range"
                assert "success" in o and "fail" in o and "result_fail" in o
            if "next" in o:
                assert o["next"] in {x["id"] for x in events}, f"event {e['key']} next target exists"
                assert "chance" not in o, f"event {e['key']} chance option cannot chain"
    chain_ids = {e["id"] for e in events if e.get("chain_only")}
    assert chain_ids == {o["next"] for e in events for o in e["options"] if "next" in o}, \
        "chain_only events must be exactly the next targets"
    relics = game["relics"]
    assert [r["id"] for r in relics] == list(range(1, 21)), "relics must be 1..20"


def simulate(game: dict, runs: int, seed: int) -> dict:
    verify_config(game)
    nodes = sorted(game["routes"]["nodes"], key=lambda n: n["id"])
    attempts = int(game["routes"]["attempts"])
    events = sorted(game["events"], key=lambda e: e["id"])
    regular_events = [e for e in events if not e.get("chain_only")]
    relic_ids = [r["id"] for r in game["relics"]]
    rng = random.Random(seed)

    node_counts = {n["id"]: 0 for n in nodes}
    event_counts = {e["id"]: 0 for e in regular_events}
    relic_counts = {rid: 0 for rid in relic_ids}
    reward_paths = 0
    forks: dict[tuple[int, int, int], int] = {}

    for _ in range(runs):
        # one run = 3 acts, each act rolls one fork (stage 2 clear)
        for _act in range(3):
            fork = roll_fork(nodes, attempts, rng)
            assert len(set(fork)) == 3, f"duplicate fork {fork}"
            assert all(nid in node_counts for nid in fork), f"illegal node {fork}"
            forks[tuple(fork)] = forks.get(tuple(fork), 0) + 1
            for nid in fork:
                node_counts[nid] += 1
            picked = rng.choice(fork)
            node = next(n for n in nodes if n["id"] == picked)
            key = node["key"]
            if key in ("fight", "elite"):
                reward_paths += 1
                if node.get("reward", {}).get("relic"):
                    # elite can drop a relic; also event/shop can, here just count reachability
                    owned: set[int] = set()
                    got = grant_relic(owned, relic_ids, rng)
                    relic_counts[got] += 1
            elif key == "event":
                e = roll_event(events, rng)
                event_counts[e["id"]] += 1
                opt = rng.choice(e["options"])
                assert "label" in opt
            elif key == "shop":
                # relic blind box: grant from whatever is owned (possibly none)
                owned = set(rng.sample(relic_ids, rng.randrange(len(relic_ids))))
                if len(owned) < len(relic_ids):
                    got = grant_relic(owned, relic_ids, rng)
                    relic_counts[got] += 1

    # relic walk must be able to collect all 20 in sequence without dead ends
    owned: set[int] = set()
    order: list[int] = []
    for _ in range(len(relic_ids)):
        got = grant_relic(owned, relic_ids, rng)
        owned.add(got)
        order.append(got)
    assert sorted(order) == relic_ids, f"relic grant cannot collect all: {order}"

    # determinism: same seed must replay identically
    rng_a, rng_b = random.Random(seed + 1), random.Random(seed + 1)
    seq_a = [roll_fork(nodes, attempts, rng_a) for _ in range(20)]
    seq_b = [roll_fork(nodes, attempts, rng_b) for _ in range(20)]
    assert seq_a == seq_b, "fork roll is not deterministic for a fixed seed"

    missing_nodes = [nid for nid, c in node_counts.items() if c == 0]
    missing_events = [eid for eid, c in event_counts.items() if c == 0]
    missing_relics = [rid for rid, c in relic_counts.items() if c == 0]
    assert not missing_nodes, f"unreachable route nodes: {missing_nodes}"
    assert not missing_events, f"unreachable events: {missing_events}"
    assert not missing_relics, f"unreachable relics: {missing_relics}"

    return {
        "runs": runs,
        "forks": runs * 3,
        "distinct_fork_orders": len(forks),
        "node_counts": node_counts,
        "event_counts": event_counts,
        "relic_counts": relic_counts,
        "node_share": {nid: round(c / (runs * 9), 4) for nid, c in node_counts.items()},
        "reward_paths": reward_paths,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Bounty Abyss V3 map/fork simulator")
    ap.add_argument("--runs", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=20261228)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    game = load_game()
    stats = simulate(game, args.runs, args.seed)
    if args.json:
        print(json.dumps(stats, ensure_ascii=False, indent=2))
    else:
        print(f"simulated {stats['runs']} runs / {stats['forks']} forks, {stats['distinct_fork_orders']} distinct orderings")
        print("node share:", stats["node_share"])
        print("node counts:", stats["node_counts"])
        print("event counts:", stats["event_counts"])
        print("relic counts:", stats["relic_counts"])
        print("MAP SIM RESULT: PASS (no dead ends, all nodes/events/relics reachable, deterministic)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
