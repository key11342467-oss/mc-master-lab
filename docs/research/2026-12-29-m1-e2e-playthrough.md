# M1-5：V4 切片第一幕 E2E 通关（Mineflayer 机器人 + 离线单测）

状态：**离线编码与离线单测已完成；实机（Java 探针服 + bot 走完第一幕）未验证**，待主代理在 25567 探针服上执行。
日期：2026-12-29 · 负责人：m1-e2e-b（重做） · 约束：本轮未启动 Java、未 commit/push、未改 build/pack/game.json/gen_world/任务板。

## 1. 目标与判据

- 判据（M1-5）：Mineflayer bot 在 V4 切片第一幕内自动完成：起始选秘卷 → 两场战斗 → 岔路 → **事件房**、**商店房**（买 ≥1 件或明确记录金币不足）→ Boss → 看到 Act2 奖励标题「首领已陨落」；全程不靠 RCON 传送/触发（bot 只走铁栅门 + 自己发 `/trigger`），并留证据；另有离线单测。
- 覆盖判定（`e2e_v4.py::evaluate_coverage`，纯函数）：`goal_reached` ≥1 且证据含「首领已陨落」（隐含击杀 Boss）＋ `event` 房到达＋`shop` 房到达＋（`shop_buy bought=true` 或「金币不足」记录）＋ boss 房到达/goal；缺一 FAIL。
- 多 attempt 覆盖：3 个 offer 随机不重复，单次第一幕可能只含事件或只含商店 → 默认 `--attempts 3`，路线偏好依次 `event / shop / any`；满足覆盖即提前停。

## 2. 交付物

| 文件 | 说明 |
|---|---|
| `D:\Workspace\Mcproj\tools\bot-e2e\m1_playthrough.mjs` | 机器人（复制/改编 m0；约 1000 行）；`tools/bot-e2e` 下运行，复用同目录 mineflayer 4.39.1 |
| `D:\Workspace\Mcproj\projects\bounty-abyss\tools\e2e_v4.py` | 驱动（约 640 行）：环境门禁、部署、起停探针服、RCON 旁证、覆盖判定、证据 |
| `D:\Workspace\Mcproj\projects\bounty-abyss\tests\test_e2e_v4.py` | 离线单测（约 450 行，无 Java/无网络） |
| `D:\Workspace\Mcproj\docs\research\2026-12-29-m1-e2e-playthrough.md` | 本报告 |
| `projects/bounty-abyss/tests/evidence/v4-e2e-playthrough.txt` 等 | 仅实机运行产生（当前**不存在**，属未验证项） |

注：任务书原写 `projects/bounty-abyss/tools/bot-e2e/`，经主代理更正与仓库现状核对，bot 实际放仓库根 `tools/bot-e2e/`（node_modules 所在），未再建 shim。

## 3. 设计

### 3.1 bot 状态机（`m1_playthrough.mjs`）

