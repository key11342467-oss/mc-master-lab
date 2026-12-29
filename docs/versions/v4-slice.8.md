# V4 切片 8 · 存在型精英（4.0.0-slice.8）

> 状态：**B9 已离线验证 + 探针服实机 E2E 48 项 PASS**（全量离线测试绿 + 语料 1,052 条零违规 + pack 916 函数 / 1,042 文件 + 切片包重建一致）；**B8 裂缝回廊仍未做实机 E2E**（见 `v4-slice.7.md`）；真人试玩、肉眼观感与完整通关流程仍未验。
> 日期：2026-12-29（Asia/Shanghai）· Minecraft Java 1.20.1 · 数据包 `pack_format 15`
> 基线：`v4.0.0-slice.7`（`12f0c2c`，B8 裂缝回廊）→ 本切片 · 目标：**B9 存在型精英**（每幕第一次进精英房时出现一个按节律换姿态、可安抚的存在）
> 依据：[V4 任务板](../plans/2026-12-28-v4-taskboard.md) 卷二 B9；[B9 委派卡](../../.tools/b9/delegation-card.md)（本地工作卡）；[B9 实机证据](../../projects/bounty-abyss/tests/evidence/b9-e2e-playthrough.txt)

## 1. 相比切片 7 的增量

| 项 | 切片 7 | 切片 8 |
|---|---|---|
| 玩法 / 结构 | 三幕 2 普通 + 1 首领阶段、岔路五选三、事件/商店/休整、B8 裂缝回廊 | **+ 存在型精英**：每幕第一次进精英房时房间中央出现一个「存在」；**不改战斗数值、不新增阶段、不改原有路线奖励与阶段推进** |
| 新增触发器 | `ab_start` … `ab_word` | **+ `ab_soothe`**（1 安抚 / 2 摆脱；可点聊天栏按钮或 `/trigger ab_soothe set 1|2`） |
| 状态 | `ab_rift1/2/sel/fight/on/gate` 6 槽 | **+ 4 槽**：`ab_presence`（当前存在所属幕 0..3）、`ab_pres_pose`（0..2）、`ab_pres_beat`（距下一拍 tick）、`ab_pres_done`（已处理到第几幕） |
| 存在 | — | 每幕一位：第一幕「借光者」（点灯 / 低首 / 远望，低首=可安抚）；第二幕「未完成的婚礼」（迎宾 / 起舞 / 静默，静默=可安抚）；第三幕「折叠者」（展开 / 合拢 / 静止，静止=可安抚）。armor_stand，不可见/无敌/无重力/静音/持久，位于精英房中央 (2061.5, 253.5, 2045.5) |
| 节律 | — | 每 80 tick（4 秒）一拍：姿态 0→1→2→0 循环；动作栏播报 `名字 · 姿态`；停在可安抚姿态时播提示与可点 `[ 安抚 ]` / `[ 摆脱 ]` 按钮 |
| 安抚成功 | — | `ab_soothe set 1` 且姿态匹配：成功文案 → `relic/grant_random`（遗物集齐则 +10 金币并提示）→ `ab_pres_done = 当前幕` → 清状态与实体；每幕只能安抚/处理一次 |
| 错拍 | — | `ab_soothe set 1` 且姿态不匹配：惊动文案 → 姿态回 0、节拍重置 80 tick、实体保留、无奖励 |
| 摆脱 | — | `ab_soothe set 2`：摆脱文案 → `ab_pres_done = 当前幕` → 清状态与实体；**无奖励**；无存在时触发只回 `none` 文案 |
| 清场 / 新局 | — | `route/cleared` 开头调 `presence/vanish`（清场文案、姿态/节拍清零、`done=幕`、杀实体）；`run/start`（`reset_scores` 后）与 `run/cleanup` 调 `presence/cleanup`（4 槽清零 + 杀实体） |
| 文案 | 1,016 条 | 新增 `presence` 6 组文案（名字/姿态/动作栏/提示/结果等）+ 提示文字，全部过 `textlint`；全量 1,052 条（stele 87 / narrative 752 / ui 213）零违规 + pack 1,368 组件 0 违规 |
| 离线测试 | 895 函数 / 1,021 文件 | **916 函数 / 75 谓词 / 1,042 文件**（pack 共 1,052 个文件）；`test_build` 288 PASS、新增 `test_presence_ingame` 239 PASS |
| 实机 | B8 未实机 | **新增 `tools/e2e_b9.py`：探针服 + mineflayer 真实 `/trigger`，48 PASS / 0 FAIL（61.9 秒）**；B8 与 B2–B5 本切片未重跑 |
| 切片包 | 1,034 条目 / 1,259,909 B | **1,055 条目 / 1,271,702 B**（sha256 `3ab6319862b4dbcca7dda8c3dcb3b411a195f7643a8ed54a7d5119cc5deae712`；README 更新为切片 8） |
| CI | 切片 6 | 切片步骤切到 **slice.8**；仍全离线 |

