# Minecraft 建筑 MCP 旧资料合集清点（2026-12-27）

> **清点对象（只读）**：`D:\Workspace\.agents\worktrees\dsh-e5b7d7ca-430d\minecraft-mcp-build-collection`
> 下文所有相对路径均相对该根目录；没有移动或修改旧目录，没有把大文件复制进新仓库，也没有 git 提交。
> **用途**：为「Minecraft 大师工坊」判断旧合集里哪些内容值得吸收、哪些只保留引用、哪些不要迁入。

## 0. 依据来源与成功判据

**依据来源**

- 目录、文件数、体积：在旧根目录执行只读 PowerShell 枚举（含隐藏文件）；文件数为实际文件个数，字节数为文件长度合计（不是磁盘占用）。
- 仓库清单与元数据：`catalog/selection.json`（87 条）、`catalog/archive_results.json`（87 条）、`catalog/candidates_all.json`（159 条）、`samples/MANIFEST.json`、各归档目录的 `_SOURCE.md`、`README.md`。
- 样例完整性：逐一读取 `samples/` 的 29 个文件，核对大小与 SHA-256，并检查 29 个来源路径是否存在。
- 内容判断：`method/README.md`、`method/tool-surface.md`、`method/authors-and-environment.md`、`sources/findings/*.md`、`samples/README.md` 以及相关 `_SOURCE.md` 的标题、字段与说明。
- 只读边界：没有运行或构建 87 个归档项目，没有加载 Minecraft 客户端，也没有联网复核 2026-12-17 之后的 stars、许可证或默认分支。

**成功判据**

1. 概览数字与实际清点一致，并说明与合集 README 的计数口径差异。
2. 能定位 README、方法架构文档、13 篇专题、样例、87 个归档项目与选择清单。
3. 给出 10 个最值得吸收的文件/目录，带相对路径和一句话说明。
4. 87 个归档项目的主用途分类合计 87，并给出 10 个值得关注的仓库链接。
5. 指出一次性副本/时效性内容，给出「吸收成新文档 / 保留引用 / 不迁移」三类可执行建议。
6. 给出迁入新仓库的最少文件集合，并标注许可与未验证边界。

**本次自检（判据 → 实测 → 结论）**

| 判据 | 实测 | 结论 |
|---|---|---|
| 数字来自实际清点 | 全树 45,955 个文件、1,068,537,556 字节；源码分组 37+19+16+15=87；主用途分类 40+9+1+5+12+5+15=87 | PASS |
| 样例可校验 | `samples/MANIFEST.json` 29 条，29/29 文件大小与 SHA-256 一致；29/29 `source` 路径存在于 `collections/` | PASS |
| 选择清单与归档一致 | `selection.json` 87 条与 `archive_results.json` 87 条 `repo_url` 集合完全一致；归档状态 87/87 为 `ok` | PASS |
| 旧目录未改动 | 本次只执行读取、枚举与哈希计算，没有写入旧目录 | PASS |
| 未验证边界已声明 | 未联网、未运行/构建第三方项目、未加载游戏；第 6 节逐项列明 | PASS（范围已声明） |

---

## 1. 目录结构与规模

### 1.1 顶层文件与目录

| 路径（相对旧根） | 内容 | 文件数 | 大小 |
|---|---|---:|---:|
| `README.md` | 合集总入口：一页结论、导航、口径、来源与许可 | 1 | 9,957 B（9.7 KiB） |
| `PLAN.md` | 2026-12-17 的制作计划与执行记录 | 1 | 2,098 B（2.0 KiB） |
| `catalog/` | 入选清单、159 个候选、归档结果 | 4 | 837,201 B（817.6 KiB） |
| `collections/` | 87 个第三方项目只读归档（含各自 `_SOURCE.md`） | 45,851 | 1,054,316,903 B（1,005.47 MiB，约 1.05 GB） |
| `method/` | 3 份方法/架构文档 + 2 个示例配置 | 5 | 117,582 B（114.8 KiB） |
| `reports/` | `validation.json`（本地校验报告） | 1 | 2,863 B（2.8 KiB） |
| `samples/` | 29 个样例 + `README.md` + `MANIFEST.json` | 31 | 1,226,799 B（1.17 MiB） |
| `sources/` | `findings/`、`github-search/`、`tools/` | 61 | 12,024,153 B（11.47 MiB） |
| **合计** | 含 6 个顶层子目录在内的全树统计 | **45,955** | **1,068,537,556 B（1,019.04 MiB，约 1.07 GB）** |

- 全树目录数 4,278（含 6 个顶层目录，不含根目录自身）。
- 空目录：`collections/03-build-files/`、`sources/_tmp/`。

### 1.2 `collections/` 的源码分组

| 路径 | 定位（README 口径） | 项目数 | 文件数 | 大小 |
|---|---|---:|---:|---:|
| `collections/01-mcp-servers/building/` | 直接建筑/世界编辑的 MCP server、Agent skills、桌面扩展 | 37 | 5,194 | 149,530,874 B（142.6 MiB） |
| `collections/01-mcp-servers/world-and-live/` | 在线世界连接、实机执行、机器人/模组/服务端桥接 | 19 | 10,045 | 200,888,257 B（191.58 MiB） |
| `collections/02-build-engines/` | 可迁移的构建引擎、蓝图/DSL、程序化生成器、研究 | 16 | 16,016 | 286,502,214 B（273.23 MiB） |
| `collections/03-file-formats/` | `.schem` / `.litematic` / `.nbt` / `.mcstructure` / `.mcfunction` 等格式与转换 | 15 | 14,596 | 417,395,558 B（398.06 MiB） |
| `collections/03-build-files/` | 空目录 | 0 | 0 | 0 B |
| **合计** | | **87** | **45,851** | **1,054,316,903 B** |

- `01-mcp-servers/` 合计 15,239 个文件、350,419,131 B；其中 building 目录 37 个项目、world-and-live 目录 19 个项目。
- 归档文件总数 45,764、字节数 1,054,076,572（README、`archive_results.json`、`validation.json` 的口径）**不含** 87 个 `_SOURCE.md`。实际 `collections/` 为 45,764 + 87 = **45,851 个文件**，1,054,076,572 + 240,331 = **1,054,316,903 字节**；两套数字差异已对齐。

### 1.3 README、方法架构、13 篇专题、样例、归档项目、选择清单分别在哪

