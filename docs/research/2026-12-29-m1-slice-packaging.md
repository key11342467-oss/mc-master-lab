# 2026-12-29 · M1-6 离线打包：V4 切片 1（v4.0.0-slice.1）

> 任务来源：`docs/plans/2026-12-28-v4-taskboard.md` M1-6「切片发布」的**离线打包部分**（子代理派单）。
> 范围：切片 zip + 玩家安装说明 + 离线自测 + 本报告 + 版本草稿。**实机验收、截图、TPS、tag/push 留给主会话。**
> 红线遵守：未启动任何 Java 服务端（用户客户端在跑）；未 commit / push；未改 `build.py`、`game.json`、`pack/`、`tests/test_build.py` 与既有发布 zip；只新增文件。

## 1. 依据来源与成功判据

**依据**

- `docs/plans/2026-12-28-v4-taskboard.md`：M1 各行状态、红线、子代理硬规则（≤15 行结论 + 证据路径；不 commit/push）。
- `docs/research/2026-12-29-m1-assets.md`：资源包 20 个 pack 文件 / zip 707,984 B、sha256 `7b66d3a7…`；部署位置 `<world>/resources.zip`。
- `docs/research/2026-12-29-m1-world-rooms.md`、`2026-12-29-m1-room-switching.md`：10 间房、房间原点/网格、门触发器、岔路流程。
- `projects/bounty-abyss/tools/package.py`：既有 V3 发布包的确定性 zip 做法（作为 M1-6 打包基线）。
- `projects/bounty-abyss/game.json`（`version 3.0.0` / `release V3` / `pack_format 15`）、`pack/`（逐条核对 README 的运行事实）。
- 顶层 `README.md` 安装节、`docs/versions/v3.md`（发布文档体例）。

**成功判据**

| # | 判据 |
|---|---|
| C1 | 确定性：同一输入两次独立构建字节一致、sha256 相同；落盘 zip == 新构建 |
| C2 | 内容完整：`datapack/` 条目数 == `pack/` 文件数（697，含 `pack.mcmeta`）且逐字节一致；`resourcepack/` == 源 zip（707,984 B / 20 条）；README、manifest 齐 |
| C3 | ZIP 元数据固定：`date_time`、`external_attr 0644`、`create_system 3`、deflate，均与构建时间/机器无关 |
| C4 | 安装说明与 `pack/` 运行事实一致（路径、触发器、操作、流程、限制）；不写未验证的"已生效" |
| C5 | `python projects/bounty-abyss/tests/test_slice.py` → `RESULT: PASS`；既有离线测试不回归 |
| C6 | 不越界：既有 dist v1/v2/v3 zip 哈希不变；不启动服务端；不 commit/push |

## 2. 设计决策

### 2.1 归档结构（固定顺序）

`README.md` → `slice-manifest.json` → `datapack/<pack 相对路径>`（按 posix 相对路径排序，697 条）→ `resourcepack/BountyAbyssResources.zip`。`datapack/` 内**不**再套一层 `datapack/`，也不打嵌套 zip；条目顺序固定后"同输入同字节"才可复现。

### 2.2 确定性 zip（沿用 `package.py` 同族做法）

`ZipInfo` 固定 `date_time=(2026, 12, 29, 0, 0, 0)`、`external_attr=0o644 << 16`、`create_system=3`、`compress_type=ZIP_DEFLATED`；不写注释、不写额外字段；先写 `.tmp` 再 `os.replace`。两次独立构建字节一致（实测 sha256 相同）。

### 2.3 README 措辞：房间是"首次开始挑战时"放置，不是"首次加载"

任务描述写"电脑首次加载会自动放置房间"；核对 `pack/` 后实际是：`world/setup` 只由 `run/start` 触发（`execute in minecraft:overworld run function abyss:world/setup`），`load` 只做 forceload；`world/setup` 先清旧 `ab_gate` 标记，再 `place template` 10 间房并 `summon` 20 个门标记（33 行，幂等）。因此 README 写的是 **"首次开始挑战时，游戏会自动放置 10 间房间，请稍等 2-3 秒"**，并提示放置期间不要传送/重登。`test_slice.py` 专门断言"首次开始挑战时"与"自动放置 10 间房间"字样存在。

### 2.4 操作说明逐条核对（只写 `pack/` 里为真的）

