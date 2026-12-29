# C3-1 数据层 · 交付报告（第 9 轮并行线 A）

> 分支：`v4-c31-data`（worktree `D:\Workspace\Mcproj-c31`，基线 main `ebee03e`）。未 push。
> 依据：`docs/design/2026-12-29-c3-content-archer.md` §0/§1/§2/§3/§4/§5/§7/§9；`docs/design/2026-12-29-c3-c4-pr0-freeze.md`（权威）；`docs/design/2026-12-29-c4-systems.md` §2.3/§4.3（仅接口）。
> 范围：C3 §9 第 1 步（数据 + 校验 + 静态生效 + lint 分类 + 测试）；契约钩子/行为/分裂荆棘/游侠技能与猎印箭矢/冷却槽/Boss P3 均**未实装**（见 §5 延后清单）。

## 0. 结论先行

- `game.json`：44 卡（新 29–44）/ 20 遗物（新 9–20，全部带 `rarity`）/ 20 事件（新 13–20，三条链 13→14、15→16、17→18）/ `contracts` 10 条 / 8 词缀（+split、thorns）/ `classes` 2（游侠 class 2）/ `skills` 5（shockwave + 游侠 4 主动，被动「远目」在 `classes[2].passive`）。
- `build.py`：新增独立 `validate_c3_data(game)`（在 `validate_v3` 末尾一行调用）；静态效果接入现有注入点（见 §3）；事件链运行时（`ab_evnext` 优先 / `chain_only` 不入池 / `acts` 过滤 / `next` 写入）已落地并可离线测；`arrows` 键只做数据/校验（生成包里留 `# arrows: deferred to C3-3` 占位）。
- 生成物：**1096 函数 / 159 谓词 / 1307 文件 / 163 objective（+30）/ TRIGGERS 18（未加 `ab_skill`）**。
- lint：`texts=1250（stele 87 / narrative 867 / ui 296）`、`violations=0`、`unclassified=0`、`problems=0`；pack `components=1598`、`occurrences=5949`。
- 测试：test_build PASS（428 PASS）/ test_lint_corpus 267 PASS / test_c3_data 127 PASS / 其余离线测试全绿（见 §6）。
- 状态：**DONE**（本线数据/校验/lint/静态生效/测试完成；动态项按清单留给 C3-2/C3-3）。

## 1. 数据落表（game.json）

### 1.1 卡 29–44（14 游侠 + 2 中立；全部 hunt 除守约 guard）

| id | key | 名称 | 稀有度 | 级 | class | 静态生效 |
|---|---|---|---|---|---|---|
| 29 | hunt_mark | 猎印 | rare | 3 | 2 | 数据/等级（动态 C3-3） |
| 30 | rain_inscription | 箭雨铭文 | common | 2 | 2 | 技能卡表数据（C3-3） |
| 31 | stalk_inscription | 追猎铭文 | common | 2 | 2 | 技能卡表数据（C3-3） |
| 32 | restring | 续弦 | common | 2 | 2 | 数据/等级（C3-3） |
| 33 | hunt_wind | 猎风 | common | 2 | 2 | 数据/等级（C3-3） |
| 34 | wind_step | 踏风 | common | 3 | 2 | 数据/等级（C3-3） |
| 35 | reverse_scale | 逆鳞 | rare | 2 | 2 | 技能卡表数据（C3-3） |
| 36 | pierce_cloud | 穿云 | rare | 2 | 2 | 技能卡表数据（C3-3） |
| 37 | eagle_eye | 鹰眼 | common | 3 | 2 | 技能卡表数据（C3-3） |
| 38 | gale_inscription | 回风铭文 | common | 2 | 2 | 技能卡表数据（C3-3） |
| 39 | volley | 连珠 | rare | 2 | 2 | 技能卡表数据（C3-3） |
| 40 | long_string | 长弦 | rare | 2 | 2 | 数据/等级（C3-3） |
| 41 | hundred_steps | 百步 | epic | 1 | 2 | 技能卡表数据（C3-3） |
| 42 | dense_rain | 密雨 | epic | 1 | 2 | 技能卡表数据（C3-3） |
| 43 | keep_oath | 守约 | common | 2 | 0 | **静态：每幕一次低血抗性 I 4/6 秒**（`ab_lv15_act`） |
| 44 | hoard | 积宝 | epic | 1 | 0 | **静态：结算每 10 剩余金币 +1 印记（≤3）** |

