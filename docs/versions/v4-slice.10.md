# V4 切片 10 · 九区模板（4.0.0-slice.10）

> 状态：**B10 实机验收通过（`e2e_b10.py` 89 PASS / 0 FAIL），并修复成功投词后追加空手提示的缺陷（`test_word_altar_ingame.py` 453 PASS）；卷三 C2 九区 31 模板 + 三主题 + 三幕布局/forceload 离线闭环（`test_gen_world.py` PASS、`gen_world --check` 10/10 + 31/31 + 3/3 + 244/256）；全量离线回归绿 + 切片 10 包重建一致**；**C2 实机全部未验证**（真实 `/place template`、开顶昼夜/天气、静水不流、TPS ≥19.5、三幕实机走通、真人试玩）；B10 的真人右键手感、真实战斗刻碑后读碑、桥/水/路观感、多人、整服重启仍未验；`e2e_v4` 在 B10 合入后复跑 **2/2 通关**（144.6 s / 72.9 s，样本仅 2 次）；B8 647 项、B9 48 项实机记录沿用。
> 日期：2026-12-29（Asia/Shanghai）· Minecraft Java 1.20.1 · 数据包 `pack_format 15`
> 基线：`v4.0.0-slice.9`（`04ebb75`，B10 投词祭坛）→ 本切片 · 目标：**B10 实机验收修复 + 卷三 C2 九区模板/三主题/布局**
> 依据：[C2 研究记录](../research/2026-12-29-c2-nine-zone-templates.md)；[B10 实机 E2E 报告](../research/2026-12-29-b10-word-altar-e2e.md)；[V4 任务板](../plans/2026-12-28-v4-taskboard.md)；[C1 九区设计稿](../design/2026-12-29-c1-nine-zones.md)；[C3 内容/游侠设计稿](../design/2026-12-29-c3-content-archer.md) 与 [C4 系统设计稿](../design/2026-12-29-c4-systems.md)（C3/C4 只随仓、不实装）；[切片 9 文档](v4-slice.9.md)

## 1. 相比切片 9 的增量

| 项 | 切片 9 | 切片 10 |
|---|---|---|
| B10 投词祭坛 | 离线 452 PASS；实机全部未验证 | 实机 `e2e_b10.py` **89 PASS / 0 FAIL / 89 项**（修复后复跑）；修复成功投词后多余空手提示（`word_altar/offer` 先 `empty` 后 `offer_word`）；`test_word_altar_ingame.py` **453 PASS**（+顺序回归断言） |
| 卷三 C2 | 仅 C0/C1 设计稿 | **31 个规范模板 + 三主题 + 三幕独立翼布局 + 31 条 forceload 区块盒（200 区块）**；`world/zones_*` 7 个入口；`runtime_wired=false`，旧十房运行时/坐标/`load`/`world/setup`/`run/start` 零改动 |
| 结构 NBT | 10 rooms + 3 word_altar = 13 | **+31 zones = 44 个**（`pack/data/abyss/structures/`，合计 1,183,512 B）；31 模板 1,018,753 B |
| 函数 / 构建 | 949 函数 / 75 谓词 / 1,076 构建文件 | **956 函数 / 75 谓词 / 1,083 构建文件**（+7 `world/zones_*`）；磁盘数据包 1,127 文件 = 1,083 + 44 结构 |
| 世界配置 | `world.rooms` 十房 | 新增 `game.json["world"]["zones"]`（三幕翼区、31 条 forceload、主题、`legacy_compat`、`staging`；仅 ASCII 键；+4,629 行） |
| 文案 | 1,062 条（87 / 755 / 220）+ 1,405 组件 | 不变：**1,062 条（碑文 87 / 叙事 755 / 界面 220）+ 1,405 组件，0 违规 / 0 未分类**；`world.zones` 不新增 CJK 文本 |
| 离线测试 | 452 + 全量绿 | 新增 `test_gen_world.py`；`test_word_altar_ingame.py` 453；计数同步 +7（`test_presence_ingame` 239、`test_confirm_ingame` 183、`test_flip_ingame` 101、`test_verb_ingame` 118、`test_lint_corpus` 178 等）；20/20 离线测试文件 PASS |
| 实机 | B10 未验；`e2e_v4` 3+3 轮 7/7 通关 | **B10 89 PASS / 0 FAIL**；`e2e_v4` B10 合入后复跑 2/2 通关（144.6 s / 72.9 s，覆盖事件 + 商店 + 购买）；**C2 未验证**；B8 647 / B9 48 沿用 |
| 切片包 | 1,092 条目 / 1,290,664 B | **1,130 条目 / 1,540,649 B**（sha256 `144a75de3049e26a1f96f66ae485b1b5f43794a7223a246aa3ed98ff233bd69e`；README 更新为切片 10） |
| CI | slice.9 | 切片步骤切到 **slice.10**；新增 `test_gen_world.py`；仍全离线 |
| 文档 | `v4-slice.9.md`；C0/C1 设计 | +`v4-slice.10.md`；+C2 研究报告、B10 E2E 报告；+C3/C4 设计稿（只随仓） |

