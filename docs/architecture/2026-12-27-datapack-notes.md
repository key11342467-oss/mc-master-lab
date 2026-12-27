# 数据包架构笔记 · 以「每日悬赏令」为例（Java 1.20.1）

- 日期：2026-12-27
- 范围：Java Edition 1.20.1、数据包 `pack_format` 15、无需 Mod 的纯数据包玩法
- 依据：`projects/bounty-board/` 的生成器与实测；[数据包核验笔记](../research/2026-12-27-datapack-12201-notes.md)（S1–S21 来源）；[生态调研](../research/2026-12-27-ecosystem.md)
- 成功判据：把"命令在哪个生命周期执行、状态存在哪里、什么时候失效"写到可直接复用的程度；所有 1.20.1 机制结论都区分"官方/Wiki 依据"与"本项目实测"；未在本次实机验证的边界显式标注。

## 1. 加载单元：数据包怎么被游戏看到

```
<datapack root>/
├─ pack.mcmeta                       # pack_format = 15（1.20–1.20.1）
└─ data/
   ├─ <namespace>/functions/*.mcfunction
   ├─ <namespace>/predicates/*.json
   └─ minecraft/tags/functions/{load,tick}.json
```

- **1.20.1 用复数目录**：`functions/`、`predicates/`、`tags/functions/`。1.21 起部分目录改为单数，**不要混用**（依据：Minecraft Wiki Data pack / Pack format，见核验笔记）。[S2][S4]
- 数据包可以放目录，也可以放 zip；zip 根目录必须直接是 `pack.mcmeta` 与 `data/`。本仓库的 `dist/*.zip` 按此打包，直接放进 `world/datapacks/` 即可。
- 修改函数/谓词文件后**不会自动生效**：需要 `/reload` 或重启。`minecraft:load` 在服务器启动、加载世界、每次重载时执行；1.20.1 已修复 MC-187539，load 先于 tick（22w46a 起）。[S4][S16]
- `/reload` 会重新执行 load 函数，因此 load 必须**幂等**：本包用 `scoreboard objectives add` 与 `scoreboard players add #clock ... 0`，不会重置已有天数/积分。`minecraft:tick` 标签只列一次本包 tick 函数，重载不会叠加执行。
- 依据：`docs/research/2026-12-27-datapack-12201-notes.md` §1.1–1.5。实测：1.20.1 服务端 `/reload` 后在线玩家状态、全局天数、积分保持；`datapack list` 显示本包启用。

**容易踩的加载问题**（实测）：`/datapack reload` 不是 1.20.1 的命令（报 `Incorrect argument for command`）；重载要用 `/reload`。改文件后只复制文件 + `datapack list` 不会生效，必须 `/reload` 或重启。

## 2. 执行模型：load / tick 与每 tick 的工作

`data/minecraft/tags/functions/tick.json` 指向 `bounty:tick`，每 tick 执行一次：

```mcfunction
scoreboard players add #clock bounty_clock 1
execute if score #clock bounty_clock matches 24000.. run function bounty:new_day
execute as @a[tag=!bounty.init] run function bounty:player_init
execute as @a unless score @s bounty_day = #day bounty_gday run function bounty:assign
execute as @a[scores={bounty_done=0}] run function bounty:check
execute as @a[scores={bounty_reroll=1..}] run function bounty:reroll
```

读法（也是扩展时的性能模型）：

| 行 | 作用 | 复杂度 | 说明 |
|---|---|---|---|
| 1–2 | 全局 tick 计数；到 24000 的整数倍时进 `new_day` | O(1) | `#clock`、`#day` 是存于计分板的假名持有者，不随 `@a` 消失；`new_day` 把 clock 归零、gday+1 |
| 3 | 新玩家初始化：给标签、发放当天的悬赏 | O(新玩家) | 只对无 `bounty.init` 标签的玩家执行一次 |
| 4 | 玩家 `bounty_day` 与全局日不一致 → 重新接单 | O(玩家数) | 覆盖首次接单、跨日换单、**离线跨日上线补接** |
| 5 | 未完成玩家检查击杀快照 | O(未完成玩家数) | 完成后 `bounty_done=1`，不再进 check |
| 6 | `bounty_reroll=1` 的玩家处理重选 | O(请求数) | 纯 trigger 目标，分数被 `/trigger` 置位 |

关键设计：

