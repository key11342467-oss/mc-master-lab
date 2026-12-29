# 卷三 C3/C4 实装前交叉核对 · 验收注记

> 核对日：2026-12-29 晚 · 基线：`HEAD=044c2a7`（切片 10；任务给的 `c6ab66e` 之后仅 CI/README/切片文档/`test_slice`/`make_slice` 有 diff，`tools/build.py`、`game.json`、`docs/design/*` 无 diff → 下文行号按当前 HEAD 复核有效）。
> 方式：只读 + 小段 python/grep；未跑全量测试、未跑 Minecraft、未复跑 e2e。未核实项集中在 §5。
> 输入：C1/C3/C4 设计稿、C2 调研稿、任务板节选、`game.json`、`build.py`、`e2e_v4.py`、`e2e_rcon.py`、`test_build.py`、`test_confirm_ingame.py`、`lint_corpus.py`、`gen_world.py`、`word_altar_ingame.py`。

## §0 结论先行

- **C3：可开工，但不能按稿原样开工。** 数据层（卡/遗物/事件/契约/词缀）、游侠、Boss P3 三条线本身成立；开工前必须先做 §4.1 的接口/命名冻结——其中 `ab_contract_offer1..3`（18 字符）会被 `build.py:322` 直接判死，`card_pools` 不过滤 class、`ab_unlock2` 自动写、契约 6–10 门槛三处必须与 C4 一次对齐。
- **C4：W4(HUD)/W1(图鉴) 可先开工；W2 依赖 C3 接口冻结；W3 目前没有可用的每日 e2e 注入通路**（`e2e_v4.py:385–409` 白名单拒绝 `scoreboard players set`/`trigger`，而 C4 要求 bot 不改、e2e setup 注入 `#daily`）。C4 必须按**旧 camp** 坐标落地，不能改用 C2 新营地坐标。
- **需要用户拍板 6 项**（§2，已合并去重 D1–D21/Q1–Q10/C1 待决）；其余平衡数值与 HUD 文案降级属实装自定。
- **"契约 -4 印记"不是 C3 契约系统**，是现有卡 10「深渊契约」的既有惩罚（`finish/contract_penalty`，`build.py:2255–2260/2263`）；C3/C4 混名，须正名，否则新增契约的文本、HUD 与 e2e 断言会互相污染。

| 对象 | 判定 | 进入实装的条件 |
| --- | --- | --- |
| C3 | **有条件可开工** | 修 §4.1 的 1–3、7 项（超长名、`ab_unlock` 位值/停写 `ab_unlock2`、契约 6–10 schema、卡池 class 过滤、`@s ab_contract` 语义） |
| C4 | **W4/W1 可开工，W2 待 C3 接口，W3 待补每日 e2e 通路** | 旧 camp 坐标、`ab_unlock` 正名与位值、`ab_codex_z` 补列、`ab_daily_best_day` 改名、allow-list/驱动/守卫 |
| 用户 | 6 项拍板（§2 U1–U6） | 不阻塞 C3 数据层与 C4 W4 起手，阻塞方向/数值定稿 |

## §1 核对表（稿中说法 → 代码实况 → 判定）

### 1.1 C3 现状数字与钩子