- 连接：离线 1.20.1，用户名参数化；`--auto-start` 在 spawn+900ms 后自己发 `/trigger ab_start set 1`（失败重试 2 次，12s 未进入则 `start_failed`/exit 1）。退出码：goal=0、连接/启动失败=1、坏参数=2、失败「深渊吞没了你」=3、超时=4。
- 房间/门表：`ROOM_DEFS`（10 房原点，与 `game.json world.rooms` 一致）＋ `GATE_OFFSETS`（n=`[13.5,1.5]`、s=`[13.5,25.5]`、w=`[1.5,13.5]`、e=`[25.5,13.5]`）→ 20 门；`--dump-rooms` 导出 JSON（离线，供单测对照）。房半径 13.5、站立 y=252。
- 走门：监听 title「前路已开」/ subtitle「铁栅门已开启」「穿过大厅去找那扇门」/ actionbar 含「铁栅门」/ 聊天「走向任意一道铁栅门」→ `wantWalk`。按当前坐标找最近房（|dx|,|dz|≤13.5）→ 选最近门 → `bot.lookAt` + forward/sprint；门距 ≤1.8 记 `walk_gate`，≤1.4 停；坐标跳到另一房（>6 格或最近房变化）记 `teleport` 并结束 walk。服务端 `gate_tick` 在 phase 6 对任意 `ab_gate` 1.8 格内触发 `room/travel`，所以**不需要知道 ab_next / 目标门**，走最近门即可。
- 卡住恢复：1.2s 位移 <0.45 格 → `walk_stuck`，跳 + 侧移 200ms；累计 2 次且离门 >4 → 先回房中心（`walk_door via_center`）；累计 5 次且多门 → 换下一扇门（`switch_gate`）；到门 1.5s 未传送 → 判定 `gate_reached_no_teleport` 继续重试。战斗接近/攻击逻辑与走门用旗标隔离（walk 模式只由 `wantWalk` 打开），战斗目标 14 格内会暂缓走门（`walk_deferred`），Boss 房不触发走门。
- 岔路：解析 offer 行 `[ N ] 【事件】命运岔口 …`（tag 5 类 + 名称兜底），`--route-prefer event|shop|any` → 事件优先、商店次之、否则 1；`[ 选择 ]` 出现 320ms 后发 `/trigger ab_pickN set 1`，记 `route_pick`；1.8s 无提示则 `fork_timeout` 选 1。
- 事件：title「奇遇」/「◆ 奇遇 ◆」→ 等 `[ 选择 ]` → 按 `--event-pick`（默认 1）发 `ab_pickN`，记 `event_pick`；3s 无提示兜底选 1。
- 商店：title「流浪商人」/聊天「流浪商人」「遗物盲盒」「离开商店」→ `startShop`：等 1.5s → 按 `--shop-buy`（默认 1，只买 1 件）依次尝试 `ab_shop1`（18 金）/`ab_shop2`（12 金）/`ab_shop3`（10 金）；金币取自侧边栏 HUD，已知不足则不触发并记 `shop_buy bought=false reason=insufficient_gold`，聊天「金币不足，…需要 N 金」亦记事件不重试；每件等 1.5s 用金币/遗物/生命差推断 `bought`；最后等 1.2s 发 `/trigger ab_leave set 1`，记 `shop_leave` + 聊天确认 `shop_left_confirm`。
- 战斗：每 50ms tick，最近敌对目标；走近 + `bot.attack`（600ms 间隔、2.9 格）；鱼竿技能（动态找钓鱼竿槽位，2 次 `activateItem`）；HP≤10 吃金苹果；`fight_start`/`kill`/`clear`。死亡 4.5s 未收到失败标题 → `defeat`（death_fallback）。
- 目标/失败：文本含「首领已陨落」或「第二幕 · 余烬回廊」→ `goal_reached`（含 evidence、title/subtitle、visited、gold、kills、hud_lines、sounds_custom），linger 6s 后 exit 0；「深渊吞没了你」/「悬赏结算」→ `defeat`，linger 后 exit 3；硬超时 `--timeout`（ms；<1000 按秒兼容 m0）→ exit 4。
- 事件流：JSONL 每行 `{t, attempt, type, ...}`；含 ready/login/spawn/message/title/actionbar/walk_start/walk_door/walk_gate/walk_stuck/walk_teleport…/teleport/shop_*/event_pick/route_pick/fight_start/clear/goal_reached/defeat/timeout/shutdown/summary 等；`summary` 汇总击杀、到访房间、路线/事件/商店记录、金币、HUD、音效、actionbar 采样。
- M1-4 协议层顺带证据：① 侧边栏 HUD（scoreboard 事件 + 500ms 轮询；记录实际标题与实际行；当前 pack 的 `ab_hud` 显示名是「悬赏深渊」，**不是**「悬赏深渊 · HUD」；行含 阶段/生命/金币/印记/遗物/连杀）；② 原始 `sound_effect`/`entity_sound_effect` 包，统计 `bounty_abyss:*` 自定义音效（bgm_act1、sfx_*）；③ title/subtitle；④ 前 60s actionbar 去重采样。协议层收到 ≠ 真机听到/看到，**听感与资源包加载未验证**。

### 3.2 驱动（`e2e_v4.py`）

