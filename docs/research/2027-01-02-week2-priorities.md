# 2027-01-02 第 2 周方向调研：三个优先问题

> 项目：《鲸落 Whale Fall》，Java 1.20.1 / Forge 47.3.1，自研数据包 + 整合包；0.2 已交付（Forge 服 E2E 67/67）。
> 标记约定：**【已证实】** 有可点击来源或本机实测；**【推断】** 依据来源作出的判断；**【未验证】** 尚无可复现证据。
> 外部来源访问日期均为 **2027-01-02**；本机证据标注仓库相对路径。仅新增本文件，未改代码、未提交。

## 0. 结论先行

**推荐下周做 3 件小事，不做大系统**：① 数据包结构走「小 NBT 模板 + `/place template`/函数」，并用一个红石音符机关「鲸歌台」试点（同时回答第 1、4 题）；② 客户端实机冒烟 + 1 个 `CustomModelData` 资源包小样（回答第 2 题）；③ KubeJS 单日能力探针（回答第 3 题）。**worldgen 结构/jigsaw、独立 Forge mod、Paper 插件、光影包打包本周明确不做。**

| 优先级 | 方向 | 覆盖领域 | 预计 | 一句话判据 |
|---|---|---|---|---|
| P0 | 鲸歌台 NBT 模板（结构 + 红石/音乐机关） | 数据包/结构/红石/音乐/生存 | 2 天 | Forge 服放置成功 + 音符盒通电时序可记录 + 旧 E2E 仍 67/67 |
| P1 | 客户端冒烟 + 验证 0.3「潮痕」CMD 资源包（已有） | 材质/模型/光影/客户端 | 1 天 | 真客户端进服、日志无致命错误、CMD 两态截图 |
| P2 | KubeJS 单日探针 | Mod/服务端脚本 | 1 天 | 整合包服加载脚本、右键事件触发、`/reload` 无错 |

合计约 4 天，留出缓冲；若某项卡住，按 §5 的“停止条件”记录失败，不扩面。

## 1. 1.20.1 数据包自定义结构：能力、最高 ROI 路径与验证

