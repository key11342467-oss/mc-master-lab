# 2026-12-28 · M0-4 展示实体探针（1.20.1：item_display / text_display / interaction）

> 结论先行：**PASS（实机 RCON 命令验证，脚本端到端 22 项判据全过；唯一 UNVERIFIED 项为「真实客户端右键触发」）**。
> 6 个标本（2 item_display + 2 text_display + 2 interaction）summon 全部成功、NBT 抽查全部正确，中文 JSON 文本/颜色正确入 NBT；交互判定：Carpet `attack` 能触发 `player_hurt_entity` advancement（m0d_hurt=1、m0d_hurt_atk=1），Carpet `use` 不触发 `player_interacted_with_entity`（绕过网络包处理器）但会写入 interaction 实体的 `interaction` NBT 记录（可用 `execute if data` 读到），`attack` 记录同样写入；真实客户端右键按字节码推断可触发 advancement，但本轮未连真实客户端，记为**未验证**。性能：30 个混合展示实体（10/10/10）10 s 窗口 `gametime` 增量 200 ticks / 10.000 s = **20.00 TPS**，窗口内 0 条 `Can't keep up`、0 条 `Moving too quickly`（整轮日志仅 1 条 `Can't keep up`，发生在开始时的数据包 `reload`、早于任何展示实体 summon）。世界已清理、forceload 已取消、服务已停、端口已释放。

## 1. 依据来源与成功判据

依据来源（只读引用）：
- `docs/plans/2026-12-28-v4-taskboard.md:68`（M0-4）：`item_display` / `text_display` / `interaction` 做门、祭坛、商品。判据：「20 个展示实体的场景日志无 `Can't keep up`，点击或踏板能触发命令」。
- `docs/plans/2026-12-28-v4-taskboard.md:73`（Gate）：M0-1、M0-2、M0-4 至少经降级方案可用。
- `docs/plans/2026-12-28-v4-taskboard.md:154`：M0-5 侧栏 HUD 实机 PASS；25567 探针服正在被 m0-display 使用。
- `docs/research/2026-12-28-m0-structure-probe.md`：探针服操作方式（RCON、启动/停止、内存/端口检查、报告格式）。
- `.tools/probe-server/server.properties`：`server-port=25567`、`rcon.port=25577`、`level-name=bounty-demo-v3-world-20261228`、平坦世界、`online-mode=false`。
- 本地现成件：`.tools/rcon.py`（自带最小 RCON，但其 `command()` 固定多等 0.25 s 排空，量 TPS 会虚增实际耗时）→ `display_probe.py` 自带单包 RCON（自研理由：只需单命令单响应，且要精确计时与可复现启停；不引第三方依赖）。
- 探针环境自带 Carpet `1.4.112+v230608`（`player` 假人命令）与 Fabric API `0.92.13+1.20.1`。

成功判据：
1. 在远离既有建筑的洁净区（x≈300–380、z≈300–365、y=100）summon 3 类展示实体成功，NBT 抽查（`data get entity`）与 summon 命令一致。
2. `text_display` 中文 JSON 文本（含颜色、多段 extra）与 `background` 等设置正确入 NBT。
3. `interaction` 的 `width`/`height` 正确，点击/攻击检测路径有实测结论（advancement 或等价途径）。
4. 在 100×100 区域内放置 20–30 个混合展示实体，`gametime` 增量 / 实际耗时估算 10 s 窗口 TPS ≈ 20，窗口内日志无 `Can't keep up` / `Moving too quickly`。
5. 清理测试实体与 forceload、删除临时数据包、停服并确认端口释放。

## 2. 环境与前置检查

- 时间：2026-12-28 23:06–23:07（Asia/Shanghai）。此前的 22:48–23:00 有一轮手工 RCON 探针（结果与脚本轮一致，详见 §5/§7），23:00:18 停服；23:02:09 另一个非本探针启动的 HUD 探针服（PID 32620，日志 `.tools/hud-probe/server.log`）占用 25567/25577，本探针首轮 `--start` 与之撞端口而退出（`server exited early with code 0`），已由 lead 于 23:05 用 RCON `stop` 停掉；脚本随即补了「WMI 检查其它 `fabric-server-launch.jar` Java 进程 + 端口占用 + 启动日志」预检。**全程未杀任何非本探针启动的 Java 进程**。
- 最终复跑前：25567/25577 均无监听；`Win32_OperatingSystem.FreePhysicalMemory` = **4242 MB**（≥2GB）；仅剩用户客户端 Java PID 5500（`F:\1MC1\愚者-0.3.2-完整包(解压即玩)\.minecraft\versions\TheFool\Java\bin\java.exe`），未触碰。
- 启动命令（脚本 `--start`，工作目录 `.tools/probe-server`，新日志覆盖写 `.tools/probe-server/m0-display-probe.log`）：
  `'C:\Program Files\Java\java17\jdk-17.0.12.7-hotspot\bin\java.exe' -Xmx1G -XX:MaxMetaspaceSize=256M -XX:+UseG1GC -jar fabric-server-launch.jar nogui`
