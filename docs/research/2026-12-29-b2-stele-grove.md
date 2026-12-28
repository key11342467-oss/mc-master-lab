# B2 营地碑林 · 设计、实现与验收（2026-12-29）

> 分支 `v4-b2-camp-stele`（基于 `b939fe3`）· 随 `v4.0.0-slice.2` 交付 · Minecraft Java 1.20.1、数据包 `pack_format 15`
> 结论：**离线 + 实机 E2E 全绿**。`test_stele_ingame.py` 456 PASS / 0 FAIL；`test_build.py` 全 PASS；`test_stele_pool.py` 9/9；`tests/test_stele.py` 282 PASS；`e2e_b2.py` **91 PASS / 0 FAIL / 91 项**（探针服 + 真实 mineflayer 客户端登录/聊天/断线重连，RCON 仅旁证）。**未验证**：真人客户端右键碑身触发 advancement（用 `/advancement grant` 链路探针替身）、玩家肉眼观感、多玩家语义。
> 本文件与 `2026-12-29-b2-stele-pool.md`（离线碑文池）配套；B1 生成器见 `2026-12-29-b1-stele.md`。

## 1. 做了什么

每局结束——**胜利、败北、放弃，以及中途离开（静默）**——都会在营地碑林刻下一块碑：

- **碑林**：营地三面环立 **12 块碑**（北排 4 + 西列 4 + 东列 4），每块碑 = 抛光深板岩碑座 + 錾制深板岩碑身 + 灯笼；碑前悬浮题名与正文（`text_display`）。
- **碑额**：`第 N 碑 · <类>`，类由该局事实决定：`终章`（胜利）、`未竟`（败北）、`自去`（放弃）、`无字`（白碑）、`未取`（回避奇遇）、`逢遇`（经历奇遇）、`拾遗`（拿过遗物）、`易物`（买过东西）、`破伏`（精英）、`暂歇`（休息）、`交刃`（战斗）。
- **读碑**：右键碑身（`interaction` → advancement `abyss:stele_read` → `stele/read_adv`）或 `/trigger ab_read set 1..12`（13 = 最近的碑）；聊天栏依次输出题名与正文；空槽提示「（第 K 块碑还空着。）」。
- **槽位循环**：`#run ab_head` 1→12 回绕，写满后覆盖最旧的一块；覆盖只换该槽，其余槽不动。
- **持久**：完成状态写入记分板 `#st1..#st12 ab_stele` 与 `#run ab_head / ab_last_stele`，重启服务端后仍在；`load` 会等区块实体就绪后重绘全部碑文（见 §4）。
- **提示**：胜/败/放弃后聊天栏「◆ 碑林记下了这一局。[ 读最近的碑 ]」；静默局不给在线提示，玩家下次进服时清场回营并收到「◆ 上一局没有走到尽头，碑替你记下了。[ 读最近的碑 ]」。

## 2. 设计

### 2.1 材料 → 桶（确定性映射，无随机）

| 局末状态 | 模式 | 选碑 |
|---|---|---|
| `finish/victory` | 1 | `boss` 桶（3 条等概率） |
| `finish/defeat` | 2 | `death_{ab_act}` 桶（2 条等概率；`ab_act` 1..3） |
| `finish/abandon` | 3 | `abandon_{ab_act}` 桶（2 条等概率） |
| 静默（无人 `ab_owner` 且局未结束，或 `phase=8` 死亡待重生） | 4 | `quiet_pick`（事实 → 桶，见下） |
| 其余/兜底（`act` 越界等） | — | `white` 桶 |

`quiet_pick` 优先级（`#st_sel` 先到先得，只选**精确吻合**的条目）：

