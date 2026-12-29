# 卷三 C2 · 九区 31 模板与三主题 + 三幕布局/forceload 清单

> 2026-12-29 · 第 7 轮并行线 B（headless）· worktree `D:\Workspace\Mcproj-c2` · 分支 `v4-c2-templates` · 基线 `04ebb75`
> 状态：**离线 PASS**（31 个规范模板、三主题、布局/forceload、测试与构建）；**实机未验证**（未启动 Minecraft 服务器；真实 `/place template`、开顶昼夜/天气、静水不流动、TPS ≥19.5、真人观感均未验）。
> 边界：未写主树（仅结果卡 `D:\Workspace\Mcproj\.tools\round-7\c2-result.md`）；未改 `make_slice.py` / `dist/**` / `test_slice.py` / README / 版本 README / 任务板 / daily / CI / `docs/design/**` / B10 文件；未 push。

## 0. 结论先行

1. **31 个规范模板已落地**：`abyss:zones/camp` 1 个 + `act{1,2,3}/<room>` 3×10 = 30 个，共 31 个 NBT（`pack/data/abyss/structures/zones/`）；旧 `abyss:rooms/*` 10 房原样保留为当前运行时/e2e 兼容层（旧常量/坐标未动）。
2. **三套主题与 C1 九区锚点尺寸落地**：第一幕 叠墙聚落（27×16×27 / 35×7×35 / 25×18×25）、第二幕 肋穹厅堂（21×18×41 / 31×13×31 / 31×11×31）、第三幕 白地碑林（41×5×41 / 35×14×35 / 37×7×37）；17 个开顶模板 + 14 个闭顶模板；每个模板带主题签名方块、门/出生点/触石/滑石/碑锚点契约、静态水源、可见光 BFS 自检。
3. **三幕布局与 forceload 清单离线闭环**：新增 `game.json["world"]["zones"]`，三幕在独立翼（x=2432 起，z=2432..2831）共存；31 个区块对齐房间、31 条 forceload 区块盒 = **200 区块**（营地 4 + 第一幕 60 + 第二幕 46 + 第三幕 90），与旧 `rooms/` 40 + arena 4 合计 **244 / 256 区块/维度**，无重叠、无重复区块。
4. **旧运行时零改动兼容**：旧 `ROOM_ORDER`/`GATES`/`ROOM_PILLARS`/`ROOM_SIZE`/`world.rooms`、`load` 的 11 条旧 forceload、`world/setup` 291 行 / 10 旧房 / 20 个 `ab_gate` marker、`run/start` / `run/next_act` 全部保持；新增 `world/zones_*` 7 个函数与入口未接入旧流程（`runtime_wired: false`），B2–B10 与旧 e2e 依赖不被破坏。
5. **验证**：`gen_world.py --check` → `10/10 rooms` + `31/31 zone templates` + `3/3 word-altar` + world config PASS；`build.py` → `956 functions / 75 predicates / 1083 build files`（磁盘数据包 1127 文件 = 1083 + 44 结构）；`test_gen_world.py` PASS；20 个离线测试文件全部 PASS；`lint_corpus` 1062 条 / pack 1405 组件 0 违规；`test_slice.py` 在当前 dist 下 PASS（pack 已领先切片 9，待主会话发切片 10）。
6. **未验证**：实机模板放置/函数加载/开顶天光/静水不流/TPS/三幕实机走通/真人试玩（见 §8）。

## 1. 依据来源与成功判据

### 1.1 依据来源

| 来源 | 采用内容 |
| --- | --- |
| `docs/plans/2026-12-28-v4-taskboard.md` 卷三 C2 / Gate | 「31 个模板与 3 套主题（营地 + 三幕 × 10 房）；forceload 与性能复测」；Gate「三幕可走通；TPS ≥19.5 实测；真人试玩 ≥3 局（做不到就写未验证）」 |
| `docs/design/2026-12-29-c1-nine-zones.md` §2.1 / §2.3 / §3–§5 / §7 | 九区名称与空间原型；每幕 10 模板 = `entrance/fork/combat_a/b/c/elite/rest/event/shop/boss`；31 = 营地 1 + 3×10；九区锚点尺寸与材料/光色；静水同层水源 + 封闭池岸；新模板须先定义尺寸/门位/出生点/光位/marker 契约 |
| `docs/design/2026-12-29-c1-nine-zones.md` §2.3 拍板 | 第一幕补位「叠墙井院」保留；幕名「肋穹厅堂」保留并走专名白名单；内部版 narrative 禁词表不作为强约束（本线不改 `textlint.py`/`lint_corpus.py`） |
| 现有 `tools/gen_world.py` / `tools/build.py` / `game.json` / 测试 | 旧十房 27×8×27 自检/写出/`--check`；`load` forceload；`world/setup` 放置与门 marker；`run/start` / `run/next_act` 的 `ab_act`；`test_build`/`test_slice`/B2–B10 测试与切片 9 契约 |
| 约束 | 不启服务器、不 push、不写主树（结果卡除外）、不新开子代理、75 分钟预算 |