- 环境门禁：25567/25577 必须空闲；`tasklist` 列 java.exe（其它 java 进程 → 报错）与 javaw.exe（≥900MB 疑客户端 → 报错；`--allow-other-java` 降级 warn）；**不杀任何进程**；路径/pack/世界/jar 检查。`--dry-check` 只检查并打印计划（`E2E_V4_SKIP_ENV=1` 跳过端口/进程检查、返回 0，供离线单测）。
- 部署：`pack/` → 活动世界 `datapacks/bounty_abyss`（`server.properties` 的 `level-name`，当前 `bounty-demo-v3-world-20261228`）＋ `world-probe/datapacks/bounty_abyss`；`assets/resourcepack/BountyAbyssResources.zip` → 两世界的 `resources.zip`；`--no-deploy` 可跳过。
- 起服：`java -Xmx1G -XX:MaxMetaspaceSize=256M -XX:+UseG1GC -jar fabric-server-launch.jar nogui`（cwd `.tools/probe-server`）；等 RCON 25577、`Done (`、启动 banner；再 RCON `reload` 并等**新的**加载 banner（证明加载的是刚部署的包；未重打时回退为「启动 banner + `datapack list enabled` 含 bounty_abyss」）。banner 正则 `Bounty Abyss[^\r\n]*loaded`（pack 文案仍是 V3）。
- 每 attempt：`function abyss:admin/reset`（官方 abandon + 清怪/清锚点 + reset_scores + bossbar）+ 清地面掉落物 + 校验 `#run ab_phase==0`；失败回退**重启服务端**；唯一用户名（`AbyssM1Bot`、`…A2`、`…A3`），避免离线 `ab_owner` 残留卡住 `/trigger ab_start`。bot 跑在 `tools/bot-e2e` cwd；驱动每 0.8s 读 RCON `ab_phase/ab_act/ab_stage/ab_next/ab_node/ab_event/ab_dmode/ab_gold/ab_marks/ab_relic1..8/ab_bought1..3` 落旁证 JSONL；goal/defeat/timeout 出现时（bot linger 还在线）即 `admin/reset` 清场，不等 bot 退出。全部 attempt 后汇总覆盖，满足即提前停。
- 可选 assist（默认开，`--no-assist` 关）：仅当 RCON 显示 phase 6 且 ≥9s 无走门事件，或 phase 5 且 ≥12s 无商店事件时，发 `tellraw <bot> "[驱动] 前路已开…"/"请离开商店。"` 聊天提示（bot 识别 `[驱动]` 前缀后重试/离开）；**绝不 `tp`/`trigger`**。
- 防作弊：所有 RCON 命令经 `rcon_command_allowed()` 白名单：读 `scoreboard players get`/`list`/`data get`/`datapack list`/`time query`；写仅 `stop`、`reload`、`function abyss:admin/reset`、地面物品 kill、`tellraw` 提示；`tp/teleport/trigger/scoreboard ... set|add|operation/give/effect/setblock/summon/fill/gamemode/bossbar/title/playsound/...` 与其它 `function` 一律拒绝并抛错。bot 自身不读分数、不发 RCON，只发玩家可用命令。
- 证据：`tests/evidence/v4-e2e-playthrough.txt`（命令、环境、部署、attempt 计划、覆盖 PASS/FAIL、每 attempt 事件时间线/title/actionbar/HUD/音效/RCON 状态变化、服务端 `Can't keep up`/TPS 估计/启动耗时、清理与端口释放、防作弊声明、未验证项、`RESULT: PASS/FAIL`）；JSONL 复制为 `v4-e2e-attemptN.jsonl`、`v4-e2e-attemptN-rcon.jsonl`，日志 `v4-e2e-attemptN-bot.log`、`v4-e2e-server.log`。`try/finally` 里 `stop` 服务端、等退出、校验端口释放；失败也保留日志（`.tools/bot-e2e-play/v4/` + 证据目录）。

## 4. 离线验证结果（真实输出摘要）

```
$ node --check tools/bot-e2e/m1_playthrough.mjs                 -> rc 0（无输出）
$ node tools/bot-e2e/m1_playthrough.mjs --dump-rooms            -> rc 0；10 rooms / 20 gates，room_y=252，room_half=13.5
$ node ... --route-prefer bogus / --pick 9 / 22 字符用户名       -> rc 2（stderr 指出参数）
$ E2E_V4_SKIP_ENV=1 python projects\bounty-abyss\tools\e2e_v4.py --dry-check
  ... attempts: AbyssM1Bot(event) / AbyssM1BotA2(shop) / AbyssM1BotA3(any)
  DRY-CHECK: OK (environment checks skipped)                    -> rc 0
$ python -m py_compile projects\bounty-abyss\tools\e2e_v4.py    -> rc 0
$ python projects\bounty-abyss\tests\test_e2e_v4.py             -> PASS: 152  FAIL: 0  RESULT: PASS（rc 0）
```

