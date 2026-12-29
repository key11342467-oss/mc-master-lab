# C3 Boss 三阶段（P2 65% + P3 新机制）实施报告

> 日期：2026-12-29 · 分支 `v4-boss-p3`（基线 main `ebee03e`）· 线 C / 第 9 轮并行线 C3
> 依据：`docs/design/2026-12-29-c3-content-archer.md` §6 / §8 / §9 第 4 步；`docs/design/2026-12-29-c3-c4-pr0-freeze.md` §1/§2/§6/§9（冲突以冻结稿为准）。

## 0. 结论先行

- **状态：DONE（离线全绿；实机未验证）**。数据、校验、`boss/check` 分派、`boss/p3/{id}` 入场、`boss/p3/tick` 周期机制、`#run ab_beat`、`#run ab_p3add`、测试与 pack 重建全部落地并离线验证。
- 三 Boss P3 机制均已给出可运行实现（预警 marker + 粒子/音效 + `schedule` 定时落下 + 仅打玩家的 `/damage … minecraft:generic` + 增援上限）。
- 离线：build 979 函数 / 75 谓词 / 1106 文件；`gen_world --check` PASS；`lint_corpus` 0 违规 / 0 未分类；`test_build`、`test_lint_corpus`(237 PASS)、`test_resources`、受影响 `test_*_ingame` 全 PASS。
- 未验证：实机 TPS、落点可躲性/命中率、`e2e_rcon` 45% 真实机、`e2e_v4` 通关与时长（worktree 无 node_modules/探针服）。

## 1. 成功判据 → 实测

| 判据 | 实测 | 结论 |
| --- | --- | --- |
| 3 Boss `enrage.threshold` 0.50→0.65，保留原 effects/adds/announce | `game.json` 3 处 0.65；原文案/数值未动 | PASS |
| 新增 `p3`：threshold 0.35、title/announce、adds/initial_adds、effects（201 速度 I 4s） | 3 Boss 齐备；title 为「第三阶段 · 塌墙/圣咏/碑影」；announce 按 §8 原文 | PASS |
| 阈值边界（65%→P2、35%→P3、45% 只 P2） | 阈值 101=(52,28)、201=(78,42)、301=(117,63)；`boss_phase_at` 单测 52→P2/53→P1、28→P3/29→P2、36(45%)→P2 | PASS |
| `boss/check` 条件 `0..1`；`boss/check_{id}` 两次独立判断 | `run/tick_fighting` 条件已改；每 Boss 两条独立 execute（P2 后同 tick 可续判 P3，`bphase=2` 后不再进 check） | PASS |
| `boss/p3/{id}` 入场 + `boss/p3/tick` 周期 | 3 个入场函数 + `boss/p3/tick` 分派 + `tick_{101,201,301}` + 子函数，共 23 新函数；入场设 `ab_bphase=2`、subtitle、`[首领三阶段]` tellraw、音效、一次性增援 | PASS |
| `ab_beat` / `ab_p3add` 进 `STATE_OBJECTIVES` | 已加；`load` 创建 + `add 0` 零初始化；`run/reset_scores` 归零；`boss/spawn`/`run/wave_start` 归零见 §2/§3 | PASS |
| `test_build` 新断言 | 阈值/边界/函数存在/check 文本/ab_beat/ab_p3add/三套机制关键行静态断言全 PASS | PASS |
| `lint_corpus` boss p3 分类 | PR-0 冻结稿已在 `lint_corpus.py:95` 预置 `bosses[*].p3.(title\|announce)`→narrative，本线未重排/未改；实跑新增 6 条全部归 narrative，0 违规/0 未分类 | PASS |
| 不改 `e2e_v4`/bossbar/其它数据块 | 未改 `e2e_v4.py`、未改 bossbar、未改 cards/relics/events/contracts/classes/skills/affixes/HUD/TRIGGERS/load 结构 | PASS |

## 2. `#run ab_beat`（共享战斗节拍，C3-2 复用）