## 2. B10 投词祭坛实机验收与修复

**一句话**：切片 9 的 B10 在真实探针服里跑通了读碑掉词、祭坛投词、长出桥/水/路、重复投、`apply` 复原与 `/reload` 持久；首轮抓到一个游戏内同步顺序缺陷——每次成功投词后多播一条空手提示，修复后复跑 89/89。

### 2.1 E2E 结果（`tools/e2e_b10.py`，新增）

- 环境：探针服 Fabric 1.20.1 + Fabric API 0.92.13 + Carpet 1.4.112（端口 25567 / RCON 25577，`-Xmx1G`），真实 mineflayer 4.39.1 bot + RCON 采集；部署主树 `pack/`；脚本跑完把主树 pack 恢复回探针世界；收尾 `stop` 并释放端口。
- 修复后复跑（2026-12-29 18:23–18:25，exit=0）：**89 PASS / 0 FAIL / 89 项**。首轮（18:15）：**77 PASS / 12 FAIL**，12 项 FAIL 全是同一个 `empty` 文案缺陷（§2.2）。
- 分组：环境/其他 4；A 静态/部署一致性 13；B 读碑掉词 4；C `/reload` 与新局持久 3；D 祭坛投词 + 结构 42；E 真实右键 6；F 空手/无祭坛 7；G `apply` 静默复原 8；H 清场/日志 2。
- 关键实测：
  - `ab_altar_int` 恰好 1 个 @ `(2057.0, 252.0, 1949.5)`，`width:1.8f` / `height:2.8f` / `response:1b`；`interaction` 总数 49（12 碑 + 36 触石 + 1 祭坛）。
  - 读碑：空手首读顺序 题名 → 掉字 → 正文（`@s ab_waltar` 置位、`#wornK=1`）；再读 `worn`、持字读新碑 `full` 且不磨损、空槽无提示不磨损；`/reload` 后持字/磨损保留；下一局 `run/start`（含 `run/reset_scores`）后仍持字。
  - 11 词逐一投词：`字/遇/遗→bridge`、`去/竟/歇→water`、`章/取/物/伏/刃→road` 全部正确；首次长出 45/45 格与 `gen_world` 模板一致（含栅栏连接态、水 `level=0` + 池外两侧 air 无溢流）；重复投只消耗 + `already`，先挖洞再投不重铺。
  - 真实右键：`use_entity` mouse=2（带命中点）不触发、mouse=0 立即触发（与 B4 观察一致）；连续两次右键（遇 / 遗）验证 `altar_offer` → `offer_adv` → `offer` 与进度撤销重臂；无祭坛时右键无回执、`/trigger ab_altar set 1` 仍可投（设计边界：触发入口不按距离/实体门控）。
  - `run/start` 的 `word_altar/apply`：`fill` 清空三地块后开新局，`#raised_*` 保留、三块 45 格结构静默复原、无播报、祭坛 interaction 重建。
  - 服务端日志：`Failed to load function` / `Failed to execute function` / `Unknown function` / `Unknown or incomplete command` / `Couldn't load` / `Error executing` / `Parsing error` / `Exception` / `ERROR` 全 0；WARN 8 行；`Can't keep up` 1 次（启动/传送瞬时，不计入）。
- 证据：`tests/evidence/b10-e2e-{playthrough.txt,rcon.jsonl,bot.jsonl,server.log}`；B10 合入后 `e2e_v4` 复跑证据 `b10-e2e-v4-*`；完整报告见 [`docs/research/2026-12-29-b10-word-altar-e2e.md`](../research/2026-12-29-b10-word-altar-e2e.md)。

### 2.2 缺陷与修复：成功投词后多余的「空手」提示

