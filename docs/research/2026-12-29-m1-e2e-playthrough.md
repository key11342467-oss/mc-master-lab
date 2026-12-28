# M1-5：V4 切片第一幕 E2E 通关（Mineflayer 机器人 + 离线单测）

状态：**部分验证 —— 自动通关不稳定**。离线单测 PASS；实机 6 轮 20 次 attempt 仅 1 次通关（2026-12-29 03:16），其余多轮在战斗房/Boss 战败；`--attempts 5` 的稳定通关**未验证**。
日期：2026-12-29 · 负责人：m1-e2e-b（重做） · 约束：未改 game.json / gen_world.py / 任务板；未 commit/push（由主代理提交）；HUD 侧边栏修复经主代理同意改了 `build.py` 的 holder() 并重建 pack。

## 1. 目标与判据

- 判据（M1-5）：Mineflayer bot 在 V4 切片第一幕内自动完成：起始选秘卷 → 两场战斗 → 岔路 → **事件房**、**商店房**（买 ≥1 件或明确记录金币不足）→ Boss → 看到 Act2 奖励标题「首领已陨落」；全程不靠 RCON 传送/触发（bot 只走铁栅门 + 自己发 `/trigger`），并留证据；另有离线单测。
- 覆盖判定（`e2e_v4.py::evaluate_coverage`，纯函数，6 项缺一 FAIL）：`goal_reached` ≥1；证据文本/标题含「首领已陨落」；到达 boss 房（或 goal）；到达 event 房；到达 shop 房；`shop_buy bought=true` 或记录「金币不足」。
- 多 attempt：3 个岔路 offer 随机不重复，单次第一幕可能没有事件/商店 → 默认 `--attempts 5`（1=event、2=shop、3 起按已覆盖情况自适应：缺 event→event、缺 shop→shop、都有→any），覆盖满足即提前停。
- 防作弊：驱动 RCON 白名单只读 `scoreboard players get`/`list`/`data get`/`datapack list`/`time query`，写仅 `stop`、`reload`、`function abyss:admin/reset`、地面物品 kill、`tellraw` 提示；`tp/teleport/trigger/scoreboard set|add/...` 一律拒绝。bot 只发玩家可用命令；`ab_start` 由 bot 的 `--auto-start` 自己发。

## 2. 交付物与文件

| 文件 | 说明 |
|---|---|
| `D:\Workspace\Mcproj\tools\bot-e2e\m1_playthrough.mjs` | 机器人（约 2300 行；复制/改编 m0）；`tools/bot-e2e` 下运行，复用同目录 mineflayer 4.39.1 |
| `D:\Workspace\Mcproj\projects\bounty-abyss\tools\e2e_v4.py` | 驱动（约 1500 行）：环境门禁、部署、起停探针服、RCON 旁证、覆盖判定、证据 |
| `D:\Workspace\Mcproj\projects\bounty-abyss\tests\test_e2e_v4.py` | 离线单测（约 790 行，无 Java/无网络；175 项） |
| `D:\Workspace\Mcproj\docs\research\2026-12-29-m1-e2e-playthrough.md` | 本报告 |
| `projects/bounty-abyss/tests/evidence/v4-e2e-playthrough.txt` ＋ `v4-e2e-attempt{1..5}*.jsonl`/`-rcon.jsonl`/`-bot.log`、`v4-e2e-server.log` | 实机证据（当前为 04:02 轮，**FAIL** 轮） |
| `projects/bounty-abyss/tools/build.py` + `pack/.../hud/*.mcfunction` | HUD holder 修复（见 §3.4；非本轮原定范围，经主代理同意） |

注：任务书原写 `projects/bounty-abyss/tools/bot-e2e/`，经主代理更正，bot 实际放仓库根 `tools/bot-e2e/`（node_modules 所在），未建 shim。

## 3. 设计

### 3.1 bot 状态机（`m1_playthrough.mjs`）

