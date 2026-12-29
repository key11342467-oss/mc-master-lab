# B10 投词祭坛 · 实机 E2E 报告（2026-12-29）

> 范围：B10 实机行为验证（探针服 Fabric 1.20.1 + 真实 mineflayer 玩家 + RCON 证据）。
> 脚本：`projects/bounty-abyss/tools/e2e_b10.py`；证据：`projects/bounty-abyss/tests/evidence/b10-e2e-*`；结果卡：`.tools/round-7/e2e-b10-result.md`。
> 结论先行：**89 PASS / 0 FAIL / 89 项**（2026-12-29 18:25 修复后复跑，exit=0）。首轮 18:15 为 **77 PASS / 12 FAIL**，12 项 FAIL 全是**同一个实现缺陷**——成功投词后额外播报一条空手 `empty` 文案；主会话按本线定位修复 `_offer_lines` 顺序并重建 pack 后复跑，12 项全部转 PASS。核心机制（读碑掉词/磨损/full、持久、11 词映射、首次长出与结构状态、重复投不重铺、真实右键、无祭坛行为、`apply` 静默复原、日志 0 错误）全部 PASS。首轮按委派边界未修改实现；修复由主会话完成（见 §3）。

## 0. 依据来源与成功判据

**依据来源**
- 委派卡：`.tools/round-7/prompts/e2e-b10.txt`（第 7 轮并行线 A）。
- 规格/实现：`docs/research/2026-12-29-b10-word-altar.md`、`docs/versions/v4-slice.9.md`、`projects/bounty-abyss/tools/word_altar_ingame.py`、`projects/bounty-abyss/game.json`（`word_altar` / `stele`）、`projects/bounty-abyss/pack/data/abyss/functions/word_altar/*`、`world/setup`、`run/start`、`run/reset_scores`、`player/triggers`、`load`、`advancements/altar_offer.json`。
- 实机模板：`projects/bounty-abyss/tools/e2e_b9.py`、`e2e_b2.py`、`e2e_b4.py`、`e2e_v4.py`、`tools/bot-e2e/b4_verb_bot.mjs`。

**成功判据（判据 → 实测）**