- **现象**：每次成功投词，聊天里在主回执之后多出一条 `祭坛上没有字可收。先去碑林读一块碑。`；11 个词 + 无祭坛时再投，12/12 次复现；`/trigger` 与真实右键两入口都复现（两入口同落 `word_altar/offer`）。
- **根因**（MC 函数同步顺序求值）：修复前 `word_altar/offer.mcfunction` 先执行 `execute if score @s ab_waltar matches 1..11 run function abyss:word_altar/offer_word`，`offer_word → offer/<effect>` 末尾 `scoreboard players set @s ab_waltar 0` 消耗持字；控制返回 `offer` 后第二行 `execute unless score @s ab_waltar matches 1..11 run function abyss:word_altar/empty` 重新求值，此时 `@s=0` 命中 `empty`。离线 452 项只检查生成文本与模型，未覆盖游戏内同步顺序，故未拦住。
- **修复**（`d7b259c`）：`tools/word_altar_ingame.py::_offer_lines` 两行改为先判空手、后判持字（`execute unless score @s ab_waltar matches 1..11 run function abyss:word_altar/empty` 在前、`.../offer_word` 在后）；`tests/test_word_altar_ingame.py` 增顺序回归断言（空手行索引 < 持字行索引）；`build.py` 重建 `pack/.../word_altar/offer.mcfunction`。
- **结果**：`test_word_altar_ingame.py` **453 PASS / 0 FAIL**；修复后实机复跑 12 项缺陷检查（D2/D9/D15/D18/D23/D30/D33/D36/D39/E3/E6/F7）全部 PASS，其余状态（`@s ab_waltar=0`、`#raised_*`、结构、主回执）本来就正确。
- **行为契约（修复后）**：持字投词只输出主回执（首次 `raised` 或重复 `already`）；空手/非法持字才输出 `empty`；无论首次还是重复，投完都消耗持字。

### 2.3 B10 合入后 `e2e_v4` 复跑（2 attempts）

- 命令：`python -X utf8 projects/bounty-abyss/tools/e2e_v4.py --attempts 2 --username B10V4Bot --evidence-prefix b10-e2e-v4`（18:16–18:20）。
- 结果：**`RESULT: PASS`**；`coverage: PASS`；6 项检查全 True（`goal_reached`、`goal_act2_title`、`boss_node`、`event_node`、`shop_node`、`shop_purchase_or_insufficient`）。
  - attempt 1（route-prefer=event）：`outcome=goal`，144.6 s，事件识别「篝火休息」，`shop_bought=0`。
  - attempt 2（route-prefer=shop）：`outcome=goal`，72.9 s，`shop_bought=1`。
- 服务端日志：`Failed-to-load functions: 0`、`ERROR lines: 0`、`WARN lines: 6`；`Can't keep up` 1 次（瞬时，驱动记 WARN）；`clean_stop=True`、`exit=0`、`ports_released=True`。
- 口径：样本仅 2 次，不宣称稳定性外推；与切片 9 的 3+3 轮（7/7 通关、均轮 258.9 s）分开记录。证据 `b10-e2e-v4-*`。

## 3. 卷三 C2 · 九区 31 模板与三主题

**一句话**：三幕各有一套主题与 10 个规范模板，加营地共 31 个；它们被放进独立翼区、用 31 条 forceload 区块盒加载，入口函数已编译，但**不接入旧运行时**——旧十房照常跑，等 C3/C6 与实机验证后再迁移。

### 3.1 31 模板与三主题

- 规范模板：`abyss:zones/camp`（1）+ `abyss:zones/act{1,2,3}/{entrance,combat_a,rest,fork,combat_b,event,shop,combat_c,elite,boss}`（3×10）= **31 个 NBT**，位于 `pack/data/abyss/structures/zones/`。旧 `abyss:rooms/*` 10 房原样保留为当前运行时/e2e 兼容层。
- 三主题（C1 九区锚点尺寸与材料/光色）：

| 主题 | 幕名 | 主材/光色 | 三区主轮廓（尺寸） | 结构要点 |
|---|---|---|---|---|
| 营地（共用） | 冷灰营地 | 草方块、苔石、圆石、云杉/深色橡木、木栅/木桶/草垛；营火、萤石地灯、立灯 | 27×10×27 · 开顶 | 低石墙外庭、营火草垛、供给角、12 碑位深色碑座 |
| 第一幕 · 叠墙聚落 | 叠墙聚落 | 白陶瓦、圆石、氧化铜/切制铜、深色橡木/云杉；菌光/门灯/暖窗/吊灯/立灯 | 垂直聚落 27×16×27（闭顶）· 分叉走廊 35×7×35（闭顶）· 叠墙井院 25×18×25（开顶） | 四层退台 + 外挂铜檐/木梯巷；低顶假门群 + 氧化铜门框 + 转角红石灯；四层环廊 + 天井 + 三座错高木桥 + 四角浅池（16 水格） |
| 第二幕 · 肋穹厅堂 | 肋穹厅堂 | 平滑石英、石英柱、磨制安山岩、石砖、方解石、氧化铜嵌条；海晶灯冷光 + 蜡烛暖点 + 蓝白高窗 | 高耸厅堂 21×18×41（闭顶）· 圆形密室 31×13×31（闭顶）· 碗状空间 31×11×31（开顶） | 双排七柱 + 高窗 + 拱肋 + 侧阶；厚墙圆室（8 柱/8 壁龛/铜环）；九格深同心石阶碗场 + 铜环 + 碗沿灯柱 |
| 第三幕 · 白地碑林 | 白地碑林 | 方解石、白陶瓦、闪长岩、平滑石英、灰羊毛裂缝、白桦/橡木枯树、錾制深板岩残碑；海晶地灯 + 少量立灯；开顶白日 | 龟裂白地 41×5×41（开顶）· 扭曲树林 35×14×35（开顶）· 停滞水域 37×7×37（开顶） | 龟裂白壳 + 半埋残碑 + 白壳测石；32 株同向斜生枯树 + 林中空地 + 残碑；四池双层静水 + 十字堤道 + 半没碑 |