| 材料 | 位置（相对旧根） | 规模与说明 |
|---|---|---|
| 合集 README | `README.md` | 9,957 B；第 7 行注明快照时间 2026-12-17、87 项目、13 专题、29 样例、3 份方法文档 |
| 方法架构文档 | `method/README.md`、`method/tool-surface.md`、`method/authors-and-environment.md`；辅助：`method/buildspec.minimal.json`、`method/mcp.example.json` | 3 份主文档共 115,956 B；2 个辅助文件共 1,626 B |
| 13 篇专题调研 | `sources/findings/` | 26 个文件（13 Markdown + 13 同名 JSON），共 943,511 B；Markdown 共 472,797 B。逐篇见下表 |
| 样例 | `samples/` | 31 个文件、7 个子目录、1,226,799 B；其中 29 个样例 1,206,947 B（`samples/README.md` 8,039 B + `samples/MANIFEST.json` 11,813 B）；29/29 SHA-256 校验通过 |
| 归档项目 | `collections/` | 87 个项目目录、45,851 个文件、1,054,316,903 B；每个目录含 `_SOURCE.md`；`archive_results.json` 状态全部 `ok` |
| 选择清单 | `catalog/selection.json`（87 条）；`catalog/candidates_all.json` 与 `catalog/candidates_all.csv`（159 条候选）；`catalog/archive_results.json`（87 条归档结果） | `selection.json` 210,632 B；`archive_results.json` 46,263 B；`candidates_all.json` 514,463 B；`candidates_all.csv` 65,843 B |
| 本地校验报告 | `reports/validation.json` | 2,863 B；`checked_at` 2026-12-17T10:59:54Z，19 项通过 / 0 失败（历史运行结果） |
| 原始检索记录 | `sources/github-search/` | 29 个 JSON = 28 个查询 + `_summary.json`，共 11,029,084 B |
| 收集/校验脚本 | `sources/tools/` | 6 个文件、51,558 B：`aggregate_findings.py`、`build_selection.py`、`collect_samples.py`、`download_repos.py`、`github_search.py`、`verify_collection.py` |

**13 篇专题调研逐篇索引**（路径均为 `sources/findings/` 下，同名 `.json` 与之成对）

| # | Markdown 文件 | 字节 | 主题速览（取自文档标题/摘要） |
|---:|---|---:|---|
| 1 | `academic-research-llm-minecraft-building.md` | 40,756 | 学术/研究候选 15 条，含 MineAnyBuild、MineCEraft、Luban、APT、CraftUtopia 等可迁移方法 |
| 2 | `bedrock-crossplatform-building.md` | 33,909 | 基岩版与跨平台建筑工具/命令 |
| 3 | `cn-web-and-readme.md` | 41,938 | 中文社区与网页/README 来源 |
| 4 | `code-search-mcp-patterns.md` | 24,381 | 从代码搜索补充的高置信 MCP 模式与候选 |
| 5 | `community-media-2026-12.md` | 43,599 | 2026-12 社区媒体与教程（Voxelwright AI、Sightbuild、yuniko 博客、Qiita RCIN 等） |
| 6 | `core6-architecture-deepdive.md` | 47,021 | 6 个核心项目的接口级架构深挖 |
| 7 | `github-build-mcp-servers.md` | 30,128 | GitHub 上建筑类 MCP server 扫描 |
| 8 | `longtail-mcp-repos.md` | 39,881 | 长尾 MCP 仓库（18 条） |
| 9 | `mc-build-templates-datasets.md` | 28,654 | 建筑模板、数据集、样例库 |
| 10 | `mcp-design-guides-patterns.md` | 42,011 | MCP 官方规范（2026-07-28）、工具设计、安全、资源/提示模式 |
| 11 | `mcp-registries-awesome-lists.md` | 36,090 | MCP 注册表、收录站与 awesome 列表 |
| 12 | `minecraft-file-formats.md` | 35,732 | 文件格式矩阵与 15 个格式候选 |
| 13 | `transferable-build-engines.md` | 28,697 | 可迁移的构建/生成引擎 15 条（4 core / 9 adjacent / 2 reference） |

> 来源路径：`sources/findings/` 下逐文件；文件大小为本机实测，主题取自各文档标题/摘要。

---

## 2. 可作为「Minecraft 大师工坊」知识底座的 Top 10

按「直接可用的方法/规范材料优先，其次是有代表性的设计样本」排序；每项均有旧根相对路径。

| # | 相对路径 | 大小 | 内容一句话说明 |
|---:|---|---:|---|
| 1 | `method/README.md` | 34,418 B | 合集自研的架构蓝图：BuildSpec → Canonical Volume → Revision/Plan/Job 三层、8–12 个首版工具、plan/job 状态机、五维校验、安全默认与分阶段路线 |
| 2 | `method/tool-surface.md` | 21,813 B | 可直接对照实现的工具面：descriptor、结果/错误封套、resources/prompts、调用序列、版本化与实现检查清单 |
| 3 | `method/authors-and-environment.md` | 59,725 B | 六项目作者的方法论对比、来源矩阵与环境判断框架，适合作为自研设计的「作者/环境思维」底稿 |
| 4 | `sources/findings/core6-architecture-deepdive.md` | 47,021 B | 6 个核心项目的接口级拆解（工具面、数据模型、部署/事务机制），是选择参考实现时的第一手比较 |
| 5 | `sources/findings/minecraft-file-formats.md` | 35,732 B | `.schem`、`.litematic`、`.nbt`、`.mcstructure`、`.mcfunction` 等格式的矩阵、库与准入判断，可直接转成格式选型文档 |
| 6 | `sources/findings/mcp-design-guides-patterns.md` | 42,011 B | MCP 规范与工具/资源/提示设计模式、安全边界的调研汇总，补足协议层视角 |
| 7 | `samples/00-method-notes/vibeschem-buildspec.schema.ts` | 23,575 B | Zod 可执行 BuildSpec schema：字段、默认值、严格校验；是把「设计层规范」落成代码的最直接样本 |
| 8 | `samples/00-method-notes/mc-architect-workspace.md` | 7,169 B | 本地工作区 JSON、revision/HEAD/DEPLOYED 生命周期、plan→deploy、before-image 与测试套件的协议说明 |
| 9 | `samples/00-method-notes/ouranix-mcp-playbook.md` | 15,643 B | 51 个工具的使用规程：原生工具与脚本/Canvas 分工、审计、预览、导出、版本差异、多 agent 区域占用 |
| 10 | `collections/03-file-formats/SpongePowered__Schematic-Specification/` | 52,459 B（6 个文件） | Sponge `.schem` v1–v3 规范目录：v3 定义 gzip NBT 字段、BlockPalette、varint BlockData、BlockEntities、Entities、Biomes，是格式契约的权威参照 |

