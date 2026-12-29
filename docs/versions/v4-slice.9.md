# V4 切片 9 · 投词祭坛（4.0.0-slice.9）

> 状态：**B10 投词祭坛已离线验证（`test_word_altar_ingame.py` 452 项 PASS）+ 全量离线回归绿 + 切片 9 包重建一致**；**B10 全部实机行为未验证**；`e2e_v4` 自动通关稳定性已用探针服实跑 **3+3 轮 PASS**（改动前 6/6 → 改动后 7/7 通关，未提速）；B8 裂缝回廊实机 E2E 已在切片 9 前补齐（`e2e_b8.py` 647 项 PASS）；真人试玩、肉眼观感与完整通关流程仍未验。
> 日期：2026-12-29（Asia/Shanghai）· Minecraft Java 1.20.1 · 数据包 `pack_format 15`
> 基线：`v4.0.0-slice.8`（`a700f0c`，B9 存在型精英）→ 本切片 · 目标：**B10 投词祭坛**（读碑掉词 + 祭坛投词改世界：桥 / 水 / 路）
> 依据：[V4 任务板](../plans/2026-12-28-v4-taskboard.md) 卷二 B10；[B10 研究记录](../research/2026-12-29-b10-word-altar.md)；[e2e_v4 稳定性报告](../research/2026-12-29-e2e-v4-stability.md)；[B8 E2E 报告](../research/2026-12-29-b8-rift-e2e.md)；[C1 设计稿](../design/2026-12-29-c1-nine-zones.md)（卷三设计已交付，未入本包）

## 1. 相比切片 8 的增量