1. 买过东西：`ab_bought = 1` → `shop[0]`（换遗物），`= 2` → `shop[1]`（换牌）；
2. 回避过奇遇：`ab_avoid_ev = eid` → `avoid_<event>`（单条）；
3. 做过奇遇选择：`ab_choose_ev / ab_choose_opt / ab_choose_br` 精确匹配 `event_<event>` 条目的 `(option, branch)`（`branch=1` 为 `effects` 或概率选项的 `success` 分支，`0` 为 `fail` 分支；同一 option 的 success/fail 未分文时只对应同一桶，见 §7）；
4. 拿过遗物：`ab_last_relic = r`，`ab_relic_cnt` 1 → `relic_<r>_1`、2 → `_2`、3.. → `_many`；
5. 岔路落点：`ab_node` 1→`fight`、2→`elite`、3→`rest`（`node` 4/5 由奇遇/商店追踪覆盖）；
6. 到访兜底：`ab_visit_elite/rest/fight = 1` → 对应桶；
7. 白碑：`white` 桶随机 1 条。

说明：`ab_node` 在写碑时已被 `run/cleanup` 清掉之前读取；以上追踪分数都在 `STATE_OBJECTIVES` 里（`run/start`、`run/cleanup` 清零），跨局不串。

### 2.2 碑文池（离线，`tools/stele_pool.py`）

- 60 桶 / 87 条（id 1..87 连续）：white 4、death_1..3 各 2、abandon_1..3 各 2、boss 3、avoid_<12 事件> 各 1、event_<12 事件> 各 2、relic_<8 遗物>×3、shop 2、elite 2、rest 2、fight 2。
- 条目 `{id, bucket, text, lines(1-2 行，单行 ≤16 字、双行 ≤13 字/行), chars, option/branch(事件条目), ...}`；80 条由 `stele.generate` 对合成 run_log 生成（含可达性 witness），27 条模板直出（`white-4`、`mc-burn`、`cf-warm`、`rl-take`×24）。
- 池是**离线确定性产物**（seed 20261229）；`build.py` 启动时重新校验，运行时只读 `stele_pool.json`，游戏内不跑 Python。
- 详见 `2026-12-29-b2-stele-pool.md`（含 5/24 relic generate 可达、19/24 模板直出等口径）。

### 2.3 坐标与实体

- 营地局部 27×27，原点 `(1856, 251, 2080)`，玩家脚 y=252；碑位（局部 x,z；face 朝中心）：
  `(9,4),(11,4),(15,4),(17,4)` 北排；`(5,9),(5,12),(5,15),(5,18)` 西列；`(22,9),(22,12),(22,15),(22,18)` 东列。
- 碑身：`(x,252,z) polished_deepslate`、`(x,253,z) chiseled_deepslate`、`(x,254,z) lantern[hanging=false]`（`world/setup` 用 `setblock` 放置，不改 `gen_world.py`/`camp.nbt`）。
- `interaction`：`(x+0.5, 252.0, z+0.5)`，`width 1.6 height 2.8`，`Tags:["ab_stele_int_K"]`；`world/setup` 先按 12 个精确 tag 清旧再召唤（幂等；不能用 `tag=ab_stele_int` 前缀，否则残留实体清不掉）。
- `text_display`（重绘时全量 kill + summon，**不用 `data modify`**）：位置 = 碑心朝营地中心偏移 `0.62`；题名 `y=255.05`（`gold`,`bold`），正文行 `y=253.72 / 253.24`（`white`），单行 `y=253.48`；`billboard:"center"`、`alignment:"center"`、`line_width:300`、`view_range:1.0f`、`scale 0.85`、`background:0`、`shadow:1b`、`see_through:0b`。实体 tag：`ab_stele_txt` + `ab_stele_title`/`ab_stele_l1`/`ab_stele_l2` + `ab_stele_sK`（供测试按角色/槽位取数）。
- 实体数量 = Σ(1 题名 + 正文行数)（单行条目 2 个、双行 3 个；12 槽满时 24–28 个）。

## 3. 实现

### 3.1 新增/改动文件