**备选（不占 Top 10 但值得备查）**：`sources/findings/transferable-build-engines.md`（28,697 B）、`sources/findings/academic-research-llm-minecraft-building.md`（40,756 B）、`sources/findings/bedrock-crossplatform-building.md`（33,909 B）、`samples/MANIFEST.json`（11,813 B，样例出处与哈希）、`method/buildspec.minimal.json`（1,353 B，可改写小例）。

> **许可提醒**：第 7、9 项来自 AGPL-3.0 项目的文档样本，第 10 项所在仓库未声明 LICENSE。本表的「吸收」指提炼要点并注明出处；如果要原样复制到新仓库，请先按第 4.1 节的许可说明处理。

---

## 3. 87 个归档项目

### 3.1 元数据与质量边界

- 快照时间：README 及 `_SOURCE.md` 记录为 **2026-12-17**；仓库自带 87 个 `_SOURCE.md`，`archive_results.json` 87 条全部 `status: ok`。
- 平台：GitHub 86 个 + Gitee 1 个（`Jiasy__061206/yux-mc-skills`）。
- 相关性：core 50 / adjacent 34 / reference 3。
- stars 快照：82 个已知、5 个未知；0 星仓库 19 个；中位数 8；最高 9,409（cabaletta/baritone）；合计 15,871（受两个万级头部项目拉动）。
- 归档目录里未发现 `.git`、`node_modules`、`.venv`、`__pycache__`；部分项目带 `vendor/`、`dist/`、`build/` 目录。
- 以上 stars、许可证、分支均为 2026-12-17 的检索/归档快照，**不代表当前状态**。

### 3.2 主用途分类统计（唯一归类，合计 87）

| 分类 | 数量 | 归类说明 |
|---|---:|---|
| 建筑工具 | 40 | 建筑/世界编辑 MCP、Fabric/服务端桥接、建筑执行器与编辑器（含 Baritone、WorldEdit、WorldEdit-BE、yuniko 等） |
| AI/程序化建筑生成引擎 | 9 | 以生成建筑为核心（LLM 生成、程序化、CraftDAG、Craftmatic 等） |
| 世界生成/世界接口 | 1 | GDMC HTTP 接口（运行时读写世界并生成/放置结构） |
| 数据包/命令函数 | 5 | 以 `.mcfunction` 生成、命令执行、数据包工具为主 |
| NBT/结构读写 | 12 | 各格式的结构/NBT 读写库与规范（含 Sponge 规范） |
| 格式转换/蓝图工具箱 | 5 | 多格式互转、结构引擎与蓝图工具箱 |
| 其他 | 15 | 通用实机机器人/综合助手、皮肤、Blockbench、Wiki/模组知识、体素 AI 研究等 |
| **合计** | **87** | 与 `collections/` 的 87 个项目目录一一对应 |

- 分类依据是 `catalog/selection.json` 的描述、关键特性与本机归档内容；**是本次清单的工作分类，不是上游官方标签**。每个项目只计一次；源码目录分组（37/19/16/15）与本表不同，两套都保留以便交叉检索。
- 「其他」15 个的内部构成：通用实机/机器人综合控制 9 个（`hashk014/Mine-MCP`、`MakkCH/minecraft_mcp`、`InventivetalentDev/minecraft-mcp`、`haksndot/haksnbot-mind`、`Buaichilajiao/minecraft-companion`、`tianyingAquila/minecraft-native-mcp`、`lZiMUl/minecraft-mcp`、`HarjjotSinghh/minecraft-mcp`、`arthur-lemaire/MCPCraft`）；内容/皮肤 1 个（`photo2skin/photo2skin-mcp`）；Blockbench 建模 1 个（`hitzerozero/stonecut-blockbench-mcp`）；参考/知识库 3 个（`L3-N0X/Minecraft-Wiki-MCP`、`OGMatrix/mcmodding-mcp`、`uberswe/createmod-claude`）；体素 AI 研究 1 个（`ChthollySeniorious1105/MCVoxelAI`）。
- 详细逐项列表（含归档路径与链接）见附录 A。

### 3.3 10 个最值得关注的仓库链接

> 选取理由：覆盖格式契约、施工执行、MCP 协议与状态设计、生成后端四个层面；stars 为 2026-12-17 快照，仅作参考，不代表质量排序。

| # | 仓库 | 链接 | 快照 stars | 许可（快照） | 关注理由 |
|---:|---|---|---:|---|---|
| 1 | EngineHub/WorldEdit | <https://github.com/EngineHub/WorldEdit> | 3,559 | GPL-3.0 | Java 版权威建筑编辑工具；`.schem` 读写与编辑操作语义的参照实现 |
| 2 | SIsilicon/WorldEdit-BE | <https://github.com/SIsilicon/WorldEdit-BE> | 436 | GPL-3.0 | 基岩版最成熟的游戏内编辑工具之一，TypeScript 实现，可作跨平台施工层参照 |
| 3 | SpongePowered/Schematic-Specification | <https://github.com/SpongePowered/Schematic-Specification> | 59 | 未声明 | `.schem` v1–v3 文本规范，格式实现前应先对齐的契约 |
| 4 | SmylerMC/litemapy | <https://github.com/SmylerMC/litemapy> | 89 | GPL-3.0 | Python 读写 `.litematic` 的库，自带测试样例并提供与 Sponge NBT 的互转 |
| 5 | cabaletta/baritone | <https://github.com/cabaletta/baritone> | 9,409 | LGPL-3.0 | `#build` 加载 `.schem`/`.schematic`/`.litematic`，是长任务施工、寻路与恢复机制的参照 |
| 6 | yuniko-software/minecraft-mcp-server | <https://github.com/yuniko-software/minecraft-mcp-server> | 853 | Apache-2.0 | 影响力最大的 Mineflayer MCP 之一，可参考工具面与实机执行约束 |
| 7 | SimoneRecchia/minecraft-schematic-lab（VibeSchem） | <https://github.com/SimoneRecchia/minecraft-schematic-lab> | 8 | AGPL-3.0 | BuildSpec → 编译 → 预览 → 导出 + 红石仿真 + MCP 的完整设计样本 |
| 8 | chthollyseniorious1105/ouranix | <https://github.com/chthollyseniorious1105/ouranix> | 14 | AGPL-3.0 | 事务化 MCP 设计样本：`dry_run`、`op_id`、`expected_revision`、区域锁（region lock）与审批闭环 |
| 9 | AnctyEnly453/mc-architect-mcp | <https://github.com/AnctyEnly453/mc-architect-mcp> | 18 | MIT | 工作区 JSON 与 revision/HEAD/DEPLOYED 生命周期，适合部署与协作建模 |
| 10 | CyniaAI/BuilderGPT | <https://github.com/CyniaAI/BuilderGPT> | 164 | Apache-2.0 | LLM 生成 `.schem`/`.mcfunction` 的后端参考，可补足「生成层」经验 |

