# V4 切片 11 · 内容层与侧栏（4.0.0-slice.11）

> 状态：**第 9 轮 A/B/C 三线合入（`88ba1b9`）：C3-1 内容层（44 卡 / 20 遗物 / 20 事件 / 10 契约 / 8 词缀 / 游侠数据 + 5 技能，静态生效）、C4 侧栏 HUD 14 行 + C4 公共注册、C3 Boss 二/三阶段（65% / 35%）；第 8 轮 PR-0 冻结落地（卡池 class 过滤 + lint 专名白名单 74 项 / 新分类）**；离线构建/lint/专项测试通过（`test_build` PASS、`test_c3_data` **127 PASS**、`test_c4_systems` PASS、`test_lint_corpus` **267 PASS**、`gen_world --check` PASS、`test_slice` PASS）；**C3-1 动态项（游侠 4 主动技能、契约效果、分裂/荆棘、箭矢消耗）、C4 侧栏 HUD、Boss 二/三阶段实机全部未验证**；C2 九区实机、B10/B8/B9 实机记录沿用，切片 11 未重跑；全量离线回归由主会话并行回归另行复核（本切片发布只跑切片相关项）。
> 日期：2026-12-29（Asia/Shanghai）· Minecraft Java 1.20.1 · 数据包 `pack_format 15`
> 基线：`v4.0.0-slice.10`（`044c2a7`，B10 实机验收 + 卷三 C2 九区模板）→ 本切片 · 目标：**第 9 轮 A/B/C 三线（C3-1 数据层 / C4 侧栏 HUD / C3 Boss 二/三阶段）+ 第 8 轮 PR-0 冻结落地**
> 依据：[C3-1 数据层报告](../research/2026-12-29-c31-data-report.md)；[C4 侧栏 HUD 报告](../research/2026-12-29-w4-hud-report.md)；[Boss 二/三阶段报告](../research/2026-12-29-boss-p3-report.md)；[PR-0 冻结规范](../design/2026-12-29-c3-c4-pr0-freeze.md)；[C3 内容/游侠设计稿](../design/2026-12-29-c3-content-archer.md)；[C4 系统设计稿](../design/2026-12-29-c4-systems.md)；[V4 任务板](../plans/2026-12-28-v4-taskboard.md)；[切片 10 文档](v4-slice.10.md)

## 1. 相比切片 10 的增量