- 启动结果：PID 39452，`Done (4.563s)! For help, type "help"`（23:06:20），RCON 25577 就绪。
- 世界/数据包：启动前 `datapacks/` 仅 `bounty_abyss`；`forceload query` 在脚本预清理前显示 53 个强制加载区块（其中 49 个为 300..399 区域——上一轮/其它探针遗留，脚本预清理 `forceload remove 300 300 399 399` 后仅保留既有的 4 个 `[124,124],[125,124],[124,125],[125,125]`）；`list` 无玩家。

## 3. 产物

| 文件 | 说明 |
|---|---|
| `projects/bounty-abyss/tools/display_probe.py` | M0-4 探针脚本（自带最小 RCON；`--start`/`--stop`/`--seconds`/`--out`/`--keep`；含数据包生成、summon、NBT 抽查、Carpet 点击检测、TPS 窗口与告警扫描、finally 清理、证据 JSON）。本轮新增 |
| `docs/research/2026-12-28-m0-display-probe.md` | 本报告 |
| `.tools/probe-server/m0-display-probe-evidence.json` | 本次脚本运行证据：22 条 results、summon 命令、perf 数据、cleanup、stop（`verdict=PASS`） |
| `.tools/probe-server/m0-display-probe.log` | 本次脚本启动的探针服完整日志（178 行） |

未修改：`projects/bounty-abyss/tools/build.py`、`game.json`、`docs/plans/` 任务板、任何 DSH 安装层/profile/插件；未 commit/push。

## 4. Summon 命令原文与 NBT 结果

脚本在洁净区 y=100 放置 2 个石地板条（`fill 296 99 297 306 99 310 minecraft:stone`，154 格，仅点击测试需要）后执行以下命令，6 条均返回 `Summoned new Item Display` / `Summoned new Text Display` / `Summoned new Interaction`：

```mcfunction
summon item_display 300.5 100 300.5 {Tags:["m0d_item"],item:{id:"minecraft:diamond_sword",Count:1b,tag:{display:{Name:'{"text":"试炼之剑","color":"gold","italic":false}',Lore:['{"text":"M0-4 展示实体探针","color":"gray","italic":false}']}}},transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[1.5f,1.5f,1.5f],right_rotation:[0.0f,0.0f,0.0f,1.0f]},billboard:"vertical",view_range:2.0f}
summon item_display 302.5 100 300.5 {Tags:["m0d_item"],item:{id:"minecraft:emerald",Count:1b},transformation:{translation:[0.0f,-0.25f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.75f,0.75f,0.75f],right_rotation:[0.0f,0.3826834f,0.0f,0.9238795f]},billboard:"center",view_range:1.5f}
summon text_display 300.5 101 302.5 {Tags:["m0d_text"],text:'{"text":"深渊远征 · 试炼之门","color":"gold","bold":true}',background:1073741824,alignment:"center",billboard:"center",line_width:200,view_range:2.0f,shadow:1b,see_through:0b}
summon text_display 302.5 101 302.5 {Tags:["m0d_text"],text:'[{"text":"摸","color":"aqua","bold":true},{"text":" · ","color":"gray"},{"text":"听","color":"light_purple"},{"text":" · ","color":"gray"},{"text":"读","color":"yellow"}]',background:0,alignment:"center",billboard:"center",line_width:120,view_range:2.0f,shadow:1b,see_through:0b}
summon interaction 300.5 100 305.5 {Tags:["m0d_use"],width:2.0f,height:3.0f,response:1b}
summon interaction 304.5 100 305.5 {Tags:["m0d_attack"],width:0.5f,height:1.0f,response:1b}
```

实测 NBT（`data get entity`，节选）：