所有新卡 `card/apply/{id}` 均生成（等级 +1 + `run/effects`）；游侠卡只进游侠池（hard 池 30 卡 = 28 旧 + 2 中立；游侠池 44）。

### 1.2 遗物 9–20（旧 8 件补 `rarity`，效果/文案零改）

1–4/6/7 common、3/4/5/8 rare（按 C3 §2）。新件：9 弦音盒 common、10 猎获袋 common、11 砺石 common、12 风铃 rare、13 鹰羽 rare、14 赤铜哨 rare、15 铜弦匣 rare、16 猎印钉 epic、17 回风匣 epic、18 守夜灯 epic、19 悬赏令残页 epic、20 备份弦 common。
效果键（13 个新键）：`wave_arrows / kill_gold / kill_arrows / skill_damage / mark_duration / mark_damage / low_wave_heal / arrow_refill / boss_absorb / p3_buff / boss_marks / boss_heal / act_arrows`（后述静态/延后分工）。

### 1.3 事件 13–20（新字段：事件级 `acts`、`chain_only`；选项级 `next`；效果键 `arrows`）

| id | key | 名称 | acts | chain_only | 备注 |
|---|---|---|---|---|---|
| 13 | well_knot | 井台绳结 | [1] | – | opt1 `next:14`，effects `{gold:2, arrows:6}` |
| 14 | well_echo | 井底回音 | [1] | true | opt1 `{hp:-3, relic:true}` |
| 15 | candle_warmth | 烛台余温 | [2] | – | opt1 `next:16`，effects `{gold:-2, hp:8}` |
| 16 | ring_name | 铜环下的名字 | [2] | true | opt1 `{hp:-2, card:true}` |
| 17 | white_ruts | 白地车辙 | [3] | – | opt1 `next:18`，effects `{gold:3, arrows:6}` |
| 18 | stele_back | 碑背的刻痕 | [3] | true | opt1 `{hp:-3, relic:true}` |
| 19 | untended_lamp | 无人收的灯 | [1,2,3] | – | opt1 `{relic:true}` |
| 20 | pool_boat | 池边的空舟 | [3] | – | opt1 `{gold:5, marks:1}` |

**1.20.1 数值勘误（已写入数据并同步文案）**：`instant_health` 每次只能回复 4×amplifier 的生命，非 4 倍数无法精确回复（沿用既有 `_validate_event_fx` 的 4 倍数约束）。新事件正数回血按「最近 4 的倍数（半值向上）」归一：E14 opt3 2→**4**、E15 opt1 6→**8**、E17 opt2 5→**4**、E18 opt3 6→**8**、E20 opt3 3→**4**；负数扣血走 `/damage`，保留 C3 值（-3 / -2），校验放宽为任意非零整数。遗物 14 赤铜哨 `low_wave_heal.heal` 6→**8**（文案同步）。

### 1.4 契约 10 条（数据 + 校验，无钩子）

`{id, key, name, unlock_marks, requires_tag, rule, hooks, effects}`：
1 薄暮 `dusk`、2 丰饶 `bounty`、3 贫困 `poverty`、4 猎杀 `hunt`、5 复苏 `revive`（无 `requires_tag`）；
6 重赏 `reward`、7 轻装 `light`、8 增援 `reinforce`、9 偷闲 `idle`、10 贪利 `greed`（`requires_tag: "ab_unlock_7"`）。
全部 `unlock_marks: 0`（PR-0 冻结；6–10 挂 C4 N7）。`hooks` 为 snake_case 挂钩点列表（`spawn_speed_mult/gold_mult/relic_grant_bonus/…`），`effects` 为数值/布尔结构（逐条按 C3 §4.2 / C4 §4.3 数值：如 1 号 `gold_mult:1.4, enemy_speed_mult:1.3`；7 号 `max_hp_delta:-6, skill_cooldown_delta:-15`）。**未生成任何 `contract/*` 函数**。

### 1.5 词缀 +2

- `split` 分裂：`name/prefix/desc` + `trigger_hp_ratio:0.5, spawn:2, child_hp_mult:0.4, child_atk_mult:0.7, once:true`。
- `thorns` 荆棘：`name/prefix/desc` + `reflect_damage:2, radius:4, cooldown_ticks:20`。
不挂任何 bestiary 敌人、不生成函数（`affix/split`、`affix/thorns` 归 C3-2）。

### 1.6 游侠（class 2）

