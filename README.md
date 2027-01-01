# Minecraft 大师工坊 · mc-master-lab

> 每天交一个能跑/能验的作品；每 7 天合并一次；研究、实作、证据都留在仓库里。  
> 起始日：2026-12-27 · 远程仓库：`key11342467-oss/mc-master-lab`（公开）

## 当前主线：《鲸落 Whale Fall》0.2（2027-01-01，方向待用户确认）

新独立端：**Forge 1.20.1** 模组整合包 + 自研数据包《鲸落》。一句话钩子：**每次死亡不是结束，而是一次换命——旧身家当留在原地，左手带一件东西去 900 格外的远岸重生**，每世抽一个「命格」（8 种），带不走的东西留在「回潮匣」等你来取。

- 设计稿：[docs/design/2026-12-31-whale-fall.md](docs/design/2026-12-31-whale-fall.md)（含方向取舍、已落地/下一步、如实写出的已知限制）
- **今日已交付（切片 0.2·终局）**：数据包 `projects/whalefall/pack/`（64 文件；真源 `tools/build.py`）——鲸歌残片（4 张原版箱子战利品表追加池）→ `/trigger wf_forge` 铸「鲸歌号角」→ 深海 `/trigger wf_blow` 唤 300 血 Boss「鲸灵」→ 击杀得「鲸灵之心」+3 鲸歌 → 结局二选一 `/trigger wf_stay`（永久潮涌能量）/ `/trigger wf_again`（+5 鲸歌并再落潮）；子代理复核后修正了 Boss 区块保活（forceload + `wf_fid`）、结局互斥、`win_nobody` 与断言收紧；**Forge 47.3.1 + mineflayer 端到端 67/67 PASS**；整合包 `projects/whalefall/dist/whalefall-0.2.0.mrpack`（27 模组哈希 27/27 核对，45,937 B）；静态校验 12/12；证据 `projects/whalefall/evidence/2027-01-01/e2e-whalefall-67of67.txt`
- **前一日（切片 0.1·换命）**：35 函数数据包，E2E 38/38 PASS，`whalefall-0.1.0.mrpack`（证据 `projects/whalefall/evidence/2026-12-31/e2e-whalefall-38of38.txt`）
- 当日记录：[daily/2027-01-01.md](daily/2027-01-01.md)、前一日 [daily/2026-12-31.md](daily/2026-12-31.md)
- **未验证**：PCL 真机导入客户端、真人试玩（"前 30 分钟想不想来第二世"）；模组组合实际运行待实机确认；0.2 终局 Boss 战手感与数值平衡（机器人验规则层）
- 说明：方向未获用户明确确认前，底座（Forge 实例/打包/e2e/仓库骨架）与具体玩法解耦，换方向可复用

## 方向调研（2026-12-30）

用户已叫停 Bounty Abyss（不再修 bug、不再切片）。现阶段先做同类整合包深度调研，再定新独立端的方向。

- 深度调研：[research/整合包深度调研-2026-12.md](research/整合包深度调研-2026-12.md)（35 个来源；《愚者》《落幕曲》《涟漪之篇》+ 7 个同类头部包）
- 结论速览：头部包靠“一句话钩子 + 前 30 分钟爽点 + 完整成长线 + 持续更新”，不是模组堆量；10 个样本中 9 个用 Forge（1.19.2/1.20.1）。下一款默认底座改为 **Forge 1.20.1** 独立实例，不再沿用 Bounty Abyss。
- 证据卡与复核脚本为本地临时文件（`_tmp/`，不入库）；报告内已附来源表与实测数字。

## 已停止主线：悬赏深渊 · Bounty Abyss（2026-12-30 用户叫停）

**Minecraft Java 1.20.1 数据包 roguelike**：固定竞技场、三幕九场战斗、**44 张秘卷**（剑士 30 张 / 游侠 44 张，双职业可选）与 4 条流派协同、**8 种精英词缀**（含分裂/荆棘）、**33 种敌人行为**、三首领（**二阶段 65% / 三阶段 35%**）、每幕第 2 波后的三选一岔路（死战/精英/休整/事件/商店）、**20 个事件、20 件遗物、10 条契约（全部生效）、60 条图鉴、8 节点觉醒树、每日深渊**，以及每局可累积的「深渊印记」。旧版 Bounty Board 玩法太薄，2026-12-27 起按用户要求重做，并逐版迭代到 **V6**。

- 当前稳定版本：**V3 · 奇遇与遗物**（`3.0.0`）；当前预览：**V4 世界化切片 12 · 内容与成长**（`4.0.0-slice.12`）→ 路线与进度：[docs/versions/README.md](docs/versions/README.md)
- 玩法说明：[projects/bounty-abyss/README.md](projects/bounty-abyss/README.md)
- 发布包：`projects/bounty-abyss/dist/bounty-abyss-v3.0.0.zip`（稳定版）· `projects/bounty-abyss/dist/bounty-abyss-v4.0.0-slice.12.zip`（V4 切片 12 预览；切片 1–11 zip 保留）
- 版本记录：[docs/versions/v3.md](docs/versions/v3.md) · [V2](docs/versions/v2.md) · [V1](docs/versions/v1.md) · [V4 切片 12 · 内容与成长](docs/versions/v4-slice.12.md) · [V4 切片 11 · 内容层与侧栏](docs/versions/v4-slice.11.md) · [V4 切片 10 · 九区模板](docs/versions/v4-slice.10.md) · [切片 9 · 投词祭坛](docs/versions/v4-slice.9.md) · [切片 8 · 存在型精英](docs/versions/v4-slice.8.md) · [切片 7 · 裂缝回廊](docs/versions/v4-slice.7.md) · [切片 6 · 文本整肃](docs/versions/v4-slice.6.md) · [切片 5 · 确认与翻面](docs/versions/v4-slice.5.md) · [切片 4 · 动词层](docs/versions/v4-slice.4.md) · [切片 3 · 回响](docs/versions/v4-slice.3.md) · [切片 2 · 碑林](docs/versions/v4-slice.2.md) · [切片 1（已被取代）](docs/versions/v4-slice.1.md)
- 下一版任务板：[docs/plans/2026-12-28-v4-taskboard.md](docs/plans/2026-12-28-v4-taskboard.md)（V4 碑林远征 · 世界化重塑 × 碑名移植；长线施工清单与 DSH 稳定护栏）

## 历史作品（Day 1）：每日悬赏令

**每日悬赏令 · Bounty Board**：Java 1.20.1 数据包，每名玩家每 24000 tick 获得一个击杀悬赏，完成后领奖，每天可重选一次。配置驱动生成，无需 Mod。

- 使用说明：[projects/bounty-board/README.md](projects/bounty-board/README.md)
- 可直接使用：`projects/bounty-board/pack/` 或 `projects/bounty-board/dist/bounty-board-1.0.0.zip`
- 证据摘要：[projects/bounty-board/tests/EVIDENCE-2026-12-27.md](projects/bounty-board/tests/EVIDENCE-2026-12-27.md)
- 当日记录：[daily/2026-12-27.md](daily/2026-12-27.md)

### 验收结果（2026-12-27）