- `tools/stele_ingame.py`（新，~700 行）：数据包生成块——`stele_*` 函数、`stele/pick` 谓词、`abyss:stele_read` advancement、`ring_specs`/`world_setup_lines`（碑身 + interaction 清场/召唤 + `paint_all`）、`STELE_STATE_OBJECTIVES`、`_check_text` 等；作为纯函数被 `build.py` 调用。
- `tools/build.py`：新增 `data` 文件通道（`Pack.data_file` / `Pack.files` 输出 `data/abyss/...`）；`Builder.stele` / `stele_pool`；新增 STATE（`ab_quiet, ab_orphan, ab_relic_cnt, ab_last_relic, ab_bought, ab_visit_fight, ab_visit_elite, ab_visit_rest, ab_avoid_ev, ab_choose_ev, ab_choose_opt, ab_choose_br, ab_paint_wait`）与 TRIGGER（`ab_read`）；`build_load`/`build_tick`/`build_world`/`build_cleared_and_finish`/`build_relics`/`build_routes`/`build_events`/`build_shop`/`help` 接入；`validate_config` 校验 `stele` 配置与池契约；`build_all` 调 `build_stele`；`help` 加第 11 行读碑说明。
- `game.json`：新增顶层 `"stele"`（pool 路径、slots、ring 12 项、offset、title_y/line_ys/single_y、scale、颜色、题名模板、families、messages）。
- 生成物（相对 main 615 函数/69 谓词/687 文件）：**678 函数（+63）、75 谓词（+6）、757 文件（+70）**；`functions/stele/` 63 个文件（15 顶层 + paint 12 + read 12 + roll 24）、`predicates/stele/pick/{2,3,4}/*` 6 个、`advancements/stele_read.json` 1 个、`data/abyss/functions/...` 里 `pack` 之外无临时文件。
- 追踪埋点：`relic/obtain/*` → `ab_relic_cnt += 1`、`ab_last_relic = rid`；`shop/buy1_do` → `ab_bought = 1`、`buy2_do` → `= 2`；`route/arrive_fight/elite/rest` → `ab_visit_* = 1`；`event/opt/*` 非概率：回避项 → `ab_avoid_ev = eid`，否则 `ab_choose_*`；概率 `/s` → `br=1`、`/f` → `br=0`（`event/opt/*` 里设置，`/s`/`/f` 共用）。
- 终局：`finish/victory|defeat|abandon` 在 `stele/carve` 前设 `#st_mode`，`run/cleanup` **之后** `stele/notify`；`quiet`（静默）在 `tick` 里累计 `ab_orphan` 满 200 tick 或 `load` 时发现无主局/`phase=8` 时触发，`#st_mode=4`（`phase=8` 记 2），刻碑 + `run/reset_scores` + `ab_quiet=1`；玩家重进由 `player/tick` 的 `quiet_greet`（`ab_quiet=1` 且有 owner）清场回营、重绘、提示。
- 读法：`/trigger ab_read` → `read_request` → `read/K`（读 `#stK`）或 `read_newest`（按 `ab_last_stele` 分派）；`read/K` 非空时设 `#st_read` 后转 `read_show`（87 条 × 题名+正文行 tellraw）；空槽单行提示。右键：`read_adv` 12 条 `execute as @s[advancements={abyss:stele_read={stele_K=true}}]` 分派 + `advancement revoke`（只有被右键的 criterion 为 true，因此只读对应槽）。
- 重绘时序（关键）：见 §4。

### 3.2 端到端流程（实机验证路径）

开局 `/trigger ab_start` → `world/setup` 清/放碑身与命中箱 + `paint_all`（此时槽全 0 → 无碑文）→ 打完 → `finish/*` 设 mode → `carve`（选条、写 `#stK`、`head` 推进、`paint_all`）→ `run/cleanup` → `notify`；`/trigger ab_read` 或右键读碑；断线 200 tick → `quiet`（mode 4 白碑）→ 重进 `quiet_greet`；重启后 `load` → `ab_paint_wait=1` → `tick` 等 4 个角位 interaction 全在 → `paint_ready`。

## 4. 重绘时序（踩坑与定稿）

