# V4 切片 12 · 内容与成长（4.0.0-slice.12）

> 状态：**第 10 轮 A–E 五线合入（`a7fd778`）+ 实机修复（`5a9eef9`）**：C3-2 行为层/词缀/契约 10 效果、C3-3 游侠可玩闭环、C4 W1 图鉴 60、W2 解锁树 8 节点 + 觉醒/契约祭坛、W3 每日深渊 + 日晷、P0-1 多目标 `damage`/`tp` 修复 + failed-load 门禁 + `test_pack_static`、探针服重建脚本（`e2e_probe_server.py` + `rcon.py`）；C5 美术与声场、C6 测试计划两份设计稿；**全量离线 27/27 PASS**（`run_suite`）、`test_slice` PASS（README 325 项必须串）；实机 `e2e_v4` **2/2 覆盖 PASS**（failed_load PASS/0，attempt2 首领战败北）、`e2e_b4` 89/0、`e2e_b5` 105/0；**C5/C6 未实施**，P3 通关 / 三幕实机 / 真人试玩仍未验。
> 日期：2026-12-29（Asia/Shanghai）· Minecraft Java 1.20.1 · 数据包 `pack_format 15`
> 基线：`v4.0.0-slice.11`（`eb97602`，内容层与侧栏）→ 本切片 · 目标：**第 10 轮五线（C3-2 行为 / C3-3 游侠 / C4-W1 图鉴 / W2 解锁树 / W3 每日）+ P0-1 修复与门禁 + C5/C6 设计稿**
> 依据：[C3-2 行为层报告](../research/2026-12-29-c32-behavior.md)；[C3-3 游侠报告](../research/2026-12-29-c33-ranger.md)；[C4-W1 图鉴报告](../research/2026-12-29-w1-codex.md)；[C4-W2 解锁树报告](../research/2026-12-29-w2-unlock.md)；[C4-W3 每日报告](../research/2026-12-29-w3-daily.md)；[e2e_v4 稳定性报告](../research/2026-12-29-e2e-v4-stability.md)；[C5 美术与声场设计稿](../design/2026-12-29-c5-art-sound.md)；[C6 测试计划](../design/2026-12-29-c6-test-plan.md)；[PR-0 冻结规范](../design/2026-12-29-c3-c4-pr0-freeze.md)；[V4 任务板](../plans/2026-12-28-v4-taskboard.md)；[切片 11 文档](v4-slice.11.md)

## 1. 相比切片 11 的增量

| 项 | 切片 11 | 切片 12 |
|---|---|---|
| 敌人行为 | 无（Boss 二/三阶段 + 存在型精英沿用） | **33 种行为**（A1–A8 / B1–B8 / C1–C8 / D1–D9 四组，`beh/*` 64 个函数）按敌人 `behaviors` 挂到 21 种敌人；共享节拍 `#run ab_beat` |
| 契约 / 词缀 | 10 契约 / 8 词缀仅入数据，无运行时 | **10 条契约全部生效**（第 1–5 条开局可选、6–10 挂 `ab_unlock_7`，营地契约祭坛选择）；**8 种词缀入精英池**（+`split` 分裂 / `thorns` 荆棘；普通精英 1 条，契约「猎杀」+1） |
| 游侠 / 技能 | 数据就绪，动态未实装、不可达 | **可玩闭环**：4 主动技能（箭雨 / 追猎箭 / 穿云箭 / 回风）+ 4 冷却槽、`ab_shot`/`ab_bolt` 射击判定、猎印、箭矢消耗与补给、被动「远目」、14 张游侠卡与 6 件遗物动态 |
| 选职 | 无入口（`ab_class` 恒 1） | 营地两座选职石台：剑士 `(1860.5,252,2097.5)` 永远可，游侠 `(1863.5,252,2094.5)` 需 `ab_unlock_3`；`run/start` 按职业发套件 |
| 图鉴 | 侧栏占位 `x/60`、假名 | **W1**：60 条 9 页（敌 21 / 区 9 / 遗物 20 / 事件 7 / 首领 3），首见即记 **92 印记**（N5 后 152）、6 个持久字段、12 处书架入口（`codex/room/*` 12 函数 + 清场钩子） |
| 解锁树 / 祭坛 | 无 | **W2**：8 节点共 500 印记（0/15/30/50/70/90/110/135，位值 `ab_unlock_mask`）、觉醒祭坛 `(1869,252,2103)` + 契约祭坛 `(1869,252,2097)`、`ab_contract_pick` 选契约 |
| 每日 / 日晷 | 无 | **W3**：4 利（金穗/丰碑/轻盈/先手）+ 4 弊（枯水/荒芜/孤勇/迟滞）按日期哈希；首胜 +5（N7 后 +8）；评分 `act*300+stage*100+kill*10+gold/2+runmarks*20+win*500`；日晷 `(1876.5,252,2103.5)` 入口 |
| 侧栏 HUD / 触发器 | 14 行，图鉴/每日/契约数据未接入；`TRIGGERS` 22、4 个只注册未派发 | 14 行**数据全部真实接入**；`TRIGGERS` 22→**23**（+`ab_skill`），5 个触发器全部派发；`ab_codex` / `ab_unlock` / `ab_daily` / `ab_contract_pick` / `ab_skill` 接线 |
| 函数 / 谓词 / 文件 | 1,125 函数 / 159 谓词 / 1,336 构建文件；磁盘 1,380 文件 / 3,591,894 B | **1,453 函数 / 172 谓词 / 1,683 构建文件**；磁盘数据包 **1,727 文件 / 4,716,595 B**（+328 函数 / +13 谓词 / +347 文件 / +1,124,701 B） |
| 离线测试 | 20/20 PASS | **27/27 PASS**（`run_suite`）：`test_c3_data` 116、`test_c32_behavior` 296、`test_c33_ranger` 341、`test_w1_codex` 924、`test_c4_unlock` 260、`test_c4_daily` 209、`test_pack_static` 10/0（1,453 文件）、`test_lint_corpus` 270、`test_e2e_b8 --final` 280、`test_e2e_v4` 离线 210、`test_slice` PASS |
| 文本 lint | 1,256 条 / 1,605 组件 | **1,474 条**（stele 87 / narrative 1,026 / ui 361）、**2,305 组件 / 8,253 出现**，0 违规 / 0 未分类 |
| 实机 | 未重跑（沿用切片 10 的 e2e_v4 2/2 通关） | 切片 12 发布前复跑：`e2e_v4` **2/2 覆盖 PASS**（attempt1 78.2 s event→goal；attempt2 68.9 s shop→defeat_boss 但覆盖满足；failed_load PASS/0）；`e2e_b4` **89 PASS / 0**、`e2e_b5` **105 PASS / 0** |
| 切片包 | 1,383 条目 / 1,648,489 B | **1,730 条目 / 1,852,070 B**（sha256 `5a1d45be371d42b85e2d6f96ce1e2937c0e5dac2455514e7b2c28f8c1b5054de`；README 74,256 B） |
| CI | slice.11 + `test_c3_data` + `test_c4_systems` | 切片步骤切到 **slice.12**；+`test_pack_static.py`、`test_c32_behavior.py`、`test_c33_ranger.py`、`test_w1_codex.py`、`test_e2e_v4.py` 离线；注释与 `run_suite` 27 步对齐；仍全离线 |
| 文档 | `v4-slice.11.md`；C3-1 / C4 HUD / Boss P3 报告；PR-0 冻结 | +`v4-slice.12.md`；+C3-2 / C3-3 / W1 / W2 / W3 / e2e_v4 稳定性 6 份报告；+C5 / C6 两份设计稿 |