| 项 | 切片 10 | 切片 11 |
|---|---|---|
| 秘卷 | 28 张（剑士 + 通用） | **44 张**：29–42 共 14 张游侠卡 + 43 守约 / 44 积宝 2 张中立（`class`：42 张游侠专属、2 张通用）；牌组/抽取走剑士池（`class 1`）**30 张** |
| 遗物 | 8 件（无 rarity） | **20 件**：9–20 新增 12 件并全部补 `rarity`（旧 8 件效果/文案零改）；商店/精英/奇遇遗物池扩到 20 |
| 奇遇 | 12 场 | **20 场**：13–20；`acts` 限幕、`chain_only` 链尾、`next` 链（13→14 / 15→16 / 17→18）、`arrows` 效果键；常规池 17 条 |
| 契约 / 词缀 | 无 | **10 条契约**（1–5 基础、6–10 挂 `ab_unlock_7`）、**8 种词缀**（+分裂 split / 荆棘 thorns） |
| 游侠 / 技能 | 无 | 游侠职业（class 2，解锁 30 印记、标签 `ab_unlock_3`、被动「远目」）；**5 个技能**：震荡波（余震）+ 箭雨 / 追猎箭 / 穿云箭 / 回风 |
| 侧栏 HUD | 8 行（阶段/生命/金币/印记/遗物/连杀/已触/里侧） | **14 行**（+本局、秘卷、碑词、契约、每日、图鉴；遗物改 `x/20`、碑词 `x/12`、图鉴 `x/60`）；`hud/sidebar_update` 固定调用 14 个行函数（`hud/*` 共 15 个文件）+ `ab_hud` 显示名标题；假名占位 752 |
| C4 公共注册 | 无 | 7 个本局状态进 `STATE_OBJECTIVES`；13 个持久字段进 `C4_PERSISTENT_OBJECTIVES`；`#daily` 全局 2 个；`TRIGGERS` 18→**22**（`ab_codex`/`ab_unlock`/`ab_daily`/`ab_contract_pick`，只注册未接线；`ab_skill` 仍未注册） |
| 首领战 | 单阶段切换（50%） | **二阶段 65% + 三阶段 35%**：101 塌墙落石 / 201 圣咏火柱 / 301 碑影落碑；`#run ab_beat` + `#run ab_p3add`；P3 增援 h_rust×4 / mag_ember×2 / ws_abyss×2 |
| 卡池 / lint | 全卡池；1,062 条 / 1,405 组件 | **PR-0 冻结**：`card_pools` 按 `class` 过滤（剑士 30 / 游侠 44 数据就绪）；`PROPER_NOUNS` 74 项白名单 + `contracts`/`classes`/`skills` 分类；**1,256 条 / 1,605 组件**，0 违规 / 0 未分类 |
| 函数 / 谓词 / 文件 | 956 函数 / 75 谓词 / 1,083 构建文件 | **1,125 函数 / 159 谓词 / 1,336 构建文件**（+84 谓词：`draft/` 77 + `ab_evnext`/`ab_p3add` 等；+169 函数）；磁盘数据包 **1,380 文件 / 3,591,894 B** |
| 离线测试 | 20/20 PASS | 新增 `test_c3_data.py` **127 PASS**、`test_c4_systems.py` PASS；`test_lint_corpus` **267 PASS**；`test_build` PASS（`test_confirm_ingame` 184、`test_e2e_v4` 等见分线报告，由主会话全量回归复核） |
| 实机 | B10 89 PASS / B8 647 / B9 48 沿用；`e2e_v4` 2/2 通关 | **未重跑实机 E2E**：C3-1 动态项、HUD、Boss P3 未验；C2 实机仍未验 |
| 切片包 | 1,130 条目 / 1,540,649 B | **1,383 条目 / 1,648,489 B**（sha256 `4d2c2bc710a27e027e09daa57b83eab7187ee2394aef03470d828703fb28701a`；README 55,082 B） |
| CI | slice.10 + `test_gen_world` | 切片步骤切到 **slice.11**；新增 `test_c3_data.py`、`test_c4_systems.py`；仍全离线 |
| 文档 | `v4-slice.10.md`；C2 报告 | +`v4-slice.11.md`；+C3-1 / C4 HUD / Boss P3 报告；+PR-0 冻结规范 |

## 2. 卷三 C3-1 内容层（`60809af`）

**一句话**：把 C3 的「内容层」一次做进 `game.json` 与生成器——秘卷 44、遗物 20、奇遇 20、契约 10、词缀 8、游侠职业与 5 技能——新增 `validate_c3_data`，并让能接现有注入点的静态效果先跑起来；技能/契约/分裂荆棘/箭矢等动态项留给 C3-2/C3-3。

### 2.1 数据规模

- **秘卷 44**：29–44 全部 `hunt` 类（除 43 守约 `guard`、44 积宝 `hoard`）；29–42 共 14 张游侠卡（`class=2`），43/44 中立（`class=0`）；卡 29–42 的中文名与类型见 `docs/research/2026-12-29-c31-data-report.md` §2。
- **遗物 20**：9 弦音盒 / 10 猎获袋 / 11 砺石 / 12 风铃 / 13 鹰羽 / 14 赤铜哨 / 15 铜弦匣 / 16 猎印钉 / 17 回风匣 / 18 守夜灯 / 19 悬赏令残页 / 20 备份弦；稀有度覆盖 common / rare / epic。
- **奇遇 20**：13 井台绳结（`acts [1]`，选 1 `next:14`）→ 14 井底回音（`chain_only`，`[1]`）；15 烛台余温（`[2]`，选 1 `next:16`）→ 16 铜环下的名字（`chain_only`，`[2]`）；17 白地车辙（`[3]`，选 2 `next:18`）→ 18 碑背的刻痕（`chain_only`，`[3]`）；19 无人收的灯（`[1,2,3]`）；20 池边的空舟（`[3]`，`gold:5 marks:1`）。
- **契约 10**：1 薄暮 / 2 丰饶 / 3 贫困 / 4 猎杀 / 5 复苏 / 6 重赏 / 7 轻装 / 8 增援 / 9 偷闲 / 10 贪利；6–10 `requires_tag: ab_unlock_7`；全部 `unlock_marks: 0`。
- **词缀 8**：旧 6 种 + `split` 分裂 / `thorns` 荆棘（`game.json.affixes`）。
- **游侠（class 2）**：`unlock_marks 30`、`unlock_tag ab_unlock_3`、`passive 远目`、`kit ranger`；技能 1 震荡波（余震，剑士共用）+ 2 箭雨 / 3 追猎箭 / 4 穿云箭 / 5 回风。