- **全局只推进一个 `#clock`**，不依赖 `/time`、床、游戏内天数。每个玩家只在 tick 时拿到全局 `#day` 的一次快照，离线期间不会逐个补算。重置全局日只能手动改 `bounty_gday`；管理员的 `admin/skip_day` 本质就是 `gday+1` 后让 tick 的第 4 行自动重发。
- **通关状态在计分板**：`bounty_done`、`bounty_day`、`bounty_target` 等均由 tick 维护，重启/重载不丢。1.20.1 的 `scoreboard players ...` 数据随世界保存。
- **不需要 schedule/tick 以外的常驻逻辑**：避免 `/schedule` 循环在 `/reload` 后出现重复任务。当前只用了 tick 标签，load 不做一次性调度。
- **O(玩家数) 是上限也是瓶颈**：5 条 `execute as @a` 级语句意味着玩家数增大时每 tick 线性增长；大量玩家/低配服的优化方向是把高频检查改为事件驱动或合并条件，但要保持 1.20.1 语法与幂等性。

## 3. 状态模型与玩家状态机

### 3.1 计分板目标（20 个）

| 类别 | 目标 | 读/写方 |
|---|---|---|
| 全局 | `bounty_clock`、`bounty_gday`（假名 `#clock`、`#day`） | tick、new_day、admin/skip_day |
| 玩家 | `bounty_day`（玩家当前已接单的日）、`bounty_target`（目标 id）、`bounty_track`（接单时击杀统计快照）、`bounty_done`（0/1）、`bounty_rerolled`（0/1）、`bounty_points` | assign、bind、check、complete、reroll |
| 触发 | `bounty_reroll`（criterion: trigger） | 玩家 `/trigger bounty_reroll set 1`；assign 里 `enable` |
| 击杀统计 | 11 个 `bounty_k_*`（criterion: `minecraft.killed:<entity>`） | 原版统计自动写入；check 只比较 |

### 3.2 接单 / 完成 / 重选

1. **接单**（`assign`）：`done=0`、`rerolled=0` → `roll` 选目标 → `bind`：把 `bounty_target` 对应目标的击杀目标当前分数抄到 `bounty_track` → `scoreboard players enable @s bounty_reroll` → 公告 → `bounty_day = #day`。
   - "抄快照"是为了区分**接单前的历史击杀**与**接单后的新击杀**：check 用 `score > track` 判定。只比较差值是否 ≥1，因为原版击杀统计只会递增。
2. **检查/完成**（`check`）：按 `bounty_target` 分发到 `check/<id>`；满足条件则调用 `complete/<id>`。`complete` **第一行先 `bounty_done=1`**，再发积分/物品/经验/提示，因此同 tick 或后续 tick 不会重复结算（E2E 验证：再注入一次击杀，积分不变）。
3. **重选**（`reroll`）：`/trigger` 设置 `bounty_reroll=1` 后，下一 tick 第 6 行进入：未完成且当日未重选 → 重新 `roll` + `bind` + 公告，`bounty_rerolled=1`，消费 trigger（tick 内 `scoreboard players set @s bounty_reroll 0`）；已完成或当日已重选则拒绝并清回 0。`done` 玩家重选被拒、`rerolled` 玩家重选被拒都有 E2E 断言。
4. **跨日**：全局日变化后，tick 第 4 行对所有 `bounty_day != #day` 的玩家重新 `assign`（离线过的玩家上线后才发生）。积分清零？不会——积分只加不重置；`new_day` 不扣分、不发奖（E2E 验证：跨日后积分不变、重选额度恢复、击杀快照重置）。
5. **trigger 的启用**：`scoreboard players enable` 只对在线玩家有效；跨日后 assign 再次 `enable`。因此重选额度是"每个悬赏日一次"，不是一次性。

### 3.3 击杀统计的真实语义

- `minecraft.killed:<entity>` 是原版统计 criterion；玩家的真实统计存在 `world/stats/<uuid>.json`，计分板是镜像。**用命令改分数不等于改真实统计**——所以 E2E 里的"击杀"只用于验证后续命令链，不证明真实战斗统计会被如何更新（核验笔记 §5）。
- 本包只做"目标统计分数是否比接单快照大"的判断，不对击杀来源做额外归因。哪些间接击杀（TNT、火、摔落、驯服狼等）会推进 `minecraft.killed` 统计，需按原版行为和 1.20.1 实测，不能由"玩家参与了伤害"推断（核验笔记"必须实测"清单）。
- 设计上的验证边界：本次没有真实玩家用武器击杀；没有做 `/save-all` + 重启后统计与分数的一致性实验；没有验证统计更新是否会覆盖手动改过的分数。所以真实战斗/重启后的行为在 README 中标注为未验证。