| 判据 | 实测 | 结论 |
|---|---|---|
| 计数 | `summon_counts`：item=2、text=2、interaction=2 | PASS |
| item_display.item | `{id: "minecraft:diamond_sword", Count: 1b, tag: {Damage: 0, display: {Lore: [...], Name: '{"text":"试炼之剑",...}'}}}` | PASS |
| item_display.transformation.scale | `[1.5f, 1.5f, 1.5f]`，billboard `"vertical"` | PASS |
| text_display.text（单段） | `'{"bold":true,"color":"gold","text":"深渊远征 · 试炼之门"}'` | PASS |
| text_display.text（多段） | `'{"bold":true,"color":"aqua","extra":[{"color":"gray","text":" · "},...`（摸/听/读多色） | PASS |
| text_display.background | `1073741824` | PASS |
| interaction.width/height/response | `2.0f` / `3.0f` / `1b`；小箱 `0.5f` / `1.0f` | PASS |

**1.20.1 实测到的键名/格式坑（重要）**：
- `item_display` 的 NBT 键是小写 `item`、`transformation`（`item:{id:"...",Count:1b,tag:{...}}`）。最初用大写 `Item`/`Transformation` summon **不会报错**，但会被静默忽略（物品变成 `air`、scale 回落默认 1）；改用小写后正常。
- `text_display.text` 是 JSON 字符串（SNBT 里用单引号包 JSON），中文/颜色/多段数组均正常入 NBT。
- `interaction` 在 1.20.1 没有布尔字段 `attack`：`attack` 是**记录** `{player:[I;...],timestamp:...L}`；summon 里写 `attack:1b` 会记日志 `ERROR: Interaction entityNot a map: 1b` 并丢弃该字段（summon 本身仍成功）。只需 width/height/response。
- `data get entity @e[...,distance=..0.1,x=300,y=100,z=300]` 这类写法里 `x/y/z` 与 `distance` 是相对**命令源**而非实体中心求值，容易误判 "No entity was found"；稳妥写法是标签/`execute positioned <pos> as @e[...]`，或 `@e[type=...,x=299,y=99,z=299,dx=2,dy=3,dz=2,limit=1]`。零高度展示实体（text/item display 的 `height`=0）用 `dx=0,dy=0,dz=0` 选择器选不中，需给 y 方向留范围（如 `dy=2`）。

## 5. 命中箱（interaction）与检测途径

**命中箱**：`interaction` 的碰撞/选中盒是以实体 `Pos` 为中心、轴对齐的 `width × width × height` 长方体（`x∈[pos.x-w/2, pos.x+w/2]`，`y∈[pos.y, pos.y+h]`，`z∈[pos.z-w/2, pos.z+w/2]`；源码 `EntityDimensions.scalable(width,height).getBoxAt(pos)`）。用 `execute positioned <p> if entity @e[...]`（选择器盒 `[p,p+1]^3`）逐边缘探测，大箱（2.0×3.0 @ 300.5,100,305.5）与小箱（0.5×1.0 @ 304.5,100,305.5）的通过/失败边界都与该公式一致。**注意 `/summon ... x y z` 整数坐标会被实体吸附到 `x+0.5, z+0.5`**，与方块/门对位时要按实体实际 Pos 计算（或直接写 `.5` 坐标）。

**检测途径实测**（Carpet 假人 `player m0probe use/attack once`，临时数据包 advancement 条件 `entity:{type:"minecraft:interaction",nbt:'{Tags:["m0d_use"]}'}`，奖励函数 `scoreboard players add @s m0d_use 1` + `advancement revoke`）：

| 途径 | 实测 | 结论 |
|---|---|---|
| `player_hurt_entity` advancement（Carpet attack 大箱/小箱） | `m0d_hurt=1`、`m0d_hurt_atk=1` | PASS（Carpet 左键可触发；条件 entity+NBT 可区分不同 interaction） |
| `player_interacted_with_entity` advancement（Carpet use） | 计分 0；同轮 `advancement grant` 命令本身可触发奖励函数（管线正常） | 已证「Carpet use 不触发」。原因（`javap` 字节码）：该触发器只在 `ServerGamePacketListenerImpl` 的交互包处理 lambda 里、当 `InteractionResult.consumesAction()` 为真时调用；`Interaction.interact` 服务端返回 `CONSUME`，真实客户端发包应会触发；但 Carpet `player use` 直接调 `entity.interactAt(...)`，绕过数据包处理器 → 不触发 |
| 实体 NBT 记录（不依赖 advancement） | 大箱/小箱 `use` 后 `execute if data entity @e[type=interaction,tag=...,limit=1] interaction` 为真；`attack` 后 `attack` 为真（内容为 `player:[I;...]`、`timestamp`），且大箱 use 后 `m0d_use` 计分仍为 0 说明记录来自实体 NBT 而非 advancement | PASS（`interaction` 与 `attack` 记录都可用 `execute if data` 检测，Carpet/真实客户端都可走此路） |
| 真实客户端右键 → `player_interacted_with_entity` | 本轮未连真实客户端 | **UNVERIFIED**（字节码推断为会触发，建议留待客户端 E2E 复核） |

