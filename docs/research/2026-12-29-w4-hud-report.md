# 第 9 轮 W4 · C4 侧栏 HUD 14 行 + C4 公共注册 报告

> 分支 `v4-w4-hud`（基线 main `ebee03e`）· worktree `D:\Workspace\Mcproj-w4` · 2026-12-29
> 依据：`docs/design/2026-12-29-c4-systems.md` §5/§6.1/§6.3/§7.1/§7.3；`docs/design/2026-12-29-c3-c4-pr0-freeze.md` §1/§2/§3/§4/§9
> 状态：**DONE**（离线全绿；实机行高/宽度/bot 未验证，见 §6）

## 1. 成功判据与实测

| 判据 | 实测 | 结论 |
| --- | --- | --- |
| build 通过且计数正确 | `functions=962 predicates=75 rooms=10 zones=31 files=1089`（956+6 / 1083+6） | PASS |
| HUD 15 函数（14 行 + sidebar_update）、调用序 15 个 | `hud/*` 15 个；`stage→hp→gold→marks→runmarks→deck→relics→stele→contract→daily→codex→kills→verb→confirm` | PASS |
| 行 score 15..2 + 标题 1 行 | 15..2 每值恰一行；标题仍 `ab_hud` displayname「悬赏深渊」 | PASS |
| 假名实测总数 | **752**（9+81+201+101+101+26+21+13+11+17+61+101+6+3），全部裸名无空格/引号/反斜杠 | PASS |
| 0/满值样例 | `§d本局§f+0/+100+`、`§e秘卷§f0/25+`、`§9遗物§f0/20..20/20`、`§5碑词§f0§7/12..12§7/12`、`§6契约§f无/贪利`、`§b每日§f未开启/轻盈·迟滞`、`§8图鉴§f0/60..60/60` | PASS |
| 数据源 | `#run ab_run_marks`、Σ`#run ab_lv*`（按 `for card in cards`，现 28 卡自动随 C3 44）、`#run ab_relic1..20`→`#hud ab_tmp`、`@s ab_stele_read`、`#run ab_contract`、`#run ab_daily_on/c/p/n`、`@s ab_codex_count` | PASS |
| C4 注册 20 状态 | 7 run 入 `STATE_OBJECTIVES`；13 持久入 `C4_PERSISTENT_OBJECTIVES`（`objective_specs` dummy add），不进 `STATE_OBJECTIVES` | PASS |
| `#daily` 全局 objective | `ab_day`、`ab_daily_pending` 注册；load 只 `scoreboard players add #daily ab_day 0`（另 pending add 0），不写默认日期 | PASS |
| TRIGGERS | 18→**22**（+`ab_codex/ab_unlock/ab_daily/ab_contract_pick`）；无 dispatch 分支（待 W1/W2/W3）；`ab_skill` 留给 C3-3→23 | PASS |
| player/tick 持久初始化 | **13 行**（§6.1 的 13 个玩家持久字段，含 `ab_codex_z`；§6.3 写「12 行」为补列前旧数） | PASS |
| `test_build` | PASS（含新行/调用序/752 假名/样例/新名与旧集合不相交/trigger=22/持久不清零） | PASS |
| `test_confirm_ingame` | 184 PASS / 0 FAIL（`upd[-3:]` + `codex→kills→verb→confirm` 冒烟） | PASS |
| `test_c4_systems`（新增） | PASS（仅 HUD/注册断言，含契约/每日名回退单测） | PASS |
| `test_e2e_v4` | HUD 段全 PASS（15 文件/`/20`/新行样例/假名 752）；整文件 166 PASS/19 FAIL，全为 worktree 无 `mineflayer`/探针服环境项（与 PR-0 基线一致） | PASS（离线 HUD）；环境项未验证 |
| 其他离线回归 | `test_lint_corpus` 237 PASS、`gen_world --check` PASS、`lint_corpus` 0 违规 0 未分类（1405 组件/5358 出现，未变）、`test_verb_ingame` 118、`test_flip_ingame` 101、`test_presence_ingame` 239、`test_word_altar_ingame` 453、`test_gen_world` PASS、`test_resources` PASS、`test_slice` PASS、`test_echo_ingame` 149、其余 stele/verb_texts/e2e_b8 PASS | PASS |
| 已知基线环境失败 | `test_e2e_b4`/`test_e2e_b5` 仅证据日志 0 字节（与 PR-0 同） | 环境项未验证 |