## 2. 设计

**一句话**：每个精英房里住着一个只在某一拍肯回应你的「存在」——看它、等它、在正确的那一拍安抚它，拿一件遗物；或者干脆摆脱它。

### 2.1 配置 `game.json.presence`

- `rhythm: 80`、`room: "elite"`、`anchor: [13.5, 2.5, 13.5]`（相对精英房原点 → 绝对坐标 (2061.5, 253.5, 2045.5)）。
- `acts` 键 "1"/"2"/"3"，各含 `name`、`poses`（3 个）、`soothe_pose`、`actionbar`（含 `{pose}`）、`spawn_line`、`prompt`、`soothe_ok`、`disturb`、`dismiss`、`vanish`、`none`。
- `tools/presence_ingame.py` 的 `validate_presence(game)` 校验配置（函数文本过 `textlint` 的 narrative/ui 两档），`build(pack, game)` 生成 21 个函数。

### 2.2 状态机

1. **生成**：`route/arrive_elite`（分母版/精英版到达入口）末行加 `function abyss:presence/spawn`。`spawn` 先清理旧实体与状态；若 `ab_pres_done == #run ab_act` 则不生成；否则按 `#run ab_act` 调 `presence/begin/{1|2|3}`：设 `ab_presence=幕`、`pose=0`、`beat=rhythm`，summon `armor_stand`（Tags `ab_presence`，带 `CustomName`、`Invisible`、`NoGravity`、`Invulnerable`、`Silent`、`PersistenceRequired`），播标题、`spawn_line` 与首次 `pose_bar`。
2. **节律**：`run/tick` 在 `ab_phase == 1` 且 `ab_presence 1..3` 时每 tick 调 `presence/tick` → `beat -= 1`；`beat ≤ 0` → `presence/beat`：`pose += 1`（3.. 归 0）、`beat = rhythm`、重播 `pose_bar`，并在此拍 `pose == soothe_pose` 时调 `presence/prompt/{aid}`。
3. **提示**：`prompt/{aid}` 发提示文案 + 可点按钮 `[ 安抚 ]`（`/trigger ab_soothe set 1`）与 `[ 摆脱 ]`（`/trigger ab_soothe set 2`）。
4. **安抚**：`player/triggers` 的 `ab_soothe 1..` → `presence/soothe`：`2` → `dismiss`，否则 `try`；无存在 → `none`；有存在 → `attempt`：按当前幕与 `soothe_pose` 比较，命中 → `soothe_ok` → `presence/reward`；未命中 → `disturb`。
5. **成功奖励**（`reward`）：`ab_pres_done = ab_act`，`ab_presence=0`、`pose=0`、`beat=0`，杀实体；`function abyss:relic/grant_random`；若 `#ok == 0`（遗物集齐）→ +10 金币并提示；每次成功发一条 `soothe_ok` 文案。
6. **摆脱**（`dismiss_ok`）：文案 + `ab_pres_done = ab_act` + 清状态 + 杀实体 + `beacon.deactivate` 音效，无奖励。
7. **清场**：`route/cleared` 第一行 `function abyss:presence/vanish`。有存在时按幕播 `vanish` 文案、`pose/beat=0`、`ab_pres_done=ab_act`、杀实体、`ab_presence=0`。
8. **新局清理**：`run/start` 在 `run/reset_scores` 后调 `presence/cleanup`；`run/cleanup` 也调 `presence/cleanup` —— 4 槽清 0 + 杀所有 `ab_presence` 实体。`PRESENCE_STATE_OBJECTIVES` 4 项并入 `STATE_OBJECTIVES`（load 零初始化 + reset_scores 清零），`VALIDATE_CONFIG` 的必填键新增 `presence`。