- 连接/启动：离线 1.20.1；spawn+900ms 后 `--auto-start` 自己发 `/trigger ab_start set 1`（重试 2 次，12s 未进入则 `start_failed`/exit 1）。退出码：goal=0、连接/启动失败=1、坏参数=2、失败=3、超时=4；`--timeout` 毫秒（<1000 按秒兼容 m0）。
- 房间/门表：`ROOM_DEFS`（10 房原点＝`game.json world.rooms`）＋ `GATE_OFFSETS`（n=`[13.5,1.5]`、s=`[13.5,25.5]`、w=`[1.5,13.5]`、e=`[25.5,13.5]`）→ 20 门；`--dump-rooms` 导出 JSON 供单测对照。房半径 13.5、站立 y=252。
- 走门：title「前路已开」/subtitle「铁栅门已开启」/actionbar 含「铁栅门」/聊天「走向任意一道铁栅门」→ `wantWalk`；按坐标找最近房→最近门，`bot.lookAt`+forward/sprint，门距 ≤1.8 记 `walk_gate`、≤1.4 停；坐标跳房记 `teleport`。卡住：1.2s 位移 <0.45 → 跳+侧移，累计回中心/换门。战斗目标 14 格内暂缓走门；Boss 房不走门。
- 岔路与合法重开：解析 `[ N ] 【…】名称` offer；按 `--route-prefer event→shop→any`（另有 fight/elite/rest 可选）选；偏好节点不在 3 个 offer 中时，bot 用**游戏内合法机制** `/trigger ab_abandon set 1` 弃局（识别「已离开深渊」，不算 defeat）→ 重新 `ab_start`，最多 `--fork-restarts 4` 次；记 `fork_abandon`/`run_restart`。`any` 直接选 1；无 `[ 选择 ]` 时 1.8s 兜底。
- 秘卷选择（smart draft）：解析 `[ N ] 名称 · 稀有度`；`CARD_PRIORITY` 狂怒 > 铁皮 > 不死鸟之羽 > 坚壁 > 圣泉 > 饮血者 > 血契 > 战鼓 > …；`--draft-policy smart|fixed`（fixed 用 `--pick`）。
- 事件：`--event-pick` 默认 1；`--event-smart 1`（默认）按事件名做稳健选择：血泉→1、篝火休息→(HP<20?1:2)、神秘祭坛→(HP≥17?1:2)、老兵遗物→(HP≥16?1:2)、受伤的冒险者→(HP≥16?2:1)、失落宝箱→1、迷雾宝箱→(HP≥16?1:2)、石碑低语→2、悬赏告示→(HP≥16?1:2)、深渊回响→1、荆棘之门→(HP≥18?1:2)、赌徒骰子→(金币≥10?1:2)。
- 商店：`--shop-buy` 最多买 N 件（默认 1）：优先疗伤药膏（HP≤15 且 ≥10 金）→ 遗物盲盒（≥18 金）→ 秘卷残页（≥12 金）；每件前等 1.5s，按 HUD 金币预判不足则跳过并记 `insufficient_gold`；聊天「金币不足」/「已经售出」/已买行均识别；最后等 1.2s 发 `ab_leave`，记 `shop_leave`+`shop_left_confirm`。
- 战斗（kite melee）：50ms tick；目标=最近敌对（Boss 房 ravager 加权优先，但击杀计入前先判 `!state.dead`，修掉“死亡瞬间误记 kill”与传送到下一房误记）；`bot.attack` 间隔 380ms、钳制 2.9 格；打完立刻后撤（普通 380ms / 近身≤2 或低血 500ms / Boss 800ms、Boss 低血 600ms，并朝房中心偏置）；鱼竿技能 4 格 AoE（含精英/Boss，冷却 4.7s 重试）；金苹果策略：入口/战斗房一保底（HP≤10），战斗房二允许 2 个（`apples≥2 && HP≤16` / `apples≤1 && HP≤13`，安全条件 `meleeNear≤2 || HP≤8`），Boss 开场（HP≤18、apples≥2）与 HP≤15 时吃；**不**在战斗房门口站桩吃（实测站桩 1.6s 被 4 怪集火秒杀）。
- 目标/失败：文本含「首领已陨落」/「第二幕 · 余烬回廊」→ `goal_reached`（evidence、title/subtitle、visited、gold、kills、hud_lines、sounds_custom）；「深渊吞没了你」/「悬赏结算」→ `defeat`（弃局中不算）；死亡 4.5s 兜底。失败 linger 后 exit 3；超时 exit 4。
- JSONL/汇总：ready/login/spawn/message/title/actionbar/hud/sound/shop_*/event_pick/route_pick/fork_abandon/run_restart/draft_offer/pick/fight_start/kill/clear/heal_*/skill_cast/walk_*/teleport/goal_reached/defeat/timeout/shutdown/summary 等。
- M1-4 协议层顺带证据：① 侧边栏 HUD：监听原始 `scoreboard_objective/scoreboard_display_objective/scoreboard_score` + 插件 scoreboard，解析 阶段/生命/金币/印记/遗物/连杀 6 行（含 `reset *` 的 `scoreName:""` 删除包处理）；② 原始 `sound_effect`/`entity_sound_effect`/`named_sound_effect`，统计 `bounty_abyss:*`；③ title/subtitle；④ 前 60s actionbar 去重采样。协议层收到 ≠ 真机听到/看到，**听感与资源包加载未验证**。

