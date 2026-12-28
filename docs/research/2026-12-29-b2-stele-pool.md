# B2 营地碑林 · 离线碑文池（2026-12-29）

> 工作树 `D:\Workspace\Mcproj-b2\projects\bounty-abyss`（分支 v4-b2-camp-stele，未 commit）；只新增 `tools/stele_pool.py`、`tools/stele_pool.json`、`tests/test_stele_pool.py`、本文件；`tools/stele.py`、`game.json`、`build.py` 未动。默认 seed=20261229。
> 结论：60 桶 / 87 条全部生成并通过校验；`--build` 共尝试 258 次；87 条 lint 全过；`--check` 6 项 `[ok]`；`tests/test_stele_pool.py` 9/9 节 PASS；B1 `tests/test_stele.py` 仍为 PASS 282 / FAIL 0。

## 1. 为什么是池
`stele.generate(run_log, seed)` 在运行时按 run_log 逐字生成，Minecraft 函数里跑不了 Python。B2 改为离线预生成：把玩家可能打出的结局归成 60 桶 / 87 条；游戏按事实算桶/条目 id，碑文直接取池。除 27 条模板直出外，全部条目由 `stele.generate` 对合成 run_log 实际生成；`--build` 按 seed 公式 `20261229 + id*1000 + attempt` 逐条首胜搜索，`--check` 重跑同一套约束。

## 2. 桶设计（BUCKET_ORDER = id 顺序，id 1..87 连续）
| 组 | 桶 | 条数 | 主材 / 判定 |
|---|---|---|---|
| 白碑 | `white` | 4 | 无任何材料、`white=True` |
| 死亡 | `death_1..3` | 2×3 | primary abort=death，act=1/2/3 |
| 放弃 | `abandon_1..3` | 2×3 | primary abort=abandon，act=1/2/3 |
| 首领 | `boss` | 3 | primary consequence=boss，act=3（第三个尽头） |
| 规避 | `avoid_<event>` | 12×1 | primary abort=avoid，at=`EVENT_AT[key]`（自动派生） |
| 事件 | `event_<event>` | 12×2 | primary consequence=event、key 对齐；entry1=选项1、entry2=选项2 |
| 遗物 | `relic_<key>_1/_2/_many` | 8×3 | primary consequence=relic，`r=RELIC_WORLD[key]`，`k=1/2/3` |
| 商店 | `shop` | 2 | primary consequence=shop（item=relic / card 各一） |
| 精英/休息/战斗 | `elite`/`rest`/`fight` | 2×3 | primary consequence=node，node=桶名 |

桶顺序：white → death_1..3 → abandon_1..3 → boss → avoid（按 game.json 事件序）→ event（同序）→ relic（按 game.json 遗物序，每 key `_1`/`_2`/`_many`）→ shop → elite → rest → fight。

## 3. 合成 run_log 与搜索
- 通用：`run_id=pool-<bucket>-<i>`、`prior_steles=[]`、`finished_act/stage` 合法、无未知材料；`seed=20261229+id*1000+attempt`；第一个满足全部约束的 seed 即采用。
- `white`：仅 `outcome=abandon, finished_act=1, finished_stage=1`，kills 0、无 events/routes/shop/relics/bosses；`generate` 返回 `white=True`。
- `death_n`：`outcome=defeat, finished_act=n, finished_stage=2`，不写 `aborted`（由 outcome+finished_* 派生 death/act+stage）；primary abort=death。
- `abandon_n`：`outcome=abandon, finished_act=n, finished_stage=2, aborted=[{kind:"abandon",act:n,stage:2}]`；不写 death。
- `avoid_<key>`：`events=[{key, option:3, option_label:<game 回避项 label>, effects:{}}]`；`stele._is_avoidance`/`AVOID_LABELS` 自动派生 avoid，`at=EVENT_AT[key]`（测试逐条断言）。
- `event_<key>`：`events=[{key, option:1|2, option_label:<label>, effects:<该分支真实 effects>}]`；概率选项取 `success` 分支（`dice_gamble` 第 2 条取 `fail` 以覆盖输钱）；primary=event。
- `boss`：`outcome=victory, finished_act=3, finished_stage=3, bosses=["a1","a2","a3"]`；primary=boss。
- `relic_*`：`outcome=abandon`；`relics` 末位为 key、前面补 1/2 个他 key（k=1/2/3）；primary=relic。
- `shop`：`shop=[{item:"relic",gold:18}]` / `[{item:"card",gold:12}]`；`elite`/`rest`/`fight`：`routes=[{act:1,node:"elite"|"rest"|"fight"}]`；kills=0；primary=node。