| # | 稿中说法 | 实况 / 位置 | 判定 |
| --- | --- | --- | --- |
| 1 | 卡 28 / 遗物 8 / 事件 12 / 敌人 21 / 词缀 6 | `game.json` 实测：cards 28（16 张无 class + 12 张 class=0）、relics 8、events 12、bestiary 21、affixes 6 | **成立** |
| 2 | 现有敌人行为 "30+"，C3 做 33 条 | `bestiary` 每项仅 `mob/name/hp/atk/speed/armor/hand`，无 behavior 字段；无 `ab_beat`/`beh/*`；C3:18 的 "30+" 是任务板口径，代码里数不出来 | **需修正措辞**：应写"现无行为表，33 条全新增（A1/A2 复用原版 AI）" |
| 3 | `card_pools` 不按 class 过滤 | `build.py:621–625` 只按 rarity 分池；class 门控只在 `draft/check`（1663–1665）与 `shop/check_card`（3054–3056） | **成立** |
| 4 | 游侠牌会不会进剑士三选？ | `draft/take/{idx}`（1641–1657）从池抽 → `draft/try`（1595–1603）须过 `draft/check` 才写 offer；`draft/roll_slot`（1581–1589）按 `draft.attempts=7` 重试，用尽走 `draft/fallback` 扫全卡 | **部分成立**：游侠牌进"抽取池"但**不会出现在三选**；代价是稀释/耗尽 7 次重试并走 fallback。仍应按 C3 D12 加 class 过滤 |
| 5 | `ab_skill` 可作新 trigger | 现无 `ab_skill`；剑士技能走 `ab_use`（钓鱼竿 used）+ `skill/use` 分发（`build.py:1933`）；`ab_beat`/`ab_contract` 现均无 | **成立（须新注册，并计入 trigger 数）** |
| 6 | `ab_altar` 已被占用？ | 是：现有 trigger（`build.py:62`；`player/triggers` 1331–1333 → `word_altar/offer`，B10 投词祭坛）；C3 未复用、C4:196 也对齐避让 | **成立（两稿均已避）** |
| 7 | `ab_contract` trigger/objective 是否被占 | 无同名 trigger/objective；但现有卡 10 key=`contract`、名**深渊契约**，且 `finish/contract_penalty`（`build.py:2255–2260`，由 `finish/bank:2263` 调用）做 -4 印记 | **"空闲但名撞车"**：新契约系统须正名（§3-4） |
| 8 | `ab_event` 沿用 | 现有 `#run ab_event`（事件房 id）与 `event/show`（`build.py:2725` 一带） | **成立** |
| 9 | `ab_contract_pick`/`ab_contract_offer1..3` | `ab_contract_pick`=16 字符合法；`ab_contract_offer1..3`=**18 字符**；`ab_daily_best_day`=**17 字符** → `build.py:322` `[a-z0-9_]{1,16}` / `:324` `len<=16` 硬失败（1.20.1 运行时已无 16 限制，但此校验仍在） | **不成立**：`ab_contract_offer1..3`、`ab_daily_best_day` 必须改名或放宽校验（推荐改名） |
| 10 | Boss 现有 enrage 阈值 0.50 | `game.json.bosses` 3 个（101/201/301）均 `enrage.threshold=0.5`；`boss/check` 只在 `ab_bphase==0` 扫描（`build.py:1372`）；`boss/check_{bid}` 3486–3491、`boss/enrage` 3493–3508、`_require` 460 | **成立**；C3:480 引用的 `3410–3439` 已过时（实为 3479–3508，偏 +69） |
| 11 | `e2e_rcon` 45% 断言 | `tests/e2e_rcon.py:208–221`：hit=`max(1,int(bmax*0.55))`（213）、`wait_for(bphase==1)`（217）、adds≥1（218–219）；仅当 hit 前 Boss 近满血，剩余≈45%；P2:65–35% 吸住 | **成立但脆弱**：若 bot 已先把 Boss 削到 <90%，剩余可 <35% 触发 P3；P2 先置 `ab_bphase=1` 再 P3，`wait_for(1)` 仍应过（推断，**未复跑**） |
| 12 | Boss P3 改造点 | `boss/check` 1372 改 `0..1` 成立；`run/tick_fighting:1392` 清场即走 `run/cleared_main`（Boss 阶段 3 清场也经此，故 C4 的 a{act}s3 解锁挂 `cleared_main` 首行可行）；C3:498 称 `ab_p3add` 上限、C3:545 又称用 `#run ab_tmp` 临时 | **成立，1 处口径不一**（`ab_p3add` 是 objective 还是临时，实装自定） |
| 13 | 游侠解锁 `ab_unlock2` | 现无 `ab_unlock2`；C3:441 原本"累计印记 ≥30 自动写 `ab_unlock2`"；C4:37/156/207 要求删自动写、改读 `ab_unlock`/`tag=ab_unlock_3` | **需按 C4 改**（但 C4 位值写错，见 §3-2） |

### 1.2 C4 前提与跨稿接口

