# V4 切片 1 · 世界化（4.0.0-slice.1）

> 状态：**待实机验收**（离线检查与 CI 全绿；实机窗口后定稿并打 `v4.0.0-slice.1` tag）· 2026-12-29（Asia/Shanghai）· Minecraft Java 1.20.1 · 数据包 `pack_format 15`
> 发布包：`projects/bounty-abyss/dist/bounty-abyss-v4.0.0-slice.1.zip`（700 条目，1,034,094 字节，sha256 `c9682006…4e8f`）
> 定位：在 V4 正式版（游侠 / 深渊扰动）之前，先交付 **M1 世界化切片**：V3 规则完整保留，把「10 间房 + 走门 + 岔路大厅 + 美术 + HUD」落进一包可试玩内容。**不是 V4 正式版，也不含新职业/新卡牌/新首领。**
>
> **已被 [切片 2 · 碑林](v4-slice.2.md) 取代**（2026-12-29）：切片 2 = M1 收口（M1-5 自动通关、HUD 修复）+ B2 营地碑林。切片 1 的 zip 保留在 `dist/` 供对照，不再单独打 tag；本文档保留 00:30 时的验证记录，M1-5 与实机验收的最终状态见切片 2 文档。

## 1. 版本定位

- 面向：想提前试玩「世界化」的玩家，以及主会话的实机验收。
- 内容冻结在 V3 规则：`game.json` 仍为 `release V3 / version 3.0.0`，加载消息仍是 `悬赏深渊 · Bounty Abyss V3 loaded. Use /trigger ab_help set 1`；切片身份只体现在发布 zip、`slice-manifest.json` 与本文档。
- 不做：M1-5 `e2e_v4` 自动通关、V4 新职业游侠、第二/三幕独立场景与美术、最终平衡。

## 2. 内容（M1-1 .. M1-4，离线已验证）

### M1-1 第一幕 10 间房的世界

- 10 间 27×8×27 房间：营地、入口大厅、战斗房、战斗房·深处、精英伏击、余烬营地、奇遇、流浪商人、岔路大厅、首领王座；原点 (1864, 251, 2096)，按 60×78 网格排布、区块对齐不重叠，`floor_y=251`。
- `pack/data/abyss/structures/rooms/` 10 个 `.nbt`（16,234–16,499 B）；`load.mcfunction` 11 条 forceload；`world/setup.mcfunction` 10 条 `place template` + 20 个 `ab_gate` 门标记（先清旧标记，幂等）。
- 世界出生点/营地出生点改用房间网格坐标；`gen_world.py --check` → `10/10 rooms OK`。

### M1-2 房间切换与走门

- `ab_phase 6` 过渡态；清场后 `walk_prompt` 提示「前路已开」与目标房；`room/gate_tick` 在玩家 1.8 格内发现 `tag=ab_gate` 标记 → `room/travel` → `room/enter/<ab_next>`。
- 每次开始挑战：`run/start` → `world/setup` → 传送入口大厅；阶段 1/2 → 战斗房/战斗房·深处；第 2 波后 `run/go_fork` → 岔路大厅；三选一（`ab_pick1..3` 或聊天按钮；`route/take1..5`）决定 `ab_next`：血战→战斗房、精英→精英伏击、休整→余烬营地、事件→奇遇、商店→流浪商人；之后首领房。
- `/trigger ab_pick*` 保底仍可用；原 `ab_*` 分数与触发器语义保持兼容。
- 注：M1-2 曾于 2026-12-28 探针服实机 PASS；该记录早于 M1-3/M1-4 合入，本切片构建**未在游戏内复验**。

### M1-3 首幕美术资源包

- `assets/resourcepack/BountyAbyssResources.zip`（20 个 pack 文件，707,984 B，sha256 `7b66d3a7…a46e`）：10 个 16×16 图标（`U+E000..U+E009`）、1 首第一幕 BGM、5 个 SFX。
- 图标：`fury/shock/guard/hunt`（流派标签，用于抽牌/牌组）；`gold/marks/hp/relic/event/shop`（HUD、遗物/奇遇/商店/奖励界面）；120 个函数引用 `bounty_abyss:icons` 字体。
- 音频：BGM `bounty_abyss:bgm_act1`（`music` 声道，0.4 倍；860 tick 重触发循环）；SFX `sfx_card_pick`（抽牌）、`sfx_coin`（金币/购买/清波/事件）、`sfx_relic`（获得遗物）、`sfx_event`（事件）、`sfx_hit`（技能命中），均为 `master` 声道。
- 10 间房各有主题与中心地标（`gen_world.py` 1681 行级生成器，`--check` 10/10）。
- 部署：`<world>/resources.zip`（与 `level.dat` 同层）；不覆盖原版字体/音效。

### M1-4 侧边栏 HUD + 60 秒引导

- `ab_hud` 侧边栏 6 行：阶段（`第 N 幕 · K 阶段`）、生命、金币、印记、遗物 `c/8`、连杀；`hud/sidebar_update` 刷新。
- 开局 60 秒（`ab_guide <= 1200` tick）按阶段在动作栏追加提示：左键攻击·右键鱼竿放技能 / 点击聊天里的 [ 选择 ] / 选一条岔路 / 做出选择 / 买完点 [ 离开商店 ] / 走进铁栅门 →。
- BGM 仅第一幕循环（进入第 2 幕停止）；HUD 与界面沿用上述图标/音效。

**离线回归**：`test_build.py` 277 PASS / 0 FAIL（`BUILD: 615 functions, 69 predicates, 687 files`）；`test_resources.py` 40 PASS；`gen_world.py --check` 10/10；`test_slice.py` 54 PASS（见 §4）。

