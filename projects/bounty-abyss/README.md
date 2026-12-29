# 悬赏深渊 · Bounty Abyss

**Minecraft Java 1.20.1 数据包 roguelike。** 不再满世界找怪：进入悬赏竞技场，一局 15–20 分钟，逐幕闯过 3 个主题、9 场战斗与 3 个首领，在 28 张秘卷里做构筑，把每局赚到的「深渊印记」永久存下来。

- 当前稳定版本：**V3 奇遇与遗物**（`3.0.0`）
- 发布包：`dist/bounty-abyss-v3.0.0.zip`（放进 `<存档>/datapacks/` 即可）
- **V4 世界化切片 6（预览，`4.0.0-slice.6`）**：`dist/bounty-abyss-v4.0.0-slice.6.zip` — 切片 1–5 全部内容（十间真 3D 房间、侧边栏 HUD、资源包、**营地碑林**、**世界三回响**、**B4 五动词**、**B5 确认协议**、**B6 里侧翻面**）+ **B7 文本整肃**（三档 `textlint`：碑文 / 叙事 / 界面；全量 1,016 条文案 + 数据包内 1,318 组件零违规；12 个旧名与 34 处事件文案改写；玩法、数值、结构、ID 与命令不变）；试玩与限制见 [docs/versions/v4-slice.6.md](../../docs/versions/v4-slice.6.md)
- 版本详情与实测：[docs/versions/v3.md](../../docs/versions/v3.md) · [V2](../../docs/versions/v2.md) · [V1](../../docs/versions/v1.md) · [V4 切片 6](../../docs/versions/v4-slice.6.md) · [V4 切片 5](../../docs/versions/v4-slice.5.md) · [V4 切片 4](../../docs/versions/v4-slice.4.md) · [V4 切片 3](../../docs/versions/v4-slice.3.md) · [V4 切片 2](../../docs/versions/v4-slice.2.md) · [V4 切片 1（已被取代）](../../docs/versions/v4-slice.1.md)
- V1–V6 路线与进度：[docs/versions/README.md](../../docs/versions/README.md)

## V4 世界化切片 6 试玩（预览）

切片 6 在切片 5（**十间 3D 房间**与走门推进、侧边栏 HUD、资源包与 BGM、**营地碑林**、**世界三回响**、**B4 五动词**、**B5 确认协议**、**B6 里侧翻面**）之上，完成 **B7 文本整肃**：全游戏文字（碑文、事件、卡牌/遗物/敌人/首领/引言、动词层、确认与翻面、界面与数据包内提示）统一过三档 `textlint`（碑文 8–40 字 + 硬规则；叙事同硬规则不查字数；界面只查比喻 / 不是X是Y / 顿悟句 / 解释词 4 条风格规则），**1,016 条文案 + 数据包内 1,318 组件零违规**；**12 个旧名**（饮血者→饮锋者、血契→赤契、血泉→赤泉、血战岔路→死战岔路、金币磁石→聚金磁石、老兵遗物→老兵旧物…）与 **34 处事件文案**重写（叙述里金币→金片、遗物→旧物、秘卷→卷轴，比喻改动作、解释腔改可见现象）；**玩法、数值、结构、ID 与命令均未改动**，机制与界面文案照旧保留「金币/遗物/秘卷」。切片 5 起可用的 B5/B6 玩法不变：除了营地，每一间房都有一个属于它的**词**（入口「灯」、战斗房「门」「影」、岔路「风」、精英房「火」、休整房「石」、事件房「水」、商店「字」、王座「归」）。在房里用 `/trigger ab_word set 1..9` 说出这个词——**它不应声、不确认、不判对错**，只是记下了。然后走到那间房的 2×2 **滑石**上「等」（站满 2.5 秒）：整间房翻到**里侧**——入口的金块长铜绿、战斗房的檐灯换成魂灯、精英房的红石灯全灭、王座的绯幡换白、商店的红白旗互换……翻面时会浮出两行字、响起一声钟，侧栏第 8 行显示「里侧 x/2」。**每局最多翻两间**；已经翻过的房再站不会重翻；翻面在收局后保留到下一局开局（重放世界复位）——而 `/reload` 不会丢掉你说过的词。规则、卡牌、敌人、事件、遗物与 V3 完全相同（内容冻结）。