- `classes[2]`：`{id:2, key:"ranger", name:"游侠", unlock_marks:30, unlock_tag:"ab_unlock_3", skill:2, passive:{key:"far_sight", name:"远目", desc, effects:{wave_clear_arrows:4, wave_start_refill:{below:1,to:8}}}, kit:[…]}`。
- `kit`（§7.2）：锁链头盔/皮革外套/锁链护腿/皮革靴；副手十字弩「回风轻弩」；主手弓「猎风长弓」（Power I）；金苹果×2、熟牛排×8、箭×24「悬赏箭矢」；9 号位鱼竿「箭雨符文」（右键：箭雨；lore 基础 3 伤/5 格/6 秒，上限 8 伤/6 格/3.5 秒）。护甲/武器/鱼竿均 `Unbreakable`。`build_kits` 自动生成 `kit/ranger`，`run/start` 在 class 2 时发放（`run/clear_kit` 同步清理）。
- `skills[2..5]`（`kind:"ranger"`，`build_skills` 跳过，不生成 `skill/use/{2..5}`；`skill/cast` 仍只分发 class 1）：

| id | key | 名称 | trigger | 冷却槽 | 基础/下限 | 上限 | 其他 |
|---|---|---|---|---|---|---|---|
| 2 | arrow_rain | 箭雨 | ab_use | ab_cd | 120/70 | 8 伤/6 格 | ammo_cost 4 |
| 3 | stalk_arrow | 追猎箭 | ab_shot | ab_cd2 | 100/60 | 16 伤/18 格 | mark_seconds 6 |
| 4 | pierce_cloud | 穿云箭 | ab_bolt | ab_cd3 | 160/120 | 14 伤/20 格 | targets 2、marked_bonus 2 |
| 5 | return_wind | 回风 | ab_skill(1) | ab_cd4 | 120/90 | 8 箭 | base_arrows 4、speed_seconds 3 |

每技能带 `desc`（UI）与 `card_damage/card_radius/card_cooldown`（回风另有 `card_arrows`）映射，只引用 class 2 卡（29–42）。

## 2. 校验（build.py）

- `validate_v3` 末尾新增 `validate_c3_data(game)` 一行；既有校验块只做必要最小改动：`validate_v3` 遗物 8→20 / 事件 12→20 计数与 id、`V3_RELIC_EFFECTS` 扩 13 键（结构化键跳过数值检查）、`C3_RELIC_DICT_EFFECTS`、`V3_EVENT_FX` 加 `arrows`、`_validate_event_fx`（hp：正数 4 倍数 / 负数任意非零；arrows 正整数）。
- `validate_c3_data(game)` 检查：
  - id 连续/唯一：44 卡 1..44、20 遗物 1..20、20 事件 1..20、10 契约 1..10；卡/遗物/事件/契约名不重；event/card/relic key 唯一。
  - 新卡：字段齐全、`class∈{0,2}`、`max_level∈1..3`、`rarity∈RARITY`、tags 非空且 ⊆ 4 流派、游侠卡恰为 29..42、43/44 中立。
  - 遗物：`rarity∈RARITY`；13 个新效果键形状/数值（`kill_gold/kill_arrows={every,amount}`、`low_wave_heal={threshold,heal(4 倍数)}`、`arrow_refill={below<to}`、`p3_buff={speed,absorb}`、`boss_absorb/boss_heal` 4 倍数且 ≥4、其余非负）；9..20 key 顺序与 C3 表一致；新键全部被使用。
  - 事件：`acts` 合法（1..max_acts 无重）、`chain_only` bool、`next` 指向存在的 chain_only 事件且非自身/非概率选项/acts ⊆ 头事件 acts；chain_only 集合 == next 目标集合；8 个新事件 key 顺序；链映射恰为 13→14/15→16/17→18；常规池 17 条。
  - 契约：冻结 key/name 名单；`rule/hooks/effects` 非空且形状合法；`unlock_marks==0`；1–5 无 `requires_tag`；6–10 `requires_tag=="ab_unlock_7"`。
  - 词缀：总数 8 + `split/thorns` 的 `name/prefix/desc` 与全部数值字段。
  - 游侠：classes 恰 {1,2}；class1 unlock 0；class2 ranger/游侠/unlock 30/`unlock_tag=ab_unlock_3`/skill 存在/`passive` 远目 字段/kit 含鱼竿(hotbar.8)+弓+弩+箭、槽位不重。
  - 技能：恰 5（shockwave + 4 游侠）；游侠技能 `kind/trigger/cooldown_slot/base_*/cap_*/min_cooldown/desc`；`min_cooldown≤base_cooldown`；card 映射只引用 class 2 卡；回风 arrows / 穿云 targets / 追猎 mark_seconds / 箭雨 ammo_cost。
  - 引用完整性：bestiary affixes 解析、synergy tag ∈ 4 流派、事件/遗物/卡互引。

