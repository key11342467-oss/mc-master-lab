"""鲸落 E2E 测试脚手架：mineflayer 真实客户端 + RCON 服务端断言。

- 复用 tools/bot-e2e/bot-e2e.mjs（真实协议客户端）与 tools/bot-e2e/rcon.py。
- 服务器与密码通过参数传入；RCON 密码优先取参数，其次环境变量 RCON_PASSWORD，
  最后从 .tools/forge-server/server.properties 读取（本机测试布局）。
"""
from __future__ import annotations

import json
import os
import queue
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BOT_SCRIPT = ROOT / "tools" / "bot-e2e" / "bot-e2e.mjs"
sys.path.insert(0, str(ROOT / "tools" / "bot-e2e"))
from rcon import Rcon  # noqa: E402


def read_server_props(server_dir: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    p = server_dir / "server.properties"
    if p.exists():
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip()
    return out


class Harness:
    def __init__(
        self,
        outdir: Path,
        *,
        host: str = "127.0.0.1",
        game_port: int = 25668,
        rcon_port: int = 25678,
        username: str = "WhaleBot",
        timeout_sec: int = 300,
        rcon_password: str | None = None,
        server_dir: Path | None = None,
        log_name: str = "events.jsonl",
    ) -> None:
        self.outdir = Path(outdir)
        self.outdir.mkdir(parents=True, exist_ok=True)
        self.host = host
        self.game_port = game_port
        self.rcon_port = rcon_port
        self.username = username
        self.timeout_sec = timeout_sec
        self.rcon_password = rcon_password or os.environ.get("RCON_PASSWORD")
        if not self.rcon_password and server_dir is not None:
            self.rcon_password = read_server_props(Path(server_dir)).get("rcon.password", "")
        self.rcon_password = self.rcon_password or ""
        self.events_path = self.outdir / log_name
        if self.events_path.exists():
            self.events_path.unlink()
        self.transcript_path = self.outdir / "transcript.jsonl"
        if self.transcript_path.exists():
            self.transcript_path.unlink()
        self.events: list[dict] = []
        self.q: queue.Queue[dict] = queue.Queue()
        self.proc: subprocess.Popen | None = None
        self.rcon: Rcon | None = None
        self._reader: threading.Thread | None = None
        self._log_lock = threading.Lock()

    # ---- lifecycle -------------------------------------------------------
    def start(self) -> None:
        cmd = [
            "node", str(BOT_SCRIPT),
            "--host", self.host, "--port", str(self.game_port),
            "--username", self.username, "--version", "1.20.1",
            "--timeout", str(self.timeout_sec), "--log", str(self.events_path),
        ]
        self.proc = subprocess.Popen(
            cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", bufsize=1,
            cwd=str(BOT_SCRIPT.parent),
        )
        self._reader = threading.Thread(target=self._read_loop, daemon=True)
        self._reader.start()
        self.rcon = Rcon(self.host, self.rcon_port, self.rcon_password, timeout=8.0)
        self.log("harness", "started", {"cmd": cmd, "rcon_port": self.rcon_port})

    def _read_loop(self) -> None:
        assert self.proc and self.proc.stdout
        for line in self.proc.stdout:
            line = line.rstrip("\n")
            try:
                ev = json.loads(line)
            except Exception:
                ev = {"type": "non_json", "line": line}
            self.events.append(ev)
            self.q.put(ev)

    def log(self, kind: str, name: str, data: dict | None = None) -> None:
        rec = {"t": round(time.time(), 3), "cat": kind, "name": name}
        if data:
            rec.update(data)
        with self._log_lock:
            with self.transcript_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def close(self) -> None:
        try:
            if self.proc and self.proc.poll() is None:
                self.send("quit")
                try:
                    self.proc.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
        finally:
            if self.rcon:
                try:
                    self.rcon.close()
                except Exception:
                    pass

    # ---- client ----------------------------------------------------------
    def send(self, line: str) -> None:
        assert self.proc and self.proc.stdin
        self.log("stdin", line)
        self.proc.stdin.write(line + "\n")
        self.proc.stdin.flush()

    def chat(self, text: str) -> None:
        self.log("chat", text)
        self.send("chat " + text)

    def command(self, cmd: str) -> str:
        """RCON 服务端命令，返回响应文本。"""
        assert self.rcon is not None
        out = self.rcon.cmd(cmd)
        self.log("rcon", cmd, {"out": out})
        return out

    def try_command(self, cmd: str) -> str:
        try:
            return self.command(cmd)
        except Exception as e:  # pragma: no cover
            self.log("rcon_error", cmd, {"err": str(e)})
            return f"<ERROR {e}>"

    # ---- event waiters ---------------------------------------------------
    def wait_event(self, predicate, timeout: float, desc: str, since: int = 0) -> dict | None:
        """等待并返回满足 predicate 的客户端事件（从 events[since:] 起查找与监听）。"""
        deadline = time.time() + timeout
        # 先扫已有
        for ev in self.events[since:]:
            if predicate(ev):
                return ev
        while time.time() < deadline:
            try:
                ev = self.q.get(timeout=0.2)
            except queue.Empty:
                if self.proc and self.proc.poll() is not None:
                    # 进程已退出，再扫一次
                    for ev2 in self.events:
                        if predicate(ev2):
                            return ev2
                    break
                continue
            if predicate(ev):
                return ev
        self.log("timeout", desc)
        return None

    def wait_type(self, etype: str, timeout: float, since: int = 0) -> dict | None:
        return self.wait_event(lambda e: e.get("type") == etype, timeout, etype, since)

    def wait_text(self, needle: str, timeout: float, since: int = 0, types=("message",)) -> dict | None:
        def pred(e: dict) -> bool:
            if e.get("type") not in types:
                return False
            text = e.get("text") or ""
            return needle in text
        return self.wait_event(pred, timeout, f"text:{needle}", since)

    def wait_regex(self, pattern: str, timeout: float, since: int = 0, types=("message",)) -> dict | None:
        rx = re.compile(pattern)
        def pred(e: dict) -> bool:
            if e.get("type") not in types:
                return False
            return rx.search(e.get("text") or "") is not None
        return self.wait_event(pred, timeout, f"regex:{pattern}", since)

    def mark(self) -> int:
        return len(self.events)

    def since(self, mark: int) -> list[dict]:
        return self.events[mark:]

    def wait_score(self, objective: str, username: str | None = None, timeout: float = 10.0) -> int | None:
        """轮询计分板直到该玩家有数值。"""
        name = username or self.username
        deadline = time.time() + timeout
        while time.time() < deadline:
            out = self.try_command(f"scoreboard players get {name} {objective}")
            m = re.search(r"has (\d+) \[", out)
            if m:
                return int(m.group(1))
            time.sleep(0.4)
        return None