| 项 | 切片 8 | 切片 9 |
|---|---|---|
| 玩法 / 结构 | 三幕 2 普通 + 1 首领阶段、岔路五选三、事件/商店/休整、B8 裂缝回廊、B9 存在型精英 | **+ 投词祭坛**：读碑磨掉碑名末字并拾得一字；奇遇房祭坛前右键或 `/trigger ab_altar set 1` 投词，按固定表在祭坛东侧长出一寸桥 / 水 / 路；**不改战斗数值、房间模板与原有路线奖励** |
| 新增触发器 | `ab_start` … `ab_soothe` | **+ `ab_altar`**（`/trigger ab_altar set 1` 投下持字；空手只回提示）；帮助新增第 14 条 |
| 玩家状态 | `@s ab_waltar` 不存在 | **`ab_waltar` 档案 objective**：`@s ab_waltar`（当前持字 1..11，0/未设 = 空手）、`#worn1..12`（各碑槽磨损标记）、`#raised_bridge` / `#raised_water` / `#raised_road`（三种一寸是否已长出）；**不入 `STATE_OBJECTIVES`，`run/reset_scores` 不清**，跨局、跨 `/reload` 保留 |
| 词与映射 | — | 读碑掉该碑家族名末字，共 **11 个互异单字**：`字 / 竟 / 去 / 章 / 取 / 遇 / 遗 / 物 / 伏 / 歇 / 刃`。固定映射：`字、遇、遗 → bridge 桥`；`去、竟、歇 → water 水`；`章、取、物、伏、刃 → road 路` |
| 读碑掉词 | 读碑只出题名与正文 | `stele/read/{槽位}` 在题名之后、正文之前挂 `word_altar/read/{槽位}`：空手且该碑未磨损 → 置 `#worn{槽位}=1` 并把末字收进随身（`gain` 播报 + 紫水晶 chime）；已磨损 → 追加 `worn` 提示、不再掉字；随身有字 → 追加 `full` 提示、不磨损该碑 |
| 祭坛入口 | — | 物理入口：`world/setup` 在奇遇房祭坛前 `(2057.0, 252.0, 1949.5)` 清旧并召唤 `interaction`（`Tags:["ab_altar_int"]`，宽 1.8 / 高 2.8，`response:1b`），右键走进度 `abyss:altar_offer` → `word_altar/offer_adv` → `word_altar/offer`；抽象入口：`/trigger ab_altar set 1` → `player/triggers` → `word_altar/offer`；两入口同落一处，投词后消耗持字 |
| 世界改动 | — | 3 个确定性 **5×3×3** 结构 NBT（`abyss:word_altar/{bridge,water,road}`）：桥 = 橡木木板桥面 15 + 橡木栅栏 10；水 = 錾制深板岩池沿 12 + 3 格水源（`level=0`）；路 = 土径 5 + 石缘（圆石 3 / 苔石 5 / 石砖 2）。地块在奇遇房本地 `(15,1,10)` / `(15,1,13)` / `(15,1,16)`，世界 `(2063,252,1946)` / `(2063,252,1949)` / `(2063,252,1952)`；首次投词 `place template` 长出一寸并播报，重复投同类只消耗字并回执，每局开局由 `word_altar/apply` 复原 |
| 文案 | 1,052 条（87 / 752 / 213） | 新增 `word_altar.effects.*.label` 3 条（桥 / 水 / 路，narrative）+ `word_altar.messages.*` 7 条（gain / worn / full / empty / raised / already / help_line，ui）；全量 **1,062 条（碑文 87 / 叙事 755 / 界面 220）+ pack 1,405 组件 0 违规 / 0 未分类** |
| 离线测试 | `test_build` 916 函数 / 1,042 文件；`test_presence_ingame` 239 PASS | **949 函数 / 75 谓词 / 1,076 构建文件**（磁盘数据包 1,089 文件 = 1,076 + 13 结构）；新增 **`test_word_altar_ingame.py` 452 PASS**；`test_build` PASS、`test_presence_ingame` 239、`test_lint_corpus` 178、`test_confirm_ingame` 183、`test_flip_ingame` 101、`test_verb_ingame` 118、`test_stele_ingame` 456、`test_stele_echo` 645、`test_echo_ingame` 149、`test_verb_texts` 2,104/2,104、`gen_world --check` 10/10 房 + 3/3 一寸结构 |
| 实机 | B9 E2E 48 PASS；B8 E2E 已补 647 PASS；`e2e_v4` 不稳定（6 轮 20 次仅 1 次） | **B10 实机未验证**；`e2e_v4` 稳定性：基线 3 轮（覆盖 3/3、6/6 通关、事件 0/4 智能）→ 改动后 3 轮（覆盖 3/3、**7/7 通关**、事件 3/3 智能、0 苹果入场 3 次全胜）；B8 / B9 实机记录沿用 |
| 切片包 | 1,055 条目 / 1,271,702 B | **1,092 条目 / 1,290,664 B**（sha256 `59e5aa3545db9d8643e746ac8e2270b5af425005223ff373de1539001e280fda`；README 更新为切片 9） |
| CI | 切片 8 | 切片步骤切到 **slice.9**；新增 `test_word_altar_ingame.py`；仍全离线 |

## 2. B10 投词祭坛设计

**一句话**：每一块碑的题名末尾都藏着一个字，读它会磨掉这个字；把字带到奇遇房的祭坛投下，世界就在祭坛东侧长出一寸——桥、水，或路。

### 2.1 词的定义：碑名（家族名）末字

- 碑的题名格式为 `第 {slot} 碑 · {family}`（`stele.title_format`）；`family` 来自 `stele.families`，由条目桶经 `stele_ingame.family_for_bucket` 得到。11 个家族名的末字去重后恰为 11 个互异单字：`字、竟、去、章、取、遇、遗、物、伏、歇、刃`。
- 87 条碑池条目全部落在 11 个连续词区间（`word_altar/read_map` 用 11 条 `matches a..b` 覆盖 1..87），按条目号查表得到该碑的家族末字编号。
- 词编号按 `game.json["word_altar"]["words"]` 插入顺序固定为 1..11；编号只用于记分板与生成，「哪个词 → 哪个效果」以 `words` 字典为唯一权威表。

### 2.2 固定映射（词 → 桥 / 水 / 路）