### 2.2 静态生效（已接入现有注入点）

- **守约**（第 15 层后受致命伤保留 1 血并给抗性/加速）、**积宝**（结算把金币 1/10 封顶 3 转入本局印记）。
- **遗物 9–20 静态/条件效果**：9/15 波始发箭 + 金币；10/17 击杀得金/箭；11 技能伤害 +；12 技能冷却 +8；14 半血以下清场回 8 血；18 首领战开场 8 点伤害吸收；19 首领战开场回 4 血、首领清场 +2 印记；20 每幕开场 6 箭 + 1 金。
- **游侠 kit**（`kit/ranger` 已接入 `run/start`）。
- **事件 13–20**：金币/生命/印记/遗物/秘卷效果；`event/roll` 先消费 `#run ab_evnext` 走链，链尾（14/16/18）不出现在常规池；常规池 17 条。
- **游侠被动的数据侧**：`classes[1].passive`（远目）仅入数据，无运行时消费者。

### 2.3 1.20.1 治疗归一化

`instant_health` 在 1.20.1 只认 4 的倍数；正数回复统一按 4 HP 粒度取整：事件 13 选 3 回 4、15 选 1 回 8、17 选 2 回 4、18 选 3 回 8、20 选 3 回 4；遗物 14 赤铜哨 `low_wave_heal.heal` 6→8。负数扣血仍走 `/damage`（-3 / -2 保留）。

### 2.4 未实装 / 不可达（明确边界）

- 游侠 4 个主动技能函数（`skill/use/2..5` 未生成；`build_skills` 跳过 `kind=ranger`）、`ab_skill` 触发器未注册、`ab_shot`/`ab_bolt` 不在 `PLAYER_CRITERIA`。
- 猎印与箭矢消耗/补给、14 张游侠卡动态效果、游侠被动「远目」、契约效果与契约选择/锁（`contracts` 无运行时消费者）、分裂/荆棘词缀函数（不进精英词缀池）。
- 选职入口缺失：`ab_class` 默认 1，仓内无 `ab_class set 2` → `kit/ranger` 与 `run/start` 的 `ab_class matches 2` 分支为死路径，游侠卡/技能/池在实机流程不可达；剑士仍可能从 20 件遗物里随机到 13/16 纯游侠件。
- B2 碑文池未扩：新事件/遗物回退白碑、`quiet_pick` 不含它们；事件 `arrows` 键只有占位（`# arrows: deferred to C3-3`）；部分装备加成（buckler/iron_bark 等）无 `applies_to`。

### 2.5 校验与测试

- `game.json`：`validate_c3_data` 接入 `test_build`；`cards=44, relics=20, events=20, contracts=10, affixes=8`。
- 分支实测：`test_build.py` PASS；`test_c3_data.py` **127 PASS / 0 FAIL**；`test_lint_corpus.py` **267 PASS**；`gen_world --check` PASS；下一局自动构建等回归项同步。报告 §7 另列测试迁移：`test_presence_ingame` 239、`test_confirm_ingame` 184、`test_flip_ingame` 101、`test_verb_ingame` 118、`test_word_altar_ingame` 453、`test_e2e_v4` 196（主会话全量复核）。

## 3. C4 侧栏 HUD 14 行 + C4 公共注册（`44e4c80`）