### 1.2 成功判据（实现前写入结果卡）

| # | 判据 | 实测 → 结论 |
| --- | --- | --- |
| J1 | 31 个规范模板 = 营地 1 + 三幕×10；id/文件无缺无多 | `ZONE_TEMPLATES` 长度 31；`write_zones` 写 31 个 NBT；31 个唯一 hash → **PASS** |
| J2 | 三套主题 + C1 九区尺寸 + 开顶/闭顶结构差异 | 9 个不同区尺寸；17 开顶 / 14 闭顶；三套签名方块全部出现且互异 → **PASS** |
| J3 | 可玩契约（门 3×3 / 中心 / 8 出生点 / Boss / 触石 / 滑石 / 碑锚点）与旧常量不破坏 | 31 模板逐格自检 + 独立测试抽样；旧十房 10/10 自检 PASS、旧 `world/setup` 291 行 / 20 marker 不变 → **PASS** |
| J4 | 静水只在井院 + 停滞水域，`level=0`，下有支撑/四周无空气 | 6 个模板有水（act1 C ×3、act3 C ×3）；自检 380/379 水格全部静态；其余 25 模板 0 水 → **PASS** |
| J5 | 三幕布局与 forceload：区块对齐、无重叠、≤256、旧运行时/旧 e2e 兼容 | 31 房间、200 新区块 + 44 旧 = 244 ≤256；无重叠；旧流程零接线改动 → **PASS（离线）** |
| J6 | 确定性 + `--check` + 体积/耗时记录 | 同模板两次构建字节相同；`--check` 10/10 + 31/31 + 3/3 + world PASS；构建 16.4s / check 8.0s / 31 模板 1,018,753 B → **PASS** |
| J7 | 全量离线回归绿（旧测试不回归，`test_slice` 当前 dist 仍 PASS） | 20/20 测试文件 exit 0；`test_slice.py` PASS（pack 领先切片 9，shipped-vs-fresh 比较按既有逻辑跳过）→ **PASS** |
| J8 | 报告 + 本地 commit + git status 干净 | 本文 + worktree 分支本地 commit（不 push）→ **PASS** |
| J9 | 真实 TPS ≥19.5 / 三幕实机走通 / 真人试玩 | 未启动服务器 → **未验证**（§8 复测步骤） |

## 2. 实现口径与关键取舍

### 2.1 31 个规范模板 + 10 个旧兼容模板

- **规范模板（C2 交付，31 个）**：`structures/zones/camp.nbt` + `structures/zones/act{1,2,3}/{entrance,combat_a,rest,fork,combat_b,event,shop,combat_c,elite,boss}.nbt`。这正是任务要求与 C1 §2.3/§7 的「营地 1 + 三幕 × 10」。
- **兼容模板（旧运行时，10 个）**：`structures/rooms/*.nbt` 保持原样（27×8×27、旧主题、旧坐标/地标/B6 翻面格/B4 触石/B10 祭坛位置全部不动）。旧运行时的 10 = 营地 + 9 房，缺 `combat_c`，与「每幕 10 房」不同；C2 不改旧运行时，因此采用「31 个规范新模板 + 10 个旧兼容模板」双轨，而不是改写旧十房（会破坏 B2–B10 与现有 e2e 坐标契约）。
- 磁盘上共有 31（zones）+ 10（rooms）+ 3（word_altar）= **44 个结构 NBT**；`gen_world.py --check` 校验全部。

### 2.2 为什么新模板尺寸/协议不能直接替换旧十房

旧十房被 B2 碑林（营地 12 槽）、B4 触石/滑石（九房 36 触石 + 滑石 2×2）、B6 里侧翻面（1,372 格 + 72 保护格）、B10 奇遇房祭坛（(2057,252,1949.5)）、旧 e2e 的 10 房门坐标/marker/room center 强绑定。C1 九区尺寸最大 41×41、最高 18 格且含开顶/静水，不能在不改整套运行时/实机验证的情况下替换。因此本线保持旧运行时零改动，新模板提供完整可验证契约 + 未来迁移入口。

### 2.3 `game.json["world"]["zones"]` 只用 ASCII 键值的原因

`lint_corpus.py`（本线不可写）把 `game.json` 中任何未归档的 CJK 文本叶记为 `unclassified` 硬失败；加入中文区名/幕名/说明后出现 103 个 unclassified。为不动 `lint_corpus.py`、不改已有语料口径，`world.zones` 只存 ASCII key（`zone_key` / `theme_key` / `template` / 坐标数字）；C1 中文区名、幕名、标注留在 `gen_world.py` 的 `ZONE_ACT_NAMES` / `ZONE_ZONE_INFO` / `ZONE_ROOM_LABELS` 与本报告。`lint_corpus` 保持 1062 条 / 0 未分类 / 0 违规。