1. 解压 `dist/bounty-abyss-v4.0.0-slice.6.zip` 到新文件夹，得到 `datapack/`、`resourcepack/` 与 `README.md`。
2. 把 `datapack/` 里的内容放进存档的 `<世界>/datapacks/bounty_abyss/`；把 `resourcepack/BountyAbyssResources.zip` 复制成 `<世界>/resources.zip`。
3. 用 1.20.1 进世界，聊天栏点「开始挑战」或 `/trigger ab_start set 1`；首次开始会在远处自动放置十间房并传送，**等 2–3 秒**。
4. 清光房间里的敌人，等聊天栏提示「前路已开」，再走进**铁栅门 / 裂隙**进入下一间；岔路、事件、商店与抽秘卷照旧用聊天栏按钮或 `/trigger`。
5. 每间房先做旧的五件事（摸 / 听 / 等 / 说 / 读，`/trigger ab_verb set 1..5` 兜底）；然后**说词**：`/trigger ab_word set 1..9`（1 灯 2 门 3 影 4 火 5 石 6 水 7 字 8 风 9 归）——说错了没关系，同一房再说不覆盖别的房，后说的词覆盖本房旧词。再去房中央的 2×2 滑石上站 2.5 秒 → 翻到里侧；侧栏第 8 行「里侧 x/2」。
6. 一局结束（或中途退出再进）后，聊天栏会提示「碑林记下了这一局」——点「[ 读最近的碑 ]」，或走到营地三面的碑前**右键**，或 `/trigger ab_read set 1`..`12`（13 = 最近的碑）；下一局入口大厅会浮着上一碑的实词，游荡的灯按碑的类别换节律，到过岔路会让岔路地板多一道裂纹。翻过的房在下局开局前仍是里侧，开局 `world/setup` 复位。
7. 已知限制：只有第一幕、没有游侠与 B8+（裂缝回廊 / 存在型精英 / 投词祭坛）；自动通关脚本仍在调稳；BGM 由数据包手动触发（首尾无缝、循环处有极小接缝）；说词不是自由聊天输入（只认 `/trigger ab_word set 1..9`）；**尚未真人试玩**，里侧材质观感、翻面浮字/音效、HUD 第 8 行、真机右键/踩踏未验收。细节与验证状态见 [docs/versions/v4-slice.6.md](../../docs/versions/v4-slice.6.md)。

## 一分钟上手

1. 把 `dist/bounty-abyss-v3.0.0.zip` 复制到存档的 `datapacks/` 目录（新存档自动加载，旧存档 `/reload` 后生效）。
2. 进入世界，执行 `/reload`（或 `/function abyss:player/init`），聊天栏会出现「开始挑战」按钮；也可以直接输入：

   ```
   /trigger ab_start set 1
   ```

3. 开局固定三选一（狂怒 / 余震铭文 / 坚壁），之后每清完一波或首领都会停下来让你三选一。点击聊天栏按钮，或输入 `/trigger ab_pick1 set 1`（`ab_pick2` / `ab_pick3`）。
4. 每幕第 2 波清空后会出现**三选一岔路**（死战 / 精英伏击 / 余烬营地 / 命运岔口 / 流浪商人）：战斗/精英清场后拿金币印记（精英还掉遗物），休整回血，事件三选一，商店可花金币买遗物/秘卷/治疗。选完岔路进入首领前抽牌。
5. 清完所有敌人后进入下一阶段；**首领半血会狂暴并召唤援军**。打完第三幕首领即胜利，或随时 `/trigger ab_abandon set 1` 放弃本局（印记保留）。
6. 战斗中右键手里的「余震符文」（钓鱼竿）释放职业技能 **震荡波**（范围伤害）。冷却与数值显示在物品说明里。

> 需要创造/作弊权限才能使用 `/trigger`。数据包不会接管世界规则、天气与背包；只改动玩家身上的 `ab_*` 分数、临时标签与竞技场方块。

## 你会玩到什么（V3）