| # | 稿中说法 | 实况 / 位置 | 判定 |
| --- | --- | --- | --- |
| 14 | "C2 未交付"（C4 A6，:39） | C2 已交付（切片 10）：31 模板、`world.zones` 3 幕×10 房 + camp 单房、布局 x=2432..2671/z=2432..2831、forceload 200+44=244、`world/zones_*` 7 函数、`runtime_wired=false`、`run_start_hook=not_wired`；旧十房/`world/setup` 291 行/20 `ab_gate` 零改动 | **不成立（前提过期）**；但旧 camp 仍活跃 → 结论见 #16 |
| 15 | 九区 ↔ `world.zones` 布局与 `zones_setup` 门/marker | `game.json.world.zones.acts.{1,2,3}.rooms` 各 10，`zone_key` 与 C1 九区一一对应（a1s1 叠墙聚落=vertical、a1s2 分叉走廊=fork、a1s3 叠墙井院=well；a2 高耸厅堂/圆形密室/碗状空间=hall/circle/bowl；a3 龟裂白地/扭曲树林/停滞水域=whitefield/forest/water）；camp 单房 `(2432,251,2432)`；C4 A1 的 "a{act}s{stage} ↔ 第 (act-1)*3+stage 区"成立 | **成立** |
| 16 | 四件套/契约祭坛坐标 | 旧 camp 27×8×27 原点 `(1856,251,2080)`；C4 默认四件套 `(1862/1869/1876,252,2103)`、祭坛 `(1869,252,2097)` 位于旧 camp 南侧；12 碑环最近槽 z=2098、x=1865..1878，数据上不重叠（**未逐格/未实机**）。C2 新 camp 在 `(2432,251,2432)` 且未接线（`world/setup` 仍旧 291 行、load 仍旧 44 forceload） | **按旧 camp 成立**；若照 C4 A6 改用 C2 新营地坐标会落到未接入的展示翼 |
| 17 | `ab_act`/`#run ab_act` 与三幕翼 | `run/start:1517` 置 `#run ab_act=1`；`run/cleared_main`（2235）→ `next_stage`（2241，stage 1→2）/ `go_fork`（2232，stage 2→3）；`next_act`（2245–2252）读 `#run ab_act` 后写下一幕——C4 需在**写新 act 前**读旧 act（C4 §3.5 已注，实装核对） | **成立（待实装核对读序）** |
| 18 | C4 新 trigger/objective 名是否冲突 | `ab_codex`/`ab_unlock`/`ab_daily`/`ab_contract_pick` 现均未占用（现有 18 个 trigger：`build.py:60–62`）；但 **`ab_unlock` 同时被 C4 当持久 8 位掩码（:169）和 trigger（:443/:500）** | **名不冲突；身份冲突**（§3-2） |
| 19 | 每日固定日 20270107 与现有 e2e 兼容 | `2026-12-29 + 9 天 = 20270107 = 4971`（C4:247：契约 10 贪利 / 利 3 轻盈 / 弊 4 迟滞）；日期公式本身成立。但 `e2e_v4.py:385–409` 的 RCON allow-list **不含** `scoreboard players set`/`trigger`，`function` 只放行 `abyss:admin/reset`；bot 不改（C4:420/:553）就不会触发 `ab_daily`；`daily/start` 若直接调 `run/start`（1501）还绕过 `lobby/start_request`（1476–1490）的 owner/phase/维度守卫 | **部分成立**：需补 allow-list 函数 + 驱动 + 守卫（§4.1-5） |
| 20 | HUD 现有行数/假名数/15 行上限 | 现 8 行（`build.py:3546–3562`：stage/hp/gold/marks/relics/kills/verb/confirm）+ 标题 1；假名 9+81+201+101+9+101+6+3=**511**（"502"是前 6 行口径，`test_build.py:362–383` 的旧断言）；`hud/*` 共 16 函数（9 生成 + guide×7）。C4:15 目标 14 行+标题=**15 行**，正好顶到 1.20.1 侧栏 15 行上限（C4:18 自认需实机，:402 已给降级 ①13 行 ②每日行仅每日局） | **现状成立**；C4:29 的 "502 假名" 是旧口径，按全 8 行应写 511；14 行+标题上限**未实机** |
| 21 | 测试断言迁移 | `test_build.py:362–383` 断言 6 行计数与合计 `502` 裸名；`test_confirm_ingame.py:309–318` 断言 `upd[-3:]==[hud/kills,hud/verb,hud/confirm]`；C4 新行全插在 `hud/kills` 前 → 两处都要改（C4:415 已列 `test_build`，未提 `test_confirm_ingame`） | **需修正**：漏列 `test_confirm_ingame.py:309–318` |
| 22 | 基线函数/文件/trigger/objective 增量 | 实况：956 函数 / 75 predicates / 1083 文件 / **18 trigger**（C4 用 949/1076/16 为基）。C4 增量 ≈106 函数、≈111 文件 → 换算 ≈**1062** 函数、≈**1194** 文件；trigger 18+4=**22**（若 `ab_skill` 由 C4 注册则 23；C4:433/:500 写 16→20 少 2）。objective：C4 §6.1 图鉴 5 状态漏 `ab_codex_z`（:116 需要）→ 20 状态、C4 增量 +24（非 23）；C4:433 标题"22"同样少 1 | **需换算/补数** |
| 23 | 契约 6–10 门槛与 "-4 印记" | C3 D3 建议 `unlock_marks` 10–30；C4:156/541/555 要求 `unlock_marks=0` + `requires_tag=ab_unlock_7`。"-4 印记"不在 C3 契约 10 条内，实为**卡 10 深渊契约**（`game.json cards[10]`、`finish/contract_penalty:2255–2260`、`:2263` 调用）；C4:117/321/519 把它当契约系统 | **需对齐+正名**（以 C4 契约为准；-4 归卡 10） |
| 24 | 遗物/事件/图鉴 key 对齐 | C3 遗物 9–20 名称与 C4 图鉴枚举一致；C4 选 4 旧事件 `blood_spring/bounty_note/stone_tablet/abyss_echo` 均存在；C3 新事件 E13/E19/E20 = 井台绳结/无人收的灯/池边的空舟 与 C4 一致；精英 6 构成与 bestiary 一致；60=21+9+3+20+7、首见 92=27+9+9+40+7 算术成立 | **成立**（未逐条核 C3 全部卡/事件名与 60 key） |