**一句话**：按 C4 §5，把侧栏从 8 行扩成 14 行（固定行序、固定宽度），并把 C4 需要的本局/持久字段与 4 个触发器先注册进数据层；数据采集、图鉴/解锁/每日逻辑与触发器派发留给 W1–W3。

### 3.1 14 行与函数

- 行序（`hud/sidebar_update` 固定调用）：`stage → hp → gold → marks → runmarks → deck → relics → stele → contract → daily → codex → kills → verb → confirm`；对应 14 个 `abyss:hud/*` 行函数 + 1 个 `sidebar_update`，共 **15 个文件**（`hud/*`）；行分数 15..2。标题是 `ab_hud` 计分板显示名「悬赏深渊」，不是独立行。
- 展示：阶段（`第N幕·N阶段`）、生命、金币、印记、本局印记（`本局+N`）、秘卷（牌组张数）、遗物 `x/20`、碑词 `x/12`、契约（`无` / 名称）、每日（`未开启` / 名称）、图鉴 `x/60`、连杀、已触 `x/5`、里侧 `x/2`（`confirm` 行，B5 翻面数）。
- 假名占位共 **752** 个行名（按行 9/81/201/101/101/26/21/13/11/17/61/101/6/3），保证任何进度下都有可显示文本；数据未接入时恒为 0/占位。

### 3.2 C4 公共注册

- **7 个本局状态**进 `STATE_OBJECTIVES`：`ab_daily_on`、`ab_daily_win`、`ab_daily_c`、`ab_daily_p`、`ab_daily_n`、`ab_free_reroll`、`ab_revive_used`。
- **13 个持久字段**进 `C4_PERSISTENT_OBJECTIVES`：`ab_codex_count`、`ab_codex_e`、`ab_codex_z`、`ab_codex_b`、`ab_codex_r`、`ab_codex_v`、`ab_stele_read`、`ab_unlock_mask`、`ab_daily_best`、`ab_daily_bestd`、`ab_daily_today`、`ab_daily_day`、`ab_daily_clear`（`player/tick` 提供 0 初始值；不受 `reset_scores`/`cleanup` 清零）。
- **`#daily` 全局 2 个**：`ab_day`、`ab_daily_pending`。
- **`TRIGGERS` 18→22**：+`ab_codex`、`ab_unlock`、`ab_daily`、`ab_contract_pick`（只清零 + enable，**无派发**）；`ab_skill` 仍未加入。
- 契约名/每日名优先读 `game.json`（`contracts` 现已有 10 条数据；每日块未建 → 回退冻结假名表）。

### 3.3 校验与测试

- 分支实测：`test_build.py` PASS；`test_c4_systems.py` PASS（HUD 15 函数/行序/计数、C4 注册、持久字段不被 `reset_scores` 清零等）；`test_confirm_ingame.py` 184 PASS；`test_e2e_v4.py` HUD 段通过；`test_lint_corpus.py` PASS。
- 未验证：实机 14 行 + `ab_hud` 显示名标题是否触 1.20.1 侧栏行数上限、最宽行（如 `第1幕·1阶段`、`每日 轻盈·迟滞`、`契约 贪利`）是否溢出、观感；bot 对 HUD 的正则；`e2e_v4`/`e2e_rcon` 实机复跑。

## 4. C3 Boss 二/三阶段（`bab6b90`）

**一句话**：三首领狂暴线从 50% 提前到 **65%**，并在 **35%** 进入第三阶段；P3 用「战斗节拍 + 落点预警 + 增援预算」实现三套新机制，落点伤害只打玩家（`minecraft:generic`）。

### 4.1 阈值

| 首领 | 二阶段阈值（`enrage.threshold` 0.65） | 三阶段阈值（`p3.threshold` 0.35） |
|---|---|---|
| 101 劫掠督军 | 52 | 28 |
| 201 烈焰君王 | 78 | 42 |
| 301 深渊领主 | 117 | 63 |

`#run ab_bphase` 0→1→2；P3 播报 `title` 副标题「塌墙 / 圣咏 / 碑影」。

### 4.2 三套 P3 机制

