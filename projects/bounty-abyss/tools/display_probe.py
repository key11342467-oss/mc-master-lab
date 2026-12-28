#!/usr/bin/env python3
"""M0-4 展示实体探针（1.20.1：item_display / text_display / interaction）。

流程（全部经 RCON，可复现）：
  1) 可选 --start：预检 25567/25577 空闲 + 空闲内存 >=2GB，后台启动探针服并等待 Done；
  2) 在 300..399 / 300..399 / y=100 洁净区创建临时数据包（点击检测 advancement）、
     forceload 该区域、放 154 格石地板；
  3) /summon 2×item_display + 2×text_display + 2×interaction，data get 抽查 NBT；
  4) Carpet 假人 M0Probe：use / attack 两种 interaction，检查 advancement 计分与
     interaction 实体的 interaction/attack NBT 记录；
  5) 性能：再放 24 个混合展示实体（合计 30），以 «gametime 增量 / 实际耗时» 测 10s TPS，
     并统计该窗口内日志的 Can't keep up / Moving too quickly 告警；
  6) finally 清理：kill（按 tag）、拆地板、杀假人、取消 forceload、删临时数据包、reload；
     可选 --stop：RCON stop 并确认进程退出/端口释放。

用法（在仓库根执行）：
  python projects/bounty-abyss/tools/display_probe.py --start --stop
  python projects/bounty-abyss/tools/display_probe.py              # 仅连接已在运行的探针服
退出码：0 全部判据 PASS；1 有 FAIL；2 环境/连接错误。
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import time
import uuid
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
PROBE_DIR = REPO / ".tools" / "probe-server"
JAVA_EXE = r"C:\Program Files\Java\java17\jdk-17.0.12.7-hotspot\bin\java.exe"
JAVA_ARGS = ["-Xmx1G", "-XX:MaxMetaspaceSize=256M", "-XX:+UseG1GC", "-jar", "fabric-server-launch.jar", "nogui"]
LOG_PATH = PROBE_DIR / "m0-display-probe.log"
DP_NAME = "m0_display_probe"
AREA = (300, 300, 399, 399)  # x1, z1, x2, z2 (forceload), y=100
BOT_REQ = "M0Probe"
PERF_EXTRA = 24

SUMMON_ITEM = [
    (
        'summon item_display 300.5 100 300.5 {Tags:["m0d_item"],item:{id:"minecraft:diamond_sword",'
        'Count:1b,tag:{display:{Name:\'{"text":"试炼之剑","color":"gold","italic":false}\','
        'Lore:[\'{"text":"M0-4 展示实体探针","color":"gray","italic":false}\']}}},'
        'transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],'
        'scale:[1.5f,1.5f,1.5f],right_rotation:[0.0f,0.0f,0.0f,1.0f]},billboard:"vertical",view_range:2.0f}'
    ),
    (
        'summon item_display 302.5 100 300.5 {Tags:["m0d_item"],item:{id:"minecraft:emerald",Count:1b},'
        'transformation:{translation:[0.0f,-0.25f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],'
        'scale:[0.75f,0.75f,0.75f],right_rotation:[0.0f,0.3826834f,0.0f,0.9238795f]},'
        'billboard:"center",view_range:1.5f}'
    ),
]
SUMMON_TEXT = [
    (
        'summon text_display 300.5 101 302.5 {Tags:["m0d_text"],'
        'text:\'{"text":"深渊远征 · 试炼之门","color":"gold","bold":true}\','
        'background:1073741824,alignment:"center",billboard:"center",line_width:200,'
        'view_range:2.0f,shadow:1b,see_through:0b}'
    ),
    (
        'summon text_display 302.5 101 302.5 {Tags:["m0d_text"],'
        'text:\'[{"text":"摸","color":"aqua","bold":true},{"text":" · ","color":"gray"},'
        '{"text":"听","color":"light_purple"},{"text":" · ","color":"gray"},'
        '{"text":"读","color":"yellow"}]\',background:0,alignment:"center",billboard:"center",'
        'line_width:120,view_range:2.0f,shadow:1b,see_through:0b}'
    ),
]
SUMMON_INTERACTION = [
    'summon interaction 300.5 100 305.5 {Tags:["m0d_use"],width:2.0f,height:3.0f,response:1b}',
    'summon interaction 304.5 100 305.5 {Tags:["m0d_attack"],width:0.5f,height:1.0f,response:1b}',
]


# ----------------------------------------------------------------------------- RCON
class Rcon:
    """最小 RCON 客户端：每个命令单包响应，可选非阻塞排空（不引入 0.25s 固定等待）。"""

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

    def command(self, cmd: str, drain: bool = True) -> str:
        self._send(2, cmd)
        first = self._recv_packet(10.0)
        if first is None:
            return "<no response>"
        parts = [first]
        if drain:
            while True:
                self.sock.settimeout(0.05)
                try:
                    extra = self._recv_packet(0.02)
                except (socket.timeout, OSError):
                    extra = None
                if extra is None:
                    break
                parts.append(extra)
        return "".join(parts)

    def close(self) -> None:
        self.sock.close()


# ----------------------------------------------------------------------- preflight / boot
def read_props() -> dict[str, str]:
    props: dict[str, str] = {}
    for line in (PROBE_DIR / "server.properties").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            props[k.strip()] = v.strip()
    return props


def port_open(port: int) -> bool:
    s = socket.socket()
    s.settimeout(0.5)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


def free_memory_mb() -> int | None:
    if os.name != "nt":
        return None

    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    st = MEMORYSTATUSEX()
    st.dwLength = ctypes.sizeof(st)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):
        return None
    return int(st.ullAvailPhys // (1024 * 1024))


def other_test_servers() -> list[str]:
    """Return PIDs of running java test servers (fabric-server-launch.jar) on Windows."""
    if os.name != "nt":
        return []
    ps = (
        "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8; "
        "Get-CimInstance Win32_Process -Filter \"Name='java.exe'\" | "
        "Where-Object { $_.CommandLine -like '*fabric-server-launch.jar*' } | "
        "ForEach-Object { \"$($_.ProcessId)\" }"
    )
    try:
        out = subprocess.run(
            ["powershell.exe", "-NoLogo", "-NoProfile", "-Command", ps],
            capture_output=True, text=True, timeout=20,
        )
        return [ln.strip() for ln in out.stdout.splitlines() if ln.strip().isdigit()]
    except Exception:  # noqa: BLE001
        return []


def start_server(server_port: int, rcon_port: int) -> subprocess.Popen | None:
    if not Path(JAVA_EXE).exists():
        raise RuntimeError(f"Java not found: {JAVA_EXE}")
    if port_open(server_port) or port_open(rcon_port):
        print(f"[start] port {server_port}/{rcon_port} already listening -> attach instead of starting")
        return None
    others = other_test_servers()
    if others:
        raise RuntimeError(
            f"another java test server is already running (PID {', '.join(others)}); "
            "single-test-server rule: wait for it to stop, refusing to start a second one"
        )
    mem = free_memory_mb()
    print(f"[start] free physical memory = {mem} MB")
    if mem is not None and mem < 2048:
        raise RuntimeError(f"free memory {mem} MB < 2048 MB, refuse to start")
    # fresh log per started run: avoids mixing UTF-8 (python-launched java) with
    # UTF-16LE bytes left by earlier PowerShell redirections.
    log_fh = open(LOG_PATH, "wb")
    flags = subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
    proc = subprocess.Popen(
        [JAVA_EXE, *JAVA_ARGS],
        cwd=str(PROBE_DIR),
        stdin=subprocess.DEVNULL,
        stdout=log_fh,
        stderr=subprocess.STDOUT,
        creationflags=flags,
    )
    print(f"[start] launched PID {proc.pid}, log -> {LOG_PATH}")
    return proc


def boot_offsets() -> int:
    return 0


def wait_ready(proc: subprocess.Popen | None, rcon_port: int, boot_off: int, timeout: float = 240.0) -> None:
    t0 = time.time()
    while time.time() - t0 < timeout:
        if proc is not None and proc.poll() is not None:
            tail = ""
            if LOG_PATH.exists():
                tail = "\n".join(LOG_PATH.read_bytes()[-3000:].decode("utf-8", "replace").splitlines()[-12:])
            raise RuntimeError(
                f"server exited early with code {proc.returncode} "
                f"(ports now held by another process? {port_open(25567)}/{port_open(25577)}); log tail:\n{tail}"
            )
        if port_open(rcon_port):
            if proc is None:
                return
            text = LOG_PATH.read_bytes()[boot_off:].decode("utf-8", "replace") if LOG_PATH.exists() else ""
            if "Done (" in text:
                return
        time.sleep(0.5)
    raise RuntimeError("server/RCON not ready in time")


def stop_server(r: Rcon, proc: subprocess.Popen | None) -> dict:
    info = {"stop_command": None, "process_gone": None, "ports_free": None}
    try:
        info["stop_command"] = r.command("stop", drain=False)
    except Exception as exc:  # noqa: BLE001
        info["stop_command"] = f"<exception {exc!r}>"
    try:
        r.close()
    except Exception:  # noqa: BLE001
        pass
    deadline = time.time() + 60
    while time.time() < deadline:
        if proc is not None and proc.poll() is None:
            time.sleep(0.5)
            continue
        if not port_open(25567) and not port_open(25577):
            break
        time.sleep(0.5)
    info["process_gone"] = True if proc is None else proc.poll() is not None
    info["ports_free"] = not port_open(25567) and not port_open(25577)
    return info


# ------------------------------------------------------------------------- datapack
def write_datapack(world_dir: Path) -> None:
    root = world_dir / "datapacks" / DP_NAME
    if root.exists():
        shutil.rmtree(root)

    def w(rel: str, text: str) -> None:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    w("pack.mcmeta", json.dumps({"pack": {"pack_format": 15, "description": "M0-4 display probe (temporary)"}}, ensure_ascii=False))
    pairs = [
        ("use", "player_interacted_with_entity", '{Tags:["m0d_use"]}', "use_ok"),
        ("hurt", "player_hurt_entity", '{Tags:["m0d_use"]}', "hurt_ok"),
        ("use_atk", "player_interacted_with_entity", '{Tags:["m0d_attack"]}', "use_atk_ok"),
        ("hurt_atk", "player_hurt_entity", '{Tags:["m0d_attack"]}', "hurt_atk_ok"),
    ]
    for name, trigger, nbt, fn in pairs:
        data = {
            "criteria": {"req": {"trigger": f"minecraft:{trigger}",
                                 "conditions": {"entity": {"type": "minecraft:interaction", "nbt": nbt}}}},
            "rewards": {"function": f"m0d:{fn}"},
        }
        w(f"data/m0d/advancements/{name}.json", json.dumps(data, ensure_ascii=False))
    objectives = {"use_ok": ("m0d_use", "use"), "hurt_ok": ("m0d_hurt", "hurt"),
                  "use_atk_ok": ("m0d_use_atk", "use_atk"), "hurt_atk_ok": ("m0d_hurt_atk", "hurt_atk")}
    for fn, (obj, adv) in objectives.items():
        w(f"data/m0d/functions/{fn}.mcfunction",
          f"scoreboard players add @s {obj} 1\nadvancement revoke @s only m0d:{adv}\n")


# --------------------------------------------------------------------------- helpers
class Probe:
    def __init__(self, r: Rcon, log_start: int):
        self.r = r
        self.log_start = log_start
        self.results: list[dict] = []
        self.cmd_log: list[tuple[str, str]] = []

    def cmd(self, c: str, drain: bool = True) -> str:
        out = self.r.command(c, drain=drain)
        self.cmd_log.append((c, out.strip()))
        return out

    def check(self, cid: str, desc: str, expected: str, actual: str, ok: bool, verdict: str | None = None) -> None:
        v = verdict or ("PASS" if ok else "FAIL")
        self.results.append({"id": cid, "desc": desc, "expected": expected, "actual": actual, "verdict": v})
        print(f"[{v}] {cid}: {actual}")

    def count(self, selector: str) -> int:
        out = self.cmd(f"execute if entity {selector}")
        m = re.search(r"count: (\d+)", out)
        return int(m.group(1)) if m else (1 if "Test passed, count:" not in out and "Test passed" in out else 0)

    @staticmethod
    def decode_log(raw: bytes) -> str:
        if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
            return raw.decode("utf-16", "replace")
        text = raw.decode("utf-8", "replace")
        if text and text.count("\ufffd") > len(text) * 0.05:
            alt = raw.decode("utf-16-le", "replace")
            if alt.count("\ufffd") < text.count("\ufffd"):
                return alt
        return text

    def log_since(self, off: int) -> str:
        data = LOG_PATH.read_bytes()[off:]
        return self.decode_log(data)

    def run_tps_window(self, label: str, seconds: float) -> dict:
        off = LOG_PATH.stat().st_size if LOG_PATH.exists() else 0
        g0_out = self.cmd("time query gametime", drain=False)
        g0 = int(re.search(r"(-?\d+)", g0_out).group(1))
        t0 = time.perf_counter()
        time.sleep(seconds)
        t1 = time.perf_counter()
        g1_out = self.cmd("time query gametime", drain=False)
        g1 = int(re.search(r"(-?\d+)", g1_out).group(1))
        wall = t1 - t0
        tps = (g1 - g0) / wall
        text = self.log_since(off)
        keep_up = [ln for ln in text.splitlines() if "Can't keep up" in ln]
        too_fast = [ln for ln in text.splitlines() if "Moving too quickly" in ln]
        res = {"label": label, "g0": g0, "g1": g1, "delta_ticks": g1 - g0, "wall_s": round(wall, 3),
               "tps": round(tps, 2), "cant_keep_up": keep_up, "moving_too_quickly": too_fast}
        print(f"[perf] {label}: {g1 - g0} ticks / {wall:.3f} s = {tps:.2f} TPS; "
              f"Can't keep up={len(keep_up)}, Moving too quickly={len(too_fast)}")
        return res


def offline_uuid(name: str) -> str:
    """Vanilla offline-mode player UUID (same as UUIDUtil.getOrCreatePlayerUUID)."""
    digest = bytearray(hashlib.md5(("OfflinePlayer:" + name).encode("utf-8")).digest())
    digest[6] = (digest[6] & 0x0F) | 0x30
    digest[8] = (digest[8] & 0x3F) | 0x80
    return str(uuid.UUID(bytes=bytes(digest)))


def remove_bot_files(world_dir: Path, name: str) -> list[str]:
    """Delete fake-player data written by the server for our Carpet bot."""
    uid = offline_uuid(name)
    removed: list[str] = []
    for rel in (f"playerdata/{uid}.dat", f"playerdata/{uid}.dat_old",
                f"stats/{uid}.json", f"advancements/{uid}.json"):
        p = world_dir / rel
        if p.exists():
            try:
                p.unlink()
                removed.append(rel)
            except OSError as exc:
                removed.append(f"{rel} (delete failed: {exc})")
    return removed


OBJECTIVES = ["m0d_use", "m0d_hurt", "m0d_use_atk", "m0d_hurt_atk"]


# ------------------------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser(description="M0-4 display entity probe (MC 1.20.1)")
    ap.add_argument("--start", action="store_true", help="start probe server if not running")
    ap.add_argument("--stop", action="store_true", help="stop server at the end (always)")
    ap.add_argument("--seconds", type=float, default=10.0, help="TPS measurement window (default 10 s)")
    ap.add_argument("--out", default=str(REPO / ".tools" / "probe-server" / "m0-display-probe-evidence.json"))
    ap.add_argument("--keep", action="store_true", help="skip cleanup (debug only)")
    args = ap.parse_args()

    props = read_props()
    server_port = int(props.get("server-port", "25567"))
    rcon_port = int(props.get("rcon.port", "25577"))
    password = props.get("rcon.password", "")
    world_dir = PROBE_DIR / props.get("level-name", "world")

    proc = None
    r: Rcon | None = None
    probe: Probe | None = None
    evidence: dict = {"properties": {k: props.get(k) for k in ("server-port", "rcon.port", "level-name", "online-mode")}}
    floor_filled = False
    forceload_added = False
    objectives_added = False
    datapack_written = False
    bot_name: str | None = None
    exit_code = 2

    try:
        if args.start:
            boot_off = boot_offsets()
            proc = start_server(server_port, rcon_port)
            wait_ready(proc, rcon_port, boot_off)
        elif not port_open(rcon_port):
            print("RCON port not open. Start a probe server first or pass --start.")
            return 2

        r = Rcon("127.0.0.1", rcon_port, password)
        log_start = LOG_PATH.stat().st_size if LOG_PATH.exists() else 0
        probe = Probe(r, log_start)

        # --- preflight ------------------------------------------------------
        print("[preflight] forceload query:", probe.cmd("forceload query").strip()[:160])
        # Pre-clean leftovers of an interrupted earlier run of this probe only
        # (tags m0d_*, the 300..399/300..399 area, the 296..306 x 297..310 floor).
        for c in ("kill @e[type=item_display,tag=m0d_item]", "kill @e[type=text_display,tag=m0d_text]",
                  "kill @e[type=interaction,tag=m0d_use]", "kill @e[type=interaction,tag=m0d_attack]",
                  "kill @e[tag=m0d_perf]", "fill 296 99 297 306 99 310 minecraft:air",
                  f"forceload remove {AREA[0]} {AREA[1]} {AREA[2]} {AREA[3]}"):
            probe.cmd(c)
        for obj in OBJECTIVES:
            probe.cmd(f"scoreboard objectives remove {obj}")
        list_out = probe.cmd("list")
        m0 = re.search(r"online:\s*(.*)", list_out)
        if m0 and m0.group(1).strip():
            for name in [s.strip() for s in m0.group(1).split(",")]:
                if name.lower() == BOT_REQ.lower():
                    probe.cmd(f"player {name} kill")
                    time.sleep(0.3)
                    remove_bot_files(world_dir, name)
        datapack_written = True
        write_datapack(world_dir)
        probe.cmd("reload")
        probe.cmd("datapack list enabled")
        for obj in OBJECTIVES:
            probe.cmd(f"scoreboard objectives add {obj} dummy")
        objectives_added = True

        probe.cmd(f"forceload add {AREA[0]} {AREA[1]} {AREA[2]} {AREA[3]}")
        forceload_added = True
        probe.cmd("forceload query")
        air_ok = all(
            "Test passed" in probe.cmd(f"execute if block {x} {y} {z} minecraft:air")
            for x, y, z in ((300, 100, 300), (398, 100, 398), (350, 100, 350), (300, 101, 302))
        )
        pre_entities = probe.count("@e[x=290,y=90,z=290,dx=120,dy=30,dz=120]")
        ok_area = air_ok and pre_entities == 0
        probe.check("clean_area", "300..398/y=100/x 抽样点为空气且无既有实体", "air & empty",
                    f"air={air_ok}, entities={pre_entities}", ok_area)
        if not ok_area:
            raise RuntimeError("probe area not clean; abort")

        # --- summon specimens -------------------------------------------------
        for c in SUMMON_ITEM + SUMMON_TEXT + SUMMON_INTERACTION:
            probe.cmd(c)
        probe.cmd("fill 296 99 297 306 99 310 minecraft:stone")
        floor_filled = True
        time.sleep(0.2)
        item_n = probe.count("@e[type=item_display,tag=m0d_item]")
        text_n = probe.count("@e[type=text_display,tag=m0d_text]")
        int_n = probe.count("@e[type=interaction,tag=m0d_use]") + probe.count("@e[type=interaction,tag=m0d_attack]")
        probe.check("summon_counts", "2 item_display + 2 text_display + 2 interaction", "2/2/2",
                    f"{item_n}/{text_n}/{int_n}", (item_n, text_n, int_n) == (2, 2, 2))

        # --- NBT spot checks --------------------------------------------------
        def data_get(sel: str, path: str) -> str:
            return probe.cmd(f"data get entity {sel} {path}")

        item_sel = "@e[type=item_display,tag=m0d_item,distance=..1,limit=1]"
        out = probe.cmd(f"execute positioned 300.5 100 300.5 as {item_sel} run data get entity @s item")
        probe.check("item_nbt", "item_display.item 含剑与中文名", "diamond_sword + 试炼之剑",
                    out.strip()[:120], "minecraft:diamond_sword" in out and "试炼之剑" in out)
        out = probe.cmd(f"execute positioned 300.5 100 300.5 as {item_sel} run data get entity @s transformation.scale")
        probe.check("item_scale", "item_display.transformation.scale", "[1.5f, 1.5f, 1.5f]", out.strip(), "[1.5f, 1.5f, 1.5f]" in out)
        out = probe.cmd(f"execute positioned 300.5 100 300.5 as {item_sel} run data get entity @s billboard")
        probe.check("item_billboard", "item_display.billboard", "vertical", out.strip(), '"vertical"' in out)

        text_sel = "@e[type=text_display,tag=m0d_text,distance=..1,limit=1]"
        out = probe.cmd(f"execute positioned 300.5 101 302.5 as {text_sel} run data get entity @s text")
        probe.check("text_nbt", "text_display.text 存 JSON 中文/颜色", "深渊远征 · 试炼之门 + gold",
                    out.strip()[:120], "深渊远征 · 试炼之门" in out and "gold" in out)
        out = probe.cmd(f"execute positioned 300.5 101 302.5 as {text_sel} run data get entity @s background")
        probe.check("text_bg", "text_display.background", "1073741824", out.strip(), "1073741824" in out)
        out = probe.cmd("data get entity @e[type=text_display,x=301,y=100,z=301,dx=2,dy=2,dz=2,limit=1] text")
        probe.check("text_multi_nbt", "多色 text_display JSON（摸·听·读）", "摸/听/读",
                    out.strip()[:120], "摸" in out and "读" in out)

        out = data_get("@e[type=interaction,tag=m0d_use,limit=1]", "width")
        probe.check("interaction_w", "interaction(m0d_use).width", "2.0f", out.strip(), "2.0f" in out)
        out = data_get("@e[type=interaction,tag=m0d_use,limit=1]", "height")
        probe.check("interaction_h", "interaction(m0d_use).height", "3.0f", out.strip(), "3.0f" in out)
        out = data_get("@e[type=interaction,tag=m0d_use,limit=1]", "response")
        probe.check("interaction_resp", "interaction.response", "1b", out.strip(), "1b" in out)
        out = data_get("@e[type=interaction,tag=m0d_attack,limit=1]", "width")
        probe.check("interaction_small", "interaction(m0d_attack).width", "0.5f", out.strip(), "0.5f" in out)

        # --- fake player click tests -----------------------------------------
        probe.cmd(f"player {BOT_REQ} spawn at 300.5 100 307.5 facing 180 0")
        time.sleep(1.0)
        list_out = probe.cmd("list")
        m = re.search(r"online:\s*(.*)", list_out)
        bot = m.group(1).strip().split(",")[0].strip() if m and m.group(1).strip() else None
        probe.check("bot_spawn", "Carpet 假人生成", f"{BOT_REQ}", f"bot={bot}", bot is not None and bot.lower() == BOT_REQ.lower())
        if bot is None:
            raise RuntimeError("fake player failed to spawn (Carpet missing?)")
        bot_name = bot

        def reset_scores() -> None:
            for obj in ("m0d_use", "m0d_hurt", "m0d_use_atk", "m0d_hurt_atk"):
                probe.cmd(f"scoreboard players set {bot} {obj} 0")

        def score(obj: str) -> int:
            out = probe.cmd(f"scoreboard players get {bot} {obj}", drain=True)
            mm = re.search(r"has (-?\d+)", out)
            return int(mm.group(1)) if mm else 0

        def has_data(sel: str, path: str) -> bool:
            return "Test passed" in probe.cmd(f"execute if data entity {sel} {path}")

        big = "@e[type=interaction,tag=m0d_use,limit=1]"
        small = "@e[type=interaction,tag=m0d_attack,limit=1]"

        # big: use -> interaction NBT record
        reset_scores()
        probe.cmd(f"tp {bot} 300.5 100 307.5 180 0")
        time.sleep(0.3)
        probe.cmd(f"player {bot} use once")
        time.sleep(0.5)
        has_use_nbt = has_data(big, "interaction")
        use_score = score("m0d_use")
        probe.check("use_nbt_record", "interaction 右键记录（interaction NBT）", "present", str(has_use_nbt), has_use_nbt)
        probe.check("use_advancement_carpet", "Carpet use 触发 player_interacted_with_entity", "0（Carpet 绕过网络包处理器）",
                    f"score m0d_use={use_score}", use_score == 0, verdict="PASS" if use_score == 0 else "INFO")

        # big: attack -> player_hurt_entity advancement
        reset_scores()
        probe.cmd(f"player {bot} attack once")
        time.sleep(0.5)
        hurt_score = score("m0d_hurt")
        has_atk_nbt = has_data(big, "attack")
        probe.check("attack_advancement", "Carpet attack 触发 player_hurt_entity", ">=1", f"m0d_hurt={hurt_score}", hurt_score >= 1)
        probe.check("attack_nbt_record", "interaction 左键记录（attack NBT）", "present", str(has_atk_nbt), has_atk_nbt)

        # small: use record (aim 29.3 deg down to hit 0.5x1 box)
        reset_scores()
        probe.cmd(f"tp {bot} 304.5 100 307.5 180 29.3")
        time.sleep(0.3)
        probe.cmd(f"player {bot} use once")
        time.sleep(0.5)
        small_use = has_data(small, "interaction")
        probe.check("small_use_nbt", "小 interaction 右键记录", "present", str(small_use), small_use)
        reset_scores()
        probe.cmd(f"player {bot} attack once")
        time.sleep(0.5)
        small_hurt = score("m0d_hurt_atk")
        probe.check("small_attack_advancement", "小 interaction attack 触发 player_hurt_entity", ">=1",
                    f"m0d_hurt_atk={small_hurt}", small_hurt >= 1)
        probe.check("real_client_use_trigger", "真实客户端右键触发 player_interacted_with_entity",
                    "未验证（仅字节码：class_3244$1 consumesAction → class_5409；Interaction.interact 服务端返回 CONSUME）",
                    "Carpet use 不经过数据包处理器，无法在本探针实测", True, verdict="UNVERIFIED")

        # --- performance ------------------------------------------------------
        base = probe.run_tps_window("6 展示实体基线", args.seconds)
        perf_cmds = []
        n = 0
        xs = (305, 320, 335, 350, 365, 380)
        zs = (305, 325, 345, 365)
        for z in zs:
            for x in xs:
                n += 1
                kind = n % 3
                if kind == 0:
                    perf_cmds.append(
                        f'summon item_display {x} 100 {z} {{Tags:["m0d_perf"],item:{{id:"minecraft:emerald",Count:1b}},'
                        'transformation:{translation:[0f,0f,0f],left_rotation:[0f,0f,0f,1f],scale:[1f,1f,1f],'
                        'right_rotation:[0f,0f,0f,1f]},billboard:"center",view_range:2.0f}')
                elif kind == 1:
                    perf_cmds.append(
                        f'summon text_display {x} 100 {z} {{Tags:["m0d_perf"],text:\'"测试标签 {n}"\',background:0,'
                        'alignment:"center",billboard:"center",line_width:200,view_range:2.0f,shadow:1b,see_through:0b}')
                else:
                    perf_cmds.append(
                        f'summon interaction {x} 100 {z} {{Tags:["m0d_perf"],width:2.0f,height:3.0f,response:1b}}')
        for c in perf_cmds[:PERF_EXTRA]:
            probe.cmd(c)
        time.sleep(0.3)
        total_i = probe.count("@e[type=item_display,x=290,y=90,z=290,dx=120,dy=30,dz=120]")
        total_t = probe.count("@e[type=text_display,x=290,y=90,z=290,dx=120,dy=30,dz=120]")
        total_c = probe.count("@e[type=interaction,x=290,y=90,z=290,dx=120,dy=30,dz=120]")
        total = total_i + total_t + total_c
        probe.check("perf_entity_count", "区域展示实体总数（2+2+2 标本 + 24 混合）", "30",
                    f"item={total_i}, text={total_t}, interaction={total_c}, total={total}", total == 30)
        full = probe.run_tps_window("30 展示实体（10/10/10）窗口", args.seconds)
        perf_ok = full["tps"] >= 19.5 and not full["cant_keep_up"] and not full["moving_too_quickly"]
        probe.check("perf_tps", "TPS 估计值（gametime 增量/实际耗时）", ">=19.5 且窗口内无 Can't keep up / Moving too quickly",
                    f"tps={full['tps']} ticks={full['delta_ticks']} wall={full['wall_s']}s "
                    f"warn={len(full['cant_keep_up'])}/{len(full['moving_too_quickly'])}", perf_ok)
        evidence["perf"] = {"baseline_6": base, "full_30": full}
        evidence["summon_commands"] = {
            "item_display": SUMMON_ITEM, "text_display": SUMMON_TEXT, "interaction": SUMMON_INTERACTION,
            "perf_extra_sample": perf_cmds[:3],
        }
        exit_code = 0 if all(x["verdict"] in ("PASS", "INFO", "UNVERIFIED") for x in probe.results) else 1
    except Exception as exc:  # noqa: BLE001
        print(f"[error] {type(exc).__name__}: {exc}")
        evidence["error"] = f"{type(exc).__name__}: {exc}"
        exit_code = 2
    finally:
        if probe is not None and not args.keep:
            cleanup: list[str] = []
            try:
                cleanup.append(probe.cmd("kill @e[type=item_display,tag=m0d_item]"))
                cleanup.append(probe.cmd("kill @e[type=text_display,tag=m0d_text]"))
                cleanup.append(probe.cmd("kill @e[type=interaction,tag=m0d_use]"))
                cleanup.append(probe.cmd("kill @e[type=interaction,tag=m0d_attack]"))
                cleanup.append(probe.cmd("kill @e[tag=m0d_perf]"))
                if floor_filled:
                    cleanup.append(probe.cmd("fill 296 99 297 306 99 310 minecraft:air"))
                kill_name = bot_name or BOT_REQ
                cleanup.append(probe.cmd(f"player {kill_name} kill"))
                if bot_name is not None:
                    time.sleep(0.5)
                    cleanup.extend(f"removed bot file {p}" for p in remove_bot_files(world_dir, bot_name))
                if forceload_added:
                    cleanup.append(probe.cmd(f"forceload remove {AREA[0]} {AREA[1]} {AREA[2]} {AREA[3]}"))
                if objectives_added:
                    for obj in OBJECTIVES:
                        cleanup.append(probe.cmd(f"scoreboard objectives remove {obj}"))
                if datapack_written:
                    root = world_dir / "datapacks" / DP_NAME
                    if root.exists():
                        shutil.rmtree(root)
                        cleanup.append(f"removed datapack {root}")
                cleanup.append(probe.cmd("reload"))
                cleanup.append(probe.cmd("forceload query"))
                evidence["cleanup"] = cleanup
                print("[cleanup] done:", "; ".join(c.splitlines()[0] if c else "<empty>" for c in cleanup if "kill" in c or "filled" in c or "removed" in c))
            except Exception as exc:  # noqa: BLE001
                print(f"[cleanup-error] {type(exc).__name__}: {exc}")
                evidence["cleanup_error"] = repr(exc)

        if r is not None and (args.stop or (proc is not None and not args.keep)):
            info = stop_server(r, proc)
            evidence["stop"] = info
            print(f"[stop] {info}")
            r = None
        elif r is not None:
            try:
                r.close()
            except Exception:  # noqa: BLE001
                pass

    evidence["results"] = probe.results if probe else []
    evidence["verdict"] = "PASS" if exit_code == 0 else ("FAIL" if exit_code == 1 else "ERROR")
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[summary] verdict={evidence['verdict']} results={len(evidence.get('results', []))} -> {out_path}")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