## 2. 改动清单

- `projects/bounty-abyss/tools/build.py`
  - 新常量：`C4_RUN_OBJECTIVES`(7)、`C4_PERSISTENT_OBJECTIVES`(13)、`C4_DAILY_GLOBAL_OBJECTIVES`(2)、`C3_INTERFACE_RUN_OBJECTIVES=["ab_contract"]`（临时独立注册）、`C4_TRIGGERS`(4)、`HUD_RELIC_SLOTS=20`、`CONTRACT_NAMES`、`DAILY_BOON_NAMES`/`DAILY_BURDEN_NAMES`。
  - `STATE_OBJECTIVES`：扩 `ab_relic1..20`（原 1..8）+ 7 C4 run + 临时 `ab_contract`；`TRIGGERS` 追加 4 项（保留原行尾，旧源码守卫断言不破）。
  - `objective_specs`：C4 13 持久 + 2 `#daily` 注册 dummy（原列表行不改）。
  - `build_load`：`#daily ab_day/ab_daily_pending` 各 `add 0`（不写默认日期）。
  - `build_tick`（`player/tick`）：13 行 `execute unless score @s <obj> matches 0.. run scoreboard players add @s <obj> 0`。
  - `build_presentation`：`sidebar_update`（20 遗物计数 + `#hud2 ab_tmp` 清零 + 按 `for card in cards` 累加 `ab_lv` + 14 行函数序）、既有行 score 上移（stage15/hp14/gold13/marks12/relics9/kills4 不变）、`relics` 分母 20、新增 `hud/runmarks|deck|stele|contract|daily|codex` 6 函数。
  - 新纯函数 `hud_contract_names(game)`（C3 `contracts[*].name` 优先 → 冻结 2 字表 → `契约{c}`）、`hud_daily_names(game)`（`daily.boons/burdens` 优先 → 冻结表 → `利{c}/弊{c}`）。
- `projects/bounty-abyss/pack/**`：重建生成物（6 新 `hud/*`；gold/hp/marks/relics/stage/sidebar_update/load/player/tick/player/triggers/run/reset_scores 更新）。
- `tests/test_build.py`：HUD 断言迁至 15 函数/14 行/score15..2/752 假名/0 与满值样例/契约 10 名/每日 16 组合/无「印记」；新增注册断言（名不相交、13 持久、22 trigger、reset/cleanup/tick/triggers）。
- `tests/test_confirm_ingame.py`：保留 `upd[-3:]`，加 `codex→kills→verb→confirm` 冒烟。
- `tests/test_e2e_v4.py`：hud 文件 9→15（精确集合）、hp/stage score 样例、relics `/20`、6 新行 0/满值样例、假名总数 752。
- `tests/test_c4_systems.py`：新增，仅 HUD/注册断言（含契约/每日回退单测、trigger 未写 dispatch）。
- 计数迁移（因 +6 函数/文件）：`test_gen_world.py`、`test_lint_corpus.py`、`test_presence_ingame.py`、`test_verb_ingame.py`、`test_word_altar_ingame.py`、`test_flip_ingame.py` 956→962 / 1083→1089（pack_files 956→962）。
- 未改：`game.json`、`lint_corpus.py`、数据/校验、bosses、codex/unlock/daily 逻辑、bot、e2e_v4.py 实机逻辑。

