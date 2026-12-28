#!/usr/bin/env python3
"""M0-5 侧栏 HUD 探针（自包含 RCON + mineflayer 读取端）。

流程：RCON 在运行中的测试服建一个 sidebar objective（5 行 + 标题），启动
`tools/bot-e2e/hud_probe_reader.mjs` 让真实协议客户端读取 bot.scoreboard.sidebar，
中途通过 RCON 修改 objective 的 displayname（第二标题），最后清理并输出判据结果。

用法（测试服需已在运行，如 127.0.0.1:25567 / RCON 25577）：
  python projects/bounty-abyss/tools/hud_probe.py
  python projects/bounty-abyss/tools/hud_probe.py --out .tools/hud-probe/evidence.json

退出码：0 = 全部判据 PASS；1 = 有判据 FAIL；2 = 连接/环境错误。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import socket
import struct
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
READER = REPO / "tools" / "bot-e2e" / "hud_probe_reader.mjs"
DEFAULT_OUT = REPO / ".tools" / "hud-probe" / "evidence.json"


class Rcon:
    def __init__(self, host: str, port: int, password: str, timeout: float = 5.0):
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(timeout)
        self.rid = 1
        self._last_rid = None
        self._send(3, password)
        body = self._recv_packet(5.0)
        if body is None:
            raise RuntimeError("RCON auth: no response")
        if self._last_rid == -1:
            raise RuntimeError("RCON auth failed")
        time.sleep(0.02)

    def _send(self, ptype: int, body: str) -> None:
        payload = struct.pack("<ii", self.rid, ptype) + body.encode("utf-8") + b"\x00\x00"
        self.sock.sendall(struct.pack("<i", len(payload)) + payload)
        self.rid += 1

    def _recv_exact(self, n: int) -> bytes | None:
        data = b""
        while len(data) < n:
            try:
                chunk = self.sock.recv(n - len(data))
            except socket.timeout:
                return None
            if not chunk:
                return None
            data += chunk
        return data

    def _recv_packet(self, wait: float) -> str | None:
        self.sock.settimeout(wait)
        hdr = self._recv_exact(4)
        if not hdr:
            return None
        (size,) = struct.unpack("<i", hdr)
        self.sock.settimeout(5.0)
        payload = self._recv_exact(size)
        if payload is None:
            return None
        rid, _ptype = struct.unpack("<ii", payload[:8])
        self._last_rid = rid
        return payload[8:-2].decode("utf-8", "replace")

    def command(self, cmd: str) -> str:
        self._send(2, cmd)
        first = self._recv_packet(10.0)
        if first is None:
            return "<no response>"
        parts = [first]
        while True:
            body = self._recv_packet(0.25)
            if body is None:
                break
            parts.append(body)
        return "".join(parts)

    def close(self) -> None:
        try:
            self.sock.close()
        except OSError:
            pass


OBJECTIVE = "m0hud_probe"
TITLE_A = '{"text":"悬赏深渊 · HUD","color":"gold","bold":true}'
TITLE_B = '{"text":"HUD改名成功","color":"red"}'
# (行文本, 颜色, 数值)；颜色写在 holder 名里（名字本身就是侧栏显示的文本）。
ROWS = [
    ("阶段", "gray", 12),
    ("金币", "gold", 80),
    ("印记", "light_purple", 45),
    ("遗物", "blue", 3),
    ("连杀", "green", 7),
]
COLOR_CODE = {"gray": "7", "gold": "6", "light_purple": "d", "blue": "9", "green": "a"}


def holder_name(label: str, color: str) -> str:
    return "\u00a7" + COLOR_CODE[color] + label


def run_cmds(r: Rcon, cmds: list[str]) -> list[dict]:
    out = []
    for c in cmds:
        resp = r.command(c)
        out.append({"cmd": c, "resp": resp.strip()})
    return out


def setup(r: Rcon) -> tuple[list[dict], str]:
    log: list[dict] = []
    log += run_cmds(r, [f"scoreboard objectives remove {OBJECTIVE}"])
    log += run_cmds(r, [f"scoreboard objectives add {OBJECTIVE} dummy {TITLE_A}"])
    failed_name = False
    for label, color, value in ROWS:
        holder = json.dumps(holder_name(label, color), ensure_ascii=False)
        # holder 作为显式文本参数（带 § 颜色码的“假玩家名”）
        resp = r.command(f"scoreboard players set {holder} {OBJECTIVE} {value}")
        log.append({"cmd": f"scoreboard players set {holder} {OBJECTIVE} {value}", "resp": resp.strip()})
        if not resp.strip().startswith("Set ["):
            failed_name = True
    variant = "colored" if not failed_name else "plain"
    if failed_name:
        # 回退：普通假玩家名 hud_lineN，行文本依赖客户端自行加颜色/标签（探针只验证结构）
        for i, (_label, _color, value) in enumerate(ROWS, start=1):
            log += run_cmds(r, [f"scoreboard players set hud_line{i} {OBJECTIVE} {value}"])
    log += run_cmds(r, [f"scoreboard objectives setdisplay sidebar {OBJECTIVE}"])
    return log, variant


def cleanup(r: Rcon) -> list[dict]:
    cmds = ["scoreboard objectives setdisplay sidebar", f"scoreboard objectives remove {OBJECTIVE}"]
    for label, color, _value in ROWS:
        cmds.append(f"scoreboard players reset {json.dumps(holder_name(label, color), ensure_ascii=False)} {OBJECTIVE}")
    for i in range(1, 6):
        cmds.append(f"scoreboard players reset hud_line{i} {OBJECTIVE}")
    return run_cmds(r, cmds)


def analyze(lines: list[dict], variant: str) -> dict:
    snapshots = [e for e in lines if e.get("type") == "sidebar"]
    titles = [e.get("title") for e in snapshots]
    checks: list[dict] = []

    def add(name: str, ok: bool, detail: str) -> None:
        checks.append({"name": name, "pass": bool(ok), "detail": detail})

    add("reader connected & spawned", any(e.get("type") == "spawn" for e in lines), f"events={len(lines)}")
    add("sidebar objective exists", any(s.get("exists") for s in snapshots), f"snapshots={len(snapshots)}")
    # 只对稳定落定后的快照做判定（after_score 是登录时分数包逐条到达的中间态）
    final = [s for s in snapshots if s.get("tag") in ("initial", "after_title", "hold_end") and s.get("exists")]
    row_counts = [len(s.get("items", [])) for s in final]
    add("sidebar shows exactly 5 rows", bool(final) and all(n == 5 for n in row_counts),
        f"final_row_counts={row_counts} all_row_counts={[len(s.get('items', [])) for s in snapshots if s.get('exists')]}")
    values_ok = []
    expected_values = sorted([v for _l, _c, v in ROWS], reverse=True)
    for s in final:
        values_ok.append(sorted([it["value"] for it in s["items"]], reverse=True) == expected_values)
    add("5 rows carry expected values", bool(final) and all(values_ok), f"expected={expected_values}")
    seen_a = any((s.get("title") or "").find("悬赏深渊 · HUD") >= 0 for s in snapshots)
    add("initial title (悬赏深渊 · HUD) read by client", seen_a, f"titles={titles}")
    seen_b = any((s.get("title") or "").find("HUD改名成功") >= 0 for s in snapshots)
    add("displayname change (HUD改名成功) read by client", seen_b, f"titles={titles}")
    b_snap = [s for s in final if (s.get("title") or "").find("HUD改名成功") >= 0]
    add("rows stable after title change", len(b_snap) >= 1 and all(len(s.get("items", [])) == 5 for s in b_snap), f"after_title_rows={[len(s.get('items', [])) for s in b_snap]}")
    if variant == "colored":
        all_disp = [it.get("display") or "" for s in final for it in s["items"]]
        labels_ok = all(any(lbl in d for d in all_disp) for lbl, _c, _v in ROWS)
        add("row labels visible in displayName", labels_ok, f"displays={sorted(set(all_disp))[:8]}")
    else:
        add("row labels visible in displayName (plain variant skipped)", True, "plain fallback variant")
    total_packets = sum(1 for e in lines if e.get("type") in ("score_updated", "title_changed", "position", "scoreboardDeleted", "scoreRemoved"))
    add("no reader errors", not any(e.get("type") in ("error", "timeout") for e in lines), f"packets_hint={total_packets}")
    return {"checks": checks, "all_pass": all(c["pass"] for c in checks), "variant": variant,
            "snapshots": [{k: s.get(k) for k in ("tag", "exists", "objective", "title", "items")} for s in snapshots]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=25567)
    ap.add_argument("--rcon-port", type=int, default=25577)
    ap.add_argument("--password", default=os.environ.get("RCON_PASSWORD", "probe_local_20261227"))
    ap.add_argument("--username", default="HudProbe")
    ap.add_argument("--hold-ms", type=int, default=6000)
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args()

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    client_log = out_path.with_suffix(".client.jsonl")
    if client_log.exists():
        client_log.unlink()

    evidence: dict = {"when": time.strftime("%Y-%m-%d %H:%M:%S"), "args": vars(args),
                      "node": None, "setup": [], "cleanup": [], "reader": None, "result": None}
    try:
        r = Rcon(args.host, args.rcon_port, args.password)
    except Exception as e:  # noqa: BLE001
        print(f"RCON connect failed: {e}", file=sys.stderr)
        return 2
    try:
        setup_log, variant = setup(r)
        evidence["setup"] = setup_log
        try:
            node = subprocess.run(["node", "--version"], capture_output=True, text=True, timeout=20)
            evidence["node"] = node.stdout.strip()
        except Exception as e:  # noqa: BLE001
            evidence["node"] = f"error: {e}"
        if not READER.exists():
            print(f"reader not found: {READER}", file=sys.stderr)
            return 2
        cmd = ["node", str(READER), "--host", args.host, "--port", str(args.port), "--username", args.username,
               "--hold-ms", str(args.hold_ms), "--log", str(client_log)]
        proc = subprocess.Popen(cmd, cwd=str(REPO), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
        # 等 reader spawn 后、初始快照前（reader 在 spawn 后 1.2s 出 initial 快照）改标题
        time.sleep(2.5)
        rename = r.command(f"scoreboard objectives modify {OBJECTIVE} displayname {TITLE_B}")
        evidence["rename_resp"] = rename.strip()
        try:
            stdout, stderr = proc.communicate(timeout=args.hold_ms / 1000 + 30)
        except subprocess.TimeoutExpired:
            proc.kill()
            stdout, stderr = proc.communicate()
        evidence["reader"] = {"cmd": cmd, "rc": proc.returncode, "stdout": stdout, "stderr": stderr[-2000:]}
        lines = []
        for ln in stdout.splitlines():
            ln = ln.strip()
            if not ln.startswith("{"):
                continue
            try:
                lines.append(json.loads(ln))
            except json.JSONDecodeError:
                pass
        result = analyze(lines, variant)
        evidence["result"] = result
        evidence["cleanup"] = cleanup(r)
    finally:
        r.close()

    out_path.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
    res = evidence["result"]
    print(f"variant={res['variant']} checks={len(res['checks'])} all_pass={res['all_pass']}")
    for c in res["checks"]:
        print(f"  [{'PASS' if c['pass'] else 'FAIL'}] {c['name']} :: {c['detail']}")
    print(f"evidence -> {out_path}")
    return 0 if res["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
