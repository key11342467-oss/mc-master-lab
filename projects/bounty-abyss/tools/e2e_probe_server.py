#!/usr/bin/env python3
"""Rebuild / check the local Fabric 1.20.1 probe server used by the real-machine E2E harnesses.

Why this exists
---------------
The probe server lives in the git-ignored scratch dir `.tools/probe-server/` (the bot's
`tools/bot-e2e/node_modules` is the other scratch dependency). Twice now, housekeeping that
deleted an old git worktree also wiped those two dirs (a junction/link into the main tree
gets followed by a recursive delete). Every tracked source stays intact, but `test_e2e_v4`
fails its environment gate until the scratch dirs are restored. This script restores the
probe server from the recipe recorded in `docs/research/2026-12-29-e2e-v4-stability.md` §2.

Usage (from anywhere):
    python -X utf8 projects/bounty-abyss/tools/e2e_probe_server.py --check
    python -X utf8 projects/bounty-abyss/tools/e2e_probe_server.py --provision
    python -X utf8 projects/bounty-abyss/tools/e2e_probe_server.py --provision --reset-world
    python -X utf8 projects/bounty-abyss/tools/e2e_probe_server.py --maintenance

What `--provision` does (idempotent: only does what is missing):
  1. downloads fabric-installer 2.0.1 and runs `server -mcversion 1.20.1 -downloadMinecraft`
  2. downloads Fabric API 0.92.13+1.20.1 and Carpet 1.4.112+v230608 into mods/
  3. writes/patch server.properties (ports 25567/25577, flat world, online-mode=false, ...)
     and eula.txt
  4. copies tools/bot-e2e/rcon.py to .tools/rcon.py and .tools/probe-server/rcon.py
     (e2e_v4.py / bot_playthrough.py / run_e2e.py import `rcon` from those two dirs)
  5. if the world dir is missing: starts the server once to generate the flat world, applies
     the maintenance gamerules over RCON (doMobSpawning false / doDaylightCycle false /
     time set 6000) and stops the server again. The server is always stopped before return.

`--maintenance` re-applies the maintenance gamerules/time on an existing world (the probe
server must not be running). `--reset-world` deletes the world dir before `--provision`
regenerates it. The script never touches tracked pack/dist files. Network is needed for
steps 1-2; the bot's `node_modules` is NOT handled here (use `npm.cmd ci --no-audit --no-fund`
in tools/bot-e2e; `--check` reports it).

Exit codes: 0 = ready / succeeded, 1 = check failed or error.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SERVER_DIR = ROOT / ".tools" / "probe-server"
TOOLS_DIR = ROOT / ".tools"
BOT_DIR = ROOT / "tools" / "bot-e2e"
BOT_RCON_SRC = BOT_DIR / "rcon.py"
JAVA = os.environ.get("E2E_V4_JAVA") or r"C:\Program Files\Java\java17\jdk-17.0.12.7-hotspot\bin\java.exe"
SERVER_JAR = "fabric-server-launch.jar"
WORLD_NAME = "bounty-demo-v3-world-20261228"
MC_PORT = 25567
RCON_HOST, RCON_PORT, RCON_PASSWORD = "127.0.0.1", 25577, "probe_local_20261227"
JVM_ARGS = ["-Xmx1G", "-XX:MaxMetaspaceSize=256M", "-XX:+UseG1GC"]
GAMERULES = ["doMobSpawning false", "doDaylightCycle false"]
TIME_SET = "6000"

INSTALLER = (
    "fabric-installer-2.0.1.jar",
    "https://maven.fabricmc.net/net/fabricmc/fabric-installer/2.0.1/fabric-installer-2.0.1.jar",
    310216,
)
MODS = [
    (
        "fabric-api-0.92.13+1.20.1.jar",
        "https://cdn.modrinth.com/data/P7dR8mSH/versions/yrEIcolH/fabric-api-0.92.13%2B1.20.1.jar",
        2137259,
    ),
    (
        "fabric-carpet-1.20-1.4.112+v230608.jar",
        "https://cdn.modrinth.com/data/TQTTVgYE/versions/K0Wj117C/fabric-carpet-1.20-1.4.112%2Bv230608.jar",
        1577482,
    ),
]
# server.properties keys the E2E harnesses depend on (see e2e_v4.py constants + stability doc §2).
PROPERTIES = {
    "server-port": str(MC_PORT),
    "enable-rcon": "true",
    "rcon.port": str(RCON_PORT),
    "rcon.password": RCON_PASSWORD,
    "level-name": WORLD_NAME,
    "online-mode": "false",
    "spawn-protection": "0",
    "difficulty": "easy",
    "gamemode": "survival",
    "max-players": "5",
    "view-distance": "8",
    "simulation-distance": "6",
    "allow-flight": "true",
    "sync-chunk-writes": "false",
    "spawn-monsters": "false",
    "spawn-animals": "false",
    "level-type": "minecraft:flat",
    "generator-settings": (
        '{"biome":"minecraft:plains","layers":['
        '{"block":"minecraft:bedrock","height":1},'
        '{"block":"minecraft:dirt","height":2},'
        '{"block":"minecraft:grass_block","height":1}'
        '],"structures":{"structures":{}}}'
    ),
}


def _escape_prop(value: str) -> str:
    """Escape a .properties value the way Java's Properties.store() does for ':' (and '\\')."""
    return value.replace("\\", "\\\\").replace(":", "\\:")