| 词（家族） | 效果 | 地块（奇遇房本地坐标） | 一寸结构（5×3×3） |
|---|---|---|---|
| 字、遇、遗（无字 / 逢遇 / 拾遗） | `bridge` 桥 | `(15, 1, 10)`，世界 `(2063, 252, 1946)` | 橡木木板桥面 15 + 橡木栅栏 10（连接态烘进模板） |
| 去、竟、歇（自去 / 未竟 / 暂歇） | `water` 水 | `(15, 1, 13)`，世界 `(2063, 252, 1949)` | 錾制深板岩池沿 12 + 3 格水源（`level=0`） |
| 章、取、物、伏、刃（终章 / 未取 / 易物 / 破伏 / 交刃） | `road` 路 | `(15, 1, 16)`，世界 `(2063, 252, 1952)` | 土径 5 + 石缘（圆石 3 / 苔石 5 / 石砖 2） |

- 同一输入（词）恒定给同一效果，与槽位、次数、顺序无关。三块地块都在奇遇房祭坛东侧空地，避开 B6 里侧对祭坛的改动区（x 5..8，z 10..16）。
- 结构 NBT：`data/abyss/structures/word_altar/{bridge,water,road}.nbt`（gzip 364 B / 305 B / 317 B），由 `gen_world.py` 生成并自检（45 格全显式、调色板、地标数量、上层只允许桥栏、水源 `level=0`、栅栏连接态），`--check` 同时校验 10 间房与 3 块一寸。

### 2.3 阅读即磨损

- 磨损按碑槽位记录：`#worn1..#worn12 ab_waltar`（0 未磨损 / 1 已磨损）。
- 第一次在空手状态读某槽非空碑：标记该槽磨损并掉字（`@s ab_waltar = 词编号`，播报 `gain` + `block.amethyst_block.chime`）。
- 已磨损的槽再读：题名与正文照常输出，追加 `worn` 提示，不再掉字（不可再拔）。
- 随身有字（`@s ab_waltar 1..11`）时读新碑：照常读，但追加 `full` 提示，不磨损该碑（避免把字顶掉或浪费碑）。

### 2.4 祭坛投词与复原

- `word_altar/offer`：持字 1..11 → `offer_word`；否则 `empty`（引导先去碑林读碑）。
- `word_altar/offer_word`：按效果区间（bridge 1..3 / water 4..6 / road 7..11）转 `offer/<effect>`。
- `offer/<effect>`：`#raised_<effect> = 1` → `again/<effect>`（只播报该效果各词的 `already`，不重铺）；否则 `raise/<effect>` → 置 `#raised_<effect> = 1` → `place/<effect>` 调 `place template abyss:word_altar/<effect>` → 播报 `raised` 词句 + `block.beacon.activate` 音效。**无论首次还是重复，最后都 `@s ab_waltar = 0`（消耗持字）。**
- 每局开局：`run/start` 在 `world/setup` 与 `echo/apply` 之后调 `word_altar/apply`，按 `#raised_*` 静默重新 `place` 已长出的寸。
- `load` 声明 `ab_waltar dummy` 与 `ab_altar trigger`；`player/triggers` 末尾统一清零并重新 enable；`load` 对 `#worn*`、`#raised_*` 用 `scoreboard players add ... 0` 零初始化（不覆盖已有值）。

### 2.5 文本与 lint

- 新增 10 条文本（3 条效果 label + 7 条消息），全部过 `textlint`：不含「你」、不含引号、单条 ≤90 字；`help_line`（84 字）作为帮助第 14 条。
- `lint_corpus.py` 增补显式分类：`word_altar.effects.[^.]+.label` → narrative，`word_altar.messages.[^.]+` → ui。

## 3. e2e_v4 自动通关稳定性（同仓库工具改动，不在切片 zip 内）

> 依据：[e2e_v4 稳定性报告](../research/2026-12-29-e2e-v4-stability.md)；提交 `393554b`。探针服重建（Fabric 1.20.1 + Fabric API 0.92.13 + Carpet 1.4.112、平坦世界、`-Xmx1G`），并固定白天、关闭自然刷怪、启动前清 stale playerdata。