- 31 模板 = **17 开顶 + 14 闭顶**；**6 个模板有水**（第一幕井院 3 房各 16 水格；第三幕停滞水域 3 房 380 / 380 / 379 水格），全部 `water[level=0]` 静水，每格下有支撑、水平四邻无空气；其余 25 模板 0 水。
- 可玩/自检契约：门（3 宽 × 3 高铁栅栏开口 + 两侧门框 + 门楣灯，旧语义 n/s/n/e/s/w）、中心 3×3、8 出生点（中心 ±3 网格）、Boss 点（中心 z+7）、触石四角 `m/l/s/r`、滑石 2×2、碑锚点（营地 12 槽沿用旧营地 x,z；其余模板 1 个）；营地 12 碑位；可见光 BFS（中心 ≥8、实测 `light_min=6..9`、`centre_light=14`）；每模板 `verify_zone_template` 0 problem、31 个 hash 互异、重复构建字节一致。
- 体积：31 模板 **1,018,753 B**（营地 21,028；第一幕 289,189；第二幕 367,021；第三幕 341,515）；旧十房 163,773 B；B10 三块 986 B；总非空气格 134,117；每模板 palette 13–27 种。`--check` 耗时 8.0 s（本机另一次冷跑 19.3 s），`build.py` 16.4 s。
- C1 中文区名/幕名留在 `gen_world.py` 的 `ZONE_ACT_NAMES` / `ZONE_ZONE_INFO` / `ZONE_ROOM_LABELS` 与研究报告里；`game.json["world"]["zones"]` 只存 ASCII 键（`zone_key` / `theme_key` / `template` / 坐标数字）——`lint_corpus.py` 对未归档 CJK 文本叶硬失败，这样不动语料口径，保持 1,062 条 / 0 未分类。

### 3.2 三幕布局与 forceload

- 旧区（不动）：`x 1856..2123, z 1888..2107`（`rooms/` 十房 + arena 1984..2015）。
- 新区（zones）：`x 2432..2671, z 2432..2831`；每幕 2 行 × 5 房，原点 x/z 16 对齐、y=251：
  - `camp`：z 2432..2463（4 区块，2×2）
  - 第一幕 叠墙聚落：z 2496..2591（60 区块 = 6×4 + 4×9）
  - 第二幕 肋穹厅堂：z 2624..2703（46 区块 = 3×6 + 7×4）
  - 第三幕 白地碑林：z 2736..2831（90 区块 = 10×9）
- 31 个区块对齐房间、31 条 forceload 区块盒（`world.zones.forceload_regions`）= **200 区块**；与旧 `rooms/` 40 + arena 4 = 44 合计 **244 / 256 区块/维度**（余 12），无重叠、无重复区块；负向移位/重叠被 `test_gen_world.py` 拒绝。
- `game.json["world"]["zones"]` 每房存 `origin/size/template/zone_key/theme_key/open_top/gates/center/spawn_points/boss_spawn/touchstones/slipstone/stele_anchors/chunks/forceload`，幕级存 `key/color/forceload_chunks/rooms`，顶层存 `forceload_regions`（31 条）、`themes`、`legacy_compat`、`staging`。
- `load` 仍只 forceload 旧 44 块（arena + 10 旧房，11 行）——旧流程零额外负担；新区由 `world/zones_forceload` 单独加 200 块，或 `world/zones_setup` 先调用。
- 离线估算：若未来迁移三幕运行时，可按幕只加载当前幕（旧 44 + 单幕最多 90 = 134 区块）并卸载其余，降低 forceload/TPS 压力；详见 `staging.runtime_wired=false`。

### 3.3 `world/zones_*` 入口与运行时边界

`build.py` 新增 7 个函数（不计结构）：