## §2 需用户拍板清单（合并去重 D1–D21 / Q1–Q10 / C1 待决）

> 判据：影响方向、玩家可见命名或数值目标、且事后改动会牵连 BGM/图鉴/e2e 的才上交；其余默认按稿、实装自定。

| # | 问题（来源） | 默认建议 | 影响面 |
| --- | --- | --- | --- |
| U1 | **幕名/Boss 名迁移时点**：C1 待决 3 未定；现 `acts.name` 仍是锈铁斗场/余烬回廊/永夜王座，C3:533 沿用旧 Boss 名，C4 图鉴 `source` 已用 C1 新九区名（叠墙聚落/肋穹厅堂/白地碑林） | C3/C4 只采纳**九区名**（图鉴/契约/文本）；`acts.name` 与 Boss 名留到 C6 统一迁移；若希望 C3 一起改，需同步标题/BGM/`lint_corpus` 专名白名单 | 玩家可见命名一致性、lint 白名单、测试 |
| U2 | **每日是否要求"同日同种子"**：vnext 口径"固定契约+种子"，C4:14/:224 明说**无 RNG 种子**（只固定契约/利/弊，选牌/敌人/事件仍随机） | 接受 C4：每日 = 日期查表（契约/利/弊）+ 文本页，不固定 RNG；vnext 的"种子"解释为查表 seed | 每日公平性/可复现性；若要固定种子需改随机链，成本高 |
| U3 | **图鉴 60 构成**：C4 用"敌 21 + 区 9 + 首领 3 + 遗物 20 + 事件 7"替代 vnext"敌 30"（C4:12/Q1/Q2） | 接受 21+9（不动敌表；行为 33 条覆盖现有 21 敌） | 图鉴 UI/文档口径；补 9 敌将破 C3"不新增敌" |
| U4 | **500 印记与 D1 十局节奏**（C4 Q4）：0/15/30/50/70/90/110/135；D1 十局预期 450–500 → 6–7 节点 | 保持 500；D1 验收只要求解锁 ≥5 且含 N5/N6 之一，N8 作为长期目标；若试玩 <6 节点再降 N7=90/N8=110（总 455） | 养成节奏、e2e 解锁用例 |
| U5 | **游侠门槛与契约 6–10 挂点**（C3 D3/Q3/Q10；C4 N3=30、N7=110） | N3=30 印记保持；契约 6–10 挂 **N7**（`requires_tag:"ab_unlock_7"`、`unlock_marks:0`）；若想十局内体验全部 10 契约，改挂 N2 并在 C3 改一行 | 契约解锁曲线、C3/C4 接口字段 |
| U6 | **每日 e2e 固定日**（C4 Q7）：20270107 = 契约 10 贪利/利 3 轻盈/弊 4 迟滞 | 20270107（与 C4 表一致，默认）；备选 20261229（同契约、利 1 金穗）或 20270109（契约 1）；改日只需重算样例行，但 bot 通关与断言需重跑 | e2e 断言、bot 通关、每日验收 |

**实装自定（默认按稿，无需用户）**：C3 D1 低血契约数值、D2 重赏 30/60/100、D5 借命 9/15/24、D7 短弓 4 伤、D8 追猎/穿云/回风数值、D9 冷却阈值、D14 契约 10 生命上限 12、D15 借命 24 次、D16 命中 12、D18 目标 80/140/20、D20 悬赏令权重、D21 弓弹药、S6 事件链第 2 段、S7 洗牌权重；C4 Q1/Q2（按 U3）、Q5 N8 曲目文案、Q6 遗物 >8 分页阈值、Q8 HUD 2 字名与降级旋钮（实机后调）、Q9 每日首胜只加印记（+5/8，不进 `run_marks`）、Q10 契约名归 C3；以及接口/工程自定：卡池 class 过滤写法、`ab_contract_offer1..3`/`ab_daily_best_day` 改名、`ab_unlock` 以 tag 为准、`ab_altar` 避让、`ab_codex_z` 补列、`ab_skill` 注册归属、e2e allow-list 扩展方式、函数/文件数换算。

## §3 交叉稿 / 跨系统不一致与过时数字

