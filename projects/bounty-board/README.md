# 每日悬赏令 · Bounty Board

> Java Edition **1.20.1** 数据包（`pack_format` 15）· 不需要 Mod · 支持多人 · 配置驱动生成  
> 每名玩家每个悬赏日拿到一个击杀目标，完成后自动发奖；每天可重选一次。

## 1. 它是什么

- **一个悬赏日 = 24000 tick**（正常 20 TPS 下约 20 分钟），与睡觉、`/time set` 无关。计时存在计分板里，`/reload` 不会重置。
- 每名玩家独立记录：当前目标、接单日、击杀快照、是否完成、是否已重选、累计积分。
- **触发**：玩家上线时自动接单/补接；输入 `/trigger bounty_reroll set 1` 可重选当前悬赏（每天 1 次，完成后不可重选）。
- **完成**：数据包用原版 `minecraft.killed:<entity>` 统计判定；接单时保存击杀计数快照，只认接单之后的新击杀。完成后发 **积分 + 绿宝石 + 经验点**，并以标题、聊天、音效提示。
- **右侧栏**显示 `bounty_points`（悬赏积分），跨日只换目标、不清积分。
- **离线保护**：离线跨过若干悬赏日，再上线只补接当天悬赏，不会连续补领/补扣。

### 玩法速查

| 操作 | 怎么做 | 结果 |
|---|---|---|
| 看当前目标 | 接单时标题/聊天/动作栏提示；右侧栏看积分 | 目标为 11 种怪物之一 |
| 重选 | `/trigger bounty_reroll set 1` | 每天 1 次；重选后击杀快照重置 |
| 完成 | 击杀提示的怪物（以原版击杀统计为准） | 自动结算，只结算一次 |
| 跨日 | 等 24000 tick，或管理员执行 `/function bounty:admin/skip_day` | 所有玩家下次 tick 自动换新悬赏 |
| 卸载 | 数据包还在时执行 `/function bounty:uninstall`，再删除数据包目录 | 删除本包的全部计分板目标与 `bounty.init` 标签 |

## 2. 安装

1. 复制本目录的 `pack/` 目录到存档的 `datapacks/bounty-board/`（确保 `pack.mcmeta` 是该目录的直接子文件）；或者直接把 `dist/bounty-board-1.0.0.zip` 放进 `datapacks/`（zip 根目录就是数据包根目录，不必解压）。
2. 进入游戏执行 `/reload`。用 `/datapack list` 确认出现 `file/bounty-board` 且已启用；没有启用时执行 `/datapack enable "file/bounty-board"`。
3. 多人服务器直接放进对应世界的 `datapacks/` 即可；新玩家首次上线自动接单。

> 升级：覆盖数据包文件后执行 `/reload`。`load` 使用 `add 0` 初始化，不会清空已有天数、积分和击杀记录。

## 3. 奖励与概率

### 奖励表

| 档位 | 目标 | 积分 | 绿宝石 | 经验点 |
|---|---|---:|---:|---:|
| 普通 easy | 僵尸、骷髅、蜘蛛、溺尸 | 1 | 2 | 30 |
| 进阶 medium | 苦力怕、末影人、女巫、烈焰人 | 2 | 4 | 60 |
| 高危 hard | 凋灵骷髅、猪灵蛮兵 | 3 | 8 | 100 |
| 传说 legendary | 监守者 | 5 | 16 | 200 |

积分用于累计排名/自行扩展规则；绿宝石直接放入背包，经验用 `xp add <玩家> <n> points` 发放。

### 选目标机制与概率

受 1.20.1 命令能力限制，随机目标由一串**顺序执行**的 `minecraft:random_chance` 谓词链实现：前面的目标没抽中，才轮到下一个；全部没中则落入 `fallback_id`（僵尸）。因此 `targets.json` 里的 `chance` 是**条件概率**，不是最终占比。当前配置已按目标有效分布反推调参（普通档每个目标 14%、进阶每个 7%、高危每个 4.5%、传说 3%，余下 4% 落入僵尸）：