| 函数 | 作用 |
|---|---|
| `world/zones_forceload` | 31 条 `forceload add`（31 个区块盒，合计 200 区块） |
| `world/zones_setup` | 调 forceload → 清旧 `ab_zone_gate` → 在 31 个原点 `place template abyss:zones/...` → 64 个门 marker（`Tags:["ab_zone_gate"]`；营地 1 + 每幕 21 门） |
| `world/zones_act/1` `2` `3` | 只放置对应幕的 10 个模板（按幕切换/重放用） |
| `world/zones_sync_act` | 按 `#run ab_act` 分派到 `world/zones_act/1..3` |
| `world/zones_cleanup` | 清 64 个 `ab_zone_gate` + 31 条 `forceload remove` |

- **未接线**：`world.zones.runtime_wired=false`、`staging.run_start_hook="not_wired"`；`run/start` / `run/next_act` / `load` / `world/setup` 零改动；`world/setup` 仍 291 行 / 10 旧房 / 20 个 `ab_gate` marker；`run/start` 的 `word_altar/apply` 不动；B2–B10 与旧 e2e 的接线断言全部 PASS。
- **预留迁移**：`ab_act=1/2/3` 与三幕一一对应；未来在 `run/start` 设 `ab_act=1` 后调 `world/zones_sync_act`，在 `run/next_act` 的 `ab_act += 1` 后调用；`world/zones_act/N` 只重放当前幕 10 模板，保留其他幕方块不动。三幕真实房间传送、出生点/Boss/触石/滑石/碑/祭坛/翻面迁移到 zones 属于 C3/C6 与后续实机任务。
- **旧十房为什么不动**：旧十房被 B2 碑林（营地 12 槽）、B4 触石/滑石（36 触石 + 2×2 滑石）、B6 里侧翻面（1,372 格 + 72 保护格）、B10 祭坛 `(2057,252,1949.5)` 与旧 e2e 坐标/marker 强绑定；C1 九区尺寸最大 41×41、最高 18 格且含开顶/静水，不能在不改整套运行时与实机验证的情况下替换。因此采用「31 个规范新模板 + 10 个旧兼容模板」双轨，而不是改写旧十房。

### 3.4 兼容策略

- 旧常量 `ROOM_ORDER` 10、`GATES` 10 键、`ROOM_PILLARS`、`ROOM_SIZE=(27,8,27)`、`world.rooms` 10 原点未动；`structures/rooms/*.nbt` 10 个字节未变；`test_e2e_v4.py` 的 AST/布局断言、`test_flip_ingame` 翻面格重算、B4/B5/B8/B9/B10 接线断言全部 PASS。
- 7 个新函数使构建文件 949→956、1,076→1,083；`test_presence_ingame.py`、`test_word_altar_ingame.py`、`test_verb_ingame.py`、`test_flip_ingame.py`、`test_lint_corpus.py` 的硬编码计数 +7 并保留说明，未放宽断言。B10 顺序回归修复另使 `test_word_altar_ingame.py` 452→453。
- 磁盘结构 44 个（31 zones + 10 rooms + 3 word_altar）；`gen_world --check` 全部校验；`test_gen_world.py` 覆盖模板/主题/水/布局/forceload/接线/CLI/负向。

### 3.5 设计稿 C3/C4（只随仓，不实装）

- `docs/design/2026-12-29-c3-content-archer.md`：卷三 C3 内容 / 游侠 / Boss 三阶段设计稿（`c6ab66e`）。
- `docs/design/2026-12-29-c4-systems.md`：图鉴 / 解锁树 / 每日深渊 / HUD 设计稿（`c6ab66e`）。
- 两者仅文档，不改代码、pack、测试与切片包内容（除文档本身随仓）；C5（美术与声场）、C6（测试）未开始。

## 4. 切片 10 包实测

- `python -X utf8 projects/bounty-abyss/tools/make_slice.py` → `projects/bounty-abyss/dist/bounty-abyss-v4.0.0-slice.10.zip`：
  - **1,130 条目**：datapack 1,127 + resourcepack 1 + README 1 + manifest 1
  - zip 文件 **1,540,649 B**，sha256 `144a75de3049e26a1f96f66ae485b1b5f43794a7223a246aa3ed98ff233bd69e`
  - manifest 内容字节：datapack **3,341,139 B** + readme **40,148 B** + resourcepack **707,984 B** = total **4,089,271 B**（不含 manifest；manifest 自身 932 B）
  - README 40,148 B，sha256 `899309a95ad00f86b705276ad5c7065143013270ae277c7008023d54069ed329`
  - datapack 1,127 文件 = 956 函数 + 75 谓词 + 49 进度 + 2 标签 + 1 `pack.mcmeta` + 10 rooms + 31 zones + 3 word_altar（构建报告 `files=1,083` 不含 44 个结构）；磁盘 `pack/` 1,127 文件 / 3,341,139 B