## 3. 三套主题与九区结构

| 主题 | 幕名（C1） | 主材/配色 | 灯光 | 三区主轮廓（尺寸） | 结构要点 |
| --- | --- | --- | --- | --- | --- |
| 营地 | 冷灰营地（共用） | 草方块、苔石、圆石、云杉/深色橡木、木栅/木桶/草垛 | 营火、萤石地灯、立灯 | 27×10×27 · 开顶 | 低石墙外庭、营火草垛、供给角、12 碑位深色碑座（碑锚点） |
| 第一幕 · 叠墙聚落 | 叠墙聚落 | 白陶瓦灰泥、圆石、氧化铜/切制铜、深色橡木/云杉；签名合计白陶瓦 10,893 / 圆石 3,629 / 氧化铜 2,818 / 深色橡木 1,485 | 菌光地灯/门灯、暖窗、吊灯/立灯（合计 shroomlight 166 + lantern 186） | 垂直聚落 27×16×27（闭顶）· 分叉走廊 35×7×35（闭顶）· 叠墙井院 25×18×25（开顶） | 东侧四层退台+外挂铜檐/木梯巷；低顶假门群+氧化铜门框+转角红石灯；四层环廊+天井+三座错高木桥+四角浅池（16 水格） |
| 第二幕 · 肋穹厅堂 | 肋穹厅堂 | 平滑石英、石英柱、磨制安山岩、石砖、方解石、氧化铜嵌条；签名合计平滑石英 20,970 / 石英柱 698 / 磨制安山岩 2,086 / 氧化铜 3,815 | 海晶灯冷光（269）+ 蜡烛暖点（136）；蓝白高窗玻璃 | 高耸厅堂 21×18×41（闭顶）· 圆形密室 31×13×31（闭顶）· 碗状空间 31×11×31（开顶） | 双排七柱+高窗+拱肋+侧阶；厚墙圆室（8 柱/8 壁龛/铜环）；九格深同心石阶碗场+铜环+碗沿灯柱 |
| 第三幕 · 白地碑林 | 白地碑林 | 方解石、白陶瓦、闪长岩、平滑石英、灰羊毛裂缝、白桦/橡木枯树、暗色錾制深板岩残碑；签名合计方解石 5,606 / 白陶瓦 3,574 / 錾制深板岩 380 | 海晶地灯（129）+ 少量立灯；开顶白日（无顶棚） | 龟裂白地 41×5×41（开顶）· 扭曲树林 35×14×35（开顶）· 停滞水域 37×7×37（开顶） | 龟裂白壳+半埋残碑+白壳测石；32 株同向斜生枯树（枝拱/根拱）+林中空地+残碑；四池双层静水（380/379 水格）+十字堤道+半没碑 |

### 3.1 模板/主题清单（31 个）

> 全部 `origin_y=251`、区块对齐；`open` = 开顶，`closed` = 闭顶；水格为完整模板水方块数。字节为 NBT gzip 大小。