## 2. C3-2 行为层 / 词缀 / 契约（`1ee7c69`，合入 `09060ee`）

**一句话**：给 21 种敌人挂上 **33 种行为**（`beh/*` 64 个函数），把 8 种词缀（含分裂/荆棘）接进精英池，并把 10 条契约做成开局/阶段钩子；共享 `#run ab_beat` 战斗节拍。

### 2.1 行为与节拍

- **33 种行为**：A1–A8（近战/远程基础动作）、B1–B8（移动与阵型）、C1–C8（受击/血量触发）、D1–D9（特殊：召唤/蓄力/区域等）；数据在 `game.json` 敌人数组的 `behaviors` 键，生成器按 `beh/<行为>` 展开，共 **64 个 `beh/*` 函数**；挂到 21 种敌人（含 3 首领），玩家侧无新命令。
- **节拍**：`#run ab_beat` 与 Boss P3 同源（`ab_phase 1` 推进，600 归零；新局/每波开始/首领出生清零）；行为按节拍取模触发，同一拍可叠加多个行为（由各行为自身条件守卫）。
- **词缀**：旧 6 种（疾风/重甲/巨躯/狂怒/咒抗/再生）+ `split` 分裂（首次 ≤50% 生命分出 2 只小体：0.4 血 / 0.7 攻，不带词缀、不再分裂）+ `thorns` 荆棘（受伤后对 4 格内玩家反弹 2 伤，每 20 tick 一次）；精英默认 1 条，契约「猎杀」+1（不重复抽取）；首领不带随机词缀。

### 2.2 契约 10 条（全部生效）

| # | 名称 | 规则（`game.json.contracts`） | 解锁 |
|---|---|---|---|
| 1 | 薄暮 | 敌人移速 +30%，金币收益 +40% | 开局可选 |
| 2 | 丰饶 | 精英房、存在安抚与事件的遗物回报各多 1 件；敌人生命 +25% | 开局可选 |
| 3 | 贫困 | 商店不能购买；选牌改为 4 选 1 | 开局可选 |
| 4 | 猎杀 | 精英词缀 +1；印记收益 ×1.5（向上取整） | 开局可选 |
| 5 | 复苏 | 每幕一次：生命掉到三成以下自动回复 8；首领生命 +30% | 开局可选 |
| 6 | 重赏 | 战斗与精英房金币 +50%；商店价格 +50% | `ab_unlock_7` |
| 7 | 轻装 | 最大生命 −6；全部主动技能冷却 −15 tick | `ab_unlock_7` |
| 8 | 增援 | 每波每种敌人多 1 只；每波清空金币 +4 | `ab_unlock_7` |
| 9 | 偷闲 | 休整回复减半；每幕开始获得 6 金币 | `ab_unlock_7` |
| 10 | 贪利 | 每击杀 1 个敌人 +1 金币；每幕开始失去 2 生命 | `ab_unlock_7` |

- 契约在营地契约祭坛选择（见 §5），`#run ab_contract` 1–10，0＝未选；`validate_c3_data` 校验 10 条与 6–10 门控。
- 已知边界：契约「复苏」与 N6 复燃之羽的复活链路独立（两者可同局触发）；「贫困」下选牌 4 选 1 与 N4 免费重抽的交互未做专门文案。