### 3.2 驱动（`e2e_v4.py`）

- 环境门禁：25567/25577 空闲；列 java.exe 与 javaw.exe（大内存疑客户端）→ 报错退出，不杀进程；`--allow-other-java` 降级 warn；`--dry-check` 打印计划（`E2E_V4_SKIP_ENV=1` 跳过端口/进程检查返回 0）。
- 部署/起服：`pack/` → 活动世界 `datapacks/bounty_abyss`＋`world-probe/datapacks/bounty_abyss`；`assets/resourcepack/BountyAbyssResources.zip` → 两世界 `resources.zip`；`java -Xmx1G -XX:MaxMetaspaceSize=256M -XX:+UseG1GC -jar fabric-server-launch.jar nogui`（cwd `.tools/probe-server`）；等 RCON、`Done (`、banner，再 `reload` 等新 banner。
- 每 attempt：`function abyss:admin/reset` + 清地面物品 + 校验 `phase==0`；唯一用户名（`AbyssM1Bot`、`…A2`…`…A5`）；每 0.8s RCON 读 `ab_phase/ab_act/ab_stage/ab_next/ab_node/ab_event/ab_dmode/ab_gold/ab_marks/ab_relic*/ab_bought*` 落旁证；goal/defeat 出现即 `admin/reset` 清场。
- assist（默认开，`--no-assist` 关）：仅 phase 6 走门停滞 >9s 或 phase 5 商店停滞 >12s 时发 `tellraw`「[驱动] …」提示；绝不 tp/trigger。
- 证据：`v4-e2e-playthrough.txt` 含命令、环境、部署、attempt 时间线（title/actionbar/HUD/音效/战斗/走门/商店/路线/RCON 状态变化）、覆盖 6 项、服务端 `Can't keep up`/TPS、`Failed to load function` 检查、防作弊声明、清理与端口释放、`RESULT: PASS/FAIL`；JSONL 复制到 `tests/evidence/v4-e2e-*`；`try/finally` 停服并校验端口释放。

### 3.3 稳定性调优记录

- 03:16 首轮 PASS（`--attempts 3`）：a1 event 54.6s 战败；a2 shop **71.3s goal**（标题「首领已陨落」，6 项覆盖全 PASS）；a3 未跑。**该轮证据随后被 03:22 轮覆盖、无副本**（只在本对话摘要中留有数字）。
- 03:22–03:55 连续 4 轮 0 通关：战斗房二 4 怪集火（15 HP/2s）+ 金苹果只有 2 个 + 秘卷随机（缺铁皮/不死鸟/力量 II 时 Boss 战败）；曾引入“门口预吃苹果”，实测反而站桩 1.6s 被秒（a2 HP 17.4→2.4），已回退为战斗房内 2 苹果策略（04:08 落盘的 `m1_playthrough.mjs`，**尚未实机复跑**）。
- 岔路重开：event/shop 在 3 offer 中出现概率约 60%，缺时弃局重开（每次 ~20–35s）；04:02 轮 a1 第 2 次进入岔路才拿到 event；a5 缺 shop 重开后战败。
- 自适应 attempt：04:02 轮生效（a3 any→shop、a4 event→shop），默认 `--attempts 5`；本轮 5 局全灭。

### 3.4 HUD 侧边栏根因（顺带修复 M1-4 缺陷）