| 模板（`abyss:zones/...`） | 区 / 房 | 尺寸 | 顶 | 原点 (x,z) | 区块 | NBT B | 水 | 布局 |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | --- |
| `camp` | 营地 | 27×10×27 | open | 2432, 2432 | 4 | 21,028 | 0 | 营地 |
| `act1/entrance` | 垂直聚落·入口 | 27×16×27 | closed | 2432, 2496 | 4 | 32,447 | 0 | 第一幕 |
| `act1/combat_a` | 垂直聚落·战斗A | 27×16×27 | closed | 2464, 2496 | 4 | 32,498 | 0 | 第一幕 |
| `act1/rest` | 垂直聚落·休整 | 27×16×27 | closed | 2496, 2496 | 4 | 32,481 | 0 | 第一幕 |
| `act1/fork` | 分叉走廊·岔路 | 35×7×35 | closed | 2528, 2496 | 9 | 24,603 | 0 | 第一幕 |
| `act1/combat_b` | 分叉走廊·战斗B | 35×7×35 | closed | 2576, 2496 | 9 | 24,632 | 0 | 第一幕 |
| `act1/event` | 分叉走廊·奇遇 | 35×7×35 | closed | 2432, 2544 | 9 | 24,584 | 0 | 第一幕 |
| `act1/shop` | 分叉走廊·商店 | 35×7×35 | closed | 2480, 2544 | 9 | 24,600 | 0 | 第一幕 |
| `act1/combat_c` | 叠墙井院·战斗C | 25×18×25 | open | 2528, 2544 | 4 | 31,134 | 16 | 第一幕 |
| `act1/elite` | 叠墙井院·精英 | 25×18×25 | open | 2560, 2544 | 4 | 31,138 | 16 | 第一幕 |
| `act1/boss` | 叠墙井院·Boss | 25×18×25 | open | 2592, 2544 | 4 | 31,072 | 16 | 第一幕 |
| `act2/entrance` | 高耸厅堂·入口 | 21×18×41 | closed | 2432, 2624 | 6 | 43,349 | 0 | 第二幕 |
| `act2/combat_a` | 高耸厅堂·战斗A | 21×18×41 | closed | 2464, 2624 | 6 | 43,358 | 0 | 第二幕 |
| `act2/rest` | 高耸厅堂·休整 | 21×18×41 | closed | 2496, 2624 | 6 | 43,363 | 0 | 第二幕 |
| `act2/fork` | 圆形密室·岔路 | 31×13×31 | closed | 2528, 2624 | 4 | 35,583 | 0 | 第二幕 |
| `act2/combat_b` | 圆形密室·战斗B | 31×13×31 | closed | 2560, 2624 | 4 | 35,540 | 0 | 第二幕 |
| `act2/event` | 圆形密室·奇遇 | 31×13×31 | closed | 2432, 2672 | 4 | 35,539 | 0 | 第二幕 |
| `act2/shop` | 圆形密室·商店 | 31×13×31 | closed | 2464, 2672 | 4 | 35,542 | 0 | 第二幕 |
| `act2/combat_c` | 碗状空间·战斗C | 31×11×31 | open | 2496, 2672 | 4 | 31,563 | 0 | 第二幕 |
| `act2/elite` | 碗状空间·精英 | 31×11×31 | open | 2528, 2672 | 4 | 31,593 | 0 | 第二幕 |
| `act2/boss` | 碗状空间·Boss | 31×11×31 | open | 2560, 2672 | 4 | 31,591 | 0 | 第二幕 |
| `act3/entrance` | 龟裂白地·入口 | 41×5×41 | open | 2432, 2736 | 9 | 24,128 | 0 | 第三幕 |
| `act3/combat_a` | 龟裂白地·战斗A | 41×5×41 | open | 2480, 2736 | 9 | 24,108 | 0 | 第三幕 |
| `act3/rest` | 龟裂白地·休整 | 41×5×41 | open | 2528, 2736 | 9 | 24,063 | 0 | 第三幕 |
| `act3/fork` | 扭曲树林·岔路 | 35×14×35 | open | 2576, 2736 | 9 | 46,168 | 0 | 第三幕 |
| `act3/combat_b` | 扭曲树林·战斗B | 35×14×35 | open | 2624, 2736 | 9 | 46,656 | 0 | 第三幕 |
| `act3/event` | 扭曲树林·奇遇 | 35×14×35 | open | 2432, 2784 | 9 | 46,414 | 0 | 第三幕 |
| `act3/shop` | 扭曲树林·商店 | 35×14×35 | open | 2480, 2784 | 9 | 46,583 | 0 | 第三幕 |
| `act3/combat_c` | 停滞水域·战斗C | 37×7×37 | open | 2528, 2784 | 9 | 27,803 | 380 | 第三幕 |
| `act3/elite` | 停滞水域·精英 | 37×7×37 | open | 2576, 2784 | 9 | 27,831 | 380 | 第三幕 |
| `act3/boss` | 停滞水域·Boss | 37×7×37 | open | 2624, 2784 | 9 | 27,761 | 379 | 第三幕 |

体积：31 模板合计 **1,018,753 B**（营地 21,028 + 第一幕 289,189 + 第二幕 367,021 + 第三幕 341,515）；旧十房 163,773 B；B10 三块 986 B。总非空气格 134,117；每模板 `palette` 13–27 种（营地 27，第三幕白地 13 最少）；内部装饰占比 0.6%–69.0%（圆室厚壁 69% 最高）。定位校验：31 个 hash 互异；`verify_zone_template` 全部 0 problem。

### 3.2 每模板可玩/自检契约

- **门**：按旧语义（营地仅 s，Boss 仅 s，岔路 n/e/s/w，其余 n/s）；边界处 3 宽 × 3 高铁栅栏开口 + 两侧门框 + 门楣灯（`chiseled_deepslate` 等）；内部 3 宽走廊 y=1..2 清空。
- **中心/出生点/Boss**：中心 3×3 y=1..2 空气；8 个出生点 = 中心 ±3 网格（与旧十房相同的相对偏移），每点 y=1..3 + 四邻 y=1..2 空气；Boss 出生点 = 中心 z+7、y=1，Boss 房额外 3×3×3 口袋空气。
- **触石/滑石/碑锚点**（局部坐标，保留为空气/约定地面，未来运行时可放置）：
  - 触石 4 角 `m/l/s/r`：中心 ±d 对角，`d` 按区：营地 9 / 垂直聚落 9 / 分叉走廊 13 / 叠墙井院 8 / 高耸厅堂 6 / 圆形密室 7 / 碗状空间 4 / 龟裂白地 16 / 扭曲树林 13 / 停滞水域 14；脚下 y=0 嵌主题光源。
  - 滑石 2×2：`x=center_x-2..-1, z=center_z+6..+7`，地面为 `mossy_stone_bricks`（与旧滑石同块），上方 y=1..2 空气。
  - 碑锚点：营地 12 个（沿用旧营地 12 槽的 x,z：北 4 / 西 4 / 东 4，深色碑座地面）；其余模板 1 个 `(center_x+d-2, center_z-d)`；锚点上方 y=1..2 空气，脚下 y=0 主题光源。
