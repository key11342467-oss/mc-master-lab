# V4 切片 5 · 确认与翻面（4.0.0-slice.5）

> 状态：**已验证并发布**（离线全绿 + B5/B6 实机 105 项 + B2 回归 91 项 + B3 回归 106 项 + B4 回归 89 项全绿；真人观感 / 真人鼠标右键 / 多人未验证；`e2e_v4` 自动通关仍不稳定）· 2026-12-29（Asia/Shanghai）· Minecraft Java 1.20.1 · 数据包 `pack_format 15`
> 发布：B5/B6 特性/测试/切片 `cabb99f` → 文档回填 `d3f1104` → 收口补记 `e436013`（tag `v4.0.0-slice.5` 指向）；push `origin/main` + tag；CI：run `52436986164` / `52437674176` / `52438817055`（main）/ `52438823607`（tag）→ `success`
> 日期：2026-12-29 · 基线：`v4.0.0-slice.4`（`14aa0ab`）→ 本切片 · 目标：**B5 确认协议**（说词不确认）＋ **B6 里侧翻面**（九房三类翻面、每局最多 2 间）
> 依据：[V4 任务板](../plans/2026-12-28-v4-taskboard.md) 卷二 B5/B6；[B5/B6 实机报告](../research/2026-12-29-b5-confirm-flip-e2e.md)；[世界勘察](../research/2026-12-29-b5-world-survey.md)

## 1. 相比切片 4 的增量

| 项 | 切片 4 | 切片 5 |
|---|---|---|
| 世界交互 | B4 五动词（摸 / 听 / 等 / 说 / 读） | **+ B5 确认协议**：房内 `/trigger ab_word set 1..9` 说出九词之一（灯 门 影 火 石 水 字 风 归，九房各一词）→ **只记下，不确认、对错不提示**；**+ B6 里侧翻面**：记下词后在该房滑石上「等」满 50 tick → 整间房翻到里侧（换材质 / 换灯 / 换旗） |
| 翻面 | 无 | 9 房三类：视觉（3 房）/ 灯光（3 房）/ 方块替换（3 房），共 **1,372 格**变化；每房 2 行翻面浮字（金/黄，按该房的词渲染）+ 3 房共 4 行额外 aqua 短句；每房 8 格保护格（触石 4 + 滑石 4）永不被翻动 |
| 额度与持久 | 无 | 每局最多翻 **2** 间；已翻再站不重翻；满额后第 3 间只说词不翻（词保留）；词**按房保留**（同一局内相邻房互不覆盖）；翻面方块**收局后保留到下一局开局**（`world/setup` 重放模板复位）；`/reload` 不丢词 |
| HUD | 7 行（第 7 行「已触 x/5」） | 第 8 行 **「里侧 x/2」**（`§8里侧§fN§8/2`，分数 2，在「已触」之下，仅 `ab_phase 2..6` 显示） |
| 触发器 / 帮助 | `ab_read` / `ab_verb` | + `ab_word`（1..9 记词；≥10 提示「没听清」；局外提示「不是说话的时候」）；help 第 13 条 + 开局 `confirm/hint` |
| 数据包 | 743 函数 / 75 谓词 / 869 文件 | **857 函数 / 75 谓词 / 983 文件**（+114 函数：`confirm/*` 23、`flip/*` 90、`hud/confirm` 1；+ `ab_confirm` 记分板、`ab_word` 触发器；进度仍 48 条、谓词仍 75 条） |
| 离线测试 | 2104 文本 + 118 动词 + 178 e2e_b4 + 279 构建 | **+ `test_confirm_ingame.py` 183 PASS + `test_flip_ingame.py` 101 PASS + `test_e2e_b5.py --final` 215 PASS**；`test_build` **857/75/983 PASS**；`test_verb_ingame` 118；`test_e2e_v4` 175（HUD 9 函数）；`test_slice` 54 PASS |
| 实机 E2E | `e2e_b4.py` 89 项 + B2 91 + B3 106 | **`e2e_b5.py` 105 项** + `e2e_b2.py` 91 PASS + `e2e_b3.py` 106 PASS + `e2e_b4.py` 89 PASS |
| 资源包 | 20 条目 / 10 图标 / 1 BGM / 5 音效 | 不变（20 条目 707,984 B） |
| 切片包 | 882 条目 / 1,170,835 B | **996 条目 / 1,239,060 B**（sha256 `dbcd0b59…68e0ef`） |
| 生成器 | 10 房模板 | `gen_world.py`：`ALLOWED_BLOCKS` 加 `amethyst_block` / `soul_campfire`、`LIGHT_EMITTERS` 加 `soul_campfire`；`campfire` 模板只写 `lit`（1.20.1 放置时会按下方是否干草重置 `signal_fire`，实机探针发现）；重生成 camp / rest 结构 |