| # | 判据 | 实测 | 结论 |
|---|---|---|---|
| 1 | 主树 B10 数据包部署进探针世界并加载（33 个 `word_altar/*` 函数、3 个结构 NBT、1 个进度；日志 0 函数/命令/结构错误） | 部署 1089 文件 = 主树 pack；`A1–A10` PASS；`H2` 0 命中错误 | **PASS** |
| 2 | 真实 bot `/trigger ab_read set K`：空手首读 → 聊天顺序 题名→掉字→正文；`@s ab_waltar` 置位；`#wornK=1` | `B1` 槽 1（条目 1/无字/字）：order `title=0, tip=1, body=[2]`，`@s=1`、`#worn1=1` | **PASS** |
| 3 | 同槽再读不再掉（worn 优先于 full）；持字读新碑 full 且不磨损；空槽无提示不磨损 | `B2`（槽 1 再读，`@s=1`、`#worn1=1`）；`B3`（槽 2 持字 full，`#worn2=0`）；`B4`（空槽 12 仅空碑提示，`#worn12=0`） | **PASS** |
| 4 | 跨 `/reload` 后持字/磨损保留且读碑挂接仍生效；下一局（`run/start` 含 `run/reset_scores`）后仍持字 | `C1`（banner 1→2，`@s=1`、`#worn1=1`、`#worn2=0`）；`C2`（reload 后槽 2 仍 full）；`C3`（cleanup→真实 `ab_start`→`@s=1`、`#worn1=1`） | **PASS** |
| 5 | 11 词逐一读碑掉字并按固定表投放：`字/遇/遗→bridge`、`去/竟/歇→water`、`章/取/物/伏/刃→road`；首次长出回执 `raised`、`@s ab_waltar=0`、`#raised_<效果>=1`、45 格结构 + 状态与 `gen_world` 模板一致 | `D1–D45` 功能项全部 PASS：11 词读数与回执映射全部正确；桥/水/路首次长出 45/45 格 + 栅栏连接态 + 水 `level=0`（池外两侧 air）；挖洞后重复投不重铺 | **PASS**（文案缺陷见下） |
| 6 | 重复投同类只消耗+回执 `already`、不重复长 | 遇/遗（bridge）、去/歇（water）、取/物/伏/刃（road）均收到 `already`；桥面 `(2063,252,1946)` 挖洞后仍 air；`#raised_*` 不变 | **PASS**（文案缺陷见下） |
| 7 | 真实右键祭坛 interaction → `player_interacted_with_entity` → `altar_offer` → `offer_adv` → 投词；连续两次生效（撤销重臂） | `E1–E2`、`E4–E5` PASS：`use_entity` mouse=2 发往 interaction id 585 @ `(2057,252,1949.5)` 无回执，mouse=0 立即触发；两次右键（遇/遗）均收到 `already` 回执并消耗持字 | **PASS**（mouse=2 不触发，同 B4 观察） |
| 8 | 空手（未设置分数与 0）→ `empty`；移除 `ab_altar_int` 后右键不触发、`/trigger` 仍生效（无门控，设计边界） | `F1`（未设置分数）PASS；`F2`（0）PASS；`F4–F5` PASS（服务端 0 个、客户端不再追踪；无回执且仍持字）；`F6` 主功能 PASS（无祭坛时 trigger 仍投词成功） | **PASS**（F6 同受文案缺陷影响，见 F7 FAIL） |
| 9 | `run/start` 的 `word_altar/apply` 静默复原：`fill` 清空三地块后开新局，`#raised_*` 保留、三块 45 格结构复原、无播报 | `G1–G8` PASS：fill 后采样 air；新局开局 `offer_msgs=[]`；桥/水/路 45/45 + 状态复原；`ab_altar_int` 恰好 1 个 @ `(2057,252,1949.5)`（宽 1.8/高 2.8/response 1b），总 interaction=49 | **PASS** |
| 10 | 成功投词只应输出主回执（`raised`/`already`），不应出现空手 `empty` | 首轮：每次成功投词额外输出 `祭坛上没有字可收。先去碑林读一块碑。`（12/12 次）→ **FAIL**；修复 `offer` 顺序（先 `empty` 后 `offer_word`）并重建 pack 后复跑：`D2/D9/D15/D18/D23/D30/D33/D36/D39/E3/E6/F7` 全部 PASS | **PASS（修复后）** |
| 11 | 服务端日志无函数/命令/结构错误；收尾停服并释放端口 | `H2` PASS（0 命中；WARN=8；`Can't keep up`×1 为启动瞬时，不计入）；`clean stop` PASS | **PASS** |

## 1. 环境与部署

- 探针服：`.tools/probe-server/`（Fabric 1.20.1 + Fabric API 0.92.13 + Carpet 1.4.112，46 mods；世界 `bounty-demo-v3-world-20261228`；端口 25567 / RCON 25577，密码 `probe_local_20261227`；Java 17 `C:\Program Files\Java\java17\jdk-17.0.12.7-hotspot\bin\java.exe`；JVM `-Xmx1G -XX:MaxMetaspaceSize=256M -XX:+UseG1GC -jar fabric-server-launch.jar nogui`）。
- 部署：`e2e_b10.py` 复用 `e2e_b2.Ctx` 部署逻辑，将主树 `projects/bounty-abyss/pack`（磁盘 1089 文件）覆盖到探针世界 `datapacks/bounty_abyss`，并复制资源包；跑完后 `restore_main_pack()` 再把主树 pack 部署回探针。**探针世界原本是旧包（916 函数、无 `word_altar` 函数），本次已替换为切片 9 的 B10 包（949 函数，磁盘含 13 结构共 1089 文件）。**
- 玩家：真实 mineflayer 4.39.1 客户端 `AltarB10Bot`（`tools/bot-e2e/b4_verb_bot.mjs`：支持 chat / use / entities / join / quit / exit）。bot 发 `/trigger ab_start`、`/trigger ab_read`、`/trigger ab_altar` 与 `use_entity` 右键协议包；聊天顺序取 bot `message` 事件流。
- RCON 用途（全部记录于 `b10-e2e-rcon.jsonl`）：
  - 清场与初始状态（`run/cleanup`、`world/setup`、`run/reset_scores`、`kill @e`、档案分数清零）；
  - 置碑槽内容：`#st1..11 ab_stele = 1/5/11/17/20/32/56/80/82/84/86`（分别对应 字/竟/去/章/取/遇/遗/物/伏/歇/刃，11 词各一；未走真实战斗刻碑流程，也未重绘碑文展示实体）；
  - 把 bot `tp` 到奇遇房祭坛旁 `(2057,252,1951)`（yaw 180）；读分数/方块/实体/NBT；`reload`；
  - `fill`/`setblock` 破坏地块（验证重复投不重铺与 `apply` 复原）；`stop`。