- **101 塌墙**：每 100 战斗 tick（`ab_beat` 100..500/0）在玩家当前位置落石（20 tick 预警 → 半径 2.5 内 4 伤）；进入 P3 召 `h_rust`×2，每 200 tick 再召 2（`ab_p3add` 上限 4；P2 两只仍存活时场上可达 6）。
- **201 圣咏**：每 100 tick 在 boss 四角 ±5 格（`y=252`）预警火柱（24 tick → 半径 3 内 5 伤），同拍给 boss 速度 I 4 秒；每 200 tick 召 `mag_ember`×1（上限 2）。
- **301 碑影**：每 120 tick 在 boss ±7 格四向预警落碑（30 tick → 半径 3 内 6 伤；四块以 8 tick 间隔依次预警）；进入 P3 召 `ws_abyss`×1，每 200 tick 再召 1（上限 2）。

### 4.3 节拍与预算

- `#run ab_beat`：每战斗 tick +1、600 归零（仅 `ab_phase 1` 推进）；新局/每波开始/首领出生归零。
- `#run ab_p3add`：本场 P3 累计增援预算（不随增援死亡递减），由各首领 P3 逻辑读取。
- 落点用 `marker` + `schedule` 延迟执行 `damage`；落石/火柱/落碑预警时长分别为 20/24/30 tick。

### 4.4 测试与未验

- 分支实测：`test_build.py` PASS；`test_lint_corpus.py` PASS；`test_gen_world.py` PASS。
- 未验证：三 Boss 实机进 P2/P3、落点可躲性与命中率、增援上限与场上数量、`schedule`/marker 在 1.20.1 的时序、`minecraft:generic` 与护甲/吸收交互、`e2e_rcon` 45% 断言、`e2e_v4` 3 轮通关与时长（设计预计 +8–12 秒/局）、TPS ≥19.5。

## 5. 第 8 轮 PR-0 冻结落地（`ebee03e`：`86bce1f` + `6886b2c`）

- **卡池按职业过滤**：`build.card_pools` 按 `class` 分池（通用卡进所有池、专属卡只进本职业池）；当前生成剑士池（`class_id=1`）**30 张**（旧 28 张 + 守约/积宝），游侠池 **44 张**为数据就绪（未生成/未可达）；`draft/check` 保留 class 条件双保险。
- **文本 lint**：`PROPER_NOUNS` 冻结 **74** 项专名白名单，新增 `contracts` / `classes` / `skills` 等分类；新文本全部入档，`texts=1,256`（碑文 87 / 叙事 873 / 界面 296），`pack_components=1,605`，0 违规 / 0 未分类。
- **冻结规范**：`docs/design/2026-12-29-c3-c4-pr0-freeze.md` 固化 C3/C4 共享接口、命名、计数、坐标与错误表；稿面勘误 3 处。
- **U1–U6 待用户拍板**（本轮按默认实现/冻结）：

| 项 | 默认落地 |
|---|---|
| U1 幕名 / Boss 名迁移 | 留 C6；现仍 锈铁斗场 / 余烬回廊 / 永夜王座 |
| U2 每日 | 日期查表（无 RNG 种子） |
| U3 图鉴 60 | 敌 21 + 区 9 + 首领 3 + 遗物 20 + 事件 7 |
| U4 500 印记与十局节奏 | 0/15/30/50/70/90/110/135 |
| U5 游侠门槛与契约解锁 | 游侠 30 印记；契约 6–10 挂 `ab_unlock_7` |
| U6 每日 e2e 固定日 | 20270107 |

## 6. 切片 11 包实测

- `python -X utf8 projects/bounty-abyss/tools/make_slice.py` → `projects/bounty-abyss/dist/bounty-abyss-v4.0.0-slice.11.zip`：
  - **1,383 条目**：datapack 1,380 + resourcepack 1 + README 1 + manifest 1
  - zip 文件 **1,648,489 B**，sha256 `4d2c2bc710a27e027e09daa57b83eab7187ee2394aef03470d828703fb28701a`
  - manifest 内容字节：datapack **3,591,894 B** + readme **55,082 B** + resourcepack **707,984 B** = total **4,354,960 B**（不含 manifest；manifest 自身 938 B）
  - README 55,082 B，sha256 `1a4a0efae15d208f843243ba2630e4a6d2dfaed9b7cb9739cd0f9ddd3950c45b`
  - datapack 1,380 文件 = 1,125 函数 + 159 谓词 + 49 进度 + 2 标签 + 1 `pack.mcmeta` + 10 rooms + 31 zones + 3 word_altar（构建报告 `files=1,336` 不含 44 个结构）；磁盘 `pack/` 1,380 文件 / 3,591,894 B