| 系统 | 内容 |
|---|---|
| 三幕结构 | 锈铁斗场 → 余烬回廊 → 永夜王座，每幕 2 个普通阶段 + 1 个首领阶段，第 2 波后插入三选一岔路 |
| 岔路（V3） | 5 类节点：死战（+12 金 +1 印记）/ 精英伏击（+8 金 +2 印记 +1 遗物）/ 余烬营地（回 8 血）/ 命运岔口（事件）/ 流浪商人（商店），权重 30/22/16/20/16 |
| 事件（V3） | 12 个三选一随机事件，含确定性选项与 50%/60%/70% 概率赌注；伤害不致死、货币扣到 0 为止 |
| 遗物（V3） | 8 件被动遗物（回血/金币/冷却/力量/生命上限/幕间金币/重抽折扣/击杀回血），单局不重复，集齐后折算金币 |
| 商店（V3） | 遗物盲盒 18 金 / 秘卷残页 12 金 / 疗伤药膏 10 金，各限购 1 次；集齐/满血时拒绝且不扣款 |
| 敌人 | 18 种基础敌人 + 6 个新精英变体（词缀：重甲、狂怒、疾风、巨躯、咒抗、再生） |
| 首领 | 劫掠督军（80 HP）、烈焰君王（120 HP）、深渊领主（180 HP），半血狂暴并召唤援军 |
| 秘卷 | **28 张**（V2 新增 12 张），普通/稀有/史诗三档，可重复拿并升级（一局最多 9 次三选一） |
| 流派 | **fury / shock / guard / hunt** 4 个标签；达到 8/7/6/6 级自动触发 4 条协同（沸潮、共振场、铁壁、猎杀本能） |
| 波次变体 | 三幕中间阶段各有 2 个随机变体（50/50），敌人编成与词缀不同 |
| 核心联动 | 余震铭文 + 共鸣核心 + 回响核心 + 过载核心 + 屠兽者 → 余震单击最高 14（精英/首领），硬上限 10 基础伤 / 6 格 / 60 tick |
| 生存轴 | 坚壁、铁皮、圣泉、饮锋者、不动如山（吸收 2 分钟）、背水一战、重整旗鼓、不死鸟之羽 |
| 经济 | 清波 / 首领得金币；重抽 5 金（幸运硬币可降到 3）；首领战后每幕可休整一次：20 金回 8 血；商店按商品标价 |
| 永久成长 | 每局结算获得「深渊印记」，死亡/放弃也保留，为 V5 解锁树铺路 |
| 界面 | 抽牌界面显示标签等级/阈值、已激活协同；岔路/事件/商店显示金币、生命与可点击选项；`/trigger ab_deck set 1` 随时看构筑与遗物 |

完整卡表、协同、词缀、变体见 [docs/versions/v2.md](../../docs/versions/v2.md)；岔路、事件、遗物、商店见 [docs/versions/v3.md](../../docs/versions/v3.md)。

## 操作速查

| 操作 | 命令 |
|---|---|
| 开始 / 重开 | `/trigger ab_start set 1`（进行中需先放弃或由管理员重置） |
| 选择秘卷 | 点击聊天栏按钮，或 `/trigger ab_pick1 set 1`、`ab_pick2`、`ab_pick3` |
| 选择岔路 / 事件选项 | 同样用 `/trigger ab_pick1/2/3 set 1`：phase 3 选路、phase 4 选事件选项 |
| 商店购买 / 离开 | `/trigger ab_shop1 set 1`（遗物盲盒 18 金）、`ab_shop2`（秘卷残页 12 金）、`ab_shop3`（疗伤药膏 10 金）、`ab_leave` 离开（仅 phase 5） |
| 查看牌组、协同与遗物 | `/trigger ab_deck set 1` 或点击「查看牌组」按钮 |
| 重抽（5 金） | `/trigger ab_reroll set 1` 或点击按钮 |
| 首领后休整（20 金，每幕一次） | `/trigger ab_buy set 1` 或点击按钮（非休整期会被拒绝） |
| 使用职业技能 | 右键「余震符文」 |
| 放弃本局 | `/trigger ab_abandon set 1` |
| 读碑（营地碑林） | 右键碑身，或 `/trigger ab_read set 1`..`12`（13 = 最近的碑） |
| 触发动词层（兜底） | `/trigger ab_verb set 1`..`5`（1 摸 2 听 3 等 4 说 5 读；当前房生效；6 或未开局只给提示） |
| 开关玩法说明 | `/trigger ab_help set 1` |
| 管理员清场 | `/function abyss:admin/reset` |