## 2. 覆盖项与 PASS/FAIL 数

总结果（**修复后复跑**，2026-12-29 18:23–18:25，exit=0）：**89 PASS / 0 FAIL / 89 项**。首轮（修复前，18:15）为 77 PASS / 12 FAIL（12 FAIL 全为同一 empty 文案缺陷检查）。下表为复跑分组：

| 组 | 覆盖内容 | PASS | FAIL |
|---|---|---|---|
| 环境/其他 | 部署、服务端启动、datapack banner、干净停服端口释放 | 4 | 0 |
| A | 静态/部署一致性（33 函数、3 结构、进度、接线、映射、load 声明）+ 初始档案清零/地块空 + `ab_start` 的 `world/setup` 祭坛 interaction（49 interaction） + 传送到祭坛 | 13 | 0 |
| B | 读碑掉词（首读、再读 worn、持字 full、空槽） | 4 | 0 |
| C | `/reload` 持久、reload 后挂接、下一局 `run/start` 持久 | 3 | 0 |
| D | 祭坛投词（11 词读数+回执+状态、首次结构 45 格与状态、重复投、挖洞不重铺、水无溢流） | 42 | 0 |
| E | 真实右键 interaction（mouse=2 试探 + mouse=0 命中；遇、遗两次，验证 `altar_offer` 撤销重臂） | 6 | 0 |
| F | 空手未设置分数、空手 0、无祭坛（kill interaction 后右键无效、trigger 仍生效） | 7 | 0 |
| G | `run/start` 的 `apply` 静默复原（fill 清空→新局→三块结构+状态恢复+祭坛 interaction 重建） | 8 | 0 |
| H | 收尾清场（地块/档案/run cleanup）+ 服务端日志体检 | 2 | 0 |

判据明细（每条的命令、坐标、期望/实际、聊天事件）见 `projects/bounty-abyss/tests/evidence/b10-e2e-playthrough.txt`；原始 RCON 命令/回包见 `b10-e2e-rcon.jsonl`；bot 协议事件见 `b10-e2e-bot.jsonl`；服务端日志见 `b10-e2e-server.log`。

### 2.1 关键实测摘要

- `run/start` 的 `world/setup` 后：`ab_altar_int` 恰好 1 个，`Pos=[2057.0d,252.0d,1949.5d]`，`width:1.8f`、`height:2.8f`、`response:1b`、`Tags:["ab_altar_int"]`；`type=minecraft:interaction` 总数 49（12 碑 + 36 触石 + 1 祭坛）。
- 桥 `(2063,252,1946)`：45/45 格与 `gen_world.build_word_altar("bridge")` 模板一致（橡木木板 15 + 橡木栅栏 10 + air 20）；栅栏连接态 `east/west/north/south` + `waterlogged=false` 与模板一致。
- 水 `(2063,252,1949)`：45/45 格一致（錾制深板岩 12 + 水 3 + air 30）；3 格水均 `level=0`；池外两侧 `(2062,252,1950)`、`(2068,252,1950)` 仍 air（无溢流）。
- 路 `(2063,252,1952)`：45/45 格一致（土径 5 + 圆石 3 + 苔石 5 + 石砖 2 + air 30）。
- 重复投不重铺：先用 RCON 把桥面 `(2063,252,1946)` 置 air，再真实右键投「遇」（bridge 已长出）→ 收到 `already` 且该格仍 air；之后 `apply` 新局测试又把该洞复原为木板（G3）。
- 11 词读数/映射（真实 bot `/trigger ab_read` → `/trigger ab_altar`）：字→桥、竟→水、去→水、章→路、取→路、遇→桥（右键）、遗→桥（右键）、物→路、伏→路、歇→水、刃→路；首次 raised = 桥(字)、水(竟)、路(章)，其余 8 次均 already 且消耗持字。
- 右键：`use_entity` mouse=2 payload（`x=0,y=1,z=0.5`）发往 interaction id 585 后 2.2s 无任何回执；随后 mouse=0（无命中点）立即收到回执；第二次右键另一个字（遗）同样 mouse=2 无回执、mouse=0 生效 → 证明 `offer_adv` 末尾 `advancement revoke @s only abyss:altar_offer` 使进度可再次触发。
- 无祭坛（kill `ab_altar_int`）：服务端计数 0，bot 客户端 entities 列表不再有该位置 interaction；`use_entity` 行为无 `altar` 回执且仍持字「去」(@s=4)；`/trigger ab_altar set 1` 仍成功投词（`already` 水回执、@s→0）——与设计文档“触发入口不按距离/实体门控”一致，已记为边界观察。
- `/reload`：banner 1→2，`@s ab_waltar=1`、`#worn1=1`、`#worn2=0`、`#worn12=0`、`#raised_*=0`；reload 后读槽 2 仍输出 full（挂接有效）。
- 服务端日志：`Failed to load function` / `Failed to execute function` / `Unknown function` / `Unknown or incomplete command` / `Couldn't load` / `Error executing` / `Parsing error` / 结构相关 / `Exception` / `ERROR` 全 0；WARN 8 行；`Can't keep up` 1 次（启动/传送载入瞬时，不计入判定）。