### 2.3 测试与未验

- 分支实测：`test_c32_behavior.py` **296 PASS / 0 FAIL**（33 行为 / 64 函数 / 10 契约 / 8 词缀 / 精英词缀 / 节拍 / 契约钩子）；`test_build.py` PASS；`test_c3_data.py` **116 PASS**；`test_pack_static` 10/0。
- 未验证/未验：行为在真实 AI 下的观感与强度、分裂小体的碰撞/脱落、荆棘反伤与护甲/吸收的交互、契约 10 条的开局平衡、契约与每日/游侠词缀叠加；实机 **未单独验收**（`e2e_v4` 覆盖了部分战斗流程，但不逐条断言）。

## 3. C3-3 游侠可玩闭环（`ea12282`，合入 `4a36ee2`）

**一句话**：游侠从「数据就绪」变为**可选、可打、可成长**：4 个主动技能 + 猎印 + 箭矢经济 + 射击触发 + 14 张游侠卡/遗物动态 + 营地选职石台；游侠池 44 张可按职业抽取。

### 3.1 四个技能

| 技能 | 入口 | 冷却槽 | 基准 / 下限 | 效果（基准值） |
|---|---|---|---|---|
| 箭雨（2） | 9 号位鱼竿（`ab_use`）→ `skill/use/2` | `ab_cd` | 120 / 70 | 自身 5 格内 3 伤，耗 4 箭；卡 29 命中挂猎印 4 秒 |
| 追猎箭（3） | 射击（`ab_shot`）→ 自动锁定 12 格最近敌 | `ab_cd2` | 100 / 60 | 8 伤并挂猎印 6 秒 |
| 穿云箭（4） | 弩箭（`ab_bolt`）→ 14 格最近 2 敌 | `ab_cd3` | 160 / 120 | 各 7 伤；带猎印目标 +2；卡 29 挂猎印 4 秒 |
| 回风（5） | `/trigger ab_skill set 1`（玩家聊天可点按钮；仅游侠、仅 `ab_phase 1`）→ `skill/use/5` | `ab_cd4` | 120 / 90 | 立即 +4 箭（+2×卡 38 级，封顶 8）与速度 I 3 秒 |

- 冷却公式：基准 −（回响铃铛 10 + 风铃 8 + 轻装 15 + `card_cooldown`）→ 下限 clamp；`run/tick` 递减；冷却 UI 走 `ab_cd*` 槽位。
- 猎印：命中挂 `ab_mark` tag + 分数秒；每 20 tick 衰减，归零去 tag；同目标刷新取长；卡 29/13/16/31/37/41/42 延长或加伤；穿云对带印目标 +2。
- 箭矢：`ab_arrows` 以 `clear @s minecraft:arrow 0` 计数；箭雨耗 4；追猎/穿云不额外扣箭（射击本身耗 1）；0 箭有保底提示；回风回箭；被动「远目」波清 +4、波始 0→8；遗物 17 回风匣每波 <4 补到 8；事件 `arrows`（`ab_ev_arrows`）。
- 卡片与遗物：卡 29–42 共 14 张游侠卡动态（猎印/箭雨增伤/低血增伤/齐射/远射/回风铭文等）；遗物 11/12/13/16/17/18 动态接入；`test_c3_data` 116 项与 `test_c33_ranger` 341 项断言覆盖。

### 3.2 选职入口

- 营地两座 interaction 石台：剑士 `(1860.5,252,2097.5)` 永远可选；游侠 `(1863.5,252,2094.5)` 需 `tag=ab_unlock_3`（N3「第二枚箭袋」，30 印记），否则提示「需觉醒·第二枚箭袋（30 印记）」。
- 选职写 `ab_class`（1/2 仅两个合法值）；`/trigger` 不接收；管理员 `scoreboard players set @s ab_class 2` 兜底；`run/start` 按 `ab_class` 复制套件、发符文鱼竿、提示；游侠 `ranger/tick` 仅 `ab_class=2` 生效；旧存档默认 1。
- 与 W2 的耦合：`ab_unlock_3` 由 N3 购买写入（`unlock/buy_do`），`run/start` 的 `ab_class matches 2` 分支因此可达；`test_c4_unlock` 260 项覆盖解锁 → 选职链路。

### 3.3 测试与未验

- 分支实测：`test_c33_ranger.py` **341 PASS / 0 FAIL**；`test_c3_data.py` **116 PASS**（游侠数据/技能/kit 接线）；`test_build.py` PASS；`test_pack_static` 10/0。
- 未实机：`minecraft.used:minecraft.bow/crossbow` 的触发时机与去抖、`clear @s minecraft:arrow 0` 只统计不清除、猎印 20 tick 衰减观感、伤害/冷却体感、右键石台可达性与逐格碰撞、游侠难度与契约/每日叠加平衡；**实机未做游侠通关验收**（`e2e_v4` 为剑士流程）。

## 4. C4 W1 图鉴（`5eeae4e`，合入 `5d73bcd`）

**一句话**：60 条图鉴 9 页 + 首见即记 + 12 处书架入口 + 侧栏 `x/60` 真实计数；N5 古碑拓片把首见印记从 92 提到 152。