## 设计与平衡（V3）

- **决策密度优先**：每次抽牌只出 3 张，拿牌即成构筑；抽牌时先看标签与协同进度，再决定拿升级、补新轴还是贪代价牌。
- **硬上限而非滚雪球**：震荡波基础伤害/范围/冷却经卡牌加成后封顶 10 / 6 格 / 60 tick；回响与屠兽的 +2 是封顶后的追加，单击上限 14。
- **代价牌**：赤契、玻璃大炮给强度但每波扣金币；过载核心加伤但每次释放自伤 1；风险直接落在当波结算上。
- **开局确定、过程随机**：开局固定 `狂怒 + 余震铭文 + 坚壁`；随后抽牌池含 V2 新牌，波次变体 50/50。
- **首领半血有记忆点**：三个首领各有不同的狂暴效果与召唤援军。
- **经济克制**：治疗被限制在首领后的休整期且每幕一次，金币还可用于重抽与后续版本商店。
- **受击无敌帧教训**：同一 tick 连续 `/damage` 会被无敌帧吞掉，因此主伤害与附加伤害必须在同一次 `/damage` 中结算（V2 已改为普通/精英两套合并伤害函数）。
- **岔路是节奏阀门**：每幕第 2 波后强制选 3 条路，权重偏向战斗/精英，但休整、事件、商店提供金币/遗物/秘卷的替代获取；岔路只换节点奖励，清波的卡牌修正、协同与遗物照常生效。
- **事件是明码赌博**：选项先写清风险与收益，概率选项 50%–70% 明示；事件伤害不致死、货币扣到 0 为止，避免一次坏运气直接结束一局。
- **遗物不重复、不失效**：单局 8 件不重复；集齐后遗物来源折算 +10 金；商店每个商品每店限购 1 次，集齐/满血/满级时拒绝且不扣款。

## 验证状态（V3）

| 判据 | 实测 | 结论 |
|---|---|---|
| 生成器校验 + 离线不变量（28 牌、标签、协同、6 词缀、8 遗物、12 事件、5 节点、1 万局地图模拟、1.20.1 禁用语法） | `tests/test_build.py`：**222 PASS / 0 FAIL**，生成 581 函数 / 69 谓词 / 653 文件 | PASS |
| 1.20.1 服务端加载（Fabric 0.16.10 + Fabric API 0.92.13 + Carpet 1.4.112） | `reload` 后日志 `Bounty Abyss V3 loaded`，无 `Failed to load function` | PASS |
| V3 场景实测（Carpet 假人 + RCON） | `tests/e2e_v3.py`：**106 PASS / 0 FAIL**；覆盖岔路生成/5 类节点全流程/12 个事件含概率分支/8 件遗物/商店三件商品与拒绝路径/V2 清波回归 | PASS |
| V2 场景回归 | `tests/e2e_v2.py`：**48 PASS / 0 FAIL** | PASS |
| 整局流程回归（含岔路/事件/商店） | `tests/e2e_rcon.py`：**44 PASS / 25 步**；印记 363 → 392 | PASS |
| 发布包 | `dist/bounty-abyss-v3.0.0.zip`，653 条目，249,868 字节 | PASS |
| 真实客户端原型（Mineflayer 4.39.1，1.20.1 离线模式） | 登录/聊天/标题/音效 PASS；actionbar HUD、真实战斗击杀归因 FAIL（未复测 V3），详见 [客户端 E2E 调研](../../docs/research/2026-12-28-client-e2e.md) | **部分验证** |
| 真人手感、单局时长、难度曲线、HUD/按钮视觉 | 未做真人试玩与客户端目视检查 | **未验证** |

