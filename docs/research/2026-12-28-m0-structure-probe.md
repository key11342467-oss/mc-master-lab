# 2026-12-28 · M0-1 结构模板探针（Python 生成 1.20.1 `.nbt` → `/place template`）

> 结论先行：**PASS（离线自检 + 实机均通过）**。纯 Python 生成 `abyss:probe_room` 结构 NBT，实机 `/place template` 落地后 5 类坐标全部符合预期；脏方块覆盖后二次放置恢复干净，且与异地全新放置的 800 格全量比对一致（`Test passed, count: 800`）。V4「世界化重塑」的结构模板路线可行。

## 1. 依据来源与成功判据

依据来源（只读引用）：
- `docs/plans/2026-12-28-v4-taskboard.md:57`（M0-1）：Python 生成 1.20.1 `.nbt`（DataVersion 3465，palette/blocks），`/place template abyss:xxx` 正确落地；判据为 10×8×10 测试模板种类/坐标与预期一致、二次放置覆盖干净；降级为 `setblock`/`fill` 脚本。
- `docs/design/2026-12-28-vnext-concept.md:175`：记录 `place template` 在探针服已存在（缺失模板有报错），但「Python 生成的结构 NBT」本身待验。
- 任务简报（本轮指令）：探针服位置/启动命令/铁律（25567 空闲 + 空闲内存 ≥2GB + 同时仅 1 个测试服 + 用户客户端绝不杀）。
- `.tools/probe-server/server.properties`：`server-port=25567`、`rcon.port=25577`、`level-name=bounty-demo-v3-world-20261228`、平坦世界、`online-mode=false`。
- 现成轮子检查：本机 Python 3.14.6 无 `nbtlib`（`importlib.util.find_spec('nbtlib')` 为 `None`）；任务要求纯 Python、不引 pip，故**自研理由：仅需最小 NBT 读写子集，stdlib 足够且无依赖**。

成功判据（离线 + 实机）：
1. 生成的 `.nbt` 可被自带读取器解析，根复合字段/类型/取值正确（DataVersion=3465，size=[10,8,10]，palette、blocks 完整，800 格全覆盖）。
2. 实机 `place template abyss:probe_room 100 100 100` 成功，且地板/墙/灯/门口空气/边界外空气抽查全部通过。
3. 在目标区域预填脏方块后，二次放置能把被污染的门口、室内、地板、墙、天花、灯位置全部还原。
4. 测完停服、端口释放、仅剩用户客户端 Java 进程。

## 2. 环境与前置检查（启动前实测）

- 端口：`Get-NetTCPConnection -LocalPort 25567/25577 -State Listen` 均无监听。
- 内存：`Win32_OperatingSystem.FreePhysicalMemory` = **3979 MB**（≥2GB，满足铁律）。
- Java 进程：仅 PID 5500（`F:\1MC1\愚者-0.3.2-完整包(解压即玩)\.minecraft\versions\TheFool\Java\bin\java.exe`，用户客户端）；未触碰。
- 启动命令（后台，工作目录 `.tools/probe-server`，日志 `m0-structure-probe.log`）：
  `'C:\Program Files\Java\java17\jdk-17.0.12.7-hotspot\bin\java.exe' -Xmx1G -XX:MaxMetaspaceSize=256M -XX:+UseG1GC -jar fabric-server-launch.jar nogui`
- 启动结果：`Done (4.350s)! For help, type "help"`，`RCON running on 0.0.0.0:25577`，服务端 PID 42912。
- 世界数据包：启动前用自带 NBT 读取器读 `level.dat`，`DataPacks.Enabled = [vanilla, fabric, file/bounty_abyss]`，`DataVersion = 3465`；RCON 复核 `datapack list enabled` 返回 `[vanilla (built-in)], [fabric (Fabric mod)], [file/bounty_abyss (world)]`，`list` 显示 0 名玩家。
- 目标区域（平坦世界，地面约 y=-60，既有建筑仅在 0,-60,0 附近）在放置前抽查 5 点均为 `minecraft:air`（`Test passed`）。

## 3. 产物

