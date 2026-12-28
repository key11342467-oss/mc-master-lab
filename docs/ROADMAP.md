# 路线图与运转规则

> 更新：2026-12-28 · 基线：Day 2（Bounty Abyss V3 + 客户端 E2E 原型）完成，首个 7 天周期进行中  
> 规则来源：用户任务"每天至少做一个东西；每七天合并一次；用子代理提速提质；用 SuperAgent 插件 + git 托管"。

## 1. 节奏与验收

### 每日（Day N）

1. **交付物**：至少一个 artifact，优先"能跑/能装/能验"的代码或数据；纯研究日产出可复核的笔记 + 实验脚本。
2. **证据**：`daily/YYYY-MM-DD.md` 写清——依据来源、成功判据、实测输出、结论（PASS/FAIL/未验证）；实机结果写入项目 `tests/EVIDENCE-YYYY-MM-DD.md`。
3. **登记**：根 README 的"今日作品"与作品表更新；GitHub 开/关对应 Issue。
4. **提交**：小步 commit，push 到 `key11342467-oss/mc-master-lab`；每日至少一次可见提交（或明确的"当日无代码提交"说明）。
5. **边界**：未验证的不写"完成/生效"；凭据不落仓库；本机测试服与下载物留在 `.tools/`（已 gitignore）。

### 每 7 天（首周期：2026-12-27 → 2027-01-02）

- 合并报告：`weekly/2027-01-02.md`（后续按结束日命名）。
- 必须包含：
  1. 本周期作品清单与合并去向（进入哪个项目/目录/知识条目）；
  2. 研究结论合入 `docs/`，清除或标注过时结论；
  3. 未完成项、失败尝试与原因（不重复踩坑）；
  4. 下一周期 3 个优先问题与验收判据；
  5. 测试/证据状态总表（哪些已验证、哪些仍未验证）。
- 合并动作以 PR 或直接提交 + 报告为准；用户会在周期末检查。

## 2. 当前进展

| 日期 | 类型 | 作品/产出 | 状态 | 入口 |
|---|---|---|---|---|
| 2026-12-27 | 数据包 | 每日悬赏令 Bounty Board（1.20.1，配置驱动，35 函数/11 谓词） | 离线 6/6、Java 17 实机 21/21；真实客户端未验 | [projects/bounty-board](../projects/bounty-board/README.md) |
| 2026-12-27 | 研究 | 生态调研（版本基线、知识库、分领域项目） | 子代理复核完成 | [docs/research/2026-12-27-ecosystem.md](research/2026-12-27-ecosystem.md) |
| 2026-12-27 | 研究 | 1.20.1 数据包机制核验 + 本机待测清单 | 子代理复核完成 | [docs/research/2026-12-27-datapack-12201-notes.md](research/2026-12-27-datapack-12201-notes.md) |
| 2026-12-27 | 研究 | 旧合集 87 项目清点与迁移建议 | 子代理复核完成；尚未迁入 | [docs/research/2026-12-27-prior-collection-inventory.md](research/2026-12-27-prior-collection-inventory.md) |
| 2026-12-27 | 架构 | 数据包架构笔记 | 主代理整理 | [docs/architecture/2026-12-27-datapack-notes.md](architecture/2026-12-27-datapack-notes.md) |
| 2026-12-27 | 自动化 | GitHub Actions CI（离线单测 + 打包） | 首次远端运行 `success`（run 52076677604，2026-12-27T07:43:25Z） | [.github/workflows/ci.yml](../.github/workflows/ci.yml) |
| 2026-12-27 | 托管 | SuperAgent 切到本仓库 | source:github rev4、policy rev2、executor rev3；state 显示 repository 为本仓库、runtime/github ready；**Issue→worker 流程未实测** | [daily/2026-12-27.md](../daily/2026-12-27.md) §8 |
| 2026-12-28 | 数据包 | 悬赏深渊 V3 · 奇遇与遗物（岔路/12 事件/8 遗物/商店） | 离线 222、V3 E2E 106、V2 回归 48、整局 44/25 步全 PASS；真人未验 | [projects/bounty-abyss](../projects/bounty-abyss/README.md)、[v3.md](versions/v3.md) |
| 2026-12-28 | 研究/原型 | 真实客户端 E2E 选型与 Mineflayer 1.20.1 原型 | 离线登录/聊天/标题/音效 PASS；actionbar HUD、真实战斗击杀归因 FAIL（未复测 V3） | [docs/research/2026-12-28-client-e2e.md](research/2026-12-28-client-e2e.md) |