- **数据**：`game.json.codex` 60 条：敌人 21 / 区域 9 / 遗物 20 / 事件 7 / 首领 3；9 页容量 8/8/8/6/8/8/4/3/7，按类别顺排；页码映射：敌 1–3 页、区 4 页、遗物 5–6 页、事件 7 页、首领 8 页、总览 9 页。
- **首见即记**：首次清场/遇到对应敌人、进入区域、获得遗物、触发事件、见首领时写 `ab_codex_*` 并加印记（敌 1/2/3/2/1 分档，合计 **92**；N5「古碑拓片」后每项 +1 → **152**，`ab_unlock_5` 门控）；`ab_codex_count` 记总数；6 个持久字段 `player/tick` 补 0、`reset_scores`/`cleanup` 不清。
- **入口与展示**：旧 camp 书架 12 处 interaction（`ab_codex_int_*` 或共用 `ab_codex_int`），advancement → `codex/show`；图鉴 61 行由 `hud/codex` 生成；`codex/show` / `page` / `flip` / `close` / `room/*` 12 个函数；`ab_codex` 1–9 翻页。
- **测试与未验**：`test_w1_codex.py` **924 PASS / 0 FAIL**；`test_build.py` PASS。未实机：书架/书本/页面/点击与坐标碰撞、首见判定在真实清场/事件/遗物流程下的覆盖、图鉴 61 行翻页观感、`e2e_v4` 不逐条断言图鉴。

## 5. C4 W2 解锁树 / 觉醒祭坛 / 契约祭坛 / 选职入口（`4d9794c`，合入 `a7fd778`）

**一句话**：8 节点共 500 印记的营地觉醒树（`ab_unlock_mask`）+ 觉醒祭坛 + 契约祭坛 + 两座选职石台；解决了「游侠不可达」与「契约无入口」。

### 5.1 8 个节点

| # | 名称 | 成本 | 前置 | 效果 |
|---|---|---|---|---|
| N1 | 启程 | 0 | — | 开局金币 +4 |
| N2 | 拾荒手 | 15 | — | 主阶段清场金币 +2 |
| N3 | 第二枚箭袋 | 30 | — | 解锁游侠（写 `ab_unlock_3`） |
| N4 | 旧牌匣 | 50 | — | 每局一次免费重抽（`#run ab_free_reroll`） |
| N5 | 古碑拓片 | 70 | N2 | 图鉴首见印记 +1（92→152） |
| N6 | 复燃之羽 | 90 | N4 | 每局一次：生命 ≤25% 时复活回 8 并给吸收 II 6 秒 |
| N7 | 日晷 | 110 | N5 | 每日首胜 +5→+8；契约 6–10 解锁 |
| N8 | 回声室 | 135 | N6 | 仅购买/掩码/图鉴页（BGM 待 C5，页面标「待 C5」） |

- 成本合计 500；位值 1/2/4/8/16/32/64/128 写 `ab_unlock_mask`；`unlock/buy` 逐项报缺（已觉醒/前置/门槛：碑词 ≥8（N5）、图鉴 ≥20（N7）、图鉴 ≥30（N8）/印记不足）。
- 觉醒祭坛 `(1869,252,2103)`：`ab_unlock_int` + `unlock/show` 12 行；`ab_unlock` 1–8 购买、9 查看；`unlock/apply` 在 `run/start` 开局钩子（N1/N4/N5）。
- 契约祭坛 `(1869,252,2097)`：`contract/show` / `offer_roll` / `pick` / `chosen`；`ab_contract_pick` 0 清、1–3 候选、4–13 直选（`v-3`）；候选三槽按日期哈希确定性轮换（可离线断言），C3 侧已有非空 offer 则复用；6–10 需 `ab_unlock_7`。
- 选职石台见 §3.2；与两祭坛同批落位，坐标互不重叠（离 12 碑格点 Chebyshev ≥2，避让两处 3×3×3 air）。

### 5.2 测试与未验

- 分支实测：`test_c4_unlock.py` **260 PASS / 0 FAIL**；`test_build.py` PASS；`test_w1_codex` 924 PASS（N5 联动）；`test_c4_systems` PASS。
- 未实机：两祭坛 + 两石台 + 12 书架的右键交互、逐格碰撞、花盆/展示框可达性；`ab_unlock` 聊天点击购买闭环；印记收支与 500 节奏；N6 复活体感；N7/N8 实机；C5 留声机与隐藏 BGM（未实施）。

## 6. C4 W3 每日深渊 / 日晷（`7696125`，合入 `86e6d27`）

**一句话**：按 `#daily ab_day` 哈希出「1 契约 + 1 增益 + 1 减益」的每日局；首胜 +5（N7 后 +8），结算评分写本局最优；日晷入口在营地南墙。