- **光源**：仅可见方块（`shroomlight` / `sea_lantern` / `glowstone` / `lantern` / `candle` / `redstone_lamp[lit=true]` / `campfire[lit=true]` 等），无 `light`、无刷怪笼、无 1.21 方块；新增 1.20.1 方块均在 `ALLOWED_BLOCKS`（`calcite`/`diorite`/`white_terracotta`/`smooth_quartz`/`quartz_block`/`quartz_pillar`/`polished_andesite`/`birch_log`/`stripped_birch_log`/`white_stained_glass`/`light_blue_stained_glass`/`gray_wool`/`light_gray_wool`/`snow_block`/`ice`/`smooth_stone`/`water`）。
- **静态水**：仅 6 个模板（第一幕 C 三房、第三幕 C 三房）；全部 `water[level=0]`；每格下方非空气、水平四邻非空气（水/池岸/残碑）；第一幕井院四角 2×2 浅池（16 水格），第三幕四池各 7×7×2 双层水（战斗C/精英 380 水格，Boss 西南池多一块半没碑 379 水格）。
- **光照 BFS**：全体积空气 block-light BFS；全部 reserved/playable 格 ≥2、中心 ≥8（实测 `light_min=6..9`、`centre_light=14`）；支持规则（悬灯/立灯/蜡烛/营火/栅栏连接态）同旧校验。
- **形状**：闭顶模板检查顶棚/屋顶两层无空气；开顶模板检查顶层中心空气且顶层空气 ≥ 50%（实测 17 个开顶：营地、井院 3、碗场 3、第三幕 10）。

## 4. 三幕共存/切换、布局与 forceload

### 4.1 物理布局（三幕共存、独立翼、与旧十房零重叠）

```text
旧区域（不动）: x 1856..2123, z 1888..2107（rooms/ 十房 + arena 1984..2015）
新区域 zones : x 2432..2671（最宽第三幕 15 区块=240 格）
  camp       : z 2432..2463   (4 chunks)
  act1 叠墙聚落: z 2496..2591   (2 行 × 5 房, 60 chunks)
  act2 肋穹厅堂: z 2624..2703   (2 行 × 5 房, 46 chunks)
  act3 白地碑林: z 2736..2831   (2 行 × 5 房, 90 chunks)
```

- 每幕 2 行 × 5 房，行内按区块宽度紧密排布、行高取该行最大区块深度；所有原点 x/z 16 对齐、y=251 与旧 `floor_y` 一致。
- 31 个房间块无 3D 重叠；与旧 10 房无重叠；31 个 forceload 区块盒两两不重复。
- `game.json["world"]["zones"]` 存每房 `origin/size/template/zone_key/theme_key/open_top/gates/center/spawn_points/boss_spawn/touchstones/slipstone/stele_anchors/chunks/forceload`，幕级存 `key/color/forceload_chunks/rooms`，顶层存 `forceload_regions`（31 条）、`themes`、`legacy_compat`、`staging`。

### 4.2 forceload 清单与块数

| 范围 | 区块数 | 说明 |
| --- | ---: | --- |
| 营地 `zones/camp` | 4 | 2×2 区块 |
| 第一幕 act1（10 房） | 60 | 6×(2×2) + 4×(3×3) |
| 第二幕 act2（10 房） | 46 | 3×(2×3) + 7×(2×2) |
| 第三幕 act3（10 房） | 90 | 10×(3×3) |
| **新 zones 合计** | **200** | 31 个房间区块盒（`world/zones_forceload` 31 条 `forceload add`） |
| 旧 `rooms/` 十房 | 40 | 旧 `load` 已有 10 条 |
| 竞技场 arena | 4 | 旧 `load` 1 条 |
| **旧 + 新合计** | **244 / 256** | 1.20.1 每维度 forceload 上限 256；余量 12 区块 |

- `load` 仍只 forceload 旧 44 块（arena + 10 旧房，11 行）——旧流程零额外负担；新展示区由 `function abyss:world/zones_forceload` 单独加 200 块（手动/迁移时调用），或 `world/zones_setup` 先调用它。
- 离线估算：新区域 200 区块已加载即 244/256；若未来迁移三幕运行时，建议按幕只加载当前幕（旧 44 + 单幕最多 90 = 134 区块）并卸载其余，见 `staging.runtime_wired=false`。