- **持有/单位**：`#run ab_beat`（`STATE_OBJECTIVES`，dummy，单位=tick）。取值 1..599，第 600 个战斗 tick 归 0（`ab_beat == 0` 只出现在 600 归零那一拍）。
- **推进**：`build.py:1437–1438`，`run/tick_fighting` 最前两行：
  - `scoreboard players add #run ab_beat 1`
  - `execute if score #run ab_beat matches 600.. run scoreboard players set #run ab_beat 0`
  - 仅 `run/tick` 在 `#run ab_phase matches 1`（战斗阶段，含 Boss 战）时调用 `run/tick_fighting`，Boss 阶段同样推进；非战斗 tick 不推进。
- **归零**：
  1. 新局：`run/reset_scores`（随 `STATE_OBJECTIVES` 归零；`run/start` 调用）；
  2. 每波开始：`run/wave_start` 首行（普通波、路线波、裂缝波、Boss 轮 `boss/roll` 都经此）；
  3. 首领出生：`boss/spawn/{101,201,301}` 显式 `set 0`。
- **当前使用方式**：`boss/p3/tick_{id}` 用 `if score #run ab_beat matches N` 精确匹配节拍点；周期 `interval` 触发点 = `range(interval, 600, interval)` 加上 `0`（600 归零拍），因此 100/120/200 tick 周期都整除 600，实际节拍严格等于周期（含第 6/5/3 次落在归零拍）。
- **给 C3-2 的说明**：行为可复用同一目标，建议同样用 `matches <beat>` 匹配（本线未给每怪错峰偏移）；`ab_beat` 在波始/首领出生归零，Boss P3 起始节拍不重置。

## 3. `#run ab_p3add`（P3 增援预算）

- **持有**：`#run ab_p3add`（`STATE_OBJECTIVES`，dummy，单位=只）。
- **语义**：本场 Boss 战 **P3 阶段累计召唤预算**（一次性进 P3 增援 + 周期增援都计入；P2 的 enrage adds 不计入）。**不随增援死亡递减**（不做存活实体计数，避免每 tick 扫实体）。
- **上限（`p3.add_cap`）**：101 = 4（进 P3 立即 `h_rust`×2 → 计数 2；每 200 tick 再 ×2 → 计数 4 后停）；201 = 2（每 200 tick `mag_ember`×1，2 只后停）；301 = 2（进 P3 立即 `ws_abyss`×1 → 计数 1；每 200 tick ×1 → 计数 2 后停）。
- **归零**：`boss/spawn/{id}` 显式 `set #run ab_p3add 0`；`run/reset_scores` 随 `STATE_OBJECTIVES` 归零。
- 实现见 `build.py:3616–3628`（`p3_add_fn`：条件 `..(cap-count)` 才 summon 与 `scoreboard add`），生成 `boss/p3/{id}/add`。

## 4. 三 Boss P3 机制实现（生成位置 `build.py:3604–3744`）

通用：`boss/check` 在 `tick_fighting` 每战斗 tick 由存活 Boss + `ab_bphase 0..1` 触发；`boss/p3/{id}` 设 `ab_bphase=2`、`title @s times 5 40 10`、`title @s subtitle`（`p3.title`）、`tellraw @s [首领三阶段] + p3.announce`、`playsound`（101 `entity.ravager.roar` 按 §8.1；201/301 §8 未指定，取 `entity.blaze.ambient` / `entity.wither.spawn`）。落点用 vanilla `marker`（tag `ab_p3warn` + 机制 tag）记录坐标，`schedule function` 定时落下；预警期间每战斗 tick 在 marker 处补粒子（`boss/p3/tick_{id}` 首行），落点/落下时另播粒子+音效。伤害：`damage @a[tag=ab_owner,distance=..R] <dmg> minecraft:generic`（仅玩家；`generic` 受护甲/吸收减免，符合 C3 §6 建议）。落点水平相对坐标用 `execute at @e[tag=ab_boss,limit=1]`；201/301 竖直贴地 `world.floor_y + 1 = 252`（防止烈焰君王浮空把火柱带到半空）；101 以玩家位置为准。`boss/spawn` 清 `ab_p3warn` marker；`boss/p3/{id}` 入场不清 marker（新战由 spawn 清）。