- `test_slice.py`：**PASS**（两次新构建字节一致、dist 切片 10 与重建字节一致、manifest 计数/摘要一致、切片 1–9 zip 未被改动、README 198 项必须字符串全中）。Windows 上要求字节一致；Linux 仅允许 NBT gzip 流差异。`dist-check/` 下另跑了一次 `make_slice.py --out dist-check/...`，字节与 dist 一致。

## 5. 验证状态

| 判据 | 实测 | 结论 |
|---|---|---|
| 离线构建 + 计数 | `build.py`：`functions=956 predicates=75 rooms=10 zones=31 files=1083`；pack 无 diff；`test_build.py` PASS；磁盘数据包 1,127 文件 / 3,341,139 B；结构 44 个 / 1,183,512 B | **PASS** |
| C2 模板 / 主题 / 静水（离线） | `test_gen_world.py` **PASS**（31 模板 = 营地 1 + 3×10；31 个唯一 hash；17 开顶 / 14 闭顶；9 个尺寸；三套签名方块互异；6 个水模板 380/380/379 + 16 水格全部 `level=0`、下有支撑、四周无空气；`write_zones` 重复构建字节一致；负向破坏水池被捕获） | **PASS** |
| C2 布局 / forceload（离线） | `gen_world --check`：10/10 rooms + **31/31 zone templates** + 3/3 word-altar + `forceload 200+44=244/256 chunks PASS`；`test_gen_world.py` 覆盖 31 房 chunk-aligned、无重叠、`forceload_regions` 31 条、`game.json` 与生成器逐字段一致、旧 `world/setup` 291 行/20 marker 未变、`run/start`/`run/next_act` 不调 zones、`runtime_wired=false` | **PASS（离线）** |
| C2 接线兼容（离线） | 旧十房 `rooms/*.nbt` 字节未变；旧 `load` 11 条 forceload；`test_e2e_v4` 196 PASS、`test_e2e_b4` 178、`test_e2e_b5` 215、`test_e2e_b8 --final` 280；B2–B10 接线断言全 PASS | **PASS** |
| B10 实机 | `e2e_b10.py` **89 PASS / 0 FAIL / 89 项**（修复后复跑，exit=0）：读碑掉词/磨损/full、持久、11 词映射、首次长出 45/45 格、重复投不重铺、真实右键、无祭坛行为、`apply` 静默复原、日志 0 错误；首轮 77/12（同一缺陷） | **PASS** |
| B10 离线 | `test_word_altar_ingame.py` **453 PASS / 0 FAIL**（含 `offer` 顺序回归断言：空手行 < 持字行）；`word_altar/offer.mcfunction` 已重建 | **PASS** |
| 语料 lint | `[OK] texts=1062 (stele=87 narrative=755 ui=220) violations=0 unclassified=0 problems=0 pack_components=1405`；`test_lint_corpus.py` **178 PASS** | **PASS** |
| 全量离线回归 | 20/20 测试文件 PASS：`test_build`、`test_gen_world`、`test_resources`（20 条目/10 图标/6 事件）、`test_stele` 282、`test_stele_pool` 9/9、`test_stele_ingame` 456、`test_stele_echo` 645、`test_echo_ingame` 149、`test_verb_texts` 2,104/2,104、`test_verb_ingame` 118、`test_confirm_ingame` 183、`test_flip_ingame` 101、`test_presence_ingame` 239、`test_word_altar_ingame` 453、`test_lint_corpus` 178、`test_e2e_b8 --final` 280、`test_e2e_b4` 178、`test_e2e_b5` 215、`test_e2e_v4` 196、`test_slice` PASS | **PASS** |
| `e2e_v4` B10 合入后复跑 | 2 attempts 均 `outcome=goal`（144.6 s / 72.9 s）；`coverage: PASS`；6 项检查全 True；日志 0 函数错误 / 0 ERROR；`clean_stop=True`；证据 `b10-e2e-v4-*` | **PASS（样本 2 次）** |
| 切片 10 包 | **1,130 条目 / 1,540,649 B**，sha256 `144a75de3049e26a1f96f66ae485b1b5f43794a7223a246aa3ed98ff233bd69e`；`test_slice.py` PASS；切片 1–9 zip 未改动；`package.py --out dist-check/bounty-abyss-datapack.zip` → 1,127 文件 | **PASS** |
| 实机：C2 九区 31 模板 / 三主题 | 未跑：真实 `/place template`（31 个 NBT，最大 41×5×41、最高 18 格）、1.20.1 block state 兼容、7 函数 `/reload` 0 解析错误、64 个 `ab_zone_gate` marker 生成、开顶昼夜/天气/刷怪/视觉、静水不流、TPS ≥19.5 与 `Can't keep up`、三幕实机走通、真人试玩 ≥3 局 | **未验证** |
| 实机：B10 剩余项 | 真人鼠标右键手感与命中箱观感、真实战斗/终局刻碑后读碑（E2E 用 RCON 置 `#stK` 模拟）、桥/水/路肉眼外观与水面 tick、多人（`#worn*`/`#raised_*` 全局共享）、整服重启持久、mouse=2 不触发原因 | **未验证** |
| 实机：B8 / B9 / B2–B5 | B8 `e2e_b8.py` **647 PASS / 0 FAIL**（切片 9 前，B2–B5 回归 91/106/89/105）；B9 `e2e_b9.py` **48 PASS**（切片 8）；本切片未重跑 | **PASS（沿用）** |
| 真人观感 / 真人流程 | 未做（C2 九区观感与三幕走通、真人试玩 ≥3 局；B10 真人右键祭坛/读碑掉词链路；`[ 安抚 ]` / `[ 摆脱 ]`；桥/水/路外观与手感；第三幕分支） | **未验证** |
| 卷三 C3 / C4 | C3 内容/游侠/Boss 三阶段、C4 图鉴/解锁树/每日深渊/HUD 仅设计稿随仓（`c6ab66e`）；未实装 | **设计稿随仓，未实装** |