1. **C2 已交付 vs C4 前提（C4:39）**：C2 的新营地/九区在独立翼 `(2432,251,2432)` 且 `runtime_wired=false`、`run_start_hook=not_wired`；旧 camp `(1856,251,2080)` 仍是入口，`world/setup` 291 行/20 `ab_gate` 与 load 的 44 forceload 未动。C4 四件套坐标按旧 camp **恰好安全**，但稿面理由（"C2 未交付"）已过期，须改写并禁止后续改成新营地坐标。
2. **`ab_unlock` 三重不一致**：① 同一名字既当持久掩码（C4:169）又当 trigger 1..9（C4:443/:500）；② `ab_unlock = 3`（C4:37/:207）按 C4 自己的 0-index 位方案（"位 0+1"）是 N1+N2，**N3 应为位 2 = 4**；C4:447 又写"位 3"（若 0-index 是 8）；③ 判定真相在 tag `ab_unlock_3` 与掩码间摇摆。**建议**：`ab_unlock_3` tag 为唯一判定真相（C4 已写 8 个 tag），掩码改名 `ab_unlock_mask` 只作 RCON 证据/进度，C4:37/156/207/447 统一改为值 4。
3. **C3/C4 游侠接口**：C3:441 自动写 `ab_unlock2`；C4:37/207 要求 C3 删除自动写并改读；C3 原 D19 方案是 `ab_unlock` trigger/`#run ab_unlock` 初稿。需冻结为：C3 不写 `ab_unlock2`、`ab_unlock`；`check_class`/选职处读 `tag=ab_unlock_3`（或 `ab_unlock_mask` 位 2）；`ab_key_ranger` 由 C4 N3 掉落入库。
4. **"契约 -4 印记"正名**：C3 契约 10 条无 -4 条款；实为卡 10 深渊契约（`finish/contract_penalty`，`:2255–2260`；由 `finish/bank:2263` 调用；`run_marks` 先 +5（`finish/victory:2279–2280`）再 bank 扣 -4）。C4:117/321/519 与 C3 契约文本都该写"深渊契约（卡 10）"，避免玩家以为新契约自带 -4。
5. **契约 6–10 门槛与锁**：C3 D3 建议 `unlock_marks` 10–30；C4 要求 `0` + `requires_tag:"ab_unlock_7"`。且 C4:267 称"每日契约 6–10 不受解锁限制"，但 C4:36 又让 `daily/apply` 调 C3 `contract/apply`——若 `contract/apply` 按 `requires_tag`/`unlock_marks` 校验，**未解锁 N7 的每日局会被拒**。需约定：`contract/apply` 增 force 路径（如 `#run ab_dmode matches 1..` 跳过锁校验），或每日局走独立 apply。
6. **`@s ab_contract` 语义冲突**：C3:265 把 `ab_contract`/`offer1..3` 列为"当前契约/临时槽"并提示 `run/reset_scores` 需清；C4:179 读 `@s ab_contract` 判祭坛三选一状态、C4:448 又把它列为"持久字段、不在 C4 清零清单"。需冻结：`@s ab_contract` = 最近选择（持久，不随 `reset_scores`/cleanup 清），`#run ab_contract` = 本局生效值（`run/start` 复制，`daily/apply` 覆盖）；`run/start` 复制与 `daily/apply` 的插入顺序写死（复制在前、apply 在后，apply 后调一次 `contract/apply`）。
7. **超长名 / 漏计**：`ab_contract_offer1..3`（18）与 `ab_daily_best_day`（17）超 `build.py:322/324`；`ab_codex_z`（C4:116）未列入 §6.1 图鉴 5 字段 → 状态数 19→20、C4 增量 23→24、`:433` 标题 22→23；另 C4 的 trigger 增量按 18 实况应为 22（+`ab_skill` 则 23），C4:500 的 16→20 与 C4:433 的"22"都少 2/1。
8. **每日 e2e 通路**：`e2e_v4.py:385–409` allow-list 只放行 `function abyss:admin/reset` 等，`scoreboard players set`/`trigger` 被拒；`m1_playthrough.mjs` 不改（C4:420/:553）就无法注入 `#daily` 或触发 `ab_daily`；`daily/start` 直接调 `run/start`（1501）绕过 `lobby/start_request`（1476–1490）守卫（已在悬赏/他人挑战/非主世界）。→ C4:336 "e2e 在 setup 注入固定日"与 WBS 的"bot 不改"不能同时成立，须补 1 个白名单 admin 函数 + 驱动/参数 + 守卫。
9. **lint_corpus 专名/新文本**：C4 §6.5（:537–540）只给 `codex`/`unlock`/`daily` 加分类规则；C3 新增的 `contracts`/`behaviors`/`classes[2]` 文本没有对应规则（C3 全文未提 lint）；C1 已决 2 的"专名白名单"也尚未落地（C2 靠 `world.zones` 全 ASCII 规避，C2:56 记录过 103 个 unclassified 先例）。→ C3/C4 落地前须补 lint 规则 + 白名单（含叠墙聚落/肋穹厅堂/白地碑林/九区名/Boss 名/新怪名/契约名），并断言 unclassified 不增。
10. **过时行号/计数**：C3:480 `3410–3439` → 实 `3479–3508`；C3 e2e_rcon `210–220` → 实 `208–221`；C4 `run/cleanup:2338–2340` → 实 `2320–2342`（2338–2340 是 death_seen/owner/reset_scores，清屏在 2330–2331）；C4 基线 `949/1076/16` → `956/1083/18`；C4:29 "502 假名"（6 行口径）vs 全 8 行 **511**；C4 总表漏 `test_confirm_ingame.py:309–318` 的 `upd[-3:]` 断言迁移。
11. **图鉴 vs vnext 敌 30**：C4 Q1/Q2 已定"敌 21+区 9+首领 3+遗物 20+事件 7"，与 vnext"敌 30"不同（需 U3 确认）；C4:609 "现有 4 事件"属实。C4 图鉴 `source` 用 C1 区名，而 `acts.name` 仍旧名——需 U1 定稿，否则图鉴写"叠墙聚落"、幕标题写"锈铁斗场"。
12. **Boss P3/45%**：`e2e_rcon.py:213` 的 55% 只在 Boss 近满血时余 45%；若 bot 先削血，可能余 <35% 直接 P2→P3；`boss/check` 1372 改 `0..1` 后须复跑；C3:498 与 :545 对 `ab_p3add` 的定位矛盾（上限 objective vs `#run ab_tmp` 临时）。

