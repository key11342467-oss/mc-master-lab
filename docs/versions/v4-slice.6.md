# V4 切片 6 · 文本整肃（4.0.0-slice.6）

> 状态：**已验证并发布**（离线全绿 + B7 全量语料 1,016 条零违规 + 实机文本探针 22 项 + B2 回归 91 项 + B3 回归 106 项 + B4 回归 89 项 + B5 回归 105 项全绿；真人观感 / 文案审美未验证；`e2e_v4` 自动通关仍不稳定）· 2026-12-29（Asia/Shanghai）· Minecraft Java 1.20.1 · 数据包 `pack_format 15`
> 发布：B7 特性/测试/切片 `3108934` → 文档回填兼收口 `6eddd1c`（tag `v4.0.0-slice.6` 指向）→ 终记（本提交，见 `git log`）；push `origin/main` + tag；CI：run `52451020545`（`3108934`）/ `52452683779`（`6eddd1c` main）/ `52452727321`（tag）→ `success`
> 日期：2026-12-29 · 基线：`v4.0.0-slice.5`（`e436013`）→ 本切片 · 目标：**B7 文本 lint 全量接入**（三档规则扫全部文案、旧名与事件文案修复、接 CI）
> 依据：[V4 任务板](../plans/2026-12-28-v4-taskboard.md) 卷二 B7；[B7 文本报告](../research/2026-12-29-b7-text-lint.md)；[B1 文本引擎](../research/2026-12-29-b1-stele.md)

## 1. 相比切片 5 的增量

| 项 | 切片 5 | 切片 6 |
|---|---|---|
| 玩法 / 数值 / 结构 / 命令 | 十间房、碑林、三回响、五动词、确认与翻面 | **不变**（B7 只改文字与 lint 分档；`ab_*` 触发器、ID、房间、方块、函数结构不动） |
| 文本规则 | `textlint` 只有「碑文」档（B1：8–40 字 + 硬规则 + 双读法） | **三档**：碑文（同前）/ 叙事（硬规则、不查字数，供事件与长文本）/ **界面**（只查 4 条风格硬规则：比喻 / 不是X是Y / 顿悟句 / 解释词；术语与身体词放行）；数据包内提示走「宽松档」（4 条风格规则） |
| 全量扫查 | 只用 `lint_stele` 扫碑池（B1 200 次模拟） | 新增 `tools/lint_corpus.py`：6 类 JSON 源 + `pack/` 全文件按来源自动分档扫描；**1,016 条文案（碑文 87 / 叙事 740 / 界面 189）+ 1,318 组件**，0 违规、0 未分类 |
| 旧名 | 12 个旧意象旧名仍在（饮血者 / 血契 / 血泉 / 血战岔路 / 金币磁石 / 老兵遗物…） | **12 个旧名改掉**并全仓同步引用（怪物名、遗物名、路线名、事件名、函数/日志文案、bot、README、pack）；旧名只留历史文档与历史证据 |
| 事件文案 | 12 个事件中 54 处违反叙事档（比喻词、解释腔、金币/遗物/秘卷/鲜血等） | **34 处改写**（46 对替换，命中 `game.json` 43 行）：术语改世界内说法（金片/旧物/卷轴）、血词改写、比喻改动作、解释腔改可见现象；另按实际效果修正赤泉投金「一枚→两枚印记」 |
| 离线测试 | 文本 2104 + 动词 118 + 确认 183 + 翻面 101 + 构建 + e2e 校验 | **+ `tests/test_lint_corpus.py` 178 PASS**；`test_build` PASS（**857 函数 / 75 谓词 / 983 文件**，结构不变）；其余不变 |
| 实机 | `e2e_b2/b3/b4/b5`（91/106/89/105） | **+ 文本探针 `tools/b7_text_probe.py` 22 PASS / 0 FAIL**（真实客户端抓 message/title/旧词/日志）；B2 91 / B3 106 / B4 89 / B5 **105** 回归全绿；e2e_b5 修 bot 被行尸击杀的偶发（抗性 V + 清怪），e2e_b4 清场补 `tag @a remove ab_owner` |
| 切片包 | 996 条目 / 1,239,060 B | **996 条目 / 1,240,265 B**（sha256 `d8a421859f3d1dbbc500dd12806f44013a67f99db38690475f5517d887d72cba`；README 重写；`README_MUST` 131 条含 22 个 B7 关键词） |
| CI | V4 步骤：构建/不变量/模板/资源包/碑文/池/回响/动词/确认/翻面/切片 5 | **+ `test_lint_corpus.py`**；切片步骤切到 **slice.6**；仍全离线（Linux） |

