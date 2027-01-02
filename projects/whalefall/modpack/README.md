# 鲸落 Whale Fall · 模组清单说明（0.3.0）

> Minecraft Java 1.20.1 · Forge 47.3.1
> 主题：海洋 / 探索 / 死亡转生。自研玩法由数据包承担，本阶段先搭好模组底座与依赖。

## 概览

- **文件数：27** = 19 个显式入选（含本阶段补充的 Ocean's Delight）+ 8 个仅因依赖自动加入。
- **总大小：93,186,432 字节（约 88.87 MiB）**。
- **jar 位置**：`D:\Workspace\Mcproj\.tools\mods-stage\`（临时缓存，不进版本库）。本目录（`projects\whalefall\modpack\`）只保存清单、索引与说明，不放 jar。
- **来源**：仅通过 Modrinth 官方 API（api.modrinth.com）解析版本与依赖；jar 只从 API 返回的官方 CDN 链接（cdn.modrinth.com）下载。**未复制** `F:\1MC1\愚者` 或任何其他本地 jar。
- 每个入选文件都核对过：`forge` + `1.20.1` 可用、优先 release（唯一例外 MezzConfig，见下）；最终 27 个文件全部带有 Modrinth API 的 SHA-1 与 SHA-512。

## 产物文件

| 文件 | 说明 |
| --- | --- |
| `modlist.json` | 模组明细：`generated_at`、`mc`、`forge`、`mods[]`（含 `env_client`/`env_server`、`required`、`dependency_of`、中文 `why`） |
| `modrinth.index.json` | 合法的 Modrinth 整合包索引：`formatVersion=1`、`game=minecraft`、`versionId=0.3.0`、`name=鲸落 Whale Fall`、`dependencies={"minecraft":"1.20.1","forge":"47.3.1"}`、`files[]`（`path="mods/<filename>"`、`hashes{sha1,sha512}`、`env{client,server}`、`downloads=[url]`、`fileSize`） |
| `README.md` | 本说明 |
| `../resourcepack/` | 潮痕材质包源文件（0.3 起）：三件自定义物品图标 + 原版物品模型 override；打包为 `whalefall-<版本>-tide-skins.zip` 并随 mrpack 的 `overrides/resourcepacks/` 分发 |

字段约定：

- `required`：`true` = 本次显式选取的根模组；`false` = 仅作为递归解析出的必需依赖加入。
- `dependency_of`：该 jar 是哪些模组的依赖（父级 slug，逗号分隔）；无父级为 `null`。`Embeddium` 是显式根，同时也是 `Oculus` 的 API required 依赖，因此 `required: true` 且 `dependency_of: "oculus"`。
- `env_client` / `env_server`：按 Modrinth 项目 API 的 `client_side` / `server_side` 映射为 `required` / `optional` / `unsupported`；`modrinth.index.json` 的 `env.client` / `env.server` 与之一致。

## 依赖闭包（自动补齐的 8 个，全部为 `required=false`）

- `jei` → **MezzConfig**（`mezzconfig`）：JEI 的 `mods.toml` 强制 `mezz_config [0.6.10,1.0.0)`；该项目在 Forge 1.20.1 只有 beta 0.7.6。
- `kubejs` → **Rhino**（`rhino`）+ **Architectury API**（`architectury-api`）。
- `quark` → **Zeta**（`zeta`）。
- `yungs-better-ocean-monuments` → **YUNG's API**（`yungs-api`）。
- `supplementaries` → **Moonlight Lib**（`moonlight`）。
- `upgrade-aquatic` → **Blueprint**（`blueprint`）。
- `aquamirae` → **Obscure API**（`obscure-api`）：**Modrinth 版本 API 的 dependencies 未列出它**，但 Aquamirae 6.4.0 的 `META-INF/mods.toml` 声明 `obscure_api [15,)`、`mandatory=true`，属于实际启动必需，因此按 jar 元数据补入（版本 18）。
- `oculus` → **Embeddium**（`embeddium`）：API required 依赖；Embeddium 本身也是显式性能根模组，不重复计数为“仅依赖”。

另由 jar 元数据确认（已在包内满足）：

- `oceans-delight` 强制依赖 `farmersdelight [1.20,1.21)` → Farmer's Delight 已显式选入。
- `embeddium` 提供 `rubidium` 兼容 modId，因此不另外选 Rubidium，避免重复/冲突。

## 模组分组

### 性能与稳定（6）

| 名称（slug） | 版本 | 用途 | 必需性 |
| --- | --- | --- | --- |
| Embeddium（`embeddium`） | 0.3.31+mc1.20.1 | 渲染优化核心，提升帧率并作为 Oculus 的前置 | 显式（亦为 Oculus 依赖） |
| Oculus（`oculus`） | 1.20.1-1.8.0 | 为 Embeddium 提供客户端光影支持 | 显式 |
| FerriteCore（`ferrite-core`） | 6.0.1 | 压缩模型/方块状态内存占用，降低内存压力 | 显式 |
| ModernFix（`modernfix`） | 5.29.2+mc1.20.1 | 修复启动与运行问题并优化加载速度和内存 | 显式 |
| ImmediatelyFast（`immediatelyfast`） | 1.5.7+1.20.4-forge | 优化即时渲染与 UI 批处理，提升客户端帧率 | 显式 |
| Entity Culling（`entityculling`） | 1.12.3 | 剔除视野外实体渲染，降低 GPU 负载 | 显式 |

### 界面与信息（4）

| 名称（slug） | 版本 | 用途 | 必需性 |
| --- | --- | --- | --- |
| Just Enough Items (JEI)（`jei`） | 15.75.0.244 | 查看物品、配方和用途，模组玩法必备 | 显式 |
| MezzConfig（`mezzconfig`） | 0.7.6 | JEI 必需的配置库（仅 beta 可用） | 依赖（jei） |
| Jade 🔍（`jade`） | 11.13.4+forge | 准星指向方块/实体时显示信息，便于探索新内容 | 显式 |
| AppleSkin（`appleskin`） | 2.5.1+mc1.20.1 | 显示饥饿值、饱和度与食物回复，配合农夫乐事 | 显式 |

### 脚本与后续玩法（3）

| 名称（slug） | 版本 | 用途 | 必需性 |
| --- | --- | --- | --- |
| KubeJS（`kubejs`） | 2001.6.5-build.26+forge | 后续自研玩法/事件脚本的扩展基础（Forge 1.20.1 的 2001.x） | 显式 |
| Architectury API（`architectury-api`） | 9.2.14+forge | KubeJS 必需的跨平台 API 前置 | 依赖（kubejs） |
| Rhino（`rhino`） | 2001.2.3-build.10+forge | KubeJS 必需的 JavaScript 脚本引擎 | 依赖（kubejs） |

### 世界、结构与地形（6）

| 名称（slug） | 版本 | 用途 | 必需性 |
| --- | --- | --- | --- |
| Quark（`quark`） | 1.20.1-4.0-462 | 大量原版风格功能、建造与探索细节增强 | 显式 |
| Zeta（`zeta`） | 1.20.1-1.0-31 | Quark 必需的前置库 | 依赖（quark） |
| YUNG's Better Ocean Monuments（`yungs-better-ocean-monuments`） | 1.20-Forge-3.0.4 | 重制并扩展海底神殿结构，强化海洋探索 | 显式 |
| YUNG's API（`yungs-api`） | 1.20-Forge-4.0.6 | YUNG's 结构系列模组的必需 API | 依赖（yungs-better-ocean-monuments） |
| When Dungeons Arise（`when-dungeons-arise`） | 2.1.58-1.20.x | 在主世界与海洋生成大型冒险地牢 | 显式 |
| Terralith（`terralith`） | 2.5.4 | 大规模重做地表与海洋群系地形，扩展探索 | 显式 |

### 海洋、冒险与死亡生存（8）

| 名称（slug） | 版本 | 用途 | 必需性 |
| --- | --- | --- | --- |
| Aquamirae（`aquamirae`） | 6.4.0 | 海洋亡灵主题 Boss、结构与装备，契合海洋/死亡主题 | 显式 |
| Obscure API（`obscure-api`） | 18 | Aquamirae 实际 `mods.toml` 必需前置（Modrinth 元数据未标注） | 依赖（aquamirae） |
| Farmer's Delight（`farmers-delight`） | 1.20.1-1.3.4 | 农作与烹饪系统，支撑海洋食物与生存循环 | 显式 |
| Ocean's Delight（`oceans-delight`） | 1.0.2-1.20 | 农夫乐事的海洋食材扩展，贴合海洋主题（本阶段补充） | 显式 |
| Supplementaries（`supplementaries`） | 1.20-3.1.45-forge | 装饰与实用方块/工具扩展，丰富探索和建造 | 显式 |
| Moonlight Lib（`moonlight`） | 1.20-2.16.41-forge | Supplementaries 必需的前置库 | 依赖（supplementaries） |
| Upgrade Aquatic（`upgrade-aquatic`） | 6.0.3 | 扩展水生生物、珊瑚与海洋装备内容 | 显式 |
| Blueprint（`blueprint`） | 7.1.5 | Upgrade Aquatic 必需的前置库 | 依赖（upgrade-aquatic） |

## 放弃的候选与原因

- **Corail Tombstone**：曾在本阶段选入，但因与自研「落潮」机制冲突而移除——落潮用 `keepInventory` 窗口 + `/kill` 清空随身物品并原地立回潮匣，墓碑模组的死亡钩子可能生成额外墓碑并干扰恢复罗盘语义（对应 `modlist.json` 的 `excluded` 字段，有意排除）。
- **FTB Quests / FTB Teams / FTB Library（及 Item Filters）**：用 Modrinth API 查询 `ftb-quests`、`ftb-teams`、`ftb-library` 及其 `-forge` 变体均返回 404，搜索也没有官方项目，无法在“仅 Modrinth 官方来源”约束下解析或下载任务系统；Item Filters 虽有 beta `2001.1.0-build.53`（仅依赖 Architectury），但它是给 FTB Quests 等模组使用的共享库，并不是任务系统本体，单独选入无法提供任务玩法，故整组放弃。后续如 FTB 官方项目上线 Modrinth 或改用其他来源，可再补齐。
- **Controlling（+ Searchables）**：Controlling 12.0.2 与 Searchables 1.0.3 均有 Forge 1.20.1 release，可用；为守住 28 文件上限并优先海洋/冒险内容而未选。
- **Mouse Tweaks**：Forge 1.20.1 版本 2.25.1 可用；在发现 Aquamirae 的隐藏必需依赖 Obscure API 后，为控制文件数把原本计划中的 Mouse Tweaks 移出，**未包含在最终 28 个文件中**。
- **Timeless**：项目存在，但版本 API 过滤 Forge 1.20.1 后无可用版本，不可用。
- **YUNG's Better Mineshafts / Better Dungeons / Better Strongholds**：分别有 Forge 1.20.1 release 4.0.4 / 4.0.4 / 4.0.3，且 YUNG's API 已在包内；本阶段只保留与海洋主题最直接相关的 Better Ocean Monuments，三者因 28 文件上限未选（可无新增依赖替换后续条目）。
- **Towns and Towers（+ Cristel Lib）**：Towns and Towers 1.12 与 Cristel Lib 1.1.6-forge 均有 Forge 1.20.1 release；需要占 2 个文件名额，未选。参考文件名为 `Towns-and-Towers-1.12-Fabric+Forge.jar`，实际包含 Forge 元数据。
- **Alex's Mobs（+ Citadel）**：Alex's Mobs 1.22.9 与 Citadel 2.6.3 均有 Forge 1.20.1 release，但两者合计约 28.2 MiB、占 2 个文件名额，为体积与数量控制放弃。
- **Deeper and Darker**：`deeperdarker` 有 Forge 1.20.1 release 1.3.3（约 17.8 MiB），主题契合且无 API 必需依赖；因 28 文件上限与体积优先留待下一版。
- **Friends & Foes**：`friends-and-foes-forge` 5.0.9+mc1.20.1 可用（约 5.5 MiB）；因 28 文件上限未选。
- **ProbeJS**：`probejs` 6.0.0-forge 可用（依赖 KubeJS），属于开发期 KubeJS 补全辅助，不是运行必需，本阶段未选。
- **Rubidium**：不单独选入；Embeddium 已提供 `rubidium` 兼容 modId，重复安装会冲突。

## 已知风险与未验证项

1. **完整 27 模组客户端尚未启动实测**：2026-12-31 / 2027-01-01 / 2027-01-02 的 Forge 1.20.1-47.3.1 服务端 E2E 只加载了自研数据包（未装这 27 个模组），验证的是数据包规则，不代表模组组合可启动。模组的实际启动、Mixin、注册表、世界生成与光影效果仍未验证；请先在测试实例中启动并查看 `latest.log`，再进存档。本报告中的 PASS 仅代表静态一致性。
2. **MezzConfig 只有 beta**：JEI 15.75.0.244 强制要求 `mezz_config`，而 Forge 1.20.1 上仅有 beta 0.7.6，属于唯一非 release 条目；若上游变动需优先复核。
3. **ImmediatelyFast 的版本标注**：文件名为 `ImmediatelyFast-Forge-1.5.7+1.20.4.jar`、版本号带 `+1.20.4`，但单个 jar 的 `mods.toml` 声明支持 1.20–1.20.4 / Forge 46+，且已在 Forge 1.20.1 的版本列表中通过筛选；运行时仍需确认无 1.20.1 专有问题。
4. **多版本/多加载器单 jar**：Terralith 2.5.4、When Dungeons Arise 2.1.58-1.20.x 等使用覆盖多个 MC 版本或同时含 Fabric/Forge 元数据的单 jar；静态校验通过（Forge 1.20.1 元数据存在），但未实测。尤其 **Terralith 的 Forge jar 使用 `lowcodefml`（数据包型 modLoader，`loaderVersion="[1,)"`，无 Forge 版本范围声明）**，它依赖 Forge 1.20.1 对 `lowcodefml` 的支持，需在启动时重点确认；若启动报错，优先检查这两者。
5. **MixinExtras 内嵌版本差异**：Aquamirae、ModernFix、Farmer's Delight、Embeddium 等 jar 通过 jar-in-jar 内嵌了不同版本的 MixinExtras（0.3.x–0.5.x）；Forge 的 JarJar 通常会处理，但组合未经实测，若日志出现 MixinExtras 相关冲突，需要核对/替换对应模组版本。
6. **渲染与光影组合**：Oculus + Embeddium + ImmediatelyFast + Entity Culling + ModernFix 尚未用真实光影包测试；如出现画面异常，建议先临时禁用 ImmediatelyFast 或实体剔除做二分排查。
7. **世界生成叠加**：Terralith、When Dungeons Arise、YUNG's Better Ocean Monuments 的地形/结构组合未实测，可能有结构互相穿插或地形冲突；建议用**新世界**验证，旧世界新增世界生成模组通常只影响未生成区块。
8. **数据包与 KubeJS**：KubeJS 仅安装本体，尚未放入自研脚本，也未装 ProbeJS；依赖数据包的自研玩法（死亡转生等）不在本清单内，需要另行实现并测试；KubeJS 与本包其他模组的版本联动未实测。
9. **数量接近上限**：上限 28 个文件，当前 27 个（含 8 个仅依赖，移除墓碑后余 1 个名额）；Aquamirae 的隐藏依赖使文件数 +1，后续再加入 Deeper and Darker 等需先移除现有条目或迁移到其他来源。
10. **Modrinth 整合包索引的环境与内容**：`modrinth.index.json` 声明 Minecraft 1.20.1 与 Forge 47.3.1，启动器需自行准备对应的 Forge 版本；索引本身不写配置或存档，但生成的 `.mrpack` 的 `overrides/` 包含 `datapacks/whalefall` 与 `resourcepacks/whalefall-<版本>-tide-skins.zip`，并附中文使用说明。资源包需在游戏内手动启用。

## 只读自查

校验脚本位于 `D:\Workspace\Mcproj\.tools\mods-stage\validate_modpack.py`，运行时**不写任何文件**，检查：

- `modlist.json` / `modrinth.index.json` 必需字段及互相对应；`modrinth.index.json` 每个 `path` 都能在 `modlist.json` 找到，数量一致；
- 每个入选文件在 `.tools/mods-stage` 存在，且本地 SHA-1 / SHA-512 / 大小与 `modlist.json`、索引及 Modrinth API 一致；
- 通过 Modrinth API 批量核对 version/project、`forge` + `1.20.1`、release 渠道、官方 CDN URL、环境字段，以及 API 的 `required` 依赖闭包；
- 解析每个 jar（含 jar-in-jar）的 `META-INF/mods.toml`，校验 Forge modLoader（`javafml` / 数据包型的 `lowcodefml`）、Forge 47.3.1 / MC 1.20.1 版本范围、重复 modId 与 jar 级强制依赖闭包；
- `projects/` 下不含任何 `.jar`，`.tools/mods-stage/` 中 `.jar` 集合恰好等于清单 27 个文件，无多余下载。

运行：

```powershell
python -X utf8 D:\Workspace\Mcproj\.tools\mods-stage\validate_modpack.py
```

脚本通过时末尾输出 `=== RESULT: PASS ===`。本次交付最近一次运行结果为 **PASS**（27 个文件，移除 Corail Tombstone 后重跑；3 条 warning：MezzConfig 仅 beta、Terralith 同时含 `fabric.mod.json`、Embeddium 既是显式根又是 Oculus 依赖；均已在上述风险/字段约定中说明）。