## 3. 静态生效（接入现有注入点）

| 来源 | 生成/改动 | 注入点 |
|---|---|---|
| 卡 43 守约 | `card/apply/43`（置 `ab_lv15_act=0`）、`run/keep_oath_check`、`run/keep_oath`（抗性 I 4/6 秒 + 动作栏），`run/tick_fighting` 调用；`run/act_intro` 每幕清零 `ab_lv15_act` | 现成 phoenix/低血判定范式 |
| 卡 44 积宝 | `finish/hoard`（`@s ab_gold /10`，封顶 3，加到 `#run ab_run_marks`）；`finish/bank` 在卡 10 惩罚之后、入账之前调用 | 现成 finish 流程 |
| 遗物 9/15 弦音盒/铜弦匣 | `run/wave_start` 发箭（3/2）+ 金币（1/2，同时入 `ab_gold_total`）；`cleared_main`/`route/cleared`/`rift/cleared` 跳过这两件的 `wave_gold`（旧聚金磁石仍在波清） | wave_start / cleared |
| 遗物 10/17 猎获袋/回风匣 | `run/on_kills` 调 `relic/kill_gold_{10,17}`（@s ab_gold + ab_gold_total）与 `relic/kill_arrows_{10,17}`（仅 `#run ab_class matches 2` 发箭） | on_kills（同 kill_heal） |
| 遗物 11 砺石 | `relics_with("skill_damage")` 加入 `build_skills` 的 `#dmg +=`（余震生效） | skill/use/1 |
| 遗物 12 风铃 | `skill_cooldown` 已由现成 `relics_with("skill_cooldown")` 生效（+8，与回响铃铛叠加） | skill/use/1 |
| 遗物 14 赤铜哨 | `_low_wave_heal_lines()`（fresh Health ≤ 50% maxhp → instant_health amp 1）插入 `run/cleared_main` 与 `route/cleared`/`rift/cleared`（在其它波清回复之前） | cleared |
| 遗物 18 守夜灯（boss_absorb） | `boss/spawn/{101,201,301}`：`effect absorption 300 1`（8 点） | boss/spawn |
| 遗物 19 悬赏令残页 | boss_start：`instant_health 1 0`（4 HP）进 `boss/spawn/*`；首领清场（`ab_stage matches 3`）`#marks += 2` 进 `run/cleared_main` | boss/spawn + cleared_main |
| 遗物 20 备份弦 | `run/act_intro` 发箭 6 + 金币 1（`ab_gold`） | act_intro（同 act_gold） |
| 游侠 kit | `kit/ranger` 生成 + `run/start` 分发 + `run/clear_kit` 清理 | run/start |
| 事件 13–20 效果 | `gold/hp/marks/relic/card` 全走现成 `_event_fx_lines`（与旧事件同款）；`arrows` 仅校验 + 生成 `# arrows: deferred to C3-3 (ab_ev_arrows / give @s minecraft:arrow)` 占位 | event/fx |
| 事件链 | `event/roll`：先取 `#run ab_evnext`（取后清零；目标 acts 不含当前幕则作废）→ 否则按幕从常规池（不含 chain_only）抽（谓词 `event/r/{act}/{idx}`：幕一 14 条 / 幕二 14 条 / 幕三 15 条）；带 `next` 的选项在 `event/opt/{eid}/{s}[/s|/f]` 写 `ab_evnext` | event/roll + event/opt |
| 遗物池 20 | `relic/grant_random`/`relic/obtain/{1..20}`/`hud/relics`（0..20）/`shop/show` 自动扩到 20；`ab_relic9..20` 进 `STATE_OBJECTIVES`（load 零初始化 + reset_scores 清零） | 数据驱动 |

新增 `STATE_OBJECTIVES` 名（PR-0 冻结清单内）：`ab_evnext`、`ab_lv15_act`、`ab_relic9..20`。`TRIGGERS` 保持 18（**未加 `ab_skill`**，C3-3 负责）；`PLAYER_CRITERIA` 未加 `ab_shot/ab_bolt`（C3-3）。

## 4. 文本与 lint