## 2. 设计

**一句话**：把「世界说的话」和「界面说的话」分开量——碑文用碑的尺子，叙事用叙事的尺子，界面只拦比喻与解释腔；量完 1,016 条，再把量出来的旧名与旧句改掉。

### 2.1 三档与 `lint_corpus.py`

| 档 | 规则 | 用于 |
|---|---|---|
| `stele` 碑文 | 8–40 字 + 7 类硬规则（比喻词 / 不是X是Y / 顿悟句式 / 解释词 / 游戏术语 / 身体词 / 字数）+ 排比·口号警告；`lint_stele` 另查双读法字段 | 战记碑文本（`stele_pool` 87 条） |
| `narrative` 叙事 | 同一套硬规则，**不查字数** | 事件正文/结果/选项、卡牌/敌人/首领/遗物/路线/词缀/协同/引言、动词/确认/翻面、回响实词（740 条） |
| `ui` 界面 | 只查 4 条风格硬规则（比喻 / 不是X是Y / 顿悟句 / 解释词）；术语、Boss 喊话、机制说明、身体词放行 | HUD、按钮、`desc`、机制说明、翻面题名（189 条） |
| 宽松档（pack） | 4 条风格硬规则 | `pack/` 内 tellraw / title / 函数文案（857 文件、1,318 组件、5,152 次出现） |

- **分档方式**：`lint_corpus.py` 按 JSON 路径正则分类（`_TOOL_JSON_RULES` 按文件名 + 路径 → 档；`game.json` 用 `_NARRATIVE_RE` / `_UI_RE` 先行分类），**0 未分类**是硬断言——新增字段若落不进任何一档，测试会报出来。
- **`textlint.py` 改动**：新增 `STYLE_RULES`、`lint_style(text)`、`lint(text, kind="ui")`、CLI `--kind {stele,narrative,ui}`（B1 的 `--kind narrative` 保留并改为 `narrative` 硬规则不含字数；`ui` 为新档）；`lint_stele` 与 7 类硬规则表不变。
- **`tests/test_lint_corpus.py`（178 PASS）**：语料盘账（1,016 条/三档分布）、0 未分类、0 违规、旧名 0 残留、`pack` 组件扫描、分档边界用例（UI 放行「金币/遗物/鲜血」但拦比喻/解释腔；叙事拦术语与身体词；碑文拦字数）、回归（`stele_pool` 与 `stele`/`stele_pool` 测试一致）、CLI 与 `--kind` 行为。

### 2.2 12 个旧名与引用同步

