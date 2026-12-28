# V4 切片 2 · 碑林（4.0.0-slice.2）

> 状态：**已验证并发布**（离线全绿 + B2 实机 91 项全绿；M1-5 自动通关部分验证 / 不稳定）· 2026-12-29（Asia/Shanghai）· Minecraft Java 1.20.1 · 数据包 `pack_format 15`
> 发布：合并 `8ba5603`（B2 分支 → main；B2 `e86ada2`/`e2a5f2f`，M1-5/HUD `0f241e8`）+ 收口 `ed7e096` + 文档回填 `7635f30`（tag 指向）；push `origin/main` + tag `v4.0.0-slice.2`；CI：run [52377122065](https://github.com/key11342467-oss/mc-master-lab/actions/runs/52377122065)（`ed7e096`）→ `success`（2026-12-28T20:17:01Z）、run [52377568349](https://github.com/key11342467-oss/mc-master-lab/actions/runs/52377568349)（`7635f30`，tag 所指）→ `success`（20:19:30Z）
> 发布包：`projects/bounty-abyss/dist/bounty-abyss-v4.0.0-slice.2.zip`（770 条目，1,104,052 字节，sha256 `391e8eb5fbe79f17769364188f8e8620a73418e89022eb89299a0970b600e40e`）
> 定位：切片 1 解决了「把一局搬进十间 3D 房间」；切片 2 补上**局与局之间的世界记忆**——每局结束（胜、败、放弃、或中途离开）都在营地碑林刻下一块战记碑。仍是 V4 预览，**不是 V4 正式版**（不含游侠、九室、B3+ 碑名系统与最终平衡）。
> 后续：B3 世界三回响已随 [切片 3 · 回响](v4-slice.3.md) 发布（2026-12-29 05:1x）；本切片的 zip 保留在 `dist/`，不再更新。

## 1. 相比切片 1 的增量

| 项 | 切片 1 | 切片 2 |
|---|---|---|
| 世界化第一幕 M1-1..M1-4 | 十间房、走门、HUD、资源包 | 不变（HUD 故障修复，见 §4.2） |
| M1-5 自动通关脚本 | 未完成 | `tools/e2e_v4.py` + `tools/bot-e2e/m1_playthrough.mjs` 已交付；6 轮 20 次 attempt 仅 1 次通关（03:16），HUD 根因修复；见 §5（部分验证，不稳定） |
| B2 营地碑林 | 无 | 12 槽碑位、材料→碑文语料（60 桶 87 条）、胜利/败北/放弃/静默四种刻碑、读碑、回绕、持久化 |
| 发布包 | `bounty-abyss-v4.0.0-slice.1.zip`（保留在 dist/，不再单独打 tag） | `bounty-abyss-v4.0.0-slice.2.zip` |

## 2. 碑林怎么玩

- **碑位**：营地（`1856,251,2080` 起 27×27）三面环着 **12 块碑**：北排 4 块、西列 4 块、东列 4 块，每块由深板岩碑座 + 錾制深板岩碑身 + 灯笼组成；碑前悬浮题名与正文（金色题名 + 白色诗句，1–2 行，每行 ≤13 字）。
- **题名**：`第 K 碑 · 类别`。类别共 11 种：`终章`（打完首领）、`未竟`（败北）、`自去`（放弃）、`无字`（静默/空局）、`未取`（回避事件）、`逢遇`（事件落定）、`拾遗`（拿到遗物）、`易物`（商店买过）、`破伏`（打过精英）、`暂歇`（休整过）、`交刃`（打过血战）。
- **刻碑时机**：
  - 胜利 → `终章`（3 条语料随机 1 条）；败北 → `未竟`（按幕 1..3 两条选 1）；放弃 → `自去`（按幕两条选 1）。
  - **静默**：中途离开（关游戏/掉线/切世界）让一局停在半路——无 owner 时 `ab_orphan` 累计 200 tick（约 10 秒）判为静默；下次 `load` 若发现 phase 还在 1–6 且无 owner，也会立刻补刻一块。静默碑按你留下的痕迹选材（买过东西、回避过哪个事件、事件结果、拿过哪件遗物、走到哪类节点），选不到就刻 `无字`。
  - 刻碑后聊天栏出现「碑林记下了这一局」+「[ 读最近的碑 ]」按钮；`/trigger ab_read set 13` 或直接右键碑身也能读。
- **读碑**：右键碑身（1.6×2.8 交互箱），或 `/trigger ab_read set 1`..`12` 指定槽位、`13` = 最近的碑。聊天栏依次给出题名与全文；空槽提示「（第 K 块碑还空着。）」；越界提示编号范围。
- **回绕**：12 块写满后，下一块覆盖最旧的一块（`ab_head` 1..12 循环）；营地永远保留**最近 12 块**。
- **持久化**：槽位分数（`#st1..#st12` 的碑 id、`ab_head`、`ab_last_stele`）在存档里；显示实体与交互箱在区块加载后按分数重绘/重召唤。重进世界、重开服务端后碑文与右键都还在。

## 3. 碑文从哪来（材料 → 桶）

语料由 `tools/stele_pool.py`（确定性，seed 20261229）生成 `tools/stele_pool.json`：**60 桶 87 条**（white 4 / death×3 各 2 / abandon×3 各 2 / boss 3 / avoid×12 各 1 / event×12 各 2 / relic×8 各 1–3 / shop 2 / elite 2 / rest 2 / fight 2），每条 ≤17 字、1–2 行。可达性：65 条可被 B1 生成器 `stele.generate` 复现（含 5 条 relic 首件），22 条为模板直出（white 1 + event 2 + relic 19），数据包内全部使用。`textlint.py` 守文风底线（禁比喻、禁「不是 X 是 Y」、禁顿悟、禁解释、禁游戏术语）。

| 局面留下的材料 | 石碑 |
|---|---|
| 商店买过东西（`ab_bought`） | `易物`（买的是遗物→80 条、秘卷→81 条；静默时先看这个） |
| 回避过事件（`ab_avoid_ev`） | `未取` → `avoid_<事件 key>` |
| 事件落定（`ab_choose_ev/opt/br` 精确匹配） | `逢遇` → `event_<key>` 的确定分支；概率事件分 success/fail 两条 |
| 拿过遗物（`ab_last_relic` + `ab_relic_cnt`） | `拾遗` → `relic_<key>_1/_2/_many`（1 件 / 2 件 / 3 件以上各一条） |
| 走到过岔路节点（`ab_node`） | `交刃` / `破伏` / `暂歇`（仅静默兜底；参加过战斗/精英/休整也各有标记） |
| 胜利 / 败北 / 放弃 / 无材料 | `终章` / `未竟` / `自去` / `无字` |

> 语料设计、可达性（relic 24 条中 5 条由 B1 生成器可达、19 条模板直出）与双读法说明见 [docs/research/2026-12-29-b2-stele-grove.md](../research/2026-12-29-b2-stele-grove.md) §3 与 [docs/research/2026-12-29-b2-stele-pool.md](../research/2026-12-29-b2-stele-pool.md)。

## 4. 实现概览

### 4.1 数据包（`tools/build.py` 生成，`pack/` 已重建）

- `game.json` 新增顶层 `stele`（12 槽位坐标/朝向、文本位置与缩放、题名/正文格式、11 类题名、10 条提示文案）。
- 新增 `ab_stele`（分数 + 碑位）、`ab_tmp`（随机/读碑临时）；新增战斗状态：`ab_quiet, ab_orphan, ab_relic_cnt, ab_last_relic, ab_bought, ab_visit_fight, ab_visit_elite, ab_visit_rest, ab_avoid_ev, ab_choose_ev, ab_choose_opt, ab_choose_br`。
- 新函数 63 个：`stele/` 15 个顶层（`carve, choose, notify, paint_all, paint_late, paint_late2, paint_ready, quiet, quiet_greet, quiet_pick, quiet_tick, read_adv, read_newest, read_request, read_show`）+ `paint/1..12` + `read/1..12` + `roll/<bucket>` 24 个；谓词 6 个（`stele/pick/{n}/{i}` 的 1/n 概率）；进度 `abyss:stele_read`（12 个 `player_interacted_with_entity` 条件，`rewards.function = stele/read_adv`，读后自动 revoke，可重复触发）。
- `world/setup` 追加：12 组碑身方块（y=252/253/254）+ 12 个 `interaction` 命中箱 + 调用 `stele/paint_all`；重绘的 summon 分支共 178 条（题名/正文/单行，分布在 `paint/*` 中）。
- 追踪接入：`relic/obtain`、`route/arrive_{fight,elite,rest}`、`event/opt`（回避与事件落定）、`shop/buy1_do`/`buy2_do`；`finish/{victory,defeat,abandon}` 在 `run/cleanup` 前 `stele/carve`、随后 `stele/notify`；`run/start` 重置 `ab_quiet`/`ab_orphan`；`player/tick` 增加静默宽限与 `quiet_greet`；`load` 增加初始化、静默补刻与 `ab_paint_wait` 标志；`tick` 增加四角 interaction 判据与 `stele/paint_ready`。
- 统计：**678 函数（+63）、75 谓词（+6）、757 文件（+70）**（build.py 自报；不含 10 个房间 nbt 时 pack 共 767 文件）。

### 4.2 重绘时序（B2 实机唯一硬骨头）

`load` 时区块实体尚未就绪：实测 `Done` 后约 1.7 秒十二个 `interaction` 才出现、约 2.6 秒旧的 `text_display` 才出现。若 `load` 里立刻 kill+summon，旧文本会在新文本之后"复活"导致重复。最终方案：

1. `load`：置 `#run ab_paint_wait 1`，不直接画。
2. `tick`：四角 `interaction`（`ab_stele_int_1/4/8/12`，覆盖 4 个区块）全部存在时 → `stele/paint_ready`：清 `ab_paint_wait`，立刻 `paint_all`，并 `schedule paint_late 2s` + `paint_late2 4s` 再各重绘一次清掉延迟冒出的旧实体。
3. `world/setup`/`quiet`/`carve` 仍直接 `paint_all`（这些时机区块已加载）；`load` 路径不用。

B2 实机 E2E 重启后校验了「重进世界后展示实体数 == 新状态应有数、无重复、无残留」（见 §5）。

### 4.3 测试与工具

- `tests/test_stele_ingame.py`（**456 PASS / 0 FAIL**，离线，新增）：池与配置契约、题名/正文格式、12 槽位方块与实体 NBT、`world/setup` 12 命中箱 + 178 个 summon 分支、`carve`/`choose`/安静补刻/读碑/回绕/追踪接线、load–tick–paint_ready 状态机、无引号空格/单引号注入等静态检查。
- `tests/evidence/b2-e2e-rcon.jsonl`、`b2-e2e-bot.jsonl`、`b2-e2e-server.log`、`b2-e2e-playthrough.txt`（91 项，探针服真机；`tools/e2e_b2.py` + `tools/bot-e2e/b2_stele_bot.mjs`）。
- `tools/e2e_b2.py` 走真实服务端 RCON：胜利/败北/放弃/静默四种刻碑 → 题名正文 → 通知与读碑 → 越界/空槽 → `advancement grant` 探针 → 回绕 → 重启持久 → 清场干净 → 请求 `stop` 干净停服（`Stopping server`）。
- HUD 修复（M1 遗留）：1.20.1 的 score-holder 参数不允许含空格的假玩家名，且引号会成为名字的一部分；原 `hud/*` 用 `"§c生命 §f0"` 导致 6 个 HUD 函数加载失败、侧栏为空。现改为无引号无空格名（`build.py` `holder()`），`test_build.py` 新增 502 个名字的合法性检查；修复后服务端日志 `failed_load=0`，bot 捕获 6 行侧栏。

## 5. 验证状态

| 判据 | 实测 | 结论 |
|---|---|---|
| 离线：生成器 + 不变量 + 语料 + 数据包接线 | `test_build.py` **278 PASS / 0 FAIL**；`test_resources.py` PASS；`test_stele.py` **282 PASS**；`test_stele_pool.py` PASS（9/9 节）；`test_stele_ingame.py` **456 PASS**；`test_e2e_v4.py` **175 PASS**；`gen_world.py --check` 10/10 | PASS |
| 切片包确定性与结构 | `make_slice.py` → 770 条目 1,104,052 B `391e8eb5…00e40e`；`test_slice.py` **54 PASS / 0 FAIL**（两次构建字节一致、manifest/README/条目校验、旧 zip 未动） | PASS |
| **B2 碑林实机 E2E**（探针服 Fabric 1.20.1 + Carpet + 真实 bot） | `tools/e2e_b2.py`：**91 PASS / 0 FAIL**（03:47），日志见 §6 | PASS |
| 静默刻碑 | 断线约 10.2 秒（200 tick）后重进 → `第 4 碑 · 无字`，tick 清零、`quiet_greet` 清理并提示 | PASS |
| 持久化 | 停服重启后 `#st1..4`/`ab_head`/`ab_last_stele` 与碑文一致；展示实体 8 个、命中箱 12 个；回绕后旧槽被覆盖、其余不动 | PASS |
| B1 战记碑引擎（被 B2 复用） | `test_stele.py` 282 PASS；200 局模拟 600 碑 lint 全过 | PASS |
| 自动通关 `e2e_v4.py`（M1-5） | 6 轮 20 次 attempt：**1 次通关**（03:16，attempt 2 到达「第二幕·1 阶段」结算、覆盖 6/6）→ 其余 5 轮全灭（03:22 0/3、03:33 0/3、03:48 0/3、03:55 0/3、04:02 0/5）；bot 战斗生存依赖 RNG（精英词缀/变体）；PASS 版 transcript 被后续轮覆盖，仅报告与 daily 记录实测数字 | **部分验证（不稳定）** |
| HUD 修复 | 服务端 `failed_load=0`；bot 捕获 6 行侧栏与正确数值（03:16/03:55 两轮日志） | PASS |
| CI | GitHub Actions（离线：build/test_build/test_resources/stele×3/slice） | run [52377122065](https://github.com/key11342467-oss/mc-master-lab/actions/runs/52377122065) → `success`（2026-12-28T20:17:01Z）（`ed7e096`） | PASS |
| 真机右键碑身（`player_interacted_with_entity`） | 探针服只能用 `advancement grant` 验函数链；RCON 无真实客户端右键包 | **未验证**（需真人客户端；`/trigger ab_read` 为兜底） |
| 真人试玩、碑文观感/字号/位置、BGM 听感、多人 | 未做 | **未验证** |

> 边界：自动通关与 B2 的 bot 都是 Mineflayer 客户端 + 探针服；B2 实机只覆盖「函数/实体/分数/advancement/重启」可观测行为，不覆盖视觉与真人手感。B1 生成器的 18 条双读法人工抽样未做。

## 6. 证据与复现

- 离线：`python projects/bounty-abyss/tests/test_build.py`、`test_resources.py`、`test_stele.py`、`test_stele_pool.py`、`test_stele_ingame.py`、`test_slice.py`（均在仓库根跑）。
- B2 实机：`python projects/bounty-abyss/tools/e2e_b2.py --attempts 1` → `tests/evidence/b2-e2e-playthrough.txt`（91 项）、`b2-e2e-rcon.jsonl`、`b2-e2e-bot.jsonl`、`b2-e2e-server.log`。报告关键行：服务端启动 `Done +13.1s`；断线 `03:47:08` → 静默刻碑 `elapsed=10.2s`；重启 `Done +17.6s`；`RESULT: PASS`（91 项）于 03:47:57；03:47:59 `Stopping server`。
- 自动通关：`python projects/bounty-abyss/tools/e2e_v4.py --attempts 3/5` → `tests/evidence/v4-e2e-playthrough.txt`（当前为 04:02 轮 0/5 FAIL；03:16 的 PASS 轮 transcript 未另存，实测数字见 `docs/research/2026-12-29-m1-e2e-playthrough.md` 与 daily）；离线 `tests/test_e2e_v4.py` **175 PASS**（主树 `.tools/bot-e2e/node_modules` 下跑）。
- 合并/发布：`v4-b2-camp-stele` 并入 main（`8ba5603`，无冲突）；收口 `ed7e096`；push `origin/main`（`b939fe3..ed7e096`）；tag `v4.0.0-slice.2`；CI run [52377122065](https://github.com/key11342467-oss/mc-master-lab/actions/runs/52377122065) → `success`（2026-12-28T20:17:01Z）。
- 切片：`python tools/make_slice.py`；`dist/bounty-abyss-v4.0.0-slice.2.zip`；清单 `slice-manifest.json`（sha256 规则见 `make_slice.py`）。

## 7. 已知限制与未验证

- **自动通关脚本不稳定**：bot 生存对战斗 RNG 敏感（6 轮 20 次 attempt 仅 03:16 1 次通关；03:22/03:33/03:48/03:55 各 0/3、04:02 0/5）；`e2e_v4` 至少 1 局通关即 PASS 的判据未稳定复现，后续继续调优（防御向抽牌/走位/苹果策略/尝试次数），不影响 B2 结论。
- **静默语义是近似**：无 owner 持续 200 tick 或 `load` 发现半局无 owner 才刻碑；单人时正常退出能覆盖；若在 10 秒内重进则静默碑要等下一次 load 才补上，第一次看到时营地可能还是上一局的 12 块。
- **概率事件**同一选项的 success/fail 两条都是为结果而设的短语（如「它押中了六点…」），不是「赌注」叙事；成功/失败文案与数值一致，但只记录落定后的事实。
- **题名/正文**为悬浮 `text_display`（无背景、居中、0.85 倍），远处 1.0 view_range 内可见；观感与遮挡未真人看图验收。
- 仍只有第一幕；无游侠、无九室、无 B3「世界回响」、无 B4 动词层、无 B5 确认协议、无 C 卷；B1 生成器尚未接进数据包（B2 用预制语料库 + 少量模板直出）。
- 真人试玩、多客户端、真实右键交互、BGM/音效听感、帧率与低配机表现未验证。

## 8. 下一步

- 调稳 `e2e_v4` 自动通关（见 §7），把「至少 1 局通关」变成可复现的回归；稳定后再考虑给切片 1 相关文档补最终结论。
- B3「世界回响」（措辞回响 / 存在转向 / 路径记痕）→ B4 动词层 → … 按 [V4 任务板](../plans/2026-12-28-v4-taskboard.md) 推进；B2 的 `stele/` 骨架与池子为 B3 提供映射基础。
- 真人验收：右键下一块碑、看题名/正文位置与字号、听 BGM；B1 18 条双读法人工抽样。