### 2.3 文案与 lint

- 新增 `presence_ingame.py` 文本走 `textlint`（名字/姿态/提示/结果按 narrative 或 ui 档校验）；`lint_corpus.py` 新增 `presence` 分类规则（2 条 narrative 路径规则 + 8 个 UI 字段）。
- 全量：`[OK] texts=1052 (stele=87 narrative=752 ui=213) violations=0 unclassified=0 problems=0 pack_components=1368`。

## 3. 验收判据与实测

| 判据 | 实测 | 结论 |
|---|---|---|
| 离线构建 + 函数/文件计数 | `python tools/build.py`：`BUILD: 916 functions, 75 predicates, 1042 files`；`test_build.py` 288 PASS | **PASS** |
| B9 配置与行为（离线） | 新增 `tests/test_presence_ingame.py`：**239 PASS, 0 FAIL**（配置正反例、21 函数、spawn/pose 80 tick 节律、安抚命中/惊动/摆脱/消失/清场/遗物只发一次/金币回退 + lint 分类） | **PASS** |
| 基线测试更新 | `test_verb_ingame` 118 PASS、`test_lint_corpus` 178 PASS、`test_flip_ingame` 101 PASS、`test_build` 288 PASS、`test_slice` 53 PASS；全量 14 个离线脚本 exit 0（confirm 183 / echo 149 / resources 39 / stele 283 / stele_echo 8/8 / stele_ingame 456 / stele_pool 9/9 / verb_texts 2104/2104） | **PASS** |
| 语料 lint | `violations=0 unclassified=0 problems=0`（1,052 条 + pack 1,368 组件） | **PASS** |
| 实机 B9（`tools/e2e_b9.py`） | **48 PASS / 0 FAIL / 48**（exit=0，61.9 秒）：真实探针服 + mineflayer 玩家 `PresenceB9Bot` 发 `/trigger ab_start` / `ab_abandon` / `ab_soothe set 1|2`；A 静态（配置/21 函数/接线行）→ B 第二幕生成（位置/NBT/spawn 播报/三拍节律/prompt）→ C 命中安抚（成功文案/遗物+1/`done=2`/实体消失/同局不再生成）→ D 错拍惊动（文案/pose→0/beat 重置/实体在/奖励不变）→ E 摆脱（文案/`done=2`/无奖励）→ F 无存在触发 `none`（1/2）→ G `route/cleared`→`vanish`、`run/cleanup` 清零、新局可再召唤、第一幕借光者完整安抚成功（遗物+1） | **PASS** |
| 切片包确定性与结构 | `make_slice.py` → `dist/bounty-abyss-v4.0.0-slice.8.zip`：**1,055 条目 / 1,271,702 B**，sha256 `3ab6319862b4dbcca7dda8c3dcb3b411a195f7643a8ed54a7d5119cc5deae712`；`test_slice.py` PASS；切片 1–7 zip 未被改动 | **PASS** |
| 实机：B8 裂缝回廊 | 仍未跑（见 v4-slice.7.md 边界）；本切片未补 E2E | **未验证** |
| 实机：B2–B5 / 文本探针回归 | 本切片未重跑；引用切片 6 发布记录（91/106/89/105/22） | **未验证（本切片）** |
| 真人观感 / 真人流程 | 未做（真人点击 `[ 安抚 ]` / `[ 摆脱 ]`、真人完整战斗清场→`route/cleared` 自然链路、act3 折叠者实机分支、遗物集齐改发 10 金币分支均未验） | **未验证** |

## 4. 改动面