**计分板大小写坑（实测踩到）**：Carpet 假人实际登录名会被规范化为小写（请求 `M0Probe`，`list` 显示 `m0probe`；早前请求 `ProbeBot` 得到 `Probebot`）；`scoreboard players set ProbeBot ...` 会新建另一个大小写不同的假持有者，导致读分恒 0。脚本改为从 `list` 解析真实名字后再读写分数，并据此清理玩家数据文件。

## 6. 性能（30 个混合展示实体）

- 场景：100×100 区域（`forceload add 300 300 399 399`，7×7=49 个区块）；先 6 个标本（2/2/2），再在 x∈{305,320,335,350,365,380} × z∈{305,325,345,365} 处按序补 24 个混合实体（item_display / text_display / interaction 各 8），总数 **30 = 10/10/10**（超过判据要求的 20）。另有一只 Carpet 假人站在 y=100 石台上。
- 方法：`time query gametime` 两次取增量（t0 前、t1 后），实际耗时用 `time.perf_counter()` 包裹 10 s sleep；统计窗口开始到窗口结束之间新写入日志字节中的 `Can't keep up` / `Moving too quickly`。RCON 用单包往返，避免 `.tools/rcon.py` 固定 0.25 s 排空把 wall time 抬高。
- 实测：

| 场景 | gametime 增量 | 实际耗时 | TPS | 窗口内告警 |
|---|---|---|---|---|
| 6 个展示实体（基线） | 456464 → 456664 = 200 ticks | 10.000 s | 20.00 | 0 / 0 |
| 30 个展示实体（10/10/10） | 456687 → 456887 = 200 ticks | 10.000 s | **20.00** | **0 / 0** |

- 整轮日志告警：仅 1 条 `Can't keep up`：`[23:06:24] [Server thread/WARN]: Can't keep up! Is the server overloaded? Running 2052ms or 41 ticks behind`——位置在 23:06:22 `[Rcon: Reloading!]` → 23:06:24 `Loaded 1275 advancements` 之后、23:06:25 首个 `Summoned new ...` 之前，即**加载临时数据包触发的 /reload 卡顿**，不在任何展示实体场景/测量窗口内；整轮无 `Moving too quickly`。上一轮手工探针同样只在 22:50:20 的 reload 处出现 1 条同类告警，当时的 `tick health`（Carpet）显示 `Average tick time: 2.106ms`（Entities 0.184ms）。
- 判据「20 个展示实体的场景日志无 Can't keep up」→ 实测 30 个实体两个 10 s 窗口 TPS 20.00、0 告警 → **PASS**（附注：/reload 期间有 1 条温启动卡顿告警，与展示实体无关；若把 reload 也算「场景」，需要把临时数据包改为预置/避免热重载）。

## 7. 清理与停服（本次脚本 finally 实测）

- 实体：`kill @e[type=item_display,tag=m0d_item]`、`kill @e[type=text_display,tag=m0d_text]`、`kill @e[type=interaction,tag=m0d_use]`、`kill @e[type=interaction,tag=m0d_attack]`、`kill @e[tag=m0d_perf]`（均按标签限定，仅本探针实体）；`fill 296 99 297 306 99 310 minecraft:air`（154 格地板拆除）。
- 假人：`player m0probe kill`，并删除其 `playerdata/3e641e27-03d8-31ed-9176-b87907b8d4f7.dat`、`stats/...json`、`advancements/...json`；清理 `usercache.json` 中 `m0probe`、`Probebot` 条目（均为本探针假人）。
- 世界：`forceload remove 300 300 399 399` → 收尾 `forceload query` 仅剩既有 4 个区块 `[124,124],[125,124],[124,125],[125,125]`；删除临时数据包 `datapacks/m0_display_probe` 并 `reload`（成功加载 1271 条 advancement，恢复到加入前的 1271 条）；移除 `m0d_use / m0d_hurt / m0d_use_atk / m0d_hurt_atk` 4 个记分板目标。
- 停服：RCON `stop` → `Stopping the server`，进程退出 `process_gone=True`，`ports_free=True`；实测 25567/25577 无监听，`Get-CimInstance java.exe` 仅剩用户客户端 PID 5500。`.tools/probe-server/bounty-demo-v3-world-20261228/datapacks/` 仅 `bounty_abyss`。
- **非本探针残留（未动）**：HUD 探针假人 `HudProbe`（UUID `57928e2f-da47-363f-b25e-dcf54b286283`）的 `playerdata/*.dat`、`playerdata/*.dat_old`、`stats/*.json`、`advancements/*.json` 及 `usercache.json` 条目，产生于 23:02–23:03 的 HUD 探针；按「非本探针产物不动」保留，建议其拥有者或 lead 清理。