- **101 劫掠督军「塌墙」**：
  - 落石：`tick_101` 在 beat 100/200/300/400/500/0 调 `boss/p3/101/rock_warn`；`rock_warn` 在 `@a[tag=ab_owner,limit=1]` 位置 summon `ab_p3_rock` marker + 20 tick 预警粒子/音效 + `schedule rock_hit 20t`；`rock_hit` 在 marker 处 `damage … distance=..2.5 4 minecraft:generic` 并 kill marker。
  - 增援：入场 `boss/p3/101` 召 `h_rust`×2（`ab_p3add += 2`）；每 200 tick（beat 200/400/0）调 `boss/p3/101/add`（cap 4，每次 +2）。
- **201 烈焰君王「圣咏」**：
  - 火柱：`tick_201` 在 beat 100..500/0 调 `pillar_warn`（并同拍 `effect give @e[tag=ab_boss,limit=1] minecraft:speed 4 0 true`，数据 `p3.effects` 驱动）；`pillar_warn` 一次 summon 4 个 `ab_p3_pillar` marker（Boss 水平 ±5 四角、y=252）→ 同帧预警粒子/音效 → `schedule pillar_hit 24t`；`pillar_hit` 对 4 个 marker 各造成 `distance=..3 5 minecraft:generic` 后统一 kill（四落点同帧预警、同帧落下）。
  - 增援：每 200 tick 调 `boss/p3/201/add`（`mag_ember`×1，cap 2）。
- **301 深渊领主「碑影」**：
  - 落碑：`tick_301` 在 beat 120/240/360/480/0 调 `stele_cast`；`stele_cast` 以 `0t/8t/16t/24t` 调度 `stele_warn_1..4`；每个 warn 在 Boss ±7 四向（+x/-x/+z/-z，y=252）summon `ab_p3_stele`+`ab_p3_stele{k}` marker，播预警粒子/音效并 `schedule stele_hit_{k} 30t`；每个 `stele_hit_{k}` 在对应 marker 处 `distance=..3 6 minecraft:generic` 后 kill（每块预警 30 tick，落点间隔 8 tick）。
  - 增援：入场 `boss/p3/301` 召 `ws_abyss`×1（`ab_p3add += 1`，计入上限）；每 200 tick 调 `boss/p3/301/add`（×1，cap 2）。
- 阈值：`build.py:287–309` `boss_thresholds`/`boss_phase_at`；`boss/check_{id}` 生成在 `build.py:3570–3584`。浮点修正：`round(hp*threshold, 9)` 再 `floor`，否则 `180*0.35` 二进制为 62.999… 会错落成 62（应为 63）。

## 5. 改动文件

- `projects/bounty-abyss/game.json`：3 Boss `enrage.threshold` 0.65 + `p3` 块（+83/-3 行）。
- `projects/bounty-abyss/tools/build.py`：`STATE_OBJECTIVES` +`ab_beat`/`ab_p3add`；`boss_thresholds`/`boss_phase_at`；boss 校验扩展（p3 threshold/title/announce/adds/initial_adds/effects/add_cap/add_interval/机制参数）；`run/tick_fighting`（ab_beat 推进、check 条件 `0..1`、p3/tick 调用）；`run/wave_start`、`boss/spawn`、`boss/check_{id}` 分派、P3 生成（+215/-5 行）。
- `projects/bounty-abyss/pack/**`：重建；新增 `boss/p3/` 23 文件，更新 `boss/check_{101,201,301}`、`boss/spawn/{101,201,301}`、`load`、`run/{reset_scores,tick_fighting,wave_start}`。
- 测试：`tests/test_build.py`（+123 行断言）、`tests/e2e_rcon.py`（仅注释说明 45%∈P2 带、P3 未探）、计数迁移 `test_lint_corpus.py`、`test_gen_world.py`、`test_flip_ingame.py`、`test_presence_ingame.py`、`test_verb_ingame.py`、`test_word_altar_ingame.py`（956→979 函数 / 1083→1106 文件；lint 计数 1062→1068、755→761、game narrative 261→267、pack_components 1405→1412）。
- 本报告：`docs/research/2026-12-29-boss-p3-report.md`。
- **未改**：`lint_corpus.py`（p3 规则 PR-0 已预置）、`textlint.py`、`e2e_v4.py`、bot、HUD、C3-1 数据块、C4 块、TRIGGERS、bossbar、`run/reset_scores` 语义（仅两新字段随 STATE_OBJECTIVES 归零）。