- **数据**（`game.json.daily`）：4 利——金穗（金币 ×1.3）/ 丰碑（每阶段印记 +1）/ 轻盈（每阶段速度 II 60 秒）/ 先手（每阶段起手 1 张随机秘卷）；4 弊——枯水（金币 ×0.7）/ 荒芜（每阶段印记 −1，下限 0）/ 孤勇（重抽 +2 金）/ 迟滞（每阶段缓慢 I 30 秒）；`fallback_day` 20270107；7 组冻结哈希样例自检。
- **流程**：日晷 `(1876.5,252,2103.5)` interaction 或 `/trigger ab_daily set 1` 看面板（`daily/show` 8 行，带「开始每日」按钮）→ `set 2` 或点击开始（`daily/start`）；`run/start` 按 `ab_daily_on` 套用 1 契约 + 1 利 + 1 弊，写 `#daily ab_daily_pending/day`；首胜在 `run/win` 判 `ab_daily_clear` 与 `ab_daily_win`，只加一次（`+5` 或 N7 的 `+8`），更新 `ab_daily_best/bestd`。
- **评分**：`act*300 + stage*100 + kill*10 + gold_total/2 + run_marks*20 + win*500`；best 只升不降；每日与普通局隔离（`ab_daily_on` 门控；`run/cleanup` 只清 `#daily ab_daily_pending`，不碰 5 个 `ab_daily_*` 持久字段与 `#daily ab_day`）。
- **测试与未验**：`test_c4_daily.py` **209 PASS / 0 FAIL**；`test_build.py` PASS；`validate_daily` 正例 + 14 项负向。未实机：日晷右键与面板按钮、每日开始后的契约/利/弊实际生效、首胜落库、N7 联动、跨日切换（依赖本地系统日期）、连续多日与最优分、`e2e_v4` 的 allow-list 仅放行 `admin/set_day` 系列命令，未跑每日实机局。

## 7. P0-1 多目标修复 + failed-load 门禁 + 探针服重建（`09060ee`、`5a9eef9`）

**一句话**：`e2e_v4` 实机暴露 12 条 `Failed to load function`——1.20.1 的 `/damage`、`/tp`、`/data get|modify|merge entity`、`/attribute` 只接受单实体；本轮把多目标写法全部改为 `as @a[...] run … @s`，新增静态门禁与 failed-load 硬失败，并把探针服重建固化成脚本。

- **P0-1 修复**：第一批 13 处 `run damage @a[...]` → `as @a[...] run damage @s …` + 2 处 `tp` 改写；`beh/*` 的生成语法与 `attribute add @s` 等 3 处同类在 `5a9eef9` 修复；`build.py` 生成器同步修正，重生成 `pack/`。
- **`test_pack_static.py`**：不启动服务端，扫描全部 **1,453 个** pack 函数，逐行检查 R1 `damage` / R2 `tp` / R3 `data get|modify|merge entity` / R4 `attribute` 的目标选择器是否单实体（`@s/@p/@r/@n`，或 `@a/@e` 带 `limit=1`）；实测 **10 PASS / 0 FAIL / 0 违规**；已接入 `run_suite` 与 CI。
- **failed-load 门禁**：`e2e_v4.py` 的 `evaluate_result` 增加 `failed_load` gate（正则 `Failed to load function (\S+)` 逐条计 FAIL），与 `coverage` 并列；20:39 复跑 failed_load=FAIL（failed_functions=30）触发修复，`5a9eef9` 后 failed_load **PASS / 0**。
- **探针服重建**：`tools/e2e_probe_server.py`（`--check/--provision/--reset-world/--maintenance`）+ `tools/bot-e2e/rcon.py`，可从干净环境重建 Fabric 1.20.1 + Carpet 探针服并灌入世界；步骤与实机复跑记录见 [e2e_v4 稳定性报告](../research/2026-12-29-e2e-v4-stability.md) §2。
- **实机结果（`5a9eef9` 后）**：`e2e_v4` **2/2 覆盖 PASS**（attempt1 event→goal 78.2 s；attempt2 shop→defeat_boss 68.9 s，覆盖满足但首领战败北；reward/store 覆盖补足）；`e2e_b4` **89 PASS / 0**；`e2e_b5` **105 PASS / 0**；`test_e2e_v4.py` 离线 **210 PASS**（修 1 处 bot 留苹果阈值 marker：`apples <= 1 && bot.health <= 8`）；`test_e2e_b8 --final` **280 PASS**。
- **遗留**：`test_e2e_b4.py --final` / `test_e2e_b5.py --final` 离线仍 FAIL（分别 2 / 5 项：实机证据缺 b2/b3(/b4/gen_world) 回归摘要，最新实机 run 未带 `--regression`）；二者不在 CI / `run_suite`；`e2e_v4` attempt2 首领战败北 → **P3 全流程通关未验**。

## 8. C5 / C6 设计稿（仅设计，未实施）

- **C5 美术与声场**（[设计稿](../design/2026-12-29-c5-art-sound.md)，766 行）：9 段 BGM（5 基础 + 2 隐藏 + 2 首领变体）、20 个 SFX（10 既有 + 10 新增）、72 个图标（12 系统 + 60 图鉴）、40 张物品贴图 + 44 个物品模型 JSON、字体字形清单；边界：侧栏不能用资源包位图字体（计分板限制）、`default.json` 不被 1.20.1 接受、每日沿用幕音乐、N8「回声室」留声机与隐藏 BGM、音频探针 5 BGM 3,508,517 B + 10 SFX 107,966 B；**本轮未实现**（`N8` 仅购买/掩码/图鉴页占位）。
- **C6 测试计划**（[测试计划](../design/2026-12-29-c6-test-plan.md)，447 行）：G0–G6 判据、L1–L5 证据层级、E01–E20 实机覆盖矩阵、P0-1..P0-5 优先级；目标：离线唯一断言 ≥400、全量 0 FAIL、三幕实机 + TPS ≥19.5、≥3 次真人流程；硬规则「Failed to load = FAIL」已在本轮落地，其余**未开始**；证据目录规划 `tests/evidence/c6/`、`test_c6_evidence.py --final` 尚未创建。