### 4.3 新增函数与切换方案

`build.py` 新增 7 个函数（不计结构）：

| 函数 | 作用 |
| --- | --- |
| `world/zones_forceload` | 31 条 `forceload add`（31 个区块盒，合计 200 区块） |
| `world/zones_setup` | 调 forceload → 清旧 `ab_zone_gate` → 在 31 个原点 `place template abyss:zones/...` → 64 个门 marker（`Tags:["ab_zone_gate"]`；1 营地 + 每幕 21 门） |
| `world/zones_act/1` `2` `3` | 只放置对应幕的 10 个模板（按幕切换/重放用） |
| `world/zones_sync_act` | 按 `#run ab_act` 分派到 `world/zones_act/1..3` |
| `world/zones_cleanup` | 清 64 个 `ab_zone_gate` + 31 条 `forceload remove` |

**共存/切换方案**：

- **空间共存**：三幕各自独立翼，全部 31 个模板可同时由 `world/zones_setup` 放置；`ab_act` 只决定逻辑幕/当前所在翼，不需要重建其他幕。
- **按幕切换（预留）**：`ab_act=1/2/3` 与三幕一一对应；`world/zones_sync_act` 已实现 `ab_act` 分派入口，未来迁移时在 `run/start` 设 `ab_act=1` 后调用它，在 `run/next_act` 的 `ab_act += 1` 后调用它；`world/zones_act/N` 只重放当前幕 10 模板，保留其他幕方块不动。
- **旧 `run/start` / `ab_act` 现状**：旧运行时仍走 `rooms/` 十房（`ab_act` 只驱动 `spawn/a{act}s{stage}` / Boss / BGM / 文案），本线**故意未把** `zones_*` 接入 `run/start` 或 `run/next_act`，避免在未实机验证的情况下改变旧 e2e 时序/坐标/门 marker；`world.zones.runtime_wired=false`、`staging.run_start_hook="not_wired"`。三幕真实房间传送、出生点/Boss 点/触石/滑石/碑/祭坛/翻面迁移到 zones 属于 C3/C6 与后续实机任务（§8）。

## 5. 兼容策略（旧十房、旧测试、旧 e2e、B10）

| 项 | 结果 |
| --- | --- |
| 旧常量 | `ROOM_ORDER` 10、`GATES` 10 键、`ROOM_PILLARS`、`ROOM_SIZE=(27,8,27)`、`world.rooms` 10 原点全部未动（`test_e2e_v4.py` AST/布局断言仍 PASS） |
| 旧模板 | `structures/rooms/*.nbt` 10 个字节未变；`verify_room` 10/10 PASS；`test_flip_ingame` 重算 9 房翻面格仍 PASS |
| `load` / `world/setup` | `load` 仍 11 条旧 forceload；`world/setup` 仍 291 行 / 10 旧房 / 20 个 `ab_gate` marker；无 `abyss:zones/` 引用 |
| `run/start` / `run/next_act` | 未改；B4/B5/B8/B9/B10 的接线断言全部 PASS；B10 `word_altar/apply` 仍在 `run/start` |
| 旧 e2e | 旧坐标、门 marker、触石/滑石/碑/祭坛/翻面坐标完全不变；`test_e2e_v4` 196 PASS、`test_e2e_b8 --final` 280 PASS、`test_e2e_b4` 178 / `b5` 215 PASS |
| 测试计数同步 | 7 个新函数使构建文件 `949→956`、`1076→1083`；`tests/test_presence_ingame.py`、`test_word_altar_ingame.py`、`test_verb_ingame.py`、`test_flip_ingame.py`、`test_lint_corpus.py` 的硬编码计数同步 +7，并保留说明；未放宽断言 |
| `test_slice.py` / 切片 | 未改 `make_slice.py`/`dist/**`/`test_slice.py`；当前 `pack` 有 1127 文件（旧 1089 = 1076 构建文件 + 10 旧房 + 3 一寸；新增 31 zones + 7 函数 = 1127），fresh 切片 1130 条目（+README/manifest/resourcepack），已领先 dist 切片 9（1092 条目 / 1,290,664 B）；`test_slice.py` 按既有「pack 领先则延后 shipped-vs-fresh」逻辑 PASS；**需主会话发切片 10** |
| B10 投词祭坛 | `word_altar` 配置/33 函数/3 个 5×3×3 结构/读碑掉词/祭坛链路未动；`test_word_altar_ingame.py` 452 PASS；`gen_world --check` 3/3 一寸结构 PASS |
| `lint_corpus` | 未改 `lint_corpus.py`；新增模板/函数无文本；`world.zones` 改 ASCII 键后 1062 条（碑 87 / 叙事 755 / 界面 220）/ 0 违规 / 0 未分类 / pack 1405 组件 |