## 4. 随机分布：顺序条件概率

1.20.1 没有 `/random`（1.20.2 才加入）也没有 `/scoreboard players random`（Bedrock 语法）；随机数可用 `minecraft:random_chance` 谓词等。本包的 `roll` 顺序执行 `roll/<id>` 谓词，前面的失败才评估后面的，全部失败落入 `fallback_id`。

**公式**：目标顺序为 1..N，条件概率 `c_i`，则

- 第 i 个目标的有效概率 `p_i = c_i * Π_{j<i}(1 - c_j)`；
- 全部失败的概率 `p_fallback_tail = Π_j(1 - c_j)`，累加到 `fallback_id` 上。

因此 `chance` 是条件概率，后面的目标天然被前面"过滤"一次。当前配置不是凭感觉填的，而是**按目标有效分布反推**得到（`tools/build.py` 的 `selection_probabilities` 输出、单测断言）：

| 档位 | 每个目标的有效概率 | 说明 |
|---|---:|---|
| 普通 easy | 14.0%（僵尸含 fallback 后 18.0%） | 4 个目标 |
| 进阶 medium | 7.0% | 4 个目标 |
| 高危 hard | 4.5% | 2 个目标 |
| 传说 legendary | 3.0% | 1 个目标 |
| fallback 余量 | 4.0% | 归入僵尸 |

合计 100%，`tools/build.py` 输出 `selection_probabilities` = `{1:0.18, 2:0.14, ..., 11:0.03}`。**设计教训**：如果直接把"期望概率"填进 `chance`，最后的目标会被前面的失败概率连乘压到极低（本包调参前监守者只有约 0.43%）；写配置时要区分"条件概率"与"有效概率"，并用生成器/测试锁住有效分布。

`random_chance` 每次谓词求值是否独立重抽有 Wiki 说明与社区旁证，但 1.20.1 上"样本频率是否等于配置概率"本次**没有做大样本统计实测**；我们只验证了生成器的数学结果和游戏内命令链能运行。核验笔记 §3 给出 1.20.1 待测清单。目前 21 次 E2E 中目标数次变化（1→4、4→7、7、2→9 等），只能说明随机链在多个目标间工作，不能证明分布精确等于配置。

## 5. 测试架构：三层验证

```
配置 targets.json
  └─(Python) build.py → pack/
        ├─ 离线单测 test_build.py (6 项, 无游戏)
        ├─ 原版 1.20.1 服务端加载 (语法/目录/重启/reload 校验)
        └─ Fabric 1.20.1 + Carpet + RCON 实机 E2E (21 项, 假人)
```

- **为什么需要服务器**：数据包在 `/reload` 时才被完整解析，JSON 合法性/命令语法/计分板 criterion 只有加载时才能发现；只跑生成器单测发现不了 `displayName` 大小写、objective 名过长、命名空间解析等问题（本包三个问题分别由实际加载暴露）。
- **为什么用 Carpet 假人**：RCON 控制台没有玩家执行上下文，`@s`、`@a`、`give`、`xp` 都无目标（核验笔记 §0 第 7 条）。Carpet 的 `/player <name> spawn` 提供可执行玩家命令的假人，可用 RCON 驱动；这让我们在无客户端的情况下验证玩家上下文的命令链。
- **为什么用 RCON**：测试脚本（Python 标准库）通过 RCON 执行命令、读取计分板；无需开客户端，便于每日回归。需要服务端开启 `enable-rcon`、`rcon.port`、`rcon.password`。
- **Java 版本**：项目最终证据是 **Java 17.0.12**（官方 1.20.1 version JSON 要求 Java 17）。开发早期曾用 Java 23.0.1 启动同一套 Fabric 1.20.1 服务端且 `Done`，但最终 21/21 回归在 Java 17 上重跑，避免把非官方运行时当验收环境。

### 5.1 实测得到的 E2E 坑