## 8. 限制、未验证项与降级方案

1. **未连真实客户端**：display 实体在客户端里的实际渲染效果（物品/文本朝向、缩放、背景、view_range、中文显示）本轮只做了服务端 NBT/命令层面的验证，**画面观感未验证**；真实客户端右键是否触发 `player_interacted_with_entity` 亦为字节码推断的 **UNVERIFIED**。建议由客户端 E2E（m0-bot / client-bot）复核画面与右键，若右键 advancement 不触发，可退回机制 (a) 或 (b)。
2. **检测途径结论（可直接用于 V4）**：
   - (a) 能用真实客户端右键时：`player_interacted_with_entity` advancement（条件按 interaction 的 Tag 区分）+ 奖励函数执行命令（门/商品/祭坛）。本轮仅证明管线正常与字节码路径，未实测真实客户端。
   - (b) 不依赖客户端主手交互包：用 `interaction` 实体的 NBT 记录（`interaction` / `attack` 两个字段含 `player` UUID 数组与 `timestamp`）配合 `execute if data entity ...` + 记分板/函数触发；Carpet 假人 use/attack 都会写入（已实测）。
   - (c) 攻击路径：`player_hurt_entity` advancement 已实测可被 Carpet 左键触发（可按 interaction Tag 限定）。
   - 踏板/按钮路线未单独实测，但 vanilla 方块 + advancement（如 `location` / `player_interacted_with_entity` 不适用方块）或 `execute if block` 轮询是现成备选。
3. **降级方案（若展示实体方案在真实客户端不可用或观感差）**：
   - `item_display` → 盔甲架（ArmorStand，`NoGravity,Invisible,Small,ArmorItems` 等 NBT）或物品展示框；
   - `text_display` → 盔甲架自定义名（`CustomName` JSON + `CustomNameVisible`）/ 告示牌（`sign` 方块实体 `Text1..Text4`）；
   - `interaction` → 隐形盔甲架 / 区域效果云做命中箱，或门本身用按钮/踏板/压力板 + 命令方块/数据包函数触发；门/祭坛/商品都可退回「方块 + `setblock`/`fill` + 记分板」的纯服务端版本（M0-1 的 `place template` 已验证）。
4. **性能测量边界**：TPS 为服务端 `gametime` 统计，无客户端渲染/网络负载；30 个实体集中在 49 个强制加载区块内，单次 10 s 窗口；实体数更多/更分散或带客户端时需要重测。`/reload` 加载 1280 条 advancement 的一次性 ~2 s 卡顿（1 条 `Can't keep up`）不随展示实体出现；正式数据包应预置而非频繁 reload。
5. **探针服纪律**：本轮期间 23:02 出现另一探针（HUD）占用 25567/25577，导致脚本首轮启动失败（已修预检：端口 + WMI 进程 + 启动日志）；后续多探针并行时须先停旧服或等端口释放，`display_probe.py --start` 检测到其它 `fabric-server-launch.jar` 进程会拒绝启动。

## 9. 复跑方法

```powershell
# 在仓库根执行（要求 25567/25577 空闲、空闲物理内存 ≥2 GB、无其它测试服）
python projects/bounty-abyss/tools/display_probe.py --start --stop
# 产物：.tools/probe-server/m0-display-probe-evidence.json、m0-display-probe.log
# 退出码：0=全部 PASS/INFO/UNVERIFIED；1=有 FAIL；2=环境/连接错误
```

脚本可重复执行：开始时按 `m0d_*` 标签清理上次中断残留、移除自己的 forceload 与 4 个目标、删除同名旧假人数据；结束时（finally）按标签 kill、拆地板、杀假人、取消 forceload、删数据包、reload、写证据并停服。