| 指标 | 基线（3 轮 + smoke） | 改动后（3 轮） |
|---|---|---|
| 覆盖达标轮数 | 3/3 | 3/3 |
| attempt 通关 | 6/6（+smoke 0/1） | 7/7 |
| 事件智能识别 | 0/4（全 `event_unknown` fallback） | 3/3（真实事件名，smart） |
| Boss 0 苹果入场 | 1 次通关 + smoke 1 次阵亡 | 3 次全部通关 |
| Boss 战耗时 | 12.7–23.2s（smoke 8.7s 阵亡） | 11.7–18.5s |
| 均轮耗时 | 194.5s | **258.9s**（不宣称提速；fix-r3 用了 3 次 attempt） |
| reroll 上限 / 最多 | 4 / 3 | 2 / 2 |

改动：

1. `tools/bot-e2e/m1_playthrough.mjs`：事件名悬挂修复（整行 `【…】`，`pendingEvent`/`currentEventName`，`event_open` 带事件名）；苹果保底阈值（战斗房二/路线房 `apples>=2 && hp<=16` 只用 1 个；剩 1 个仅 `hp<=11`；第一幕 `apples>=2 && hp<=10` 或 `apples===1 && hp<=6`）；`--fork-restarts` 默认 4 → 2；Boss 房后撤由 600–800ms 改为 180ms（压上输出）。
2. `tools/e2e_v4.py`：`RconSession.connect` 增加 `SERVER_DIR` 回退路径；新增 `offline_uuid` / `clean_stale_playerdata`（按离线 UUID 删计划用户名的 stale playerdata）；新增 `classify_attempt(events, outcome)` 失败分类并写入证据与汇总；覆盖 PASS 时另存 `v4-e2e-playthrough-pass.txt`；文案同步 reroll 默认 2。
3. `tests/test_e2e_v4.py`：R4 标记更新、新增 R5 标记与用例（事件悬挂 / 苹果阈值 / reroll 默认 2 / Boss 180ms / playerdata），**196 PASS / 0 FAIL**。
4. 探针服配置：`spawn-monsters=false`、`spawn-animals=false`、`doMobSpawning=false`、`doDaylightCycle=false`、`time 6000`（否则入夜自然怪污染 bot 的 `hostiles()`）。

口径说明：3+3 轮实测发生在第 6 轮线 C（16:46–17:35），当时主树尚未合入 B10（B10 于 17:38 合并）；B10 合入后未重跑 `e2e_v4`，样本量有限，不宣称任何构筑都能通关。

## 4. 切片 9 包实测

- `python -X utf8 projects/bounty-abyss/tools/make_slice.py` → `dist/bounty-abyss-v4.0.0-slice.9.zip`：
  - **1,092 条目**：datapack 1,089 + resourcepack 1 + README 1 + manifest 1
  - zip 文件 **1,290,664 B**，sha256 `59e5aa3545db9d8643e746ac8e2270b5af425005223ff373de1539001e280fda`
  - manifest 内容字节：datapack 2,304,989 B + readme 33,799 B + resourcepack 707,984 B = total 3,046,772 B（不含 manifest）
  - datapack 1,089 文件 = 949 函数 + 75 谓词 + 49 进度 + 2 标签 + 1 `pack.mcmeta` + 10 房间结构 + 3 个 `word_altar` 结构（构建报告 `files=1076` 不含 13 个结构）
- `test_slice.py`：**PASS**（两次新构建字节一致、dist 内切片 9 与重建字节一致、manifest 计数/摘要一致、切片 1–8 zip 未被改动）。

## 5. 验证状态