## 4. 搜索与 87 条统计
- 尝试：`--build` 共 258 次（87 采纳 + 171 拒绝：duplicate 6、event_image 136、event_text 17、paradox 3、target 9）；fallback 尝试 0；27 条模板直出在 attempt=0 即接受；单条最多 67 次（id=41 `event_wounded`，attempt=66）。`--build` 的「重试桶」列的是桶总尝试（采纳+拒绝），不是额外失败数。
- 桶总尝试 > 条数：white 13、death_1/2 3、abandon_2 3、boss 5、event_lost_chest 18、event_dice_gamble 3、event_altar 27、event_wounded 72、event_mist_chest 3、event_stone_tablet 13、event_bounty_note 5、event_veteran_relic 6、event_abyss_echo 13、event_thorn_gate 11、event_campfire 4、elite 3、rest 3、fight 4；其余桶均 1 次/条。
- 来源：generate 60 条、模板直出 27 条（`white-4` 1、`mc-burn` 1、`cf-warm` 1、`rl-take` 24）；`reachable` 65 条 / 不可达 22 条 = white 1 + event 2 + relic 19。
- 文本：87 条 lint 全过（0 violation / 0 warning）；CJK 字数 8..15；`len(text)` 9..17；`chars=len(text)`；单行 83 条、双行 4 条（id 59/61/71/73，在逗号后切分）；87 条 text 全局唯一；`fallback` 全 false。

## 5. 抽样（全文；每类 1–2 条）
- white：`1` 此处长眠者，只是路过。／`4` 此处长眠者，路过此地，未留一字。（模板直出）
- death：`5` 它把名字留在了第一幕。／`9` 它把名字留在了第三幕。
- abandon：`11` 第一幕还没走完，它先停了。／`16` 它没走完第三幕，停在半路。
- avoid：`20` 它走到泉边，又绕开了。／`30` 风记得它来过门前，又走了。
- event：`34` 旧箱子空了，锁掉在地上。／`54` 它多坐了一会儿，火没熄。（`cf-warm` 模板直出）
- event：`43` 雾散了，灰烬里多了一枚印记。（`mc-burn` 模板直出）／`36` 它押中了六点，钱堆高了一截。
- boss：`17` 第三个尽头的灰，落了一半。／`19` 第三个尽头，灯没有灭。
- relic：`56` 它带走一块暗石，没有惊动谁。／`59` 它带走一块吸钱的石头，／没有惊动谁。（`／` 处换行）
- shop：`80` 商人的秤低了一格。／`81` 柜台空了一角，它没有还价。
- elite：`82` 它走过之后，伏击的旗倒了。／`83` 它走过之后，草重新直起来。
- rest：`84` 它添了一根柴，火没熄。／`85` 石头记得有人坐过。
- fight：`86` 它清空了那条岔路。／`87` 风记得那股铁锈味。