- 现象：服务端日志 `Failed to load function abyss:hud/{hp,gold,kills,relics,marks,stage}`，侧边栏无行。
- 根因（RCON 实测）：1.20.1 `scoreboard players set` 的假玩家名**不能含空格**（`"§c生命 §f0"` 解析失败：`Expected whitespace to end one argument`）；**引号也会被当作名字一部分**（`"§c生命§f0"` 存成带引号名字，侧边栏显示 `"生命20"`）。旧 `build.py` 用 `holder()=json.dumps(...)` 生成带空格带引号的 `"§c生命 §f0"` → 6 个 HUD 函数全部加载失败。
- 修复：`holder()` 改为直接返回无空格裸名（加 `ValueError` 守卫），重建 pack（仅 6 个 hud 文件变化）。修复后 04:02 轮 `failed_load=0`，bot 抓到 6 行：`['第1幕·3阶段', '生命2', '金币15', '印记18', '遗物0/8', '连杀7']`（标题「悬赏深渊」）。侧边栏真实渲染/资源包加载仍未真机目视验证。

## 4. 离线验证结果（真实输出摘要）

```
$ node --check tools/bot-e2e/m1_playthrough.mjs                -> rc 0（无输出）
$ node tools/bot-e2e/m1_playthrough.mjs --dump-rooms           -> rc 0；10 rooms / 20 gates（room_y=252, room_half=13.5）
$ node ... --route-prefer bogus / --pick 9 / 22 字符用户名      -> rc 2
$ python -m py_compile projects/bounty-abyss/tools/e2e_v4.py   -> rc 0
$ E2E_V4_SKIP_ENV=1 python projects\bounty-abyss\tools\e2e_v4.py --dry-check -> rc 0（DRY-CHECK: OK (environment checks skipped)）
$ python projects\bounty-abyss\tests\test_e2e_v4.py            -> PASS: 175  FAIL: 0  RESULT: PASS（rc 0）
```

单测覆盖：`node --check`/`--help`/坏参数/关键逻辑标记（走门/岔路弃局重开/秘卷优先级/事件/商店/战斗/目标文本）；`--dump-rooms` 与 `game.json`、`gen_world.py`（AST 解析 `ROOM_ORDER`/`GATES`/`ROOM_PILLARS`/`ROOM_SIZE`）、pack `world/setup.mcfunction` 的 20 个 `ab_gate` marker、`room/enter/0..9` tp 坐标四方一致；门通道不被柱子阻挡；HUD 6 个函数无引号无空格（holder 修复回归）；`e2e_v4.py` 语法/CLI/默认 attempts=5/自适应计划/命令；覆盖函数正反样例（缺 goal、缺 Act2 标题、缺事件、缺商店、到店未买、金币不足、仅 goal、多 attempt 并集、空列表、`failed_functions`）；RCON 白名单（允许/拒绝样例）；服务端日志 TPS/`Can't keep up`/`Failed to load`；环境检查（端口占用、java.exe、大/小 javaw、`--allow-other-java`、缺 Java/bot）；`--dry-check` 进程内与子进程；证据目录/报告（60–130 行、关键节/词）。

## 5. 实机结果（客观记录）

| 轮次 | 时间 | 命令 | 结果 | 摘要 |
|---|---|---|---|---|
| R3 | 03:16 | `--attempts 3` | **PASS**（1/3 通关） | a1 event 54.6s 战败；a2 shop 71.3s **goal**（6 项覆盖全 PASS）；a3 跳过；**证据无副本** |
| R4 | 03:22 | `--attempts 3` | FAIL（0/3） | a1 23.6s；a2 135.2s（弃局 2 次→商店→Boss 战败）；a3 38.5s；缺 goal/event |
| R5 | 03:33 | `--attempts 3` | FAIL（0/3） | 全灭战斗房；缺 goal/event/shop |
| R6 | 03:48 | `--attempts 3` | FAIL（0/3） | a2 54.1s、a3 51.3s 到 Boss 战败（Boss 剩 ~12 HP、0 苹果）；缺 goal/event |
| R7 | 03:55 | `--attempts 3` | FAIL（0/3） | 金苹果保底 + 门口预吃导致战斗房连死；Boss 战败；缺 goal/event/shop |
| R8 | 04:02 | `--attempts 5` | **FAIL**（0/5） | a1 event 85.8s 到 Boss（Boss 战败，战斗房二剩 0.4 HP）；a2–a4 25–33s 战斗房战败；a5 63s 弃局重开后战败 |

