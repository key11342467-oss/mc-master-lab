# -*- coding: utf-8 -*-
"""B7 实机文本探针：在真实探针服上渲染改后的游戏文案，用 mineflayer 客户端抓取
聊天 / title 事件，确认改后的文本真的从数据包走到了玩家屏幕。

覆盖（不依赖随机数，全部确定性）：
  1. 事件面板「赤泉」（原「血泉」）：标题/正文/选项（含「投入金片」）
  2. 赤泉·选项 3（离开）：结果文本「你绕开赤泉，继续前行。」
  3. 事件面板「受伤的冒险者」：改后的正文「腿上缠着浸透暗红的布条。」
  4. 事件面板「石碑低语」（原「石碑低语」正文含「低语」）：改后的正文「半埋的黑色石碑上…」
  5. 死战岔路横幅（原「血战岔路」）：title / subtitle / tellraw 三处新文案
  6. 全部新渲染消息里不出现 12 个旧词；服务端日志无函数/命令错误

用法：python tools/b7_text_probe.py（需探针服空闲；约 40 秒；跑完自动停服）
证据：tests/evidence/b7-text-probe.txt（原始日志在仓库根 .tools/b7-probe/，不入库）
"""
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ABYSS = ROOT / "projects" / "bounty-abyss"
sys.path.insert(0, str(ABYSS / "tools"))
import e2e_b2 as b2  # noqa: E402

USER = "B7ProbeBot"
b2.BOT_SCRIPT = ROOT / "tools" / "bot-e2e" / "b4_verb_bot.mjs"
b2.WORK_DIR = ROOT / ".tools" / "b7-probe"
b2.USERNAME = USER

OLD_WORDS = ["血战", "血泉", "饮血者", "血契", "锈铁弓手", "余烬刽子手",
             "血石护符", "金币磁石", "巨人心脏", "老兵遗物", "沸血潮汐", "第一滴血"]

EVIDENCE = ABYSS / "tests" / "evidence" / "b7-text-probe.txt"
RAW_DIR = ROOT / ".tools" / "b7-probe"