**【已证实】能力存在。** 数据包可定义结构（Structure definition）、结构集（Structure set）、模板池（Template pool）、处理器列表（Processor list）；结构最大写入 256×256×256，按随机网格放置，可用 `/locate` 搜索（来源：[Custom world generation](https://minecraft.wiki/w/Custom_world_generation)，访问 2027-01-02）。命令层有 `/place template`、`/place structure`、`/place jigsaw`（来源：[Commands/place](https://minecraft.wiki/w/Commands/place)，访问 2027-01-02）。模板是 `.nbt` 文件（见 [Structure file](https://minecraft.wiki/w/Structure_file)，访问 2027-01-02）。

**1.20.1 的目录名以本机实测为准（【已证实】，本机证据）：**
- 模板：`data/<namespace>/structures/**.nbt`；战利品表：`data/<namespace>/loot_tables/...`（`projects/whalefall/pack/data/...`、`projects/whalefall/pack/README.md:43`）。
- worldgen：`data/minecraft/worldgen/structure/*.json`、`.../worldgen/structure_set/*.json`、`.../worldgen/template_pool/**/*.json`（1.20.1 服务端 jar 内条目，`.tools/forge-server/libraries/net/minecraft/server/1.20.1-20230612.114412/server-1.20.1-20230612.114412-extra.jar`）。
- 模板为 gzip NBT；本机 probe 用 `DataVersion 3465`（`docs/research/2026-12-28-m0-structure-probe.md`）。
- **坑**：当前 Wiki 页面（2027-01-02 抓取）的模板/战利品表示例已用单数 `data/<namespace>/structure`、`loot_table`；把这些新版页面的单数目录照抄到 1.20.1 很可能找不到文件（【推断】，未在本机用单数路径试错）。以本机 1.20.1 实测的复数 `structures/`、`loot_tables/` 为准（来源：[Structure file](https://minecraft.wiki/w/Structure_file)、[Loot table](https://minecraft.wiki/w/Loot_table)，访问 2027-01-02；目录差异为本机核对）。

**【已证实，限 Fabric】模板 + `/place template` 路线本机跑通过**：`projects/bounty-abyss` 在 Fabric 1.20.1 测试服执行 `place template abyss:probe_room 100 100 100`，返回 `Loaded template "abyss:probe_room" at 100, 100, 100`，800 格全量比对 PASS，脏方块覆盖后二次放置一致（`docs/research/2026-12-28-m0-structure-probe.md`）。**该探针没有在 Forge 47.3.1 上复测**；含方块实体/`/reload` 热加载也未验（同上）。

**【决策】最高 ROI 路径 = 纯 NBT 模板 + 手动触发的数据包函数 + `/place template`；worldgen structure/structure_set/jigsaw 本周先不做。**
- 理由：模板路线复用仓库已有 Python NBT 生成器与 Forge RCON/mineflayer 验收链，不需新世界、可离线校验、可反复放置；worldgen 路线要同时准备结构 JSON、结构集、模板池、生物群系标签，且只能靠新世界生成 + `/locate` 验证，周期长，还与 Terralith、YUNG's Better Ocean Monuments 等世界生成 mod 的相互作用待验（【未验证】，modlist 见 `projects/whalefall/modpack/modlist.json`）。对一周节奏来说性价比不足。
- 验证闭环（建议写入工具）：Python 生成/自检 NBT → 放入 `data/wf/structures/` → Forge 47.3.1 RCON `/place template` → `/execute if block ...` 或 bot 全量比对 → 重跑 67/67 E2E。
- 本机已有的 Python 先例：`projects/bounty-abyss/tools/gen_structures.py`（最小 NBT 读写器 + probe 校验）；鲸落可新建 `projects/whalefall/tools/gen_choir.py`，不改旧文件。

## 2. Forge 1.20.1 客户端：Oculus、Embeddium、光影与材质模型

**关系（【已证实】来源如下）：**
- 官方 Iris FAQ 写明：加载器支持 “Fabric on 1.16.5 and higher, and NeoForge on 1.21.1 and higher. Forge is not supported.”（来源：[Iris 官网](https://irisshaders.dev/)，访问 2027-01-02）。
- Oculus 是 “an Unofficial Fork of Iris, made to work with Forge Mod Loader”，且与 OptiFine “not and never will be compatible”（来源：[Oculus README](https://github.com/Asek3/Oculus)，访问 2027-01-02）。Modrinth 上本机版本 `1.20.1-1.8.0` 的加载器为 forge/neoforge、环境 client_only，并声明依赖项目 `sk9rgfiA`（Embeddium）（来源：[Modrinth 版本 API iQ1SwGc3](https://api.modrinth.com/v2/version/iQ1SwGc3)，访问 2027-01-02）。
- Embeddium 是 Sodium 路线的开源客户端性能 mod；README 写明 Forge 支持 1.20.1 及更早、Fabric/NeoForge 支持 1.20.1 起，并集成 Fabric Rendering API（来源：[Embeddium README](https://github.com/FiniteReality/embeddium)，访问 2027-01-02；注意抓到的 README 来自较新的 `21.4/neoforge` 分支，不能直接外推到本机 `0.3.31+mc1.20.1`）。
- 两者组合的推论：**Forge 1.20.1 = Oculus（Iris 分支）+ Embeddium（Sodium 分支）**；官方 Iris 与 Forge 无官方组合。本机已装 Oculus `mc1.20.1-1.8.0`、Embeddium `0.3.31+mc1.20.1`（`projects/whalefall/modpack/modlist.json`）；**实机启动与光影加载未验证**。

**5 条可操作结论：**
1. 保留现有 Oculus + Embeddium 组合；**不要加装 Iris 或 OptiFine**。Iris FAQ 明确 Forge 不受支持，Oculus README 明确与 OptiFine 永久不兼容（来源同上，访问 2027-01-02）。并行产物提示：调研落盘时 `projects/whalefall/resourcepack/` 已出现 0.3「潮痕」资源包（CMD 101–103、`pack_format: 15`），其 README 自述游戏内观感未实机验证；它是 P1 的验证对象，不是已验证事实。
2. **本周不打包光影包**；当前只做客户端启动/进服冒烟。若手头已有光影包，可做一次性加载测试，但性能与稳定性只记人工观察，不给结论。Iris FAQ 还写明：使用 core shader 的资源包在启用光影包时不工作，故资源包与光影要分开测（来源：[Iris 官网](https://irisshaders.dev/)，访问 2027-01-02）。
3. `pack_format` 用 15：1.20.1 的 `pack_version.resource` 与 `.data` 都是 15（本机 1.20.1 服务端 jar 的 `version.json`：`"pack_version":{"resource":15,"data":15}`）；数据包同样为 15（Wiki [Pack format](https://minecraft.wiki/w/Pack_format)，访问 2027-01-02）。
4. `CustomModelData` 在 1.20.1 的写法：物品模型 JSON 内用 `overrides` 列表 + predicate `custom_model_data`，物品 NBT 用 `{CustomModelData:<n>}`（0.3 资源包用 101–103；示例：`/give @s prismarine_crystals{CustomModelData:101}`）；**不要照抄**新版 item model definition 的语法（来源：[Model](https://minecraft.wiki/w/Model)，访问 2027-01-02；1.20.1 的 NBT 写法为通行用法）。
5. 常见坑：`overrides` 按列表**最后匹配项**生效，顺序错了会显示错模型；自定义基础物品模型是**全局覆盖该物品**，与其他资源包有覆盖/加载顺序冲突风险（需实测）；无 CMD 时必须落回原版模型；资源包缺少/错写 `pack.mcmeta` 会被拒；用物品/贴图两态（有/无 CMD）做验收（依据：[Model](https://minecraft.wiki/w/Model)，访问 2027-01-02；版本外推部分标为【推断】）。

## 3. 从数据包走向 Mod/插件：KubeJS、Forge mod、Paper 插件

| 路线 | 学习价值 | 验证成本 | 与现有项目的兼容性 | 结论 |
|---|---|---|---|---|
| KubeJS | JS 服务器脚本：配方/标签/战利品表/右键事件 | 低：已装 `2001.6.5-build.26+forge`，`/reload` 迭代 + 现有 E2E | 本机已装；但官网写明 “Last supported Minecraft version is 1.21, anything below that and you're on your own!”——1.20.1 属自负范围（来源：[KubeJS](https://kubejs.com/)、[server_scripts 文档](https://kubejs.com/wiki/folder-structure/server-scripts)，访问 2027-01-02） | **先做 1 天探针**；不先写大脚本 |
| 独立 Forge mod | 高：Java、Forge API、构建与发布 | 中高：官方要求 JDK 17（64-bit）+ MDK；`gradlew build`/`runServer`；需要真服验证（来源：[Forge 1.20.1 Getting Started](https://docs.minecraftforge.net/en/1.20.1/gettingstarted/)，访问 2027-01-02） | 与 Forge 1.20.1 整合包同一生态；但新增构建、分发、客户端/服务端兼容维护 | KubeJS 遇硬限制再上；不列入本周 |
| Paper 插件 | 高：Paper API、服务端插件生态 | 中：独立 Paper 服务端；README 的开发者入口是 Paper API（来源：[Paper README](https://github.com/PaperMC/Paper)，访问 2027-01-02） | **【推断】不兼容**：官方 README 只说明插件/Paper API，未读到对 Forge mod 的兼容声明；按加载器边界推断不能复用现有 Forge mod 整合包；未实机验证 | 不沿《鲸落》主线；只作为将来独立学习项 |

**推荐**：下一阶段最小可行路线是 **KubeJS**——因为已在整合包中、验证成本最低、能立刻服务现有数据包（例如右键交互）；Forge mod 留作需要自定义方块/实体/渲染时的升级路线；Paper 插件不适用于当前整合包（推断）。探查重点：右键事件、`/reload`、能否从 JS 调 `/function` 复用现有数据包流程；文档列出的 server_scripts 能力包括配方、标签、战利品表和服务器事件（来源：[server_scripts 文档](https://kubejs.com/wiki/folder-structure/server-scripts)，访问 2027-01-02）。

## 4. 生存/生电/红石方向：鲸歌台（红石音符机关）

**【提案】方向：鲸歌台——可生存搭建/可发现的「红石音乐机关」。**
- 机制依据（【已证实】）：音符盒在**被红石信号、被使用或被攻击**时发声；上方需为空气或头颅类方块才能发声；共 20 种乐器、每种 25 个音高（24 半音）；生存可用任意木板 + 红石粉合成（来源：[Note Block](https://minecraft.wiki/w/Note_Block)，访问 2027-01-02）。
- **为什么适合《鲸落》**：鲸歌是每世结算的货币与永久解锁线（`docs/design/2026-12-31-whale-fall.md:65-72`），号角是终局钥匙（同文件 78-79 行）；鲸歌台把抽象「鲸歌」变成可发现、可生存复现的世界痕迹。它只用原版方块和红石，不需要新物品、音效资源包或模组，不改变 0.2 的残片/号角/Boss 经济（0.2 现有 4 张箱子表追加残片池，见同文件 75-77 行）。可作为「落潮新岸的鲸落遗迹」长期挂点，但本周**先不接入 `wf_tide` 流程**。
- **自动验收路径**：模板离线 NBT 自检 → Forge 服 RCON `/place template` → `/execute if block` 检查音符盒/时钟方块状态 → 触发按钮后轮询（或 mineflayer 监听方块更新）记录 powered/音符盒时序 → 重跑 E2E 67/67。**旋律是否好听只能人耳确认**，不纳入自动判据。
- **备选（本周不优先）**：潮汐溺尸农场——数据包覆盖 `data/minecraft/loot_tables/entities/drowned.json` 追加残片池；Java 版可将僵尸淹溺为溺尸（约 30 秒开始 + 15 秒转化），转换来的溺尸不产三叉戟/鹦鹉螺壳（来源：[Tutorials/Drowned farming](https://minecraft.wiki/w/Tutorials/Drowned_farming)、[Loot table](https://minecraft.wiki/w/Loot_table)，访问 2027-01-02）。不选原因：会与现有四张箱子表的探索经济竞争，还要实测与海相关 mod 的掉落/生成叠加（【未验证】），比鲸歌台耗费更多生存验证时间。

## 5. 下周期 3 个优先问题（以下为**提案/假设**，不是已证实事实）

> 均标注【假设】；验收判据中的“本机证据”为已有事实，其余为待验证目标。实现时以“失败记录为 FAIL”为底线。

### P0（最高）｜鲸歌台 NBT 模板：结构 + 红石/音乐机关
- **假设**：一个小型 NBT 模板（建议 ≤ 9×6×9）足以构成有辨识度的鲸歌台；Forge 47.3.1 支持与 Fabric 相同的 `/place template` 路径（未验证）；用红石时钟驱动 4–8 个调音音符盒可在 2 天内收口。
- **最小交付**：
  - `projects/whalefall/tools/gen_choir.py`（纯 Python 写 gzip NBT，含 `--check`；先例 `projects/bounty-abyss/tools/gen_structures.py`）；
  - `projects/whalefall/pack/data/wf/structures/tide_choir.nbt`（原版方块：音符盒 + 红石时钟 + 按钮/拉杆，无方块实体优先）；
  - `projects/whalefall/pack/data/wf/functions/choir/place.mcfunction`（固定测试坐标，手动 `/function wf:choir/place`；不改 `wf_tide/wf_forge/wf_blow`）；
  - 离线测试 + Forge RCON 证据文件 + 模板 SHA-256。
- **验收判据**：
  1. 离线：`gen_choir.py --check` PASS；gzip/NBT 往返一致；`DataVersion 3465`；音符盒 `note` 在 0–24；方块 ID 均为 1.20.1 原版；尺寸/调色板确定且字节可复现。
  2. 回归：加入函数/模板后，在 Forge 1.20.1 服重跑，`whalefall` E2E 仍 **67/67 PASS**（现有证据 `projects/whalefall/evidence/2027-01-01/e2e-whalefall-67of67.txt`）。
  3. Forge 47.3.1（不是 Fabric）：RCON `place template wf:tide_choir 100 100 100` 返回 `Loaded template "wf:tide_choir" at 100, 100, 100`；`function wf:choir/place` 等效；抽查关键方块 100% 命中；脏方块覆盖后重放结果一致。
  4. 机关：按下按钮/拉杆后，记录至少一轮音符盒按时序变为 `powered=true`（RCON 轮询或 bot 方块更新）；若 Forge 上失败，记录 FAIL，不静默降级。声音/旋律由人耳确认（不列入自动 PASS）。
- **主要风险**：Forge 模板/函数内 `/place template` 未验证（第一步先验，失败即停）；红石音乐时序需实调，容易超时；模板覆盖地形需先清空并固定坐标；`wf` 命名冲突需先 glob 检查；不接入落潮，以免影响 0.2 的 E2E 契约。
- **预计天数**：2 天（第 1 天模板 + Forge RCON，第 2 天机关 + 测试/证据）。**优先级：P0**。

### P1｜客户端实机冒烟 + 验证 0.3「潮痕」CMD 资源包
- **假设**：27 mods 集成环境（Oculus 1.20.1-1.8.0 + Embeddium 0.3.31 + KubeJS 2001.6.5）能启动并进入现有 Forge 47.3.1 服；调研落盘时并行出现的 `projects/whalefall/resourcepack/`（0.3「潮痕」，`pack_format: 15`，CMD 101–103：残片/号角/鲸灵之心）能在实机正确显示。该包 README 自述游戏内观感未验证（`projects/whalefall/resourcepack/README.md:59-66`），`daily/2027-01-01.md` 也记 PCL 真机导入与真人试玩未验证。
- **最小交付**：
  - 客户端冒烟与资源包验收记录：启动 → 进服 → 在资源包列表启用「鲸落 Whale Fall 0.3 潮痕」→ 模组列表/日志/截图；按 PASS/FAIL/未验证记录；
  - 三件物品两态截图/日志：`/give @s minecraft:prismarine_crystals{CustomModelData:101} 1`、`minecraft:goat_horn{CustomModelData:102} 1`、`minecraft:heart_of_the_sea{CustomModelData:103} 1`，以及各自不带 CMD 的对照；
  - 记录资源包启用/未启用两态（该包 README 自述未启用时数据包仍运行、只显示原版外观）。
- **验收判据**：客户端能进服且 `latest.log` 无致命错误；三件物品有 CMD 时显示新图标、无 CMD 时显示原版；资源包重载无缺模型/贴图警告；山羊角 `tooting` 状态不回归；若启用光影包，日志无崩溃才记 PASS，否则回滚并记录（性能不评）；本项为**人工验收（截图 + 日志）**，不冒称 RCON 自动验收；若客户端不可用，只交"未验证"记录，不把离线校验当 PASS。
- **主要风险**：真客户端不在当前自动化链路，进度取决于人工可用时间；Oculus/Embeddium 与 27 mods 的实机组合未测；覆盖原版 `prismarine_crystals`/`goat_horn`/`heart_of_the_sea` 模型可能与其他资源包冲突；`resourcepack/` 是调研落盘时并行出现的新目录、尚无实机证据，验证前先确认其最终版本与是否纳入发包；光影排查易超时，只做加载冒烟、不打包光影包。
- **预计天数**：1 天（若平时没有可用客户端，则只保留人工验收清单并标未验证）。**优先级：P1**。

### P2｜KubeJS 单日能力探针
- **假设**：KubeJS `2001.6.5-build.26+forge` 在当前 Forge 47.3.1 整合包能加载 server_scripts，并暴露右键方块事件；`/reload` 可迭代；若成立，后续轻量服务端交互走 KubeJS，独立 Forge mod 继续延后。
- **最小交付**：整合包实例 `kubejs/server_scripts/whalefall_probe.js`（空手右键音符盒 → actionbar/聊天 + 日志一行，不改数据包文件与 0.2 函数）；一页探针记录（API、加载方式、`/reload` 结果、决定）。
- **验收判据**：服务器启动日志无 KubeJS 脚本错误；`/reload` 后无错误；mineflayer 机器人右键音符盒至少 1 次收到脚本消息/日志（记录实际 API）；移除/停用脚本后重跑 E2E 仍 67/67；若加载失败或事件不触发，记录失败并停止，不改 KubeJS 内部、不扩大投入。
- **主要风险**：官方当前只支持到 1.21，1.20.1 属“on your own”（来源：[KubeJS](https://kubejs.com/)，访问 2027-01-02），事件 API 可能与当前 Wiki 不一致；startup_scripts 重载语义与 server_scripts 不同（[server_scripts 文档](https://kubejs.com/wiki/folder-structure/server-scripts)，访问 2027-01-02）；实为 1 天时间盒，超时即记为“未验证”。
- **预计天数**：1 天。**优先级：P2**。

## 6. 本机 0.2 假设核对

**未发现 0.2 的已证实结论被外部来源推翻。** 已核对为真：Forge 47.3.1 服 E2E 67/67（`projects/whalefall/evidence/2027-01-01/e2e-whalefall-67of67.txt`）；Oculus/Embeddium/KubeJS 版本在 `projects/whalefall/modpack/modlist.json`；数据包 `pack_format` 15（`projects/whalefall/pack/pack.mcmeta`）；残片以追加池进入 4 张箱子表（`projects/whalefall/pack/README.md:43`、`docs/design/2026-12-31-whale-fall.md:75-77`）；落潮/号角/Boss 规则见设计文档 39-79 行。

需更正或补记的记录/隐含假设（附证）：
1. **“装了 KubeJS”不等于“1.20.1 有官方支持”**——官网写明支持到 1.21，以下自负；故只做 1 天探针（来源见 §3，访问 2027-01-02）。
2. **结构模板只在 Fabric 1.20.1 验过**——`docs/research/2026-12-28-m0-structure-probe.md` 与 `weekly/2027-01-02.md` 的基线都是 Fabric 测试服；Forge 47.3.1 的 `/place template` 仍是未验证项（这也是 P0 的先验步骤）。
3. **客户端/光影/资源包不是已验证项**——`daily/2027-01-01.md` 明记 PCL 真机导入与真人试玩未验证；`weekly/2027-01-02.md:11` 记“无真实客户端验证”。0.2 的 67/67 是服务端 + mineflayer 规则层，不是图形客户端验收。
4. **周计划记录滞后**——`weekly/2027-01-02.md:35-39` 仍把 12-29 至 01-02 的“第二件作品/合并”列为待开始，顶部仍写“Day 1-2/7 已完成”；与 0.2 已于 2027-01-01 交付不符，周合并时回填即可（不是 0.2 事实错误）。
5. **目录写法差异不是 0.2 的错**：0.2 使用 1.20.1 正确的 `loot_tables/`；但当前 Wiki 的 `loot_table`/`structure` 单数示例与 1.20.1 不同（【推断】为后续版本改名，未核对具体版本），后续调研/实施不要照抄（本机证据见 §1）。
6. **并行产物提示**：本调研落盘时（23:09）新出现 `projects/whalefall/resourcepack/`（0.3「潮痕」，CMD 101–103）及若干 0.3 相关并行改动；本报告没有把这些算作已验证事实，P1 已改为实机验证这个已有资源包。`git status` 中的其他改动均非本子代理所为。

## 7. 来源清单（全部外部链接访问日期：2027-01-02）

**Minecraft Wiki**
- [Commands/place](https://minecraft.wiki/w/Commands/place)
- [Custom world generation](https://minecraft.wiki/w/Custom_world_generation)
- [Structure file](https://minecraft.wiki/w/Structure_file)
- [Loot table](https://minecraft.wiki/w/Loot_table)
- [Note Block](https://minecraft.wiki/w/Note_Block)
- [Model](https://minecraft.wiki/w/Model)
- [Pack format](https://minecraft.wiki/w/Pack_format)
- [Tutorials/Drowned farming](https://minecraft.wiki/w/Tutorials/Drowned_farming)

**客户端/光影**
- [Iris 官网](https://irisshaders.dev/)
- [Oculus README](https://github.com/Asek3/Oculus)（实际抓取：https://api.github.com/repos/Asek3/Oculus/readme）
- [Oculus 的 Modrinth 版本 API（iQ1SwGc3）](https://api.modrinth.com/v2/version/iQ1SwGc3)
- [Embeddium README](https://github.com/FiniteReality/embeddium)（实际抓取：https://api.github.com/repos/FiniteReality/embeddium/readme）

**Mod 路线/服务端**
- [KubeJS 官网](https://kubejs.com/)
- [KubeJS server_scripts 文档](https://kubejs.com/wiki/folder-structure/server-scripts)
- [Forge 1.20.1 Getting Started](https://docs.minecraftforge.net/en/1.20.1/gettingstarted/)
- [Paper README](https://github.com/PaperMC/Paper)（实际抓取：https://api.github.com/repos/PaperMC/Paper/readme）

**本机证据（非 URL）**
- `projects/whalefall/evidence/2027-01-01/e2e-whalefall-67of67.txt`
- `daily/2027-01-01.md`
- `weekly/2027-01-02.md`
- `docs/design/2026-12-31-whale-fall.md`
- `docs/research/2026-12-28-m0-structure-probe.md`
- `projects/whalefall/modpack/modlist.json`
- `projects/whalefall/resourcepack/README.md`（并行新增，游戏内未验证）
- `projects/whalefall/pack/pack.mcmeta`、`projects/whalefall/pack/data/{wf,minecraft}/`
- `.tools/forge-server/libraries/net/minecraft/server/1.20.1/server-1.20.1.jar`（`version.json`）
- `.tools/forge-server/libraries/net/minecraft/server/1.20.1-20230612.114412/server-1.20.1-20230612.114412-extra.jar`（目录条目）

## 8. 未验证清单（下一周期开头优先处理）

- Forge 47.3.1 上 `/place template`、函数内 `/place template`、结构热加载与含方块实体模板（Fabric 探针未覆盖）。
- 真实客户端启动/登录、Oculus+Embeddium 与 27 mods 的组合、任何光影包加载、0.3「潮痕」资源包的实机显示；本报告不提供性能结论。
- KubeJS 2001.6.5 在 1.20.1 的脚本加载、事件 API 与重载行为（官方不承诺 1.20.1）。
- Paper 服务端与 Forge mod 的兼容性（本报告仅为【推断】，未实机验证）。
- worldgen 自定义结构/结构集/模板池路线，以及与 Terralith、YUNG's Better Ocean Monuments、When Dungeons Arise 的相互作用（未验证，本周不做）。
- 鲸歌台的听感与真人试玩（自动验收只覆盖结构/方块状态/回归）。