## 9. 切片 12 包实测

- 构建快照：`5a9eef9`（HEAD，`pack/` 干净、1,727 文件 / 4,716,595 B；`resourcepack/BountyAbyssResources.zip` 20 条目 / 707,984 B）。
- `python -X utf8 projects/bounty-abyss/tools/make_slice.py --out projects/bounty-abyss/dist/bounty-abyss-v4.0.0-slice.12.zip`：
  - **1,730 条目**：datapack 1,727 + resourcepack 1 + README 1 + manifest 1
  - zip 文件 **1,852,070 B**，sha256 `5a1d45be371d42b85e2d6f96ce1e2937c0e5dac2455514e7b2c28f8c1b5054de`
  - manifest 内容字节：datapack **4,716,595 B** + readme **74,256 B** + resourcepack **707,984 B** = total **5,498,835 B**（不含 manifest；manifest 自身 935 B）
  - README 74,256 B，sha256 `4836f0ee45a59f513558de7e38acdd1d7e52108ba1c5f1e9cedac2cf6d5a0094`
  - datapack 1,727 文件 = 1,453 函数 + 172 谓词 + 55 进度 + 2 标签 + 1 `pack.mcmeta` + 10 rooms + 31 zones + 3 word_altar（构建报告 `files=1,683` 不含 44 个结构 NBT）
- `test_slice.py`：**PASS**（两次新构建字节一致、dist 切片 12 与重建字节一致、manifest 计数/摘要一致、切片 1–11 zip 未被改动、README **325 项**必须字符串全中、自定义 `--pack/--resourcepack/--out` 场景通过）。
- `dist/` 仅新增 slice.12 zip；切片 1–11 的 14 个旧 zip 字节未动（slice.11 仍为 1,648,489 B）。

## 10. 验证状态

| 判据 | 实测 | 结论 |
|---|---|---|
| 离线构建 + 计数 | `build.py`：`functions=1453 predicates=172 rooms=10 zones=31 files=1683`（`test_build.py` PASS）；磁盘数据包 1,727 文件 / 4,716,595 B | **PASS** |
| P0-1 静态门禁 | `test_pack_static.py` 10 PASS / 0 FAIL（1,453 files scanned，R1–R4 0 违规） | **PASS** |
| C3-2 行为/词缀/契约（离线） | `test_c32_behavior.py` **296 PASS / 0 FAIL**；`test_c3_data` **116 PASS** | **PASS** |
| C3-3 游侠（离线） | `test_c33_ranger.py` **341 PASS / 0 FAIL**；`test_c3_data` 116 PASS | **PASS** |
| C4 W1 图鉴（离线） | `test_w1_codex.py` **924 PASS / 0 FAIL** | **PASS** |
| C4 W2 解锁树/祭坛（离线） | `test_c4_unlock.py` **260 PASS / 0 FAIL** | **PASS** |
| C4 W3 每日/日晷（离线） | `test_c4_daily.py` **209 PASS / 0 FAIL** | **PASS** |
| 文本 lint | `[OK] texts=1474 (stele=87 narrative=1026 ui=361) violations=0 unclassified=0 problems=0 pack_components=2305`（出现 8,253）；`test_lint_corpus.py` **270 PASS** | **PASS** |
| 全量离线回归 | `.tools/round-6/run_suite.py` **27/27 PASS**（`5a9eef9` 后主会话复跑；本切片另单跑相关项：c3_data/c32/c33/w1/c4_unlock/c4_daily/pack_static/build/lint/b8 --final/e2e_v4 离线/test_slice 全过） | **PASS** |
| CI | run `52545351255`（`e2d1100`）**success**（2026-12-29 22:52）；首发 `60845ee` 两次红灯（①CI 缺 node/npm，bot 离线单测跑不了 ②`test_e2e_v4.py` §3/§8 依赖本机探针服/Java/世界目录）均已修：`8f07922`（+`setup-node`/`npm ci`/拆步）、`ce09da2`/`e2d1100`（`test_e2e_v4` 自带假环境 + `::error` 注解） | **PASS** |
| 切片 12 包 | **1,730 条目 / 1,852,070 B**，sha256 `5a1d45dc…`；`test_slice.py` PASS；README 325 项必须串全中；切片 1–11 zip 未改动 | **PASS** |
| 实机：e2e_v4 | `5a9eef9` 后 **2/2 覆盖 PASS**（attempt1 78.2 s event→goal；attempt2 68.9 s shop→defeat_boss，覆盖满足）；failed_load **PASS/0**；attempt2 首领战败北 | **PASS（覆盖）/ 通关部分未验** |
| 实机：b4 / b5 | `e2e_b4` 89 PASS / 0 FAIL；`e2e_b5` 105 PASS / 0 FAIL | **PASS** |
| 实机：b8 / b9 / b10 | B8 647、B9 48、B10 89 沿用（切片 12 未重跑） | **沿用 / 未重跑** |
| 实机：P3 通关 / 三幕 / C2 九区 | e2e_v4 只走第一幕；P3 未见通关；三幕与 C2 九区未验 | **未验证** |
| 实机：游侠 / 图鉴 / 解锁祭坛 / 契约祭坛 / 每日 / 选职 | 交互、坐标碰撞、面板、数据落库、体感均未做实机验收 | **未验证** |
| 真人观感 / 真人流程 | 未做（C6 计划 G 组未开始） | **未验证** |
| C5 / C6 | 仅设计稿；未实施 | **未实施** |
| `test_e2e_b4.py --final` / `test_e2e_b5.py --final` | 离线 FAIL 2 / FAIL 5（缺 b2/b3(/b4) 回归摘要；不在 CI / run_suite） | **未通过（遗留）** |