- 04:02 轮证据（当前 `tests/evidence/v4-e2e-*`，83.5KB 报告＋5 组 JSONL）：覆盖 `goal_reached` FAIL、Act2 标题 FAIL、event 房 PASS、boss 房 PASS、shop 房 FAIL、购买/金币不足 PASS → `COVERAGE: FAIL` / `RESULT: FAIL`；服务端 `Can't keep up` 0 次、TPS 估计 20.0、WARN 10/ERROR 0、`Failed to load function` 0；HUD 6 行、`bounty_abyss:*` 自定义音效（bgm_act1、sfx_card_pick、sfx_hit、sfx_coin、sfx_relic 等）协议层均收到。
- 结论：**自动通关不稳定，部分验证** —— 判据“自动走完第一幕（含事件/商店/Boss→Act2）”在 03:16 单轮达成过一次，但随后 5 轮 0 通关，`--attempts 5` 稳定通关未达成；在拿到稳定结果前不应宣称 M1-5 通过。

## 6. 未验证项

- 稳定通关（单轮 `--attempts 5` 内 goal＋6 项覆盖全部满足）：**未验证**（04:02 轮 FAIL）。
- 03:16 PASS 证据副本：**缺失**（被后续轮覆盖；仅对话摘要保留数字，未伪造重建）。
- 04:08 回退“门口预吃”、恢复战斗房 2 苹果策略的 `m1_playthrough.mjs`：**尚未实机复跑**（离线 `node --check` 与单测 PASS）。
- 真机听感/资源包渲染（音效可听、HUD 外观、字体图标）、`Can't keep up` 长时间表现：未验证（仅协议层与 04:02 轮服务端日志）。
- Boss 战平衡（力量 II 无苹果时 Boss 剩 ~12 HP、40 HP 狂暴召 2 只 24 HP 干尸）与随机秘卷运气对通关率的影响：待下一轮调优。

## 7. 风险与回退

- **Boss 战败**（当前主因）：`狂怒` 只有 1 级（力量 I）时 80 HP 打不动；优先凑 力量 II/铁皮/不死鸟，Boss 开场与 HP≤15 留 1 苹果，狂暴后集火 Boss 不杀干尸；若仍差 1–2 刀可提高 `--attempts`（5→8）或下一轮加弓箭远程开怪。
- **战斗房二连死**：4 怪同帧压上；保持“战斗房内吃 2 苹果、不站桩预吃、蜘蛛优先、打完即退”的策略；若仍连死，下一轮改“进门先跑位拉散 + 技能起手”。
- **覆盖缺 event/shop**：依赖岔路随机（约 60%）与弃局重开（≤4 次）；缺时自适应切 event/shop；仍缺可 `--attempts 8`。弃局重开属游戏内机制（`/trigger ab_abandon`），不违反“无 RCON 传送/触发”。
- **bot 卡门**：查 JSONL `walk_gate/walk_stuck/teleport` 与 RCON `ab_phase/ab_next`、bot 坐标（`data get entity <bot> Pos`，只读）；门 marker 不可见属正常；不要用 tp 绕过（违反判据）。
- **服务占用/残留**：门禁遇其它 java/大 javaw 报错退出不杀进程；每 attempt `admin/reset`+校验 phase=0，失败重启用唯一用户名；停服后端口未释放会记 driver error 并使证据 FAIL。
- **证据保留**：R3 的 PASS 证据因后续覆盖丢失；建议 PASS 时自动另存 `v4-e2e-playthrough-pass.txt`（本轮未加，列入下一轮）。**回退**：若自动通关仍不稳定，M1-5 只能按“部分验证”记录；可人工 RCON 只读旁证 + 手工走门演示（不计自动通关判据），离线单测与覆盖判定脚本独立可用。

## 8. 本轮改动清单（主树）

`tools/bot-e2e/m1_playthrough.mjs`；`projects/bounty-abyss/tools/build.py`＋`pack/.../hud/{gold,hp,kills,marks,relics,stage}.mcfunction`；`projects/bounty-abyss/tools/e2e_v4.py`；`projects/bounty-abyss/tests/test_e2e_v4.py`；`docs/research/2026-12-29-m1-e2e-playthrough.md`；新增 `projects/bounty-abyss/tests/evidence/v4-e2e-*`（04:02 轮 FAIL 证据）。