def _unescape_prop(value: str) -> str:
    """Undo Java .properties escaping for the characters Minecraft rewrites on save."""
    mapping = {"n": "\n", "r": "\r", "t": "\t", "f": "\f"}
    return re.sub(r"\\(.)", lambda m: mapping.get(m.group(1), m.group(1)), value)


def say(msg: str) -> None:
    print(msg, flush=True)


def port_open(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.4):
            return True
    except OSError:
        return False


# ---------------------------------------------------------------------------------------------
# provisioning steps
# ---------------------------------------------------------------------------------------------
def download(name: str, url: str, size: int, dst: Path) -> None:
    if dst.is_file() and dst.stat().st_size == size:
        say(f"[skip] {name} 已存在 ({size} B)")
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    part = dst.with_name(dst.name + ".part")
    say(f"[get ] {name} <- {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "bounty-abyss-probe-server/1.0"})
    got = 0
    with urllib.request.urlopen(req, timeout=120) as resp, open(part, "wb") as fh:
        while True:
            chunk = resp.read(1 << 20)
            if not chunk:
                break
            fh.write(chunk)
            got += len(chunk)
    if got != size:
        part.unlink(missing_ok=True)
        raise RuntimeError(f"{name} 大小不符：期望 {size} B，实际 {got} B（{url}）")
    part.replace(dst)
    say(f"[ ok ] {name} ({got} B)")


def ensure_installer() -> None:
    SERVER_DIR.mkdir(parents=True, exist_ok=True)
    launch = SERVER_DIR / SERVER_JAR
    server_jar = SERVER_DIR / "server.jar"
    if launch.is_file() and server_jar.is_file() and (SERVER_DIR / "libraries").is_dir():
        say(f"[skip] Fabric 服务端文件已存在（{SERVER_JAR} + server.jar + libraries/）")
        return
    installer = SERVER_DIR / INSTALLER[0]
    download(INSTALLER[0], INSTALLER[1], INSTALLER[2], installer)
    if not Path(JAVA).is_file():
        raise RuntimeError(f"Java 17 不存在: {JAVA}（可用 E2E_V4_JAVA 覆盖）")
    say("[run ] fabric-installer server -mcversion 1.20.1 -downloadMinecraft ...")
    proc = subprocess.run(
        [JAVA, "-jar", str(installer), "server", "-mcversion", "1.20.1", "-downloadMinecraft", "-dir", str(SERVER_DIR)],
        cwd=str(SERVER_DIR),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=900,
    )
    tail = (proc.stdout or "")[-1500:] + (proc.stderr or "")[-500:]
    if proc.returncode != 0:
        raise RuntimeError(f"fabric installer 退出码 {proc.returncode}:\n{tail}")
    if not launch.is_file() or not server_jar.is_file():
        raise RuntimeError(f"installer 运行后仍缺 {SERVER_JAR} / server.jar:\n{tail}")
    say(f"[ ok ] Fabric Loader 安装完成：{SERVER_JAR} ({launch.stat().st_size} B), server.jar ({server_jar.stat().st_size} B)")


def ensure_mods() -> None:
    mods_dir = SERVER_DIR / "mods"
    mods_dir.mkdir(parents=True, exist_ok=True)
    for name, url, size in MODS:
        download(name, url, size, mods_dir / name)


def ensure_properties() -> None:
    path = SERVER_DIR / "server.properties"
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines() if path.is_file() else []
    out: list[str] = []
    seen: set[str] = set()
    for raw in lines:
        stripped = raw.lstrip()
        if "=" in raw and not stripped.startswith("#"):
            key = raw.split("=", 1)[0].strip()
            if key in PROPERTIES:
                out.append(f"{key}={_escape_prop(PROPERTIES[key])}")
                seen.add(key)
                continue
        out.append(raw)
    for key, value in PROPERTIES.items():
        if key not in seen:
            out.append(f"{key}={_escape_prop(value)}")
    text = "\n".join(out).rstrip("\n") + "\n"
    old = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else None
    if old != text:
        path.write_text(text, encoding="utf-8", newline="\n")
        say(f"[ ok ] 写入 server.properties（{len(PROPERTIES)} 个受管键）")
    else:
        say("[skip] server.properties 受管键已就位")


def ensure_eula() -> None:
    path = SERVER_DIR / "eula.txt"
    text = "eula=true\n"
    if not path.is_file() or path.read_text(encoding="utf-8", errors="replace").strip() != "eula=true":
        path.write_text(text, encoding="utf-8", newline="\n")
        say("[ ok ] 写入 eula.txt (eula=true)")
    else:
        say("[skip] eula.txt 已同意")


def ensure_rcon() -> None:
    if not BOT_RCON_SRC.is_file():
        raise RuntimeError(f"找不到 rcon 源码: {BOT_RCON_SRC}（应在仓库内，不要删除）")
    src = BOT_RCON_SRC.read_text(encoding="utf-8")
    for dst in (TOOLS_DIR / "rcon.py", SERVER_DIR / "rcon.py"):
        dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.is_file() or dst.read_text(encoding="utf-8", errors="replace") != src:
            shutil.copyfile(BOT_RCON_SRC, dst)
            say(f"[ ok ] 复制 rcon.py -> {dst}")
        else:
            say(f"[skip] rcon.py 已同步: {dst}")


# ---------------------------------------------------------------------------------------------
# server start / RCON / stop (used by world generation and maintenance)
# ---------------------------------------------------------------------------------------------
def wait_for_log(log_path: Path, needle: str, timeout: float, proc: subprocess.Popen) -> float:
    start = time.time()
    while time.time() - start < timeout:
        text = log_path.read_text(encoding="utf-8", errors="replace") if log_path.is_file() else ""
        if needle in text:
            return time.time() - start
        if proc.poll() is not None:
            tail = "\n".join(text.splitlines()[-25:])
            raise RuntimeError(f"探针服提前退出（rc={proc.returncode}），日志尾部:\n{tail}")
        time.sleep(0.5)
    tail = "\n".join(
        (log_path.read_text(encoding="utf-8", errors="replace") if log_path.is_file() else "").splitlines()[-25:]
    )
    raise RuntimeError(f"等待 {needle!r} 超时（{timeout:.0f}s），日志尾部:\n{tail}")


def start_server(log_path: Path):
    busy = [p for p in (MC_PORT, RCON_PORT) if port_open(p)]
    if busy:
        raise RuntimeError(f"端口 {busy} 已被占用：探针服可能正在运行，请先停掉再执行（脚本不会杀别人的进程）")
    log_path.parent.mkdir(parents=True, exist_ok=True)
    fh = open(log_path, "wb")
    cmd = [JAVA] + JVM_ARGS + ["-jar", SERVER_JAR, "nogui"]
    creationflags = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW
    proc = subprocess.Popen(cmd, cwd=str(SERVER_DIR), stdout=fh, stderr=subprocess.STDOUT, creationflags=creationflags)
    say(f"[run ] 探针服已启动 pid={proc.pid}，日志 {log_path}")
    return proc, fh


def rcon_ready(timeout: float = 30.0) -> None:
    sys.path.insert(0, str(SERVER_DIR))
    import importlib

    import rcon as rcon_mod  # type: ignore

    importlib.reload(rcon_mod)
    last: Exception | None = None
    start = time.time()
    while time.time() - start < timeout:
        try:
            conn = rcon_mod.Rcon(RCON_HOST, RCON_PORT, RCON_PASSWORD, timeout=5.0)
            conn.close()
            return
        except Exception as exc:  # noqa: BLE001 - retry any connect/auth hiccup
            last = exc
            time.sleep(0.6)
    raise RuntimeError(f"RCON 未就绪（{RCON_HOST}:{RCON_PORT}）：{last}")


def rcon_run(commands: list[str]) -> list[str]:
    sys.path.insert(0, str(SERVER_DIR))
    import rcon as rcon_mod  # type: ignore

    conn = rcon_mod.Rcon(RCON_HOST, RCON_PORT, RCON_PASSWORD, timeout=10.0)
    out: list[str] = []
    try:
        for command in commands:
            resp = conn.cmd(command)
            out.append(resp)
            say(f"[rcon] {command} -> {resp or '(ok)'}")
    finally:
        conn.close()
    return out


def stop_server(proc: subprocess.Popen, fh) -> None:
    try:
        if proc.poll() is None:
            try:
                rcon_run(["stop"])
            except Exception as exc:  # noqa: BLE001
                say(f"[warn] RCON stop 失败: {exc}")
            try:
                proc.wait(timeout=90)
            except subprocess.TimeoutExpired:
                say("[warn] 探针服 90s 未退出，强制结束")
                proc.kill()
                proc.wait(timeout=30)
    finally:
        try:
            fh.close()
        except OSError:
            pass
    say(f"[ ok ] 探针服已停止（rc={proc.returncode}）")


def _world_dir() -> Path:
    return SERVER_DIR / WORLD_NAME


def ensure_world(reset: bool = False) -> None:
    world = _world_dir()
    if reset and world.exists():
        resolved = world.resolve()
        if SERVER_DIR.resolve() not in resolved.parents:
            raise RuntimeError(f"拒绝删除意外路径: {resolved}")
        shutil.rmtree(world)
        say(f"[ ok ] 已删除旧世界 {resolved}")
    if (world / "level.dat").is_file():
        say(f"[skip] 世界已存在: {world}")
        return
    log_path = SERVER_DIR / "provision-worldgen.log"
    proc, fh = start_server(log_path)
    try:
        took = wait_for_log(log_path, "Done (", 360.0, proc)
        say(f"[ ok ] 世界生成完成（{took:.1f}s），应用维护 gamerule ...")
        rcon_ready(30.0)
        rcon_run([f"gamerule {g}" for g in GAMERULES] + [f"time set {TIME_SET}", "save-all flush"])
        time.sleep(1.0)
    finally:
        stop_server(proc, fh)
    if not (world / "level.dat").is_file():
        raise RuntimeError(f"世界生成结束但缺 {world / 'level.dat'}；看日志 {log_path}")
    say(f"[ ok ] 世界就绪: {world}")


def maintenance() -> None:
    world = _world_dir()
    if not (world / "level.dat").is_file():
        raise RuntimeError(f"世界不存在: {world}（先跑 --provision）")
    log_path = SERVER_DIR / "provision-maintenance.log"
    proc, fh = start_server(log_path)
    try:
        wait_for_log(log_path, "Done (", 240.0, proc)
        rcon_ready(30.0)
        rcon_run([f"gamerule {g}" for g in GAMERULES] + [f"time set {TIME_SET}", "save-all flush"])
        time.sleep(1.0)
    finally:
        stop_server(proc, fh)


# ---------------------------------------------------------------------------------------------
# check
# ---------------------------------------------------------------------------------------------
def _check_rcon_sync() -> tuple[bool, str]:
    if not BOT_RCON_SRC.is_file():
        return False, f"缺源码 {BOT_RCON_SRC}"
    src = BOT_RCON_SRC.read_text(encoding="utf-8")
    missing = []
    for dst in (TOOLS_DIR / "rcon.py", SERVER_DIR / "rcon.py"):
        if not dst.is_file() or dst.read_text(encoding="utf-8", errors="replace") != src:
            missing.append(str(dst))
    if missing:
        return False, "未同步: " + ", ".join(missing)
    return True, ".tools/rcon.py + .tools/probe-server/rcon.py 已同步"


def _check_properties() -> tuple[bool, str]:
    path = SERVER_DIR / "server.properties"
    if not path.is_file():
        return False, f"缺 {path}"
    props: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if "=" in raw and not raw.lstrip().startswith("#"):
            key, value = raw.split("=", 1)
            props[key.strip()] = value.strip()
    bad = [
        f"{k}={props.get(k, '<缺失>')} (期望 {v})"
        for k, v in PROPERTIES.items()
        if k not in props or _unescape_prop(props[k]) != v
    ]
    if bad:
        return False, "; ".join(bad)
    return True, f"{len(PROPERTIES)} 个受管键一致"


def run_check() -> int:
    checks: list[tuple[str, bool, str]] = []
    checks.append(("Java 17", Path(JAVA).is_file(), JAVA))
    launch = SERVER_DIR / SERVER_JAR
    server_jar = SERVER_DIR / "server.jar"
    checks.append((f"{SERVER_JAR}", launch.is_file(), f"{launch} ({launch.stat().st_size if launch.is_file() else 0} B)"))
    ok_jar = server_jar.is_file() and server_jar.stat().st_size > 40_000_000
    checks.append(("server.jar (>40MB)", ok_jar, f"{server_jar} ({server_jar.stat().st_size if server_jar.is_file() else 0} B)"))
    mods_ok, mods_detail = True, []
    for name, _url, size in MODS:
        p = SERVER_DIR / "mods" / name
        ok = p.is_file() and p.stat().st_size == size
        mods_ok = mods_ok and ok
        mods_detail.append(f"{name}: {'OK' if ok else '缺失/大小不符'}")
    checks.append(("mods (Fabric API + Carpet)", mods_ok, "; ".join(mods_detail)))
    ok_props, detail_props = _check_properties()
    checks.append(("server.properties", ok_props, detail_props))
    eula = SERVER_DIR / "eula.txt"
    ok_eula = eula.is_file() and eula.read_text(encoding="utf-8", errors="replace").strip() == "eula=true"
    checks.append(("eula.txt", ok_eula, str(eula)))
    world = _world_dir()
    ok_world = (world / "level.dat").is_file()
    checks.append((f"世界 {WORLD_NAME}", ok_world, str(world)))
    ok_rcon, detail_rcon = _check_rcon_sync()
    checks.append(("rcon.py（.tools + 探针服）", ok_rcon, detail_rcon))
    nm = BOT_DIR / "node_modules" / "mineflayer"
    checks.append(("bot node_modules (mineflayer)", nm.is_dir(), str(nm)))

    say("== 探针服环境检查 ==")
    failed = 0
    for label, ok, detail in checks:
        if ok:
            say(f"[OK  ] {label}: {detail}")
        else:
            failed += 1
            say(f"[FAIL] {label}: {detail}")
    busy = [p for p in (MC_PORT, RCON_PORT) if port_open(p)]
    if busy:
        say(f"[WARN] 端口 {busy} 被占用：探针服可能正在运行；E2E 环境门要求端口空闲")
    else:
        say(f"[ OK ] 端口 {MC_PORT}/{RCON_PORT} 空闲")
    if failed:
        say(f"PROBE SERVER: NOT READY（{failed} 项未就绪）")
        if not nm.is_dir():
            say("提示：cd tools/bot-e2e && npm.cmd ci --no-audit --no-fund  # 恢复 mineflayer")
        say("修复：python -X utf8 projects/bounty-abyss/tools/e2e_probe_server.py --provision")
        return 1
    say("PROBE SERVER: READY")
    return 0


def run_provision(reset_world: bool) -> int:
    say("== 重建探针服（幂等）==")
    ensure_installer()
    ensure_mods()
    ensure_properties()
    ensure_eula()
    ensure_rcon()
    ensure_world(reset=reset_world)
    say("")
    return run_check()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check / rebuild the local Fabric 1.20.1 probe server (.tools/probe-server)")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="verify the probe server env (default)")
    group.add_argument("--provision", action="store_true", help="restore the probe server idempotently (needs network)")
    group.add_argument("--maintenance", action="store_true", help="re-apply maintenance gamerules/time on an existing world")
    parser.add_argument("--reset-world", action="store_true", help="with --provision: delete and regenerate the world")
    args = parser.parse_args(argv)
    try:
        if args.provision:
            return run_provision(reset_world=args.reset_world)
        if args.maintenance:
            maintenance()
            return run_check()
        return run_check()
    except Exception as exc:  # noqa: BLE001
        say(f"[ERROR] {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
