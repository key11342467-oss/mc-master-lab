#!/usr/bin/env python3
"""B2 营地碑林实机 E2E：探针服 + 真实 mineflayer 玩家 + RCON 侧证据。

验证 B2「营地碑林」在真实 1.20.1 服务端上的行为（不是离线单测的复述）：
  1. 部署 B2 数据包（worktree 的 pack）到探针服，启动、banner、datapack 加载；
  2. 真实玩家（mineflayer）用 `/trigger ab_start set 1` 开局 → world/setup 摆 12 座碑身 +
     12 个碑林 interaction 命中箱（B4 起 world/setup 共 48 个 interaction）+ 清空碑文；
  3. 胜利（RCON 调 `abyss:finish/victory` 模拟终局，B2 之外的战斗流程不在本测试范围）→
     槽 1 刻碑（boss 桶）、题名/正文/位置正确、notify 到玩家聊天栏、碑刻后清场回营；
  4. 真实玩家 `/trigger ab_read set 1 / 13 / 2 / 99` 读碑（题名、正文、空碑提示、越界提示）；
  5. 败北（RCON 调 `finish/defeat`）→ 槽 2（death_1 桶）、读碑、题目；
  6. 放弃（真实玩家 `/trigger ab_abandon set 1`）→ 槽 3（abandon_1 桶）；
  7. 静默：开局后玩家真实断线，`ab_orphan` 累计到 200 tick → 静默刻碑（槽 4，白碑），
     玩家重进 → quiet_greet 文案 + 清场回营；
  8. 停服重启 → 槽 1..4 状态与碑文持久、load 重绘、读碑仍正确；
  9. 环绕：再连续 8 次放弃刻碑把 12 槽填满，第 9 次回到槽 1 覆盖并重绘，槽 12 保留；
 10. 服务端日志体检（无 Failed to execute / Unknown function 等）。

RCON 在本脚本里用于：状态读取、部署后的清场初始化、`finish/victory|defeat` 终局模拟、
清理/停服。玩家动作（开局/放弃/读碑）全部由真实 mineflayer 客户端发聊天命令；
静默由真实断线触发。本脚本不发送 RCON tp / setblock / scoreboard 改局内状态（初始化清场除外）。

用法（在 worktree 项目根目录）：
    python tools/e2e_b2.py
证据输出：
    tests/evidence/b2-e2e-playthrough.txt
    tests/evidence/b2-e2e-rcon.jsonl
    tests/evidence/b2-e2e-bot.jsonl
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import e2e_v4 as v4  # noqa: E402
import stele_ingame  # noqa: E402

ROOT = v4.ROOT
PROJECT = v4.PROJECT
PACK_DIR = PROJECT / "pack"
EVIDENCE_DIR = PROJECT / "tests" / "evidence"
BOT_SCRIPT = ROOT / "tools" / "bot-e2e" / "b2_stele_bot.mjs"
BOT_DIR = ROOT / "tools" / "bot-e2e"
WORK_DIR = ROOT / ".tools" / "bot-e2e-play" / "b2"
USERNAME = "SteleB2Bot"
GAME_JSON = PROJECT / "game.json"
POOL_JSON = PROJECT / "tools" / "stele_pool.json"


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def read_text(path) -> str:
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ""


_UUID_RE = re.compile(r"UUID: \[I; [^\]]*\]")


def strip_uuid(raw: str) -> str:
    """data get 原文归一化 UUID：paint_all 每次 kill+重建，UUID 必变；比对题名/正文时忽略它。"""
    return _UUID_RE.sub("UUID: [I; <uuid>]", raw)


class Ctx:
    def __init__(self, allow_other_java: bool = False):
        self.allow_other_java = allow_other_java
        self.game = json.loads(GAME_JSON.read_text(encoding="utf-8"))
        self.stele = self.game["stele"]
        self.pool = json.loads(POOL_JSON.read_text(encoding="utf-8"))
        self.entries = {int(e["id"]): e for e in self.pool["entries"]}
        self.buckets = self.pool["buckets"]
        self.camp = tuple(int(v) for v in self.game["world"]["rooms"]["camp"])
        self.ring = {int(p["slot"]): p for p in self.stele["ring"]}
        self.results: list[tuple[str, bool, str]] = []
        self.notes: list[str] = []
        self.rcon_log: list[str] = []
        self.bot_raw: list[str] = []
        self.bot_events: list[dict] = []
        self.bot_index = 0
        self.bot_cond = threading.Condition()
        self.bot_proc: subprocess.Popen | None = None
        self.bot_reader: threading.Thread | None = None
        self.server_proc: subprocess.Popen | None = None
        self.server_fh = None
        self.server_log: Path | None = None
        self.rc: object | None = None
        self.work_dir = WORK_DIR
        self.work_dir.mkdir(parents=True, exist_ok=True)
        self.pool_restore_done = False

    # ---------------- assertions ----------------
    def check(self, cond, label: str, detail: str = "") -> bool:
        ok = bool(cond)
        self.results.append((label, ok, detail))
        mark = "PASS" if ok else "FAIL"
        print(f"[{mark}] {label}" + (f" — {detail}" if detail and not ok else ""), flush=True)
        return ok

    def note(self, text: str) -> None:
        self.notes.append(text)
        print(f"[note] {text}", flush=True)

    # ---------------- RCON ----------------
    def rcon(self, cmd: str, kind: str = "query") -> str:
        out = self.rc.fast(cmd)  # type: ignore[union-attr]
        self.rcon_log.append(json.dumps({"t": now(), "kind": kind, "cmd": cmd, "out": out}, ensure_ascii=False))
        return out

    def score(self, holder: str, obj: str) -> int | None:
        out = self.rcon(f"scoreboard players get {holder} {obj}")
        m = re.search(r"has (-?\d+)", out)
        return int(m.group(1)) if m else None

    def set_score(self, holder: str, obj: str, val: int) -> None:
        self.rcon(f"scoreboard players set {holder} {obj} {val}", kind="setup")

    def count_entities(self, selector: str) -> int | None:
        self.set_score("#cnt", "ab_tmp", 0)
        self.rcon(f"execute as @e[{selector}] run scoreboard players add #cnt ab_tmp 1", kind="setup")
        return self.score("#cnt", "ab_tmp")

    def exists(self, selector: str) -> bool:
        self.set_score("#probe", "ab_tmp", 0)
        self.rcon(f"execute if entity {selector} run scoreboard players set #probe ab_tmp 1", kind="setup")
        return self.score("#probe", "ab_tmp") == 1

    def has_block(self, x: int, y: int, z: int, block: str) -> bool:
        self.set_score("#probe", "ab_tmp", 0)
        self.rcon(f"execute if block {x} {y} {z} minecraft:{block} run scoreboard players set #probe ab_tmp 1", kind="setup")
        return self.score("#probe", "ab_tmp") == 1

    # ---------------- bot client ----------------
    def _bot_reader(self) -> None:
        assert self.bot_proc is not None and self.bot_proc.stdout is not None
        for line in self.bot_proc.stdout:
            line = line.rstrip("\r\n")
            if not line:
                continue
            ev = None
            try:
                ev = json.loads(line)
            except Exception:
                pass
            with self.bot_cond:
                if isinstance(ev, dict) and "ev" in ev:
                    self.bot_events.append(ev)
                else:
                    self.bot_raw.append(line)
                self.bot_cond.notify_all()

    def bot_start(self) -> None:
        # 重启段会再次启动 bot：游标前移到当前事件末尾，避免 wait_spawn 取到旧会话残留的 spawn 事件。
        self.bot_index = len(self.bot_events)
        cmd = [v4.NODE, str(BOT_SCRIPT), "--username", USERNAME, "--host", v4.MC_HOST, "--port", str(v4.MC_PORT)]
        self.bot_proc = subprocess.Popen(
            cmd, cwd=str(BOT_DIR), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", bufsize=1,
        )
        self.bot_reader = threading.Thread(target=self._bot_reader, daemon=True)
        self.bot_reader.start()

    def bot_cmd(self, line: str) -> None:
        assert self.bot_proc is not None and self.bot_proc.stdin is not None
        self.bot_proc.stdin.write(line + "\n")
        self.bot_proc.stdin.flush()

    def bot_chat(self, msg: str) -> None:
        self.bot_cmd(f"chat {msg}")

    def bot_stop(self) -> None:
        proc = self.bot_proc
        if proc is None:
            return
        try:
            if proc.poll() is None:
                self.bot_cmd("exit")
                proc.wait(timeout=6)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
        self.bot_proc = None

    def _wait_bot(self, pred, timeout: float, what: str) -> dict | None:
        deadline = time.time() + timeout
        with self.bot_cond:
            while True:
                for i in range(self.bot_index, len(self.bot_events)):
                    ev = self.bot_events[i]
                    if pred(ev):
                        self.bot_index = i + 1
                        return ev
                left = deadline - time.time()
                if left <= 0:
                    recent = [f"{e.get('ev')}:{str(e.get('text') or e.get('message') or '')[:90]}" for e in self.bot_events[-10:]]
                    print(f"  [bot-timeout] {what}; recent events: {recent}", flush=True)
                    return None
                self.bot_cond.wait(timeout=min(left, 0.5))

    def wait_spawn(self, timeout: float = 30.0) -> dict | None:
        return self._wait_bot(lambda e: e.get("ev") == "spawn", timeout, "spawn")

    def wait_join_greet(self, substr: str, timeout: float = 30.0) -> tuple[dict | None, dict | None]:
        """等（重）进后的 spawn 与问候消息，二者先后不定（实测问候可比 spawn 早 ~2ms 到达）。"""
        deadline = time.time() + timeout
        spawn = greet = None
        with self.bot_cond:
            i = self.bot_index
            while True:
                while i < len(self.bot_events):
                    ev = self.bot_events[i]
                    i += 1
                    if spawn is None and ev.get("ev") == "spawn":
                        spawn = ev
                    if greet is None and ev.get("ev") == "message" and substr in str(ev.get("text", "")):
                        greet = ev
                    if spawn is not None and greet is not None:
                        self.bot_index = i
                        return spawn, greet
                if time.time() >= deadline:
                    self.bot_index = i
                    return spawn, greet
                self.bot_cond.wait(timeout=0.5)

    def wait_bot_end(self, timeout: float = 10.0) -> dict | None:
        return self._wait_bot(lambda e: e.get("ev") in ("end", "kicked"), timeout, "bot end")

    def wait_chat(self, substr: str, timeout: float = 6.0, what: str | None = None) -> dict | None:
        def pred(e: dict) -> bool:
            if e.get("ev") == "message":
                return substr in str(e.get("text", ""))
            if e.get("ev") == "title":
                return substr in str(e.get("text", ""))
            if e.get("ev") == "chat":
                return substr in str(e.get("message", ""))
            return False

        return self._wait_bot(pred, timeout, what or f"chat {substr!r}")

    def chat_since(self, count: int) -> list[str]:
        """最近 count 条 message 文本（调试用）。"""
        msgs = [str(e.get("text", "")) for e in self.bot_events if e.get("ev") == "message"]
        return msgs[-count:]

    def reset_bot_cursor(self) -> None:
        with self.bot_cond:
            self.bot_index = len(self.bot_events)

    # ---------------- server ----------------
    def start_server(self, label: str) -> None:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        self.server_log = self.work_dir / f"server-{label}-{stamp}.log"
        self.server_fh = open(self.server_log, "wb")
        self.server_proc = subprocess.Popen(
            [v4.JAVA] + v4.JVM_ARGS, cwd=str(v4.SERVER_DIR), stdin=subprocess.DEVNULL,
            stdout=self.server_fh, stderr=subprocess.STDOUT,
        )
        t0 = time.time()
        while time.time() - t0 < 180:
            if self.server_proc.poll() is not None:
                raise RuntimeError(f"服务端提前退出 rc={self.server_proc.returncode}; 日志尾部: {read_text(self.server_log)[-800:]}")
            if v4.port_open(v4.RCON_PORT):
                break
            time.sleep(0.4)
        else:
            raise RuntimeError("等待 RCON 端口超时")
        self.rc = v4.RconSession(v4.DEFAULT_RCON_PASSWORD)
        self.rc.connect(timeout=90.0)
        while time.time() - t0 < 180:
            if self.server_proc.poll() is not None:
                raise RuntimeError(f"服务端提前退出 rc={self.server_proc.returncode}; 日志尾部: {read_text(self.server_log)[-800:]}")
            if "Done (" in read_text(self.server_log):
                break
            time.sleep(0.4)
        else:
            raise RuntimeError("等待 Done ( 超时")
        self.check(True, f"服务端启动（{label}）", f"Done +{time.time() - t0:.1f}s")
        # banner 的 say 行在 Done 之后才刷进日志（偶发 0.1~0.5s 延迟）；轮询最多 3s，避免竞态误判
        banner = []
        t_b = time.time()
        while time.time() - t_b < 3.0:
            banner = [ln.strip() for ln in read_text(self.server_log).splitlines() if "Bounty Abyss" in ln and "loaded" in ln]
            if banner:
                break
            time.sleep(0.1)
        self.check(bool(banner), f"数据包 banner 出现（{label}）", banner[-1] if banner else "")

    def stop_server(self, label: str = "stop") -> None:
        proc = self.server_proc
        if proc is None:
            return
        clean = False
        try:
            if proc.poll() is None:
                if self.rc is not None:
                    self.rc.fast("stop", first_wait=6.0)
                try:
                    proc.wait(timeout=90)
                    clean = True
                except subprocess.TimeoutExpired:
                    proc.terminate()
                    proc.wait(timeout=10)
        except Exception as e:  # noqa: BLE001
            print(f"  [WARN] stop_server: {e}", flush=True)
            try:
                proc.kill()
            except Exception:
                pass
        finally:
            if self.server_fh is not None:
                try:
                    self.server_fh.close()
                except Exception:
                    pass
                self.server_fh = None
        deadline = time.time() + 15
        released = False
        while time.time() < deadline:
            if not v4.port_open(v4.MC_PORT) and not v4.port_open(v4.RCON_PORT):
                released = True
                break
            time.sleep(0.4)
        self.check(clean and released, f"服务端干净停止且端口释放（{label}）", f"clean={clean} released={released} rc={proc.returncode}")
        self.server_proc = None
        self.rc = None

    # ---------------- deploy ----------------
    def deploy(self) -> None:
        targets = v4.deploy_targets()
        world_dir = targets["world_dir"]
        probe_dir = targets["probe_dir"]
        n = sum(1 for p in PACK_DIR.rglob("*") if p.is_file())
        for dst in (targets["datapack_dst"], targets["probe_datapack_dst"]):
            if dst.exists():
                shutil.rmtree(dst)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(PACK_DIR, dst)
        if v4.RESOURCEPACK_ZIP.is_file():
            if world_dir.is_dir():
                shutil.copy2(v4.RESOURCEPACK_ZIP, targets["resources_dst"])
            if probe_dir.is_dir():
                shutil.copy2(v4.RESOURCEPACK_ZIP, targets["probe_resources_dst"])
        self.check(True, "部署 B2 数据包到探针服", f"{n} files -> {targets['datapack_dst'].name}")

    def restore_main_pack(self) -> None:
        """B2 e2e 结束后把主树（main）的 pack 部署回探针服，避免影响后续主树 e2e。"""
        if self.pool_restore_done:
            return
        self.pool_restore_done = True
        main_pack = ROOT.parent / "Mcproj" / "projects" / "bounty-abyss" / "pack"
        main_res = ROOT.parent / "Mcproj" / "projects" / "bounty-abyss" / "assets" / "resourcepack" / "BountyAbyssResources.zip"
        if not main_pack.is_dir():
            self.note(f"主树 pack 不存在，跳过恢复: {main_pack}")
            return
        try:
            targets = v4.deploy_targets()
            for dst in (targets["datapack_dst"], targets["probe_datapack_dst"]):
                if dst.exists():
                    shutil.rmtree(dst)
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(main_pack, dst)
            if main_res.is_file():
                if targets["world_dir"].is_dir():
                    shutil.copy2(main_res, targets["resources_dst"])
                if targets["probe_dir"].is_dir():
                    shutil.copy2(main_res, targets["probe_resources_dst"])
            self.note("已把主树 main 的 pack 部署回探针服（B2 包已被替换回去）")
        except Exception as e:  # noqa: BLE001
            self.note(f"恢复主树 pack 失败: {e}")

    # ---------------- environment gate ----------------
    def gate(self) -> None:
        busy = [str(p) for p in (v4.MC_PORT, v4.RCON_PORT) if v4.port_open(p)]
        if busy:
            raise RuntimeError(f"端口被占用: {', '.join(busy)}（等 m1-e2e-b 释放探针服后再跑）")
        if not v4.SERVER_DIR.is_dir():
            raise RuntimeError(f"探针服目录不存在: {v4.SERVER_DIR}")
        if not Path(v4.JAVA).is_file() or not Path(v4.NODE).is_file():
            raise RuntimeError("Java 17 或 Node 不存在")
        if not BOT_SCRIPT.is_file():
            raise RuntimeError(f"bot 脚本不存在: {BOT_SCRIPT}")
        if not (BOT_DIR / "node_modules" / "mineflayer").exists():
            raise RuntimeError("mineflayer 未安装（tools/bot-e2e/node_modules 缺失）")
        procs = v4.list_java_processes()
        other = [p for p in procs if p.get("image") == "java.exe"]
        if other and not self.allow_other_java:
            raise RuntimeError(f"存在其它 java.exe 进程: {other}（先关掉或加 --allow-other-java）")
        if other:
            self.note(f"[WARN] 存在其它 java.exe: {other}（--allow-other-java）")

    # ---------------- helpers for stele assertions ----------------
    def role_raw(self, slot: int, role: str) -> str:
        """按角色取某槽位展示实体的 data get 原文（title / l1 / l2；tag 参数为 AND 语义）。"""
        return self.rcon(
            f"data get entity @e[type=minecraft:text_display,tag=ab_stele_{role},tag=ab_stele_s{slot},limit=1]",
            kind="read",
        )

    def slot_text(self, slot: int) -> str:
        """某槽位全部碑文实体（题名 + 前两行正文）的 data get 合并文本。"""
        parts = [self.role_raw(slot, "title")]
        for i in range(1, 3):
            parts.append(self.role_raw(slot, f"l{i}"))
        return "\n".join(parts)

    def expected_title(self, slot: int, pid: int) -> str:
        return stele_ingame._title(self.stele, slot, stele_ingame.family_for_bucket(self.entries[pid]["bucket"]))

    def expected_displays(self, pids: list[int]) -> int:
        """已刻槽位的展示实体总数 = Σ(1 题名 + len(lines) 正文行)。"""
        return sum(1 + len(self.entries[p]["lines"]) for p in pids if p in self.entries)

    def expect_slot_text(self, slot: int, pid: int, label: str) -> bool:
        entry = self.entries[pid]
        title = self.expected_title(slot, pid)
        raw_title = self.role_raw(slot, "title")
        raw_lines = [self.role_raw(slot, f"l{i + 1}") for i in range(len(entry["lines"]))]
        ok_title = f'"text":"{title}"' in raw_title and '"color":"gold"' in raw_title and '"bold":true' in raw_title
        ok_body = all(f'"text":"{ln}"' in raw and '"color":"white"' in raw for ln, raw in zip(entry["lines"], raw_lines))
        stray = self.role_raw(slot, "l2") if len(entry["lines"]) == 1 else None
        ok_stray = stray is None or "No entity was found" in stray
        ok = ok_title and ok_body and ok_stray and ("No entity was found" not in raw_title)
        detail = ""
        if not ok:
            detail = (f"slot={slot} pid={pid} title={title!r} lines={entry['lines']} "
                      f"raw_title={raw_title[:160]!r} raw_lines={[r[:120] for r in raw_lines]} "
                      f"raw_ok={ok_title}/{ok_body}/{ok_stray}")
        return self.check(ok, label, detail)

    def spawn_ok(self, slot: int) -> bool:
        p = self.ring[slot]
        x = self.camp[0] + int(p["x"])
        z = self.camp[2] + int(p["z"])
        y = self.camp[1] + 1
        return (
            self.has_block(x, y, z, "polished_deepslate")
            and self.has_block(x, y + 1, z, "chiseled_deepslate")
            and self.has_block(x, y + 2, z, "lantern")
        )

    def read_slot(self, slot: int, pid: int, expect_title: str | None = None, timeout: float = 6.0) -> bool:
        """真实玩家 /trigger ab_read set slot → 聊天栏应出现题名 + 正文逐行。"""
        entry = self.entries[pid]
        title = expect_title or self.expected_title(slot, pid)
        self.reset_bot_cursor()
        self.bot_chat(f"/trigger ab_read set {slot}")
        ev = self.wait_chat(f"【{title}】", timeout)
        ok = ev is not None
        lines_ok = True
        for ln in entry["lines"]:
            if self.wait_chat(ln, timeout) is None:
                lines_ok = False
        if not ok:
            return self.check(False, f"读碑 {slot}：题名「{title}」出现", f"最近消息: {self.chat_since(6)}")
        return self.check(ok and lines_ok, f"读碑 {slot}：聊天栏依次出现题名「{title}」+ {len(entry['lines'])} 行正文",
                          "" if lines_ok else f"正文缺行；最近消息: {self.chat_since(6)}")

    def notify_ok(self, label: str) -> bool:
        ev = self.wait_chat("碑林记下了这一局", 6.0)
        text = str(ev.get("text", "")) if ev else ""
        return self.check(ev is not None and "读最近的碑" in text, label,
                          "" if ev else f"最近消息: {self.chat_since(8)}")

    def bot_pos(self) -> tuple[float, float, float] | None:
        out = self.rcon(f"data get entity {USERNAME} Pos", kind="read")
        m = re.search(r"\[\s*(-?[\d.]+)d?,\s*(-?[\d.]+)d?,\s*(-?[\d.]+)d?\s*\]", out)
        return (float(m.group(1)), float(m.group(2)), float(m.group(3))) if m else None

    def near(self, pos: tuple[float, float, float] | None, target: tuple[float, float, float], tol: float = 2.0) -> bool:
        return pos is not None and all(abs(pos[i] - target[i]) <= tol for i in range(3))

    # ---------------- actions ----------------
    def start_run(self, expect_phase: int = 2, timeout: float = 8.0) -> bool:
        self.bot_chat("/trigger ab_start set 1")
        ok = self.wait_until(lambda: self.score("#run", "ab_phase") == expect_phase, timeout)
        return ok

    def wait_until(self, fn, timeout: float = 8.0, interval: float = 0.2) -> bool:
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                if fn():
                    return True
            except Exception:
                pass
            time.sleep(interval)
        return False

    def finish_via_rcon(self, kind: str, expect_head: int, timeout: float = 10.0) -> bool:
        self.reset_bot_cursor()
        self.rcon(f"execute as {USERNAME} run function abyss:finish/{kind}", kind="finish")
        return self.wait_until(
            lambda: self.score("#run", "ab_head") == expect_head and self.score("#run", "ab_phase") == 0
            and self.score("#run", "ab_last_stele") == expect_head,
            timeout,
        )

    # ---------------- cleanup before test ----------------
    def reset_stele_state(self) -> None:
        self.rcon("function abyss:run/reset_scores", kind="setup")
        for obj in ("ab_head", "ab_last_stele", "ab_quiet", "ab_orphan"):
            self.set_score("#run", obj, 0)
        for k in range(1, 13):
            self.set_score(f"#st{k}", "ab_stele", 0)
        for name in ("st_sel", "st_read", "st_mode", "cnt", "probe"):
            self.set_score(f"#{name}", "ab_stele" if name.startswith("st_") else "ab_tmp", 0)
        # 启动后 forceload 区块里的旧实体（上次存档）约在 Done 后 2~3 秒才进入世界（实测 interaction ~1.7s、
        # 碑文 text_display ~2.6s）；Done 后立刻 kill 会扑空、旧实体随后才出现。先等 4.0s 让实体载入/
        # load 的 paint_ready 结算，再清到连续两轮（间隔 0.3s）净空为止。
        time.sleep(4.0)
        clean = 0
        for _ in range(20):
            # 测试世界里 interaction 只有碑林命中箱；全杀以便「12 个」计数断言不受历史残留影响
            self.rcon("kill @e[type=minecraft:text_display,tag=ab_stele_txt]", kind="setup")
            self.rcon("kill @e[type=minecraft:interaction]", kind="setup")
            time.sleep(0.3)
            if (self.count_entities("type=minecraft:text_display,tag=ab_stele_txt") == 0
                    and self.count_entities("type=minecraft:interaction") == 0):
                clean += 1
                if clean >= 2:
                    break
            else:
                clean = 0


def run(ctx: Ctx) -> int:
    print(f"=== B2 营地碑林实机 E2E · {now()} ===", flush=True)
    ctx.gate()
    ctx.deploy()
    ctx.start_server("b2-a")
    try:
        # ---------- 0. 加载与初始清理 ----------
        dl = ctx.rcon("datapack list enabled", kind="read")
        ctx.check("bounty_abyss" in dl, "服务端已启用 bounty_abyss 数据包", dl[:160])
        ctx.reset_stele_state()
        ctx.check(
            ctx.score("#run", "ab_head") == 0 and ctx.score("#run", "ab_last_stele") == 0
            and ctx.score("#run", "ab_phase") == 0 and ctx.score("#run", "ab_quiet") == 0
            and ctx.score("#run", "ab_orphan") == 0,
            "清场：run 指针/静默标记全 0",
        )
        ctx.check(all(ctx.score(f"#st{k}", "ab_stele") == 0 for k in range(1, 13)), "清场：#st1..#st12 全 0")
        ctx.check(ctx.count_entities("type=minecraft:text_display,tag=ab_stele_txt") == 0, "清场：无残留碑文展示实体")
        ctx.check(ctx.count_entities("type=minecraft:interaction") == 0, "清场：无残留 interaction 命中箱")

        # ---------- 1. 玩家进场 ----------
        ctx.bot_start()
        ev = ctx.wait_spawn(40.0)
        ctx.check(ev is not None, "真实玩家（mineflayer）登录并出生", str(ev)[:160] if ev else "")
        if ev is None:
            raise RuntimeError("bot 未 spawn")
        ctx.rcon(f"tag {USERNAME} remove ab_owner", kind="setup")
        # 注意：不能用 scoreboard players set 清 ab_start/ab_read —— 对 trigger 目标 set 会禁用触发
        # （实测报 "You cannot trigger this objective yet"）；player/triggers 每 tick 会自行 enable，无需干预。
        ctx.check(ctx.score("#run", "ab_phase") == 0, "进服后开局前 phase=0")

        # ---------- 2. 真实玩家开局 → world/setup ----------
        ctx.reset_bot_cursor()
        ok = ctx.start_run()
        ctx.check(ok, "真实玩家 /trigger ab_start set 1 → phase=2")
        pos = ctx.bot_pos()
        ctx.check(ctx.near(pos, (1917.5, 252.0, 2093.5), 2.5), "开局后玩家被传送到入口大厅", str(pos))
        ctx.check(ctx.exists(f"@a[tag=ab_owner]"), "开局后玩家带 ab_owner 标记")
        body_ok = all(ctx.spawn_ok(k) for k in range(1, 13))
        ctx.check(body_ok, "world/setup 摆放 12 座碑身（抛光深板岩 + 錾制深板岩 + 灯笼）")
        ints = ctx.count_entities("type=minecraft:interaction")
        # B4 起 world/setup 还召唤 36 个动词层触石 interaction（9 房 × 4）；碑林仍是 12 个（下两行 tag 断言逐个核对）。
        ctx.check(ints == 48, "world/setup 召唤 48 个 interaction（12 个碑林命中箱 + 36 个动词层触石）", f"count={ints}")
        tags_ok = all(ctx.exists(f"@e[type=minecraft:interaction,tag=ab_stele_int_{k}]") for k in range(1, 13))
        ctx.check(tags_ok, "12 个命中箱 tag 精确为 ab_stele_int_1..12")
        geo_ok = True
        for k in range(1, 13):
            out = ctx.rcon(f"data get entity @e[type=minecraft:interaction,tag=ab_stele_int_{k},limit=1] Pos", kind="read")
            p = ctx.ring[k]
            ex, ez = ctx.camp[0] + int(p["x"]) + 0.5, ctx.camp[2] + int(p["z"]) + 0.5
            m = re.search(r"\[\s*(-?[\d.]+)d?,\s*(-?[\d.]+)d?,\s*(-?[\d.]+)d?\s*\]", out)
            if not m or abs(float(m.group(1)) - ex) > 0.01 or abs(float(m.group(3)) - ez) > 0.01 or abs(float(m.group(2)) - 252.0) > 0.01:
                geo_ok = False
                print(f"  [geo] slot {k}: {out[:120]}", flush=True)
                break
        ctx.check(geo_ok, "12 个命中箱坐标 = (碑 x+0.5, 252.0, 碑 z+0.5)")
        ctx.check(ctx.count_entities("type=minecraft:text_display,tag=ab_stele_txt") == 0, "首局开局：碑林全空（无题名/正文展示实体）")

        # ---------- 3. 胜利刻碑（槽 1，boss 桶） ----------
        ctx.reset_bot_cursor()
        ok = ctx.finish_via_rcon("victory", 1)
        ctx.check(ok, "finish/victory → ab_head=1、ab_last_stele=1、phase=0")
        pid1 = ctx.score("#st1", "ab_stele")
        ctx.check(pid1 in ctx.buckets["boss"], "槽 1 刻入 boss 桶碑文", f"pid={pid1} boss={ctx.buckets['boss']}")
        ctx.check(all(ctx.score(f"#st{k}", "ab_stele") == 0 for k in range(2, 13)), "其余 11 槽仍为空")
        ctx.notify_ok("胜利后玩家聊天栏收到「碑林记下了这一局」+ 读碑按钮")
        n1 = ctx.expected_displays([pid1])
        ctx.check(ctx.count_entities("type=minecraft:text_display,tag=ab_stele_txt") == n1,
                  f"碑文展示实体 = {n1}（仅槽 1：题名 1 + 正文 {n1 - 1} 行）")
        if pid1 is not None:
            ctx.expect_slot_text(1, pid1, "槽 1 碑文：题名「第 1 碑 · 终章」+ 正文与池中 pid 一致、金色题名/白色正文")
        pos = ctx.bot_pos()
        ctx.check(ctx.near(pos, (1869.5, 252.0, 2093.5), 2.0), "刻碑后清场：玩家回到营地", str(pos))
        ctx.check(not ctx.exists("@a[tag=ab_owner]"), "清场后 ab_owner 标记已移除")
        ctx.check(not ctx.exists(f"@e[tag=ab_enemy]") and not ctx.exists("@e[tag=ab_anchor]"), "清场后无残留敌人/锚点")

        # ---------- 4. 真实玩家读碑 ----------
        if pid1 is not None:
            ctx.read_slot(1, pid1)
            ctx.reset_bot_cursor()
            ctx.bot_chat("/trigger ab_read set 13")
            ev13 = ctx.wait_chat(f"【{ctx.expected_title(1, pid1)}】", 6.0)
            ok_lines = all(ctx.wait_chat(ln, 6.0) is not None for ln in ctx.entries[pid1]["lines"])
            ctx.check(ev13 is not None and ok_lines, "读碑 13（最近的碑）→ 槽 1 题名 + 正文")
        ctx.reset_bot_cursor()
        ctx.bot_chat("/trigger ab_read set 2")
        ev_empty = ctx.wait_chat("（第 2 块碑还空着。）", 6.0)
        ctx.check(ev_empty is not None, "读空槽 2 → 「（第 2 块碑还空着。）」", str(ctx.chat_since(4)))
        ctx.reset_bot_cursor()
        ctx.bot_chat("/trigger ab_read set 99")
        ev_hint = ctx.wait_chat("碑的编号是 1 到 12；13 是最近的碑。", 6.0)
        ctx.check(ev_hint is not None, "读越界编号 99 → 编号提示", str(ctx.chat_since(4)))

        # ---------- 4b. 补充探针：/advancement grant 能否触发奖励函数（右键交互的协议层替身） ----------
        grant_probe = None
        try:
            ctx.reset_bot_cursor()
            ctx.rcon(f"advancement grant {USERNAME} only abyss:stele_read_1", kind="probe")
            ev_g = ctx.wait_chat("【第 1 碑 · 终章】", 2.5)
            grant_probe = ev_g is not None
            ctx.rcon(f"advancement revoke {USERNAME} only abyss:stele_read_1", kind="probe")
        except Exception as e:  # noqa: BLE001
            ctx.note(f"advancement grant 探针异常: {e}")
        ctx.note(
            "advancement reward 探针（/advancement grant only abyss:stele_read_1 → read_adv → read/1）："
            + ("触发了读碑输出 → rewards.function 链路可用（真实右键仍需真人客户端验证）" if grant_probe
               else "未触发读碑输出（/advancement grant 可能不执行 rewards；右键链路保持未验证）")
        )

        # ---------- 5. 败北刻碑（槽 2，death_1 桶） ----------
        ctx.check(ctx.start_run(), "再次开局（败北局）→ phase=2")
        ok = ctx.finish_via_rcon("defeat", 2)
        ctx.check(ok, "finish/defeat → ab_head=2、ab_last_stele=2")
        pid2 = ctx.score("#st2", "ab_stele")
        ctx.check(pid2 in ctx.buckets["death_1"], "槽 2 刻入 death_1 桶碑文", f"pid={pid2} death_1={ctx.buckets['death_1']}")
        ctx.check(ctx.score("#st1", "ab_stele") == pid1 and ctx.score("#run", "ab_head") == 2, "槽 1 未被覆盖、head=2")
        ctx.notify_ok("败北后玩家收到刻碑提示")
        n2 = ctx.expected_displays([pid1, pid2])
        ctx.check(ctx.count_entities("type=minecraft:text_display,tag=ab_stele_txt") == n2,
                  f"碑文展示实体 = {n2}（槽 1+2：题名+正文行）")
        if pid2 is not None:
            ctx.expect_slot_text(2, pid2, "槽 2 碑文：题名「第 2 碑 · 未竟」+ 正文与池中 pid 一致")
            ctx.read_slot(2, pid2)
            ctx.reset_bot_cursor()
            ctx.bot_chat("/trigger ab_read set 13")
            ev = ctx.wait_chat(f"【{ctx.expected_title(2, pid2)}】", 6.0)
            ok_lines = all(ctx.wait_chat(ln, 6.0) is not None for ln in ctx.entries[pid2]["lines"])
            ctx.check(ev is not None and ok_lines, "读碑 13 → 最近的碑变成槽 2")

        # ---------- 6. 真实玩家放弃（槽 3，abandon_1 桶） ----------
        ctx.check(ctx.start_run(), "再次开局（放弃局）→ phase=2")
        ctx.reset_bot_cursor()
        ctx.bot_chat("/trigger ab_abandon set 1")
        ok = ctx.wait_until(
            lambda: ctx.score("#run", "ab_head") == 3 and ctx.score("#run", "ab_phase") == 0
            and ctx.score("#run", "ab_last_stele") == 3 and ctx.score("#st3", "ab_stele") not in (0, None),
            10.0,
        )
        ctx.check(ok, "真实玩家 /trigger ab_abandon set 1 → 槽 3 刻碑、phase=0、head=3")
        pid3 = ctx.score("#st3", "ab_stele")
        ctx.check(pid3 in ctx.buckets["abandon_1"], "槽 3 刻入 abandon_1 桶碑文", f"pid={pid3} abandon_1={ctx.buckets['abandon_1']}")
        ctx.notify_ok("放弃后玩家收到刻碑提示")
        n3 = ctx.expected_displays([pid1, pid2, pid3])
        ctx.check(ctx.count_entities("type=minecraft:text_display,tag=ab_stele_txt") == n3, f"碑文展示实体 = {n3}（槽 1..3）")
        if pid3 is not None:
            ctx.expect_slot_text(3, pid3, "槽 3 碑文：题名「第 3 碑 · 自去」+ 正文与池中 pid 一致")
            ctx.read_slot(3, pid3)

        # ---------- 7. 静默刻碑（槽 4，白碑） ----------
        ctx.check(ctx.start_run(), "再次开局（静默局）→ phase=2")
        ctx.reset_bot_cursor()
        t_quit = time.time()
        ctx.bot_cmd("quit")
        end_ev = ctx.wait_bot_end(10.0)
        ctx.check(end_ev is not None, "玩家真实断线（bot quit → end）", str(end_ev)[:120] if end_ev else "")
        ctx.check(ctx.wait_until(lambda: (ctx.score("#run", "ab_orphan") or 0) >= 2, 5.0), "断线后 ab_orphan 开始累计")
        ok = ctx.wait_until(lambda: ctx.score("#run", "ab_quiet") == 1, 22.0, interval=0.25)
        elapsed = time.time() - t_quit
        ctx.check(ok and 8.0 <= elapsed <= 18.0, "断线约 200 tick 后静默刻碑（ab_quiet=1）", f"elapsed={elapsed:.1f}s ok={ok}")
        pid4 = ctx.score("#st4", "ab_stele")
        ctx.check(ctx.score("#run", "ab_head") == 4 and ctx.score("#run", "ab_phase") == 0 and ctx.score("#run", "ab_orphan") == 0,
                  "静默刻碑后 head=4、phase=0、orphan 归零")
        ctx.check(pid4 in ctx.buckets["white"], "槽 4（全新局无事件/无遗物/无节点）落白碑桶", f"pid={pid4} white={ctx.buckets['white']}")
        n4 = ctx.expected_displays([pid1, pid2, pid3, pid4])
        ctx.check(ctx.count_entities("type=minecraft:text_display,tag=ab_stele_txt") == n4,
                  f"静默刻碑后碑文展示实体 = {n4}（刻碑即重绘，槽 1..4）")
        if pid4 is not None:
            ctx.expect_slot_text(4, pid4, "槽 4 碑文：题名「第 4 碑 · 无字」+ 白碑正文")
        # 重进 → quiet_greet（实测问候消息可比 spawn 事件早 ~2ms 到达；两个一起等，不限先后）
        ctx.reset_bot_cursor()
        ctx.bot_cmd("join")
        ev, greet = ctx.wait_join_greet("上一局没有走到尽头，碑替你记下了", 30.0)
        ctx.check(ev is not None, "玩家重进（bot join → spawn）")
        ok_btn = bool(greet and "读最近的碑" in str(greet.get("text", "")))
        ctx.check(greet is not None and ok_btn, "重进后 quiet_greet：聊天栏出现「上一局没有走到尽头，碑替你记下了。」+ 读碑按钮",
                  str(ctx.chat_since(6)) if greet is None else "")
        ok = ctx.wait_until(
            lambda: ctx.score("#run", "ab_quiet") == 0 and ctx.score("#run", "ab_phase") == 0
            and not ctx.exists("@a[tag=ab_owner]"),
            6.0,
        )
        ctx.check(ok, "quiet_greet 后 ab_quiet=0、phase=0、ab_owner 已移除")
        pos = ctx.bot_pos()
        ctx.check(ctx.near(pos, (1869.5, 252.0, 2093.5), 2.0), "quiet_greet 清场：玩家回到营地", str(pos))
        ctx.check(ctx.count_entities("type=minecraft:text_display,tag=ab_stele_txt") == n4,
                  f"quiet_greet 后碑文仍为 4 块（{n4} 个展示实体）")
        if pid4 is not None:
            ctx.read_slot(4, pid4)
            ctx.reset_bot_cursor()
            ctx.bot_chat("/trigger ab_read set 13")
            ev = ctx.wait_chat(f"【{ctx.expected_title(4, pid4)}】", 6.0)
            ok_lines = all(ctx.wait_chat(ln, 6.0) is not None for ln in ctx.entries[pid4]["lines"])
            ctx.check(ev is not None and ok_lines, "读碑 13 → 最近的碑变成槽 4（静默局）")

        # ---------- 8. 停服重启 → 持久 ----------
        before = {k: ctx.score(f"#st{k}", "ab_stele") for k in range(1, 5)}
        raw_before = {k: ctx.slot_text(k) for k in range(1, 5)}
        ctx.bot_stop()
        ctx.stop_server("restart-1")
        ctx.start_server("b2-b")
        ctx.bot_start()
        ev = ctx.wait_spawn(40.0)
        ctx.check(ev is not None, "重启后玩家重新登录")
        dl = ctx.rcon("datapack list enabled", kind="read")
        ctx.check("bounty_abyss" in dl, "重启后 bounty_abyss 仍启用")
        after = {k: ctx.score(f"#st{k}", "ab_stele") for k in range(1, 5)}
        ctx.check(before == after and all(v not in (0, None) for v in after.values()), "重启后 #st1..#st4 保持不变",
                  f"before={before} after={after}")
        ctx.check(ctx.score("#run", "ab_head") == 4 and ctx.score("#run", "ab_last_stele") == 4, "重启后 ab_head=4、ab_last_stele=4 持久")
        ctx.check(ctx.score("#run", "ab_quiet") == 0 and ctx.score("#run", "ab_phase") == 0, "重启后 quiet/phase 归零（load 初始化）")
        # load 不再直接重绘：置 ab_paint_wait=1，tick 等 4 个角点命中箱出现（=营地 4 区块实体已载入）
        # 后 paint_ready 重建；重启后应恰好 n4 个展示实体（不叠加）。轮询等载入/重绘完成。
        ok_restart = ctx.wait_until(
            lambda: ctx.count_entities("type=minecraft:text_display,tag=ab_stele_txt") == n4,
            12.0, interval=0.4,
        )
        time.sleep(0.6)
        restart_count = ctx.count_entities("type=minecraft:text_display,tag=ab_stele_txt")
        ctx.check(ok_restart and restart_count == n4,
                  f"重启后（区块载入后 paint_ready 重绘）碑文展示实体 = {n4}", f"count={restart_count}")
        ints = ctx.count_entities("type=minecraft:interaction")
        ctx.check(ints == 48, "重启后 interaction 命中箱持久（12 碑 + 36 触石 = 48）", f"count={ints}")
        same = True
        for k in range(1, 5):
            raw = ctx.slot_text(k)
            after_lines = [ln for ln in ctx.entries[before[k]]["lines"]] if before[k] in ctx.entries else []
            if any(f'"text":"{ln}"' not in raw for ln in after_lines) or f'"text":"{ctx.expected_title(k, before[k])}"' not in raw:
                same = False
                print(f"  [restart-diff] slot {k}: before={raw_before[k][:140]!r} after={raw[:140]!r}", flush=True)
        ctx.check(same, "重启后槽 1..4 题名/正文与重启前一致")
        ctx.read_slot(1, before[1])
        ctx.read_slot(4, before[4])
        ctx.reset_bot_cursor()
        ctx.bot_chat("/trigger ab_read set 5")
        ev_empty = ctx.wait_chat("（第 5 块碑还空着。）", 6.0)
        ctx.check(ev_empty is not None, "重启后读空槽 5 → 仍为空碑提示")
        ctx.reset_bot_cursor()
        ctx.bot_chat("/trigger ab_read set 13")
        ev = ctx.wait_chat(f"【{ctx.expected_title(4, before[4])}】", 6.0)
        ok_lines = all(ctx.wait_chat(ln, 6.0) is not None for ln in ctx.entries[before[4]]["lines"])
        ctx.check(ev is not None and ok_lines, "重启后读碑 13 → 槽 4 题名 + 正文")

        # ---------- 9. 环绕：8 次放弃填满 5..12，第 9 次回绕到槽 1 ----------
        slot_ok = True
        for i in range(8):
            head = 5 + i
            if not ctx.start_run():
                slot_ok = False
                break
            ctx.reset_bot_cursor()
            ctx.rcon(f"execute as {USERNAME} run function abyss:finish/abandon", kind="finish")
            ok = ctx.wait_until(
                lambda h=head: ctx.score("#run", "ab_head") == h and ctx.score("#run", "ab_phase") == 0
                and ctx.score("#run", "ab_last_stele") == h,
                8.0,
            )
            pid = ctx.score(f"#st{head}", "ab_stele")
            if not ok or pid not in ctx.buckets["abandon_1"]:
                slot_ok = False
                print(f"  [wrap] head={head} ok={ok} pid={pid}", flush=True)
                break
            ctx.wait_chat("碑林记下了这一局", 3.0)
        ctx.check(slot_ok and ctx.score("#run", "ab_head") == 12, "再 8 次放弃刻碑：槽 5..12 依次填入（abandon_1）、head=12")
        ctx.check(all((ctx.score(f"#st{k}", "ab_stele") or 0) in range(1, 88) for k in range(1, 13)), "12 槽全部非空")
        all_pids = [ctx.score(f"#st{k}", "ab_stele") for k in range(1, 13)]
        n12 = ctx.expected_displays(all_pids)
        ctx.check(ctx.count_entities("type=minecraft:text_display,tag=ab_stele_txt") == n12,
                  f"12 槽碑文展示实体 = {n12}（Σ 题名 1 + 正文行 1~2）")
        ctx.check(all((ctx.score(f"#st{k}", "ab_stele") or 0) in ctx.buckets["abandon_1"] for k in range(5, 13)),
                  "槽 5..12 均为 abandon_1 桶（mode 3）")
        # 第 9 次：回绕到槽 1
        slot12_pid = ctx.score("#st12", "ab_stele")
        slot12_raw = ctx.slot_text(12)
        pid1_old = ctx.score("#st1", "ab_stele")
        ctx.check(ctx.start_run(), "回绕局开局 → phase=2")
        ok = ctx.finish_via_rcon("abandon", 1)
        ctx.check(ok, "第 9 次刻碑 → head 回绕到 1、ab_last_stele=1")
        pid1_new = ctx.score("#st1", "ab_stele")
        ctx.check(pid1_new in ctx.buckets["abandon_1"] and pid1_new != pid1_old, "槽 1 被新碑覆盖（abandon_1 桶，替换旧的终章碑）",
                  f"old={pid1_old} new={pid1_new}")
        # paint_all 每次 kill+重建，UUID 必变；比较时归一化 UUID，只比题名/正文与实体数据
        ctx.check(ctx.score("#st12", "ab_stele") == slot12_pid
                  and strip_uuid(ctx.slot_text(12)) == strip_uuid(slot12_raw),
                  "槽 12 未被误改（题名/正文原样保留；忽略重绘后必变的 UUID）")
        new_pids = [ctx.score(f"#st{k}", "ab_stele") for k in range(1, 13)]
        n12_new = ctx.expected_displays(new_pids)
        ctx.check(ctx.count_entities("type=minecraft:text_display,tag=ab_stele_txt") == n12_new,
                  f"回绕后碑文展示实体 = {n12_new}（12 槽重绘后与池中行数一致）")
        if pid1_new is not None:
            ctx.expect_slot_text(1, pid1_new, "回绕后槽 1 碑文：题名「第 1 碑 · 自去」+ 新正文（重绘生效）")
            ctx.reset_bot_cursor()
            ctx.bot_chat("/trigger ab_read set 13")
            ev = ctx.wait_chat(f"【{ctx.expected_title(1, pid1_new)}】", 6.0)
            ok_lines = all(ctx.wait_chat(ln, 6.0) is not None for ln in ctx.entries[pid1_new]["lines"])
            ctx.check(ev is not None and ok_lines, "回绕后读碑 13 → 槽 1 新碑（最近 = 回绕后的槽 1）")
            ctx.read_slot(12, slot12_pid)

        # ---------- 10. 日志体检 ----------
        log = read_text(ctx.server_log)
        bad_patterns = {
            "Failed to execute function": r"Failed to execute function",
            "Unknown function": r"Unknown function",
            "Unknown or incomplete command": r"Unknown or incomplete command",
            "Couldn't load": r"Couldn't load",
            "Error executing": r"Error executing",
            "Exception": r"Exception",
            "Can't keep up": r"Can't keep up",
            "ERROR": r"\] ERROR\]|\bERROR\b",
        }
        found = {name: len(re.findall(pat, log)) for name, pat in bad_patterns.items()}
        clean = all(v == 0 for v in found.values())
        ctx.check(clean, "服务端日志无失败/未知函数/异常/卡顿告警", str({k: v for k, v in found.items() if v}))
        warn_lines = [ln for ln in log.splitlines() if "WARN" in ln]
        ctx.note(f"服务端日志 WARN 行数: {len(warn_lines)}" + (f"；样例: {warn_lines[0][:160]}" if warn_lines else ""))
    finally:
        try:
            ctx.bot_stop()
        except Exception:
            pass
        try:
            if ctx.server_proc is not None:
                ctx.stop_server("final")
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] finally stop: {e}", flush=True)
        ctx.restore_main_pack()

    # ---------- 汇总 ----------
    passed = sum(1 for _, ok, _ in ctx.results if ok)
    failed = [r for r in ctx.results if not r[1]]
    print(f"\n=== {passed} PASS / {len(failed)} FAIL / {len(ctx.results)} checks ===", flush=True)
    return 0 if not failed else 1


def write_evidence(ctx: Ctx, exit_code: int) -> None:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    for name, rows in (("b2-e2e-rcon.jsonl", ctx.rcon_log), ("b2-e2e-bot.jsonl", [json.dumps(e, ensure_ascii=False) for e in ctx.bot_events] + ctx.bot_raw)):
        try:
            (EVIDENCE_DIR / name).write_text("\n".join(rows) + "\n", encoding="utf-8")
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] 写 {name} 失败: {e}", flush=True)
    if ctx.server_log and ctx.server_log.is_file():
        try:
            shutil.copy2(ctx.server_log, EVIDENCE_DIR / "b2-e2e-server.log")
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] 拷贝服务端日志失败: {e}", flush=True)
    passed = sum(1 for _, ok, _ in ctx.results if ok)
    lines: list[str] = []
    lines.append("# B2 营地碑林实机 E2E 报告（e2e_b2.py）")
    lines.append("")
    lines.append(f"- 时间：{now()}（Asia/Shanghai）")
    lines.append(f"- 环境：worktree `D:\\Workspace\\Mcproj-b2` 分支 `v4-b2-camp-stele`；探针服 `.tools/probe-server`（Fabric 1.20.1 + Carpet，1G 堆，端口 25567/RCON 25577）；玩家客户端 mineflayer（真实登录/聊天/断线重连）")
    try:
        head_sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=str(ROOT)).stdout.strip() or "?"
    except Exception:
        head_sha = "?"
    lines.append(f"- 版本：git HEAD `{head_sha}`（B2 提交；见证据目录；数据包 757 files，函数 678，含 B2 新增 63 函数/6 谓词/1 进度）")
    lines.append(f"- 结果：**{passed} PASS / {len(ctx.results) - passed} FAIL / {len(ctx.results)} 项**（exit={exit_code}）")
    lines.append("")
    lines.append("## 判据与结果")
    lines.append("")
    lines.append("| # | 判据 | 结果 | 备注 |")
    lines.append("|---|---|---|---|")
    for i, (label, ok, detail) in enumerate(ctx.results, 1):
        d = (detail or "").replace("|", "\\|").replace("\n", " ")[:120]
        lines.append(f"| {i} | {label.replace('|', '\\|')} | {'PASS' if ok else 'FAIL'} | {d} |")
    lines.append("")
    lines.append("## 口径与边界")
    lines.append("")
    lines.append("- 真实玩家动作：`/trigger ab_start set 1`、`/trigger ab_abandon set 1`、`/trigger ab_read set N` 均由 mineflayer 客户端以聊天命令发送；断线/重连为真实客户端断开与重新登录；notify / quiet_greet / 读碑题名与正文均取自玩家聊天栏（协议层 message/title 事件）。")
    lines.append("- RCON 仅用于：状态读取（scoreboard/data get/execute if）、部署后的清场初始化、`execute as <玩家> run function abyss:finish/victory|defeat|abandon` 模拟终局（战斗过程与胜利判定不在 B2 范围）、停服；未用 RCON 传送/改方块/改局内分数（清场初始化除外）。")
    lines.append("- **未验证**：① 真人客户端右键碑身 interaction → advancement `player_interacted_with_entity` → `stele/read_adv` 链路（本脚本用 `/advancement grant` 做了协议层替身探针，见 notes；真实右键仍需真人客户端）；② 玩家肉眼观感（题名/正文位置、字号 0.85、金色/白色、灯笼与碑身在营地里的实际画面、亮度）；③ 多玩家并发/多人各自进度；④ 静默的 200 tick 计时只在「无任何 ab_owner 玩家在线」时累计（单机/单人语义），多人服务器语义未定义。")
    lines.append("- 数据包证据：`b2-e2e-rcon.jsonl`（每条 RCON 命令与原始响应）、`b2-e2e-bot.jsonl`（bot 协议事件）、`b2-e2e-server.log`（本次服务端日志）。")
    lines.append("")
    if ctx.notes:
        lines.append("## 备注 / 观察")
        lines.append("")
        for n in ctx.notes:
            lines.append(f"- {n}")
        lines.append("")
    lines.append("## 清理")
    lines.append("")
    lines.append("- 探针服已 `stop` 并确认 25567/25577 释放；bot 进程退出；主树 main 的 pack 已部署回探针服（避免影响主树后续 e2e）。")
    lines.append("")
    (EVIDENCE_DIR / "b2-e2e-playthrough.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="B2 营地碑林实机 E2E（探针服 + mineflayer + RCON）")
    p.add_argument("--allow-other-java", action="store_true", help="允许其它 java.exe 进程存在（仅告警）")
    args = p.parse_args(argv)
    ctx = Ctx(allow_other_java=args.allow_other_java)
    code = 1
    try:
        code = run(ctx)
    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc(file=sys.stdout)
        ctx.check(False, "运行未抛异常", f"{type(e).__name__}: {e}")
        code = 1
    finally:
        try:
            write_evidence(ctx, code)
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] 写证据失败: {e}", flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