| 判据 | 实测 | 结论 |
|---|---|---|
| 离线构建 + 函数/文件计数 | `build.py`：`949 functions, 75 predicates, 1076 files`；`test_build.py` PASS | **PASS** |
| B10 配置与行为（离线） | `tests/test_word_altar_ingame.py` **452 PASS / 0 FAIL**：配置正反例；33 个 `word_altar/*` 函数；读碑掉词映射（87 条逐条核对、11 词覆盖）；每槽一次磨损 / 持字 full / 空手 drop；祭坛两入口、固定映射、首次长出 / 重复幂等 / 消耗持字 / `apply` 复原；3 个 5×3×3 结构自检与确定性；lint 分类 | **PASS** |
| 语料 lint | `[OK] texts=1062 (stele=87 narrative=755 ui=220) violations=0 unclassified=0 problems=0 pack_components=1405`；`test_lint_corpus.py` **178 PASS** | **PASS** |
| 全量离线回归 | `test_build` PASS、`test_presence_ingame` 239、`test_confirm_ingame` 183、`test_flip_ingame` 101、`test_verb_ingame` 118、`test_stele_ingame` 456、`test_stele_echo` 645、`test_echo_ingame` 149、`test_verb_texts` 2,104/2,104、`gen_world --check` 10/10 房 + 3/3 一寸结构、`test_slice` PASS | **PASS** |
| `e2e_v4` 稳定性（离线单测） | `test_e2e_v4.py` **196 PASS / 0 FAIL** | **PASS** |
| `e2e_v4` 稳定性（实机） | 基线 3 轮（覆盖 3/3、6/6 通关、事件 0/4）→ 改动后 3 轮（覆盖 3/3、**7/7 通关**、事件 3/3 智能、0 苹果入场 3 次全胜、Boss 战 11.7–18.5s、均轮 258.9s vs 194.5s 未提速）；证据 `tests/evidence/v4-e2e-stability-*` | **PASS**（未在 B10 合并后重跑） |
| 切片 9 包 | **1,092 条目 / 1,290,664 B**，sha256 `59e5aa3545db9d8643e746ac8e2270b5af425005223ff373de1539001e280fda`；`test_slice.py` PASS；切片 1–8 zip 未改动 | **PASS** |
| 实机：B10 投词祭坛 | 未跑（本切片未起服；函数/进度加载、右键祭坛、`place template` 桥/水/路、`apply` 复原、跨局/`/reload` 持久全部未验） | **未验证** |
| 实机：B8 裂缝回廊 | 已在切片 9 前补跑 `e2e_b8.py` **647 PASS / 0 FAIL**（B9 合并包 `64d9a5c`；B2–B5 回归 91/106/89/105） | **PASS（切片 9 前）** |
| 实机：B9 存在型精英 | 切片 8 记录 `e2e_b9.py` **48 PASS / 0 FAIL**，本切片未重跑 | **PASS（切片 8）** |
| 真人观感 / 真人流程 | 未做（真人右键祭坛 / 读碑掉词链路、真人点击 `[ 安抚 ]` / `[ 摆脱 ]`、AI 战斗自然清场、桥/水/路外观与手感） | **未验证** |
| 卷三 C0/C1 | 设计稿 PASS（`docs/design/2026-12-29-c1-nine-zones.md`；用户 17:13 拍板：肋穹厅堂保留 + 专名白名单、叠墙井院补位保留）；C2–C6 未开始，未入包 | **设计已交付，代码未开始** |

## 6. 改动面

- B10（`e058bd2`，`2145f08` 合入）：新 `tools/word_altar_ingame.py`、`tests/test_word_altar_ingame.py`、`docs/research/2026-12-29-b10-word-altar.md`、`pack/data/abyss/functions/word_altar/*`（33 个函数）、`pack/data/abyss/advancements/altar_offer.json`、`pack/data/abyss/structures/word_altar/{bridge,water,road}.nbt`；改 `game.json`（顶层 `word_altar`）、`tools/stele_ingame.py`（读碑挂接）、`tools/gen_world.py`（3 个一寸结构生成/自检/写出/`--check`）、`tools/build.py`（`ab_altar`、`ab_waltar`、`load` 零初始化、`player/triggers` 分派、`run/start` 的 `apply`、help 第 14 条、`world/setup` interaction、`build_word_altar`、`write_pack`）、`tools/lint_corpus.py`（B10 分类）；既有测试计数/守卫同步（`test_lint_corpus.py`、`test_presence_ingame.py`、`test_verb_ingame.py`、`test_flip_ingame.py`）；`pack/` 重建。
- e2e_v4 稳定性（`393554b`）：`tools/bot-e2e/m1_playthrough.mjs`、`tools/e2e_v4.py`、`tests/test_e2e_v4.py`、`docs/research/2026-12-29-e2e-v4-stability.md`、`tests/evidence/v4-e2e-stability-*`。
- 卷三 C0/C1：`docs/design/2026-12-29-c1-nine-zones.md`（`7e1332d`）与拍板记录（`89b3b41`）；仅文档与任务板，不改代码/pack。
- 本切片发布：`tools/make_slice.py`（切片 9 常量 + README）、`tests/test_slice.py`（切片 9 契约常量 + B10 README 断言，沿用切片 8 的同步方式，未放宽断言）、`.github/workflows/ci.yml`（slice.9 + `test_word_altar_ingame.py`）、根 `README.md`、`projects/bounty-abyss/README.md`、`docs/versions/README.md`、`docs/plans/2026-12-28-v4-taskboard.md`、`daily/2026-12-29.md`、`docs/versions/v4-slice.9.md`（本文）、`dist/bounty-abyss-v4.0.0-slice.9.zip`。

