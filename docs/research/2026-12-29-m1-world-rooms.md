# 2026-12-29 · M1-1 世界房间模板与布局（V4 世界化第一步）

> 结论先行：**M1-1 离线 PASS**——`gen_world.py` 生成第一幕 10 个 27×8×27 房间结构模板（`abyss:rooms/<name>`），`game.json.world` 定义 10 个区块对齐的固定原点，`build.py` 接入 forceload 与 `world/setup`；离线 229 PASS / 0 FAIL（其中新增 15 项世界检查）。**游戏内 `/place template` 放置效果未验证**（留给 M1-2 实机 E2E 首验）。

## 1. 做了什么

| 房间 | 主题 | 原点 (x, y, z) | 门（铁栅栏） |
|---|---|---|---|
| camp 营地 | 草地庭院 + 碑座(lodestone) + 营火/干草/木桶 | 1856, 251, 2080 | s |
| entrance 入口 | 抛光深板岩大厅 + 金块十字 + 红毯 | 1904, 251, 2080 | n, s |
| combat_a 战斗A | 石砖/裂纹石砖斗场 + 菌光体地面镶点 | 1952, 251, 2080 | n, s |
| combat_b 战斗B | 黑石斗场 + 8/18 四柱 | 2000, 251, 2080 | n, s |
| fork 岔路大厅 | 四向门 + 金块罗盘 + 中央吊灯 | 2048, 251, 2080 | n, e, s, w |
| elite 精英 | 镶金黑石角斗坑 + 铁栏角笼 + 红石灯 | 2048, 251, 2032 | n, s |
| rest 休整 | 深色橡木地板 + 营火长凳 + 吊灯 | 2048, 251, 1984 | n, s |
| event 事件 | 三座碑柱(海晶灯顶) + 蜡烛 + 灵魂灯笼 | 2048, 251, 1936 | n, s |
| shop 商店 | 木板地板 + 两个摊位 + 红白羊毛棚 | 2048, 251, 1888 | n, s |
| boss Boss | 黑石王座厅 + 金块王座 + 菌光余烬带 | 2096, 251, 1888 | s |

- 每个房间是封闭壳：地板 y=0（世界 y=251，与旧竞技场一致）、室内空气 y=1..5、天花板 y=6、屋顶 y=7；墙体 y=1..5 完整，仅门洞是 3×3 `iron_bars`（有凿刻深板岩门框和门楣灯），玩家/敌人出不去。
- 原点均 16 对齐，每房占 2×2 区块（`forceload add x z x+31 z+31`），互不重叠；共 40 区块。
- `game.json.world`：`floor_y=251`、`room_size=[27,8,27]`、`spawn_points`（8 个相对坐标，中心房间内 5×5 外圈）、`boss_spawn=[13,1,20]`、`rooms` 十个原点。`build.py` 校验房间名恰为 10 个、原点整数且区块对齐、y==floor_y、无重叠。
- `build.py`：`load` 增加 10 条房间 forceload（加旧竞技场 1 条）；新增 `world/setup`（10 条 `place template abyss:rooms/<name> x y z`，可重复执行）；`write_pack` 在写完文本后调用 `gen_world.write_rooms()` 写 10 个 `.nbt`（约 16 KB/个）。
- `gen_world.py` 自带自检：尺寸、全部 5832 格已填、地板/天花板/屋顶无洞、墙无洞且门洞必为 iron_bars、中心/8 个出生点/Boss 出生点/gate 内侧一格为空气、两次构建字节一致、NBT 可被 `gen_structures.read_nbt_file` 回读。`--check` 可只校验已有文件。

## 2. 判据 → 实测 → 结论

| 判据 | 实测 | 结论 |
|---|---|---|
| 10 个第一幕房间模板可生成 | `python projects\bounty-abyss\tools\gen_world.py` → `ROOMS 10/10 written`，每房 15981–16331 B | PASS（离线） |
| 布局合法（区块对齐/不重叠/floor_y 一致） | `gen_world.py` 输出 `WORLD-CONFIG: 10 rooms chunk-aligned, no overlap, floor_y=251 PASS`；`validate_config` 同样校验 | PASS |
| 构建接入（forceload + world/setup + 结构文件） | `python projects\bounty-abyss\tools\build.py` → `functions=582 predicates=69 rooms=10 files=654`；`pack/data/abyss/structures/rooms/` 10 个 nbt；`load.mcfunction` 11 条 forceload；`world/setup.mcfunction` 10 条 place template | PASS（离线） |
| 离线单测全绿 | `python projects\bounty-abyss\tests\test_build.py` → 229 PASS / 0 FAIL（新增 15 项：world 房间数/对齐/floor_y/forceload/模板存在/setup 10 条/write_rooms 10 个/ROOM_ORDER 一致） | PASS |
| 旧 V3 E2E 回归 | 未跑（M1-1 未改运行时函数；`run/pick*` 修复与 V3 回归留给 M1-2 一起跑） | 未验证 |
| 游戏内放置 10 个房间 | 未跑（模板结构按 `gen_structures` 同族编码器生成，M0-1 已验 `/place template` 通路；10 个新模板实机留 M1-2） | 未验证 |

## 3. 产物

- `projects/bounty-abyss/tools/gen_world.py`（新，约 580 行）
- `projects/bounty-abyss/game.json`（新增顶层 `world`，插在 `arena` 之后）
- `projects/bounty-abyss/tools/build.py`（`TOOLS_DIR` 路径 + `import gen_world`、必填键加 `world`、`validate_config` 世界校验、`build_load` 房间 forceload、`build_world` → `world/setup`、`build_all` 调用、`write_pack` 写 nbt、`main` 打印 rooms 数）
- `projects/bounty-abyss/tests/test_build.py`（+15 项世界检查，`import tempfile`）
- `projects/bounty-abyss/pack/data/abyss/structures/rooms/*.nbt`（10 个，确定性字节）、`pack/data/abyss/functions/world/setup.mcfunction`、`load.mcfunction`
- 备注：`pack/data/abyss/structures/probe_room.nbt` 已随本次构建删除（M0-1 探针产物，运行时不使用；探针脚本仍可通过 `gen_structures.py` 重新生成）。

## 4. 用法与下一步

- 世界内（OP，主世界）：`/reload` 后 `/function abyss:world/setup` 放置 10 个房间；`/trigger ab_start set 1` 仍走旧竞技场流程（房间切换在 M1-2 接入）。
- 下一步 **M1-2 房间切换**：新增 `ab_phase 6` 过渡态；门/`interaction`/踏板触发 → tp 到目标房间中心（原点 + 13.5, 1, 13.5）→ 开波；玩家起点进 `camp`，`run/start` 进 `entrance`，阶段 1→`combat_a`，阶段 2→`combat_b`，第 2 波后不直接选岔路而是先进 `fork` 大厅，路线进入对应房间（`fight` 复用 `combat_a`/`combat_b`、`elite`/`rest`/`event`/`shop` 各自的房间），`boss` 进 boss 房；保留 `/trigger ab_pick*` 兜底；同步改 `spawn/current` 等使用房间内相对出生点；E2E v3 + v4 实机首验 `/place template` 与房间坐标。