- Carpet 假人名字会被转换成小写（`BountyQA` → `bountyqa` 在线），而计分板持有者区分大小写；脚本必须用**小写名**读写分数，否则会读到离线残留或"No value"。
- 重载后要强制玩家"新的一天"可执行 `scoreboard players set <bot> bounty_day -1` 再 spawn；否则可能沿用当天已完成的悬赏导致测试前置不成立。
- 脚本每次重选前要确保 trigger 已启用（数据包会 `enable`）；若前一步直接 `trigger` 而没重新接单，分数可能已被消费，命令看起来成功但下一 tick 无事发生。E2E 用"先等状态，再断言"的方式处理。
- 停止服务器会让 `/player` 假人掉线；测试完用 `/player <bot> kill` 清理，避免残留实体和玩家数据。对不存在的假人执行 kill 会返回 `Can only manipulate existing players`（脚本视为已清理）。
- 只发 `datapack reload` 不会重载：1.20.1 用 `/reload`；测试脚本开头必须确认重载成功，否则会测到旧数据包。
- 解析 `scoreboard players get` 时，目标无分数返回错误文本而非 0（例如 `Can't get value of ...; none is set`）；E2E 的读取函数把这种情况映射成 0。
- `xp query <玩家> points` 显示的是**当前等级内进度**，不是总经验点；发放 `xp add ... points` 后不要用这个命令验证总经验，应看命令回执/背包/等级变化。

### 5.2 证据位置与当前结果

- 生成器静态检查：`python -m unittest discover -s projects/bounty-board/tests -p test_build.py -v` → 6/6 OK（2026-12-27；调参后的最终包）。
- 实机：`tests/e2e_rcon.py` → 21/21 PASS（2026-12-27，Java 17.0.12 + Fabric Loader 0.20.1 + Fabric API 0.92.13+1.20.1 + Carpet 1.4.112+v230608）。
- 证据摘要：`projects/bounty-board/tests/EVIDENCE-2026-12-27.md`；每日记录：`daily/2026-12-27.md`。
- 未验证边界见项目 README §8；核验笔记的"必须用真实 1.20.1 服务端验证的事项"清单。特别提醒：本包没有在真实客户端上验证 UI（标题/聊天/音效/右侧栏渲染），没有验证真实战斗击杀与间接击杀归因，也没有验证 26.x。

## 6. 可复用的范式

1. **配置驱动生成**：`targets.json` 改目标，`build.py` 生成函数/谓词/标签；`pack/` 是提交的构建产物，单测锁定"磁盘上的包 = 生成器输出"，避免手改产物漂移。
2. **玩家状态用计分板持久化**：全局时钟与玩家关联状态放 scoreboard 假名/玩家分数，天然随世界保存、天然幂等；不要用需要"启动/停止"的外部状态机。
3. **补接而非补算**：离线玩家不补历史天数，只在上线时追上当前日，避免离线期间的奖励/惩罚滚雪球。
4. **先做可回归的实机测试**：不需要真实客户端的部分全部脚本化；不能自动化的部分（视觉、声音、真实战斗）在 README/证据中明确标未验证，而不是用命令注入冒充真实击杀。
5. **版本边界显式化**：1.20.1 的目录复数、无 `/random`、`pack_format` 15 与 26.x 的格式 129.0 / Java 25 要求互不兼容；本仓库的 1.20.1 数据包是"内容型基线"，不是最新版本基线。生态调研显示 2026 年工具链支持很快、内容 Mod/整合包多在 1.20.1/1.21.1 停留，所以两条版本线要分开维护（[生态调研](../research/2026-12-27-ecosystem.md) §0、§1.4）。

## 7. 后续可选方向

- 全服排行榜（用计分板 + 展示实体/书与笔，或模组 API）；更多日事件（双倍悬赏、连杀、悬赏板）。
- 真实客户端/真实战斗的验收脚本（MCC 或 Mineflayer；注意 `minecraft-data` 对最新版协议支持滞后，见生态调研 §0 第 8 条）。
- 26.x 迁移研究：先确认 `pack_format` 与数据包目录、`/random`/宏等新能力，再决定是否把本作品迁成新版基线；不要直接把 1.20.1 包改个 `pack_format` 数字。
- 把 E2E 自动化进每日构建（用本机 Java 17 + Fabric 服务端的启动/关闭脚本）。

## 8. 依据

- [数据包核验笔记（1.20.1，S1–S21）](../research/2026-12-27-datapack-12201-notes.md)
- [Minecraft 生态调研（截至 2026-12-27）](../research/2026-12-27-ecosystem.md)
- Minecraft Wiki：[Data pack](https://minecraft.wiki/w/Data_pack)、[Pack format](https://minecraft.wiki/w/Pack_format)、[Scoreboard](https://minecraft.wiki/w/Scoreboard)、[Commands/trigger](https://minecraft.wiki/w/Commands/trigger)
- 本项目实测记录：[EVIDENCE-2026-12-27](../../projects/bounty-board/tests/EVIDENCE-2026-12-27.md)；最终证据运行见 [daily/2026-12-27](../../daily/2026-12-27.md)