## 6. 改动面

- **B10 实机验收与修复**（`d7b259c`，18:34）：`tools/word_altar_ingame.py`（`_offer_lines` 顺序：先 `empty` 后 `offer_word`）、`tests/test_word_altar_ingame.py`（+顺序回归断言，452→453）、`pack/data/abyss/functions/word_altar/offer.mcfunction`（重建）；新增 `tools/e2e_b10.py`、`tests/evidence/b10-e2e-*`（含 `b10-e2e-v4-*` 复跑证据）、`docs/research/2026-12-29-b10-word-altar-e2e.md`。
- **卷三 C2**（`843c3f6`，`a3a00e0` 合入，18:32–18:34）：`tools/gen_world.py`（+31 模板 / 三主题 / 布局 / 校验 / 写出 / `--check` / world config；旧十房代码未改）、`tools/build.py`（+`build_world_zones` 7 个 `world/zones_*` 函数、`write_pack` 写 zones、构建摘要）、`game.json`（+`world.zones`，ASCII 键；+4,629 行，旧字段未动）；新增 `pack/data/abyss/structures/zones/**`（31 NBT）、`pack/data/abyss/functions/world/zones_*`（7 函数）、`tests/test_gen_world.py`、`docs/research/2026-12-29-c2-nine-zone-templates.md`；同步计数 +7：`tests/test_verb_ingame.py`、`test_presence_ingame.py`、`test_word_altar_ingame.py`、`test_flip_ingame.py`、`test_lint_corpus.py`（949→956 / 1,076→1,083，断言未放宽）。
- **设计稿**（`c6ab66e`，18:37）：`docs/design/2026-12-29-c3-content-archer.md`、`docs/design/2026-12-29-c4-systems.md`；只随仓，不改代码/pack/测试。
- **本切片发布**：`projects/bounty-abyss/tools/make_slice.py`（slice.10 常量 + README 模板：B10 修复/89 项 + C2 说明 + 限制 + 版本说明路径）、`projects/bounty-abyss/tests/test_slice.py`（slice.10 契约常量 + C2/B10 断言补齐，未放宽断言）、`.github/workflows/ci.yml`（slice.10 + `test_gen_world.py` + B10/C2 说明注释）、根 `README.md`（预览版本/发布包/版本记录/切片 10 验收段/待办/研究索引）、`projects/bounty-abyss/README.md`（切片 10 试玩、C2/B10 说明、验证状态、限制、目录）、`docs/versions/README.md`（最新切片行）、`docs/versions/v4-slice.10.md`（本文）、`projects/bounty-abyss/dist/bounty-abyss-v4.0.0-slice.10.zip`。
- **未改（本切片发布）**：`docs/research/*` 正文（B10/C2 报告保持原样）、`docs/design/*`、`docs/plans/`、`daily/`、`docs/logs/`、旧十房 `rooms/*.nbt`、旧 `load` / `world/setup` / `run/start`、`lint_corpus.py` / `textlint.py`、切片 1–9 zip。前序提交（第 7 轮过程记录）另改过 `daily/2026-12-29.md` 与 `docs/plans/2026-12-28-v4-taskboard.md`，本发布未改；切片 10 回填由主会话完成。

## 7. 复现