## 2. 设计

**一句话**：世界从不确认你说得对不对——你只是把词说出口；下次在滑石上「等」下去，那间房自己翻到里侧，用两行字回答你。

### 2.1 B5 确认协议

| 房 | 归纳词 | 词号 | 翻面类 | 里侧变化 | 格数 |
|---|---|---|---|---|---|
| 入口 entrance | 灯 | 1 | block | 金块 → 氧化铜（`fill [0,0,0]-[26,3,26] oxidized_copper replace gold_block`） | 133 |
| 战斗房 A combat_a | 门 | 2 | light | 8 盏檐灯 → 魂灯 + 8 处菌光 → 海晶灯 | 16 |
| 战斗房 B combat_b | 影 | 3 | block | 四族黑石 → 四族深板岩（4 条 fill + 回写 1 格触石） | 1127 |
| 岔路 fork | 风 | 4 | visual | 21 格金块 → 氧化铜 + 4 格海晶 → 荧石 | 25 |
| 精英房 elite | 火 | 5 | light | 地面 8 盏红石灯全灭（`lit=false`；高处 13 盏不动） | 8 |
| 休整房 rest | 石 | 6 | light | 4 处营火 → 魂火 + 6 盏檐灯 → 魂灯 | 10 |
| 事件房 event | 水 | 7 | block | 祭坛 49 格：深板岩瓦→黑石 / 磨制深板岩→镀金黑石 / 錾制深板岩→錾制黑石 | 49 |
| 商店 shop | 字 | 8 | visual | 红白两面旗互换（`white_banner`/`red_banner`，rotation 0） | 2 |
| 王座 boss | 归 | 9 | visual | 两面红幡 → 白幡 | 2 |

- **归纳词**：九词 `灯 门 影 火 石 水 字 风 归`；词簇表 `tools/confirm_words.json`（9 词 × 12 词 = 108：如「灯」簇 = 灯 / 灯火 / 灯光 / 光明 / 亮光 / 火把 / 烛火 / 灯笼 / 照明 / 光芒 / 明亮 / 光）——是归纳词的全集/审校/文档口径；**游戏只收 `/trigger ab_word set 1..9` 这 9 个单字触发值**。
- **说词**：`player/triggers` 分派：`ab_word 1..9 → confirm/save`；`ab_word 10.. → confirm/bad`（「没听清——它只认得九个词：/trigger ab_word set 1..9（1灯 2门 3影 4火 5石 6水 7字 8风 9归）。」）。`save`：局内（`ab_phase 1..6`）→ `confirm/record`：**静默**把 `@s ab_word` 写进当前房 `#cw{房}`（`ab_room` 1..9 → `#cw1..9`；`fork` 的 `#cw4`、`elite` 的 `#cw5` 等按词号映射）；局外 → `tellraw @s`「不是说话的时候——先回营地开一局，进了房再说。」。**不发确认、不判对错、不出声**；同一房再说不覆盖别的房，可改口（后说的词覆盖本房旧词）。
- **触发**：B4 的「等」在 `verb/touch/{房}/w` 末尾追加 `function abyss:confirm/on_wait/{房}`（首触、重复触都会调，`on_wait` 自带门控）。`on_wait`：`ab_phase 1..6` 且 `#fl{房}=0` 且 `#c_cnt<=1` 且 `#cw{房}∈1..9` → `confirm/go/{房}`：`#fl{房}=1`、`#c_cnt+1`、`function abyss:flip/{房}`（音效 + 方块）、按 `#cw{房}` 调 `flip/text/{房}/{词}`、`#cw{房}=0`（词被收下）、`hud/sidebar_update`。
- **额度 / 不重翻**：`#c_cnt` 上限 2（`on_wait` 条件 `..1`）；已翻再站（`#fl=1`）不重翻、不重发浮字（只走 B4「等」的重复短句）；满 2 间后第 3 间：词照记（`#cw` 保持 1..9）、站满 50 tick 不翻、无消息；HUD 显示 `里侧 2/2`。
- **状态**：`ab_confirm` 记分板（档案 + 局内混合，与 `ab_stele`/`ab_echo` 同层）：`#cw1..9`（房→词）、`#fl1..9`（房→已翻）、`#c_cnt`；`load` 里 `scoreboard players add … ab_confirm 0` 初始化（18+1 条）；`confirm/reset`（`run/start` 在 `verb/reset` 后、`run/cleanup` 在 `verb/cleanup` 后调用）清 9 词 + 9 旗 + 额度 + `kill @e[type=minecraft:text_display,tag=ab_flip_txt]` 浮字。`/reload` 不丢词（档案不经 load 重置；实机 B3：`#cw1=6` 保持、`ab_phase=2`/`ab_room=1` 不变、48 interaction / 45 标签不变，且 `abyss:confirm/hint` 仍可调用证包已重载）。
- **HUD**：`hud/sidebar_update` 末尾 `hud/confirm`（在 `hud/verb` 之下）：按 `#c_cnt` 显示 `§8里侧§fN§8/2` 分数 2。
- **帮助 / 提示**：`lobby/help` 第 13 条；开局 `confirm/hint`：「在房里说一个词（/trigger ab_word set 1..9：1灯 2门 3影 4火 5石 6水 7字 8风 9归），它不答话；下次在滑石上「等」下去，这间房就翻到里侧去。每局最多翻两间。」。