## 3. C4 公共注册细节（冻结名逐一核对）

- run 状态 7（入 `STATE_OBJECTIVES`，load `#run add 0`、`run/reset_scores` `set 0`）：`ab_daily_on, ab_daily_win, ab_daily_c, ab_daily_p, ab_daily_n, ab_free_reroll, ab_revive_used`。
- 持久 13（`C4_PERSISTENT_OBJECTIVES`，dummy；`player/tick` 缺省补 0；不进 `STATE`/不受 cleanup）：6 codex = `ab_codex_count, ab_codex_e, ab_codex_z, ab_codex_b, ab_codex_r, ab_codex_v`；`ab_stele_read`；`ab_unlock_mask`；5 daily = `ab_daily_best, ab_daily_bestd, ab_daily_today, ab_daily_day, ab_daily_clear`。
- `#daily` 全局 2：`ab_day`、`ab_daily_pending`（dummy）。
- trigger 4（`TRIGGERS` 22）：`ab_codex`、`ab_unlock`、`ab_daily`、`ab_contract_pick`。
- objective 名实测 133 → **172**（+ C4 26 + relic9..20 12 + 临时 `ab_contract` 1）。
- 临时 C3 接口：`ab_contract` 同时是 `@s` 持久（C3）与 `#run` 本局状态（C4 read 0..10）；本块为让 HUD 契约行独立可 build，先把 `ab_contract` 作为 run 状态注册进 `STATE_OBJECTIVES`（load add 0 / reset_scores 清零）。**C3-1 合入时请勿重复添加该 objective/行**，其 `@s ab_contract` 持久语义不受 reset_scores 影响。

## 4. 与 C3-1 / C3-3 / W1–W3 的接口

| 对象 | 本块现状 | 待写入/接线方 |
| --- | --- | --- |
| `#run ab_relic1..20` | 已注册 20 槽（load/reset/计数循环）；当前 8 遗物时 9..20 恒 0 | C3-1 数据加遗物 9..20 + `relic/obtain/{9..20}` 写 `ab_relic{id} 1`（对应 objective 已存在，无需再改 STATE） |
| `#run ab_lv*` | `sidebar_update` 按 `for card in cards` 自动累加；现 28 卡 | C3-1 加卡 29–44 后自动覆盖，无需改 build |
| `@s ab_codex_count` 等 6 项 | 已注册 + player/tick 补 0 | W1 的 `codex/entry/*` 写计数/分类；`ab_codex_z` 已含 |
| `@s ab_stele_read` | 已注册 + player/tick 补 0 | W1/W2 在 `stele/read/*` 旁挂 +1（不动碑基） |
| `@s ab_unlock_mask` | 已注册 + player/tick 补 0 | W2 `unlock/buy_do` 写掩码/tag |
| `#run ab_contract` | 已注册 + reset 清 0；HUD 读 0..10 | C3-1/W2 写值；HUD 名优先读 `game.json.contracts[*].name`（缺失回退冻结表→`契约{c}`） |
| `#run ab_daily_on/c/p/n` | 已注册 + reset 清 0；HUD 读 0/1 与 p/n 1..4 | W3 `daily/apply` 写；HUD 名优先读 `game.json.daily.boons/burdens`（now 冻结表） |
| 13 持久字段清零 | reset_scores/cleanup 均不触碰（测试已断言） | `run/cleanup` 清 `#daily ab_daily_pending 0` 由 W3 加 |
| `ab_day/ab_daily_pending` | load 注册 + add 0；不写默认日期 | W3 `daily/ensure` 回退 20261229 / `daily/start` 置 pending |

### 待接线 trigger 清单（`player/triggers` 只清零/enable，无 dispatch）