1. 存档里的 `text_display` 与 `interaction` 只在**区块实体加载后**才可见；`chunk load` 后首次 `tick` 时它们可能尚未出现。
2. 实测（探针服，重启）：`Done` 后约 +1.7s interaction 出现、+2.6s 存档里的 text_display 出现；`load` 里立刻 `paint_all` 的 kill 看不到实体、随后 summon 的文本会与旧实体叠加（一度出现 24 个本应 8 个）。
3. 定稿：`load` 不画，只置 `#run ab_paint_wait 1`；`tick` 第 4 行在 `paint_wait=1` 且 `@e[tag=ab_stele_int_1/4/8/12]` 四个角位 interaction 均存在时调 `paint_ready`：清标记、`schedule paint_late 2s`、`schedule paint_late2 4s`，`paint_late/late2` 再各 `paint_all` 一次（兜住比 interaction 更晚到的旧 text_display），保证重启后展示实体数精确等于 Σ(1+行数)，无重复。
4. 刻碑即时重绘不等：`carve` 末尾直接 `paint_all`（此时区块已加载、实体在）；`world/setup` 末尾也 `paint_all`；`quiet_greet` 在 `run/cleanup` 后 `paint_all`。
5. `interaction` 清场必须按精确 tag（`ab_stele_int_1..12`）：实体选择器 `tag=` 只做全等，无前缀匹配；早期用 `tag=ab_stele_int` 只清掉了…（无此 tag 实体）导致重启后残留 12 个命中箱。

## 5. 测试与验收

### 5.1 离线

| 项 | 命令 | 结果 |
|---|---|---|
| 构建 | `python tools/build.py` | `BUILD: 678 functions, 75 predicates, 757 files`；`stele` 相关 70 文件 |
| 池回归 | `python tests/test_stele_pool.py` | 9/9 节 PASS（另见 b2-stele-pool 报告） |
| 碑引擎回归 | `python tests/test_stele.py` | 282 PASS / 0 FAIL |
| 游戏内碑林离线 | `python tests/test_stele_ingame.py` | **456 PASS / 0 FAIL** |
| 全局不变量 | `python tests/test_build.py` | 全 PASS（含 HUD/字体/帮助行/函数数量等） |
| 资源包 | `python tests/test_resources.py` | 40 PASS |
| 切片 | `python tools/make_slice.py` + `python tests/test_slice.py` | 见 `2026-12-29-b2-slice2-packaging.md` |

`test_stele_ingame.py` 覆盖：池契约与 build 复验、12 槽环位置/面朝（朝中心）、碑身 3 段方块、命中箱坐标/尺寸/精确 tag、advancement 12 criteria 与 `read_adv`、`read_request` 分派与越界提示、`quiet_pick` 优先级与所有精确分支、`choose` 模式分派、`roll` 等概率谓词（`pick/2/1`、`pick/3/*`、`pick/4/*` 概率分母）、`carve` 回绕、`paint/{K}` 87 条 × 题名/正文/单双行/颜色、display 题名/正文 NBT 与 tag、`notify`/`quiet_greet` 的 tellraw 与 click 命令、`load` 初始化/静默检查/paint_wait、`tick` 四行与 paint_ready 条件、`world/setup` 12 次 setblock + 12 次清/召唤、终局/追踪埋点（relic/shop/route/event 的 `ab_*` 操作）、`help` 第 11 行、生成物无字面量比较（`=` 与 `matches` 边界）等。

### 5.2 实机 E2E（`tools/e2e_b2.py`，91 项）

环境：worktree 构建部署到探针服（Fabric 1.20.1 + Carpet，`.tools/probe-server`，端口 25567 / RCON 25577）；真实 mineflayer 客户端登录/聊天/断线重连；RCON 只做状态读取、清场初始化、`execute as <玩家> run function abyss:finish/*` 模拟终局与停服。报告：`tests/evidence/b2-e2e-playthrough.txt`（91 行判据 + 原始 jsonl + 服务端日志）。