### 2.2 B6 里侧翻面

- **九房三类**：`block`（entrance / combat_b / event，整片换材质）、`light`（combat_a / elite / rest，换灯/熄灯/魂火）、`visual`（fork / shop / boss，换地面/旗帜 + 额外浮字）。Ops 全表见 `game.json` 的 `flip.rooms`（每房 `kind`/`ops`/`text_at`/`extra_texts`；`flip_ingame.validate_config` 逐格校验 + 保护格不变量 + 改动格数一致）。
- **翻面浮字**：每房 2 行（`tools/flip_texts.json`；金/黄，0.92 倍、行距 0.30、`view_range 24`、`line_width 200`；**各房恰一行含 `{word}`**，按 `#cw` 渲染该房词）；位置 `text_at`：rest / shop `(13.5,4.35,16.5)`（避开营火/柜台），其余 `(13.5,4.35,13.5)`；第二行 y − 0.30。额外 aqua 短句（1.1 倍、行距 0.32、y 3.25–3.35）：fork「四面都换了边」；shop「货换了颜色」「价签没换」；boss「王座背过身去」。全部 tag `ab_flip_txt`（+ `ab_flip_{房}`、`ab_flip_w{词}`、`ab_flip_{房}_l1/l2`、额外 `_x{序号}_{行}`）。
- **翻面音效**：`minecraft:block.beacon.power_select`（volume 0.8 / pitch 1.4）。
- **保护格**：每房 8 格（4 触石脚位 y=1 + 4 滑石格）= 72 格；`flip_ingame` 对每个 op 做前后差集，保护格必须不变；`changed` 实测 133/16/1127/25/8/10/49/2/2 = **1,372 格**。
- **次序与复位**：`run/start`：`world/setup` → `reset_scores` → `verb/reset` → `confirm/reset` → `echo/apply`（`echo/apply` 总在任何翻转之前重放，B6 不碰裂纹/灯/浮字）；`run/cleanup` 调 `confirm/reset`（清浮字，不动方块）；下一局 `world/setup` 重放模板复位；`/reload` 读 `load` 不碰词。
- **生成器配合**：`gen_world.py` 的 `ALLOWED_BLOCKS` 加 `amethyst_block`（B4 回音石此前在允许表外）与 `soul_campfire`；`LIGHT_EMITTERS` 加 `soul_campfire`；`_campfire` 模板只写 `{"lit": "true"}`——1.20.1 放置时会按下方是否干草把 `signal_fire` 重置，模板写 `true` 只是假象（实机探针发现 `campfire[lit=true,signal_fire=true]` 查不到）；camp/rest 结构重生成。
- **模块**：`tools/confirm_ingame.py`（289 行：`validate_config` / `build` / `generated_lines` / `reset_lines` / `load_lines`）；`tools/flip_ingame.py`（720 行：`validate_config` / `build` / `generated_lines` / `_protect_cells`；`MAX_OPS=24` / `MAX_EXTRAS=3`）；`game.json` 的 `confirm` / `flip` 块；`build.py` 接线（导入、`CONFIRM_ARCHIVE_OBJECTIVES`、`objective_specs`/`validate_config`、`load`、`player/triggers`、`run/start`、`run/cleanup`、`help`、`build_presentation` 的 `hud/confirm`、`build_confirm`/`build_flip`、`build_all`）；`verb_ingame.py` 只加 1 行（`w` 触末尾调 `confirm/on_wait`）。
- **新文件**：`tools/confirm_ingame.py`、`tools/confirm_words.json`、`tools/flip_ingame.py`、`tools/flip_texts.json`、`tools/e2e_b5.py`、`tests/test_confirm_ingame.py`、`tests/test_flip_ingame.py`、`tests/test_e2e_b5.py`、`tests/evidence/b5-e2e-*`、`docs/research/2026-12-29-b5-confirm-flip-e2e.md`、`docs/research/2026-12-29-b5-world-survey.md`（子代理 b5-world-survey 的世界勘察：9 房逐族方块清点、可换格数、保护格与建议 E2E 断言）。