| # | 目标 | 档位 | 条件 chance | 最终有效概率 |
|---:|---|---|---:|---:|
| 1 | 僵尸（含 fallback） | 普通 | 0.14 | **18.0%** |
| 2 | 骷髅 | 普通 | 0.1627907 | 14.0% |
| 3 | 蜘蛛 | 普通 | 0.19444444 | 14.0% |
| 4 | 溺尸 | 普通 | 0.24137931 | 14.0% |
| 5 | 苦力怕 | 进阶 | 0.15909091 | 7.0% |
| 6 | 末影人 | 进阶 | 0.18918919 | 7.0% |
| 7 | 女巫 | 进阶 | 0.23333333 | 7.0% |
| 8 | 烈焰人 | 进阶 | 0.30434783 | 7.0% |
| 9 | 凋灵骷髅 | 高危 | 0.28125 | 4.5% |
| 10 | 猪灵蛮兵 | 高危 | 0.39130435 | 4.5% |
| 11 | 监守者 | 传说 | 0.42857143 | 3.0% |

> 有效概率的合计为 100%，由 `tools/build.py` 的 `selection_probabilities` 输出；单测里有断言（误差 ±1e-6）。改 `chance` 后请重新生成并看输出，不要只看单个 `chance` 值。

## 4. 管理命令

| 命令 | 作用 |
|---|---|
| `/function bounty:admin/skip_day` | 全局悬赏日 +1；在线玩家下一次 tick 自动换新目标，积分保留 |
| `/function bounty:uninstall` | 数据包还在时执行：移除全部相关计分板目标与 `bounty.init` 标签 |
| `/scoreboard objectives list` | 验收/排查：应看到本包 20 个目标（见下） |

**计分板目标清单**（共 20 个，以 `pack/data/bounty/functions/load.mcfunction` 为准）：

- 8 个 dummy：`bounty_clock`、`bounty_gday`、`bounty_target`、`bounty_track`、`bounty_done`、`bounty_day`、`bounty_points`、`bounty_rerolled`
- 1 个 trigger：`bounty_reroll`
- 11 个击杀统计（`minecraft.killed:<entity>`）：`bounty_k_zombie`、`bounty_k_skel`、`bounty_k_spider`、`bounty_k_drowned`、`bounty_k_creeper`、`bounty_k_ender`、`bounty_k_witch`、`bounty_k_blaze`、`bounty_k_wither`、`bounty_k_piglin`、`bounty_k_warden`

## 5. 自定义

编辑 `projects/bounty-board/targets.json`，再生成：

```powershell
python projects\bounty-board\tools\build.py `
  --targets projects\bounty-board\targets.json `
  --out projects\bounty-board\pack
```

- 顶层字段：`namespace`（小写命名空间，函数/谓词调用会跟进）、`pack_format`（仅写入 `pack.mcmeta`，不改生成器语法；升级到 1.20.2+ 时函数目录与命令还需另行迁移）、`title`、`description`、`day_ticks`、`fallback_id`、`tiers`、`targets`。
- 每个 target：`id`（唯一整数）、`entity`（完整实体 id）、`name`、`tier`、`chance`（0 < chance ≤ 1 的条件概率；最后一个目标之后的剩余概率给 `fallback_id`）、`kill_objective`（≤16 字符，唯一）。
- 生成器会校验：至少 2 个目标且 id 唯一、`fallback_id` 存在、`day_ticks` ≥ 20、objective 名称 ≤16 字符且唯一合法、`tier` 存在、`chance` 在 (0,1]、`entity` 以 `minecraft:` 开头且 `kill_objective` 非空。
- 改完重新生成 → 单测 → 复制 `pack/` 到测试存档 → `/reload` → 跑 E2E（见下）。

## 6. 验证与测试

### 离线（无服务器，约 1 秒）

```powershell
$env:PYTHONIOENCODING='utf-8'
python -m unittest discover -s projects\bounty-board\tests -p 'test_build.py' -v
```

6 个测试：概率和为 1 且有效分布符合调参目标、提交的 `pack/` 与生成器输出逐字节一致、objective 名合法且超长被拒、自定义 namespace 无硬编码、load 使用短实体 id 且 `displayname` 小写。

### 实机（Java 17 + Fabric 1.20.1 + Carpet 假人 + RCON）

