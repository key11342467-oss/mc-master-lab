#!/usr/bin/env python3
"""每日悬赏令端到端测试（本地 RCON + Carpet 假人）。

前置条件：
- Minecraft Java 1.20.1 服务端已加载本数据包；
- 已安装 Carpet Mod（提供 /player 命令）；
- 服务端开启 RCON，且密码通过 --password 或环境变量 RCON_PASSWORD 提供。

用法：
    $env:RCON_PASSWORD = "***"
    python tests/e2e_rcon.py --port 25576 --player BountyQA
"""
from __future__ import annotations

import argparse
import os
import re
import socket
import struct
import sys
import time

KILL_OBJECTIVE = {
    1: "bounty_k_zombie",
    2: "bounty_k_skel",
    3: "bounty_k_spider",
    4: "bounty_k_drowned",
    5: "bounty_k_creeper",
    6: "bounty_k_ender",
    7: "bounty_k_witch",
    8: "bounty_k_blaze",
    9: "bounty_k_wither",
    10: "bounty_k_piglin",
    11: "bounty_k_warden",
}
POINTS_BY_ID = {1: 1, 2: 1, 3: 1, 4: 1, 5: 2, 6: 2, 7: 2, 8: 2, 9: 3, 10: 3, 11: 5}
SCORE_RE = re.compile(r"has (-?\d+) \[")


class Rcon:
    def __init__(self, host: str, port: int, password: str, timeout: float = 5.0):
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(timeout)
        self.rid = 1
        self._send(3, password)
        body = self._recv_packet(5.0)
        if body is None:
            raise RuntimeError("RCON auth: no response")
        if getattr(self, "_last_rid", None) == -1:
            raise RuntimeError("RCON auth failed")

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
        self.sock.close()


class Checker:
    def __init__(self) -> None:
        self.results: list[tuple[str, bool, str]] = []

    def check(self, name: str, cond: bool, detail: str = "") -> None:
        self.results.append((name, bool(cond), detail))
        print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))

    def summary(self) -> int:
        failed = [r for r in self.results if not r[1]]
        print(f"\n{len(self.results) - len(failed)}/{len(self.results)} checks passed")
        return 1 if failed else 0