| 判据 | 实测 | 结论 |
|---|---|---|
| 生成器单测（概率分布、产物一致性、命名与命名空间校验等 6 项） | `python -m unittest ...` → 6 tests OK | PASS |
| 实机回归：Java 17.0.12 + Fabric Loader 0.20.1 + MC 1.20.1 + Fabric API 0.92.13 + Carpet 1.4.112，Carpet 假人 + RCON | `e2e_rcon.py` → **21/21 checks passed** | PASS |
| 数据包可在服务端加载（`datapacks` 列出并启用，objective 创建） | 原版 1.20.1 服务端与 Fabric 服务端均加载成功 | PASS |
| GitHub Actions CI（离线 6 项单测 + 打包校验） | run [52076677604](https://github.com/key11342467-oss/mc-master-lab/actions/runs/52076677604) → `success`（2026-12-27T07:43:25Z） | PASS |
| 真实客户端画面/音效、真实战斗击杀、间接击杀归因、26.x 兼容 | 本次未覆盖 | **未验证** |

> 证据边界写在项目 README §8 与架构笔记 §5；不要把它当成"真实客户端实测"。

### 验收结果（2026-12-28 · Bounty Abyss V3）

| 判据 | 实测 | 结论 |
|---|---|---|
| 生成器与离线不变量（含 1 万局地图模拟） | `tests/test_build.py` → **222 PASS / 0 FAIL**；581 函数 / 69 谓词 / 653 文件 | PASS |
| V3 实机场景（Carpet 假人 + RCON） | `tests/e2e_v3.py` → **106 PASS / 0 FAIL**（岔路/事件/遗物/商店全路径） | PASS |
| V2 场景回归 | `tests/e2e_v2.py` → **48 PASS / 0 FAIL** | PASS |
| 整局流程回归（含岔路/事件/商店） | `tests/e2e_rcon.py` → **44 PASS / 25 步**，印记 363 → 392 | PASS |
| 发布包 | `dist/bounty-abyss-v3.0.0.zip`，653 条目，249,868 字节 | PASS |
| 真实客户端自动化原型（Mineflayer） | 离线登录/聊天/标题/音效 PASS；actionbar HUD 与真实战斗击杀归因 FAIL，未复测 V3 | **部分验证** |
| 真人手感、时长与按钮/界面观感 | 未做真人试玩 | **未验证** |

> 证据与复现命令见 [docs/versions/v3.md](docs/versions/v3.md) §4 与 [docs/research/2026-12-28-client-e2e.md](docs/research/2026-12-28-client-e2e.md)。

### 验收结果（2026-12-29 · V4 世界化切片 2 · 碑林）

| 判据 | 实测 | 结论 |
|---|---|---|
| 离线不变量 + 碑文系统（B1 引擎 / B2 语料 / 数据包接线） | `test_build.py` **278 PASS**；`test_stele.py` **282 PASS**；`test_stele_pool.py` PASS（9/9 节）；`test_stele_ingame.py` **456 PASS**；`test_resources.py` PASS；`gen_world.py --check` 10/10 | PASS |
| 切片包确定性与结构 | `make_slice.py` → `dist/bounty-abyss-v4.0.0-slice.2.zip`（770 条目，1,104,052 B，sha256 `391e8eb5…00e40e`）；`test_slice.py` **54 PASS / 0 FAIL** | PASS |
| CI（GitHub Actions，Linux 离线） | run [52377122065](https://github.com/key11342467-oss/mc-master-lab/actions/runs/52377122065) → `success`（2026-12-28T20:17:01Z）（`ed7e096`） | PASS |
| B2 营地碑林实机（Fabric 1.20.1 + Carpet + Mineflayer，RCON 驱动） | `tools/e2e_b2.py`：**91 PASS / 0 FAIL**（胜/败/放弃/静默四种刻碑、回绕、读碑、空槽/越界、重启持久、advancement 探针、干净停服） | PASS |
| 自动通关 `e2e_v4.py`（M1-5） | 6 轮 20 次 attempt 仅 1 次通关（03:16，attempt 2 到达第二幕·1 阶段、覆盖 6/6）；03:22/03:33/03:48/03:55 各 0/3、04:02 0/5 → 稳定性待调优；`test_e2e_v4.py` 175 PASS | **部分验证（不稳定）** |
| 真机右键碑身、碑文观感、真人试玩、多人 | 未做（右键用 `advancement grant` 验函数链；`/trigger ab_read` 兜底） | **未验证** |

> 证据与复现见 [docs/versions/v4-slice.2.md](docs/versions/v4-slice.2.md) §6；B2 实机日志 `projects/bounty-abyss/tests/evidence/b2-e2e-*`；设计/实现报告 `docs/research/2026-12-29-b2-stele-grove.md`、`2026-12-29-b2-stele-pool.md`。

### 验收结果（2026-12-29 · V4 世界化切片 3 · 回响）

| 判据 | 实测 | 结论 |
|---|---|---|
| 离线：构建 + 三回响接线 + 实词映射 + 回归 | `test_build.py` **279 PASS**（`BUILD: 682 functions, 75 predicates, 761 files`）；`test_stele_echo.py` **645 PASS**（8/8 节）；`test_echo_ingame.py` **149 PASS**；`test_stele.py` 282；`test_stele_pool.py` 9/9 节；`test_stele_ingame.py` 456；`test_resources.py` PASS；`gen_world.py --check` 10/10 OK | PASS |
| B3 三回响实机（Fabric 1.20.1 + Carpet + Mineflayer + RCON） | `tools/e2e_b3.py`：**106 PASS / 0 FAIL**（无碑开局 / 自去停 / 未竟急 / 终章缓 / 裂纹累计 / 上局回响留场 / 重进持久 / 断线静默 / 白碑常速 / 清场） | PASS |
| B2 回归（B3 改动后） | `tools/e2e_b2.py`：**91 PASS / 0 FAIL**（05:06） | PASS |
| 切片 3 包 | `make_slice.py` → `dist/bounty-abyss-v4.0.0-slice.3.zip`（774 条目，1,108,577 B，sha256 `9f4a40a4…5512ce`）；`test_slice.py` **54 PASS / 0 FAIL**；切片 1/2 zip 未被改动 | PASS |
| 真人观感 / 真机右键碑身 / 多人 | 未做（浮字大小位置、游荡的灯走位、裂纹可见度、真人右键读碑、多人并发均未人工验收） | **未验证** |
| `e2e_v4` 自动通关（M1-5） | 切片 2 遗留 1/20 次通关（不稳定），切片 3 未重跑；`test_e2e_v4.py` 175 PASS 仍在 | **部分验证（不稳定）** |

> 证据与复现见 [docs/versions/v4-slice.3.md](docs/versions/v4-slice.3.md) §5；B3 实机日志 `projects/bounty-abyss/tests/evidence/b3-e2e-*`；研究/实现报告 `docs/research/2026-12-29-b3-echo.md`、实词表 `docs/research/2026-12-29-b3-echo-words.md`；切片 3 说明见 [docs/versions/v4-slice.3.md](docs/versions/v4-slice.3.md)。

### 验收结果（2026-12-29 · V4 世界化切片 4 · 动词层）

| 判据 | 实测 | 结论 |
|---|---|---|
| 离线：构建 + 文本 + 动词层接线 + 回归 | `test_build.py` PASS（`BUILD: 743 functions, 75 predicates, 869 files`）；`test_verb_texts.py` **9/9 节 2104/2104**；`test_verb_ingame.py` **118 PASS**；`test_stele_ingame.py` 456；`test_echo_ingame.py` 149；`test_e2e_v4.py` 175；`test_e2e_b4.py --final` 178；`test_slice.py` 54；`gen_world.py --check` 10/10 | PASS |
| B4 动词层实机（Fabric 1.20.1 + Carpet + Mineflayer + RCON） | `tools/e2e_b4.py`：**89 PASS / 0 FAIL**（A–I 九组 + 部署/启停共 89 项；含真实右键 D3（mineflayer `use_entity` → `player_interacted_with_entity` → 单 criterion 进度 `abyss:verb_touch_m_6` → `touch/6/m`）；4 次刻碑（放弃/静默/终章/未竟）+ 4 道裂纹） | PASS |
| B2 回归（B4 改动后） | `tools/e2e_b2.py`：91 PASS / 0 FAIL | PASS |
| B3 回归（B4 改动后） | `tools/e2e_b3.py`：106 PASS / 0 FAIL | PASS |
| 切片 4 包 | `make_slice.py` → `dist/bounty-abyss-v4.0.0-slice.4.zip`（882 条目，1,170,835 B，sha256 `318d4d92…eccfd4`）；`test_slice.py` **54 PASS / 0 FAIL**；切片 1–3 zip 未被改动 | PASS |
| 真人观感 / 真人鼠标右键 / 多人 | 未做（浮字大小位置、滑石等待手感、HUD 第 7 行观感、真人鼠标右键/踩踏、多人并发；协议层真实右键 D3 已过） | **未验证** |
| `e2e_v4` 自动通关（M1-5） | 切片 2 遗留 1/20 次通关（不稳定），切片 4 未重跑；`test_e2e_v4.py` 175 PASS 仍在 | **部分验证（不稳定）** |

> 证据与复现见 [docs/versions/v4-slice.4.md](docs/versions/v4-slice.4.md) §5；B4 实机日志 `projects/bounty-abyss/tests/evidence/b4-e2e-*`；研究/实现报告 `docs/research/2026-12-29-b4-verb.md`、文本 `docs/research/2026-12-29-b4-verb-texts.md`、实机 `docs/research/2026-12-29-b4-verb-e2e.md`。

### 验收结果（2026-12-29 · V4 世界化切片 5 · 确认与翻面）

| 判据 | 实测 | 结论 |
|---|---|---|
| 离线：构建 + 确认/翻面接线 + 文本 + 回归 | `test_build.py` PASS（`BUILD: 857 functions, 75 predicates, 983 files`）；`test_confirm_ingame.py` **183 PASS**；`test_flip_ingame.py` **101 PASS**；`test_e2e_b5.py --final` **215 PASS**；`test_verb_ingame.py` 118；`test_stele_ingame.py` 456；`test_echo_ingame.py` 149；`test_verb_texts.py` 9/9 节 2104/2104；`test_e2e_v4.py` 175；`test_e2e_b4.py --final` 178；`test_slice.py` 54；`gen_world.py --check` 10/10 | PASS |
| B5/B6 实机（Fabric 1.20.1 + Carpet + Mineflayer + RCON） | `tools/e2e_b5.py`：**105 PASS / 0 FAIL**（A–G 七组 + 部署/启停：九词/九簇/额度 2、说词静默、滑石 50 tick 翻面、已翻不重翻、满 2 间第 3 间不翻、按房保留、收局清场但方块留到下一局、`/reload` 词保留、9 房改动格数 133/16/1127/25/8/10/49/2/2 + 抽样格 + 72 保护格 + 浮字 NBT） | PASS |
| B2 / B3 / B4 回归（B5/B6 改动后） | `tools/e2e_b2.py`：91 PASS / 0 FAIL；`tools/e2e_b3.py`：106 PASS / 0 FAIL；`tools/e2e_b4.py`：89 PASS / 0 FAIL | PASS |
| 切片 5 包 | `make_slice.py` → `dist/bounty-abyss-v4.0.0-slice.5.zip`（996 条目，1,239,060 B，sha256 `dbcd0b59…68e0ef`）；`test_slice.py` **54 PASS / 0 FAIL**；切片 1–4 zip 未被改动 | PASS |
| 真人观感 / 真人鼠标右键 / 多人 | 未做（里侧材质观感、翻面浮字/音效、HUD 第 8 行观感、真人右键/踩踏、多人并发均未人工验收） | **未验证** |
| `e2e_v4` 自动通关（M1-5） | 切片 2 遗留 1/20 次通关（不稳定），切片 5 未重跑；`test_e2e_v4.py` 175 PASS 仍在 | **部分验证（不稳定）** |

> 证据与复现见 [docs/versions/v4-slice.5.md](docs/versions/v4-slice.5.md) §5；B5/B6 实机日志 `projects/bounty-abyss/tests/evidence/b5-e2e-*`；研究/实现报告 `docs/research/2026-12-29-b5-confirm-flip-e2e.md`、世界勘察 `docs/research/2026-12-29-b5-world-survey.md`。

### 验收结果（2026-12-29 · V4 世界化切片 6 · 文本整肃）

| 判据 | 实测 | 结论 |
|---|---|---|
| 全量语料三档 lint | `lint_corpus.py`：**1,016 条**（碑文 87 / 叙事 740 / 界面 189）+ `pack/` 1,318 组件 → **0 违规 / 0 未分类**（首跑 `game.json` 54 处问题）；`test_lint_corpus.py` **178 PASS**；证据 `tests/evidence/b7-lint-corpus.txt` | PASS |
| 文本改写与引用同步 | `game.json` **43 行改动**（46 对替换）：**12 个旧名**（饮血者→饮锋者、血契→赤契、锈铁弓手→锈铁弓兵、余烬刽子手→余烬行刑官、第一滴血→第一道旧伤、沸血潮汐→沸潮、血石护符→赤石护符、金币磁石→聚金磁石、巨人心脏→巨人炉芯、血战岔路→死战岔路、血泉→赤泉、老兵遗物→老兵旧物）+ **34 处事件文案/选项**；`stele.py`/`build.py`/`e2e_v4.py`/`test_e2e_v4.py`/`make_slice.py`/`m1_playthrough.mjs`/README/pack 同步；12 旧词在现行 pack 与 `game.json` 中 0 命中 | PASS |
| 实机文本探针（Fabric 1.20.1 + Mineflayer + RCON） | `tools/b7_text_probe.py`：**22 PASS / 0 FAIL**（赤泉 / 受伤的冒险者 / 石碑低语 / 死战岔路 改后文案真实上屏；12 旧词 0 命中；`Done (2.309s)` 干净停服；服务端日志无错） | PASS |
| B2 / B3 / B4 / B5 回归（B7 改动后） | `e2e_b2.py` 91 PASS / 0 FAIL；`e2e_b3.py` 106 PASS / 0 FAIL；`e2e_b4.py` 89 PASS / 0 FAIL；`e2e_b5.py` 105 PASS / 0 FAIL | PASS |
| 切片 6 包 | `make_slice.py` → `dist/bounty-abyss-v4.0.0-slice.6.zip`（996 条目，1,240,265 B，sha256 `d8a42185…72cba`）；`test_slice.py` **54 PASS / 0 FAIL**；切片 1–5 zip 未被改动 | PASS |
| 真人观感 / 文案阅读手感 / 真人流程 | 未做（新事件文案的阅读手感与语义、界面档放行后的界面语气、真人试玩） | **未验证** |
| `e2e_v4` 自动通关（M1-5） | 切片 2 遗留 1/20 次通关（不稳定），切片 6 未重跑；`test_e2e_v4.py` 175 PASS 仍在 | **部分验证（不稳定）** |

> 证据与复现见 [docs/versions/v4-slice.6.md](docs/versions/v4-slice.6.md) §5；B7 探针与语料证据 `projects/bounty-abyss/tests/evidence/b7-text-probe.txt`、`b7-lint-corpus.txt`；报告 [docs/research/2026-12-29-b7-text-lint.md](docs/research/2026-12-29-b7-text-lint.md)。

### 验收结果（2026-12-29 · V4 世界化切片 7 · 裂缝回廊）

| 判据 | 实测 | 结论 |
|---|---|---|
| 离线构建与计数 | `test_build.py` PASS（**895 函数 / 75 谓词 / 1,021 文件**）；`lint_corpus.py` 1,016 条 + pack 1,336 组件 0 违规；`gen_world --check` 10/10 rooms OK | PASS |
| B8 裂缝回廊状态流（离线） | 岔路未选两路记入 `ab_rift1/2`；二、三幕进战斗房 A 前 phase 7 菜单（`ab_pick1/2` 选 / `3` 绕开）；战斗/精英裂缝追加节点本幕敌潮并在 `run/cleared` 先结算 `rift/cleared`；休整治疗回战斗；奇遇/商店经 `ab_rift_on` 返回战斗；`test_build.py` 断言覆盖 | PASS |
| 离线回归 | `test_confirm_ingame` 183、`test_flip_ingame` 101、`test_verb_ingame` 118、`test_stele_ingame` 458、`test_echo_ingame` 149、`test_verb_texts` 2104/2104、`test_lint_corpus` 178、`test_e2e_v4` / `test_e2e_b4` / `test_e2e_b5` PASS | PASS |
| 切片 7 包 | `make_slice.py` → `dist/bounty-abyss-v4.0.0-slice.7.zip`（1,034 条目，1,259,890 B，sha256 见版本文档）；`test_slice.py` PASS；切片 1–6 zip 未改动 | PASS |
| 实机：裂缝回廊 | 未跑（未启动探针服；菜单点击、双波清场、额外奖励、奇遇/商店返回战斗均未在实机验证） | **未验证** |
| 真人观感 / 真人流程 | 未做 | **未验证** |

> 证据与复现见 [docs/versions/v4-slice.7.md](docs/versions/v4-slice.7.md) §5；B8 为离线验证，切片 6 的 B2–B5 实机回归记录见 [v4-slice.6.md](docs/versions/v4-slice.6.md)。

### 验收结果（2026-12-29 · V4 世界化切片 8 · 存在型精英）

| 判据 | 实测 | 结论 |
|---|---|---|
| 离线构建与语料 | `test_build.py` PASS（**916 函数 / 75 谓词 / 1,042 文件**）；`lint_corpus.py` **1,052 条**（碑文 87 / 叙事 752 / 界面 213）+ pack 1,368 组件 **0 违规 / 0 未分类** | PASS |
| B9 存在型精英（离线） | 新增 `test_presence_ingame.py` **239 PASS**：配置校验、21 个 `presence/*` 函数、精英房生成位置/NBT/播报、80 tick 三拍节律、安抚命中（遗物+1 或集齐+10 金）、错拍惊动、摆脱无奖励、清场与 `run/cleanup` 清理、每幕一次（`ab_pres_done`） | PASS |
| 实机：存在型精英（Fabric 1.20.1 + mineflayer + RCON） | `tools/e2e_b9.py`：**48 PASS / 0 FAIL**（61.9 s）：第二幕未完成婚礼三拍节律/命中安抚/错拍惊动/摆脱/无存在 none/清场/新局重召/第一幕借光者完整安抚；证据 `tests/evidence/b9-e2e-*` | PASS |
| 切片 8 包 | `make_slice.py` → `dist/bounty-abyss-v4.0.0-slice.8.zip`（1,055 条目，1,271,702 B，sha256 `3ab6319862b4dbcca7dda8c3dcb3b411a195f7643a8ed54a7d5119cc5deae712`）；`test_slice.py` PASS；切片 1–7 zip 未改动 | PASS |
| 实机：B8 裂缝回廊 / B2–B5 回归 | 本切片只跑 B9 实机；B8 仍仅离线（v4-slice.7.md）；B2–B5/文本探针沿用切片 6 记录（91/106/89/105/22） | **未验证（本切片）** |
| 真人观感 / 真人流程 | 未做（真人点击 `[ 安抚 ]`/`[ 摆脱 ]`、自然战斗清场链、act3 分支、遗物集齐 10 金分支） | **未验证** |

> 证据与复现见 [docs/versions/v4-slice.8.md](docs/versions/v4-slice.8.md) §5；B9 实机证据 `projects/bounty-abyss/tests/evidence/b9-e2e-playthrough.txt`。

### 验收结果（2026-12-29 · V4 世界化切片 9 · 投词祭坛）

| 判据 | 实测 | 结论 |
|---|---|---|
| 离线构建与语料 | `test_build.py` PASS（**949 函数 / 75 谓词 / 1,076 文件**）；`lint_corpus.py` **1,062 条**（碑文 87 / 叙事 755 / 界面 220）+ pack 1,405 组件 **0 违规 / 0 未分类**；`gen_world --check` 10/10 房 + 3/3 一寸结构 | PASS |
| B10 投词祭坛（离线） | 新增 `test_word_altar_ingame.py` **452 PASS**：配置校验、33 个 `word_altar/*` 函数、读碑掉词（11 词 / 87 条映射 / 每槽一次磨损 / 持字 full）、祭坛两入口与固定映射（桥 / 水 / 路）、首次长出 / 重复幂等 / 消耗持字 / `apply` 复原、3 个 5×3×3 结构 NBT | PASS |
| 全量离线回归 | `test_presence_ingame` 239、`test_confirm_ingame` 183、`test_flip_ingame` 101、`test_verb_ingame` 118、`test_stele_ingame` 456、`test_stele_echo` 645、`test_echo_ingame` 149、`test_verb_texts` 2,104/2,104、`test_lint_corpus` 178、`test_slice` PASS | PASS |
| 实机：`e2e_v4` 自动通关稳定性 | 基线 3 轮（覆盖 3/3、6/6 通关、事件 0/4 智能）→ 改动后 3 轮（覆盖 3/3、**7/7 通关**、事件 3/3 智能、0 苹果入场 3 次全胜、Boss 战 11.7–18.5s、均轮 258.9s vs 194.5s 未提速）；`test_e2e_v4.py` **196 PASS**；B10 合入后未重跑 | PASS |
| 切片 9 包 | `make_slice.py` → `dist/bounty-abyss-v4.0.0-slice.9.zip`（**1,092 条目，1,290,664 B**，sha256 `59e5aa3545db9d8643e746ac8e2270b5af425005223ff373de1539001e280fda`）；`test_slice.py` PASS；切片 1–8 zip 未被改动 | PASS |
| 实机：B10 投词祭坛 | 未跑（函数/进度加载、右键祭坛、`place template` 桥/水/路、`apply` 复原、跨局/`/reload` 持久均未验；无 `e2e_b10.py`） | **未验证** |
| 实机：B8 / B9 / B2–B5 | B8 已补 `e2e_b8.py` **647 PASS**（B9 合并包）、B9 `e2e_b9.py` **48 PASS**、B2–B5 回归 91/106/89/105（B8 轮）；本切片未重跑 | PASS（沿用） |
| 真人观感 / 真人流程 | 未做（真人右键祭坛 / 读碑掉词链路、真人点击 `[ 安抚 ]`/`[ 摆脱 ]`、桥/水/路外观与手感） | **未验证** |

> 证据与复现见 [docs/versions/v4-slice.9.md](docs/versions/v4-slice.9.md) §5；B10 报告 [docs/research/2026-12-29-b10-word-altar.md](docs/research/2026-12-29-b10-word-altar.md)；e2e_v4 稳定性报告 [docs/research/2026-12-29-e2e-v4-stability.md](docs/research/2026-12-29-e2e-v4-stability.md)。

### 验收结果（2026-12-29 · V4 世界化切片 12 · 内容与成长）

| 判据 | 实测 | 结论 |
|---|---|---|
| 离线构建与语料 | `build.py` → **1,453 函数 / 172 谓词 / 1,683 build 文件**（磁盘数据包 1,727 文件 = 1,683 + 44 结构 / 4,716,595 B）；`lint_corpus.py --quiet` → **1,474 条**（碑文 87 / 叙事 1,026 / 界面 361）+ pack **2,305 组件 / 8,253 出现**，0 违规 / 0 未分类；`gen_world.py --check` 10/10 房 + 31/31 zone + 3/3 word-altar + `forceload 244/256` | PASS |
| 第 10 轮五线（离线） | `test_c32_behavior` **296 PASS**（33 行为 / 64 `beh/*` / 10 契约 / 8 词缀）；`test_c33_ranger` **341 PASS**（4 技能 / 猎印 / 箭矢 / 选职 / 14 卡动态）；`test_w1_codex` **924 PASS**（60 条 9 页 / 首见 92·152 / 12 书架）；`test_c4_unlock` **260 PASS**（8 节点 / 两祭坛 / 选职门）；`test_c4_daily` **209 PASS**（4 利 4 弊 / 哈希 / 评分 / 日晷）；`test_c3_data` 116、`test_c4_systems` PASS | PASS |
| P0-1 门禁与探针服 | `test_pack_static.py` **10 PASS / 0 FAIL**（1,453 函数扫描，R1–R4 0 违规：`damage`/`tp`/`data`/`attribute` 多目标清零）；`e2e_v4` failed-load gate 生效（`5a9eef9` 后 PASS/0）；`e2e_probe_server.py` + `rcon.py` 重建脚本 | PASS |
| 全量离线回归 | `.tools/round-6/run_suite.py` **27/27 PASS**：`test_build`、`test_resources`、`test_stele`/`_pool`/`_ingame`/`_echo`、`test_echo_ingame`、`test_verb_texts` 2,104、`test_verb_ingame` 118、`test_confirm_ingame` 184、`test_flip_ingame` 101、`test_presence_ingame` 239、`test_word_altar_ingame` 453、`test_c3_data` 116、`test_c4_systems`、`test_c32_behavior` 296、`test_c33_ranger` 341、`test_w1_codex` 924、`test_pack_static` 10、`test_lint_corpus` 270、`test_slice` PASS、`test_e2e_b8 --final` 280、`test_e2e_v4` 离线 210 | PASS |
| 切片 12 包 | `make_slice.py` → `dist/bounty-abyss-v4.0.0-slice.12.zip`（**1,730 条目，1,852,070 B**，sha256 `5a1d45be371d42b85e2d6f96ce1e2937c0e5dac2455514e7b2c28f8c1b5054de`）；`test_slice.py` PASS（README 325 项必须串）；切片 1–11 zip 未被改动 | PASS |
| 实机：`e2e_v4` / b4 / b5 | `e2e_v4` **2/2 覆盖 PASS**（`5a9eef9` 后：attempt1 event→goal 78.2 s；attempt2 shop→defeat_boss 68.9 s，覆盖满足但首领战败北；failed_load PASS/0）；`e2e_b4` **89/0**、`e2e_b5` **105/0**；b8 647 / b9 48 / b10 89 沿用未重跑 | PASS（覆盖）/ 通关部分未验 |
| 实机：P3 通关 / 三幕 / C2 九区 / 游侠·图鉴·祭坛·每日·选职 | 未跑：P3 全流程通关、三幕实机、C2 九区（`/place template`/昼夜/静水/TPS）、游侠技能与选职石台、图鉴书架、觉醒/契约祭坛、日晷与每日局 | **未验证** |
| 遗留 / 未实施 | `test_e2e_b4.py --final` / `test_e2e_b5.py --final` 离线 FAIL 2 / 5（缺 b2/b3(/b4) 回归摘要；不在 CI/run_suite）；C5 美术与声场 / C6 测试计划仅设计稿；U1 幕名待决 | 未通过 / 未实施 |
| 真人观感 / 真人流程 | 未做（游侠手感、图鉴/祭坛/每日交互、P3 体感、C2 观感、BGM 听感） | **未验证** |

> 证据与复现见 [docs/versions/v4-slice.12.md](docs/versions/v4-slice.12.md)；报告 [C3-2 行为](docs/research/2026-12-29-c32-behavior.md) · [C3-3 游侠](docs/research/2026-12-29-c33-ranger.md) · [W1 图鉴](docs/research/2026-12-29-w1-codex.md) · [W2 解锁树](docs/research/2026-12-29-w2-unlock.md) · [W3 每日](docs/research/2026-12-29-w3-daily.md) · [e2e_v4 稳定性](docs/research/2026-12-29-e2e-v4-stability.md)；设计稿 [C5 美术与声场](docs/design/2026-12-29-c5-art-sound.md) · [C6 测试计划](docs/design/2026-12-29-c6-test-plan.md)。

### 验收结果（2026-12-29 · V4 世界化切片 11 · 内容层与侧栏）

| 判据 | 实测 | 结论 |
|---|---|---|
| 离线构建与语料 | `build.py` → **1,125 函数 / 159 谓词 / 1,336 build 文件**（磁盘数据包 1,380 文件 = 1,336 + 44 结构 / 3,591,894 B）；`lint_corpus.py --quiet` → **1,256 条**（碑文 87 / 叙事 873 / 界面 296）+ pack **1,605 组件**，0 违规 / 0 未分类 | PASS |
| C3-1 内容层（离线） | `test_c3_data.py` **127 PASS / 0 FAIL**：44 卡 / 20 遗物 / 20 事件 / 10 契约 / 8 词缀 / 游侠数据与 5 技能；`validate_c3_data`、事件链与 acts、游侠 kit 接线、守约/积宝与遗物 9–20 静态注入、1.20.1 治疗归一化；**游侠 4 主动技能、契约效果、分裂/荆棘、箭矢消耗未实装，14 张游侠卡不可达** | PASS（静态） |
| C4 侧栏 HUD + 公共注册（离线） | `test_c4_systems.py` PASS：14 行 + `ab_hud` 显示名标题（`hud/*` 15 文件、`sidebar_update` 调 14 行函数、假名 752）；7 本局状态 / 13 持久字段 / 2 个 `#daily` / 4 个待接线 trigger；`ab_skill` 未注册 | PASS（离线） |
| C3 Boss 二/三阶段（离线） | `test_build.py` PASS（enrage 0.65 / p3 0.35、`boss/p3` 23 函数、`ab_beat`/`ab_p3add`、增援上限与落点 schedule）；`gen_world.py --check` 10/10 房 + 31/31 zone templates + 3/3 word-altar + `forceload 200+44=244/256` | PASS（离线） |
| 全量离线回归 | 主会话正在并行跑全量回归（本切片发布只跑构建 / gen_world --check / lint / C3-1 / C4 / slice）；分线报告记录的计数迁移：`test_confirm_ingame` 184、`test_presence_ingame` 239、`test_flip_ingame` 101、`test_verb_ingame` 118、`test_word_altar_ingame` 453、`test_e2e_v4` 196、`test_build` 428 | 以主会话回归为准 |
| 切片 11 包 | `make_slice.py` → `dist/bounty-abyss-v4.0.0-slice.11.zip`（**1,383 条目，1,648,489 B**，sha256 `4d2c2bc710a27e027e09daa57b83eab7187ee2394aef03470d828703fb28701a`）；`test_slice.py` PASS；切片 1–10 zip 未被改动 | PASS |
| 实机：C3-1 动态项 / HUD / Boss P2/P3 | 未跑：游侠技能与选职、契约效果、分裂/荆棘、侧栏 14 行实机排版与行数上限、Boss 65%/35% 进入与落点/增援、`e2e_rcon` 45% 断言、`e2e_v4` 复跑 | **未验证** |
| 实机：C2 九区 / B10 / B8 / B9 | C2 仍未验；B10 `e2e_b10.py` 89 PASS、B8 647、B9 48 沿用；本切片未重跑 | **沿用 / 未验证** |
| 真人观感 / 真人流程 | 未做（HUD 14 行观感、游侠与契约、P3 战斗体感、C2 九区观感） | **未验证** |

> 证据与复现见 [docs/versions/v4-slice.11.md](docs/versions/v4-slice.11.md)；报告 [C3-1 内容层](docs/research/2026-12-29-c31-data-report.md) · [C4 侧栏 HUD](docs/research/2026-12-29-w4-hud-report.md) · [Boss 二/三阶段](docs/research/2026-12-29-boss-p3-report.md)；冻结规范 [PR-0](docs/design/2026-12-29-c3-c4-pr0-freeze.md)。

### 验收结果（2026-12-29 · V4 世界化切片 10 · 九区模板）

| 判据 | 实测 | 结论 |
|---|---|---|
| 离线构建与语料 | `build.py` → **956 函数 / 75 谓词 / 1,083 build 文件**（数据包 1,127 文件 = 1,083 + 44 结构，pack 无 diff）；`lint_corpus.py --quiet` → **1,062 条**（碑文 87 / 叙事 755 / 界面 220）+ pack **1,405 组件**，0 违规 | PASS |
| C2 九区 31 模板 + 三主题（离线） | `gen_world.py --check` → 10/10 房 + **31/31 zone templates** + 3/3 word-altar + `forceload 200+44=244/256` PASS；新增 `tests/test_gen_world.py` PASS；7 个 `world/zones_*` 入口函数已生成、`runtime_wired=false`，旧十房 `rooms/`/`world/setup`/`run/start` 零改动；`game.json["world"]["zones"]` 三幕独立翼区（x=2432..2671，z=2432..2831） | PASS |
| B10 投词祭坛实机 + 顺序修复 | `tools/e2e_b10.py` **89 PASS / 0 FAIL**（探针服 + mineflayer 真实右键；证据 `tests/evidence/b10-e2e-*`，含 v4 复跑）；修掉成功投词后追加「祭坛上没有字可收…」空手提示（`word_altar/offer.mcfunction` 顺序）；`test_word_altar_ingame.py` **453 PASS**（含顺序回归断言） | PASS |
| 全量离线回归 | `test_gen_world`、`test_build`、`test_resources`、`test_stele`/`_pool`/`_ingame`/`_echo`、`test_echo_ingame`、`test_verb_texts`/`_ingame`、`test_confirm_ingame`、`test_flip_ingame`、`test_presence_ingame`、`test_word_altar_ingame`、`test_lint_corpus`、`test_e2e_b8 --final`、`test_e2e_b4` 178、`test_e2e_b5` 215、`test_e2e_v4` 196（B10 复跑 2/2 通关，覆盖事件 + 商店，144.6 s / 72.9 s）、`test_slice` PASS | PASS |
| 切片 10 包 | `make_slice.py` → `dist/bounty-abyss-v4.0.0-slice.10.zip`（**1,130 条目，1,540,649 B**，sha256 `144a75de3049e26a1f96f66ae485b1b5f43794a7223a246aa3ed98ff233bd69e`）；`test_slice.py` PASS；切片 1–9 zip 未被改动 | PASS |
| 实机：C2 九区模板 / 三主题 | 未跑：真实 `/place template`、开顶昼夜/天气、静水不流、TPS ≥19.5、三幕实机走通、真人试玩均未验 | **未验证** |
| 实机：B8 / B9 / B2–B5 | B8 `e2e_b8.py` 647 PASS、B9 `e2e_b9.py` 48 PASS、B2–B5 回归（B8 轮 91/106/89/105）；本切片未重跑 | PASS（沿用） |
| 真人观感 / 真人流程 | 未做（九区模板观感、B10 真人右键手感、桥/水/路观感、`[ 安抚 ]`/`[ 摆脱 ]`、九区实机走通） | **未验证** |

> 证据与复现见 [docs/versions/v4-slice.10.md](docs/versions/v4-slice.10.md)；C2 报告 [docs/research/2026-12-29-c2-nine-zone-templates.md](docs/research/2026-12-29-c2-nine-zone-templates.md)；B10 实机报告 [docs/research/2026-12-29-b10-word-altar-e2e.md](docs/research/2026-12-29-b10-word-altar-e2e.md)。

## 仓库地图

```
Mcproj/
├─ README.md                     本文件：作品入口、研究基线、工作流
├─ projects/
│  ├─ bounty-abyss/              当前主线：悬赏深渊 roguelike 数据包（V1 → V6）
│  └─ bounty-board/              Day 1 数据包完整工程（配置、生成器、包、测试、发布 zip）
├─ docs/
│  ├─ versions/                  悬赏深渊各版本文档、路线与验收证据
│  ├─ design/                    设计评审（roguelike 可玩性、V1 风险与路线）
│  ├─ plans/                     长期任务板（V4 碑林远征：世界化 + 碑名灵感）
│  ├─ research/2026-12-27-ecosystem.md                  生态调研：版本基线/知识库/分领域项目
│  ├─ research/2026-12-27-datapack-12201-notes.md       1.20.1 数据包机制核验与待测清单
│  ├─ research/2026-12-27-prior-collection-inventory.md 旧合集 87 项目只读清点报告
│  ├─ research/2026-12-28-client-e2e.md                 真实客户端 E2E 选型与 Mineflayer 1.20.1 原型
│  ├─ architecture/2026-12-27-datapack-notes.md         数据包架构笔记（本项目为例）
│  └─ ROADMAP.md                每日/每周节奏、研究方向与合并规则
├─ daily/2026-12-27.md          Day 1 工作日志（依据/判据/实测/待办）
├─ daily/2026-12-28.md          Day 2 工作日志（V3 收口 + 客户端原型）
├─ daily/2026-12-29.md          Day 3 工作日志（M1 收口 + B1 碑文 + B2 碑林 + B3 回响 + B4 动词层 + B5/B6 确认与翻面 + B7 文本整肃 + B8 裂缝回廊 + B9 存在型精英 + B10 投词祭坛 + e2e_v4 稳定性 + 切片 2–9；切片 10 的 C2 九区模板 / B10 实机验收见版本文档；切片 11 的 C3-1 内容层 / C4 侧栏 HUD / Boss 二/三阶段 / PR-0 冻结、切片 12 的 C3-2 行为 / C3-3 游侠 / C4 W1–W3 / P0-1 修复见版本文档）
├─ tools/bot-e2e/               真实客户端 E2E 原型（Mineflayer 4.39.1；node_modules 不入库）
├─ weekly/2027-01-02.md         首个 7 天周期的合并计划
├─ .github/workflows/ci.yml     离线单测 CI（首次远端运行通过）
└─ .gitignore                   屏蔽 .tools（本机测试服/下载物）等
```

本机测试服、Fabric/Carpet jar、世界存档、RCON 密码都在 `.tools/`，**不进仓库**。

## 研究基线（2026-12-27 核验）

- **版本**：Java 最新正式版为 **26.4.1**（2026-12-17），当前 drop 为 26.4 "Deep Freeze"；Bedrock 为 26.70。2026 年起采用年份编号；26.1 起要求 Java SE 25。[生态调研](docs/research/2026-12-27-ecosystem.md) §0、§1
- **工具链**：Java 版去混淆是 2025–2026 最大变化（26.1 起 Paper/Spigot 转向未混淆服务端）；但**内容型 Mod 与大型整合包大多仍在 1.20.1/1.21.1**，优化/运维工具已跟进 26.4.1。因此本仓库同时保留"内容基线（1.20.1）"与"最新基线（26.x）"的研究视角。[生态调研](docs/research/2026-12-27-ecosystem.md) §0 第 3、6 条
- **知识库组合**：Minecraft Wiki（社区高采用）+ mcmeta/Misode（机器可读生成数据）+ 官方版本清单/发布说明 + 具体项目文档；`minecraft-data` 最新 release 3.120.0 在核验日仍未合并 26.4 数据 PR，bot/协议工具不能只看"有 release"。[生态调研](docs/research/2026-12-27-ecosystem.md) §0 第 7、8 条
- **1.20.1 数据包事实**：`pack_format`=15；`functions/`、`tags/functions/` 为复数目录；1.20.1 **没有** `/random`、`/return run`、`/scoreboard players random`；`load` 先于 `tick`（MC-187539 自 22w46a 修复）；用 RCON 时没有玩家执行上下文，需 Carpet 假人等。[核验笔记](docs/research/2026-12-27-datapack-12201-notes.md) §0
- **旧合集**：工作树 `D:\Workspace\.agents\worktrees\dsh-e5b7d7ca-430d\minecraft-mcp-build-collection` 共 87 个收集项目、约 1.05 GB；样例 29/29 哈希通过、87/87 索引一致；最值得吸收的是世界编辑/结构/数据包/协议知识与最小可运行样例，尚未迁入本仓库，处置建议见[清点报告](docs/research/2026-12-27-prior-collection-inventory.md)。

## 每日 / 每周怎么运转

- **每日（Day N）**：至少交一个 artifact（代码/数据包/地图/模组/插件/研究笔记，要求可运行或可复核）；写入 `daily/YYYY-MM-DD.md`，附"依据来源 + 成功判据 + 实测 + 结论"；更新根 README 的作品表；路线写在根 README 与 `docs/ROADMAP.md`，后续用 GitHub Issues 分派与记录。
- **每 7 天**：在 `weekly/` 写合并报告——作品归并、调研结论合入 `docs/`、未完成项与死胡同、下一周期的 3 个优先问题；把可复用资产整理进项目结构。首个周期：2026-12-27 → 2027-01-02，计划见 [weekly/2027-01-02.md](weekly/2027-01-02.md)。
- **子代理**：调研/核验用并行子代理；主代理只做整合、实测与验收。研究结果必须落到文件并标来源，未核验的写成"待验证"。
- **自动化**：`.github/workflows/ci.yml` 在 push/PR 时跑离线单测；实机 E2E 需本机 1.20.1 服务端（当前不放进 CI，避免把"需要服务器的测试"伪装成已跑）。首次远端运行已通过：run [52076677604](https://github.com/key11342467-oss/mc-master-lab/actions/runs/52076677604)，`success`（2026-12-27T07:43:25Z）。
- **SuperAgent（2026-12-27）**：已切到 `key11342467-oss/mc-master-lab` 并验证 API state：source:github rev4、policy rev2、executor rev3，accounts.repository 为新仓库、runtime/github `ready`；`executor.prepare` 暂存路径改为 `D:/Workspace/Mcproj`。仅配置与状态已验证，Issue→worker→PR 自动流程尚未实测；详见 [daily/2026-12-27.md](daily/2026-12-27.md) §8。

## 本地快速验证

```powershell
Set-Location D:\Workspace\Mcproj
$env:PYTHONIOENCODING='utf-8'
python -m unittest discover -s projects\bounty-board\tests -p 'test_build.py' -v
python projects\bounty-abyss\tools\build.py
python projects\bounty-abyss\tests\test_build.py
```

实机回归自行准备 1.20.1 服务端（Fabric + Carpet 或原版；RCON 开启）并把数据包放进世界，然后：

```powershell
$env:RCON_PASSWORD='<RCON 密码>'
python projects\bounty-board\tests\e2e_rcon.py --port 25576 --player BountyQA
```

## 待办（滚动）

- [x] Day 4：同类整合包深度调研（35 来源；《愚者》《落幕曲》《涟漪之篇》等 10 个头部包；结论 → Forge 1.20.1 独立端；见 daily/2026-12-30.md、research/整合包深度调研-2026-12.md）
- [x] Day 5：新包《鲸落 Whale Fall》切片 0.1 · 换命（设计稿 + 数据包 v0.1 + Forge 1.20.1 独立端骨架 `.mrpack`；E2E 38/38、静态 11/11、打包校验 PASS；**PCL 真机与真人试玩未验证**；见 daily/2026-12-31.md）
- [x] Day 6：鲸落切片 0.2 · 终局（残片 → 号角 → 鲸灵 Boss → 结局二选一；数据包 v0.2.0 + `.mrpack` 0.2.0；E2E **67/67**、静态 12/12、打包校验 PASS；子代理复核并修正；**PCL 真机与真人试玩未验证**；见 daily/2027-01-01.md）
- [x] Day 2：Bounty Abyss V3（岔路/事件/遗物/商店）+ 真实客户端 E2E 原型（部分验证，见 daily/2026-12-28.md）
- [x] Day 3：V4 切片 2 · 碑林（M1 收口 + B1 碑文引擎 + B2 营地碑林；B2 实机 91 项；见 daily/2026-12-29.md）
- [x] Day 3 追加：V4 切片 3 · 回响（B3 世界三回响：实词浮字 / 游荡的灯 / 岔路裂纹；e2e_b3 106 项 + B2 回归 91 项；切片 3 已发布；见 daily/2026-12-29.md §10）
- [x] Day 3 追加：V4 切片 4 · 动词层（B4 九室五动词：摸 / 听 / 等 / 说 / 读；45 组 90 条文本；HUD「已触 x/5」；e2e_b4 89 项 + B2/B3 回归；切片 4 已发布；见 daily/2026-12-29.md §11）
- [x] Day 3 追加：V4 切片 5 · 确认与翻面（B5 确认协议：九词说词不确认 + B6 里侧翻面：九房三类 1,372 格 / 每局最多 2 间 / 翻字 + 保护格 / HUD「里侧 x/2」；e2e_b5 105 项 + B2/B3/B4 回归；切片 5 已发布；见 daily/2026-12-29.md §12）
- [x] Day 3 追加：V4 切片 6 · 文本整肃（B7 全量语料三档 lint：1,016 条文案 + pack 1,318 组件零违规；12 旧名 + 34 处事件文案改写；实机文本探针 22 项 + B2/B3/B4/B5 回归 91/106/89/105；切片 6 已发布；见 daily/2026-12-29.md §13）
- [x] Day 3 追加：V4 切片 7 · 裂缝回廊（B8：岔路未选两路在下一幕第一场战斗前重现；phase 7 菜单 / 战斗·精英追加敌潮 / 休整·奇遇·商店回战斗；离线全绿，切片 7 打包；**B8 未做实机**；见 daily/2026-12-29.md §14）
- [x] Day 3 追加：V4 切片 8 · 存在型精英（B9：三幕三位存在 / 80 tick 节律姿态 / `ab_soothe` 安抚取遗物或摆脱 / 每幕一次；离线 239 PASS + 实机 E2E 48 项 PASS；切片 8 已发布；见 daily/2026-12-29.md §15）
- [x] Day 3 追加：V4 切片 9 · 投词祭坛（B10：读碑掉词 + 祭坛投词改桥 / 水 / 路；33 个 `word_altar/*` 函数；离线 `test_word_altar_ingame` 452 PASS；B10 实机未验证；切片 9 已发布；见 daily/2026-12-29.md §17）
- [x] Day 3 追加：V4 切片 10 · 九区模板（B10 实机 `e2e_b10.py` 89 PASS + 修掉成功投词后追加空手提示的顺序问题，离线 `test_word_altar_ingame` 453 PASS；卷三 C2 九区 31 模板 + 三主题 + 三幕 forceload 布局（200+44=244/256）+ `world/zones_*` 7 个入口函数，`runtime_wired=false`、实机未验证；离线 `test_gen_world` 与全量回归绿；切片 10 已发布；见 docs/versions/v4-slice.10.md）
- [x] Day 3 追加：V4 切片 11 · 内容层与侧栏（第 9 轮 A/B/C 三线：C3-1 数据层 44 卡 / 20 遗物 / 20 事件 / 10 契约 / 8 词缀 / 游侠数据与 5 技能 + 静态生效；C4 侧栏 HUD 14 行 + C4 公共注册；C3 Boss 二阶段 65% + 三阶段机制；第 8 轮 PR-0 冻结：卡池按 class 过滤 + lint 专名白名单 74 项 / 新分类；离线 `test_c3_data` 127 PASS、`test_c4_systems` PASS、`test_lint_corpus` 267 PASS；**C3-1 动态项 / HUD / Boss P3 实机未验证**；切片 11 已发布；见 docs/versions/v4-slice.11.md）
- [x] Day 3 追加：V4 切片 12 · 内容与成长（第 10 轮五线：C3-2 行为层 33 行为 / 8 词缀 / 10 契约全部生效；C3-3 游侠可玩闭环 + 选职入口；C4-W1 图鉴 60 条 9 页；W2 解锁树 8 节点 + 觉醒/契约祭坛；W3 每日深渊 + 日晷；P0-1 多目标 `damage`/`tp` 修复 + failed-load 门禁 + `test_pack_static` + 探针服重建脚本；C5/C6 设计稿；离线 27/27 PASS、`e2e_v4` 2/2 覆盖 PASS、b4 89/0、b5 105/0；**P3 通关 / 三幕 / C2 / 游侠·图鉴·祭坛·每日实机未验**；切片 12 已发布；见 docs/versions/v4-slice.12.md）
- [x] Day 3 追加：`e2e_v4` 自动通关稳定性（探针服重建 + 事件名悬挂 / 苹果保底 / Boss 压上输出 + 3+3 轮实机：基线 3/3 轮 6/6 通关 → 改动后 3/3 轮 7/7 通关、事件 3/3 智能；均轮 258.9s 未提速；B10 合入后复跑 2/2 通关，覆盖事件 + 商店，144.6 s / 72.9 s；见 daily/2026-12-29.md §17）
- [ ] 鲸落 0.1 真人验收：用户用 PCL 导入 `projects/whalefall/dist/whalefall-0.2.0.mrpack`（已含 0.1 全部内容）、进游戏跑一次 `/trigger wf_tide`，反馈"前 30 分钟想不想来第二世"；同时确认 27 模组组合与世界生成/光影是否正常（本地无客户端验证，未验证不得声称通过）
- [ ] 鲸落 0.2 终局真人验收：实机集齐 4 残片 → `/trigger wf_forge` → 深海 `/trigger wf_blow` 打鲸灵 → 留下来/再落潮的手感、难度与数值（机器人只验规则层）
- [ ] 真人验收：真机右键碑身/触石、踩滑石、碑文题名/正文观感与字号、入口浮字 / 游荡的灯 / 岔路裂纹 / 动词浮字观感、HUD 14 行观感（含本局/秘卷/碑词/契约/每日/图鉴/里侧）、BGM 听感、B1 18 条双读法人工抽样；真人右键祭坛 / 读碑掉词 / 桥·水·路观感；B9 点击 `[ 安抚 ]`/`[ 摆脱 ]` 与第三幕分支；C2 九区 31 模板/三主题观感与三幕实机走通；游侠 4 技能/猎印/箭矢手感、图鉴书架与页面、觉醒/契约祭坛与选职石台右键、日晷与每日局、游侠技能手感与契约体验、Boss P3 落点/增援战斗体感与通关
- [ ] V4 后续：卷三「九室与游侠」（C0/C1 设计稿已交付并拍板，C2 九区模板离线就绪；C3-1 内容层数据与静态效果、C4 侧栏 HUD、Boss 二/三阶段已入切片 11；**C3-2/C3-3 行为/游侠、C4 W1–W3、选职入口已入切片 12；C5 美术与声场、C6 测试计划已出设计稿待实施；P3 通关 / 三幕实机 / 真人验收待续**）；B10 投词祭坛实机 E2E 已补 89 PASS（B8 实机 647 PASS）
- [ ] 把 87 个旧合集项目按清点报告先迁入 8 个最小文本文件（~199 KiB），再评估可运行样例（注意 AGPL/许可）
- [ ] 真实客户端/真实战斗验收：修复 Mineflayer 原型的 actionbar 解析与攻击链路、复测 V3，再做真人验收
- [ ] 26.x 迁移调研：`pack_format` 129.0、目录/命令变化、Java 25 基线
- [ ] 把每日 E2E 服务端启停封装成脚本（Java 17 路径、RCON 密码走环境变量）
- [ ] 首周合并（2027-01-02）：研究结论归并、清理 `docs/research` 中的过时链接与待核验项

> 完整路线见 [docs/ROADMAP.md](docs/ROADMAP.md)。

## 研究产物索引

| 文件 | 内容 | 状态 |
|---|---|---|
| [整合包深度调研-2026-12.md](research/整合包深度调研-2026-12.md) | 同类头部整合包（愚者、落幕曲、涟漪之篇 + 7 个对标）深度调研：35 个来源、4 轮检索、平台数据交叉核验、下一款整合包设计启示 | 已交付；`check-report.mjs` PASS；真人/留存数据未验证 |
| [2026-12-29-c32-behavior.md](docs/research/2026-12-29-c32-behavior.md) | 卷三 C3-2 行为层 / 词缀 / 契约：33 行为（`beh/*` 64 函数）挂 21 种敌人、`ab_beat` 节拍、8 词缀（+分裂/荆棘）入精英池、10 条契约全部生效；未验证项 | 分线实测（`test_c32_behavior` 296 PASS、`test_c3_data` 116）；实机未逐条验 |
| [2026-12-29-c33-ranger.md](docs/research/2026-12-29-c33-ranger.md) | 卷三 C3-3 游侠可玩闭环：4 主动技能 + 4 冷却槽、`ab_shot`/`ab_bolt`、猎印、箭矢经济、14 卡与 6 遗物动态、选职石台与 `ab_unlock_3`；未实机项 | 分线实测（`test_c33_ranger` 341 PASS）；游侠未实机验收 |
| [2026-12-29-w1-codex.md](docs/research/2026-12-29-w1-codex.md) | C4-W1 图鉴：60 条 9 页（21/9/20/7/3）、首见即记 92 印记（N5 后 152）、6 持久字段、12 处书架入口与清场钩子 | 分线实测（`test_w1_codex` 924 PASS）；实机未验 |
| [2026-12-29-w2-unlock.md](docs/research/2026-12-29-w2-unlock.md) | C4-W2 解锁树 / 觉醒祭坛 / 契约祭坛 / 选职入口：8 节点 500 印记、前置与门槛、`ab_contract_pick`、坐标避让、未验证项 | 分线实测（`test_c4_unlock` 260 PASS）；实机未验 |
| [2026-12-29-w3-daily.md](docs/research/2026-12-29-w3-daily.md) | C4-W3 每日深渊 / 日晷：4 利 4 弊按日期哈希、首胜 +5/+8、评分公式、`ab_daily` 流程、`validate_daily` 与 7 组冻结样例 | 分线实测（`test_c4_daily` 209 PASS）；实机未验 |
| [2026-12-29-e2e-v4-stability.md](docs/research/2026-12-29-e2e-v4-stability.md) | e2e_v4 稳定性与 P0-1：`Failed to load function` 12 条 → 多目标 `damage`/`tp` 修复、failed-load 门禁、`test_pack_static`、探针服重建脚本（`e2e_probe_server.py` / `rcon.py`）、实机复跑记录 | 主代理实测（`e2e_v4` 2/2 覆盖 PASS、b4 89/0、b5 105/0）；P3 通关未验 |
| [2026-12-29-c5-art-sound.md](docs/design/2026-12-29-c5-art-sound.md) | C5 美术与声场设计稿：9 BGM / 20 SFX / 72 图标 / 40 贴图 + 44 模型、字体与资源包边界、N8 留声机与隐藏 BGM | 设计稿，未实施 |
| [2026-12-29-c6-test-plan.md](docs/design/2026-12-29-c6-test-plan.md) | C6 测试计划设计稿：G0–G6 判据、L1–L5 证据层级、E01–E20 实机覆盖矩阵、P0-1..P0-5、`tests/evidence/c6/` 规划 | 设计稿，未开始（P0-1 已部分落地） |
| [2026-12-29-c31-data-report.md](docs/research/2026-12-29-c31-data-report.md) | 卷三 C3-1 数据层：秘卷 44 / 遗物 20 / 奇遇 20 / 契约 10 / 词缀 8 / 游侠数据与 5 技能；`validate_c3_data`、静态生效、1.20.1 治疗归一化、事件链与 acts；未实装清单 | 分线实测（`test_c3_data` 127 PASS、`test_lint_corpus` 267 PASS）；动态项与实机未验 |
| [2026-12-29-w4-hud-report.md](docs/research/2026-12-29-w4-hud-report.md) | C4 W4 侧栏 HUD 14 行 + C4 公共注册：14 行/15 函数/假名 752、7 本局状态 + 13 持久字段 + 2 `#daily` + 4 个待接线 trigger、数据源与未验证项 | 分线实测离线（`test_c4_systems` PASS）；实机与观感未验 |
| [2026-12-29-boss-p3-report.md](docs/research/2026-12-29-boss-p3-report.md) | 卷三 C3 Boss 二/三阶段：196 狂暴 65% + P3 35%；101 落石 / 201 火柱 / 301 落碑；`ab_beat` + `ab_p3add`；未验证项 | 分线实测离线（`test_build` PASS）；实机未验 |
| [2026-12-29-c2-nine-zone-templates.md](docs/research/2026-12-29-c2-nine-zone-templates.md) | 卷三 C2 九区 31 模板 + 三主题：31 个结构 NBT、三幕独立翼区与 forceload 布局（200+44=244/256）、`world/zones_*` 7 函数（`runtime_wired=false`）、兼容策略与离线验收 | 主代理实测（`gen_world --check` 31/31、`test_gen_world` PASS）；实机未验 |
| [2026-12-29-b10-word-altar-e2e.md](docs/research/2026-12-29-b10-word-altar-e2e.md) | B10 投词祭坛实机 E2E：`e2e_b10.py` 89 项 PASS、首轮 77/12 修复过程、成功投词后空手提示顺序 bug 与 453 项离线回归、证据 `tests/evidence/b10-e2e-*`、未验证项 | 主代理实测；真人未验 |
| [2026-12-29-b7-text-lint.md](docs/research/2026-12-29-b7-text-lint.md) | B7 文本 lint 全量接入：三档规则（碑文 / 叙事 / 界面）、1,016 条文案 + pack 1,318 组件零违规（首跑 54 → 0）、12 旧名 + 34 处事件文案（46 对替换）、实机文本探针 22 项、B2–B5 回归与切片 6 发布 | 主代理自写 + 实机探针 22 PASS；真人阅读手感未验 |
| [2026-12-29-b5-confirm-flip-e2e.md](docs/research/2026-12-29-b5-confirm-flip-e2e.md) | B5/B6 实机：105 项 E2E（九房翻面格数/抽样块/保护格/浮字、确认协议、六局编排、`/reload` 词保留）、收敛过程、B2/B3/B4 回归、未验证项 | 主代理实测；子代理 b5-world-survey 世界勘察；真人未验 |
| [2026-12-29-b5-world-survey.md](docs/research/2026-12-29-b5-world-survey.md) | B5/B6 世界勘察：9 房逐族方块清点、可换格数、保护格、建议断言与坐标 | 子代理 b5-world-survey 交付；主代理复核并用于 flip 配置 |
| [2026-12-29-b4-verb-e2e.md](docs/research/2026-12-29-b4-verb-e2e.md) | B4 动词层实机：89 项 E2E、收敛过程、与 B2/B3 回归、未验证项 | 子代理 b4-e2e 实测 + 主代理复核 | 已复核（主代理重跑/独立判读）；真人未验 |
| [2026-12-29-b4-verb.md](docs/research/2026-12-29-b4-verb.md) | B4 空白动词层：五动词 × 九室锚点、首触/重复触、等 50/80 tick、HUD、兜底、实现与验收 | 主代理自写；离线 118 + 实机 89 项 |
| [2026-12-29-b4-verb-texts.md](docs/research/2026-12-29-b4-verb-texts.md) | B4 文本：45 组 90 条（首触 2 行 + 重复短句）、lint、撞句、首字分布 | 子代理 b4-texts 交付；主代理复核 2104/2104 断言 |
| [2026-12-29-b3-echo-words.md](docs/research/2026-12-29-b3-echo-words.md) | B3 实词表：87 条碑文 → 83 实词 + 4 无字、2–4 字连续子串、distinct 53 | 子代理 b3-words 交付；645 断言 + 主代理独立复算 |
| [2026-12-29-b3-echo.md](docs/research/2026-12-29-b3-echo.md) | B3 世界三回响：措辞回响 / 游荡的灯节律 / 岔路裂纹、e2e 106 项、发现与修复 | 子代理 b3-e2e 实测 + 主代理复核 |
| [2026-12-29-b2-stele-grove.md](docs/research/2026-12-29-b2-stele-grove.md) | B2 营地碑林：材料→碑文、12 槽位与实体、重绘时序、实机 91 项、发现与修复 | 已复核（主代理实测 91 项）；真人右键/观感未验 |
| [2026-12-29-b2-stele-pool.md](docs/research/2026-12-29-b2-stele-pool.md) | B2 语料库：60 桶 87 条、可达性（65 可达 / 22 模板直出）、字数与抽样 | 子代理 b2-pool 交付；独立复算一致 |
| [2026-12-29-b1-stele.md](docs/research/2026-12-29-b1-stele.md) | B1 战记碑生成器（六步规则 + lint + 200 局模拟）、18 条双读法抽样 | 独立复核 282 项；双读法待人工抽样 |
| [2026-12-28-client-e2e.md](docs/research/2026-12-28-client-e2e.md) | 真实客户端 E2E 选型、Mineflayer 1.20.1 原型与能力实测（登录/聊天/标题/音效 PASS） | 已验证部分能力；actionbar HUD 与战斗归因未过（S4 后 5/5 已修） |
| [2026-12-27-ecosystem.md](docs/research/2026-12-27-ecosystem.md) | 版本基线、公共知识库/工具、整合包/数据包/地图/插件/光影/材质等分领域跟踪 | 已复核（子代理 ecosystem-scout） |
| [2026-12-27-datapack-12201-notes.md](docs/research/2026-12-27-datapack-12201-notes.md) | 1.20.1 数据包格式、命令版本、random_chance、统计、RCON 限制与待测清单 | 已复核（子代理 dp-verifier） |
| [2026-12-27-prior-collection-inventory.md](docs/research/2026-12-27-prior-collection-inventory.md) | 旧合集 87 项目清点、Top10 知识底座、吸收/保留/不迁移建议 | 已复核（子代理 legacy-inventory） |
| [2026-12-27-datapack-notes.md](docs/architecture/2026-12-27-datapack-notes.md) | 数据包架构笔记（加载、tick、状态、随机、测试三层） | 主代理整理 |

## 许可与归属

- 本仓库 Day 1 数据包与生成器为本仓库原创；Minecraft 是 Mojang/Microsoft 的商标与作品，本项目不附带任何官方资源文件。
- 引用的第三方资料只链接来源；旧合集项目许可各不相同（VibeSchem、Ouranix 为 AGPL-3.0，Sponge 规范未声明 LICENSE），迁入前必须逐个确认，见清点报告。