## §4 实装前建议

### 4.1 先改基线（建议一次性冻结为 PR-0，C3/C4 共用）

1. **命名/长度**：`ab_contract_offer1..3` → 如 `ab_ct_o1..3`（或 `ab_ct_offer1..3`）；`ab_daily_best_day` → `ab_daily_bestd`；`ab_codex_z` 补入 C4 §6.1；`ab_unlock` 掩码改名 `ab_unlock_mask`（trigger 保留 `ab_unlock`），位值 N3=4；`ab_unlock=3` 三处改 4；`ab_unlock2` 停写；`ab_contract_pick` 只由 C4 注册（C3 不重复注册）；`ab_skill` 明确由 C3 注册并计入 trigger 总数（18+5=23）。
2. **契约接口**：C3 `contracts[6..10]` 加 `requires_tag:"ab_unlock_7"`、`unlock_marks:0`；`contract/apply` 增每日/强制路径跳过锁校验；冻结 `@s ab_contract`（持久）与 `#run ab_contract`（每局）语义及 `run/start` 复制→`daily/apply` 的顺序；契约 10 条名称/编号 1..10 冻结供 C4 引用。
3. **卡池**：`card_pools` 或 `draft/take` 增加 class 过滤（剑士池排除 class=2、游侠池排除 class=0 的剑士专属卡），并补"剑士三选不出游侠牌"测试。
4. **lint**：C1 已决 2 专名白名单落地 + C3 新块（`contracts`/`behaviors`/`classes[2]`）分类规则（C4 §6.5 扩一条或 C3 自加）；先记未分类基线，断言不增。
5. **每日 e2e 通路**：`e2e_v4.py` allow-list 增 `function abyss:admin/set_day`（内部 `scoreboard players set #daily ab_day <date>`，另可 `admin/daily_pending`）；bot 增 `--daily` 或在每日用例用独立 RCON driver；`daily/start` 加与 `lobby/start_request` 等价的守卫（owner/phase/维度/pending）。
6. **营地/接线**：四件套按旧 camp `(1862/1869/1876,252,2103)` + 祭坛 `(1869,252,2097)` 实机核对落位；不接 C2 新营地、不加 forceload；`world/setup` 仅追加实体与 tag。
7. **计数/断言**：`test_build` 的 956→≈1062、1083→≈1194、TRIGGERS 18→22/23、objective 增量 24、HUD 行数/假名；`test_confirm_ingame.py:309–318` 的 `upd[-3:]` 迁移；Bot 正则对"印记/遗物"新行的二次匹配回归（C4:420）。

### 4.2 建议顺序（结合 C4 的 W4→W1→W2→W3→W5 与 C3 §9）