def main() -> int:
    ctx = b2.Ctx()
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    chunks: list[str] = []
    checks: list[tuple[str, bool, str]] = []
    transcript: list[str] = []

    def chk(cond, label: str, detail: str = "") -> bool:
        ok = bool(cond)
        checks.append((label, ok, detail))
        print(("[PASS] " if ok else "[FAIL] ") + label + ((f" — {detail}") if detail and not ok else ""), flush=True)
        return ok

    def mark() -> int:
        return len(ctx.bot_events)

    def texts(evs: list[dict]) -> list[str]:
        return [str(e.get("text", "")) for e in evs if e.get("ev") in ("message", "title", "actionbar")]

    def dump(tag: str, evs: list[dict]) -> None:
        for e in evs:
            if e.get("ev") in ("message", "title"):
                transcript.append(f"[{tag}][{e.get('ev')}] {e.get('text', '')}")

    game = json.loads((ABYSS / "game.json").read_text(encoding="utf-8"))
    ev_names = [e.get("name", "") for e in game["events"]]

    def eid(name: str) -> int:
        return ev_names.index(name) + 1

    t_start = datetime.now()
    log_path: Path | None = None
    try:
        ctx.gate()
        ctx.deploy()
        ctx.start_server("b7-text")
        log_path = ctx.server_log
        ctx.bot_start()
        ev = ctx.wait_spawn(40.0)
        chk(ev is not None, "mineflayer 客户端登录并出生", str(ev)[:160] if ev else "")
        if ev is None:
            raise RuntimeError("bot 未 spawn")
        ctx.rcon(f"tag {USER} remove ab_owner", kind="setup")
        ctx.rcon("function abyss:run/reset_scores", kind="setup")
        time.sleep(0.4)
        ctx.rcon(f"execute as {USER} run function abyss:finish/abandon", kind="cleanup")
        time.sleep(0.6)
        ctx.rcon(f"tag {USER} remove ab_owner", kind="setup")
        ctx.rcon("function abyss:run/reset_scores", kind="setup")
        time.sleep(0.4)
        ok = ctx.start_run()
        chk(ok, "真实玩家 /trigger ab_start 开局（phase=2）", f"phase={ctx.score('#run', 'ab_phase')}")
        if not ok:
            raise RuntimeError("开局失败")
        time.sleep(0.5)

        m0 = mark()

        # ---- 1. 赤泉 事件面板 ----
        m = mark()
        ctx.rcon(f"scoreboard players set #run ab_event {eid('赤泉')}", kind="setup")
        ctx.rcon(f"execute as {USER} run function abyss:event/show", kind="probe")
        time.sleep(0.9)
        evs = ctx.bot_events[m:]
        dump("赤泉 show", evs)
        t = texts(evs)
        chk(any("【赤泉】" in x for x in t), "赤泉：事件标题渲染为「【赤泉】」", " | ".join(t)[:240])
        chk(any("投入金片" in x for x in t), "赤泉：选项 2 渲染为「投入金片」", " | ".join(t)[:300])
        chk(any("饮下泉水" in x for x in t) and any("离开" in x for x in t), "赤泉：选项 1「饮下泉水」/ 选项 3「离开」渲染")
        bad = [x for x in t if any(w in x for w in OLD_WORDS)]
        chk(not bad, "赤泉面板：新渲染消息不含旧词", "；".join(bad)[:200])

        # ---- 2. 赤泉·选项 3（离开）结果 ----
        m = mark()
        ctx.rcon(f"execute as {USER} run function abyss:event/choose3", kind="probe")
        time.sleep(1.0)
        evs = ctx.bot_events[m:]
        dump("赤泉 choose3", evs)
        t = texts(evs)
        chk(any("你绕开赤泉，继续前行。" in x for x in t), "赤泉·离开：结果渲染为「你绕开赤泉，继续前行。」", " | ".join(t)[:300])
        chk(not any(any(w in x for w in OLD_WORDS) for x in t), "赤泉·离开：新渲染消息不含旧词")

        # ---- 3. 受伤的冒险者 事件面板 ----
        m = mark()
        ctx.rcon(f"scoreboard players set #run ab_event {eid('受伤的冒险者')}", kind="setup")
        ctx.rcon(f"execute as {USER} run function abyss:event/show", kind="probe")
        time.sleep(0.9)
        evs = ctx.bot_events[m:]
        dump("受伤的冒险者 show", evs)
        t = texts(evs)
        chk(any("【受伤的冒险者】" in x for x in t), "受伤的冒险者：事件标题渲染")
        chk(any("腿上缠着浸透暗红的布条。" in x for x in t), "受伤的冒险者：改写后的正文渲染", " | ".join(t)[:300])
        chk(any("救治" in x for x in t) and any("搜刮" in x for x in t), "受伤的冒险者：选项「救治」/「搜刮」渲染")
        chk(not any(any(w in x for w in OLD_WORDS) for x in t), "受伤的冒险者：新渲染消息不含旧词")

        # ---- 4. 石碑低语 事件面板 ----
        m = mark()
        ctx.rcon(f"scoreboard players set #run ab_event {eid('石碑低语')}", kind="setup")
        ctx.rcon(f"execute as {USER} run function abyss:event/show", kind="probe")
        time.sleep(0.9)
        evs = ctx.bot_events[m:]
        dump("石碑低语 show", evs)
        t = texts(evs)
        chk(any("【石碑低语】" in x for x in t), "石碑低语：事件标题渲染")
        chk(any("半埋的黑色石碑上，古文字在石面上缓缓流动。" in x for x in t), "石碑低语：改写后的正文渲染", " | ".join(t)[:300])
        chk(any("解读" in x for x in t) and any("砸碎" in x for x in t), "石碑低语：选项「解读」/「砸碎」渲染")
        chk(not any(any(w in x for w in OLD_WORDS) for x in t), "石碑低语：新渲染消息不含旧词")

        # ---- 5. 死战岔路 横幅（route/arrive_fight）----
        m = mark()
        ctx.rcon(f"execute as {USER} run function abyss:route/arrive_fight", kind="probe")
        time.sleep(1.0)
        evs = ctx.bot_events[m:]
        dump("死战岔路 arrive_fight", evs)
        t = texts(evs)
        titles = [str(e.get("text", "")) for e in evs if e.get("ev") == "title"]
        chk(any("岔路 · 死战" in x for x in t), "死战岔路：标题/聊天含「岔路 · 死战」", " | ".join(titles)[:240])
        chk(any("死战开始——清空敌人后继续前行。" in x for x in t), "死战岔路：新文案「死战开始——清空敌人后继续前行。」渲染", " | ".join(t)[:300])
        chk(not any("血战" in x for x in t), "死战岔路：渲染中无旧词「血战」")
        chk(any(e.get("ev") == "title" and "岔路 · 死战" in str(e.get("text", "")) for e in evs), "死战岔路：title 包渲染（大标题）")

        # ---- 6. 全部新消息无旧词 ----
        all_new = texts(ctx.bot_events[m0:])
        badall = [x for x in all_new if any(w in x for w in OLD_WORDS)]
        chk(not badall, "全部探针新渲染消息不含 12 个旧词", "；".join(badall)[:240])

        # ---- 7. 服务端日志干净 ----
        log = log_path.read_text(encoding="utf-8", errors="replace") if log_path and log_path.is_file() else ""
        errs = [ln.strip() for ln in log.splitlines()
                if ("Failed to load function" in ln or "Failed to execute" in ln or "Unknown or incomplete command" in ln
                    or "ERROR]" in ln or "Exception" in ln)]
        chk(not errs, "服务端日志无函数/命令错误", "；".join(errs[:4])[:300])
    except Exception as exc:  # noqa: BLE001
        chk(False, "探针执行未抛异常", f"{type(exc).__name__}: {exc}")
        print(f"[TRACE] {type(exc).__name__}: {exc}", flush=True)
    finally:
        try:
            ctx.bot_stop()
        except Exception:  # noqa: BLE001
            pass
        try:
            ctx.stop_server("stop")
        except Exception as exc:  # noqa: BLE001
            print(f"[WARN] stop_server: {exc}", flush=True)

    # ---- 落盘证据 ----
    passed = sum(1 for _, ok, _ in checks if ok)
    failed = len(checks) - passed
    rs = ctx.results  # 未用；chk 自己记
    _ = rs
    lines: list[str] = []
    lines.append("B7 文本 lint 实机探针 · evidence")
    lines.append("=" * 60)
    lines.append(f"时间：{t_start.strftime('%Y-%m-%d %H:%M:%S')} → {datetime.now().strftime('%H:%M:%S')}（Asia/Shanghai）")
    lines.append(f"判据：改后的文案（赤泉 / 受伤的冒险者 / 石碑低语 / 死战岔路）经真实服务端渲染，")
    lines.append("      mineflayer 客户端收到对应 message/title 文本；新渲染消息无旧词；服务端日志无错。")
    lines.append(f"环境：探针服 1 个 -Xmx1G（.tools/probe-server），bot={USER}（mineflayer + b4_verb_bot.mjs），")
    lines.append("      数据包 = projects/bounty-abyss/pack（B7 重建）")
    lines.append(f"结果：{passed} PASS / {failed} FAIL / {len(checks)}")
    lines.append("")
    lines.append("## 逐项断言")
    for i, (label, ok, detail) in enumerate(checks, 1):
        lines.append(f"{i:2d}. [{'PASS' if ok else 'FAIL'}] {label}" + (f" — {detail}" if detail and not ok else ""))
    lines.append("")
    lines.append("## 实机抓取到的 message / title（原样，去重保序）")
    seen: set[str] = set()
    for ln in transcript:
        if ln not in seen:
            seen.add(ln)
            lines.append(ln)
    lines.append("")
    if log_path and log_path.is_file():
        log_txt = log_path.read_text(encoding="utf-8", errors="replace")
        lines.append(f"服务端日志：{log_path.name}（{len(log_txt.splitlines())} 行）")
        done = [ln for ln in log_txt.splitlines() if "Done (" in ln]
        stop = [ln for ln in log_txt.splitlines() if "Stopping server" in ln]
        lines.append(f"- 启动：{done[0].strip() if done else '（未找到 Done）'}")
        lines.append(f"- 停服：{stop[0].strip() if stop else '（未找到 Stopping）'}")
    lines.append(f"- 客户端拿到的非聊天事件：{sorted({str(e.get('ev')) for e in ctx.bot_events})}")
    lines.append("")
    lines.append("结论：" + ("全部通过（PASS）" if failed == 0 else f"有 {failed} 项 FAIL，见上"))
    lines.append("备注：本探针只验证「改后的文本能真实渲染到客户端」；数值/机制/随机分支仍由离线测试与 B2–B6 E2E 覆盖；")
    lines.append("      随机结果文本（如「解读」的成/败两句）在离线测试里逐条断言，这里只探确定性路径。")
    EVIDENCE.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    (RAW_DIR / "bot.jsonl").write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in ctx.bot_events) + "\n", encoding="utf-8")
    (RAW_DIR / "rcon.jsonl").write_text("\n".join(ctx.rcon_log) + "\n", encoding="utf-8")

    print(f"=== B7-PROBE: {passed} PASS / {failed} FAIL / {len(checks)} -> {EVIDENCE} ===", flush=True)
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