- `lint_corpus.py`（只追加自己块规则）：`classes[*].passive.name` → narrative；`classes[*].passive.desc`、`skills[*].desc`、`affixes.*.desc` → ui（`affixes.*.(name|prefix|desc)`）。`PROPER_NOUNS` 仍为冻结 §6.1 的 74 项（已全量校验通过，无需新增；新事件/卡/遗物/契约/游侠套件专名均在表内）。
- 新文本全中文、全过 lint：`texts=1250`（+188：narrative +112 / ui +76）、`violations=0`、`unclassified=0`。
- 帮助/欢迎文案同步计数：44 张秘卷 / 20 件遗物 / 20 场奇遇 / 8 词缀（裂风…分裂、荆棘）。

## 5. 延后清单（给 C3-2 / C3-3）

### 5.1 C3-2（契约钩子 / 行为 / 词缀 / Boss P3）
- 契约：`contracts[*].effects/hooks` 已就绪；需新增 `contract/apply`、`contract/show` 等，`run/start` 复制 `@s ab_contract`→`#run ab_contract`（建议同时入 `STATE_OBJECTIVES`；PR-0 冻结）、`script` 钩子读取 `#run ab_contract matches <id>`。`unlock_marks/requires_tag` 只做数据，不实装锁。
- 词缀：`affix/split`、`affix/thorns` 函数与精英随机词缀池（`split`/`thorns` 当前无函数、不挂 bestiary）。
- 行为 33 条 / `ab_beat` / Boss P3（`bosses[*].p3` 数据未加）归各自实现线；本线未碰 `bosses`。
- 击杀类接口：`relic/kill_gold_{10,17}`、`relic/kill_arrows_{10,17}`、`relic/kill_heal_8` 同挂 `run/on_kills`（分裂子体计入 `ab_kills` 时自动生效）。

### 5.2 C3-3（游侠技能 / 猎印 / 箭矢 / 冷却槽）
- `ab_skill` trigger（值域 1=回风，2..4 预留）注册到 `TRIGGERS`（18→23 中 C3 的 1 个）与 `player/triggers`；`ab_shot`/`ab_bolt` 进 `PLAYER_CRITERIA`（bow/crossbow `used`）。
- 冷却槽 `ab_cd2/ab_cd3/ab_cd4`（入 `STATE_OBJECTIVES`，`run/tick` 递减；`skill_cooldown` 需作用于全部 4 槽：回响铃铛 10 + 风铃 8 + 契约轻装 15 + 卡表 `card_cooldown`；下限 箭雨 70/追猎 60/穿云 120/回风 90）。
- 游侠 4 技能函数：`skill/use/{2..5}`（`skill/cast` 增加 `ab_class matches 2` 分支）；`build_skills` 当前对 `kind == "ranger"` 直接跳过（`if skill.get("kind") == "ranger": continue`），实装时移除此跳过并读 `skills[2..5]` 的 `base_*/cap_*/min_cooldown/card_*`。
- 猎印：实体 tag `ab_mark` + 分数 `ab_mark`（objective 待注册）；`mark_duration`（relic 13/16：40/60 秒→tick）与 `mark_damage`（1/2）读取 `relics_with(...)`；卡 29 挂印 4 秒、卡 41/42 带印 +2。
- 箭矢：`ab_arrows` objective；`arrows` 事件效果（`ab_ev_arrows`，C3-1 仅在 `event/fx/13/1`、`17/1` 留占位注释）与消耗/补给；`arrow_refill`（relic 17：<4 补到 8）；`wave_arrows`（relic 9/15 已在波始发箭）与 `act_arrows`（relic 20 已在幕始发箭）已静态生效，勿重复发；被动「远目」（`classes[2].passive.effects`：波清 +4 箭、波始 0 箭补到 8）待实现。
- 游侠 14 卡动态效果（29–42）：`card_damage/card_radius/card_cooldown/card_arrows` 已在 `skills[2..5]` 建表；猎杀本能协同的 `wave_arrows`（已有）等不变；`run/wave_start` 已发 `wave_arrows` 遗物箭。
- 守夜灯 `p3_buff`（`{speed:160, absorb:4}`，Boss P3 进入时）；`boss_absorb/boss_heal/boss_marks` 已静态生效。
- `classes[2].passive` / `unlock_tag` / `kit/ranger` 已落数据与 kit；选职入口、解锁检查（读 `tag=ab_unlock_3`）归 C3-3/C4。