## 3. 首轮抓到并已修复的实现缺陷（empty 文案顺序）

**缺陷：每次成功投词都会额外播报一条空手 `empty` 文案。**

- 位置（修复前）：`projects/bounty-abyss/tools/word_altar_ingame.py::_offer_lines` 生成的 `word_altar/offer.mcfunction`：
  ```mcfunction
  execute if score @s ab_waltar matches 1..11 run function abyss:word_altar/offer_word
  execute unless score @s ab_waltar matches 1..11 run function abyss:word_altar/empty
  ```
- 触发：任意玩家持字（`@s ab_waltar` 1..11）在祭坛旁 `/trigger ab_altar set 1`，或真实右键 `ab_altar_int`（`altar_offer` → `offer_adv` → `offer`）。
- 期望（研究记录 §2.5/§5.3 与 `word_altar_ingame.py` 顶部注释：“持字 → offer_word；空手 → empty；空手与非法词值统一走 empty”）：
  - 持「字」首次投桥：仅 1 条聊天 `祭坛收下字，桥长出一寸。`
  - 持「去」重复投水：仅 1 条聊天 `祭坛收下去，水已有一寸，不再长。`
- 首轮实际（2026-12-29 18:14 实测，`b10-e2e-run1/2.out` 与首轮 bot 事件）：
  - 持「字」投桥：连续 2 条聊天：`祭坛收下字，桥长出一寸。`（绿色，预期）→ `祭坛上没有字可收。先去碑林读一块碑。`（灰色，empty 文案，**不应出现**）。
  - 12/12 次成功投词全部复现：11 个词（字/竟/去/章/取/遇/遗/物/伏/歇/刃）+ F6 无祭坛时再投「去」；trigger 与真实右键入口均复现（两入口都落到 `word_altar/offer`）。
  - 其余状态均正确：`@s ab_waltar=0`、`#raised_*` 正确变化、结构正确长出、回执主文案正确。
- 根因（MC 函数同步顺序求值）：`offer` 第一行调用 `offer_word → offer/{effect}`，其末尾执行 `scoreboard players set @s ab_waltar 0` 消耗持字；控制返回 `offer` 后，第二行 `execute unless score @s ab_waltar matches 1..11 …` 重新求值此时 @s=0，于是命中 `word_altar/empty`。离线单测（修复前 `test_word_altar_ingame.py` 452 PASS）只检查生成文本与模型，未覆盖该游戏内同步顺序语义，故未拦住。
- 影响：不阻断核心玩法（投词、消耗、标记、放结构、重复回执、右键、apply 均正确），但每次成功投词都会误导性地提示“祭坛上没有字可收”。
- **修复（主会话，18:21–18:23）**：`_offer_lines` 两行改为先判空手、后判持字（`execute unless score @s ab_waltar matches 1..11 run function abyss:word_altar/empty` 在前、`.../offer_word` 在后），并在 `tests/test_word_altar_ingame.py` 补顺序回归断言（空手行索引 < 持字行索引；**453 PASS / 0 FAIL**）；用 `build.py` 重建 pack（949 函数 / 1089 文件 = 1076 + 13 结构）后 `pack/.../word_altar/offer.mcfunction` 已更新。
- **修复后复跑（18:23–18:25）**：`python -X utf8 projects\bounty-abyss\tools\e2e_b10.py` → **89 PASS / 0 FAIL / 89 项（exit=0）**；12 项缺陷检查（D2/D9/D15/D18/D23/D30/D33/D36/D39/E3/E6/F7）全部 PASS；证据（playthrough/bot/rcon/server.log，18:25）已刷新为复跑版本，复跑输出 `.tools/round-7/e2e-b10-run3.out`；首轮输出留在 `.tools/round-7/e2e-b10-run{1,2}.out`。
- 同缺陷在 `e2e_b10.py` 中拆为独立检查项（首轮 D/E/F 组的 12 项 FAIL）；功能项（主回执/消耗/标记/结构）单独判定 PASS。
- 首轮时按委派边界线 A 未改实现，仅记录差异；修复与复跑由主会话完成（源码、单测、pack 重建、实机复跑）。