**值得一并备查（低星但相关）**：`FundamentalLabs/minecraft-mcp`（78★，MIT，30 个 Mineflayer 技能）、`Justcnds/mc-ai-builder`（77★，GPL-3.0，自然语言/图片 → 预览与多格式导出）、`sloimayyy/mcschematic`（78★，Apache-2.0，Python `.schem` 生成库）、`Schem-at/Nucleation`（32★，MIT，Rust 多格式结构引擎）、`Niels-NTG/gdmc_http_interface`（29★，MIT，运行时世界 HTTP 接口）、`amenti-labs/vibecraft`（109★，MIT，MCP + Fabric 模组 + WorldEdit 桥接）、`guapi-exe/McSTools`（176★，AGPL-3.0，多格式蓝图工具箱）。

---

## 4. 一次性副本、时效性内容与三类处置建议

### 4.1 判定与证据

1. **全合集都是 2026-12-17 时点快照。** 87 个归档项目没有构建、运行或实机验证；README 与 `validation.json` 也明确记录了「未运行/未在游戏客户端逐一加载」。因此任何「当前最新」「已验证可用」的说法都不能从这里直接得出。
2. **`samples/` 是 convenience copy（二次副本）。** 29 个样例的来源路径全部仍在 `collections/` 中（29/29 存在），文件大小与 SHA-256 也全部匹配（29/29）。它们方便直接看格式，但不是独立证据；再整目录复制到新仓库会形成第三份副本。
3. **`_SOURCE.md` 与 `archive_results.json` 双重记录同一套出处。** 87 个 `_SOURCE.md` 共 87 个文件、240,331 B；`archive_results.json` 46,263 B。两者可互相校验，但新仓库只需保留一个引用索引，不必镜像 87 个 `_SOURCE.md`。
4. **`sources/github-search/` 是检索流水，不是知识。** 29 个 JSON、11,029,084 B（约 11.0 MiB）；其中 28 个查询结果 + 1 个汇总。另 `candidates_all.json` 514,463 B 与 `.csv` 65,843 B 为 159 个去重候选的原始记录。
5. **体积集中在少数归档的媒体与构建产物。** 最大的 11 个归档共 919,815,729 B，占 `collections/` 的 **87.2%**（26,877 个文件）。按扩展名统计的媒体/压缩包共 **11,177 个文件、436,811,977 B（416.6 MiB）**，占 `collections/` 约 **41.4%**：PNG 10,240 个 / 约 128.0 MiB，GIF 41 个 / 约 125.8 MiB，JPG 861 个 / 约 106.3 MiB，ZIP 9 个 / 约 21.0 MiB，MP4 4 个 / 约 20.1 MiB，WASM 2 个 / 约 14.2 MiB，JAR 20 个 / 约 1.0 MiB。
   - 具体大文件举例：`collections/02-build-engines/ForestOfLight__Construct/demo.gif`（61.7 MB）；`collections/03-file-formats/jasonlikeminecraft__WaterStructureCpp/tests/fixtures/private_formats/Flight to the citadel .schem`（40.6 MB）与 `麦迪维尔等候大厅.schematic`（29.0 MB）；`collections/02-build-engines/CyniaAI__BuilderGPT/public/Faithful 64x - Release 10.zip`（17.2 MB）；`collections/03-file-formats/Schem-at__Nucleation/docs/` 总 131.3 MB（含 `hero.gif` 15.1 MB、`nucleation.wasm` 14.0 MB）；`collections/01-mcp-servers/world-and-live/GitHub-Zero123__mcdk-assistant/knowledge/` 96.0 MB（`player.3.animation.json` 17.1 MB）；`collections/02-build-engines/tribixbite__craftmatic/web/` 69.9 MB、`output/` 49.5 MB、JPG 共 98.8 MB；`collections/03-file-formats/guapi-exe__McSTools/src-tauri/schematic/out.nbt`（9.4 MB）；`collections/03-file-formats/JaylyDev__nbt-to-mcstructure/` 的 `blocksJ2B.json`（7.5 MB，根目录与 `cli/data/` 各一份）。
   - 归档内的依赖目录 `vendor/` 共 5 处：`collections/01-mcp-servers/building/chthollyseniorious1105__ouranix/web/vendor`、`collections/01-mcp-servers/world-and-live/Buaichilajiao__minecraft-companion/vendor`、`collections/02-build-engines/tribixbite__craftmatic/web/public/vendor`、`collections/02-build-engines/yimeng-YM__minecraft-build-design/scripts/mcbuild/vendor`、`collections/03-file-formats/Schem-at__Nucleation/docs/javascripts/vendor`；构建产物 `dist/` 共 3 处：`collections/01-mcp-servers/building/gojue__MoLing-MineCraft/dist`、`collections/01-mcp-servers/building/SimoneRecchia__minecraft-schematic-lab/plugin/server/web/dist`、`collections/01-mcp-servers/world-and-live/tianyingAquila__minecraft-native-mcp/bundled/mcpfabric/dist`。这些是依赖/产物，不是知识资产。注意 `collections/01-mcp-servers/building/gjlmotea__blockhand-mcp/src/domain/build` 是源码领域目录，不是构建产物。