- 攻击：左键（`player/attack` 链）；主动技能：**右键「余震符文」（钓鱼竿）**——`ab_use = minecraft.used:minecraft.fishing_rod`，**不是潜行、也不需要双击潜行**；基础 4 伤 / 4 格 / 5 秒，可升至 10 伤 / 6 格 / 3 秒。
- 开始/重开：`/trigger ab_start set 1` 或聊天按钮；进行中 `lobby/start_request` 会拒绝，必须先 `/trigger ab_abandon set 1`（README 明写）。
- 走门：清场后 `walk_prompt` 显示「前路已开」+ 去向；`room/gate_tick` 检查玩家周围 1.8 格内的 `tag=ab_gate` 标记 → `room/travel` → `room/enter/<ab_next>`；岔路大厅先三选一（`ab_pick1..3` 或聊天按钮）再走进**任意**一道铁栅门（目标由 `ab_next` 决定，与踩哪道门无关）。
- 其余：`ab_shop1..3`（盲盒 18 / 残页 12 / 药膏 10，各限购 1 次）、`ab_leave`（仅商店阶段）、`ab_reroll`（5 金，幸运硬币 -2）、`ab_buy`（首领后秘卷界面，20 金回 8 血，每幕一次）、`ab_deck`、`ab_help`。
- 加载消息：`load.mcfunction` 的 `say` 实际为 `悬赏深渊 · Bounty Abyss V3 loaded. Use /trigger ab_help set 1`（切片沿用 V3 规则与数据版本号，包内仍是 V3；外层 zip/文档标 V4 切片 1）。README 直接引用该原文并解释"V3"的来源；测试断言 README 包含 `load.mcfunction` 的实际 `say` 文本。

### 2.5 覆盖保护与"只写新文件"

- 默认 `--out` 固定为 `dist/bounty-abyss-v4.0.0-slice.1.zip`；**不扫描、不删除** dist 下其它 zip。`--out` 为目录、等于资源包源、或落在 `--pack` 内时直接报错（避免污染数据包）。缺 `--pack` / 缺 `--resourcepack` / 资源包损坏（非 zip、空 zip、CRC 错）→ 非零退出 + `ERROR:` 指路，不产出半成品。
- 自测在临时目录构建，不写 dist；并对比构建前后 `dist/*.zip` 中 v1/v2/v3 的哈希。

### 2.6 `slice-manifest.json` 契约

键：`slice`、`version`、`name`、`base`（取 `game.json` 的 `release` / `version` / `pack_format`）、`counts`、`bytes`、`sha256`、`digest_rule`。

- `sha256.contents` = 按归档顺序对"除 `slice-manifest.json` 自身以外的全部条目"做 `sha256(arcname + "\0" + file_sha256 + "\n")`；`bytes.total` 同范围。manifest 无法包含自身哈希，规则写进 `digest_rule`，测试按文档独立重算。
- 另给 `sha256.datapack` / `sha256.resourcepack` / `sha256.readme` 与分项计数/字节，便于定位差异。

### 2.7 资源包原样嵌入

不重建、不重压缩资源包；直接把 `assets/resourcepack/BountyAbyssResources.zip`（707,984 B，20 条，M1-3 产物）作为 `resourcepack/BountyAbyssResources.zip` 写入；测试校验外层条目与源文件逐字节一致，并解内层 zip 验证 `testzip` 与 20 条 / `pack.mcmeta`。

## 3. 判据 → 实测 → 结论

| 判据 | 实测 | 结论 |
|---|---|---|
| C1 确定性 | `make_slice.py --out` 到两个临时目录，两次均为 1,034,094 B、sha256 `c9682006…4e8f`；落盘 zip 与新建字节一致 | PASS |
| C2 内容完整 | 700 条 = 697 datapack + 1 资源包 + README + manifest；datapack 697 条 == `pack` 文件数（615 `.mcfunction` + 71 `.json` + 10 `.nbt` + 1 `.mcmeta`），全部逐字节一致；资源包 707,984 B / 20 条；`testzip()` 外层与内层均为 `None`；无重复条目、无 `datapack/datapack/`、无嵌套 zip | PASS |
| C3 固定元数据 | 700/700 条目 `date_time=(2026,12,29,0,0,0)`、`0644`、deflate、`create_system=3` | PASS |
| C4 说明准确 | README 6,633 B；断言 43 个关键串 + 实际 `say` 加载消息 + "首次开始挑战时/自动放置 10 间房间" + LF 换行；操作/触发器/流程与 `pack/` 逐条核对 | PASS |
| C5 自测 | `tests/test_slice.py` → **54 PASS / 0 FAIL**（`RESULT: PASS`）；含 manifest 独立重算、失败路径、`--out` 防污染、自定义 mini 切片 | PASS |
| C5 既有回归 | `test_build.py` 277 PASS / 0 FAIL（`BUILD: 615 functions, 69 predicates, 687 files`）；`test_resources.py` 39 PASS；`gen_world.py --check` `10/10 rooms OK`（16,234–16,499 B，字节 == 新建 + self-check） | PASS |
| C6 不越界 | v1 `95,855 B / bad26355…`、v2 `173,416 B / 5a2fb674…`、v3 `249,868 B / 460ed1e8…` 构建前后哈希不变；`git diff --stat` 为空（无已跟踪文件改动）；未启动 Java；未 commit/push | PASS |
| 游戏内安装与表现 | 用户客户端占用，按红线未启动服务端；未在游戏内验证 | **未验证** |
| 真人试玩时长 / TPS / 截图 | 未做 | **未验证** / 留给主会话 |
| tag / push | 未做（留给主会话） | 未做 |