| 文件 | 说明 |
|---|---|
| `projects/bounty-abyss/tools/gen_structures.py` | 纯 Python 1.20.1 结构生成器 + 最小 NBT 读写器 + `probe_room` 自检；本轮新增 |
| `projects/bounty-abyss/pack/data/abyss/structures/probe_room.nbt` | 结构模板，2210 B（gzip），29024 B（解压 NBT），SHA-256 `4103dee0c81e191626f85fe1ffd57ddbcbcf9a68e9ecca0ccb7b826591a06cfc` |
| `.tools/probe-server/bounty-demo-v3-world-20261228/datapacks/bounty_abyss/data/abyss/structures/probe_room.nbt` | 探针世界数据包副本（`--sync` 同步，字节一致） |
| `.tools/probe-server/m0-structure-probe.log` | 本轮实机服原始日志（含 RCON 命令输出） |
| `docs/research/2026-12-28-m0-structure-probe.md` | 本报告 |

未修改：`projects/bounty-abyss/tools/build.py`、`game.json`、`docs/plans/` 任务板。

## 4. 结构格式与坐标规则（以本轮实测为准）

- 文件：gzip 压缩 NBT（magic `1f 8b`），根为**无名** TAG_Compound。
- 根字段（1.20.1）：
  - `DataVersion`: TAG_Int = **3465**
  - `size`: TAG_List&lt;TAG_Int&gt; = `[10, 8, 10]`
  - `palette`: TAG_List&lt;TAG_Compound&gt;，条目 `{Name, Properties?}`；`Properties` 是字符串到字符串的复合（如 `lantern` 的 `hanging=true, waterlogged=false`）
  - `blocks`: TAG_List&lt;TAG_Compound&gt;，条目 `{pos:[x,y,z], state:<palette 下标>}`（本探针未用 `nbt` 字段）
  - `entities`: TAG_List&lt;TAG_Compound&gt; = `[]`（空列表）
- **坐标规则（实测）**：`blocks[].pos` 是结构内 0 基偏移；`/place template <id> <pos>` 把模板 `(0,0,0)` 锚定在 `<pos>`，实际占用 `pos .. pos+size-1`。例如 `100 100 100` 的探针房：世界 x=100..109、y=100..107、z=100..109；结构内 `(4,6,4)` 的灯落在 `104 106 104`。
- 显式空气：800 格全部写入 `blocks`（含 `minecraft:air`），因此放置会覆盖体积内原有方块；室内空气不会"留洞"。
- `palette` 单数旧格式在 1.20.1 实测可用（未生成 `palettes` 复数列表）。
- 生成确定性：palette 按首次出现顺序、blocks 按 `(x,y,z)` 排序、`gzip.compress(..., mtime=0, compresslevel=9)`；重复运行字节一致。
- 探针房布局：地面 y=0 与天花 y=7 全石砖；四周墙 y=1..6 石砖；北墙（z=0）`x=4..5, y=1..2` 为 2×2 门洞（空气）；室内其余为空气，仅 `(4,6,4)` 一盏 `minecraft:lantern[hanging=true,waterlogged=false]`。

## 5. 离线验证

命令（仓库根执行）：

```powershell
python projects/bounty-abyss/tools/gen_structures.py
```

输出：

```text
PASS D:\Workspace\Mcproj\projects\bounty-abyss\pack\data\abyss\structures\probe_room.nbt
     DataVersion=3465 size=[10, 8, 10] palette=3 blocks=800 gzip=2210B nbt=29024B sha256=4103dee0c81e191626f85fe1ffd57ddbcbcf9a68e9ecca0ccb7b826591a06cfc
```

自检内容（读取器解析后逐项断言，而非只看生成器内存数据）：
- gzip 解压、根名称为空、根类型 TAG_Compound、根字段集合恰为 `{DataVersion, size, palette, blocks, entities}`；
- 各字段 NBT 类型正确，DataVersion=3465，size=[10,8,10]；
- palette 恰为 `[stone_bricks, air, lantern{hanging=true,waterlogged=false}]`；
- blocks 800 条、pos 唯一且全部落在 0..size-1、state 下标合法；
- 逐格验证：地板/天花 200 格石砖；墙 y=1..6 216 格中恰有 4 格门洞空气；室内 384 格仅灯位为灯，其余空气；
- 显式断言 `(5,0,5)` 地板、`(0,3,5)` 墙、`(4,6,4)` 灯、`(4,1,0)` 门口、`(4,3,4)` 室内空气；
- 重新编码 NBT 与首次字节一致、重新 gzip 与文件字节一致（确定性）。
- 读取器附加验证：成功解析探针世界真实 `level.dat`（根 `Data`，DataVersion=3465，DataPacks.Enabled 含 `file/bounty_abyss`），说明读取器可读 Minecraft 原生 NBT。

## 6. 实机验证（RCON，原始命令与输出）

连接：`python .tools/rcon.py --port 25577 --password <见 server.properties> "<命令>"`（密码未写入本报告）。