6. **过程文件不应进入知识底座。** `PLAN.md`（2,098 B）、`reports/validation.json`（2,863 B）、`sources/tools/` 6 个脚本（51,558 B）是制作/校验过程记录。6 个脚本的 import 均为 Python 标准库（已核对）；已核对 `verify_collection.py:12` 与 `collect_samples.py:14` 用 `Path(__file__).resolve().parents[2]` 定位合集根，`download_repos.py` 使用命令行参数。其余脚本的跨路径复用未运行验证；如需重建合集再评估，否则只需保留引用。
7. **许可快照需要逐项复核。** 以下是清单/调研记录中的风险项（2026-12-17 快照，未重新核对上游 LICENSE 文件）：
   - 未声明许可：`SpongePowered/Schematic-Specification`、`kirimba1024/structura-core`、`wmill/minecraft-api-mcp`。
   - 许可冲突/仅 README：`soumyacodes007/minecraft-mcp`（GitHub 标注 Apache-2.0、README 写 MIT 的记录）；`joshdevous/minecraft-builder-claude-mcp-server`（README MIT、GitHub 未识别）。
   - 非商用/自定义许可：`treeleaves30760/MCPyLib`、`MCPyLib-mcp`（非商用自定义）；`yixin-amore/MinecraftBE-Command-Building-Skill`（PolyForm Noncommercial 1.0.0）；`wonta/Mine-Builder`（根 LICENSE 记录为 Tencent Hunyuan 3D 2.0 Community License）。
   - 强 copyleft：`WaterStructureCpp`、`ouranix`、`VibeSchem`、`IAFEnvoy/BuilderMCP`、`McSTools` 为 AGPL-3.0 记录；`WorldEdit`、`WorldEdit-BE`、`litemapy` 为 GPL-3.0；`Baritone` 为 LGPL-3.0。
   - 来源路径：`catalog/selection.json` 的 `license` 字段、各 `_SOURCE.md`、`samples/README.md`；使用前以仓库当前 LICENSE 为准。

### 4.2 三类处置建议

| 类别 | 对象 | 建议做法 |
|---|---|---|
| **吸收成新文档** | `method/README.md`、`method/tool-surface.md`、`method/authors-and-environment.md`；`sources/findings/` 中 13 篇主题（优先 `core6`、`minecraft-file-formats`、`mcp-design-guides-patterns`、`transferable-build-engines`、`academic-research-llm-minecraft-building`）；`samples/00-method-notes/` 的 BuildSpec 规范/schema、mc-architect workspace、Ouranix playbook、bedrock 命令指南；`samples/MANIFEST.json` 的出处索引；Sponge v1–v3 规范；`catalog/selection.json` 的精选索引 | 改写成新仓库自己的文档（架构蓝图、工具面契约、格式选型、样例笔记、仓库索引），每篇保留旧路径 + 上游链接 + 快照日期。原样文档只放在参考目录，避免与自研文档混淆。 |
| **保留引用** | `collections/` 87 个项目及其 `_SOURCE.md`；`catalog/selection.json`、`archive_results.json`、`candidates_all.*`；`sources/github-search/` 原始查询；`sources/tools/`（需要重建时再复用）；`reports/validation.json`、`PLAN.md`；`samples/` 整目录（含二进制样例） | 不复制正文/二进制，只维护「项目名 + 本地旧路径 + 上游 URL + commit」的索引（数据源可用 `archive_results.json` 与 `_SOURCE.md`）。样例只在测试需要时按 `MANIFEST.json` 取单个极小文件。 |
| **不迁移** | `collections/` 整树（45,851 文件、约 1.05 GB）；11 个最大归档中的媒体/依赖/产物；嵌套的 `vendor/` 与 `dist/`（`blockhand-mcp/src/domain/build` 属源码，不在此列）；29 个样例的整包复制；87 个 `_SOURCE.md` 的镜像；`sources/github-search/` 11 MB 原始 JSON；`candidates_all.*` 大表；`PLAN.md`、`reports/validation.json`；空目录 `collections/03-build-files/`、`sources/_tmp/`；重复的 `blocksJ2B.json` 等 | 不进入新仓库主分支；确需审计时链接回旧根或按第 6 节列出的外部来源重新抓取。 |

> 说明：`samples/00-method-notes/` 等少量文本可以「吸收成新文档」方式进入新仓库，但不建议把整个 `samples/` 再复制一份。第 5 节给出最小文本集合。

---

## 5. 建议迁入新仓库的最少文件集合

> 前提：旧根位于 `.agents/worktrees/...` 之下，存在后续被清理的可能；若希望「知识底座」不依赖该 worktree，最少迁入下面 8 个文本文件即可，全部为小文件、无二进制样例。
> 建议落点（仅建议，本次未创建）：`docs/research/legacy-collection/` 保留原相对路径末尾，再由这些材料改写出正式文档。

| # | 源相对路径（相对旧根） | 字节 | 用途与许可/处理建议 |
|---:|---|---:|---|
| 1 | `method/README.md` | 34,418 | 架构蓝图；合集自研文档，改写为 `docs/architecture` 蓝本并注明旧路径 |
| 2 | `method/tool-surface.md` | 21,813 | 工具面契约；同上 |
| 3 | `sources/findings/core6-architecture-deepdive.md` | 47,021 | 6 个核心实现对照；调研文档，摘编 |
| 4 | `sources/findings/minecraft-file-formats.md` | 35,732 | 格式矩阵；调研文档，摘编 |
| 5 | `samples/00-method-notes/vibeschem-buildspec.schema.ts` | 23,575 | BuildSpec 可执行 schema；源自 VibeSchem（AGPL-3.0），建议改写为自研 schema，保留出处，不原样再分发 |
| 6 | `samples/00-method-notes/mc-architect-workspace.md` | 7,169 | 工作区/revision/部署协议；mc-architect（MIT），可保留署名与许可 |
| 7 | `samples/00-method-notes/ouranix-mcp-playbook.md` | 15,643 | MCP 操作规程；Ouranix（AGPL-3.0），建议摘编并标注出处 |
| 8 | `collections/03-file-formats/SpongePowered__Schematic-Specification/versions/schematic-3.md` | 18,401 | `.schem` v3 规范；该仓库未声明 LICENSE，只作内部参考并自行撰写格式摘要，不直接再分发 |
| | **合计** | **203,772 B（约 199.0 KiB）** | 8 个文件，全部为文本；不含样例二进制、归档源码或图片 |