- 开局/清场：指针与 12 槽归零、无残留碑文/命中箱；`world/setup` 放 12 碑身 + 12 命中箱（坐标/tag 精确）；首局全空。
- 刻碑四态：胜（`boss` pid=18，「第 1 碑 · 终章」）、败（`death_1` pid=6，「第 2 碑 · 未竟」）、放弃（`abandon_1` pid=11，「第 3 碑 · 自去」）、静默（断线 200 tick 约 10.2s → `white` pid=2，「第 4 碑 · 无字」）；每次 `head`/`last` 推进、其余槽不动、展示实体数 = Σ(1+行数)；notify 文案与读碑按钮。
- 读碑：1..12、13（最近）、空槽、（99 越界提示）；advancement 链路探针（`/advancement grant only abyss:stele_read` → 输出读碑；真实右键仍未验证）。
- 重进：`quiet_greet` 聊天/清场/回营/重绘。
- 重启：`#st1..4`、`head=4`、`last=4` 持久；`paint_ready` 后展示实体 8、命中箱 12、文本逐槽一致；读碑与空槽仍对。
- 回绕：再 8 次放弃填满 5..12（`abandon_1`）→ 展示实体 24；第 9 次 → `head=1`、槽 1 覆盖（old=18 → new=11）、槽 12 未动（忽略重绘必变的 UUID）、读 13 指向槽 1 新碑、`read 12` 正常。
- 健康：服务端日志无 FAIL/未知函数/异常/卡顿告警（WARN 6 行均为 Fabric 已知 mixin/generic 噪声，样例见报告）；两次干净停服且端口释放。
- 边界与未验证：① **真人客户端右键碑身**（`player_interacted_with_entity` → advancement → `read_adv`）未验，e2e 用 grant 探针替代；② 肉眼观感（题名/正文位置、字号、颜色、灯笼与碑身画面、亮度）未验；③ 多人/各人进度语义未定义（静默只在无 `ab_owner` 时累计）；④ 战斗过程与胜利判定不在 B2 范围（e2e 直接调 `finish/*`）。

## 6. 发现的问题与修复（实录）

| # | 现象 | 根因 | 修复 |
|---|---|---|---|
| 1 | `world/setup` 重启后残留 12 个命中箱 | 选择器 `tag=ab_stele_int` 是 tag 全等，不与 `ab_stele_int_1` 匹配 | 按 12 个精确 tag 各一行 kill（`world/setup`） |
| 2 | 重启后展示实体 24 而非 8 | 存档实体 + `load` 立即 `paint_all` + `schedule` 各召唤一份；`load` 的 kill 看不到尚未加载的实体 | 见 §4：`ab_paint_wait` + `paint_ready` + `paint_late/late2` |
| 3 | 清场检查偶发失败（interaction 残留 12） | 重启后 interaction 约 +1.7s 才出现，测试在 1s 内判「已清」 | 清场轮询到稳定（4s 起步 + 连续两轮 0） |
| 4 | 读碑题名/正文 NBT 缺右括号 | f-string 里 NBT 结尾花括号转义错误 | 修 `_display_nbt` 结尾 + 测试加括号/引号平衡与 `summon` 行尾断言 |
| 5 | `quiet_greet` 聊天检查偶发超时 | mineflayer 事件顺序：聊天消息比 `spawn` 早 2ms 到达，测试先 `wait_spawn` 推进游标后看不到早到消息 | 测试先 `wait_chat` 再 `wait_spawn`；并在 `bot_start` 重置游标 |
| 6 | 槽 12「未误改」比对失败 | 全量重绘后 `text_display` 的 UUID 必变 | 测试比较 NBT 时剔除 `UUID`（文本/位置/颜色/tag 不变） |
| 7 | 重复槽 1 文本比对失败 | 测试 `data get` 用 `limit=1` 只取到题名实体 | 按 `ab_stele_title/l1/l2/sK` 角色 tag 分别取，再拼成槽文本 |
| 8 | 静默刻碑后 `quiet_greet` 不触发/不结束 | `tick` 无条件调 `quiet_tick`：有 owner 时需把 `ab_orphan` 归零；`quiet_greet` 需 `ab_quiet=1` 且有 owner | `quiet_tick` 先判 owner 归零；`player/tick` 加 `quiet_greet` 条件 |
| 9 | `test_build`/`test_resources` 在 Windows 报字节不一致 | 工作树被 `core.autocrlf` 规范化为 LF，而 `pack/` 旧文件曾是 CRLF；`test_build` 做文本精确比对、`test_resources` 做 sha 比对 | 统一 `tools/build.py` 写出 LF 后重建 `pack/`（`pack/` 属生成物，随构建更新）；`test_resources` 期望 hash 同步按 LF 计算 |
| 10 | git 状态 295 个「假修改」 | `autocrlf=true` 下 index 记录 CRLF 尺寸（如 7818）而工作树文件 LF（7744），`git diff` 为空但 `status` 判脏 | 普通 `git add -A` 刷新 index stat（内容 blob 不变）；不要用 `-c core.autocrlf=false add` 制造混合 EOL |
| 11 | `test_build` 失败：`hud/*` 函数解析 | **既有 HUD bug（main 同样存在）**：假玩家名含空格/§ 的 `scoreboard players set "§c生命 §f0" ab_hud 8` 被命令解析器拒（`Expected whitespace to end one argument...`）；B2 之前的 m1-e2e 实机日志里就已存在 6 个 `Failed to load function abyss:hud/*` | `m1-e2e-b` 排查确认后，HUD 改名去空格/§（`hud/hp` 等 10 个函数 + 12 处引用 + `test_build` 检查），main 与 B2 分支各修一次；实机验证 HUD 不再报错 |