- `test_slice.py`：**PASS**（两次新构建字节一致、dist 切片 11 与重建字节一致、manifest 计数/摘要一致、切片 1–10 zip 未被改动、README 255 项必须字符串全中、自定义 `--pack/--resourcepack/--out` 场景通过）。`dist-check/` 下另跑了一次 `make_slice.py --out dist-check/...`，字节与 dist 一致。

## 7. 验证状态

| 判据 | 实测 | 结论 |
|---|---|---|
| 离线构建 + 计数 | `build.py`：`functions=1125 predicates=159 rooms=10 zones=31 files=1336`（Python 校验：zones=31 `runtime_wired=False`、0 报错）；磁盘数据包 1,380 文件 / 3,591,894 B；`test_build.py` PASS | **PASS** |
| C3-1 数据层（离线） | `test_c3_data.py` **127 PASS / 0 FAIL**：`validate_c3_data`、16 张新增卡字段（29–44）、遗物/事件/契约/词缀/职业/技能、事件链与 acts、游侠 kit 接线、静态注入、治疗归一化、1.20.1 步进、`ab_evnext`、3 个事件链 | **PASS** |
| C4 HUD / 公共注册（离线） | `test_c4_systems.py` PASS：15 个 HUD 函数/行序/14 行/假名 752、7 本局状态 + 13 持久字段 + 2 `#daily` + 4 trigger 注册、`reset_scores` 不清持久 | **PASS** |
| Boss P2/P3（离线） | `test_build.py` PASS（`ab_beat`/`ab_p3add`/`boss/p3` 23 函数/阈值/增援上限/落点 schedule）；`test_gen_world.py` PASS | **PASS** |
| 文本 lint | `[OK] texts=1256 (stele=87 narrative=873 ui=296) violations=0 unclassified=0 problems=0 pack_components=1605`；`test_lint_corpus.py` **267 PASS** | **PASS** |
| 切片 11 包 | **1,383 条目 / 1,648,489 B**，sha256 `4d2c2bc7…`；`test_slice.py` PASS；README 255 项必须串全中；切片 1–10 zip 未改动 | **PASS** |
| 全量离线回归 | 主会话正在并行跑全量回归（本切片发布只跑构建/lint/专项/slice）；分线报告列出的计数迁移：`test_confirm_ingame` 184、`test_presence_ingame` 239、`test_flip_ingame` 101、`test_verb_ingame` 118、`test_word_altar_ingame` 453、`test_e2e_v4` 196、`test_build` 428 | **以主会话为准** |
| 实机：C3-1 动态项 | 游侠 4 技能、`ab_shot`/`ab_bolt`、契约效果/选择、分裂/荆棘、箭矢消耗、选职入口 | **未验证 / 未实装** |
| 实机：C4 侧栏 HUD | 14 行 + `ab_hud` 显示名标题（共 15 行）的排版/宽度/行数上限、每日/图鉴/契约行数据、假名观感、bot 正则、`e2e_v4`/`e2e_rcon` 复跑 | **未验证** |
| 实机：Boss P2/P3 | 65%/35% 切换、落点可躲性与命中、增援上限、`schedule` 时序、护甲/吸收交互、`e2e_rcon` 45% 断言、`e2e_v4` 通关与时长、TPS ≥19.5 | **未验证** |
| 实机：C2 九区 / B10 / B8 / B9 | C2 仍未验；B10 89 PASS（切片 10，未重跑）、B8 647、B9 48 沿用 | **沿用 / 未重跑** |
| 真人观感 / 真人流程 | 未做 | **未验证** |
| 卷三 C3 剩余 / C4 W1–W3 | 游侠技能与契约/词缀动态、图鉴 W1、解锁树与契约 W2、每日深渊 W3、选职入口、B2 碑文池扩池均未实现 | **未实现** |