**可选补充（仍均为小文件）**：`method/authors-and-environment.md`（59,725 B）、`sources/findings/mcp-design-guides-patterns.md`（42,011 B）、`sources/findings/transferable-build-engines.md`（28,697 B）、`samples/MANIFEST.json`（11,813 B）、`samples/README.md`（8,039 B）、`method/buildspec.minimal.json`（1,353 B）；合计 151,638 B。若要把「方法 + 调研 + 样例出处」一次带齐，可加这 6 个，但非启动必需。

**不迁入清单**：`collections/` 的 87 个项目源码与数据（45,851 文件、1,054,316,903 B）、29 个二进制样例（1,206,947 B）、`sources/github-search/`（11,029,084 B）、`PLAN.md`、`reports/validation.json` 及空目录。这些只保留引用。

---

## 6. 未验证边界与使用提醒

- **未联网复核**：stars、许可证、默认分支、README 均为 2026-12-17 快照；2026-12-27 的清点没有重新访问 GitHub/Gitee。引用「当前状态」前必须重新核对。
- **未执行验证**：没有构建/运行任何归档项目，没有在 Minecraft 客户端/服务端加载任何样例；`reports/validation.json` 的 19/19 PASS 是旧合集在 2026-12-17T10:59:54Z 的本地校验结果，不是本次运行结果。本次独立验证仅覆盖文件数、字节数、样例 SHA-256/大小、路径存在性与 selection/archive 集合一致性。
- **内容判断的性质**：87 个项目的「主用途分类」、Top 10、10 个值得关注仓库、处置建议均是基于文件与调研记录做出的**工作判断**，不是上游官方评级；分类口径已在 3.2 节写明。
- **设计与许可**：`method/` 与 `sources/findings/` 为合集自研/汇编的研究材料，不是上游项目的官方结论；上游代码与样例受各自许可约束，详见 4.1 节与 `samples/README.md`。
- **旧目录状态**：本次未对旧目录做任何写入；若后续清理 `.agents/worktrees`，旧路径引用会失效，届时应按第 5 节保存最小文本集或回到上游 URL 重新取证。

---

## 附录 A：87 个归档项目主用途分类明细

> 格式：`owner/repo` — 旧根相对归档路径 — 仓库 URL。分类为唯一主用途归类；与 `catalog/selection.json` 的 `group`（源码目录）不同。路径与 URL 来自 `archive_results.json` 与 `selection.json`。


### 建筑工具（40）

- `3-03/minecraft-builder-mcp` — `collections/01-mcp-servers/building/3-03__minecraft-builder-mcp` — https://github.com/3-03/minecraft-builder-mcp
- `aaronaalmendarez/gemini-minecraft` — `collections/01-mcp-servers/building/aaronaalmendarez__gemini-minecraft` — https://github.com/aaronaalmendarez/gemini-minecraft
- `ajaparicio36/vibe-builder` — `collections/01-mcp-servers/building/ajaparicio36__vibe-builder` — https://github.com/ajaparicio36/vibe-builder
- `amenti-labs/vibecraft` — `collections/01-mcp-servers/building/amenti-labs__vibecraft` — https://github.com/amenti-labs/vibecraft
- `AnctyEnly453/mc-architect-mcp` — `collections/01-mcp-servers/building/AnctyEnly453__mc-architect-mcp` — https://github.com/AnctyEnly453/mc-architect-mcp
- `AnonymoDGH/mineflayer-schem` — `collections/02-build-engines/AnonymoDGH__mineflayer-schem` — https://github.com/AnonymoDGH/mineflayer-schem
- `ariamather/Archivox` — `collections/01-mcp-servers/building/ariamather__Archivox` — https://github.com/ariamather/Archivox
- `BarnieBarnie/schematic-architect` — `collections/01-mcp-servers/building/BarnieBarnie__schematic-architect` — https://github.com/BarnieBarnie/schematic-architect
- `cabaletta/baritone` — `collections/02-build-engines/cabaletta__baritone` — https://github.com/cabaletta/baritone
- `chapmanjw/minecraft-bedrock-mcp-server` — `collections/01-mcp-servers/building/chapmanjw__minecraft-bedrock-mcp-server` — https://github.com/chapmanjw/minecraft-bedrock-mcp-server
- `chapmanjw/minecraft-java-fabric-mcp-server` — `collections/01-mcp-servers/building/chapmanjw__minecraft-java-fabric-mcp-server` — https://github.com/chapmanjw/minecraft-java-fabric-mcp-server
- `ChenZeLongKnight/minecraft-mcp-server-blueprint` — `collections/01-mcp-servers/building/ChenZeLongKnight__minecraft-mcp-server-blueprint` — https://github.com/ChenZeLongKnight/minecraft-mcp-server-blueprint
- `chthollyseniorious1105/ouranix` — `collections/01-mcp-servers/building/chthollyseniorious1105__ouranix` — https://github.com/chthollyseniorious1105/ouranix
- `denfry/mcpfabric` — `collections/01-mcp-servers/building/denfry__mcpfabric` — https://github.com/denfry/mcpfabric
- `EngineHub/WorldEdit` — `collections/03-file-formats/EngineHub__WorldEdit` — https://github.com/EngineHub/WorldEdit
- `ForestOfLight/Construct` — `collections/02-build-engines/ForestOfLight__Construct` — https://github.com/ForestOfLight/Construct
- `FundamentalLabs/minecraft-mcp` — `collections/01-mcp-servers/building/FundamentalLabs__minecraft-mcp` — https://github.com/FundamentalLabs/minecraft-mcp
- `gjlmotea/blockhand-mcp` — `collections/01-mcp-servers/building/gjlmotea__blockhand-mcp` — https://github.com/gjlmotea/blockhand-mcp
- `gojue/MoLing-MineCraft` — `collections/01-mcp-servers/building/gojue__MoLing-MineCraft` — https://github.com/gojue/MoLing-MineCraft
- `hanweg/minecraft-bedrock-command-mcp` — `collections/01-mcp-servers/building/hanweg__minecraft-bedrock-command-mcp` — https://github.com/hanweg/minecraft-bedrock-command-mcp
- `hitzerozero/stonecut-map-builder` — `collections/01-mcp-servers/building/hitzerozero__stonecut-map-builder` — https://github.com/hitzerozero/stonecut-map-builder
- `IAFEnvoy/BuilderMCP` — `collections/01-mcp-servers/building/IAFEnvoy__BuilderMCP` — https://github.com/IAFEnvoy/BuilderMCP
- `Jiasy__061206/yux-mc-skills` — `collections/01-mcp-servers/building/Jiasy__061206__yux-mc-skills` — https://gitee.com/Jiasy__061206/yux-mc-skills
- `joshdevous/minecraft-builder-claude-mcp-server` — `collections/01-mcp-servers/building/joshdevous__minecraft-builder-claude-mcp-server` — https://github.com/joshdevous/minecraft-builder-claude-mcp-server
- `Lapius7/mcp-minecraft-controller` — `collections/01-mcp-servers/building/Lapius7__mcp-minecraft-controller` — https://github.com/Lapius7/mcp-minecraft-controller
- `Lucas-Buckley/mcp-worldedit-craftscript` — `collections/01-mcp-servers/building/Lucas-Buckley__mcp-worldedit-craftscript` — https://github.com/Lucas-Buckley/mcp-worldedit-craftscript
- `MCNeteaseDevs/ModPC-MCP-Tool` — `collections/01-mcp-servers/building/MCNeteaseDevs__ModPC-MCP-Tool` — https://github.com/MCNeteaseDevs/ModPC-MCP-Tool
- `Mming-Lab/minecraft-bedrock-education-mcp` — `collections/01-mcp-servers/building/Mming-Lab__minecraft-bedrock-education-mcp` — https://github.com/Mming-Lab/minecraft-bedrock-education-mcp
- `natea/minecraft-mcp` — `collections/01-mcp-servers/building/natea__minecraft-mcp` — https://github.com/natea/minecraft-mcp
- `potato98765/minecraft-mcp-tools` — `collections/01-mcp-servers/building/potato98765__minecraft-mcp-tools` — https://github.com/potato98765/minecraft-mcp-tools
- `SimoneRecchia/minecraft-schematic-lab` — `collections/01-mcp-servers/building/SimoneRecchia__minecraft-schematic-lab` — https://github.com/SimoneRecchia/minecraft-schematic-lab
- `SIsilicon/WorldEdit-BE` — `collections/03-file-formats/SIsilicon__WorldEdit-BE` — https://github.com/SIsilicon/WorldEdit-BE
- `soumyacodes007/minecraft-mcp` — `collections/01-mcp-servers/building/soumyacodes007__minecraft-mcp` — https://github.com/soumyacodes007/minecraft-mcp
- `ThatHunky/blockwright` — `collections/01-mcp-servers/building/ThatHunky__blockwright` — https://github.com/ThatHunky/blockwright
- `treeleaves30760/MCPyLib` — `collections/02-build-engines/treeleaves30760__MCPyLib` — https://github.com/treeleaves30760/MCPyLib
- `treeleaves30760/MCPyLib-mcp` — `collections/01-mcp-servers/building/treeleaves30760__MCPyLib-mcp` — https://github.com/treeleaves30760/MCPyLib-mcp
- `wmill/minecraft-api-mcp` — `collections/01-mcp-servers/building/wmill__minecraft-api-mcp` — https://github.com/wmill/minecraft-api-mcp
- `xgenya/litetrack` — `collections/03-file-formats/xgenya__litetrack` — https://github.com/xgenya/litetrack
- `yuniko-software/minecraft-mcp-server` — `collections/01-mcp-servers/world-and-live/yuniko-software__minecraft-mcp-server` — https://github.com/yuniko-software/minecraft-mcp-server
- `zoinve/BuilderMCP` — `collections/01-mcp-servers/building/zoinve__BuilderMCP` — https://github.com/zoinve/BuilderMCP