**其它实测观察（不算不符，记录备查）**
- 真实右键：mineflayer `use_entity` mouse=2（带命中点 `x=0,y=1,z=0.5`）未触发 `player_interacted_with_entity`，mouse=0 触发；与 B4 触石观察一致。B10 的 `altar_offer` → `offer_adv` → `offer` 链路与进度撤销重臂通过真实右键两次投词验证。
- `/reload` 时 `load.mcfunction` 里 `scoreboard objectives add ...` 对已存在 objective 会输出已存在提示（日志不计入错误；`ab_waltar`/`ab_altar` 正常保留，`add 0` 未覆盖分数）。
- 探针世界原本部署的是 B9 旧包（916 函数）；本次 E2E 部署后为切片 9 的 B10 包（949 函数/1089 磁盘文件），跑完已把主树 pack 重新部署回探针世界。

## 4. 未验证 / 限制

1. 真人客户端鼠标右键祭坛的实际手感与命中箱观感（anchor 为估算）；真实走完整流程到奇遇房祭坛投词的动线。
2. 真实战斗/终局刻碑后再读碑（本脚本用 RCON 直接置 `#stK ab_stele` 模拟已刻碑文；未重绘碑文 `text_display`，也未验证“碑名磨损后世界内碑面是否缺字”——按设计本切片磨损只体现在读碑聊天）。
3. 桥/水/路方块在真实客户端里的肉眼外观，以及水持续 tick 的表现（本次只验协议层方块状态与 `level=0`、池外 air）。
4. 多人并发（`#worn*` / `#raised_*` 为全局档案，按设计未做多人隔离）。
5. 完整服务端重启（停服→再启动）后的持久；本次已验证 `/reload` 与“下一局 `run/start`（含 `run/reset_scores`）”两条持久路径。
6. 成功投词额外 `empty` 文案缺陷：已修复并实机复跑（89/89，见 §3）；真人端表现仍属未验证。
7. 真实右键 mouse=2 不触发的原因（mineflayer 协议层/服务端 Interaction 行为）未深究；mouse=0 路径已实测可用。

## 5. 改动 / 新增文件

**新增（本线产物）**
- `projects/bounty-abyss/tools/e2e_b10.py`（B10 实机 E2E 驱动）
- `projects/bounty-abyss/tests/evidence/b10-e2e-playthrough.txt`（89 项判据与结果表）
- `projects/bounty-abyss/tests/evidence/b10-e2e-rcon.jsonl`（全部 RCON 命令/响应）
- `projects/bounty-abyss/tests/evidence/b10-e2e-bot.jsonl`（bot 协议事件流）
- `projects/bounty-abyss/tests/evidence/b10-e2e-server.log`（本次探针服日志）
- `docs/research/2026-12-29-b10-word-altar-e2e.md`（本报告）
- `.tools/round-7/e2e-b10-result.md`（结果卡）
- 可选复跑证据：`projects/bounty-abyss/tests/evidence/b10-e2e-v4-playthrough.txt`、`b10-e2e-v4-attempt{1,2}.jsonl`、`b10-e2e-v4-attempt{1,2}-rcon.jsonl`、`b10-e2e-v4-attempt{1,2}-bot.log`、`b10-e2e-v4-server.log`（`e2e_v4.py --evidence-prefix b10-e2e-v4` 生成；该脚本固定还会写 `tests/evidence/v4-e2e-playthrough*.txt`，本线已把本次结果另存为 `b10-e2e-v4-playthrough.txt`，并用 `git checkout --` 把被覆盖的 tracked `v4-e2e-playthrough*.txt` 恢复到 HEAD，保持可写边界）