单测覆盖：`node --check`/`--help`/坏参数/关键逻辑标记；`--dump-rooms` 与 `game.json`、`gen_world.py`（AST 解析 `ROOM_ORDER`/`GATES`/`ROOM_PILLARS`/`ROOM_SIZE`）、pack `world/setup.mcfunction` 20 个 `ab_gate` marker、`room/enter/0..9` tp 坐标四方一致；门通道不被柱子阻挡；`e2e_v4.py` 语法/CLI/计划/命令；覆盖函数正反样例（缺 goal、缺 Act2 标题、缺事件、缺商店、到店未买、金币不足、仅 goal、多 attempt 并集、空列表）；RCON 白名单（12 允许 + 21 拒绝）；服务端日志 TPS/`Can't keep up`；环境检查（端口占用、java.exe、大/小 javaw、`--allow-other-java`、缺 Java/bot）；`--dry-check` 进程内（环境失败 rc 2 / 空闲 rc 0 / skip 开关）与子进程（`--once --route-prefer shop --no-assist`、`--attempts 2`、`--help`）；证据目录与报告。

## 5. 实机状态（未验证）

- **未验证**：本轮禁止启动 Java，未连接 25567 探针服，未跑过真实 bot 走门/战斗/商店/事件。以下均为运行时待确认项：mineflayer 输入控制（forward/sprint/jump）在服务端移动是否足够贴近门、`walk_gate`→`teleport` 时序、聊天气泡/标题文本与匹配（`[ 选择 ]`、`金币不足`、`[驱动]`）、音效包字段解析、HUD sidebar 事件、真实耗时与 TPS、`reload` 是否重打 banner。
- 预期执行（主代理，仓库根）：`python projects\bounty-abyss\tools\e2e_v4.py --attempts 3`（脚本自行起停探针服；需 25567/25577 空闲、无其它 java/大内存 javaw；在 `projects/bounty-abyss` 下则为 `python tools/e2e_v4.py --attempts 3`）。先 `--dry-check` 看计划；可 `--once` 冒烟。
- 预计：起服+reload 约 30–60s；单 attempt 约 90–180s（两场战斗+走 4–6 次门+事件/商店 3–5s）；1–3 次 attempt，总约 3–8 分钟；满足覆盖即提前停。
- 观察点：`tests/evidence/v4-e2e-playthrough.txt` 的 `RESULT`、覆盖 6 项、每 attempt 的 teleport/walk_gate/route_pick/event_pick/shop_buy、RCON phase 变化、`Can't keep up` 计数。

## 6. 风险与回退

- **bot 卡在门边**：先看 JSONL 的 `walk_start/walk_gate/walk_stuck/walk_cancel/teleport`：`walk_gate` 出现但无 `teleport` → 可能是门距/服务端 phase 不是 6 或坐标偏差，RCON 查 `#run ab_phase`、`#run ab_next` 与 bot 坐标（`data get entity <bot> Pos`，只读）；`walk_stuck` 连续 → 中心点/换门逻辑会介入，仍未过可加 `--route-prefer any` 或迁就多 attempt。门 marker 本身不可见属正常（服务端 marker，无实体贴图）；不要用 `tp` 绕过（违反判据）。
- **覆盖缺事件/商店**：换 attempt（`--route-prefer event` / `shop`）；3 个 offer 不重复，3 次仍缺可 `--attempts 5`；若某次商店 18 金不足（上一节点非战斗），`shop_buy reason=insufficient_gold` 也算覆盖证据；`--shop-buy 2` 可在金币够时多买一件（默认 1）。
- **服务占用/内存**：门禁检测到 java.exe 或 ≥900MB javaw 会直接报错退出；不会杀进程。确有需要可 `--allow-other-java`（仅降级告警，内存风险自负）。停服后端口未释放会记为 driver error 并使证据 FAIL。
- **残留状态**：每次 attempt 前 `admin/reset` + 校验 phase=0；失败回退整服重启；用户名唯一避免旧 `ab_owner` 阻塞；地面掉落物单独清理。
- **包版本文案**：`load.mcfunction` 的 banner 仍写「Bounty Abyss V3 loaded」、侧边栏标题为「悬赏深渊」（与任务描述「悬赏深渊 · HUD」不一致）；驱动/单测按实际文本匹配并在此记录，不改 pack（任务禁止）。
- **bot 死亡/失败**：`defeat` exit 3 → 该 attempt 失败，继续下一次 attempt；`--no-assist` 可排除驱动提示干扰定位 bot 自身问题；实机若 `start_failed`，查 `ab_start` 是否被残留 `ab_owner` 挡住（enforce reset）。
- **回退**：若 bot 走门在真机完全不可用，保底方案是主代理用 RCON 只读确认 phase 后手工走近门验证一次（非自动化、不计入 M1-5 判据），再调 bot 的门距/朝向；离线单测与证据脚本不受影响。