## 8. 改动面

- **C3-1 数据层**（`60809af`，20:09）：`game.json`（cards 28→44、relics 8→20、events 12→20、contracts 10、affixes 8、classes 2 游侠、skills 2–5、`world` 不动；+约 1,500 行）、`tools/build.py`（`build_skills` 跳过 ranger、`card_pools` class 过滤、`validate_c3_data`、遗物/事件/契约/词缀/事件链/静态注入生成、`ab_evnext`、治疗归一化、`TRIGGERS` 等）、`tools/lint_corpus.py`（`PROPER_NOUNS` 74 项白名单 + `contracts`/`classes`/`skills` 分类 + 新文本入档）、重生成 `pack/`；新增 `tests/test_c3_data.py`；`tests/test_build.py` 等计数迁移。
- **C4 侧栏 HUD**（`44e4c80`，20:10）：`tools/build.py`（14 行 HUD + `sidebar_update` + 假名表 + C4 注册：`STATE_OBJECTIVES` 7、`C4_PERSISTENT_OBJECTIVES` 13、`#daily` 2、`TRIGGERS` +4、`player/tick` 补 0）、重生成 `pack/`（新增 `functions/hud/*` 15 个）；新增 `tests/test_c4_systems.py`；`tests/test_build.py` 等计数迁移。
- **C3 Boss 二/三阶段**（`bab6b90`，20:10）：`game.json`（Boss `enrage.threshold` 0.50→0.65、`p3` 块、P3 增援/落点参数）、`tools/build.py`（`boss/p3` 23 个函数、`ab_beat`/`ab_p3add`、`boss/*` 接线、Boss 战常量）、重生成 `pack/`；`tests/test_build.py` 等计数迁移；报告 `docs/research/2026-12-29-boss-p3-report.md`。
- **PR-0 冻结**（`86bce1f`、`6886b2c`，合入 `ebee03e`）：`tools/build.py`（`card_pools` class 过滤、`draft/check` class 条件）、`tools/lint_corpus.py`（`PROPER_NOUNS` + 分类）、`game.json`、`pack/`；新增 `docs/design/2026-12-29-c3-c4-pr0-freeze.md`（冻结规范；`docs/research/` 侧无同名文件）。
- **报告 / 设计**：`docs/research/2026-12-29-c31-data-report.md`、`docs/research/2026-12-29-w4-hud-report.md`、`docs/research/2026-12-29-boss-p3-report.md`、`docs/design/2026-12-29-c3-c4-pr0-freeze.md`；`docs/design/2026-12-29-c3-content-archer.md`、`c4-systems.md` 同步勘误。
- **本切片发布**：`projects/bounty-abyss/tools/make_slice.py`（slice.11 常量 + README 模板：C3-1 / C4 HUD / Boss P3 / PR-0 说明与限制、新 `/trigger` 注记、计数更新）、`projects/bounty-abyss/tests/test_slice.py`（slice.11 契约常量 + 本轮 README 必须串）、`.github/workflows/ci.yml`（slice.11 + `test_c3_data.py` + `test_c4_systems.py` + 注释）、根 `README.md`、`projects/bounty-abyss/README.md`、`docs/versions/README.md`、`docs/versions/v4-slice.11.md`（本文）、`projects/bounty-abyss/dist/bounty-abyss-v4.0.0-slice.11.zip`。
- **未改（本切片发布）**：`docs/research/*` 正文、`docs/design/*`、`docs/plans/`、`daily/`、`docs/logs/`、旧十房 `rooms/*.nbt`、`world/setup`、`tools/e2e_probe_server.py`、`tools/bot-e2e/rcon.py`（未跟踪，由主会话另行提交）、切片 1–10 zip、任务板。

## 9. 复现