**运行时状态（允许）**：`.tools/probe-server/**`（探针世界部署的 packet/资源包、世界内实体/方块状态、`.tools/bot-e2e-play/b10/` 日志）；`.tools/round-7/e2e-b10-run*.out`、`e2e-v4-b10.out` 为临时运行日志。

**修复改动（主会话，非线 A）**：`projects/bounty-abyss/tools/word_altar_ingame.py`（`_offer_lines` 顺序）、`projects/bounty-abyss/tests/test_word_altar_ingame.py`（顺序回归断言）、`projects/bounty-abyss/pack/data/abyss/functions/word_altar/offer.mcfunction`（重建）。线 A 本身未改实现与禁止写路径（`game.json`、`build.py`、`gen_world.py`、`stele_ingame.py`、`e2e_v4.py`、bot 脚本、`make_slice.py`、`dist/**`、README、任务板、daily、CI、`docs/design/**`）；未 commit/push。

## 6. 复现命令

```powershell
Set-Location D:\Workspace\Mcproj
$env:PYTHONUTF8='1'; $env:PYTHONIOENCODING='utf-8'
# 起服前确认 25567/25577 空闲、无 java.exe 残留
python -X utf8 projects\bounty-abyss\tools\e2e_b10.py
# 预期（修复后，2026-12-29 18:25 复跑实测）：89 PASS / 0 FAIL / 89 项（exit=0）
# 证据：projects\bounty-abyss\tests\evidence\b10-e2e-playthrough.txt / -rcon.jsonl / -bot.jsonl / -server.log
```

可选（B10 合入后 `e2e_v4` 复跑，2 attempts，独立证据前缀 `b10-e2e-v4-*`）：

```powershell
python -X utf8 projects\bounty-abyss\tools\e2e_v4.py --attempts 2 --username B10V4Bot --evidence-prefix b10-e2e-v4
```

## 7. 收尾状态

- 探针服已 `stop`（日志出现 `Stopping server`），25567/25577 释放，无 java.exe 残留；bot 进程退出；`gamerule sendCommandFeedback` 恢复 true；三块地块与 B10 档案分数在 H1 清零。
- 探针世界 datapack 已恢复为主树 `pack`（修复后 B10，1089 文件 = 1076 + 13 结构）；复跑（18:25）后同样恢复。 

## 8. 可选：B10 合入后 `e2e_v4` 复跑（2 attempts）

- 命令：`python -X utf8 projects\bounty-abyss\tools\e2e_v4.py --attempts 2 --username B10V4Bot --evidence-prefix b10-e2e-v4`
- 时间：2026-12-29 18:16–18:20（Asia/Shanghai）；探针服使用同一 `.tools/probe-server`（主树 B10 包 1089 文件，`reload` 后加载）。
- 结果：**`RESULT: PASS`**；覆盖判据 `coverage: PASS`，6 项检查全 True：`goal_reached`、`goal_act2_title`（首领已陨落）、`boss_node`、`event_node`、`shop_node`、`shop_purchase_or_insufficient`。
  - attempt 1（`B10V4Bot`，route-prefer=event）：**outcome=goal**，耗时 144.6s，rooms=`[boss, camp, combat_a, combat_b, entrance, event, fork]`，event 事件识别为「篝火休息」，`shop_bought=0`，单次缺失 `shop_node/shop_purchase_or_insufficient`。
  - attempt 2（`B10V4BotA2`，route-prefer=shop）：**outcome=goal**，耗时 72.9s，rooms=`[boss, camp, combat_a, combat_b, entrance, fork, shop]`，`shop_bought=1`，单次缺失 `event_node`（由 attempt 1 补齐）。
- 服务端日志：`Failed-to-load functions: 0`、`ERROR lines: 0`、`WARN lines: 6`；`Can't keep up` 1 次（max behind 4068ms / 81 ticks，TPS min≈4.9，瞬时卡顿，驱动记为 WARN）；`clean_stop=True exit=0 ports_released=True`。
- 结论：B10 合入后的 2 次样本均通关（2/2 goal）、覆盖达标（event+shop+购买+首领）；样本仅 2 次，不宣称稳定性外推。
- 证据：`projects/bounty-abyss/tests/evidence/b10-e2e-v4-playthrough.txt`、`b10-e2e-v4-attempt{1,2}.jsonl`、`b10-e2e-v4-attempt{1,2}-rcon.jsonl`、`b10-e2e-v4-server.log`。