## 3. 研究方向（滚动）

按"学习架构 → 收集信息 → 做东西"循环，不追求一次覆盖全部：

| 方向 | 已做 | 下一步候选 | 成功判据示例 |
|---|---|---|---|
| 数据包/命令 | Bounty Board（玩家状态、随机、统计、假人 E2E）；Bounty Abyss V1–V3（构筑/岔路/事件/遗物/商店） | 世界生成数据包、结构/战利品/进度联动、命令宏与 26.x 能力对比 | 1.20.1 实机 E2E + 一个可安装 zip |
| Mod / 加载器 | 仅用 Fabric/Carpet 测试 | 一个最小 Fabric Mod（实体/事件/配置屏幕）；研究 26.x 未混淆构建与 Java 25 | 可构建 jar、进游戏冒烟测试 |
| 插件/服务端 | 无 | Paper 插件：悬赏/统计/区域保护；比较数据包 vs 插件的能力边界 | 服务器启动加载、命令验收 |
| 地图/建筑/结构 | 无 | 用结构方块/NBT 工具做可玩的小地图；研究旧合集建筑工具链 | 固定种子可复现、截图 + 加载验证 |
| 整合包/服务端运维 | Fabric 测试服 | 可复现的 1.20.1 内容服脚本（Java 17 路径、RCON、备份、mod 版本锁定） | 一条命令起服、健康检查通过 |
| 红石/特性/生电 | 无 | 1.20.1 特性/更新顺序实验笔记；与 26.x 对比 | 可复现实验存档/命令 + 视频/截图说明 |
| 光影/材质 | 无 | 1.20.1 最小资源包/材质包；记录 pack_format 与安装方式 | 游戏内加载、截图验证 |
| 协议/自动化测试 | RCON 客户端；Mineflayer 1.20.1 原型（登录/聊天/标题/音效 PASS，actionbar HUD 与真实战斗击杀归因 FAIL） | 修复 Mineflayer 攻击链路与 actionbar 解析、用 V3 复跑；协议版本数据核对 | 真实登录、移动、攻击、收到事件日志 |

> 方向选择的依据：生态调研显示"工具链先上 26.x、内容 Mod 与整合包多在 1.20.1/1.21.1"，所以同时跟踪最新工具基线与内容基线；当前测试基础设施锁定 1.20.1（Java 17、Fabric 0.20.1、Carpet 1.4.112），每日产出优先能复用它。

## 4. 下一周期（2026-12-27 → 2027-01-02）优先问题

1. **真实玩家路径**：用 MCC 或 Mineflayer 在 1.20.1 上真实登录（离线模式），验证 Bounty Board 的聊天/标题/音效与真实击杀归因；先核对 `minecraft-data` 对 1.20.1 的支持。
2. **可复用研究底座**：从旧合集报告建议的 8 个最小文本文件开始迁入（带来源/许可），建立 `knowledge/` 与样例库；不整仓盲迁。
3. **第二件作品**：优先选一个能补当前短板的 artifact——候选：真实客户端 E2E 测试脚本（让数据包/后续作品都能真实验收）或一个最小 Fabric Mod/Paper 插件（验证另一条扩展路径）。

## 5. 子代理使用约定

- 适合并行：资料核验、生态盘点、版本对比、清点整理；输出必须落到文件并带来源/可核验链接。
- 主代理负责：选方向、设计、整合、实机测试、最终验收与提交；子代理结论不能被当作实测。
- 子代理写入范围要限定在目标文件（本日三份研究笔记均限一个目标文件）；主代理提交前统一 `git diff`/状态审查。

## 6. 自动化与托管

- 远程：`origin` → `https://github.com/key11342467-oss/mc-master-lab`（公开；2026-12-27 为便于直接查看，由私有改为公开）。
- CI：`.github/workflows/ci.yml` 只跑离线单测；实机 E2E 留在本机，命令写进 README。首次远端运行通过：run 52076677604（`offline-tests`，成功于 2026-12-27T07:43:25Z）。
- SuperAgent：使用已安装的 `superagent` 插件作为任务/Issue 看板；2026-12-27 已切到本仓库并验证 API state（source:github rev4、policy rev2、executor rev3；accounts.repository=`key11342467-oss/mc-master-lab`，runtime/github ready），不再绑定 `FIRST-1-CAT/ensp-gradproj`（步骤见 `daily/2026-12-27.md` §8）。边界：只验证了配置与状态，Issue→worker→PR 自动流程尚未实测。
