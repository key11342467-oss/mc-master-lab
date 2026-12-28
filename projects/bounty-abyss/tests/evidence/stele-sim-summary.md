# B1 战记碑仿真摘要（`stele-sim-summary.json` 的人读版）

- 命令：`python projects/bounty-abyss/tools/stele.py --simulate 200 --seed 20261229`（默认写 `tests/evidence/stele-sim-summary.json`；同 seed 复跑逐字节一致）
- 规模：200 局（victory/defeat/abandon、各类中止、事件/商店/遗物/白碑/兜底）→ 600 候选；`candidates_lint_ok 600 / 600`，violations 0，warnings 0。
- 不变量：candidates_lint_ok / chosen_covers_required / candidates_distinct / ambiguity_kinds_ge2 / deterministic 全 true；white 8，fallback 12（primary_untranslatable 9、no_covering_candidate 3）。
- chosen 字数：min 8 / max 27 / mean 17.68；桶 `{"8-10":27,"11-13":25,"14-16":25,"17-20":51,"21-25":65,"26-40":7}`。
- 主语四态（非白碑/非兜底 180 条）：有主语 102（56.7%）/ 无主语 48（26.7%）/ 矛盾主语 17（9.4%）/ 他者主语 13（7.2%）；碑龄 0 的 110 条：66/29/7/8 = 60.0/26.4/6.4/7.3%。
- 歧义类型：候选 时间 201 / 施受 159 / 评价 240；chosen 时间 75 / 施受 49 / 评价 76。
- 主材分布：death 60、boss 46、abandon 41、avoid 26、fallback 12、white 8、relic 2、altar 1、blood_spring 1、counts 1、fled 1、rest 1。
- 重复率：chosen 154/200 唯一（dup 23.0%）；候选 419/600 唯一（dup 30.2%）。
- 全文白碑样例：`此处长眠者，只是路过。` / `此处长眠者，曾在此路过。`；兜底样例：`此处长眠者，走了一半。碑只记到这里。` / `此处有过一件事。碑只记下了一半。`
- 单测：`python projects/bounty-abyss/tests/test_stele.py` → `PASS 282 / FAIL 0 / TOTAL 282`，`RESULT: PASS`，exit 0；含 `--simulate 200` 子进程断言与 evidence 一致性校验。