### 6.1 准备与首放

```text
> datapack list enabled
There are 3 data pack(s) enabled: [vanilla (built-in)], [fabric (Fabric mod)], [file/bounty_abyss (world)]
> list
There are 0 of a max of 5 players online:
> forceload add 100 100 109 109
Marked chunk [6, 6] in minecraft:overworld to be force loaded
> forceload add 150 150 159 159
Marked chunk [9, 9] in minecraft:overworld to be force loaded
> execute if block 100 100 100 minecraft:air        → Test passed
> execute if block 109 107 109 minecraft:air        → Test passed
> execute if block 104 103 104 minecraft:air        → Test passed
> execute if block 150 100 150 minecraft:air        → Test passed
> execute if block 159 107 159 minecraft:air        → Test passed
> fill 100 100 100 109 107 109 minecraft:dirt
Successfully filled 800 block(s)
> place template abyss:probe_room 100 100 100
Loaded template "abyss:probe_room" at 100, 100, 100
```

首放后抽查（全部 `Test passed`）：

| 抽查点（世界坐标） | 期望 | 结果 |
|---|---|---|
| `105 100 105` 地板 | `stone_bricks` | Test passed |
| `100 103 105` 西墙 | `stone_bricks` | Test passed |
| `104 103 100` 门洞上方北墙 | `stone_bricks` | Test passed |
| `104 107 104` 天花 | `stone_bricks` | Test passed |
| `104 106 104` 灯 | `lantern[hanging=true,waterlogged=false]` | Test passed |
| `104 101 100` / `105 102 100` 门口 | `air`（预填 dirt 被清） | Test passed |
| `104 103 104` 室内 | `air`（预填 dirt 被清） | Test passed |
| `99 100 105` / `110 100 105` / `105 99 105` / `105 108 105` 边界外 | `air`（未被越界写入） | 全部 Test passed |

### 6.2 二次放置（脏方块覆盖）

```text
> fill 104 101 100 105 102 100 minecraft:redstone_block   → Successfully filled 4 block(s)
> setblock 104 103 104 minecraft:redstone_block            → Changed the block at 104, 103, 104
> setblock 105 100 105 minecraft:gold_block                → Changed the block at 105, 100, 105
> setblock 100 103 105 minecraft:gold_block                → Changed the block at 100, 103, 105
> setblock 104 107 104 minecraft:gold_block                → Changed the block at 104, 107, 104
> setblock 104 106 104 minecraft:sea_lantern               → Changed the block at 104, 106, 104
> place template abyss:probe_room 100 100 100
Loaded template "abyss:probe_room" at 100, 100, 100
```

复核（全部 `Test passed`）：
- 门口四格 `104 101 100`、`105 101 100`、`104 102 100`、`105 102 100` → `air`
- 室内 `104 103 104` → `air`
- 地板 `105 100 105`、西墙 `100 103 105`、天花 `104 107 104` → `stone_bricks`
- 灯 `104 106 104` → `lantern[hanging=true,waterlogged=false]`

全量比对（异地全新放置作参照）：

```text
> place template abyss:probe_room 150 100 150
Loaded template "abyss:probe_room" at 150, 100, 150
> execute if blocks 100 100 100 109 107 109 150 100 150 all
Test passed, count: 800
```

即二次放置后的 10×8×10 体积与全新模板放置的 800 格逐格一致。（注：1.20.1 该命令需显式写 `all`/`masked`；不写会被判为不完整命令。）

### 6.3 清理与停服

```text
> fill 100 100 100 109 107 109 minecraft:air      → Successfully filled 413 block(s)
> fill 150 100 150 159 107 159 minecraft:air      → Successfully filled 413 block(s)
> forceload remove 100 100 109 109 / 150 150 159 159 → Unmarked chunk ...
> execute if block {100 100 100, 109 107 109, 150 100 150, 159 107 159, 154 103 154} minecraft:air → Test passed（5 点）
> stop
Stopping the server
```

停服确认：日志出现 `All dimensions are saved`、`Thread RCON Listener stopped`；25567/25577 均无监听；`Get-Process java` 仅剩用户客户端 PID 5500；后台任务退出码 0。测试区域已恢复空气、forceload 已移除；探针世界数据包中保留 `probe_room.nbt`（下次可直接再测）。

## 7. 判据 → 实测 → 结论