| 旧 → 新 | 位置 |
|---|---|
| 饮血者 → 饮锋者 | 卡牌 `cards[7].name` |
| 血契 → 赤契 | 卡牌 `cards[16].name` |
| 锈铁弓手 → 锈铁弓兵 | 敌人 `bestiary.sk_rust.name` |
| 余烬刽子手 → 余烬行刑官 | 敌人 `bestiary.vin_ember.name` |
| 铁锈里藏着第一滴血。 → 铁锈里藏着第一道旧伤。 | 第一幕副题 `acts[0].subtitle` |
| 沸血潮汐 → 沸潮 | 协同 `synergies[0].name` |
| 血石护符 → 赤石护符 | 遗物 `relics[0].name` |
| 金币磁石 → 聚金磁石 | 遗物 `relics[1].name` |
| 巨人心脏 → 巨人炉芯 | 遗物 `relics[4].name` |
| 血战岔路 → 死战岔路 | 岔路节点 `routes.nodes[0].name` |
| 老兵遗物 → 老兵旧物 | 事件 `events[8].name`（事件内「遗物→旧物」） |
| 血泉 → 赤泉 | 事件 `events[0].name`（同事件另 3 处文案同步） |

同步引用：`tools/stele.py`（4 组）、`tools/build.py`（2 组：岔路标题/日志）、`tools/e2e_v4.py`、`tests/test_e2e_v4.py`、`tools/make_slice.py`、根 `README.md`、项目 `README.md`（4 组）、`tools/bot-e2e/m1_playthrough.mjs`（5 组）、`pack/` 重生成；替换脚本校验每对「恰好命中 1 次」。

### 2.3 34 处事件文案（12 个事件）