## 3. 验收判据与实测

| 判据 | 实测 | 结论 |
|---|---|---|
| 离线：构建 + 接线 + 文本 + 回归 | `test_build.py` PASS（`BUILD: 857 functions, 75 predicates, 983 files`）；`test_confirm_ingame.py` **183 PASS / 0 FAIL**；`test_flip_ingame.py` **101 PASS / 0 FAIL**；`test_verb_ingame.py` 118；`test_stele_ingame.py` 456；`test_echo_ingame.py` 149；`test_verb_texts.py` 9/9 节 2104/2104；`test_stele.py` 282；`test_stele_pool.py` 9/9；`test_stele_echo.py` 645；`test_resources.py` PASS；`gen_world.py --check` 10/10；`test_e2e_v4.py` **175 PASS**；`test_e2e_b4.py --final` **178 PASS**；`test_e2e_b5.py --final` **215 PASS**；`test_slice.py` **54 PASS** | **PASS** |
| 实机：B5/B6 确认与翻面 E2E（Fabric 1.20.1 + Carpet + Mineflayer + RCON） | `tools/e2e_b5.py`：**105 PASS / 0 FAIL**（A–G 七组 + 部署/启停；六局编排：词表/九簇/额度 2 → 说词→滑石→翻面→词消费→已翻不重翻→满 2 间第 3 间不翻→按房保留→收局清场但方块保留到下一局→`/reload` 词保留；9 房改动格数/抽样块/保护格/浮字 NBT 全核；证据 `tests/evidence/b5-e2e-*`） | **PASS** |
| 实机：B2 回归（B5/B6 改动后） | `tools/e2e_b2.py`：91 PASS / 0 FAIL | **PASS** |
| 实机：B3 回归（B5/B6 改动后） | `tools/e2e_b3.py`：106 PASS / 0 FAIL | **PASS** |
| 实机：B4 回归（B5/B6 改动后） | `tools/e2e_b4.py`：89 PASS / 0 FAIL | **PASS** |
| 切片包确定性与结构 | `make_slice.py` → `dist/bounty-abyss-v4.0.0-slice.5.zip`（996 条目，1,239,060 B，sha256 `dbcd0b59da3f021ddb69104b1ba932002dd921ef36b538c85e75f5ebce68e0ef`）；`test_slice.py` **54 PASS / 0 FAIL**；切片 1–4 的 zip 未被改动 | **PASS** |
| CI（GitHub Actions，Linux 离线） | run `52436986164`（cabb99f）/ `52437674176`（d3f1104）/ `52438817055`（e436013）/ `52438823607`（tag）→ `success` | PASS |
| 真人观感 / 真人鼠标右键 / 多人 | 未做（铜绿/魂灯/深板岩/鎏金祭坛/白幡等里侧材质观感、翻面浮字字号与可读性、音效听感、真人鼠标右键/踩踏触发、多人并发） | **未验证** |
| `e2e_v4` 自动通关（M1-5） | 切片 2 遗留 1/20 次通关（不稳定），本切片未重跑（`test_e2e_v4.py` 175 PASS 保持） | **部分验证（不稳定）** |