| # | 判据 | 实测 | 结论 |
|---|---|---|---|
| 1 | 纯 Python 生成 1.20.1 `.nbt`，结构契约正确 | 生成 2210B gzip NBT；自检通过（DataVersion 3465、palette 3、blocks 800、逐格校验、字节确定性）；读取器可读原生 `level.dat` | PASS |
| 2 | 文件在数据包标准路径、`/place template abyss:probe_room` 可找到并加载 | `pack/data/abyss/structures/probe_room.nbt` 存在并同步到世界数据包；RCON 返回 `Loaded template "abyss:probe_room" at 100, 100, 100` | PASS |
| 3 | 放置后地板/墙/灯/门口空气/边界外空气 5 项符合预期 | 13 个 `execute if block` 抽查全部 `Test passed`（含灯 block state 精确匹配）；门口与室内预填 dirt 被空气覆盖 | PASS |
| 4 | 二次放置覆盖干净 | 6 类位置染脏后重放：门口/室内回空气，地板/墙/天花回石砖，灯状态还原；与异地新放 800 格全等（`Test passed, count: 800`） | PASS |
| 5 | 资源与收尾铁律 | 空闲 3979MB 启动、仅 1 个测试服、RCON `stop` 退出、端口释放、用户客户端存活 | PASS |
| — | （降级）`setblock`/`fill` 脚本 | 本轮不需要，未实施（见 §8） | 未验证 |

## 8. 降级方案（结构模板不可用时的退路）

若后续环境不允许结构文件/`/place template`，可由同一份「方块坐标 → 方块状态」数据直接生成 `.mcfunction`（探针房可这样写，原点记为 p）：

```mcfunction
fill p p p ~9 ~ ~9 minecraft:stone_bricks
fill p ~7 p ~9 ~7 ~9 minecraft:stone_bricks
# 四周墙同理用 fill，门洞与室内显式 fill air；灯用 setblock ~4 ~6 ~4 minecraft:lantern[hanging=true,waterlogged=false]
```

- 代价：命令条数/体积更大，生成与放置更慢；优点：不依赖数据包 `structures/` 目录与模板加载。M1 可保留同一 `Structure` 模型，同时输出 `.nbt` 与 `.mcfunction` 两种后端。
- 本轮未实现该退路（结构路线 PASS）。

## 9. 生成脚本用法

一条命令（仓库根）：

```powershell
python projects/bounty-abyss/tools/gen_structures.py
```

需要同步到探针世界数据包时：

```powershell
python projects/bounty-abyss/tools/gen_structures.py --sync .tools/probe-server/bounty-demo-v3-world-20261228/datapacks/bounty_abyss
```

- 默认输出目录：`projects/bounty-abyss/pack/data/abyss/structures/`（`--out` 可改）；`--sync` 会校验目标根含 `pack.mcmeta`，写入并再跑一次自检。
- 可复用 API：`Structure(size)`、`set_block(x, y, z, "stone_bricks" | "lantern", {"hanging": "true"})`、`to_nbt()` / `to_gzip()`；`read_nbt(data)` / `read_nbt_file(path)` 供后续 lint/回归复用。
- 当前仅注册 `probe_room`；V4 的正式房间模板可沿用 `build_probe_room()` 的写法扩展。

## 10. 遗留问题 / 对接 V4 注意

1. **`build.py` 会清空 `pack/`**：`write_pack` 先 `shutil.rmtree(out_dir)`（`projects/bounty-abyss/tools/build.py:2881-2886`）再写文本文件；下次运行 `build.py` 会删除 `pack/data/abyss/structures/probe_room.nbt`，且 `.nbt` 是二进制、现有 `Pack` 仅写文本。M1 必须把结构生成接入构建（或在 build 后调用 `gen_structures`，并让打包流程保留二进制）。本轮按约束未改 `build.py`。
2. **热加载未验证**：本轮是同步后重启服务端加载；运行中新增/替换结构文件后 `/reload` 是否被 `StructureManager` 立即感知未测。
3. **未覆盖的格式面**：`blocks[].nbt`（方块实体 NBT）、`entities` 非空、多 palette（`palettes`）、其他方块属性组合尚未实测，V4 用到时需加自检与实机抽查。
4. **探针世界状态**：`bounty-demo-v3-world-20261228` 已干净停服并保存；y=100 测试区与 y=150 参照区已清回空气，forceload 已清；数据包内保留探针模板。
5. 按任务要求未 commit/push，改动留给主会话统一提交；`git status` 中与本任务相关的未跟踪项为 `projects/bounty-abyss/tools/gen_structures.py`、`projects/bounty-abyss/pack/data/abyss/structures/`（其余 untracked 为其他并行任务产物，未触碰）。