## 3. 安装

1. 解压发布包；把 `datapack/` **里面的全部内容**复制到 `<world>/datapacks/bounty_abyss/`（确认 `<world>/datapacks/bounty_abyss/pack.mcmeta`，不要多套一层 `datapack/`）。
2. 把 `resourcepack/BountyAbyssResources.zip` 复制到 `<world>/resources.zip`（与 `level.dat` 同层；不要解压、不要放 `resourcepacks/`）。
3. 进存档（或 `/reload`）；看到 `悬赏深渊 · Bounty Abyss V3 loaded. Use /trigger ab_help set 1` 即加载成功；`/trigger ab_help set 1` 看玩法。
4. `/trigger ab_start set 1`（或点「开始挑战」）；**首次开始挑战时自动放置 10 间房，稍等 2-3 秒**再动。
5. 完整操作/流程见包内 `README.md`；打包与核对过程见 [2026-12-29-m1-slice-packaging.md](../research/2026-12-29-m1-slice-packaging.md)。

## 4. 验证状态

| 项目 | 实测 / 依据 | 结论 |
|---|---|---|
| CI 离线 job（GitHub Actions，Linux） | run `52342512377`：test_build + datapack zip 校验 + gen_world --check + test_resources + make_slice + test_slice 全绿 | **PASS**（00:59Z） |
| 切片打包确定性、结构、manifest、README 字符串、失败路径、防污染 | `tests/test_slice.py` → 54 PASS / 0 FAIL（本地 Windows；CI Linux 同 54 项通过，跨工具链按语义校验，见下） | PASS（离线） |
| 跨工具链复现：同内容不同 zlib | Windows 构建 zip 1,034,094 B / `c9682006…`；Linux CI 重建 1,033,208 B / `d50adb9b…`；条目/元数据/非 NBT 条目字节/NBT 解压后字节一致，manifest 仅 NBT 派生的摘要与大小不同（.nbt 的 gzip 流跨 zlib 版本字节不同）；同平台（Windows）仍要求字节一致 | PASS（语义一致，已写入 test_slice） |
| 既有构建与内容不变量 | `test_build.py` 277 PASS / 0 FAIL；`BUILD: 615 functions, 69 predicates, 687 files` | PASS（离线） |
| 资源包文件 / zip / 字体映射 / 音频 | `test_resources.py` 40 PASS；资源包 707,984 B / 20 条 | PASS（离线） |
| 自动通关脚本离线（M1-5） | `node --check tools/bot-e2e/m1_playthrough.mjs` rc 0；`--dump-rooms` 10 房/20 门；`tests/test_e2e_v4.py` **152 PASS / 0 FAIL**；`E2E_V4_SKIP_ENV=1 python tools/e2e_v4.py --dry-check` rc 0 | PASS（离线） |
| M1-5 实机：bot 走门通关第一幕（事件+商店+Boss） | 未跑（等客户端退出窗口；`.tools/wait_and_run_v4.py` 守望，结果落 `tests/evidence/v4-e2e-playthrough.txt`） | **未验证** |
| 10 间房模板生成与校验 | `gen_world.py --check` → `10/10 rooms OK` | PASS（离线） |
| 游戏内安装：数据包加载、`<world>/resources.zip` 生效 | 未在游戏内跑（用户客户端在跑，按红线未启动服务端） | **未验证** |
| 首次放置 10 间房（2-3 秒）/ 渲染 / 走门切房 / 岔路→目标房 / 首领房 | 同上；M1-2 旧实机记录早于 M1-3/M1-4，当前构建未复验 | **未验证** |
| 侧边栏 HUD、60 秒引导、图标字体、BGM、5 个 SFX | 仅离线静态核对 | **未验证** |
| 真人通关时长、难度曲线、TPS / `Can't keep up` | 未测 | **未验证** |
| 截图 | 未做 | **未验证** |
| `v4.0.0-slice.1` tag 与 push | 留给主会话（本任务不 commit/push） | 未做 |

## 5. 已知限制

- 只有第一幕有专门的世界美术与 BGM；第二、三幕复用同一套 10 间房与 V3 规则，无独立场景。
- 切片沿用 V3 数据版本与加载消息；`v4.0.0-slice.1` 只在 zip / manifest / 文档中体现。
- 资源包必须放 `<world>/resources.zip` 才生效；不装时数据包仍应可加载（未在游戏内验证），但没有图标/BGM/音效。
- 首次放置约 2-3 秒（估算）；期间传送/重登可能造成房间或门标记不完整（未验证，建议重开一局）。
- 同一时间只允许一名玩家挑战；`/trigger ab_start` 进行中不会重开，需先 `/trigger ab_abandon set 1`。
- 不含 V4 新职业/扰动、第二/三幕美术、最终平衡；模组/光影/其他资源包/服务端核心兼容性未验证。
- M1-5 自动通关脚本（`tools/e2e_v4.py`、`tools/bot-e2e/m1_playthrough.mjs`）是**仓库内的验收工具**，不随发布 zip 分发；M1-4/M1-5 的实机结果以 `tests/evidence/` 记录为准。

## 6. 下一步

1. 主会话实机验收（安装、房间、走门、HUD/引导、图标/BGM/SFX、时长与 TPS、截图），把 §4 的「未验证」换成实测结果。
2. 通过后：`git add` 新 zip / 工具 / 测试 / 证据 / 文档 → commit → tag `v4.0.0-slice.1` → push；更新 `docs/versions/README.md` 与顶层 README 的切片入口。
3. 继续 M1-5 `e2e_v4`（真实客户端/离线自动通关）→ 再进入 V4 正式内容（游侠、首领进化、扰动）。