- 改：`projects/bounty-abyss/game.json`（新增 `presence` 块）；`tools/build.py`（+`import presence_ingame`、`TRIGGERS` +`ab_soothe`、`PRESENCE_STATE_OBJECTIVES`、`validate_config` 必填 `presence`、`player/triggers`、`run/tick`、`run/start`、`run/cleanup`、`route/arrive_elite`、`route/cleared`、`build_presence`/`build_all`）；`tools/lint_corpus.py`（presence 分类规则）；`pack/` 重新生成（+21 个 `presence/*` 函数，8 处接线函数更新）；`tests/test_verb_ingame.py`、`tests/test_lint_corpus.py`、`tests/test_flip_ingame.py`、`tests/test_slice.py`（计数更新）；`tools/make_slice.py`（切片 8 常量 + README）；`.github/workflows/ci.yml`（slice.8 指针）；`docs/plans/2026-12-28-v4-taskboard.md`、`docs/versions/README.md`、根 `README.md`、`projects/bounty-abyss/README.md`、`daily/2026-12-29.md`。
- 新：`projects/bounty-abyss/tools/presence_ingame.py`、`projects/bounty-abyss/tests/test_presence_ingame.py`、`projects/bounty-abyss/tools/e2e_b9.py`、`projects/bounty-abyss/tests/evidence/b9-e2e-{playthrough.txt,rcon.jsonl,bot.jsonl,server.log}`、`docs/versions/v4-slice.8.md`（本文）、`dist/bounty-abyss-v4.0.0-slice.8.zip`。
- 注：`tests/test_slice.py` 的 shipped-zip 快照比对改为「仅当已发布切片 manifest 的 `counts.datapack` == 当前 pack 文件数时才做逐字节比对，否则 SKIPPED」——切片 7 快照 1,031 vs 当前 1,052，按切片 8 重切。

## 5. 复现

```powershell
Set-Location D:\Workspace\Mcproj\projects\bounty-abyss
$env:PYTHONUTF8='1'; $env:PYTHONIOENCODING='utf-8'
python -X utf8 tools\build.py                 # BUILD: 916 functions, 75 predicates, 1042 files
python -X utf8 tools\lint_corpus.py --quiet   # texts=1052 violations=0 unclassified=0
python -X utf8 tests\test_presence_ingame.py  # 239 PASS
python -X utf8 tests\test_build.py            # PASS
python -X utf8 tests\test_slice.py            # PASS
python -X utf8 tools\e2e_b9.py                # 48 PASS / 0 FAIL（需探针服，java 空闲时）
python -X utf8 tools\make_slice.py            # -> dist\bounty-abyss-v4.0.0-slice.8.zip
```

## 6. 未验证 / 限制

- **实机未覆盖**：真实战斗全灭自然触发 `run/cleared`→`route/cleared` 的链路（E2E 直接调等价 `route/cleared` 入口）；真人客户端点击 `[ 安抚 ]` / `[ 摆脱 ]`（只验了生成 clickEvent 与 bot 实发 `/trigger`）；遗物集齐改发 10 金币分支；第三幕「折叠者」实机分支（离线生成/校验覆盖）；真实走门与完整通关流程。
- **B8 裂缝回廊**仍无实机 E2E（菜单点击 / 双波清场 / 额外奖励 / 奇遇·商店返回战斗）；本切片未补 B2–B5 实机回归；`e2e_v4` 自动通关稳定性仍是独立 TODO。
- **多人并发**：存在状态与既有的 `#run` 一样是全局单份档案，多人未定义。
- 文本按 pack 宽松档（4 条风格硬规则）扫描 + 配置文本按 narrative/ui 校验，未做读者测试与语感评测。
- 真人观感（存在不可见 armor_stand 只有动作栏/聊天栏反馈、提示节奏、节拍 4 秒的手感）未验证。

## 7. 发布产物

- `dist/bounty-abyss-v4.0.0-slice.8.zip`：1,055 条目，1,271,702 B，sha256 `3ab6319862b4dbcca7dda8c3dcb3b411a195f7643a8ed54a7d5119cc5deae712`
- `docs/versions/v4-slice.8.md`（本文）
- git tag `v4.0.0-slice.8`（提交与 CI 见 daily/2026-12-29.md 与任务板）
- 切片 1–7 的 zip 保留在 `dist/`，不再单独发 tag；切片 7 文档见 [v4-slice.7.md](v4-slice.7.md)