## 6. 离线验证（全部 `$env:PYTHONUTF8='1'; $env:PYTHONIOENCODING='utf-8'; python -X utf8`）

| 命令 | 结果 |
| --- | --- |
| `tools/build.py` | `functions=979 predicates=75 rooms=10 zones=31 files=1106`；`--out <tmp>` 同计数 |
| `tools/gen_world.py --check` | 31/31 zones、3/3 word-altar、10 legacy rooms + 31 zones 配置 PASS |
| `tools/lint_corpus.py` / `--no-pack` | `[OK] texts=1068 (stele=87 narrative=761 ui=220) violations=0 unclassified=0 problems=0 pack_components=1412`（occurrences=5374） |
| `tests/test_build.py` | **PASS**（`BUILD: 979 functions, 75 predicates, 1106 files`） |
| `tests/test_lint_corpus.py` | **237 PASS, 0 FAIL** |
| `tests/test_resources.py` | **PASS** |
| `tests/test_gen_world.py` | **PASS** |
| `tests/test_presence_ingame.py` | **239 PASS, 0 FAIL** |
| `tests/test_verb_ingame.py` | **118 PASS, 0 FAIL** |
| `tests/test_word_altar_ingame.py` | **453 PASS, 0 FAIL** |
| `tests/test_flip_ingame.py` | **101 PASS, 0 FAIL** |
| 附加回归：`test_confirm_ingame.py` | **183 PASS, 0 FAIL** |
| 附加回归：`test_stele_ingame.py` / `test_echo_ingame.py` | **456 PASS** / **149 PASS, 0 FAIL** |

`e2e_rcon.py` 45% 断言复核（未实机）：`hit = int(bmax*0.55)`，剩余 HP：101=36、201=54、301=81；均满足 `p3_threshold < hp <= p2_threshold`（28<36≤52、42<54≤78、63<81≤117）→ 只触发 P2，`ab_bphase==1` 且 P2 adds≥1 仍成立；`e2e_rcon.py` 仅改注释、逻辑未改。`e2e_rcon`/`e2e_v4` 实机**未验证（实机待轮）**。

## 7. 风险 / 未验证 / 合并注意

- **未验证（实机待轮）**：三 Boss P3 实机各打一次（进 P3、落点可躲、增援上限、TPS≥19.5）；`e2e_rcon` 45%；`e2e_v4` 3 轮通关与时长（设计预计 +8–12 秒/局）；`minecraft:generic` 对护甲/吸收的实际交互；`schedule function … 0t/20t/…` 与 marker 实体在 1.20.1 实机的执行时序。
- **可躲性风险**：101 落石以玩家当前点预警 20 tick 半径 2.5，可走开；201 四角 ±5 半径 3 留中轴/外环；301 ±7 四向间距 8 tick。201/301 y 贴合地板（252），若 C2 模板换地面高度需同步 `world.floor_y`。未做 C2 `ab_point_p3_*` marker 替换（D11）。
- **增援口径**：`ab_p3add` 为每场累计预算不递减退还；101 P3 合计最多 4 只（含入场 2 只），若 P2 的 2 只仍存活则场上可达 6 只；若实机通关率吃紧按设计降级旋钮（101 上限 4→2、301 落碑 4→3）。
- **201/301 音效**：§8 仅规定 101 `entity.ravager.roar`；201/301 为自选 vanilla 音效（`entity.blaze.ambient`/`entity.wither.spawn`），可随实机调整。
- **合并注意**：本线仅向 `STATE_OBJECTIVES` 加 `ab_beat`/`ab_p3add`；与 C3-1/W4 合并时勿重复添加；三线各自新增函数/文本后，硬编码计数（`test_gen_world`/`test_lint_corpus`/`test_*_ingame` 的 979/1106、1068/761/1412）需主会话按合并后实测统一重算。