证据文件：`tests/evidence/v3-offline.txt`、`tests/evidence/v3-e2e.txt`、`tests/evidence/v3-e2e-v2-regression.txt`、`tests/evidence/v3-e2e-playthrough.txt`；客户端原型证据在 `docs/research/2026-12-28-client-e2e.md` 与 `tools/bot-e2e/evidence/`。测试服是 Fabric 1.20.1，RCON 只用于驱动假人，**不进入发布包，也不是游玩前置**。

## 验证状态（V4 切片 2 · 碑林）

| 判据 | 实测 | 结论 |
|---|---|---|
| 离线不变量 + 碑林接线 | `test_build.py` **278 PASS**；`test_stele.py` **282 PASS**；`test_stele_pool.py` PASS（9/9 节）；`test_stele_ingame.py` **456 PASS**；`test_resources.py` PASS；`gen_world.py --check` 10/10 | PASS |
| 切片包确定性与结构 | `make_slice.py` → `dist/bounty-abyss-v4.0.0-slice.2.zip`（770 条目，1,104,052 B，sha256 `391e8eb5…00e40e`）；`test_slice.py` **54 PASS / 0 FAIL** | PASS |
| CI（GitHub Actions，Linux 离线） | run [52377122065](https://github.com/key11342467-oss/mc-master-lab/actions/runs/52377122065) → `success`（2026-12-28T20:17:01Z） | PASS |
| B2 碑林实机（Fabric 1.20.1 + Carpet + Mineflayer bot，RCON 驱动） | `tools/e2e_b2.py`：**91 PASS / 0 FAIL**（03:47）：胜/败/放弃/静默四种刻碑、回绕、读碑、越界/空槽、重启持久、干净停服 | PASS |
| 自动通关 `e2e_v4.py`（M1-5） | 6 轮 20 次 attempt 仅 1 次通关（03:16，attempt 2 通关、覆盖 6/6）；03:22/03:33/03:48/03:55 各 0/3、04:02 0/5 → 稳定性待调优；`test_e2e_v4.py` 175 PASS | **部分验证（不稳定）** |
| HUD | 假玩家名修复后 `failed_load=0`，bot 捕获 6 行侧栏（03:16） | PASS（协议层） |
| 真机右键碑身、碑文观感、真人试玩、多人 | 未做（右键用 `advancement grant` 验函数链；`/trigger ab_read` 兜底） | **未验证** |

证据：`tests/evidence/b2-e2e-playthrough.txt`（91 项）、`b2-e2e-rcon.jsonl`、`b2-e2e-bot.jsonl`、`b2-e2e-server.log`、`tests/evidence/v4-e2e-*`、`docs/research/2026-12-29-b2-stele-grove.md`、`docs/research/2026-12-29-b2-stele-pool.md`、`docs/versions/v4-slice.2.md`。

## 验证状态（V4 切片 6 · 文本整肃）

| 判据 | 实测 | 结论 |
|---|---|---|
| 全量语料三档 lint | `python tools/lint_corpus.py`：**1,016 条**（碑文 87 / 叙事 740 / 界面 189）+ `pack/` 1,318 组件 → **0 违规 / 0 未分类**；`tests/test_lint_corpus.py` **178 PASS**；证据 `tests/evidence/b7-lint-corpus.txt` | PASS |
| 离线：构建 + 文本 + 回归 | `test_build.py` PASS（`BUILD: 857 functions, 75 predicates, 983 files`，结构不变）；`test_lint_corpus.py` 178；`test_confirm_ingame.py` 183；`test_flip_ingame.py` 101；`test_verb_ingame.py` 118；`test_stele_ingame.py` 456；`test_echo_ingame.py` 149；`test_verb_texts.py` 9/9 节 2104/2104；`test_stele.py` 282；`test_stele_pool.py` 9/9；`test_stele_echo.py` 645；`test_resources.py` PASS；`gen_world.py --check` 10/10；`test_e2e_v4.py` 175；`test_e2e_b4.py --final` 178；`test_e2e_b5.py --final` 215 | PASS |
| 实机文本探针（Fabric 1.20.1 + Mineflayer + RCON） | `tools/b7_text_probe.py`：**22 PASS / 0 FAIL**（赤泉 / 受伤的冒险者 / 石碑低语 / 死战岔路 改后文案真实上屏；12 旧词 0 命中；服务端日志无错；`Done (2.309s)` 干净停服）；证据 `tests/evidence/b7-text-probe.txt` | PASS |
| B2 / B3 / B4 / B5 回归（B7 改动后） | `tools/e2e_b2.py`：91 PASS / 0 FAIL；`tools/e2e_b3.py`：106 PASS / 0 FAIL；`tools/e2e_b4.py`：89 PASS / 0 FAIL；`tools/e2e_b5.py`：105 PASS / 0 FAIL | PASS |
| 切片 6 包 | `make_slice.py` → `dist/bounty-abyss-v4.0.0-slice.6.zip`（996 条目，1,240,265 B，sha256 `d8a42185…72cba`）；`test_slice.py` **54 PASS / 0 FAIL**；切片 1–5 zip 未被改动 | PASS |
| 真人观感 / 文案阅读手感 / 真人流程 | 未做（新事件文案的阅读手感与语义、界面档放行后的界面语气、真人试玩） | **未验证** |
| `e2e_v4` 自动通关（M1-5） | 切片 2 遗留 1/20 次通关（不稳定），切片 6 未重跑；`test_e2e_v4.py` 175 PASS 仍在 | **部分验证（不稳定）** |

证据：`tests/evidence/b7-text-probe.txt`（22 项）、`tests/evidence/b7-lint-corpus.txt`、`tests/evidence/b2-e2e-*`、`b3-e2e-*`、`b4-e2e-*`、`b5-e2e-*`、`docs/research/2026-12-29-b7-text-lint.md`、`docs/versions/v4-slice.6.md`。

## 已知限制（V3 / V4 切片 6）

- 仅 1 个职业（剑士），无第二职业（游侠在 V4）、无局外解锁树/热度/每日契约（V5）、无第四幕/无尽回廊/觉醒终极技/全量图鉴（V6）。
- V4 切片 6 仍只有第一幕；无 B8+ 碑名系统（裂缝回廊 / 存在型精英 / 投词祭坛）；自动通关脚本不稳定（bot 生存依赖战斗 RNG）；静默碑是近似语义（无 owner 约 10 秒或下次 load 补刻）；概率事件同一选项的 success/fail 两短语都为结果而设；relic 24 条中 19 条由模板直出；动词层每房每动词只出一次首触文本、重复短句固定；确认/翻面 `ab_confirm`（`#cw`/`#fl`/`#c_cnt`）与 `ab_vflag` 均为全局单份（多人未定义）；说词只认 `/trigger ab_word set 1..9`（无自由文本解析，词簇 108 只是归纳词表）；满额或已翻时静默不提示；B5/B6 实机用 RCON 模拟进房与收局（说词与翻面链路真实），真人客户端观感/操作未验。
- B7 只改文字与 lint 分档：`textlint` 是规则表 + 正则，规则外的比喻/术语可能漏检；英文、数字、符号、命令/ID 不查；`pack/` 内文案只走 4 条风格规则（界面的宽松档）；事件叙述已按叙事档清零「金币/遗物/秘卷」，机制与界面文案仍保留这些术语；旧名留在历史文档与历史证据中；新事件文案为人工重写 + 机检通过，未做读者测试与语感评测，B1 的 18 条双读法仍待人工抽样。
- 真实客户端自动化原型仍有 2 项未过（actionbar HUD、真实战斗击杀归因），且未对 V3 复测；真人手感、平衡和时长仍需试玩校准。
- 事件/商店/遗物数值为手调，尚未做自动平衡模拟。
- 数据包要求 Java 版 1.20.1（`pack_format 15`），不兼容基岩版或其他版本。

## 目录

```
projects/bounty-abyss/
  game.json            # 所有可调内容：职业/技能/28 张卡/敌人/首领/三幕/经济/协同/词缀/遗物/路线/事件/商店
  tools/build.py       # 生成 1.20.1 数据包（唯一事实来源）
  tools/package.py     # 打发布 zip
  tools/map_sim.py     # 岔路/事件生成模拟（1 万局，被离线测试调用）
  tools/gen_world.py   # V4 十间房结构模板生成/校验
  tools/stele.py       # B1 战记碑生成器（材料→碑文，离线/供 B2 语料）
  tools/stele_pool.py  # B2 碑文语料库生成器（60 桶 87 条）
  tools/stele_echo.py  # B3 实词映射生成器（87 条碑文 → 83 实词）
  tools/echo_ingame.py # B3 世界三回响接线（实词浮字 / 游荡的灯 / 岔路裂纹）
  tools/verb_texts.py  # B4 动词层文本（45 组 90 条）校验/查表
  tools/verb_ingame.py # B4 动词层接线（触石/滑石/浮字/重复触/HUD/兜底）
  tools/confirm_ingame.py # B5 确认协议接线（九词触发/记词/翻面触发/重置/提示）
  tools/confirm_words.json # B5 归纳词表（9 词 × 12 词簇）
  tools/flip_ingame.py # B6 里侧翻面接线（九房 ops/保护格/浮字/音效/额度）
  tools/flip_texts.json # B6 翻面浮字文本（9 房 × 2 行）
  tools/textlint.py    # 碑文/叙事/界面三档文风 lint
  tools/lint_corpus.py # B7 全量语料三档 lint（六类 JSON 源 + pack 扫描）
  tools/b7_text_probe.py # B7 实机文本探针（4 条代表路径，22 项）
  tools/make_slice.py  # V4 切片发布包（确定性）打包
  tools/e2e_v4.py      # M1-5 自动通关驱动（探针服 + bot）
  tools/e2e_b2.py      # B2 碑林实机 E2E（RCON + bot）
  tools/e2e_b3.py      # B3 三回响实机 E2E（RCON + bot）
  tools/e2e_b4.py      # B4 动词层实机 E2E（RCON + bot）
  tools/e2e_b5.py      # B5/B6 确认与翻面实机 E2E（RCON + bot）
  tests/test_build.py  # 离线不变量测试（含 1 万局地图模拟）
  tests/test_stele*.py # B1/B2 碑文离线测试（引擎/语料/数据包接线）
  tests/test_stele_echo.py / test_echo_ingame.py  # B3 实词映射 / 三回响接线
  tests/test_verb_texts.py / test_verb_ingame.py  # B4 文本 / 动词层接线
  tests/test_confirm_ingame.py / test_flip_ingame.py / test_e2e_b5.py  # B5/B6 接线 / 翻面 / 实机证据校验
  tests/test_lint_corpus.py # B7 全量语料/分档/旧名/pack 扫描 178 PASS
  tests/e2e_rcon.py    # 真服务端 RCON 整局回归（含岔路/事件/商店）
  tests/e2e_v2.py      # 真服务端 RCON V2 场景回归
  tests/e2e_v3.py      # 真服务端 RCON V3 场景测试（岔路/事件/遗物/商店）
  tests/e2e_b2.py      # 真服务端 B2 碑林场景测试（刻碑/读碑/静默/重启）
  tests/evidence/      # 各版测试证据
  pack/                # 生成器输出（可直接丢进 datapacks/）
  dist/                # 发布包
```

---

V3 在三幕循环里插入岔路、12 个事件、8 件遗物与商店，让每局路线与资源分配都不再固定。V4 选择「世界化」：把整局游戏搬进会走、会推门、会读碑的 3D 地牢（[债与碑 · 碑林远征](../../docs/design/2026-12-28-vnext-concept.md)），**切片 6 已可试玩**（先看 [docs/versions/v4-slice.6.md](../../docs/versions/v4-slice.6.md)）：十间房走门 + 营地碑林 + 世界三回响 + 五动词 + 说词确认 + 里侧翻面 + 文本整肃（三档 lint 全量零违规、12 旧名 + 34 处事件文案）；一局留下的痕迹会刻成碑、回响在下一局，而每间房还能被说「翻」到里侧。之后是 B8 裂缝回廊、B9 存在型精英、卷三「九室与游侠」与卷四验收。完整路线见 [docs/versions/README.md](../../docs/versions/README.md)。