```powershell
Set-Location D:\Workspace\Mcproj
$env:PYTHONUTF8='1'; $env:PYTHONIOENCODING='utf-8'
python -X utf8 projects\bounty-abyss\tools\build.py
python -X utf8 projects\bounty-abyss\tools\gen_world.py --check
python -X utf8 projects\bounty-abyss\tools\lint_corpus.py --quiet
python -X utf8 projects\bounty-abyss\tests\test_gen_world.py
python -X utf8 projects\bounty-abyss\tests\test_build.py
python -X utf8 projects\bounty-abyss\tests\test_word_altar_ingame.py
python -X utf8 projects\bounty-abyss\tests\test_lint_corpus.py
python -X utf8 projects\bounty-abyss\tools\make_slice.py
python -X utf8 projects\bounty-abyss\tests\test_slice.py
# 实机（需探针服 + 真实 mineflayer + RCON）：
# B10：python -X utf8 projects\bounty-abyss\tools\e2e_b10.py
# B10 合入后 e2e_v4 复跑：python -X utf8 projects\bounty-abyss\tools\e2e_v4.py --attempts 2 --username B10V4Bot --evidence-prefix b10-e2e-v4
# C2 九区实机（未做）：见 docs/research/2026-12-29-c2-nine-zone-templates.md §8.2
```

## 8. 未验证 / 限制

- **C2 实机全部未验证**：真实 `/place template`（31 个新 NBT，含 41×5×41 与 18 格高）与 1.20.1 block state 兼容（`water[level=0]`、玻璃、蜡烛、栈板等）；7 个 `world/zones_*` 函数在 `/reload` 时 0 解析错误；64 个 `ab_zone_gate` marker 生成；17 个开顶模板在白天/夜晚/雨天/雷暴下的实际天光、怪物生成与观感（离线只验 block-light）；6 个水模板放置后水源不流动、池岸密封、半没碑外观、水下光感；真实 `/forceload` 244/256 区块（200 新 + 44 旧）在 `-Xmx1G` 探针服上的 TPS ≥19.5、MSPT、内存与 `Can't keep up`；三幕实机走通（`run/start`/`ab_act` 尚未迁移到 zones，三幕房间切换、出生/Boss/触石/滑石/碑/敌人生成锚点在 zones 中的落位与战斗手感、Boss 三阶段与真人试玩）；三主题视觉验收（未截图、未真人看）。
- **C2 运行时边界**：`runtime_wired=false`、`staging.run_start_hook="not_wired"`；7 个 `zones_*` 入口已编译但未接入 `run/start` / `run/next_act`；旧十房仍在跑，`ab_act` 目前只驱动旧运行时；`world/zones_setup` 一次放 31 模板 + 64 marker 需实机验证时序/区块加载；按幕只加载当前翼（旧 44 + 单幕 ≤90 = ≤134）仅为离线建议，未实现。
- **B10 剩余未验**：真人客户端鼠标右键祭坛的手感与命中箱观感（anchor 为估算）；真实战斗/终局刻碑后再读碑（E2E 用 RCON 直接置 `#stK ab_stele` 模拟，未重绘碑文 `text_display`）；桥/水/路在真实客户端里的肉眼外观与水持续 tick；多人并发（`#worn*` / `#raised_*` 全局共享，按设计未隔离）；整服重启（停服→再启动）后的持久（已验 `/reload` 与下一局 `run/start` 两条路径）；`use_entity` mouse=2 不触发的原因未深究（mouse=0 已实测可用）。
- **投词祭坛边界**：每种效果只长一寸（`#raised_*` 幂等），重复投同类只消耗字并回执；`/trigger ab_altar set 1` 不按距离门控（任意位置可投）；磨损只体现在读碑聊天（`worn` / `full`），世界内碑文 `text_display` 不会缺字。
- **`e2e_v4`**：B10 合入后仅 2 次样本（2/2 通关），不宣称稳定性外推；切片 9 的 3+3 轮（7/7、均轮 258.9 s）是 B10 合入前的独立口径；真实客户端画面/听感未验。
- **卷三 / 旧内容**：旧十房仍只有第一幕在跑；无游侠；C3（内容/游侠/Boss 三阶段）、C4（图鉴/解锁树/每日深渊/HUD）仅设计稿；C5 美术与声场、C6 测试未开始；B8/B9 实机记录沿用、本切片未重跑；真人清晰流程与 `[ 安抚 ]` / `[ 摆脱 ]` 等仍未真人验收。

## 9. 发布产物

- `dist/bounty-abyss-v4.0.0-slice.10.zip`：**1,130 条目**，**1,540,649 B**，sha256 `144a75de3049e26a1f96f66ae485b1b5f43794a7223a246aa3ed98ff233bd69e`
- `docs/versions/v4-slice.10.md`（本文）
- git tag `v4.0.0-slice.10`（由主会话复核后提交并打标签）
- 切片 1–9 的 zip 保留在 `projects/bounty-abyss/dist/`，不再单独发 tag；切片 9 文档见 [v4-slice.9.md](v4-slice.9.md)
