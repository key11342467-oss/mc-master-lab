# Minecraft 生态调研（截至 2026-12-27）

> 面向：Minecraft 大师工坊  
> 范围：Minecraft Java Edition / Bedrock Edition 的版本基线、公共知识库与工具、分领域代表项目、学习路径  
> 核验日期：2026-12-27（Asia/Shanghai）  
> 阅读约定：文中带 URL 的陈述为可核验事实；【判断】标记的是编者分析，不替代来源；【二手】标记的是非一手来源。文末列出未能确认点。

## 0. 十条关键发现

1. **最新版本基线**：Java 最新正式版为 **26.4.1**（2026-12-17 热修复），当前内容 drop 为 **26.4 “Deep Freeze”**；Bedrock 对应 drop 为 **26.70**（2026-12-08）。来源：[Java 26.4.1](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-4-1)、[Java 26.4](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-4)、[Bedrock 26.70](https://www.minecraft.net/en-us/article/minecraft--bedrock-edition-26-70-changelog)、[版本清单](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json)。
2. **2025 → 2026 的节奏切换**：2025 年主线是 1.21.5 / 1.21.6 / 1.21.9 / 1.21.11；自 2026 年起改为年份编号，四个 drop 为 26.1 / 26.2 / 26.3 / 26.4，Bedrock 对应 26.10 / 26.30 / 26.50 / 26.70。来源：[2025 1.21.5](https://www.minecraft.net/en-us/article/minecraft-java-edition-1-21-5)、[1.21.11](https://www.minecraft.net/en-us/article/minecraft-java-edition-1-21-11)、[编号规则](https://www.minecraft.net/en-us/article/minecraft-new-version-numbering-system)、[26.4](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-4)。
3. **结构性变化一：去混淆 + Java 25**：Mojang 在 2025 年宣布 Java 版去混淆；1.21.11 RC1 已提供非混淆实验性 jar；Paper 公告确认 26.1 起使用未混淆服务器 jar、Paper 在 26.1 移除内部 remapper。26.1 要求 Java SE 25。来源：[去混淆公告](https://www.minecraft.net/en-us/article/removing-obfuscation-in-java-edition)、[1.21.11 RC1](https://www.minecraft.net/en-us/article/minecraft-1-21-11-release-candidate-1)、[Paper 1.21.11 公告](https://papermc.io/news/1-21-11/)、[Java 26.1](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-1)。
4. **结构性变化二：技术内容更数据驱动**：26.2 引入数据驱动的 `minecraft:sulfur_cube_archetype`（Data Pack 107.1）；26.4 引入数据组件 `minecraft:dispense_behavior`，并新增 `block_sound_set` 注册表。26.4 的格式版本为 Data Pack 129.0、Resource Pack 104.0，protocol 778，data version 5136，最低 Java SE 25。来源：[26.2](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-2)、[26.4](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-4)、[26.4 RC1](https://www.minecraft.net/en-us/article/minecraft-26-4-release-candidate-1)、[Wiki 26.4](https://minecraft.wiki/w/Java_Edition_26.4)。
5. **Bedrock 不是 Java 的“同版本”**：同 drop 名但版本号不同；Bedrock 官方开创作文档用 `1.26.x` 前缀（例如 26.70 ↔ 1.26.70）；Bedrock 26.70 同时更新 Script API（`@minecraft/server` 2.12.0 正式）；Bedrock 世界存储为 LevelDB，Java 为 Anvil `.mca`。来源：[Bedrock 26.70](https://www.minecraft.net/en-us/article/minecraft--bedrock-edition-26-70-changelog)、[Creator 文档](https://learn.microsoft.com/en-us/minecraft/creator/)、[MCA Selector 的 Bedrock 说明](https://mcaselector.org/mca-selector-bedrock/)。
6. **生态支持出现“工具快、内容慢”的分层**：优化与运维工具已大量支持 26.4.1（Sodium、Lithium、ImmediatelyFast、EntityCulling 等）；但官方 Create 仍停在 1.21.1，Cobblemon、Botania、Alex's Mobs 等内容项目仍未上 26.x。大型整合包（Prominence II、Better MC、Cobblemon 官方包、All the Mods 10 等）仍在 1.20.1 / 1.21.1。来源：[Create 项目页](https://modrinth.com/mod/create)、[Cobblemon](https://modrinth.com/mod/cobblemon)、[Botania](https://modrinth.com/mod/botania)、[Cobblemon 官方整合包](https://modrinth.com/modpack/cobblemon-fabric)、[Prominence II](https://modrinth.com/modpack/prominence-2-fabric)、[Better MC BMC2](https://modrinth.com/modpack/better-mc-fabric-bmc2)、[All the Mods 10](https://www.curseforge.com/minecraft/modpacks/all-the-mods-10)。
7. **公共知识库的“事实源”是分层的**：Minecraft Wiki 是社区维护但高采用率；`mcmeta` / Misode 提供机器可读的版本差异与生成器数据；`mcasset.cloud` 提供非官方资源提取。本次未发现覆盖所有 Java 版本的官方手册站，Java 一手技术信息分散在发布说明、版本清单和生成数据中。来源：[Minecraft Wiki](https://minecraft.wiki/)、[mcmeta](https://github.com/misode/mcmeta)、[Misode 版本页](https://misode.github.io/versions/)、[mcasset.cloud](https://mcasset.cloud/)、[Mojang 版本清单](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json)。
8. **协议/机器人数据有滞后**：`minecraft-data` 最新发布 3.120.0（2026-12-13），但 26.4 的 PR #1358 和 #1359 在核验日仍未合并；用 Node 做 bot/proxy 时要检查数据版本，不要假设“有 release 就等于支持最新版”。来源：[3.120.0](https://github.com/PrismarineJS/minecraft-data/releases/tag/3.120.0)、[PR #1358](https://github.com/PrismarineJS/minecraft-data/pull/1358)、[PR #1359](https://github.com/PrismarineJS/minecraft-data/pull/1359)。
9. **版本警戒名单**：ModernFix 最新主线只标到 26.1.2；Rethinking Voxels 只到 1.21.9；CoreProtect 只到 26.3；Low On Fire 只到 26.4.1-rc-4；Dramatic Skys 仅到 26.4 快照。它们仍可用，但不要写进“26.4.1 已验证”清单。来源：[ModernFix](https://modrinth.com/mod/modernfix)、[Rethinking Voxels](https://modrinth.com/shader/rethinking-voxels)、[CoreProtect](https://modrinth.com/mod/coreprotect)、[Low On Fire](https://modrinth.com/resourcepack/low-on-fire)、[Dramatic Skys](https://modrinth.com/resourcepack/dramatic-skys)。
10. **下一步已公布**：2027 年 Q1 计划为 Java 27.1 / Bedrock 27.10，主题含 Throwing Disc 与 Bedrock 副手 parity；这是计划，不是已发布内容。来源：[官方 TwitchCon 文章](https://www.minecraft.net/en-us/article/twitchcon-gamedrop-features)、[Minecraft Wiki First Drop 2027](https://minecraft.wiki/w/First_Drop_2027)。

## 1. 版本基线与 2025–2026 重要变化

### 1.1 当前版本（核验日）

| 项目 | 核验值 | 说明 | 来源 |
|---|---|---|---|
| Java 最新正式版 | **26.4.1**（2026-12-17） | 26.4 的热修复；版本清单 `latest.release` 指向 26.4.1 | [官方 26.4.1](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-4-1)、[版本清单](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json) |
| Java 当前内容 drop | **26.4 “Deep Freeze”**（2026-12-08） | 冰洞、冰晶、脆弱冰、Frostbite、冰球、Freezing 等；另有方解石/雪系方块、唱片机播放列表 | [官方 26.4](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-4) |
| Bedrock 最新版 | **26.70 “Deep Freeze”**（2026-12-08） | 与 Java 26.4 同一 drop 名；版本号独立；Script API 2.12.0 正式 | [官方 Bedrock 26.70](https://www.minecraft.net/en-us/article/minecraft--bedrock-edition-26-70-changelog) |
| 下一个已公布 drop | 2027 Q1 计划：Java **27.1** / Bedrock **27.10** | Throwing Disc、Bedrock 副手 parity；【判断】时间与内容均可能再变 | [官方文章](https://www.minecraft.net/en-us/article/twitchcon-gamedrop-features)、[Wiki](https://minecraft.wiki/w/First_Drop_2027) |

26.4.1 相对 26.4 的主要修复包括部分显卡相关崩溃、大于 5 GB 的 Realms 世界上传、Realms 重置问题、洞穴下雨（MC-313856）、部分实体系统不可见（MC-313891）及 FOV 上限调到 135。来源：[官方 26.4.1](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-4-1)。

### 1.2 2026 年四个 drop

| 日期 | Java | Bedrock | 主题 | 关键游戏内容 | 开发/技术侧记录 |
|---|---|---|---|---|---|
| 2026-03-24 | [26.1](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-1) | [26.10](https://www.minecraft.net/en-us/article/minecraft-26-10-bedrock-changelog) | Tiny Takeover | 幼年生物外观/音效重做；Golden Dandelion 可阻止幼年生物长大；命名牌可合成 | 要求 Java SE 25；Paper 公告称 26.1 起使用未混淆服务器 jar 并移除内部 remapper（[来源](https://papermc.io/news/1-21-11/)） |
| 2026-06-16 | [26.2](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-2) | [26.30](https://www.minecraft.net/en-us/article/minecraft-26-30-bedrock-changelog) | Chaos Cubed | Sulfur Caves、Sulfur Cube、朱砂/硫磺系方块、Bounce 唱片、Friends List、实验性 Vulkan 渲染 | Data Pack 107.1；数据驱动 `minecraft:sulfur_cube_archetype` 注册表（`data/<namespace>/sulfur_cube_archetype/<path>.json`） |
| 2026-09-15 | [26.3](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-3) | [26.50](https://www.minecraft.net/en-us/article/minecraft--bedrock-edition-26-50-changelog) | Wilderness Bound | Dappled Forest、白杨、架状菇、红灌木、废弃营地、坐垫、草铺；羊毛/混凝土楼梯与台阶 | 官方 Java 页未列出结构性包格式变更，具体以数据包/资源包报告为准 |
| 2026-12-08 | [26.4](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-4) | [26.70](https://www.minecraft.net/en-us/article/minecraft--bedrock-edition-26-70-changelog) | Deep Freeze | 冰洞、冰柱、冰晶、脆弱冰、Frostbite、冰球、Freezing；方解石/雪系装饰方块；唱片机播放列表 | Data Pack 129.0、Resource Pack 104.0、protocol 778、data version 5136、最低 Java SE 25；数据驱动发射器行为 `minecraft:dispense_behavior`；`block_sound_set` 注册表 |
| 2026-12-17 | [26.4.1](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-4-1) | 未检索到对应的 26.70.x 版本 | 26.4 热修复 | 显卡崩溃、Realms 上传/重置、洞穴下雨、实体不可见、FOV 上限 135 | Java 侧热修复，不改变 drop 主题 |

2026 年示例版本来源：[26.4 官方](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-4)、[26.4 RC1](https://www.minecraft.net/en-us/article/minecraft-26-4-release-candidate-1)、[26.2 官方](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-2)、[26.4 Wiki 信息框](https://minecraft.wiki/w/Java_Edition_26.4)。

### 1.3 2025 年主线 drop

| 日期 | Java | 主题 | 关键内容 | 来源 |
|---|---|---|---|---|
| 2025-03-25 | [1.21.5](https://www.minecraft.net/en-us/article/minecraft-java-edition-1-21-5) | Spring to Life | 生物变种与环境音、植被扩展、`/test` 命令 | 官方发布页 |
| 2025-06-17 | [1.21.6](https://www.minecraft.net/en-us/article/minecraft-java-edition-1-21-6) | Chase the Skies | Happy Ghast、`quick_actions` 对话框、文本组件变化 | 官方发布页 |
| 2025-09-30 | [1.21.9](https://www.minecraft.net/en-us/article/minecraft-java-edition-1-21-9) | Copper Age | 铜工具/盔甲/箱子/傀儡、雕像人台（Mannequins）、文本中的物品图标、End 天空闪烁 | 官方发布页 |
| 2025-12-09 | [1.21.11](https://www.minecraft.net/en-us/article/minecraft-java-edition-1-21-11) | Mounts of Mayhem | 鹦鹉螺与盔甲、矛、骆驼尸、Parched、自然生成僵尸马、下界合金马铠 | 官方发布页 |

上表只列主题 drop，不包含其间的小版本/热修。

### 1.4 结构性变化（2025-10 至 2026-12）

- **2025-10：去混淆。** Mojang 宣布 Java 版将移除混淆；来源：[去混淆公告](https://www.minecraft.net/en-us/article/removing-obfuscation-in-java-edition)。
- **2025-12-02：年份编号。** 2026 年起采用 Java `26.1+`、Bedrock `26.10+`，同一 drop 名；来源：[官方编号说明](https://www.minecraft.net/en-us/article/minecraft-new-version-numbering-system)。
- **2025-12-04：未混淆 jar 先以实验形式出现。** 1.21.11 RC1 页面提供非混淆实验性 jar；来源：[1.21.11 RC1](https://www.minecraft.net/en-us/article/minecraft-1-21-11-release-candidate-1)。
- **2026-03：26.1 与 Java 25 / 工具链。** 26.1 要求 Java SE 25；Paper 公告确认 26.1 起未混淆服务端 jar，Paper 在 26.1 移除 remapper，Spigot 也转向未混淆 26.1；来源：[Java 26.1](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-1)、[Paper 公告](https://papermc.io/news/1-21-11/)。
- **2026-12-08：Fabric 26.4 破坏性 API 调整。** 26.4 移除 `PoiHelper`（改用原版 `PoiTypes#register`）、`BlockEntityRendererRegistry`、`EntityRendererRegistry`、`ArgumentTypeRegistry`；Fabric API 0.167.0 增加 key mapping contexts；来源：[Fabric 26.4 博文](https://fabricmc.net/2026/12/08/264.html)。
- **2026-12：26.4 数据驱动增强。** 新增 `dispense_behavior` 数据组件、`block_sound_set` 注册表，发射器行为可由数据包定义；来源：[Java 26.4](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-4)、[26.4 RC1](https://www.minecraft.net/en-us/article/minecraft-26-4-release-candidate-1)。

【判断】对“大师工坊”的直接影响：包作者需要按 drop 维护 `pack_format`，Mod 作者需把 Java 25 与未混淆构建作为新基线，插件作者需要区分 Paper 的 API 兼容与 NMS 兼容；26.4 的数据驱动发射器行为是说明“数据包能力边界继续扩大”的具体例子，但不能据此推断所有实体的硬编码行为都会消失。

### 1.5 Java 与 Bedrock 的工程差异

| 维度 | Java Edition | Bedrock Edition | 对开发/运维的含义与来源 |
|---|---|---|---|
| 当前版本 | 26.4.1（热修） | 26.70 | 不能把 26.4.1 与 26.70 写成同一版本号；来源：[Java 26.4.1](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-4-1)、[Bedrock 26.70](https://www.minecraft.net/en-us/article/minecraft--bedrock-edition-26-70-changelog) |
| 公布编号/文档写法 | 26.x | 玩家页 26.70；Creator 文档 `1.26.x` | 同一 drop 的两种写法；来源：[官方编号说明](https://www.minecraft.net/en-us/article/minecraft-new-version-numbering-system)、[Bedrock Creator 文档](https://learn.microsoft.com/en-us/minecraft/creator/)、[1.26.10 更新说明](https://learn.microsoft.com/en-us/minecraft/creator/documents/update1.26.10?view=minecraft-bedrock-stable) |
| 发布说明 | 单独发布 Java 版本文章 | 单独发布 Bedrock changelog | 同 drop 名不保证逐条内容一致；按两个 changelog 分别核对；来源：[Java 26.4](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-4)、[Bedrock 26.70](https://www.minecraft.net/en-us/article/minecraft--bedrock-edition-26-70-changelog) |
| 扩展方式 | Mod：Fabric / NeoForge / Forge；服务端插件：Paper / Spigot / Sponge 等 | Add-on（资源/行为包）、官方 JavaScript Script API | 两套工具链、两套发布/审核生态；来源：[Fabric 文档](https://docs.fabricmc.net/)、[NeoForge 文档](https://docs.neoforged.net/)、[Paper 文档](https://docs.papermc.io/)、[Bedrock Creator 文档](https://learn.microsoft.com/en-us/minecraft/creator/) |
| 脚本/API 例子 | 服务端 API、Fabric API、插件 API | `@minecraft/server` 2.12.0 正式（26.70 更新） | 不要把 Java API 的经验直接套到 Bedrock；来源：[Bedrock 26.70](https://www.minecraft.net/en-us/article/minecraft--bedrock-edition-26-70-changelog) |
| 世界存储 | Anvil，区域文件 `.mca` | LevelDB | 世界编辑/转换工具通常区分两者；来源：[Region file format](https://minecraft.wiki/w/Region_file_format)、[MCA Selector：Bedrock 不支持](https://mcaselector.org/mca-selector-bedrock/) |
| 混淆 | Java 侧 2025 年宣布去混淆，26.1 起服务端 jar 未混淆 | 不适用此 Java 流程 | Java 工具链的 remap/反混淆步骤需按版本切换；来源：[去混淆公告](https://www.minecraft.net/en-us/article/removing-obfuscation-in-java-edition)、[Paper 公告](https://papermc.io/news/1-21-11/) |
| 跨平台联通 | 本次核验未发现官方宣布原版 Java–Bedrock 原生互通 | 同左 | Geyser 提供第三方桥接；商业服务器应另核官方条款；来源：[Geyser](https://modrinth.com/mod/geyser)、[Geyser 官网](https://geysermc.org/) |
| 地图/世界兼容 | Java 世界/地图常用 `.mca` 工具链 | Bedrock 世界为 LevelDB | Amulet 声称同时支持 Java 1.12+ 与 Bedrock 1.7+；MCA Selector 仅 Java；来源：[Amulet](https://amulet.team/)、[MCA Selector](https://mcaselector.org/mca-selector-bedrock/) |

机制层面的差异（红石、生物行为、方块更新等）需要针对具体条目查 Minecraft Wiki 与两个版本的 changelog；本报告不把“同 drop 名”当作“同机制代码”。

## 2. 公共知识库与工具盘点

### 2.1 官方一手来源

| 名称 | URL | 用途 | 性质/可信度 | 维护状态（核验日）与注意 |
|---|---|---|---|---|
| Minecraft.net 版本文章 | [26.4 示例](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-4) | drop / 热修完整说明，包含技术改动 | 官方一手；高 | 更新到 26.4.1（2026-12-17）；按具体版本页查 |
| 版本清单 Version Manifest | [version_manifest_v2.json](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json) | 机器可读的 latest release/snapshot、版本时间和下载链接 | 官方一手；高 | 核验日 `latest.release=26.4.1`；其发布日期 2026-12-17；不要根据网页缓存猜 |
| Java 版本元数据 | [piston-meta 根](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json) | 具体版本 JSON、asset index、libraries | 官方一手；高 | 需要版本 JSON 时从 manifest 里的 URL 获取 |
| Bedrock Creator 文档 | [learn.microsoft.com/minecraft/creator](https://learn.microsoft.com/en-us/minecraft/creator/) | Add-on、Script API、Creator 工具与版本说明 | 官方一手；高 | 可访问；页面示例使用 `1.26.x` 前缀（如 1.26.10） |
| Minecraft Feedback | [feedback.minecraft.net](https://feedback.minecraft.net/hc/en-us) | 官方建议/反馈/支持入口 | 官方平台；平台内容为 UGC | 搜到 2026-10 的反馈帖；和 Mojira 用途不同 |
| Mojira | [bugs.mojang.com](https://bugs.mojang.com/) | 官方 Java 版 Bug Tracker | 官方平台；高 | 用于查已有 bug；受登录与访问策略影响 |
| 官方编号说明 | [minecraft-new-version-numbering-system](https://www.minecraft.net/en-us/article/minecraft-new-version-numbering-system) | 2026 年起版本号规则 | 官方一手；高 | 版本路线图的基线 |
| 官方前瞻文章 | [twitchcon-gamedrop-features](https://www.minecraft.net/en-us/article/twitchcon-gamedrop-features) | 2027 Q1 计划内容 | 官方一手；高 | 未来计划，不是当前已发布事实 |

【判断】Java 侧没有一个面向全部历史版本、功能等价的官方“Creator 文档”站；本次能核验的 Java 一手信息主要是版本文章、功能页、版本清单和数据生成器产物。写 Java 技术文档时，官方发布说明 → 社区 Wiki / 数据报告 → 项目文档的交叉验证链通常比单一来源可靠。

### 2.2 社区知识库与机器可读数据

| 名称 | URL | 用途 | 性质/可信度 | 维护状态（核验日）与注意 |
|---|---|---|---|---|
| Minecraft Wiki | [minecraft.wiki](https://minecraft.wiki/) | 机制、方块/物品、格式、版本历史、教程 | 社区维护；高采用率，但不是 Mojang 官方 | 活跃；例如 [Java 26.4](https://minecraft.wiki/w/Java_Edition_26.4)、[Region file format](https://minecraft.wiki/w/Region_file_format) 等页面可用；关键数据再对官方页 |
| misode/mcmeta | [github.com/misode/mcmeta](https://github.com/misode/mcmeta) | 由官方数据文件生成的 registry、tag、recipe、loot 等机器可读登记 | 社区维护；生成物来自官方数据，质量高 | 活跃；版本目录覆盖 26.x；GitHub API 对匿名请求可能 403，不代表失效 |
| Misode 版本/生成器 | [misode.github.io](https://misode.github.io/) | 版本 diff、数据包/命令/战利品表生成 | 社区工具；高 | 核验日 [versions 页](https://misode.github.io/versions/) 含 26.4 RC，如 [26.4-rc-2 diff](https://misode.github.io/versions/?id=26.4-rc-2&tab=diff)；生成结果仍需游戏内验证 |
| mcasset.cloud | [mcasset.cloud](https://mcasset.cloud/) | 下载原版资源文件（纹理、模型等） | 非官方；资源提取 | HTTP 200；源码 [InventivetalentDev/mcasset.cloud](https://github.com/InventivetalentDev/mcasset.cloud)；资产仓库 [minecraft-assets](https://github.com/InventivetalentDev/minecraft-assets) 于 2026-12-11 有 push；注意资源使用条款与版本 |
| GTMC（Graduate Texts in Minecraft） | [techmc.wiki/zh](https://www.techmc.wiki/zh) | 技术 Minecraft 的体系化教材/文章 | 社区编写；中高 | 版本 v2.16.0，25 篇文章、12 位作者，2026-12 仍在修订；仓库 [techmc-wiki/gtmc](https://github.com/techmc-wiki/gtmc) |
| MCStacker | [mcstacker.net](https://mcstacker.net/) | Java 命令生成（实体/物品/方块等） | 社区工具；中高 | 首页标题为 “MCStacker for Minecraft Java Edition 26.4”；支持 1.12 起；免费在线版，离线/Deluxe 为付费 |
| Vanilla Tweaks | [vanillatweaks.net](https://vanillatweaks.net/) | 原版数据包/资源包微调选择器 | 社区工具；高采用率 | 可在数据包/资源包制作前查看选项；本报告未逐项核验其 26.4.1 兼容性 |

### 2.3 平台与加载器 / 服务端文档

| 名称 | URL | 用途 | 性质/可信度 | 维护状态（核验日）与注意 |
|---|---|---|---|---|
| Modrinth | [modrinth.com](https://modrinth.com/) | Mod、整合包、数据包、光影、材质、插件的发布与版本元数据 | 平台官方；项目内容为 UGC | 活跃；[API](https://api.modrinth.com/) 可查 `game_versions`；不等于运行时兼容证明 |
| CurseForge | [curseforge.com/minecraft](https://www.curseforge.com/minecraft) | 最大的综合 Mod/整合包库之一 | 平台官方；内容为 UGC | 活跃；大型内容包常在 CurseForge 先行；页面可能给旧 `legacy.curseforge.com` 链接 |
| Hangar | [hangar.papermc.io](https://hangar.papermc.io/) | PaperMC 的插件/代理插件发布平台 | 平台官方；页面标识 Open Beta | 活跃；页面已列 1.8–26.4.1 的插件；用于 Paper/Velocity/Waterfall；不是 Mod 平台 |
| Paper 文档 | [docs.papermc.io](https://docs.papermc.io/) | Paper 服务端开发文档、数据组件 API | 项目官方；高 | 26.1 起去混淆生态；[数据组件 API](https://docs.papermc.io/paper/dev/data-component-api/index.md)；结合 [Paper 新闻](https://papermc.io/news/1-21-11/) |
| SpigotMC | [spigotmc.org](https://www.spigotmc.org/) | Spigot 服务端与插件社区 | 项目官方；高 | 2026-12-22 首页更新说明 26.4.1 应与 26.4 插件 100% 兼容；API 驱动插件优先 |
| Sponge 文档 | [docs.spongepowered.org](https://docs.spongepowered.org/stable/en/) | Sponge 服务端/插件 API 文档 | 项目官方；高 | 26.4 仍在 RC 阶段；[SpongeVanilla 下载](https://dl.spongepowered.org/spongevanilla)、[26.4 状态 issue](https://github.com/SpongePowered/Sponge/issues/4340) |
| Fabric Wiki | [wiki.fabricmc.net](https://wiki.fabricmc.net/) | Fabric 生态社区知识库 | 社区；中高 | 与官方文档并用；教程中的版本需按当前游戏版本核对 |
| Fabric 文档 | [docs.fabricmc.net](https://docs.fabricmc.net/) | Fabric 官方安装、开发、更新说明 | 项目官方；高 | [26.4 博文](https://fabricmc.net/2026/12/08/264.html) 于 2026-12-08 发布；Fabric API 0.167.0 |
| NeoForge 文档 | [docs.neoforged.net](https://docs.neoforged.net/) | NeoForge 安装、开发文档 | 项目官方；高 | 活跃；26.4 port [#3748](https://github.com/neoforged/NeoForge/pull/3748) 于 2026-12-08 合并，26.4.1 [#3855](https://github.com/neoforged/NeoForge/pull/3855) 于 2026-12-17 合并 |
| Architectury 文档 | [docs.architectury.dev](https://docs.architectury.dev/api/getting-started/setup/) | 多加载器开发基础 | 项目官方；中高 | 记录 26.1+ 使用 Java 25、loom-no-remap；API 23.3 当前支持 26.4.1 |
| Sponge / Spigot 等旧站提醒 | 见上 | 版本/安装说明 | 项目官方 | Spigot/Sponge 的生态角色仍重要，但新内容包多在 Modrinth/CurseForge；不要混用 loader |

### 2.4 协议、数据与工具

| 名称 | URL | 用途 | 性质/可信度 | 维护状态（核验日）与注意 |
|---|---|---|---|---|
| minecraft-data | [github.com/PrismarineJS/minecraft-data](https://github.com/PrismarineJS/minecraft-data) | 游戏数据、协议数据结构（Node 生态） | 社区；高采用率 | 最新 release [3.120.0](https://github.com/PrismarineJS/minecraft-data/releases/tag/3.120.0)（2026-12-13）；26.4 数据 PR #1358/#1359 在核验日 open；[第三方 fork](https://github.com/HYPExMon5ter/minecraft-data) 额外加入 26.2–26.4，非官方 |
| PrismarineJS | [github.com/PrismarineJS](https://github.com/PrismarineJS) | Node 的协议、机器人、世界数据基础库 | 社区；高 | 活跃；[node-minecraft-protocol](https://github.com/PrismarineJS/node-minecraft-protocol) 与 [mineflayer](https://github.com/PrismarineJS/mineflayer) 均在 2026-12-18 有 push |
| Minecraft Wiki Protocol documentation | [minecraft.wiki/w/Protocol_documentation](https://minecraft.wiki/w/Protocol_documentation) | Java 协议入口；并列 Bedrock 网络协议/LevelDB 入口 | 社区；高 | 核验日页面可访问，列出 Bedrock 网络协议与 Level format 资料；协议细节随版本变 |
| MCA Selector | [mcaselector.org](https://mcaselector.org/) | Java 区域文件 `.mca` 的浏览/选择/导出/删除 | 社区工具；中高 | 活跃；[GitHub](https://github.com/Querz/mcaselector) 2026-12-24 有 push；[明确不支持 Bedrock](https://mcaselector.org/mca-selector-bedrock/) |
| Amulet Map Editor | [amulet.team](https://amulet.team/) | 跨版本/跨平台世界编辑工具 | 社区工具；中高 | [GitHub](https://github.com/Amulet-Team/Amulet-Map-Editor) 2026-12-22 有 push；站点声称支持 Java 1.12+ 与 Bedrock 1.7+ |
| NBTExplorer | [github.com/jaquadro/NBTExplorer](https://github.com/jaquadro/NBTExplorer) | NBT 编辑 | 社区工具；中 | 最后 push 2023-12-25；旧但基础应急可用；建议配合更活跃工具交叉验证 |

## 3. 分领域值得长期跟踪的项目

> **读取口径**：第 3 节的“支持版本”来自各项目在 Modrinth 的版本标签（核验日 2026-12-27）；“最近活动”指项目 API 的更新时间，仅代表活跃度，不等同于“每个文件都支持最新版”。“—”表示没有可核验的版本结论。标 ⚠ 的项目不是不能用，而是截至核验日尚未看到最新主线版本支持，放进 26.4.1 生产环境前必须实测。

### 3.1 整合包

| 项目 | 链接 | 支持版本 / 最近活动 | 值得跟踪的理由 |
|---|---|---|---|
| Fabulously Optimized | [Modrinth](https://modrinth.com/modpack/fabulously-optimized) | 26.4.1；2026-12-19 | 性能优化整合包，本次抽样中版本跟进最快，适合作 26.x 基线实例 |
| Sodium Plus | [Modrinth](https://modrinth.com/modpack/sodiumplus) | 26.3 | 更精简的性能整合包，观察其相对 FO 的取舍 |
| Vanilla Perfected | [Modrinth](https://modrinth.com/modpack/vanilla-perfected) | 26.3 | 原版体验 + 性能的整合包，适合比较“轻量 modpack”路线 |
| Cobblemon Official Modpack [Fabric] | [Modrinth](https://modrinth.com/modpack/cobblemon-fabric) | 1.21.1 | 宝可梦大型内容包，长期更新；反映内容型整合包的版本滞后 |
| Prominence II: Hasturian Era | [Modrinth](https://modrinth.com/modpack/prominence-2-fabric) | 1.20.1；2026-12-23 | 任务线/RPG 内容整合包，社区维持活跃 |
| Better MC [FABRIC] - BMC2 | [Modrinth](https://modrinth.com/modpack/better-mc-fabric-bmc2) | 1.20.1 | 冒险/探索型大包，长期稳定代表 |
| All the Mods 10 | [CurseForge](https://www.curseforge.com/minecraft/modpacks/all-the-mods-10) | 1.21.1；页面 2026-12-08 更新 | 大型科技整合包，CurseForge 主阵地；用于观察 1.21.1 的延续周期 |
| Create: Astral | [CurseForge](https://www.curseforge.com/minecraft/modpacks/create-astral) | 1.18.2；v2.1（2026-08） | Create 天空岛整合包代表，长维护但版本锁定 |
| Create: Above & Beyond | [CurseForge](https://www.curseforge.com/minecraft/modpacks/create-above-and-beyond) | 页面列多个版本分支；按所选分支 | 经典 Create 任务型整合包；有 Wiki/视频积累，需按页面选择 Classic/新版 |

【判断】“内容整合包仍停在 1.20.1 / 1.21.1，优化与工具链先上 26.x”是当前生态主节奏。做“大师工坊”实例时至少准备两个基线：最新版工具实例（26.4.1）与内容型实例（1.21.1 / 1.20.1）。

### 3.2 世界生成数据包

| 项目 | 链接 | 支持版本 / 最近活动 | 值得跟踪的理由 |
|---|---|---|---|
| Terralith | [Modrinth](https://modrinth.com/mod/terralith) | 26.4.1；2026-12-23 | Stardust Labs 的大规模地形/群系重做，长期高采用率 |
| Nullscape | [Modrinth](https://modrinth.com/mod/nullscape) | 26.4.1；2026-12-17 | End 维度重做，观察 End 玩法与世界生成方向 |
| Incendium: Reignited | [Modrinth](https://modrinth.com/mod/incendium) | 26.4.1；2026-12-27 | Nether 重做的新条目；与 Incendium Legacy 的关系需以项目页为准 |
| Incendium Legacy | [Modrinth](https://modrinth.com/mod/incendium-legacy) | 26.3 | 已长期维护的 Incendium 旧线，适合需要稳定版本时 |
| Dungeons and Taverns | [Modrinth](https://modrinth.com/mod/dungeons-and-taverns) | 26.4；2026-11-18 | 结构生成覆盖广，常与地形包组合 |
| Towns and Towers | [Modrinth](https://modrinth.com/mod/towns-and-towers) | 26.4；2026-10-27 | 村庄/塔类结构包，长期活跃 |
| Tectonic | [Modrinth](https://modrinth.com/mod/tectonic) | 26.3；2026-12-09 | 地形尺度改造，适合作为地形包组对照 |
| Geophilic | [Modrinth](https://modrinth.com/mod/geophilic) | 26.3；2026-09-25 | 温和的原版增强式群系调整，观察其轻量路线 |

说明：这些条目在 Modrinth 的项目路径以 `/mod/` 呈现，但下载物可用于数据包加载；数据包跨版本升级前应备份世界，并用 `pack_format` 对应检查。26.4 的 Data Pack 版本为 129.0（来源：[26.4](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-4)、[26.4 RC1](https://www.minecraft.net/en-us/article/minecraft-26-4-release-candidate-1)）。

### 3.3 大型地图

| 项目 | 官方入口 | 类型与平台 | 值得跟踪的理由 |
|---|---|---|---|
| Greenfield | [greenfieldmc.net](https://www.greenfieldmc.net/) | Java 城市地图 | 长期城市建造地图，示例价值在超大规模规划与建筑 |
| BuildTheEarth | [buildtheearth.net](https://buildtheearth.net/) | Java 1:1 地球社区项目 | 观察跨团队协作、项目分工和开放世界构建流程 |
| Drehmal: APOTHEOSIS | [drehmal.net](https://www.drehmal.net/) | 大型冒险/RPG 地图 | 世界观、任务与地图工艺的长期项目案例 |
| Terra Swoop Force | [Noxcrew /tsf](https://noxcrew.com/tsf) | Java + Bedrock，鞘翅竞速冒险 | Noxcrew 经典地图的跨版本重制；来源页说明 Java/Bedrock 均有免费下载（[安装页](https://noxcrew.com/installing-terra-swoop-force)） |

【判断】大型地图的支持版本通常由地图作者决定，而不是跟随最新版；下载页比“最新版本”标签更重要。地图发布目录可用 [Planet Minecraft](https://www.planetminecraft.com/) 与 [MinecraftMaps](https://www.minecraftmaps.com/)，二者是 UGC 发现渠道，版本/兼容性需逐个核对。

### 3.4 服务端插件

| 项目 | 链接 | 支持 26.4.1？ | 值得跟踪的理由 |
|---|---|---|---|
| EssentialsX | [Modrinth](https://modrinth.com/mod/essentialsx) | 是 | 基础指令、经济/管理生态的标准组件之一 |
| LuckPerms | [Modrinth](https://modrinth.com/mod/luckperms) | 是 | 权限管理事实标准之一 |
| WorldEdit | [Modrinth](https://modrinth.com/mod/worldedit) | 是 | 游戏内建造/世界编辑基础工具 |
| WorldGuard | [Modrinth](https://modrinth.com/mod/worldguard) | 是 | 区域保护，常与 WorldEdit 配合 |
| ViaVersion | [Modrinth](https://modrinth.com/mod/viaversion) | 是 | 多客户端版本接入的常用方案 |
| Geyser | [Modrinth](https://modrinth.com/mod/geyser) | 是 | Java–Bedrock 桥接；跨平台运营必须持续跟踪 |
| spark | [Modrinth](https://modrinth.com/mod/spark) | 是 | 服务端性能采样/诊断 |
| CoreProtect | [Modrinth](https://modrinth.com/mod/coreprotect) | 否（最高 26.3 ⚠） | 方块/容器操作审计；本次核验尚未上 26.4 |
| Plan | [Modrinth](https://modrinth.com/mod/plan) | 是 | 玩家统计与服务端分析 |
| Chunky | [Modrinth](https://modrinth.com/mod/chunky) | 是 | 区块预生成，降低首次探索负载 |

补充：SpigotMC 首页在 2026-12-22 说明 26.4.1 与 26.4 插件 100% 兼容；Hangar 已列 26.4.1 的插件版本；Paper 生态从 26.1 起无 remapper。来源：[SpigotMC](https://www.spigotmc.org/)、[Hangar](https://hangar.papermc.io/)、[Paper 公告](https://papermc.io/news/1-21-11/)。

### 3.5 Mod：性能优化

| 项目 | 链接 | 支持版本 / 最近活动 | 值得跟踪的理由 |
|---|---|---|---|
| Sodium | [Modrinth](https://modrinth.com/mod/sodium) | 26.4.1；2026-12-09 | 渲染优化核心，版本跟踪快 |
| Lithium | [Modrinth](https://modrinth.com/mod/lithium) | 26.4.1；2026-12-18 | 游戏逻辑优化，常与 Sodium 组合 |
| ImmediatelyFast | [Modrinth](https://modrinth.com/mod/immediatelyfast) | 26.4.1；2026-12-24 | 立即模式渲染优化 |
| FerriteCore | [Modrinth](https://modrinth.com/mod/ferrite-core) | 26.4.1（版本标签）；2026-03-25 更新文件 | 内存占用优化；版本标签时间线有异常，见文末 |
| C2ME | [Modrinth](https://modrinth.com/mod/c2me-fabric) | 26.4.1（含 alpha/RC 标签）；2026-12-23 | 并发区块生成/加载优化；属进阶项，需实测 |
| EntityCulling | [Modrinth](https://modrinth.com/mod/entityculling) | 26.4.1；2026-12-09 | 跳过不可见实体渲染，服务端/客户端都可受益 |
| Iris Shaders | [Modrinth](https://modrinth.com/mod/iris) | 26.4.1；2026-12-18 | 光影加载器；跟踪光影生态兼容性 |
| ModernFix | [Modrinth](https://modrinth.com/mod/modernfix) | 仅 26.1.2 ⚠；2026-12-27 仍有 26.1.2 更新 | 混合优化包；请等 26.4 主线支持，勿按“项目最近更新”误判 |

### 3.6 Mod：技术/自动化

| 项目 | 链接 | 支持版本 / 最近活动 | 值得跟踪的理由 |
|---|---|---|---|
| Mekanism | [Modrinth](https://modrinth.com/mod/mekanism) | 26.4.1；2026-12-25 | 大型科技/能源/自动化系统 |
| Applied Energistics 2 | [Modrinth](https://modrinth.com/mod/ae2) | 26.4.1；2026-12-20 | 存储与自动化网络的核心技术模组 |
| CC: Tweaked | [Modrinth](https://modrinth.com/mod/cc-tweaked) | 26.4.1；2026-12-26 | 游戏内计算机/脚本自动化 |
| Create | [Modrinth](https://modrinth.com/mod/create) | 官方最新 1.21.1；2026-04-22 | 机械动力生态核心；官方仍未上 26.x，整合包与移植需盯紧 |
| Create 社区 26.4 移植 | [BlackBoxCreations/CreateBeta](https://github.com/BlackBoxCreations/CreateBeta) | 非官方；需自行核验 | 只作生态信号，不把它当作官方支持 |
| Botania | [Modrinth](https://modrinth.com/mod/botania) | 1.20.1；2026-12-24 | 魔法/自动化内容仍在 1.20.1 长线维护 |

### 3.7 Mod：内容/冒险

| 项目 | 链接 | 支持版本 / 最近活动 | 值得跟踪的理由 |
|---|---|---|---|
| Biomes O' Plenty | [Modrinth](https://modrinth.com/mod/biomes-o-plenty) | 26.4；2026-12-20（CurseForge 26.4 文件 2026-12-13） | 经典群系扩展；跨渠道版本可能不同 |
| Twilight Forest | [GitHub](https://github.com/TeamTwilight/twilightforest) | 26.4.1（项目 README）；Modrinth 未列出官方项目 | 长期冒险维度 Mod，GitHub 为主要发布依据之一 |
| Waystones | [Modrinth](https://modrinth.com/mod/waystones) | 26.4.1；2026-12-09 | 传送石碑/探索辅助，长期轻量内容代表 |
| Cobblemon | [Modrinth](https://modrinth.com/mod/cobblemon) | 1.21.1；2026-10-27 | 宝可梦玩法的内容型模组，版本周期长 |
| Alex's Mobs | [Modrinth](https://modrinth.com/mod/alexs-mobs) | 1.20.1；2024-09-07 | 经典生物扩展，但已长期未更新最新主线 ⚠ |
| Farmer's Delight | [Modrinth](https://modrinth.com/mod/farmers-delight) | 1.21.1；2026-08-30 | 料理/农业内容代表，仍以 1.21.1 为主 |

### 3.8 光影

| 项目 | 链接 | 支持版本 / 最近活动 | 值得跟踪的理由 |
|---|---|---|---|
| Complementary Shaders - Reimagined | [Modrinth](https://modrinth.com/shader/complementary-reimagined) | 26.4.1；2026-12-04 | 高采用率光影，26.4.1 兼容性的基准之一 |
| Complementary Shaders - Unbound | [Modrinth](https://modrinth.com/shader/complementary-unbound) | 26.4.1；2026-12-04 | 与 Reimagined 成对观察，生态更新同步 |
| BSL Shaders | [Modrinth](https://modrinth.com/shader/bsl-shaders) | 26.4.1；2026-12-20 | 长期维护的经典风格光影 |
| Solas Shader | [Modrinth](https://modrinth.com/shader/solas-shader) | 26.4.1 | 近期活跃跟进的风格化光影 |
| MakeUp - Ultra Fast | [Modrinth](https://modrinth.com/shader/makeup-ultra-fast-shaders) | 26.4.1；2026-11-29 | 低配/性能取向着影子方向 |
| Photon Shaders | [Modrinth](https://modrinth.com/shader/photon-shader) | 26.3；2026-10-19 | 画质向光影，版本略滞后 |
| Bliss Shaders | [Modrinth](https://modrinth.com/shader/bliss-shader) | 26.4；2025-11-23 | 较慢更新周期，观察高画质光影跟进速度 |
| Rethinking Voxels | [Modrinth](https://modrinth.com/shader/rethinking-voxels) | 仅 1.21.9 ⚠；2025-06-20 | 仍在 1.21 系列；重要警示项 |

### 3.9 材质包

| 项目 | 链接 | 支持版本 / 最近活动 | 值得跟踪的理由 |
|---|---|---|---|
| Fresh Animations | [Modrinth](https://modrinth.com/resourcepack/fresh-animations) | 26.4.1；2026-12-24 | 高流行度实体动画包，资源包版本跟进的观察样本 |
| Fresh Animations: Extensions | [Modrinth](https://modrinth.com/resourcepack/fresh-animations-extensions) | 26.4.1；2026-12-16 | Fresh Animations 的扩展生态，适合成组跟踪 |
| Motschen's Better Leaves | [Modrinth](https://modrinth.com/resourcepack/better-leaves) | 26.4.1；2026-09-15 | 经典树叶细节包，覆盖范围广 |
| Fast Better Grass | [Modrinth](https://modrinth.com/resourcepack/fast-better-grass) | 26.4.1；2026-09-16 | 轻量草方块侧面优化 |
| Low On Fire | [Modrinth](https://modrinth.com/resourcepack/low-on-fire) | 仅 26.4.1-rc-4 ⚠；2026-06-19 | 降低火焰遮挡；正式版支持未确认 |
| Dramatic Skys | [Modrinth](https://modrinth.com/resourcepack/dramatic-skys) | 仅 26.4 快照 ⚠；2026-09-19 | 天空材质；正式版未列出，需注意 |

26.4 的 Resource Pack 版本为 104.0（来源：[Java 26.4](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-4)、[Wiki 26.4](https://minecraft.wiki/w/Java_Edition_26.4)）。

### 3.10 红石、生电社区与工具

| 名称 | 链接 | 类型/状态 | 值得跟踪的理由 |
|---|---|---|---|
| GTMC（Graduate Texts in Minecraft） | [techmc.wiki/zh](https://www.techmc.wiki/zh) | 社区教材；v2.16.0，2026-12 修订 | 从零散视频到体系化教材的中文/英文入口 |
| SciCraft | [YouTube @SciCraft](https://www.youtube.com/@SciCraft) | 邀请制技术服务器；公开视频/直播 | 长期大规模技术工程与农场设计的参照；官方独立站点未能确认 |
| r/technicalminecraft | [Reddit](https://www.reddit.com/r/technicalminecraft/) | 社区论坛；UGC | 讨论、验证与复现实验的集散地；帖子质量需甄别 |
| Gnembon / Carpet 生态 | [Wiki 条目](https://minecraft.wiki/w/Gnembon) | 技术社区人物与工具入口 | Gnembon 是 SciCraft 活跃成员；Wiki 页可作人物/工具链索引 |
| Carpet | [Modrinth](https://modrinth.com/mod/carpet) | 26.4.1；2026-12-20 | 服务端技术控制（carpet 规则/调试）；生电实验基础设施 |
| Litematica | [Modrinth](https://modrinth.com/mod/litematica) | 26.4.1；2026-12-20 | 投影/建造辅助 |
| MiniHUD | [Modrinth](https://modrinth.com/mod/minihud) | 26.4.1；2026-12-18 | 显示 FPS、方块信息等调试信息 |
| Tweakeroo | [Modrinth](https://modrinth.com/mod/tweakeroo) | 26.4.1；2026-12-18 | 客户端机制/操作微调，生电常用 |
| Xaero's Minimap / World Map | [Minimap](https://modrinth.com/mod/xaeros-minimap) / [World Map](https://modrinth.com/mod/xaeros-world-map) | 26.4.1；2026-12-17 | 地图/路点；大规模工程的空间管理 |

【判断】SciCraft 的产出以成员公开视频和直播为主，公开追随者应从“设计动机—版本—可复现性”而非“最终农场”入手；SciCraft 官方站点未能在本次核验中确认，建议不把任何非其官方入口的个人站当作官方。

### 3.11 架构、格式与数据工具

| 主题 | 资源/项目 | 链接 | 价值与维护状态 |
|---|---|---|---|
| Anvil 区域文件 | Minecraft Wiki: Region file format | [页面](https://minecraft.wiki/w/Region_file_format) | Java 世界存储基础（`.mca`）；社区 Wiki，随版本更新 |
| Anvil 工具 | MCA Selector | [网站](https://mcaselector.org/) / [GitHub](https://github.com/Querz/mcaselector) | 活跃；适合批量区块操作；仅 Java，不支持 Bedrock（[说明](https://mcaselector.org/mca-selector-bedrock/)） |
| 跨平台世界编辑 | Amulet Map Editor | [官网](https://amulet.team/) / [GitHub](https://github.com/Amulet-Team/Amulet-Map-Editor) | 支持 Java 与 Bedrock 世界；2026-12-22 有 push |
| NBT | Minecraft Wiki: NBT format | [页面](https://minecraft.wiki/w/NBT_format) | Java 数据标签与命令/NBT 基础；社区 Wiki |
| NBT 编辑 | NBTExplorer | [GitHub](https://github.com/jaquadro/NBTExplorer) | 老牌 NBT 编辑器；最后 push 2023-12-25，更新慢 |
| 包格式/数据版本 | Minecraft Wiki: Pack format、Data version | [Pack format](https://minecraft.wiki/w/Pack_format) / [Data version](https://minecraft.wiki/w/Data_version) | 查每个版本的 `pack_format` 与 data version；26.4：Data Pack 129.0、Resource Pack 104.0、data version 5136、protocol 778（[Wiki 26.4](https://minecraft.wiki/w/Java_Edition_26.4)） |
| 数据组件 | Minecraft Wiki: Data components | [页面](https://minecraft.wiki/w/Data_components) | 命令/物品组件基础；26.4 新增 `minecraft:dispense_behavior`（[官方](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-4)）；Paper 的数据组件 API 见 [文档](https://docs.papermc.io/paper/dev/data-component-api/index.md) |
| 数据驱动注册表 | 26.2 `sulfur_cube_archetype`、26.4 Data Pack 129.0 | [26.2](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-2)、[26.4 RC1](https://www.minecraft.net/en-us/article/minecraft-26-4-release-candidate-1) | 观察“可从数据包定义的游戏行为”边界；官方发布说明优先 |
| Java 协议 | Minecraft Wiki: Java Edition protocol | [页面](https://minecraft.wiki/w/Java_Edition_protocol) | 协议包与数据版本；社区维护，版本变更需对照官方/生成数据 |
| Bedrock 网络/存储 | Minecraft Wiki: Protocol documentation | [页面](https://minecraft.wiki/w/Protocol_documentation) | 文档页同时指向 Bedrock 网络协议与 Level format 资料；社区 Wiki |
| 机器可读报告 | mcmeta / Misode 版本 diff | [mcmeta](https://github.com/misode/mcmeta)、[Misode versions](https://misode.github.io/versions/) | 查登记表、标签、配方、战利品表变化；26.4 RC 可用 |
| 协议数据实现 | minecraft-data / PrismarineJS | [minecraft-data](https://github.com/PrismarineJS/minecraft-data)、[PrismarineJS](https://github.com/PrismarineJS) | 客户端/机器人/协议工具；26.4 数据 PR 仍待合并，见文末 |

## 4. “Minecraft 大师”学习路径与信息源分级

以下路径面向“能独立完成一个可验证、可维护、可发布的 Minecraft 项目”的目标，而不是背配方。12 周只是首轮建议；【判断】与个人方向有关。

### 4.1 能力阶梯

| 阶段 | 目标 | 主要来源/工具 | 验收产物（建议） |
|---|---|---|---|
| 0. 版本与来源卫生 | 能在 10 分钟内回答“当前 Java/Bedrock/drop/包格式是什么，依据是什么” | 官方版本页、版本清单、编号说明；[26.4](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-4)、[manifest](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json) | 一份 `version-matrix`：Java/Bedrock 版本、drop 名、Java 运行时、Data Pack/Resource Pack 版本、协议号、数据版本 |
| 1. 原版机制与命令 | 熟练用命令表达实体/物品/方块属性并验证 | Minecraft Wiki、MCStacker、Misode；[Wiki](https://minecraft.wiki/)、[MCStacker](https://mcstacker.net/)、[Misode](https://misode.github.io/) | 一个数据包/命令示例，含 NBT 或数据组件，并附版本兼容说明 |
| 2. 数据包与世界生成 | 理解 `pack_format`、registry、loot table、结构/群系生成 | 26.4 官方技术页、Misode/mcmeta、Terralith/Nullscape 等项目下载 | 一个能在 26.4.x 加载的数据包；写出对 1.21.x 的兼容差异 |
| 3. Mod / 插件开发 | 能搭起最小可运行工程并定位版本破坏点 | Fabric/NeoForge/Paper 官方文档；[Paper 公告](https://papermc.io/news/1-21-11/)、[Fabric 26.4 博文](https://fabricmc.net/2026/12/08/264.html) | 一个 Fabric 或 NeoForge Mod + 一个 Paper 插件；在 26.4.1 测试并记录 API 变化 |
| 4. 生电与性能工程 | 能用受控实验验证农场/机制，并读懂性能数据 | GTMC、SciCraft、r/technicalminecraft、Carpet、Litematica、spark | 一份可复现实验记录：游戏版本、种子、规则、基准、结果 |
| 5. 服务端与跨平台 | 能部署并排障多插件服务端，理解 Java–Bedrock 桥接 | Paper/Spigot 文档、LuckPerms、Geyser、ViaVersion、Plan | 一个测试服：Paper 26.4.1 + 基础插件；记录 Bedrock 连接测试和插件版本 |
| 6. 内容生产与发布 | 能把 Mod、数据包、地图、光影、整合包交付到正确平台 | Modrinth/CurseForge/Hangar、Minecraft Feedback/Mojira、项目官方文档 | 一次发布：版本矩阵、兼容说明、许可证、下载/安装页、未确认点 |

### 4.2 建议的 12 周首轮节奏

| 周次 | 重点 | 可验收成果 |
|---|---|---|
| 1–2 | 来源分级与版本矩阵；读 2025–2026 的 drop 说明 | 仓库内 `version-matrix` 初稿；能解释 26.4.1 与 Bedrock 26.70 的差异 |
| 3–5 | 命令、数据包、数据组件；做小型世界生成实验 | 一个 26.4.x 数据包（可包含自定义 `dispense_behavior`）；写清对旧版本的降级策略 |
| 6–7 | Fabric/NeoForge 与 Paper 各做一个最小工程 | 2 个可运行项目；记录 Java 25 / 去混淆带来的构建变化 |
| 8–9 | 生电实验与性能采样 | 一份 Carpet/Litematica 实验；一份 spark 采样结论 |
| 10–11 | 搭 Paper 测试服，接入 Geyser/ViaVersion | 跨版本/跨平台连接记录；插件兼容清单 |
| 12 | 发布与复盘 | 一次可回滚的发布；来源清单与未确认点清单 |

### 4.3 信息源分级

| 级别 | 来源 | 适合回答的问题 | 使用规则 |
|---|---|---|---|
| **A. 一手官方 / 项目官方** | Minecraft.net drop 文章与编号说明、[版本清单](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json)、[Bedrock Creator 文档](https://learn.microsoft.com/en-us/minecraft/creator/)、[Feedback](https://feedback.minecraft.net/hc/en-us)、[Mojira](https://bugs.mojang.com/)、[Fabric 文档](https://docs.fabricmc.net/)、[NeoForge 文档](https://docs.neoforged.net/)、[Paper 文档](https://docs.papermc.io/)、[SpigotMC](https://www.spigotmc.org/)、[Sponge 文档](https://docs.spongepowered.org/stable/en/) | “这个版本改了什么”“官方支持范围是什么”“这个 API 的正式行为是什么” | 版本/官方 API 事实优先；注意发布日期与版本号 |
| **B. 社区权威 / 机器可读数据** | [Minecraft Wiki](https://minecraft.wiki/)、[mcmeta](https://github.com/misode/mcmeta)、[Misode](https://misode.github.io/)、[mcasset.cloud](https://mcasset.cloud/)、[GTMC](https://www.techmc.wiki/zh)、[minecraft-data](https://github.com/PrismarineJS/minecraft-data)、[PrismarineJS](https://github.com/PrismarineJS)、[Modrinth](https://modrinth.com/)、[CurseForge](https://www.curseforge.com/minecraft)、[Hangar](https://hangar.papermc.io/) | “这个字段/机制是什么”“当前有哪些项目”“某个版本文件是否存在” | 机制细节可先查这里；平台版本标签只证明“发布了什么”，不证明“运行稳定”；平台内容是 UGC |
| **C. 二手 / UGC** | 视频、直播、Reddit、论坛、博客、服务器列表、Minecraft 地图站、转载文章 | “别人怎么做”“经验/教程”“找例子” | 需要回到 A/B 核对数字和版本；教程中的旧版本命令/配置尤其容易过期 |

【判断】最可靠的工作流不是“永远只看官方”，而是：先用 A 确定版本和边界，再用 B 补机制和生态，最后用 C 学做法；遇到冲突时 A > B > C。不要把“Minecraft Wiki 被广泛引用”当作“它是 Mojang 文档”，也不要把“平台页面最近更新”当作“支持最新游戏版本”。

### 4.4 每次查证的固定顺序

1. 看 [版本清单](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json) 确认今天的最新 release 与 snapshot。
2. 打开该版本的官方发布页，确认 drop 名、Java 运行时、包格式、已知修复和破坏性改动。
3. 打开项目页面/仓库的版本文件列表，确认它实际支持的游戏版本和加载器；不要只看项目名称或 README 首屏。
4. 用 Minecraft Wiki / Mcmeta / Misode 理解具体字段、注册表和生成数据。
5. 在独立测试世界或测试服务端实测；记录版本矩阵和来源，再发布。

### 4.5 常见误区（附来源）

- **“最新文件”不等于“支持最新游戏版本”**：ModernFix 项目最近仍在更新，但主线只到 26.1.2；[项目页](https://modrinth.com/mod/modernfix)。
- **“项目更新时间”不等于“版本文件发布日期”**：FerriteCore 的 9.0.0 文件标到 26.4.1，但文件日期显示为 2026-03-25；这可能是标签后补或元数据异常，需实测；[项目页](https://modrinth.com/mod/ferrite-core)。
- **“26.4”与“26.70”是不同平台版本号**：Java 26.4.1 与 Bedrock 26.70 不能互换；[编号规则](https://www.minecraft.net/en-us/article/minecraft-new-version-numbering-system)。
- **“26.1 起不用 remap”只说明 Java 服务端 jar 的去混淆**：不代表所有第三方工具的映射/构建流程自动完成；见 [Paper 公告](https://papermc.io/news/1-21-11/)。
- **大型内容整合包的版本普遍滞后**：本次抽样显示 26.4.1 主要在优化/工具包，内容包多在 1.20.1/1.21.1；见 [§3.1](#31-整合包)。
- **Java 与 Bedrock 原版并非默认互通**：常用方案是 Geyser 桥接；[Geyser](https://modrinth.com/mod/geyser)。
- **平台元数据可能比 CurseForge/项目 README 落后**：Twilight Forest 未在 Modrinth 列出官方项目，但 GitHub README 宣称 26.4.1 支持；[GitHub](https://github.com/TeamTwilight/twilightforest)。

## 5. 本次核验日期与未能确认点

### 5.1 核验信息

- **核验日期**：2026-12-27（Asia/Shanghai）。
- **版本核验**：官方发布页 + [Piston Meta 版本清单](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json) 双向交叉核对。26.4.1 为核验时 `latest.release`；26.4.1 官方发布日 2026-12-17。
- **生态核验**：Modrinth API 项目/版本标签、CurseForge 页面、GitHub API/仓库页面、Paper/Fabric/NeoForge/Sponge/Architectury 官方文档。平台支持版本均取核验日的可见标签；可能随作者修改而变化。
- **访问限制**：个别站点对脚本请求返回 403 或超时，这不等同于站点失效；例如 Minecraft Wiki 通过其 API 可访问、页面可通过网页访问。所有关键版本事实仍以官方页/版本清单为准。

### 5.2 未能确认或需要复审的点

1. **Bedrock 26.70 的后续热修**：官方 Bedrock 页面显示 26.70（Deep Freeze）；本次未检索到 26.70.x 或对应的 Bedrock 热修编号。因此“最新 Bedrock 热修”未能确认，不能把 Java 26.4.1 套到 Bedrock 上。
2. **时效边界**：以上“最新”只到 2026-12-27；如果之后出现 26.4.2、27.1 快照/预发布或 Bedrock 新 build，需要重查版本清单与新发布页。
3. **2027 Q1 的 27.1 / 27.10**：目前是官方计划与 Wiki 前瞻；发布日期、版本号和具体功能均可能改变。
4. **Modrinth/CurseForge 标签与真实运行兼容**：本报告的系统性项目数据主要来自 Modrinth API，项目可能只在 CurseForge 更新、或已支持但未打标签。大型内容包尤其如此；见 [Biomes O' Plenty](https://modrinth.com/mod/biomes-o-plenty)（Modrinth 与 CurseForge 版本信息需分开核对）。
5. **FerriteCore 版本标签异常**：其 9.0.0 文件（2026-03-25）标注支持 26.4.1，而 26.4.1 在 2026-12-17 才发布；可能是标签后补、项目版本归档或元数据问题。不要把“文件日期”直接当“发布时间线”的证据，需在 26.4.1 实测。
6. **minecraft-data 的 26.4 支持**：[PR #1358](https://github.com/PrismarineJS/minecraft-data/pull/1358) 与 [PR #1359](https://github.com/PrismarineJS/minecraft-data/pull/1359) 在核验日仍为 open；即使 release 3.120.0 可用，也不等于 26.4 协议/数据完整。第三方 fork 的支持不属于官方。
7. **“没有单一官方 Java 文档站”是本次检索的否定性结论**：本报告未发现覆盖所有 Java 版本的等价官方文档站，但不排除官方未来提供新入口；请以“当前可核验来源”表述为准。
8. **SciCraft 官方独立站点**：`scicraft.org` 虽可返回 HTTP 200，但内容仅约 114 字节；`scicraft.net` 无法访问；本次未能确认可用的官方站点。仅将 [YouTube @SciCraft](https://www.youtube.com/@SciCraft) 作为公开内容入口，频道身份可由页面标题核对；不要据此推断服务器加入方式。
9. **Incendium: Reignited 与 Legacy 的关系**：新条目 `incendium` 与 `incendium-legacy` 的继承/维护关系需项目页进一步确认；本报告只陈述二者的当前版本标签，不推断“官方续作”。
10. **大型地图的版本支持**：Greenfield、BuildTheEarth、Drehmal、Terra Swoop Force 的官网/项目页并未提供统一的“支持 26.4.1”声明；地图版本、数据包依赖、下载量门槛应按安装页逐项核对。
11. **Java–Bedrock 的原生互通**：本报告只确认 Geyser 等第三方桥接可用，未发现官方原版原生互通公告；“未发现”不代表未来不会变化，且商业服务器还要核对各自的服务条款。
12. **Bedrock 机制差异的完整性**：本报告只列出可核验的工程层差异（版本命名、文档、Script API、世界存储、扩展方式），未穷举红石/生物/方块更新等所有机制差异；这些必须按具体主题查两个版本的 changelog 与 Wiki。

### 5.3 已核实并纠正的检索陷阱

- Noxcrew 的 `https://noxcrew.com/creations/terra-swoop-force` 返回 404；应使用官方入口 [https://noxcrew.com/tsf](https://noxcrew.com/tsf) 或安装说明 [https://noxcrew.com/installing-terra-swoop-force](https://noxcrew.com/installing-terra-swoop-force)。
- Solas Shader 的 Modrinth slug 是 `solas-shader`，不是 `solas-shaders`（错误链接会 404）。
- `scicraft.net` 不可用；不要把个人站点或未验证的服务器列表当作 SciCraft 官方入口。
- Bedrock 26.70 官方文章路径带双连字符（`minecraft--bedrock-edition-26-70-changelog`），单连字符版本本次返回 404。
- Minecraft Wiki 页面可作为社区权威资料，但不是 Mojang 官方；平台页面（Modrinth/CurseForge/Hangar）的项目内容属于 UGC。
- Modrinth 的项目类型和路径不一定符合直觉：本次查到的数据包项目页面在 `/mod/` 下；核心项目链接均以 API 返回的 slug 为准。

### 5.4 建议的复核触发条件

- Java 最新 release 变化（26.4.2、27.1 或新快照成为 release），或 Bedrock 出现新版本号；
- Paper 26.4 稳定版、Fabric/NeoForge 对 26.4.1 的新 API 破坏性变更；
- `minecraft-data` 合并 PR #1358/#1359，或发布包含 26.4 数据的版本；
- Create、Cobblemon、Botania 等大型内容项目发布 26.x 主线支持；
- 光影/材质包项目把“仅 RC/快照”标签换成正式 26.4.1 标签；
- 本报告引用的任何项目发布新的主版本或改动许可证/分发渠道。

> 复核时请以 A 级来源（官方发布页、版本清单、项目官方版本文件）重新确认，再把本文件中的版本表整体更新，而不是只改数字。