## 4. 实机覆盖（`e2e_b5.py`，105 项）

- **105 项 = A 初始/静态 6 + B 提示/热重载 5 + C 九房翻面格数 27 + D 确认协议 17 + E 六局编排 43 + G 回归 2 + 其他（部署/启停/收尾）5**；逐项见 `tests/evidence/b5-e2e-playthrough.txt`（147 行）。
- **A（6）**：词表 9 词 / 9 簇 × 12 词 / 额度 2 / 四提示文案；`flip_texts` 9 房 × 2 行且各房恰一行含 `{word}`；清场后 48 interaction / 45 标签 / 0 动词浮字 / 0 翻面浮字 / 0 碑文；`c_cnt` / 9×(`cw`,`fl`) / `ab_phase` / `ab_room` / `#v_*` 全归零；9 房基线格在位；72 保护格在位。
- **B（5）**：局外说词 → 「不是说话的时候」；越界词（10）→ 「没听清」；`/reload` 后包已重载（`confirm/hint` 可调）且 `#cw1=6`、`phase=2`、`room=1` 保留、48/45 实体不变；开局提示含「它不答话」；HUD「里侧 0/2」+「已触 0/5」。
- **C（27）**：9 房 × 3——改动格数（133 / 16 / 1127 / 25 / 8 / 10 / 49 / 2 / 2）、抽样格由原方块变里侧方块（如 entrance 金块→氧化铜、combat_b 黑石→深板岩、rest 营火→魂火、elite 红石灯 `lit=false`、event 祭坛→镀金黑石、shop 红白旗互换、boss 红幡→白幡、fork 金块→氧化铜/海晶→荧石）、每房 8 保护格不动。
- **D（17）**：说词静默登记（无消息）→ 站滑石 50 tick 前不翻 → 满 50 tick 翻面（`#fl`=1、`c_cnt`+1、词消费 `#cw`=0、浮字 2 行按词渲染、HUD `1/2`、`已触 1/5`）；改口（休整 4→9，用「归」翻）；已翻再站 4.6s 不重翻不重发；满 2 间后第 3 间说词照记（`#cw2=2`）但站 3.4s 不翻（`#fl2=0`、`c_cnt=2`、词保留、HUD `2/2`）；两房各自登记、后房翻面不伤前房词（战斗房 A `#cw2=2` 保留，回 A 用保留词翻）；休整/商店落点即滑石（进房立即说词即翻）。
- **E（43）**：六局编排，每局 7 项——开局（`ab_phase=2` / `ab_room=1`）、提示、HUD、新局清空（`c_cnt`/`cw`/`fl`/浮字/`#v_show`）、基线格在位、`abandon` 收局清场（浮字 0 / 48 interaction / 45 标签 / 计数 0）、**收局不重置方块**（已翻房保留到下一局开局）。六局：① 入口（等→水）+ 岔路（等→石），战斗房 A 说 2 被额度挡；② 休整（4→改口 9→归）+ 精英（说 1 等→灯）；③ 战斗房 A 说 2 / B 说 5 → B 等翻 → 回 A 用保留词翻；④ 事件（说 7 等→字）+ 商店（即说 8 等→风）；⑤ 王座（说 9 等→归）；⑥ 九房基线复原（`world/setup` 复位后不翻）。
- **G（2）**：B4「已触」行不回归；HUD 9 函数/实体计数 48/45 保持。**其他（5）**：部署、启停、证据落盘、探针服停止与端口释放、主树 pack 恢复、`gamerule sendCommandFeedback` 恢复。
- **真实 vs 模拟**：开局 `/trigger ab_start set 1`、说词 `/trigger ab_word set n` 由 mineflayer 客户端真实发聊天命令；翻面触发走真实 `verb/touch/{房}/w` 链路（bot 站位 tp 到滑石 + 服务端 50 tick 累计）；浮字用 RCON `data get` 读 NBT（文本/颜色/`Pos`），方块用 `execute if block` 查。RCON 仅用于清场、读状态、`tp` 站位、`room/enter` 模拟进房、`finish/abandon` 模拟收局。
- 复现：`python tools/e2e_b5.py`（约 2–3 分钟；证据四件套写 `tests/evidence/b5-e2e-*`）。