## 6. 发现的问题与限制（均实测）
1. **white 第 4 条不可达**：4 个白碑模板 CJK 为 9/10/13/10（W1/W2/W3/W4）；`pick_chosen` 对抽出的 3 个取最短（同长用 tiebreak），W3（13）永不可能最短。60 种子抽样只出现 W1/W2/W4；W2 与 W4 同为 10 字，抽到 `{W2,W3,W4}` 时由 tiebreak 选 W2（1/8 概率）。故 W1/W2/W4 用 generate，W3 模板直出（`template_id=white-4`、`reachable:false`、无 witness）；4 条文本互不相同。
2. **relic 5/24 生成器可达、19/24 模板直出（供碑林层直选）**：rl-take 三态（`_1` 有主语「它带走…」/ `_2` 无主语「带走…」/ `_many` 他者「拿走…的地方，记得它。」）各只对应一个目标态。generate 走态长比较：短名键的 `_2`/`_many` 仅「有主语」态选 rl-take，但产出与 `_1` 同文（不是目标句）；长名 3 键（gold_magnet/merchant_seal/hunter_totem）rl-take 在任何态都不占优（如 `_1` 有主语 15>13），故除 5 条短名 `_1` 外 19 条 generate 不可达。**两层口径**：游戏内遗物桶是直接按 key 选这 24 条文本、不走 generate 的态长比较，24 条都会在游戏里出现；`reachable:false` 只表示 generate() 路径到不了，不是游戏不可用/死内容。可达 5 条靠 witness 重放复现：blood_stone_1=1、echo_bell_1=1、war_banner_1=0、giant_heart_1=0、lucky_coin_1=0。
3. **`cf-warm`（event_campfire 第 1 条）**：四态长度 有主语 10>8、无主语 9>8、他者 11>8、矛盾 11<12；generate 唯一会选 cf-warm 的是矛盾主语态，产出「火没熄。它来过。它没有来过。」（自相矛盾，lint 通过、无自动过滤）。本池不采用该句，改模板直出有主语「它多坐了一会儿，火没熄。」（`reachable:false`）。这是继已批准的 `mc-burn` 之后**第 2 个 event 模板直出例外**，特此说明。
4. **`mc-burn`（event_mist_chest 第 2 条）**：四态均长于同事件 generic `mc-fog`（有主语 15>9、无主语 12>8、矛盾 17>10、他者 10>8）；40 种子 0 次选中 mc-burn；模板直出「雾散了，灰烬里多了一枚印记。」。
5. **event 专属图可达性**：22 条中 20 条 generate 均命中该事件专属图；部分专属图仅在特定主语态能压过同事件 generic（已知可胜态）：wounded#2 `wo-rob` 他者（「岩壁记得那只钱袋。」）、abyss#2 `ae-coin` 矛盾（「地上多了四枚钱。钱没有掉过。」）、thorn#1 `tg-force` 他者/矛盾（「门后的钱袋，记得它。」）、dice `dg-six`/`dg-one` 有主语/矛盾、lost#1 `lc-open` 无主语、stone#1 `st-read` 无主语、bounty#2 `bn-find` 无主语/矛盾、campfire#2 `cf-pack` 无主语/他者/有主语。种子搜索按「先专属图、再质量规则（paradox 禁句/dice 含钱换了主人/lost#1 含旧箱子空了且不含锁还锁着）、再去重」筛选，本轮全部在 500 次上限内成功（最大 67 次）。
6. **概率选项只按 option 收 2 条**：entry1=option1、entry2=option2；chance 选项默认取 success 分支（`dice_gamble` 第 2 条取 fail），故同一 option 的 success/fail 另一分支没有独立文本；`option`/`branch` 字段已写入 event 条目供 build.py 对齐，若需按结果分文需扩桶（超出 87 契约，未做）。
7. **其他**：id61/id73 的 many 句「拿走一块吸钱的石头的地方，记得它。」/「拿走一枚商人的印章的地方，记得它。」因模板固定 `拿走{r}的地方` 出现两个「的」，略拗口；`event_abyss_echo` 第 2 条「钱没有掉过。」语义偏玄；`event_wounded` 第 2 条「岩壁记得那只钱袋。」较隐晦；白碑 W2 与 W4 同长靠 tiebreak 区分。

## 7. 最不合适的三条（主观，供复审）
- id51 `event_abyss_echo`：「地上多了四枚钱。钱没有掉过。」——option2「屏蔽」只 +4 金，专属 `ae-coin` 仅矛盾主语态可得；「钱没有掉过」偏玄，与“捡到钱”动作黏合弱。
- id61 / id73 `relic_*_many`：「拿走一块吸钱的石头的地方，记得它。」「拿走一枚商人的印章的地方，记得它。」——两个「的」拗口（模板限制）；语义正确、满足 many 无「件」无数字。
- id41 `event_wounded`：「岩壁记得那只钱袋。」——「搜刮」专属 wo-rob 仅他者态可得，句子隐晦；同事件第 1 条「岩壁边多了一句谢。」更直白。

## 8. 交付物与实测命令
- `tools/stele_pool.py`：`--build`、`--check`、`--table`、`--seed N`、`--output PATH`、`--input PATH`；纯标准库，复用 `tools/stele.py`（未改）。
- `python tools/stele_pool.py --build` → `BUILD: OK`（258 次尝试，4 项计数字段与 `--table` 见 §4）；`python tools/stele_pool.py --check` → 6 项 `[ok]`、`CHECK: PASS`、退出码 0；`python tools/stele_pool.py --table` 打印 id/桶/src/可达/字数/首行；`--seed 7` 可重建 87 条/60 桶并 `--check --seed 7` PASS。
- `python tests/test_stele_pool.py` → 9/9 节 `[PASS]`、`RESULT: PASS`、退出码 0（契约/行规则/lint/日志与 primary/生成与审计/可达性双证/many/CLI 幂等与负向变异/docs）。
- `python tests/test_stele.py` → PASS 282 / FAIL 0（未改 stele.py / game.json / 原测试）；两次 `--build` 输出字节一致（幂等），入库 JSON 可由默认 seed 复现。
- 遗留：`build.py` 尚未接池（由 lead 改）；event 的 success/fail 双分支未分别成文；campfire#1 为新增模板直出例外；可达模板的 witness 重放需按 `witness` seed（非条目 seed）调用 `generate`。