## 6. 验证结果（判据 → 实测 → 结论）

| 项 | 实测 | 结论 |
| --- | --- | --- |
| 31 模板生成/自检 | `test_gen_world.py`：31/31 `verify_zone_template` 0 problem；31 个唯一 hash；`write_zones` 写 31 个 NBT，重复构建字节一致；`test_gen_world.py` 全 PASS | **PASS** |
| 主题/尺寸 | 9 个 C1 尺寸、17 开顶 / 14 闭顶、3 套签名方块集合互异且全覆盖；尺寸/主题/开顶测试断言 0 错 | **PASS** |
| 静水 | 6 模板有水（380/380/379 × act3 C；16 × act1 C）；全部 source `level=0`、下有支撑、四周无空气；负向破坏水池被自检捕获 | **PASS（离线）** |
| 布局/forceload | 31 房 chunk-aligned、无重叠；200 zone chunks + 44 legacy = 244/256；`forceload_regions` 31 条与房间盒一致；game.json 与生成器逐字段一致；负向移位被拒 | **PASS（离线）** |
| `gen_world.py --check` | `10/10 rooms OK` + `31/31 zone templates OK` + `3/3 word-altar templates OK` + `WORLD-CONFIG ... 200+44=244/256 PASS`；exit 0；耗时 **8.0s**（另一次冷跑 19.3s） | **PASS** |
| 完整构建 | `python -X utf8 projects/bounty-abyss/tools/build.py`：exit 0；`functions=956 predicates=75 rooms=10 zones=31 files=1083`；耗时 **16.4s**（另一次冷跑 37.6s；含 31 模板两遍确定性校验） | **PASS** |
| 数据包体积 | 磁盘 `pack/` 1127 文件 / **3,341,044 B**；31 个 zones NBT **1,018,753 B**；旧十房 163,773 B；B10 三块 986 B；`game.json` 172,206 B（+4,629 行 zones 区块） | 已记录 |
| 全量离线测试 | **20/20 测试文件 exit 0**：`test_build` PASS（956/75/1083）；`test_gen_world` PASS；`test_slice` PASS；`test_lint_corpus` 178 PASS；`test_presence_ingame` 239；`test_word_altar_ingame` 452；`test_verb_ingame` 118；`test_confirm_ingame` 183；`test_flip_ingame` 101；`test_echo_ingame` 149；`test_stele_ingame` 456；`test_stele_echo` 645；`test_stele` 282；`test_stele_pool` 9/9；`test_verb_texts` 2104/2104；`test_resources` PASS；`test_e2e_v4` 196 PASS；`test_e2e_b4` 178 PASS；`test_e2e_b5` 215 PASS；`test_e2e_b8 --final` 280 PASS | **PASS** |
| `test_slice.py` | 当前 dist 切片 9 未动；fresh pack 1130 条目 / 1,538,282 B（dist 1,092 条目 / 1,290,664 B），按既有前向逻辑跳过 shipped-vs-fresh，PASS | **PASS（待切片 10）** |
| 真实 TPS / 实机 | 未启服务器 | **未验证** |

**测试环境说明**：worktree 不含被 `.gitignore` 忽略的本地依赖/证据：`tools/bot-e2e/node_modules`、`.tools/probe-server`、`tests/evidence/b4-e2e-server.log`、`b5-e2e-server.log`、`b5-e2e-fail1-server.log`。为在 worktree 完整复跑，从主树只读链接/复制了这些**忽略项**（未写主树、未提交、不改变 git status）；未链接时 `test_e2e_b4`/`b5`/`e2e_v4` 因缺少这些环境文件失败（与本次改动无关）。主树正常环境走 `.tools/round-6/run_suite.py` 即可。

## 7. 复现命令

```powershell
Set-Location D:\Workspace\Mcproj-c2
$env:PYTHONUTF8='1'; $env:PYTHONIOENCODING='utf-8'
# 构建（重建 pack：10 旧房 + 31 zones + 3 一寸结构 + 函数/数据；确定性）
python -X utf8 projects\bounty-abyss\tools\build.py
# 校验全部结构 + world 布局/forceload 配置
python -X utf8 projects\bounty-abyss\tools\gen_world.py --check
# 新 C2 测试（31 模板/主题/水/布局/forceload/接线/CLI/负向）
python -X utf8 projects\bounty-abyss\tests\test_gen_world.py
# 关键回归
python -X utf8 projects\bounty-abyss\tests\test_build.py
python -X utf8 projects\bounty-abyss\tests\test_lint_corpus.py
python -X utf8 projects\bounty-abyss\tests\test_slice.py
```

复现 `--check` 预期尾部：`CHECK: 10/10 rooms OK` / `CHECK: 31/31 zone templates OK` / `CHECK: 3/3 word-altar templates OK` / `WORLD-CONFIG: 10 legacy rooms + 31 zones chunk-aligned, no overlap, forceload 200+44=244/256 chunks PASS`。