**收敛过程**：设计前先派子代理 `b5-world-survey` 做世界勘察（9 房逐族清点、可换格数、保护格、建议断言），发现 rest/shop 浮字与营火/柜台重叠 → 改 `text_at` 到 `(13.5,4.35,16.5)`；fork 无物理变化 → 补 2 条 fill（25 格）；实机探针发现 `campfire[signal_fire=true]` 模板假象 → 修 `gen_world._campfire` 并重生成 camp/rest；e2e_b5 首跑 105/0（无失败）；回归时 `e2e_b4` 首轮 32 FAIL 是旧 `ab_owner` 标签残留（e2e_b4 清场未 `tag @a remove ab_owner`，B4 末局未 abandon 留下），补 `tag @a remove ab_owner` 后 89/0；B2 回归 91/0、B3 回归 106/0（B3 首跑 1 FAIL 为 `#echo_w_t` 基线未归零，`reset_echo_env` 补先 `#echo_w_t=0` 再 `echo/apply` → 106/0）。

## 5. 复现

```powershell
Set-Location D:\Workspace\Mcproj\projects\bounty-abyss
$env:PYTHONIOENCODING='utf-8'
python tools\build.py
python tests\test_build.py            # PASS / 857 funcs / 75 preds / 983 files
python tests\test_confirm_ingame.py   # 183 PASS
python tests\test_flip_ingame.py      # 101 PASS
python tests\test_verb_ingame.py      # 118 PASS
python tests\test_stele_ingame.py     # 456 PASS
python tests\test_echo_ingame.py      # 149 PASS
python tests\test_verb_texts.py       # 9/9 节 2104/2104
python tests\test_stele.py            # 282 PASS
python tests\test_stele_pool.py       # 9/9 节
python tests\test_stele_echo.py       # 645 PASS
python tools\gen_world.py --check     # 10/10 rooms OK
python tools\make_slice.py            # -> dist\bounty-abyss-v4.0.0-slice.5.zip
python tests\test_slice.py            # 54 PASS
python tests\test_e2e_v4.py           # 175 PASS
python tests\test_e2e_b5.py --final   # 215 PASS（证据/报告校验）
# 实机（需探针服空闲；-Xmx1G；跑完自动停服并恢复主树 pack；约 2–3 分钟）
python tools\e2e_b5.py                # 105 PASS / 0 FAIL
python tools\e2e_b2.py                # 91 PASS / 0 FAIL（B2 回归）
python tools\e2e_b3.py                # 106 PASS / 0 FAIL（B3 回归）
python tools\e2e_b4.py                # 89 PASS / 0 FAIL（B4 回归）
```

## 6. 未验证 / 限制