| trigger | 值域（冻结 §2.1/§4.4） | 目标函数（接线方） |
| --- | --- | --- |
| `ab_codex` | 1..9 = 页码；0/其余忽略 | `codex/page/{1..9}`（W1） |
| `ab_unlock` | 1..8 = 买 N1..N8；9 = 打开/刷新；其余忽略 | `unlock/buy`（1..8）/ `unlock/show`（9）（W2） |
| `ab_daily` | 1 = 看签；2 = 开始每日；其余忽略 | `daily/show`（1）/ `daily/start`（2）（W3） |
| `ab_contract_pick` | 0 = 清除 `@s ab_contract` 并刷新；1..3 = 选第 t 候选；4..13 = 直选契约 t-3（1..10）；其余忽略 | 0 → `contract/pick` + `contract/show`；1..3/4..13 → `contract/pick`（W2；C3-3 只定义/调用，勿再注册） |

> `ab_skill`（1=回风）由 C3-3 追加到 `TRIGGERS`（22→23），本块未注册。
> dispatch 行示例（接线时）：`execute if score @s ab_codex matches 1.. run function abyss:codex/page_request` 等；注意本块保持 `player/triggers` 无这些函数调用，W1–W3 接入后 `test_verb_ingame` 的 `upd[-3:]` 仍成立（新行均在 kills 前）。

## 5. 测试迁移口径

- 旧 8 行 511 假名 → 新 14 行 **752**（§5.2 逐行合计：9/81/201/101/101/26/21/13/11/17/61/101/6/3）。
- `test_confirm_ingame.py`：原 `upd[-3:]` 未变（新行全插 `hud/kills` 前），新增 `upd[-4:]` 冒烟 `hud/codex → hud/kills → hud/verb → hud/confirm`。
- `test_e2e_v4.py`：hud 文件清单 15 个精确集合；relics `/8`→`/20`；新增 6 行 0/满值样例；假名总数 752。整文件失败项均为 worktree 环境缺失（mineflayer / probe-server），HUD 段全 PASS。
- `test_verb_ingame.py` 的 `upd[-3:]`、TRIGGERS 源码守卫（`"ab_word", "ab_soothe", "ab_altar"]`）等通过保留原 TRIGGERS 行 + 追加 `TRIGGERS = TRIGGERS + C4_TRIGGERS` 维持不破。

## 6. 风险 / 未验证

1. **实机 15 行上限与宽度未验证**：1.20.1 侧栏（标题 + 14 行）是否超限、最宽行 `第1幕·1阶段` / `每日 轻盈·迟滞` / `契约 贪利` 不溢出，需实机截图；超限按 §5.4 降级①/②/③（只改生成配置）。
2. **bot 未跑**：本 worktree 无 `node_modules` / 探针服；`本局 +N` 无「印记」、旧关键词未进入新行、旧 4 行相对顺序不变，但 bot 正则实际匹配未验证。
3. **契约名回退**：C3-1 未合入前 HUD 契约名走 `build.CONTRACT_NAMES` 冻结表（与 PR-0 §4.1 一致）；C3-1 合入 `contracts` 后自动优先读数据；若数据名缺失/空回退 `契约{c}`。
4. **`ab_contract` 临时注册**：C3-1 合入时需避免重复定义/重复 reset 行（本块已入 `STATE_OBJECTIVES` 一旦重复会在 reset_scores 产生重复 set 行，无害但请去重）。
5. **每日行数据**：W3 的 `daily` 块未合入，HUD 每日 4×4 名走冻结表；`#run ab_daily_on` 在本块恒 0 → 固定显示 `未开启`（符合静态行要求）。
6. **e2e 实机略过**：`test_e2e_b4`/`test_e2e_b5` 仍因证据日志 0 字节失败（与 PR-0 基线相同）；`test_e2e_v4` 环境依赖项失败同 PR-0，未新增代码相关失败。
7. 本块未改 `run/start` 调用 `daily/apply`/`contract/apply`、`world/setup` 四件套、`finish/*` 每日记录（均属 W1–W3 范围）；注册/静态行已就绪。