## 11. 改动面

- **C3-2 行为/词缀/契约**（`1ee7c69`，合入 `09060ee`）：`game.json`（敌人 `behaviors` / `affixes` +split/thorns / `contracts` 10 + 钩子）、`tools/build.py`（`beh/*` 64 函数、`ab_beat`、词缀/契约生成与钩子注入）、重生成 `pack/`；新增 `tests/test_c32_behavior.py`；`tests/test_build.py` 等计数迁移。
- **C3-3 游侠**（`ea12282`，合入 `4a36ee2`）：`game.json`（`skills` 2–5 / `classes` 游侠 kit）、`tools/build.py`（`skill/use/2..5`、`ranger/*`、`ab_shot`/`ab_bolt`、`ab_skill` trigger、`run/tick` `ab_use`、`run/start` 套件、`world/setup` 选职石台、`advancement`）、重生成 `pack/`；新增 `tests/test_c33_ranger.py`；`tests/test_c3_data.py`、`tests/test_c4_systems.py` 等迁移。
- **C4-W1 图鉴**（`5eeae4e`，合入 `5d73bcd`）：`game.json`（`codex` 60 条）、`tools/build.py`（`codex/*` 12 + `codex/room/*` 12、`hud/codex`、首见钩子、12 书架、`ab_codex` trigger 接线）、重生成 `pack/`；新增 `tests/test_w1_codex.py`；`test_c4_systems` 等迁移。
- **C4-W2 解锁树/祭坛**（`4d9794c`，合入 `a7fd778`）：`game.json`（`unlock` 8 节点）、`tools/build.py`（`unlock/*` 13、`contract/*`、`world/setup` 两祭坛 + 两石台、`advancement`、`run/start` 钩子、`run/reroll_*`、`run/revive*`、`run/tick_fighting`）、重生成 `pack/`；新增 `tests/test_c4_unlock.py`；`test_c4_systems` 迁移。
- **C4-W3 每日**（`7696125`，合入 `86e6d27`）：`game.json`（`daily` 块）、`tools/build.py`（`daily/*`、`run/start`/`run/win`/`run/cleanup` 钩子、日晷、`ab_daily` trigger 接线、`validate_daily`）、`tools/e2e_v4.py`（allow-list + `admin/set_day`）、重生成 `pack/`；新增 `tests/test_c4_daily.py`。
- **P0-1 / 门禁 / 探针服**（`09060ee`、`5a9eef9`）：`tools/build.py`（13 处 `damage` + 2 处 `tp` 改单实体；`beh` 语法与 `attribute` 修复）、`pack/` 重生成；新增 `tests/test_pack_static.py`（接入 `run_suite.py` 与 CI）、`tools/e2e_probe_server.py`、`tools/bot-e2e/rcon.py`；`tools/e2e_v4.py` 的 `failed_load` gate；`tests/test_e2e_v4.py`（bot 留苹果阈值 marker 同步为 `apples <= 1 && bot.health <= 8`，1 行）；`tools/e2e_b4.py` / `e2e_b5.py`（交互数 48→55）与实机证据 `tests/evidence/b4-*`、`b5-*`、`v4-*`；`docs/research/2026-12-29-e2e-v4-stability.md`。
- **报告 / 设计**：`docs/research/2026-12-29-c32-behavior.md`、`c33-ranger.md`、`w1-codex.md`、`w2-unlock.md`、`w3-daily.md`、`e2e-v4-stability.md`；`docs/design/2026-12-29-c5-art-sound.md`、`c6-test-plan.md`；`docs/plans/2026-12-28-v4-taskboard.md`、`daily/2026-12-29.md`（主会话维护）。
- **本切片发布**：`projects/bounty-abyss/tools/make_slice.py`（slice.12 常量 + README 模板：切片 12 新增内容、安装/操作速查、测试与验收、已知限制、文件清单/计数）、`projects/bounty-abyss/tests/test_slice.py`（slice.12 常量 + 325 项 README 必须串）、`.github/workflows/ci.yml`（slice.12 + `test_pack_static` / `test_c32_behavior` / `test_c33_ranger` / `test_w1_codex` / `test_e2e_v4` 离线 + 注释）、根 `README.md`、`projects/bounty-abyss/README.md`、`docs/versions/README.md`、`docs/versions/v4-slice.12.md`（本文）、`projects/bounty-abyss/dist/bounty-abyss-v4.0.0-slice.12.zip`。
- **未改（本切片发布）**：`pack/` 与 `game.json`（`5a9eef9` 后未再改）、`tools/build.py`、`tools/lint_corpus.py`、`docs/research/*` 正文、`docs/design/*`、旧十房 `rooms/*.nbt`、`world/setup` 内容（由各线生成）、切片 1–11 zip、旧版本文档、任务板正文；`C5/C6` 未实施。

## 12. 复现