- **真人观感**：里侧材质观感（铜绿、魂灯、深板岩、鎏金祭坛、白幡/红白旗）、翻面浮字字号/朝向/可读性、翻面音效听感、HUD 第 8 行屏幕观感——未人工验收。
- **真实流程**：说词与翻面触发链路是真实的（mineflayer 发 `/trigger ab_word`；bot 站滑石，服务端 50 tick 累计 → `on_wait` → `go` → `flip`）；但**进房（`room/enter`）与收局（`finish/abandon`）由 RCON 模拟**，真实走门/战斗/终局里完成整套「说词→滑石→翻面」未跑。
- **多人**：`ab_confirm` 为全局单份（与 B2/B3/B4 同）；`#c_cnt`/`#cw`/`#fl` 全局共享，多玩家会互相占用额度与翻面。
- **边界**：说词不是自由聊天输入——只认 `/trigger ab_word set 1..9`（九词；自由文本解析不在本切片）；词簇 108 只是归纳词表/审校口径，游戏不读；额度满或已翻时**静默**（无提示），玩家靠 HUD「里侧 x/2」与提示文案理解；翻面文案固定按词渲染，无随机/多套；「已翻不重翻」「满 2 间不翻」只在站滑石时判定；`说词后无任何消息` 依赖 `gamerule sendCommandFeedback false` 抑制 `/trigger` 自身命令反馈（tellraw 提示不受影响）；保护格只含触石脚位与滑石（其余家具/灯笼可被翻面 op 覆盖，已按设计）。
- **自动通关**：`e2e_v4` 仍不稳定（切片 2 记录 6 轮 20 次仅 1 次通关），本切片未重跑；`test_e2e_v4.py` 175 PASS 保持。
- **后续**：B7 lint 全量接入、B8 裂缝回廊、B9 存在型精英、B10 投词祭坛（可选）、游侠与九室、真人试玩不在本切片。

## 7. 发布物

- `dist/bounty-abyss-v4.0.0-slice.5.zip`（996 条目，1,239,060 B，sha256 `dbcd0b59da3f021ddb69104b1ba932002dd921ef36b538c85e75f5ebce68e0ef`）
- `docs/versions/v4-slice.5.md`（本文）、`docs/research/2026-12-29-b5-confirm-flip-e2e.md`、`docs/research/2026-12-29-b5-world-survey.md`
- 新文件：`tools/confirm_ingame.py`（289 行）、`tools/confirm_words.json`（9 词 × 12 词 = 108）、`tools/flip_ingame.py`（720 行）、`tools/flip_texts.json`（9 房 × 2 行）、`tools/e2e_b5.py`（919 行）、`tests/test_confirm_ingame.py`（437 行）、`tests/test_flip_ingame.py`（620 行）、`tests/test_e2e_b5.py`（729 行）、`tests/evidence/b5-e2e-*`
- 改动：`game.json`（`confirm` / `flip` 块）、`tools/build.py`（`ab_confirm`/`ab_word`、`confirm/*`、`flip/*`、`hud/confirm`、第 13 条 help、`run/start|cleanup`、`build_confirm`/`build_flip`）、`tools/verb_ingame.py`（`w` 触末尾 `confirm/on_wait`）、`tools/gen_world.py`（`amethyst_block`/`soul_campfire`、`_campfire` 只写 `lit`、camp/rest 结构重生成）、`tools/e2e_b2.py`、`tools/e2e_b3.py`、`tools/e2e_b4.py`（清场 `tag @a remove ab_owner`）、`tests/test_verb_ingame.py`（`w` 触多一行 on_wait）、`tests/test_e2e_v4.py`（HUD 9 函数）、`tools/make_slice.py`、`tests/test_slice.py`、`tests/test_build.py`、`.github/workflows/ci.yml`、`pack/`
- 切片 1–4 的 zip 保留在 `dist/`，不再单独发 tag；切片 4 文档见 [v4-slice.4.md](v4-slice.4.md)。

## 8. 提交与 CI

- `cabb99f`：B5/B6 特性（`confirm_ingame.py`/`confirm_words.json`/`flip_ingame.py`/`flip_texts.json`/`e2e_b5.py`/`test_confirm_ingame.py`/`test_flip_ingame.py`/`test_e2e_b5.py`/`game.json`/`build.py`/`verb_ingame.py`/`gen_world.py`/`pack/`/`dist/bounty-abyss-v4.0.0-slice.5.zip`）+ 实机证据 + 报告 + 切片 5（`make_slice.py`/`test_slice.py`）+ 文档（`v4-slice.5.md`、README/versions/taskboard/daily/ci）。
- 文档回填 `d3f1104`；收口补记 `e436013`（tag `v4.0.0-slice.5` 指向）；push `origin/main` + tag。
- CI：run `52436986164`（cabb99f）/ `52437674176`（d3f1104）/ `52438817055`（e436013）/ `52438823607`（tag）→ `success`（Linux 离线：Bounty Board + Bounty Abyss 构建/不变量 + V4 模板/资源包/碑文/池/回响/动词/确认/翻面/切片 5 全链）