## 7. 复现

```powershell
Set-Location D:\Workspace\Mcproj
$env:PYTHONUTF8='1'; $env:PYTHONIOENCODING='utf-8'
python -X utf8 projects\bounty-abyss\tools\build.py
python -X utf8 projects\bounty-abyss\tools\lint_corpus.py --quiet
python -X utf8 projects\bounty-abyss\tools\gen_world.py --check
python -X utf8 projects\bounty-abyss\tests\test_build.py
python -X utf8 projects\bounty-abyss\tests\test_word_altar_ingame.py
python -X utf8 projects\bounty-abyss\tests\test_presence_ingame.py
python -X utf8 projects\bounty-abyss\tests\test_lint_corpus.py
python -X utf8 projects\bounty-abyss\tools\make_slice.py
python -X utf8 projects\bounty-abyss\tests\test_slice.py
# e2e_v4（需探针服）：python -X utf8 projects\bounty-abyss\tools\e2e_v4.py --attempts 5
```

## 8. 未验证 / 限制

- **B10 实机全部未验证**：函数/进度加载 0 报错与 0.05s 函数链；右键祭坛 interaction 的命中与手感（anchor 为估算）；`place template` 的水源不流动/池沿、桥栏连接态、土径外观；读碑聊天输出顺序（题名 → 掉字/磨损提示 → 正文）；`run/start` 的 `apply` 复原；跨局、`/reload`、重登后的分数保留；**没有 `e2e_b10.py`**。
- **投词祭坛边界**：每种效果只长一寸（`#raised_*` 幂等），重复投同类只消耗字并回执，不做多段增长；`/trigger ab_altar set 1` 不按距离门控（任意位置可投）；磨损只体现在读碑聊天（`worn` / `full`），世界内碑文 `text_display` 不会缺字；`#worn*` / `#raised_*` 为全局共享档案，与 B2 碑林、B6 翻面同构，多人未隔离。
- **e2e_v4 稳定性**：3+3 轮实测在 B10 合入前完成，B10 合入后未重跑；样本有限；不宣称任何构筑都能通关；均轮 258.9s 比基线 194.5s 慢（fix-r3 多 1 次 attempt），不宣称提速；真实客户端画面/听感未验。
- **B8 / B9 与真人**：B8 实机 E2E 已补（647 项），B9 实机 48 项；但真人鼠标点击菜单/`[ 安抚 ]`/`[ 摆脱 ]`、遗物集齐 +10 金分支、act3 折叠者分支、自然战斗全灭链路仍未经真人验收。
- **卷三**：C0/C1 仅设计稿与拍板，C2（31 模板）、C3（内容）、C4（系统）、C5（美术与声场）、C6（测试）未开始；本切片不包含 C2 代码。
- **多人**：投词祭坛的 `@s ab_waltar` 按玩家分开，但 `#worn*` / `#raised_*` 全局共享（多人未定义）。

## 9. 发布产物

- `dist/bounty-abyss-v4.0.0-slice.9.zip`：**1,092 条目**，**1,290,664 B**，sha256 `59e5aa3545db9d8643e746ac8e2270b5af425005223ff373de1539001e280fda`
- `docs/versions/v4-slice.9.md`（本文）
- git tag `v4.0.0-slice.9`（由主会话打标签；CI 见 daily/2026-12-29.md 与任务板）
- 切片 1–8 的 zip 保留在 `dist/`，不再单独发 tag；切片 8 文档见 [v4-slice.8.md](v4-slice.8.md)