```powershell
Set-Location D:\Workspace\Mcproj
$env:PYTHONUTF8='1'; $env:PYTHONIOENCODING='utf-8'
python -X utf8 projects\bounty-abyss\tools\build.py
python -X utf8 projects\bounty-abyss\tools\gen_world.py --check
python -X utf8 projects\bounty-abyss\tools\lint_corpus.py --quiet
python -X utf8 projects\bounty-abyss\tests\test_build.py
python -X utf8 projects\bounty-abyss\tests\test_pack_static.py
python -X utf8 projects\bounty-abyss\tests\test_c3_data.py
python -X utf8 projects\bounty-abyss\tests\test_c4_systems.py
python -X utf8 projects\bounty-abyss\tests\test_c32_behavior.py
python -X utf8 projects\bounty-abyss\tests\test_c33_ranger.py
python -X utf8 projects\bounty-abyss\tests\test_w1_codex.py
python -X utf8 projects\bounty-abyss\tests\test_c4_unlock.py
python -X utf8 projects\bounty-abyss\tests\test_c4_daily.py
python -X utf8 projects\bounty-abyss\tests\test_lint_corpus.py
python -X utf8 projects\bounty-abyss\tools\make_slice.py --out projects\bounty-abyss\dist\bounty-abyss-v4.0.0-slice.12.zip
python -X utf8 projects\bounty-abyss\tests\test_slice.py
python -X utf8 projects\bounty-abyss\tests\test_e2e_v4.py
# 全量离线 27 步：python -X utf8 .tools\round-6\run_suite.py
# 实机（需探针服 + 真实 mineflayer + RCON；重建见 e2e_v4-stability §2）：
# python -X utf8 projects\bounty-abyss\tools\e2e_probe_server.py --check
# python -X utf8 projects\bounty-abyss\tools\e2e_v4.py --attempts 2
# python -X utf8 projects\bounty-abyss\tools\e2e_b4.py ; e2e_b5.py
# C5 美术/声场、C6 测试计划：仅设计稿，未实施
```

## 13. 未验证 / 限制

- **实机（e2e_v4）**：attempt2 在首领战败北 → **P3 全流程通关未验**；只走第一幕 → 三幕实机、C2 九区实机（真实 `/place template`、开顶昼夜/天气、静水不流、TPS ≥19.5、三幕走通）仍未验；`e2e_v4` 仅断言 event/shop/reward/goal/defeat_boss 等覆盖点，不逐条验证游侠/图鉴/契约/每日。
- **游侠**：`minecraft.used:minecraft.bow/crossbow` 触发时机与去抖、`clear @s minecraft:arrow 0` 只统计不清除、猎印 20 tick 衰减观感、伤害/冷却体感、右键选职石台可达性与逐格碰撞、游侠难度与契约/每日叠加平衡；游侠通关、游侠 4 技能实机操作与 14 张卡动态均未实机验收。
- **图鉴**：12 处书架/书本/页面/点击与坐标碰撞、首见判定在真实清场/事件/遗物流程下的覆盖、61 行翻页观感；N5 首见印记 92→152 的实机落账。
- **解锁 / 祭坛 / 选职**：两祭坛 + 两石台 + 12 书架的右键交互与逐格碰撞；`ab_unlock` 聊天点击购买闭环；500 印记收支节奏；N6 复活体感；N7/N8 实机；C5 留声机/隐藏 BGM（未实施）。
- **每日 / 日晷**：日晷右键与面板按钮、开始每日后契约/利/弊实际生效、首胜落库、N7 联动、跨日切换（依赖本地系统日期）、连续多日与最优分；每日实机局未跑（`e2e_v4` 仅放行 `admin/set_day` 系列）。
- **C5 / C6**：仅设计稿；C6 的 G0–G6、E01–E20、`tests/evidence/c6/` 与 `test_c6_evidence.py --final` 未开始；C5 的 BGM/SFX/图标/贴图/模型未制作。
- **遗留**：`test_e2e_b4.py --final` / `test_e2e_b5.py --final` 离线未过（缺 b2/b3(/b4) 回归摘要；不在 CI / `run_suite`）；`e2e_probe_server.py` / `rcon.py` 仅在本机验证，未在干净机器冷启动；`U1` 幕名/Boss 名迁移仍待用户拍板。
- **沿用的未验项**：B8 647 / B9 48 / B10 89 实机记录沿用、未重跑；B10 剩余项（真人右键手感、真实战斗后读碑、桥/水/路观感、多人、整服重启）；旧十房仍只有第一幕在跑；`e2e_rcon` 末次已知记录 19 次技能冷却失败（本轮未重跑）。
- **旧内容 / 平衡**：旧十房与 C2 九区仍是两套；游侠/契约/每日/解锁数值未做真人平衡测试；真人清晰流程与观感未验收。

## 14. 发布产物

- `projects/bounty-abyss/dist/bounty-abyss-v4.0.0-slice.12.zip`：**1,730 条目**，**1,852,070 B**，sha256 `5a1d45be371d42b85e2d6f96ce1e2937c0e5dac2455514e7b2c28f8c1b5054de`
- `docs/versions/v4-slice.12.md`（本文）
- git tag `v4.0.0-slice.12`（指向收口提交：含 CI 修复与 CI 记录；门禁验证运行 `52545351255` 对应 `e2d1100`，代码与 tag 一致）
- 切片 1–11 的 zip 保留在 `projects/bounty-abyss/dist/`，不再单独发 tag；切片 11 文档见 [v4-slice.11.md](v4-slice.11.md)