| 步 | 内容 | 前置 | 备注 |
| --- | --- | --- | --- |
| 0 | **PR-0**：§4.1 的 1–4、6 接口/命名/计数冻结 + C3 数据层字段 | 无（可立即） | 半天–1 天；先冻结再写代码 |
| 1 | **C3-1 数据层**：卡 29–44、遗物 9–20、事件 E13–E20、契约 10、词缀 2、`classes[2]`/`kit/ranger` | PR-0 | C4 W4 的 44 卡/契约名/遗物 20 依赖它 |
| 2 | **C4 W4 HUD**（14 行+标题；先静态行，后接动态） | C3-1 | 与 C4 原顺序一致，但必须晚于 C3-1，不能真"无依赖" |
| 3 | **C4 W1 图鉴**（60 条/9 页/首见 92；旧 camp 书架；lint 白名单） | C3-1、PR-0-4、C2 zone | 与 W2 可并行 |
| 4 | **C3-2 契约+行为+词缀钩子**（`ab_beat`、`contract/apply`、P3 tick）+ **C3-3 游侠**（读 `tag=ab_unlock_3`，未解锁拒绝） | PR-0；游侠实机依赖 W2 | C3 Boss P3 数据/check 改动可与步 2–3 并行 |
| 5 | **C4 W2 解锁树+祭坛**（`unlock/buy_do` 写 `ab_unlock_mask`+`ab_unlock_3`+`ab_key_ranger`；契约 6–10 需 N7） | C3-1/步 4 接口 | 契约祭坛 3 选 1 用 C3 `contracts` |
| 6 | **C4 W3 每日**（日晷/apply/record/score；e2e 20270107 通路） | C3-2 `contract/apply` force、W4、W2、PR-0-5 | 先手工 RCON 验，再接 bot/driver |
| 7 | **W5 联调 + C3-5**：e2e_rcon 复跑、游侠/Boss P3/每日/HUD 实机、lint、离线测试 20/20、切片 | 全部 | 每日/14 行/HUD 宽度实机必做 |

> 与 C4 原顺序的差异：C4 把 W4 写成"无依赖、可最先合"，但 W4 的 44 卡/契约名/遗物 20 行要以 C3-1 为前提；C3 的 Boss P3 独立于 C4，建议提前并行以尽早暴露 e2e 45% 问题。

### 4.3 每块最小验收判据

| 块 | 最小验收（PASS 条件） |
| --- | --- |
| PR-0 | `build.py`/`test_build` 通过；所有新名 ≤16；无 `ab_unlock2` 写入；TRIGGERS/objective 计数与断言一致；lint unclassified 不增 |
| C3-1 | 44 卡/20 遗物/20 事件/10 契约/8 词缀计数；剑士三选无游侠牌；build 0 error；lint 0 unclassified |
| C3-2 | 10 契约各 1 条效果断言；`ab_beat` 600 归零；Boss 三阈值 0.65/0.35，`ab_bphase` 0→1→2 各触发一次；三 Boss P3 adds 上限；`e2e_rcon` PASS（或给出 45% 余量说明） |
| C3-3 | 未解锁选游侠被拒并提示；解锁后可选出战、4 技能/短弓/遗物生效；`ab_unlock2` 不再被写；剑士回归 |
| C4 W4 | 14 行+标题实机显示 15 行不截断；假名按行合计与断言一致（注明 752/743 与 511 旧口径）；`upd[-3:]` 迁移；bot 正则回归 |
| C4 W1 | 60 条/9 页/首见合计 92；`codex/show` 与 4 个触发；N5 首见 +1 仅一次；lint 0 unclassified |
| C4 W2 | 8 节点/500/余额/门槛；掩码=Σ2^(n-1)（N3=4）；`ab_unlock_3`/`ab_key_ranger` reload 后仍在；未解锁不可买、契约 6–10 未解锁不可选；旧存档（无 mask）N1 可买 |
| C4 W3 | 20270107 = 契约 10/利 3/弊 4；分数公式手算 1 例（含 -4 与 +5 顺序）；首胜 +5/N7 后 +8 仅一次/日；失败不记；跨日懒重置；pending 重启清零；未解锁 N7 的每日局可用契约 10 |
| W5 | 离线 20/20 文件 exit 0；e2e 旧 196 + 新用例；lint 基线；实机清单（四件套/游侠/P3/每日/14 行）；切片构建 |

### 4.4 Top 5 风险（附证据）