```powershell
Set-Location D:\Workspace\Mcproj
$env:PYTHONUTF8='1'; $env:PYTHONIOENCODING='utf-8'
python -X utf8 projects\bounty-abyss\tools\build.py
python -X utf8 projects\bounty-abyss\tools\gen_world.py --check
python -X utf8 projects\bounty-abyss\tools\lint_corpus.py --quiet
python -X utf8 projects\bounty-abyss\tests\test_build.py
python -X utf8 projects\bounty-abyss\tests\test_c3_data.py
python -X utf8 projects\bounty-abyss\tests\test_c4_systems.py
python -X utf8 projects\bounty-abyss\tests\test_lint_corpus.py
python -X utf8 projects\bounty-abyss\tools\make_slice.py
python -X utf8 projects\bounty-abyss\tests\test_slice.py
# 实机（需探针服 + 真实 mineflayer + RCON；切片 11 未重跑）：
# e2e_v4：python -X utf8 projects\bounty-abyss\tools\e2e_v4.py --attempts 3
# e2e_rcon：python -X utf8 projects\bounty-abyss\tools\e2e_rcon.py
# C2 九区实机（未做）：见 docs/research/2026-12-29-c2-nine-zone-templates.md §8.2
```

## 10. 未验证 / 限制

- **C3-1 动态项全部未实装（静态生效 ≠ 可玩）**：`ab_skill` 未注册、`skill/use/2..5` 未生成、`ab_shot`/`ab_bolt` 判定缺失、猎印/箭矢消耗未实现、14 张游侠卡只入数据、契约无运行时消费者、分裂/荆棘不进词缀池、游侠被动「远目」无消费者、选职入口缺失（`ab_class` 恒 1 → 游侠卡/技能/池不可达）、遗物未按职业过滤、B2 碑文池未扩、事件 `arrows` 仅占位。**实机未验证**：事件链奇遇体验、新遗物与旧遗物叠加、剑士池 30 张抽取分布、游侠 kit 平衡。
- **C4 侧栏 HUD**：14 行 + `ab_hud` 显示名标题的实机排版/宽度/1.20.1 侧栏行数上限未验证；`#run ab_daily_on` 恒 0 → 每日行固定「未开启」；图鉴/解锁/每日数据未接入（`ab_codex_*` 等恒 0、占位假名）；`ab_codex` / `ab_unlock` / `ab_daily` / `ab_contract_pick` 只注册未派发；W1/W2/W3 未实现；bot 正则未验。
- **Boss P2/P3**：P3 机制只用 vanilla `marker` + `schedule` + `/damage … minecraft:generic`；落石贴玩家、火柱/落碑贴 boss 四向，201/301 `y=252` 依赖旧十房地面高度，换 C2 地面需同步；201/301 音效为自选（`entity.blaze.ambient` / `entity.wither.spawn`）未按设计核对；`ab_p3add` 累计预算不随增援死亡递减；实机未验证（见 §7）。
- **U1–U6 待用户拍板**：见 §5 表；图鉴/解锁树/每日/契约选择等属 W1–W3，未实装。
- **沿用的实机缺口**：C2 九区全部未验（真实 `/place template`、开顶昼夜/天气/静水、TPS ≥19.5、三幕走通）；B10 剩余项（真人右键手感、真实战斗后读碑、桥/水/路观感、多人、整服重启）；B8/B9 实机记录沿用；`e2e_v4` 最近实机为切片 10 的 2/2 通关（144.6 s / 72.9 s），切片 11 未重跑。
- **旧内容**：旧十房仍只有第一幕在跑；无游侠（不可选职）；C5 美术与声场、C6 测试未开始；真人清晰流程未验收。

## 11. 发布产物

- `dist/bounty-abyss-v4.0.0-slice.11.zip`：**1,383 条目**，**1,648,489 B**，sha256 `4d2c2bc710a27e027e09daa57b83eab7187ee2394aef03470d828703fb28701a`
- `docs/versions/v4-slice.11.md`（本文）
- git tag `v4.0.0-slice.11`（由主会话复核后提交并打标签）
- 切片 1–10 的 zip 保留在 `projects/bounty-abyss/dist/`，不再单独发 tag；切片 10 文档见 [v4-slice.10.md](v4-slice.10.md)