前置：1.20.1 服务端（本仓库验证用 Fabric Loader 0.20.1 + Fabric API 0.92.13 + Carpet 1.4.112，Java 17.0.12）、启用 RCON、把 `pack/` 放进世界 `datapacks/bounty-board/`、执行 `/reload`。测试脚本只需要 Python 3 标准库。

```powershell
$env:RCON_PASSWORD='<你的RCON密码>'
python projects\bounty-board\tests\e2e_rcon.py --host 127.0.0.1 --port 25576 --player BountyQA
```

脚本会生成 Carpet 假人（名字自动转小写）、强制接当天单，依次验证 21 项：加载、接单、快照、重选、二次重选拒绝、击杀结算、积分、防重复、完成后禁重选、`skip_day` 跨日、自然 24000 tick 跨日、离线跨日补接、跨日不清积分。测试中"击杀"用 `scoreboard players add <bot> bounty_k_<entity> 1` 注入统计，不生成真实怪物；不校验标题/音效/客户端渲染。

**2026-12-27 实测结果**：离线 6/6 OK；Java 17.0.12 下实机 **21/21 PASS**。原始摘要与命令见 [tests/EVIDENCE-2026-12-27.md](tests/EVIDENCE-2026-12-27.md)。

## 7. 目录结构

```
projects/bounty-board/
├─ targets.json                 配置：档位、奖励、11 个目标、条件概率
├─ tools/build.py               生成器（Python 标准库）
├─ pack/                        生成后可直接使用的数据包
├─ dist/bounty-board-1.0.0.zip  发布 zip（直接放进 datapacks/）
├─ tests/test_build.py          离线单测
├─ tests/e2e_rcon.py            Carpet 假人 + RCON 实机测试
└─ tests/EVIDENCE-2026-12-27.md 实测记录
```

生成器产物体量：**35 个函数、11 个谓词、14 个 JSON/mcmeta**。`pack/` 是提交进仓库的构建产物，修改 `targets.json` 或 `build.py` 后必须重新生成，否则单测会报不一致。

## 8. 已知边界（未验证/不支持）

- **仅验证 1.20.1 + `pack_format` 15**。26.x（当前最新为 26.4.1，要求 Java 25）不适用本包的目录结构和命令（1.20.2 起 `functions/`→`function/` 等变化）；未做跨版本迁移。
- **实机验证只在服务端 + Carpet 假人 + RCON 完成**：未用真实客户端走一遍连接、观看、战斗；未验证真实攻击/环境击杀是否全部按 `minecraft.killed` 计入（间接击杀按原版规则，未逐项实测）。
- 测试中的"击杀"是写入击杀统计分数；真实战斗统计与手动改分的差异（生电/统计文件覆盖等）未做长期测试。参考 [数据包核验笔记](../../docs/research/2026-12-27-datapack-12201-notes.md) 的"必须实测"清单。
- **没有本地化**（聊天与名称固定中文）；没有资源包/自定义字体；没有持久化全服排行榜（只有每名玩家自己的积分）。
- 计时是全局 tick 计数，不跟随睡觉、`/time set` 或游戏内日数；服务器 TPS 低于 20 时 24000 tick 的墙钟时间会变长。
- 性能：`tick` 每 tick 做全局计数 + 对每名在线玩家 4 条 `execute as @a` 级函数（初始化/接单/检查/重选），玩家很多时有 O(玩家数) 的命令开销；未做大规模压测。
- `namespace` 可改，但计分板目标名（`bounty_*`）不随 namespace 变；同时装两个本数据包副本会冲突。

## 9. 依据与致谢

- 1.20.1 `pack_format`、目录、`load`/`tick`、谓词行为：见 [数据包核验笔记](../../docs/research/2026-12-27-datapack-12201-notes.md)（含 S1–S21 来源）。
- Minecraft Wiki：[Data pack](https://minecraft.wiki/w/Data_pack)、[Pack format](https://minecraft.wiki/w/Pack_format)、[Scoreboard](https://minecraft.wiki/w/Scoreboard)、[Commands/trigger](https://minecraft.wiki/w/Commands/trigger)。
- Carpet 假人指令说明：[mcmod.cn/item/670880.html](https://www.mcmod.cn/item/670880.html)；Fabric：[docs.fabricmc.net](https://docs.fabricmc.net/)。
- 制作：Minecraft 大师工坊 Day 1（2026-12-27）。