## 8. 未验证项与复测步骤（留给主会话/后线）

### 8.1 未验证（必须如实标注）

1. **实机模板与函数**：31 个新 NBT 的真实 `/place template`（尺寸最大 41×5×41、最高 18 格）、1.20.1 block state 兼容（`water[level=0]`、玻璃、蜡烛、栈板等）、7 个新函数在 `/reload` 时 0 解析错误、64 个 `ab_zone_gate` marker 实体生成。
2. **开顶与天气**：营地/井院/碗场/第三幕 17 个开顶模板在白天/夜晚/雨天/雷暴下的实际天光、怪物生成与视觉观感（离线只验 block-light，不验天空光）。
3. **静水**：实机放置后水源不流动、池岸密封、半没碑外观、水下光感。
4. **性能/TPS**：真实 `/forceload` 200 区块（与旧 44 合计 244/256）在 `-Xmx1G` 探针服上的 TPS ≥19.5、MSPT、内存、`Can't keep up` 日志；本线未启动服务器，**未验证**。
5. **三幕实机走通**：`run/start` / `ab_act` 尚未迁移到 zones；三幕实际房间切换、出生/Boss/触石/滑石/碑/敌人生成锚点在 zones 中的落位与战斗手感、Boss 三阶段与真人试玩。
6. **视觉验收**：三主题配色/建筑锚点是否达 C1 的设计意图（离线只按结构与签名方块验证，未截图、未真人看）。

### 8.2 复测步骤（建议主会话/后线执行）

1. 构建/部署：`python -X utf8 projects\bounty-abyss\tools\build.py`，把 `pack/` 同步到探针服 `datapacks/bounty_abyss`；按既有红线确认无其它 java/客户端，再以 `-Xmx1G` 启动 1.20.1 探针服（同时最多 1 个测试服）。
2. 加载与静态区：`/reload`，检查日志 0 个 `Failed to load function`；执行 `function abyss:world/zones_forceload` → `/forceload query` 应增加 200 区块（与旧 44 合计 244）；再执行 `function abyss:world/zones_setup`，日志/实体计数应为 31 次 `place template` 成功、64 个 `ab_zone_gate` marker、无区块/结构报错。
3. 视觉/物理抽查：传送到每幕 1 个代表房（如 act1/entrance、act2/fork、act3/combat_c）看退台/圆室/枯林/静水/开顶天光；等待白天/夜晚/雨天各 1 次；确认 4 池静水不流动、无方块更新泄漏。
4. 性能：空载与 244 区块 forceload + 玩家位于 zones 时分别记录 `tick` / TPS（至少 60s 采样），目标 **≥19.5**、日志无 `Can't keep up`；另测仅当前幕加载（旧 44 + 单幕 ≤90 = ≤134 区块）作对比。
5. 迁移后（C3/C6）：在 `run/start` 设 `ab_act=1` 后调 `world/zones_sync_act`，`run/next_act` 的 `ab_act+=1` 后调 `world/zones_sync_act`；按 `world.zones.acts.N.rooms` 的 `center`/`gates`/`spawn_points`/`boss_spawn`/`touchstones`/`slipstone`/`stele_anchors` 重建 room/enter、类刷怪与触石/滑石/碑/祭坛/翻面；冒烟后跑全量 e2e。
6. 切片：主会话确认后发 **切片 10**（当前 fresh pack 1127 文件 / 1,538,282 B fresh slice 1130 条目，已领先 dist 切片 9）；本线不写 `dist/**`/`make_slice.py`/`test_slice.py`。

## 9. 改动面（worktree 分支）

- 改：`projects/bounty-abyss/tools/gen_world.py`（+C2 31 模板/三主题/布局/校验/写出/`--check`/world config；旧十房代码未改）、`tools/build.py`（+`build_world_zones` 7 个 `world/zones_*` 函数、`write_pack` 写 zones、构建摘要）、`game.json`（+`world.zones`，ASCII 键；+4,629 行，旧字段未动）。
- 新增：`pack/data/abyss/structures/zones/**`（31 NBT）、`pack/data/abyss/functions/world/zones_*`（7 函数）；`tests/test_gen_world.py`；本报告。
- 同步测试计数 +7：`tests/test_verb_ingame.py`、`test_presence_ingame.py`、`test_word_altar_ingame.py`、`test_flip_ingame.py`、`test_lint_corpus.py`（仅 949→956 / 1076→1083，断言未放宽）。
- 未改：`make_slice.py`、`dist/**`、`test_slice.py`、README、版本 README、任务板、daily、CI、`.github/**`、`docs/design/**`、`lint_corpus.py`、`textlint.py`、B10 其他文件、旧 `rooms/*.nbt`、旧 `world/setup`/`load`/`run/start`。