def get_score(rcon: Rcon, holder: str, objective: str) -> int:
    out = rcon.command(f"scoreboard players get {holder} {objective}")
    match = SCORE_RE.search(out)
    if match:
        return int(match.group(1))
    if "none is set" in out:
        return 0
    raise RuntimeError(f"unexpected scoreboard output for {holder}/{objective}: {out!r}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=int(os.environ.get("RCON_PORT", "25576")))
    parser.add_argument("--password", default=os.environ.get("RCON_PASSWORD", ""))
    parser.add_argument("--player", default="BountyQA")
    args = parser.parse_args()
    if not args.password:
        parser.error("RCON 密码缺失：请设置环境变量 RCON_PASSWORD 或传 --password")
    if not re.fullmatch(r"[A-Za-z0-9_]{3,16}", args.player):
        parser.error("--player 须为 3~16 位字母、数字或下划线")

    # 实测：Carpet 0.1.4.112 生成的假人名会被转成小写，而计分板持有者区分大小写，
    # 因此统一用小写名读写分数，避免查到离线残留的同名大写持有者。
    bot = args.player.lower()
    rcon = Rcon(args.host, args.port, args.password)
    checks = Checker()
    try:
        dp = rcon.command("datapack list")
        checks.check("数据包已加载", "bounty-board" in dp, dp.strip())

        # 脚本会在末尾快进全局计时，仅应在一次性测试服运行；
        # 开局把时钟归零，避免测试中途自然跨日干扰断言。
        rcon.command("scoreboard players set #clock bounty_clock 0")

        # 让脚本可重复运行：先移除旧假人，强制下次登录时重新接单。
        rcon.command(f"player {bot} kill")
        time.sleep(0.3)
        rcon.command(f"scoreboard players set {bot} bounty_day -1")
        rcon.command(f"player {bot} spawn")
        time.sleep(0.6)

        online = rcon.command("list")
        checks.check("Carpet 假人在线", bot in online, online.strip())

        gday = get_score(rcon, "#day", "bounty_gday")
        day = get_score(rcon, bot, "bounty_day")
        target = get_score(rcon, bot, "bounty_target")
        track = get_score(rcon, bot, "bounty_track")
        done = get_score(rcon, bot, "bounty_done")
        rerolled = get_score(rcon, bot, "bounty_rerolled")
        points0 = get_score(rcon, bot, "bounty_points")

        checks.check("新玩家已接到当日悬赏", day == gday and 1 <= target <= 11,
                     f"player_day={day} gday={gday} target={target}")
        checks.check("接单状态已重置", done == 0 and rerolled == 0,
                     f"done={done} rerolled={rerolled}")
        checks.check("接单时保存击杀快照", track == get_score(rcon, bot, KILL_OBJECTIVE[target]),
                     f"track={track} stat={get_score(rcon, bot, KILL_OBJECTIVE[target])}")

        # 第一次重选应生效，且额度置 1。
        rcon.command(f"execute as {bot} run trigger bounty_reroll set 1")
        time.sleep(0.5)
        rerolled = get_score(rcon, bot, "bounty_rerolled")
        target_after = get_score(rcon, bot, "bounty_target")
        checks.check("首次重选生效", rerolled == 1 and 1 <= target_after <= 11,
                     f"target={target}->{target_after} rerolled={rerolled}")
        checks.check("重选后重设击杀快照",
                     get_score(rcon, bot, "bounty_track") == get_score(rcon, bot, KILL_OBJECTIVE[target_after]))
        checks.check("重选额度已消费", get_score(rcon, bot, "bounty_reroll") == 0)

        # 第二次重选应被拒：目标不变、rerolled 仍为 1。
        rcon.command(f"execute as {bot} run trigger bounty_reroll set 1")
        time.sleep(0.5)
        checks.check("同一天第二次重选被拒绝",
                     get_score(rcon, bot, "bounty_rerolled") == 1
                     and get_score(rcon, bot, "bounty_target") == target_after,
                     f"target={get_score(rcon, bot, 'bounty_target')} rerolled={get_score(rcon, bot, 'bounty_rerolled')}")

        # 用加 1 点击杀统计的方式模拟“击杀目标”，验证 check/complete/奖励/防重复。
        kill_obj = KILL_OBJECTIVE[target_after]
        rcon.command(f"scoreboard players add {bot} {kill_obj} 1")
        time.sleep(0.5)
        done = get_score(rcon, bot, "bounty_done")
        points1 = get_score(rcon, bot, "bounty_points")
        checks.check("击杀后完成并结算", done == 1, f"done={done} kill_objective={kill_obj}")
        checks.check("奖励积分正确", points1 == points0 + POINTS_BY_ID[target_after],
                     f"points {points0}->{points1}, target={target_after}")

        # 已完成后再涨击杀数，不应重复发奖。
        rcon.command(f"scoreboard players add {bot} {kill_obj} 1")
        time.sleep(0.5)
        checks.check("完成后不重复结算",
                     get_score(rcon, bot, "bounty_points") == points1
                     and get_score(rcon, bot, "bounty_done") == 1)

        # 完成后重选应被拒。
        rcon.command(f"execute as {bot} run trigger bounty_reroll set 1")
        time.sleep(0.5)
        checks.check("完成后不能重选",
                     get_score(rcon, bot, "bounty_rerolled") == 1
                     and get_score(rcon, bot, "bounty_target") == target_after
                     and get_score(rcon, bot, "bounty_reroll") == 0)

        # 管理员跳过一天：下发新悬赏并重置完成/重选状态。
        old_points = get_score(rcon, bot, "bounty_points")
        rcon.command("function bounty:admin/skip_day")
        time.sleep(0.6)
        new_gday = get_score(rcon, "#day", "bounty_gday")
        new_target = get_score(rcon, bot, "bounty_target")
        new_track = get_score(rcon, bot, "bounty_track")
        checks.check("跨日后全局天数 +1", new_gday == gday + 1, f"gday {gday}->{new_gday}")
        checks.check("跨日后玩家自动接新悬赏",
                     get_score(rcon, bot, "bounty_day") == new_gday
                     and 1 <= new_target <= 11
                     and get_score(rcon, bot, "bounty_done") == 0
                     and get_score(rcon, bot, "bounty_rerolled") == 0,
                     f"day={get_score(rcon, bot, 'bounty_day')} target={new_target}")
        checks.check("跨日后击杀快照对齐当前统计",
                     new_track == get_score(rcon, bot, KILL_OBJECTIVE[new_target]),
                     f"track={new_track} stat={get_score(rcon, bot, KILL_OBJECTIVE[new_target])}")
        checks.check("跨日不发放额外奖励", get_score(rcon, bot, "bounty_points") == old_points,
                     f"points={old_points}")

        rcon.command(f"execute as {bot} run trigger bounty_reroll set 1")
        time.sleep(0.5)
        checks.check("跨日后重选额度恢复",
                     get_score(rcon, bot, "bounty_rerolled") == 1
                     and get_score(rcon, bot, "bounty_reroll") == 0)

        # 自然计时：把时钟拨到离 24000 tick 还差 10 tick，等待 tick 函数自行跨日。
        gday_before_natural = get_score(rcon, "#day", "bounty_gday")
        rcon.command("scoreboard players set #clock bounty_clock 23990")
        time.sleep(1.2)
        gday_after_natural = get_score(rcon, "#day", "bounty_gday")
        checks.check("自然计时到 24000 tick 自动跨日",
                     gday_after_natural == gday_before_natural + 1
                     and get_score(rcon, bot, "bounty_day") == gday_after_natural
                     and get_score(rcon, bot, "bounty_done") == 0,
                     f"gday {gday_before_natural}->{gday_after_natural}, "
                     f"player_day={get_score(rcon, bot, 'bounty_day')}")

        # 离线跨日补接：假人离线时再跳一天，重新上线应立刻领到新悬赏。
        points_before_offline = get_score(rcon, bot, "bounty_points")
        rcon.command(f"player {bot} kill")
        time.sleep(0.3)
        rcon.command("function bounty:admin/skip_day")
        time.sleep(0.3)
        gday_offline = get_score(rcon, "#day", "bounty_gday")
        rcon.command(f"player {bot} spawn")
        time.sleep(0.6)
        checks.check("离线跨日后重新上线补接新悬赏",
                     get_score(rcon, bot, "bounty_day") == gday_offline
                     and 1 <= get_score(rcon, bot, "bounty_target") <= 11
                     and get_score(rcon, bot, "bounty_done") == 0
                     and get_score(rcon, bot, "bounty_rerolled") == 0,
                     f"gday={gday_offline} player_day={get_score(rcon, bot, 'bounty_day')}")
        checks.check("离线跨日不损失积分",
                     get_score(rcon, bot, "bounty_points") == points_before_offline)
    finally:
        try:
            rcon.command(f"player {bot} kill")
        except Exception:
            pass
        rcon.close()

    return checks.summary()


if __name__ == "__main__":
    sys.exit(main())