## 7. 已知限制

- **静默语义**：只统计「无任何 `ab_owner` 玩家在线」的 elapsed；多人服务器上若别人在局中，静默不会触发（单人/单机语义）。`phase=8`（死亡待重生）无主时按 `death_{幕}` 记，其余进行中按 `quiet_pick`。`/reload` 后 `load` 也会触发静默检查（设计如此，避免「明明走了却没碑」）。
- **概率奇遇双分支未分文**：`event_<key>` 每事件只有 2 条（option1、option2），`dice_gamble` option2 取 fail 分支；同一选项的 success/fail 共用一条文本；`event_/opt` 里已埋 `ab_choose_br` 供后续扩池。
- **静默选碑只取「精确吻合」**：奇遇 option 1/2 的 `effects`/`success`/`fail` 与池条目 branch 对齐；若未来调整事件 options/effects，需同步 `stele_pool.py` 的 `EVENT_ENTRY_PLAN`（`test_stele_ingame` 会校验事件数/选项与池条目对齐）。
- **碑额模板**：`第 {slot} 碑 · {family}`；白碑题名「无字」。`read_newest` 依赖 `#run ab_last_stele`，若该值为 0 提示「碑林里还没有碑。」。
- **未验证**：真人右键（见 §5.2）；观感/可读性（字号 0.85、重叠、远近视距 `view_range 1.0`）；多人；高延迟；战斗中的真实 `finish` 触发路径（e2e 用 RCON 调 finish 函数；`finish` 自身由 V3 规则驱动，未改判胜逻辑）。
- B1 报告遗留的 18 条双读法人工抽样复核仍未做（B2 不改变该口径）。
- 性能：12 槽 24–28 个 `text_display`、12 个 `interaction`，营地常驻；实测探针服 TPS 无异常（B2 e2e 全程无卡顿告警；未做专门基准）。

## 8. 文件清单

- 新增：`projects/bounty-abyss/tools/stele_ingame.py`、`tools/e2e_b2.py`、`tools/bot-e2e/b2_stele_bot.mjs`、`tests/test_stele_ingame.py`、`tests/evidence/b2-e2e-playthrough.txt`、`tests/evidence/b2-e2e-*.jsonl`、`tests/evidence/b2-e2e-server.log`、`tools/stele_pool.py`、`tools/stele_pool.json`、`tests/test_stele_pool.py`、`docs/research/2026-12-29-b2-stele-pool.md`、本文件、`docs/research/2026-12-29-b2-slice2-packaging.md`、`docs/versions/v4-slice.2.md`。
- 修改：`tools/build.py`、`game.json`、`pack/**`（重建）、`README.md`、`docs/versions/README.md`、`docs/plans/2026-12-28-v4-taskboard.md`、`daily/2026-12-29.md`、`tools/make_slice.py`、`tests/test_slice.py`、`tools/e2e_v4.py`、`tools/bot-e2e/m1_playthrough.mjs`、`tests/test_e2e_v4.py`、`tests/test_build.py`、`pack/data/abyss/functions/hud/*`（HUD 既有 bug 修复，与 main 同步）。
- 复核要点：① 重绘时序是否还有「reload 后立刻看碑」的窗口（`paint_wait` 期间读到空碑文）；② `quiet_pick` 第 3 级事件精确匹配在「同 option 双分支」下只有一条文本；③ 多人语义；④ 真人右键链路。