### AI/程序化建筑生成引擎（9）

- `Bissbert/minecraft-litematica` — `collections/02-build-engines/Bissbert__minecraft-litematica` — https://github.com/Bissbert/minecraft-litematica
- `CyniaAI/BuilderGPT` — `collections/02-build-engines/CyniaAI__BuilderGPT` — https://github.com/CyniaAI/BuilderGPT
- `gavinsan33/claudecraft` — `collections/02-build-engines/gavinsan33__claudecraft` — https://github.com/gavinsan33/claudecraft
- `i365dev/CraftDAG` — `collections/02-build-engines/i365dev__CraftDAG` — https://github.com/i365dev/CraftDAG
- `Justcnds/mc-ai-builder` — `collections/02-build-engines/Justcnds__mc-ai-builder` — https://github.com/Justcnds/mc-ai-builder
- `Milopadma/sightbuild` — `collections/02-build-engines/Milopadma__sightbuild` — https://github.com/Milopadma/sightbuild
- `tribixbite/craftmatic` — `collections/02-build-engines/tribixbite__craftmatic` — https://github.com/tribixbite/craftmatic
- `wonta/Mine-Builder` — `collections/02-build-engines/wonta__Mine-Builder` — https://github.com/wonta/Mine-Builder
- `yimeng-YM/minecraft-build-design` — `collections/02-build-engines/yimeng-YM__minecraft-build-design` — https://github.com/yimeng-YM/minecraft-build-design

### 世界生成/世界接口（1）

- `Niels-NTG/gdmc_http_interface` — `collections/02-build-engines/Niels-NTG__gdmc_http_interface` — https://github.com/Niels-NTG/gdmc_http_interface

### 数据包/命令函数（5）

- `airirang/airirang-builder` — `collections/01-mcp-servers/building/airirang__airirang-builder` — https://github.com/airirang/airirang-builder
- `aternosorg/plop` — `collections/03-file-formats/aternosorg__plop` — https://github.com/aternosorg/plop
- `Ethanout/mcfunction-debug-toolkit` — `collections/01-mcp-servers/world-and-live/Ethanout__mcfunction-debug-toolkit` — https://github.com/Ethanout/mcfunction-debug-toolkit
- `limingzxc/Command-MCP` — `collections/01-mcp-servers/world-and-live/limingzxc__Command-MCP` — https://github.com/limingzxc/Command-MCP
- `yixin-amore/MinecraftBE-Command-Building-Skill` — `collections/02-build-engines/yixin-amore__MinecraftBE-Command-Building-Skill` — https://github.com/yixin-amore/MinecraftBE-Command-Building-Skill