证据文件：[m1-slice-offline.txt](../../projects/bounty-abyss/tests/evidence/m1-slice-offline.txt)（390 行；370 PASS / 0 FAIL；含 `make_slice` 输出、`test_slice`、`test_build`、`test_resources`、`gen_world --check`）。

## 4. 产物与关键值

| 文件 | 大小 | 备注 |
|---|---:|---|
| `projects/bounty-abyss/tools/make_slice.py` | 18,022 B / 388 行 | 新；sha256 `247e3d39…eae8` |
| `projects/bounty-abyss/tests/test_slice.py` | 19,674 B / 429 行 | 新；sha256 `c06af96e…3969` |
| `projects/bounty-abyss/dist/bounty-abyss-v4.0.0-slice.1.zip` | **1,034,094 B** | 新；700 条目；sha256 `c9682006…4e8f`；未 `git add` |
| `projects/bounty-abyss/tests/evidence/m1-slice-offline.txt` | 45,502 B / 390 行 | 新；370 PASS / 0 FAIL |
| `docs/research/2026-12-29-m1-slice-packaging.md` | 本文件 | 新 |
| `docs/versions/v4-slice.1.md` | 草稿 ≤120 行 | 新；未打 tag、未推送 |

**切片 zip 内容**：`README.md` 6,633 B；`slice-manifest.json`；`datapack/` 679,875 B（697 条）；`resourcepack/BountyAbyssResources.zip` 707,984 B。`slice-manifest.json`：`base = {V3, 3.0.0, 15}`；`counts = {datapack:697, resourcepack:1, readme:1, manifest:1, total:700}`；`bytes = {datapack:679875, resourcepack:707984, readme:6633, total:1394492}`；`sha256 = {contents:997fd5c9…1bc9, datapack:a79b64f0…2d27, resourcepack:7b66d3a7…a46e, readme:3f390773…aa79}`。

## 5. 未验证项与风险（不声称"已生效/已解决"）

- **游戏内安装**：数据包加载（`/reload` 后 `say` 与欢迎按钮）、`<world>/resources.zip` 是否被客户端加载、字体图标（`U+E000..U+E009`）、BGM（`music` 声道）与 5 个 SFX、HUD 侧边栏与 60 秒引导、10 间房渲染、首次放置 2-3 秒耗时、1.8 格走门、岔路→目标房、首领房流程：**全部未在游戏内验证**。
- M1-2 的**实机 PASS** 记录来自 2026-12-28 探针服（10 模板实机放置、走门切房、`e2e_v3` 117 PASS 等），发生在 **M1-3 / M1-4 合入之前**；当前 697 文件 / 615 函数构建未在游戏内复验。
- **TPS / 卡顿**、完整第一幕真人通关时长、截图：未测量/未做；`2-3 秒` 是估算，不是实测值。
- 资源包不装时"数据包仍能加载、只是没有图标/BGM/音效"为离线推断，README 已标"游戏内未验证"。
- 版本号观感：切片沿用 V3 数据版本与加载消息，`v4.0.0-slice.1` 仅体现在 zip/文档/manifest；若主会话希望游戏内也显示 V4，需要改 `game.json`（本任务禁止改），留待定稿时决定。
- 仅验证离线打包与文档；未做跨平台（Windows 以外）、旧版 Java、服务端核心、模组/光影/其他资源包兼容性验证。

## 6. 复现与交接

```powershell
# 1) 重建切片（默认写 dist/bounty-abyss-v4.0.0-slice.1.zip；可加 --out/--pack/--resourcepack）
python projects/bounty-abyss/tools/make_slice.py

# 2) 离线自测（两次临时构建 + 落盘比对 + 结构/README/manifest/失败路径/防污染）
python projects/bounty-abyss/tests/test_slice.py

# 3) 证据重放（依次执行并拼接输出；本次结果见 tests/evidence/m1-slice-offline.txt）
python projects/bounty-abyss/tools/make_slice.py
python projects/bounty-abyss/tests/test_slice.py
python projects/bounty-abyss/tests/test_build.py
python projects/bounty-abyss/tests/test_resources.py
python projects/bounty-abyss/tools/gen_world.py --check
```

**主会话交接（需实机）**

1. 按 `docs/versions/v4-slice.1.md` 安装节在测试存档装上 `datapack/` 与 `<world>/resources.zip`，`/reload`，确认出现 `悬赏深渊 · Bounty Abyss V3 loaded. Use /trigger ab_help set 1`。
2. 验证：首次 `/trigger ab_start set 1` 后 2-3 秒内房间出现；走到铁栅门切房；第 2 波后进岔路大厅三选一→目标房→首领房；HUD 六行；60 秒引导；图标/BGM/5 个 SFX；死亡/放弃/重开。
3. 测第一幕真人时长与 TPS（`/tps` 或 `Can't keep up` 日志）；补截图。
4. 通过后：把 `docs/versions/v4-slice.1.md` 的"未验证"行替换为实测结果并去掉"草稿"；`git add` 新 zip/工具/测试/文档 → commit → tag `v4.0.0-slice.1` → push；按需更新 `docs/versions/README.md` 与顶层 README（本任务未改这些既有文件）。