### 5.3 其他延后
- **B2 碑文池**：池仍覆盖基线 12 事件 / 8 遗物（`stele_ingame.covered_events/covered_relics`、`stele_pool._enrich_raw` 过滤）；C3 新事件 13–20 / 遗物 9–20 尚未扩碑文池（静默刻碑回退白碑；`quiet_pick` 不含它们）。扩池需在 `stele.py`（`SIM_EVENTS/EVENT_AT/CATEGORIES/RELIC_WORLD/RELIC_KEYS`）+ `stele_pool.py`（`EVENT_ENTRY_PLAN` 等）新增 8 事件×3 条 + 12 遗物×3 条并重建 `stele_pool.json`（87→147 条），属独立内容工作。
- 遗物按职业过滤（C3 D2）：未做；剑士仍可能随机到 13/16（纯游侠件）。
- `make_slice.py`/`dist/**` 未重建（`test_slice.py` PASS，slice 文档数字未更新）。

## 6. 判据 → 实测

| 判据 | 实测 | 结论 |
|---|---|---|
| 数据：44 卡 / 20 遗物 / 20 事件 / 10 契约 / 8 词缀 / 2 职业 / 5 技能 | game.json 计数如上；test_build + test_c3_data 断言 | PASS |
| build：`build.py` | `functions=1096 predicates=159 files=1307`（rooms 10 / zones 31）；test_build：`BUILD: 1096 functions, 159 predicates, 1307 files` | PASS |
| gen_world --check | 3/3 word-altar + 10 rooms + 31 zones + 244/256 forceload `PASS` | PASS |
| lint_corpus（含 pack） | `[OK] texts=1250 (stele=87 narrative=867 ui=296) violations=0 unclassified=0 problems=0 pack_components=1598`（pack files=1096 occurrences=5949） | PASS |
| test_build | 428 PASS / `RESULT: PASS` | PASS |
| test_lint_corpus | 267 PASS, 0 FAIL | PASS |
| test_c3_data（新增） | 127 PASS, 0 FAIL（含 37 项负向变异 + 静态/延后断言） | PASS |
| test_gen_world | PASS | PASS |
| test_stele / test_stele_pool / test_stele_echo / test_stele_ingame | PASS（282 PASS / 9-of-9 / 645 PASS / 480 PASS） | PASS |
| test_flip_ingame / test_presence_ingame / test_verb_ingame / test_word_altar_ingame | 101 PASS / 239 PASS / 118 PASS / 453 PASS | PASS |
| test_echo_ingame / test_confirm_ingame / test_verb_texts / test_resources / test_slice | 149 PASS / 183 PASS / PASS 2104 / PASS / PASS | PASS |
| e2e 实机（e2e_v4、e2e_rcon、test_e2e_b*） | worktree 无 node_modules/探针服/证据 → 未跑 | 未验证 |

## 7. 风险 / 未验证 / 待决

- **未实机验证**：所有动态效果（C3-3/C3-2 项）、事件链实际奇遇房体验、`run/wave_start` 增发箭/金币与新遗物叠加、`skill/ranger` kit 实战平衡。
- **事件链边界**：`ab_evnext` 在 `run/start` 由 `reset_scores` 清零；跨幕残留会被 `acts` 校验作废；`act_intro` 不清 `ab_evnext`（若同幕内链尾未消费，下一次奇遇房会优先出链尾——设计预期）。未实机验证 `event/roll` 与 `route/arrive_event`/`rift/start_event` 双入口。
- **数值归一**：新事件/赤铜哨的正数回复按 4 HP 粒度归一（§1.3），如验收要求严格原文数值需实机验证 `instant_health` 能否非 4 倍数（当前 1.20.1 不能）；遗物 14 6→8、事件 2/3/5/6 见 §1.3。
- **旧测试期望迁移**：test_gen_world/presence/verb/word_altar/flip 的 956→1096、1083→1307、lint 1062→1250(867/296)、1405→1598、HUD 511→523 与 test_stele_pool/stele_ingame 的基线覆盖过滤属预期迁移（非行为回归）；`make_slice.py` 文档中旧数字未动。
- **游侠技能数据结构**：`card_damage/card_radius/...` 只是初始建表，C3-3 若发现需补 `marked_bonus`/条件加值（逆鳞/长弦/连珠/密雨）可在 `skills[2..5]` 追加字段并补 `validate_c3_data`。
- **契约 `effects` 为数据约定**（无运行时消费者）；C3-2 可按需调整字段但需同步 `validate_c3_data`（当前仅校验非空 + key snake_case + 值为标量）。
- **`ab_lv15_act` 命名**沿用 PR-0 冻结名（对应守约卡 43；非卡 id 15）。