1. **每日 e2e 按稿无法自动化/无入口**：`e2e_v4.py:385–409` 拒 `scoreboard set`/`trigger`，`function` 仅 `abyss:admin/reset`；C4:336 要 setup 注入 `#daily`，C4:420/:553 又要 bot 不改；`daily/start` 调 `run/start`（`build.py:1501`）绕过 `lobby/start_request`（1476–1490）守卫。→ 必须新增白名单 admin 函数 + 驱动 + 守卫，W3 工期 +0.5–1 天。
2. **命名/长度/位值连锁**（不处理直接 build 失败或解锁判错）：`ab_contract_offer1..3` 18 字符、`ab_daily_best_day` 17 字符（`build.py:322/324`）；`ab_unlock` 双用（C4:169 vs :443/:500）且 `ab_unlock=3` 位值错（N3=4；:37/:207/:447）；C3/C4 交接点各写各的。
3. **契约接口未冻结**：`requires_tag`/`unlock_marks=0`（C4:156/555 vs C3 D3）、每日 6–10 "不受锁"（C4:267）与 `contract/apply` 的锁校验（C3）、`@s ab_contract` 持久 vs 清（C3:265 vs C4:179/448）、`run/start` 复制与 `daily/apply` 顺序。任一处错开，W2/W3 返工。
4. **C2 已交付与 C4 前提错位**：C4 A6（:39）仍写"C2 未交付"；C2 新 camp `(2432,251,2432)` 未接线（`runtime_wired=false`、`world/setup` 291 行/20 gate、load 44 forceload），旧 camp `(1856,251,2080)` 才是入口。若实施者按 C4 假设改用新营地坐标 → 四件套/祭坛落到未接入展示翼（且 C4 默认坐标是旧 camp）。
5. **Boss P3 与 45% 断言 / HUD 15 行两处实机悬点**：`e2e_rcon.py:208–221` 的 45% 只在 Boss 近满血成立，且 `boss/check` 只扫 `ab_bphase==0`（`build.py:1372`，改 `0..1` 后行为未验）；`ab_p3add` 口径矛盾（C3:498 vs :545）。HUD：14 行+标题=15 行正好顶上 1.20.1 侧栏上限（C4:18 自认需实机），而 511 假名/15 行上限/宽度均**未实机**；断言硬编码在 `test_build.py:362–383` 与 `test_confirm_ingame.py:309–318`。
   - *紧随其后（R6）*：C3 的 `contracts`/`behaviors`/`classes[2]` 文本与 C1 专名白名单未进 `lint_corpus`（C2:56 有 103 unclassified 先例）→ 不做则 lint/build 硬失败；C4 §6.5 只覆盖 C4 三块。

## §5 未验证与依据来源

**已读/已查**
- 设计/调研：`docs/design/2026-12-29-c1-nine-zones.md`（:15/:48/:351–354 等）、`2026-12-29-c3-content-archer.md`（§1–§10 关键节）、`2026-12-29-c4-systems.md`（§1–§8 关键节）、`docs/research/2026-12-29-c2-nine-zone-templates.md`（:10/:24/:56/:129/:180 等）、`docs/plans/2026-12-28-v4-taskboard.md`（节选，C2–C6/Gate 行）。
- 代码：`game.json`（cards/relics/events/bestiary/affixes/bosses/acts/world/player/draft/routes 实测计数）、`tools/build.py`（L60–62、318–324、460、621–625、1372、1392、1476–1544、1581–1665、1933、2228–2260、2261–2292、2319–2342、2699、2725、2799–2800、3054–3056、3208、3452、3479–3508、3546–3562 等）、`gen_world.py`（:1766 等）、`lint_corpus.py`（未含专名白名单）、`tools/e2e_v4.py`（:23、:385–409）、`tests/e2e_rcon.py`（:208–221）、`tests/test_build.py`（:101–104、110–111、362–383）、`tests/test_confirm_ingame.py`（:309–318）、`docs/research/2026-12-27-datapack-12201-notes.md`（:287/:502，仅作 16 字符限制依据）。
- 命令：`git log/status/diff --stat c6ab66e..044c2a7`（确认 build/game/design 无 diff）；`Select-String` 定位 C3/C4/lint/gen_world 行号；python 读 `game.json` 统计与坐标推算（camp 原点/12 碑环/四件套相对位置）；未执行 `build.py`/`test_*`/`e2e_*`/Minecraft。

**未核实（不编造，留给实装/下一轮）**
- C4 四件套/祭坛与 12 碑的**逐格**碰撞与右键可达性（仅数据初核；C2 新 camp 内未核对，因不采用）；旧 camp 家具/柱位。
- 1.20.1 侧栏 14 行+标题的实机显示、宽度、`/trigger ... set 0` 合法性；`e2e_rcon` 改 0.65/0.35 后未复跑；P3 触发 1 tick 间隙的实测时序。
- 每日 e2e 未做任何代码/实机验证；`e2e_v4._ALLOWED_PREFIXES` 未逐条列；bot 正则与 `state.hud` 解析未逐行核对。
- `objective` 总数（C4 自称现 79）未复核；C4 图鉴 60 个 key 未逐条比对（只核了枚举/构成与现有 4 事件/精英 6 体/遗物 8 名）。
- C3 D1–D21、S1–S9 全部数值未逐条复核；C3 所有新卡/事件名与 `lint_corpus` 分类未逐条核；C4 新文本条数（稿称 88 条）未复核。
- `docs/logs/daily/2026-12-29.md` 在 `docs/logs/` 下未找到（按任务路径检索为空），第 7 轮事实改以 C2 稿与切片 10 提交说明为准；任务板只读节选（C1/C2–C6/Gate 相关），未读全文；`docs/versions/v4-slice.10.md` 未读；`tools/word_altar_ingame.py` 仅读坐标/计数段（B10 行为以 `e2e_b10.py` 与报告佐证）。
- C2 的 `run_start_hook=not_wired` 接线时机未定（本注记只认定"当前未接线"）。`docs/design` 中 C1 的"待主会话确认"与 §2 U1 联动，未代用户下结论。