- 事件叙述里不用金钱/遗物术语（金币→金片、遗物→旧物、秘卷→卷轴）；血词改写（鲜血→痛楚/暗红/口子）；比喻改动作；解释腔改可见现象；`desc`/机制说明仍保留「金币/遗物」等术语（界面档放行）。
- 代表：赤泉「投入金片」+「金片沉入泉底，泉底浮起两枚刻着悬赏纹章的印记。」（按实际效果 `marks=2` 对齐，原句误写「一枚」）；石碑低语「古文字在石面上缓缓流动。」；深渊回响「一声声，唤着你的名字。」；受伤的冒险者「腿上缠着浸透暗红的布条。」；祭坛「凹槽吞下你的痛楚…卷轴」；老兵旧物「拿走钱袋」。
- 全表见 [B7 文本报告 §2](../research/2026-12-29-b7-text-lint.md#2-首跑与修复)。

### 2.4 实机文本探针

`tools/b7_text_probe.py`（233 行，复用 `e2e_b2.Ctx` + `b4_verb_bot.mjs`，bot `B7ProbeBot`，独立探针服 `-Xmx1G`）：RCON 开一局 → `room/enter/6` → 走「赤泉」「受伤的冒险者」「石碑低语」三条事件与「死战岔路」标题；客户端抓 chat/title，RCON 抓全量输出查旧词，日志查错。**22 项**：登录/开局 2 + 赤泉 6 + 受伤的冒险者 4 + 石碑低语 4 + 死战岔路 4 + 全部新消息不含 12 旧词 1 + 服务端日志无错 1。证据 `tests/evidence/b7-text-probe.txt`（含原样抓取与 113 行服务端日志：`Done (2.309s)`、`Stopping` 正常）。

### 2.5 改动面

- 新文件：`tools/lint_corpus.py`（297 行）、`tools/b7_text_probe.py`（233 行）、`tests/test_lint_corpus.py`、`tests/evidence/b7-lint-corpus.txt`、`tests/evidence/b7-text-probe.txt`、`docs/research/2026-12-29-b7-text-lint.md`、`docs/versions/v4-slice.6.md`。
- 改：`tools/textlint.py`（UI 档）、`game.json`（43 行文本）、`tools/stele.py`、`tools/build.py`、`tools/e2e_v4.py`、`tools/make_slice.py`（切片 6 README/常量）、`tests/test_slice.py`、`tests/test_e2e_v4.py`、`tests/test_build.py`、`.github/workflows/ci.yml`、根 `README.md`、项目 `README.md`、`docs/versions/README.md`、`docs/plans/2026-12-28-v4-taskboard.md`、`daily/2026-12-29.md`、`pack/`（文本重生成）、`dist/bounty-abyss-v4.0.0-slice.6.zip`。
- 回归脚本修复：`tools/e2e_b5.py`（进战斗/首领房后给 bot 抗性 V + 清怪 + `enter_safe`，修「被锈铁行尸击杀 → 死亡刻碑使 `ab_head` 偏移 → E3f–E6f 失败」偶发；失败现场留 `tests/evidence/b5-e2e-fail1-*`）；`tools/e2e_b4.py`（`reset_verb_env` 补 `tag @a remove ab_owner`，修残留 owner 标签）。

## 3. 验收判据与实测

| 判据 | 实测 | 结论 |
|---|---|---|
| 全量语料三档 lint 零违规、零未分类 | `python tools/lint_corpus.py`：`texts=1016 (stele=87 narrative=740 ui=189) violations=0 unclassified=0 problems=0`；`pack_components=1318` 零违规；证据 `tests/evidence/b7-lint-corpus.txt` | **PASS** |
| 离线：构建 + 语料测试 + 回归 | `test_lint_corpus.py` **178 PASS / 0 FAIL**；`test_build.py` PASS（`BUILD: 857 functions, 75 predicates, 983 files`）；`test_verb_ingame` 118；`test_confirm_ingame` 183；`test_flip_ingame` 101；`test_stele_ingame` 456；`test_echo_ingame` 149；`test_verb_texts` 2104/2104；`test_stele` 282；`test_stele_pool` 9/9；`test_stele_echo` 645；`test_resources` PASS；`gen_world --check` 10/10；`test_e2e_v4` 175 PASS；`test_e2e_b4 --final` 178 PASS；`test_e2e_b5 --final` 215 PASS | **PASS** |
| 实机：文本探针（Fabric 1.20.1 + mineflayer + RCON） | `tools/b7_text_probe.py`：**22 PASS / 0 FAIL**（赤泉 / 受伤的冒险者 / 石碑低语 / 死战岔路 新文案真实上屏；12 旧词 0 命中；服务端日志无错；`Done 2.309s` 干净停服）；证据 `tests/evidence/b7-text-probe.txt` | **PASS** |
| 实机：B2 回归 | `tools/e2e_b2.py`：91 PASS / 0 FAIL | **PASS** |
| 实机：B3 回归 | `tools/e2e_b3.py`：106 PASS / 0 FAIL | **PASS** |
| 实机：B4 回归 | `tools/e2e_b4.py`：**89 PASS / 0 FAIL**（清场补 `tag @a remove ab_owner` 后） | **PASS** |
| 实机：B5 回归 | `tools/e2e_b5.py`：**105 PASS / 0 FAIL**（修 bot 被行尸击杀偶发后；失败现场保留） | **PASS** |
| 切片包确定性与结构 | `make_slice.py` → `dist/bounty-abyss-v4.0.0-slice.6.zip`（996 条目，1,240,265 B，sha256 `d8a421859f3d1dbbc500dd12806f44013a67f99db38690475f5517d887d72cba`）；`test_slice.py` **54 PASS / 0 FAIL**；切片 1–5 的 zip 未被改动 | **PASS** |
| CI（GitHub Actions，Linux 离线） | run `52451020545`（`3108934`）/ `52452683779`（`6eddd1c` main）/ `52452727321`（tag `v4.0.0-slice.6`）→ `success` | PASS |
| 真人观感 / 文案审美 / 真人流程 | 未做（新事件文案的阅读手感与语义、`ui` 档放行后的界面语气、真人试玩） | **未验证** |
| `e2e_v4` 自动通关（M1-5） | 切片 2 遗留 1/20 次通关（不稳定），本切片未重跑（`test_e2e_v4.py` 175 PASS 保持） | **部分验证（不稳定）** |

## 4. 实机覆盖（`b7_text_probe.py`，22 项）

- 逐项见 `tests/evidence/b7-text-probe.txt`（90 行，含原样抓取与日志摘要）。
- **赤泉（6）**：标题「【赤泉】」、选项 2「投入金片」、选项 1/3「饮下泉水」「离开」、面板无旧词、离开结果「你绕开赤泉，继续前行。」、结果无旧词。
- **受伤的冒险者（4）**：标题、改写正文「一名冒险者靠着岩壁，腿上缠着浸透暗红的布条。」、选项、无旧词。
- **石碑低语（4）**：标题、正文「半埋的黑色石碑上，古文字在石面上缓缓流动。」、选项、无旧词。
- **死战岔路（4）**：标题/聊天含「岔路 · 死战」、新文案「死战开始——清空敌人后继续前行。」、无旧词「血战」、title 包大标题。
- **汇总（2）**：全部探针新渲染消息不含 12 个旧词；服务端日志无函数/命令错误。
- **真实 vs 模拟**：开局 `/trigger ab_start` 由 mineflayer 真实发命令；`room/enter/6`、`event/*` 选择用 RCON 触发（路径与 B2/B4 同）；文本由客户端真实接收。
- 复现：`python tools/b7_text_probe.py`（需探针服窗口；约 1 分钟；跑完停服）。

**收敛过程**：B7 首跑 `lint_corpus` → `game.json` 54 处问题（其余源 0）→ 46 对替换（12 旧名 + 34 事件）→ 归零；文本探针 22/0；e2e_b4 回归首轮 32 FAIL 是旧 `ab_owner` 标签残留（补 `tag @a remove ab_owner`）；e2e_b5 回归首轮 4 FAIL（E3f–E6f）是 bot 在战斗房被「锈铁行尸」击杀（死亡自动刻碑 → `ab_head` 偏移），补抗性 V + 清怪后 105/0；B2/B3 回归直接绿。

## 5. 复现

```powershell
Set-Location D:\Workspace\Mcproj\projects\bounty-abyss
$env:PYTHONIOENCODING='utf-8'
python tools\lint_corpus.py            # 1,016 条 + pack 全绿
python tests\test_lint_corpus.py       # 178 PASS
python tools\build.py
python tests\test_build.py             # PASS / 857 funcs / 75 preds / 983 files
python tests\test_confirm_ingame.py    # 183 PASS
python tests\test_flip_ingame.py       # 101 PASS
python tests\test_verb_ingame.py       # 118 PASS
python tests\test_stele_ingame.py      # 456 PASS
python tests\test_echo_ingame.py       # 149 PASS
python tests\test_verb_texts.py        # 9/9 节 2104/2104
python tests\test_stele.py             # 282 PASS
python tests\test_stele_pool.py        # 9/9 节
python tests\test_stele_echo.py        # 645 PASS
python tools\gen_world.py --check      # 10/10 rooms OK
python tools\make_slice.py             # -> dist\bounty-abyss-v4.0.0-slice.6.zip
python tests\test_slice.py             # 54 PASS
python tests\test_e2e_v4.py            # 175 PASS
python tests\test_e2e_b5.py --final    # 215 PASS
# 实机（需探针服空闲；-Xmx1G；跑完自动停服；约 1–4 分钟）
python tools\b7_text_probe.py          # 22 PASS / 0 FAIL
python tools\e2e_b2.py                 # 91 PASS / 0 FAIL（B2 回归）
python tools\e2e_b3.py                 # 106 PASS / 0 FAIL（B3 回归）
python tools\e2e_b4.py                 # 89 PASS / 0 FAIL（B4 回归）
python tools\e2e_b5.py                 # 105 PASS / 0 FAIL（B5 回归）
```

## 6. 未验证 / 限制

- **真人观感与语义**：机检是规则级；新事件文案的阅读手感/语义、`ui` 档放行后的界面语气未做读者测试；B1 的 18 条双读法仍待人工抽样复核。
- **覆盖边界**：实机探针只 4 条代表路径（3 事件 + 1 岔路）；其余事件、卡牌/敌人/遗物名只经离线 lint + grep，未逐条上屏。
- **规则边界**：`textlint` 是规则表 + 正则，规则之外的比喻/术语可能漏网；英文、数字、符号、命令/ID 不查；`pack/` 内文案只走宽松档（4 条风格规则）。
- **旧名保留处**：历史版本文档（v1–v3、slice.1–2）、历史证据（`tools/bot-e2e/evidence/2026-12-28-*`、b4/b5 证据）与旧 dist zip——有意保留以便追溯。
- **内容冻结**：B7 不改玩法/数值/ID/房间/命令；`game.json` 的机制说明与界面仍保留「金币/遗物/秘卷」术语（界面档放行）；事件叙述已清零。
- **自动通关**：`e2e_v4` 仍不稳定（历史 1/20），本切片未重跑；`test_e2e_v4.py` 175 PASS 保持。
- **后续**：B8 裂缝回廊、B9 存在型精英、B10 投词祭坛（可选）、游侠与九室、真人试玩、`e2e_v4` 调稳不在本切片。

## 7. 发布物

- `dist/bounty-abyss-v4.0.0-slice.6.zip`（996 条目，1,240,265 B，sha256 `d8a421859f3d1dbbc500dd12806f44013a67f99db38690475f5517d887d72cba`）
- `docs/versions/v4-slice.6.md`（本文）、`docs/research/2026-12-29-b7-text-lint.md`、`tests/evidence/b7-lint-corpus.txt`、`tests/evidence/b7-text-probe.txt`
- 新文件：`tools/lint_corpus.py`（297 行）、`tools/b7_text_probe.py`（233 行）、`tests/test_lint_corpus.py`
- 改动：`tools/textlint.py`（UI 档）、`game.json`（43 行：12 旧名 + 34 事件文案/选项）、`tools/stele.py`、`tools/build.py`、`tools/e2e_v4.py`、`tools/e2e_b4.py`、`tools/e2e_b5.py`、`tools/make_slice.py`、`tests/test_slice.py`、`tests/test_e2e_v4.py`、`tests/test_build.py`、`.github/workflows/ci.yml`、根 `README.md`、项目 `README.md`、`docs/versions/README.md`、`docs/plans/2026-12-28-v4-taskboard.md`、`daily/2026-12-29.md`、`pack/`
- 切片 1–5 的 zip 保留在 `dist/`，不再单独发 tag；切片 5 文档见 [v4-slice.5.md](v4-slice.5.md)。

## 8. 提交与 CI

- `3108934`：B7 文本 lint 全量接入（`tools/lint_corpus.py` / `textlint.py` UI 档 / `b7_text_probe.py` / `game.json` 43 行 / 引用同步 / `tests/test_lint_corpus.py` 178 PASS / 实机探针 22 PASS / 回归 91·106·89·105 / 切片 6 包与文档 / 报告）。
- 文档回填兼收口 `6eddd1c`；tag `v4.0.0-slice.6` 指向 `6eddd1c`；终记（本提交，见 `git log`）；push `origin/main` + tag。
- CI：run `52451020545`（`3108934`）/ `52452683779`（`6eddd1c` main）/ `52452727321`（tag）→ `success`（Linux 离线：Bounty Board + Bounty Abyss 构建/不变量 + V4 模板/资源包/碑文/池/回响/动词/确认/翻面/文本/切片 6 全链）。
- 注（并行会话碰撞与重写）：回填首次提交 `f61847f` 混入并行进行中的 B8（裂缝回廊）未提交改动（pack/build/测试 83 文件），CI run `52451479353` failure；随即 `git reset --soft 3108934` 后仅收 4 个 B7 文档重提为 `6eddd1c`，并以 `--force-with-lease` 覆盖远端（`f61847f` 作废，勿引用）；B8 改动完整留在工作树，由该会话在切片 7 另行提交。