### NBT/结构读写（12）

- `devsuki404/mcstructure-mcbe` — `collections/01-mcp-servers/building/devsuki404__mcstructure-mcbe` — https://github.com/devsuki404/mcstructure-mcbe
- `GitHub-Zero123/mcdk-assistant` — `collections/01-mcp-servers/world-and-live/GitHub-Zero123__mcdk-assistant` — https://github.com/GitHub-Zero123/mcdk-assistant
- `HTMonkeyG/MCStructure.js` — `collections/03-file-formats/HTMonkeyG__MCStructure.js` — https://github.com/HTMonkeyG/MCStructure.js
- `Philogag/deepslate-mcp` — `collections/01-mcp-servers/world-and-live/Philogag__deepslate-mcp` — https://github.com/Philogag/deepslate-mcp
- `phoenixr-codes/mcstructure` — `collections/03-file-formats/phoenixr-codes__mcstructure` — https://github.com/phoenixr-codes/mcstructure
- `PrismarineJS/prismarine-schematic` — `collections/03-file-formats/PrismarineJS__prismarine-schematic` — https://github.com/PrismarineJS/prismarine-schematic
- `shwan6160/minecraft-engineering-mcp` — `collections/01-mcp-servers/building/shwan6160__minecraft-engineering-mcp` — https://github.com/shwan6160/minecraft-engineering-mcp
- `sloimayyy/mcschematic` — `collections/03-file-formats/sloimayyy__mcschematic` — https://github.com/sloimayyy/mcschematic
- `SmylerMC/litemapy` — `collections/03-file-formats/SmylerMC__litemapy` — https://github.com/SmylerMC/litemapy
- `SpongePowered/Schematic-Specification` — `collections/03-file-formats/SpongePowered__Schematic-Specification` — https://github.com/SpongePowered/Schematic-Specification
- `superninjv/redstone-bench` — `collections/01-mcp-servers/world-and-live/superninjv__redstone-bench` — https://github.com/superninjv/redstone-bench
- `WebitroHQ/minecraft-structure-mcp` — `collections/01-mcp-servers/building/WebitroHQ__minecraft-structure-mcp` — https://github.com/WebitroHQ/minecraft-structure-mcp

### 格式转换/蓝图工具箱（5）

- `guapi-exe/McSTools` — `collections/03-file-formats/guapi-exe__McSTools` — https://github.com/guapi-exe/McSTools
- `jasonlikeminecraft/WaterStructureCpp` — `collections/03-file-formats/jasonlikeminecraft__WaterStructureCpp` — https://github.com/jasonlikeminecraft/WaterStructureCpp
- `JaylyDev/nbt-to-mcstructure` — `collections/03-file-formats/JaylyDev__nbt-to-mcstructure` — https://github.com/JaylyDev/nbt-to-mcstructure
- `kirimba1024/structura-core` — `collections/03-file-formats/kirimba1024__structura-core` — https://github.com/kirimba1024/structura-core
- `Schem-at/Nucleation` — `collections/03-file-formats/Schem-at__Nucleation` — https://github.com/Schem-at/Nucleation

### 其他（15）

- `arthur-lemaire/MCPCraft` — `collections/01-mcp-servers/world-and-live/arthur-lemaire__MCPCraft` — https://github.com/arthur-lemaire/MCPCraft
- `Buaichilajiao/minecraft-companion` — `collections/01-mcp-servers/world-and-live/Buaichilajiao__minecraft-companion` — https://github.com/Buaichilajiao/minecraft-companion
- `ChthollySeniorious1105/MCVoxelAI` — `collections/02-build-engines/ChthollySeniorious1105__MCVoxelAI` — https://github.com/ChthollySeniorious1105/MCVoxelAI
- `haksndot/haksnbot-mind` — `collections/01-mcp-servers/world-and-live/haksndot__haksnbot-mind` — https://github.com/haksndot/haksnbot-mind
- `HarjjotSinghh/minecraft-mcp` — `collections/01-mcp-servers/world-and-live/HarjjotSinghh__minecraft-mcp` — https://github.com/HarjjotSinghh/minecraft-mcp
- `hashk014/Mine-MCP` — `collections/01-mcp-servers/world-and-live/hashk014__Mine-MCP` — https://github.com/hashk014/Mine-MCP
- `hitzerozero/stonecut-blockbench-mcp` — `collections/01-mcp-servers/world-and-live/hitzerozero__stonecut-blockbench-mcp` — https://github.com/hitzerozero/stonecut-blockbench-mcp
- `InventivetalentDev/minecraft-mcp` — `collections/01-mcp-servers/world-and-live/InventivetalentDev__minecraft-mcp` — https://github.com/InventivetalentDev/minecraft-mcp
- `L3-N0X/Minecraft-Wiki-MCP` — `collections/01-mcp-servers/world-and-live/L3-N0X__Minecraft-Wiki-MCP` — https://github.com/L3-N0X/Minecraft-Wiki-MCP
- `lZiMUl/minecraft-mcp` — `collections/01-mcp-servers/world-and-live/lZiMUl__minecraft-mcp` — https://github.com/lZiMUl/minecraft-mcp
- `MakkCH/minecraft_mcp` — `collections/01-mcp-servers/world-and-live/MakkCH__minecraft_mcp` — https://github.com/MakkCH/minecraft_mcp
- `OGMatrix/mcmodding-mcp` — `collections/01-mcp-servers/world-and-live/OGMatrix__mcmodding-mcp` — https://github.com/OGMatrix/mcmodding-mcp
- `photo2skin/photo2skin-mcp` — `collections/01-mcp-servers/building/photo2skin__photo2skin-mcp` — https://github.com/photo2skin/photo2skin-mcp
- `tianyingAquila/minecraft-native-mcp` — `collections/01-mcp-servers/world-and-live/tianyingAquila__minecraft-native-mcp` — https://github.com/tianyingAquila/minecraft-native-mcp
- `uberswe/createmod-claude` — `collections/01-mcp-servers/world-and-live/uberswe__createmod-claude` — https://github.com/uberswe/createmod-claude

> 分类计数核对：建筑工具=40；AI/程序化建筑生成引擎=9；世界生成/世界接口=1；数据包/命令函数=5；NBT/结构读写=12；格式转换/蓝图工具箱=5；其他=15；合计 87。
