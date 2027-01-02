# 悬赏深渊 · Bounty Abyss

> **已归档（2026-12-30 用户叫停；2027-01-02 周合并标注）**：本项目不再作为主线，不继续 V4 未验证功能的实机补测，也不实施 V5/V6。现有发布包、离线测试与 E2E 证据保留为历史记录与可复用脚本。当前主线见根 README 的《鲸落》。

**Minecraft Java 1.20.1 数据包 roguelike。** 不再满世界找怪：进入悬赏竞技场，一局 15–20 分钟，逐幕闯过 3 个主题、9 场战斗与 3 个首领，在 **44 张秘卷**（剑士池 30 张 / 游侠池 44 张，双职业可选）里做构筑，把每局赚到的「深渊印记」永久存下来，在营地觉醒祭坛点亮 8 节点解锁树，再挑战每日深渊。

- 归档前最后稳定版本：**V3 奇遇与遗物**（`3.0.0`）
- 发布包：`dist/bounty-abyss-v3.0.0.zip`（放进 `<存档>/datapacks/` 即可）
- **V4 世界化切片 12（冻结预览，`4.0.0-slice.12`）**：`dist/bounty-abyss-v4.0.0-slice.12.zip` — 切片 11 全部内容（十间真 3D 房间、侧边栏 HUD、资源包、营地碑林、世界三回响、B4 五动词、B5 确认协议、B6 里侧翻面、B7 文本整肃、B8 裂缝回廊、B9 存在型精英、B10 投词祭坛、C2 九区 31 模板 / 三主题 / 三幕 forceload 布局、C3-1 内容层、C4 侧栏 HUD 14 行、Boss 二/三阶段、PR-0 冻结）+ **第 10 轮五线**：**C3-2 行为层**（33 种行为 / `beh/*` 64 函数挂 21 种敌人、`ab_beat` 节拍；8 种词缀含分裂/荆棘入精英池；**10 条契约全部生效**，6–10 挂 `ab_unlock_7`）+ **C3-3 游侠可玩闭环**（4 主动技能「箭雨 / 追猎箭 / 穿云箭 / 回风」+ 4 冷却槽、`ab_shot`/`ab_bolt`、猎印、箭矢经济与远目、14 张游侠卡与 6 件遗物动态、营地两座选职石台）+ **C4-W1 图鉴**（60 条 9 页：敌 21 / 区 9 / 遗物 20 / 事件 7 / 首领 3；首见即记 92 印记、N5 后 152；12 处书架入口）+ **W2 解锁树**（8 节点 500 印记；觉醒祭坛 `(1869,252,2103)`、契约祭坛 `(1869,252,2097)`、选职入口；N6 复燃之羽 / N7 日晷 / N8 回声室占位）+ **W3 每日深渊**（4 利 4 弊按日期哈希、首胜 +5/+8、评分公式、日晷 `(1876.5,252,2103.5)`）+ **P0-1 多目标 `damage`/`tp` 修复 + failed-load 门禁 + `test_pack_static`** + 探针服重建脚本（`e2e_probe_server.py` / `rcon.py`）；C5 美术与声场、C6 测试计划仅设计稿；**P3 全流程通关 / 三幕实机 / C2 九区 / 游侠·图鉴·祭坛·每日实机未验证**；试玩与限制见 [docs/versions/v4-slice.12.md](../../docs/versions/v4-slice.12.md)
- 版本详情与实测：[docs/versions/v3.md](../../docs/versions/v3.md) · [V2](../../docs/versions/v2.md) · [V1](../../docs/versions/v1.md) · [V4 切片 12](../../docs/versions/v4-slice.12.md) · [V4 切片 11](../../docs/versions/v4-slice.11.md) · [V4 切片 10](../../docs/versions/v4-slice.10.md) · [V4 切片 9](../../docs/versions/v4-slice.9.md) · [V4 切片 8](../../docs/versions/v4-slice.8.md) · [V4 切片 7](../../docs/versions/v4-slice.7.md) · [V4 切片 6](../../docs/versions/v4-slice.6.md) · [V4 切片 5](../../docs/versions/v4-slice.5.md) · [V4 切片 4](../../docs/versions/v4-slice.4.md) · [V4 切片 3](../../docs/versions/v4-slice.3.md) · [V4 切片 2](../../docs/versions/v4-slice.2.md) · [V4 切片 1（已被取代）](../../docs/versions/v4-slice.1.md)
- V1–V6 路线与进度（已归档）：[docs/versions/README.md](../../docs/versions/README.md)

## V4 世界化切片 12 试玩（冻结预览；不再更新）

切片 12 在切片 11 之上合入第 10 轮 A–E 五线与 P0-1 实机修复。**C3-2 行为层**：33 种敌人行为（`beh/*` 64 函数）挂 21 种敌人，8 种词缀（+分裂/荆棘）入精英池，10 条契约全部生效（6–10 挂 `ab_unlock_7`）。**C3-3 游侠**：营地两座选职石台（剑士 `(1860.5,252,2097.5)` 永远可；游侠 `(1863.5,252,2094.5)` 需 N3「第二枚箭袋」30 印记）；4 主动技能（9 号位鱼竿射「箭雨」、拉弓触发「追猎箭」、弩箭触发「穿云箭」、`/trigger ab_skill set 1` 或聊天按钮放「回风」）、猎印（命中挂印，每 20 tick 衰减）、箭矢按背包箭头计数（箭雨耗 4；远目波清 +4、波始 0→8；回风 +4 起）、14 张游侠卡 29–42 与 6 件遗物动态。**C4-W1 图鉴**：60 条 9 页（敌 21 / 区 9 / 遗物 20 / 事件 7 / 首领 3），首见即记 92 印记（N5 后 152），旧 camp 12 处书架翻页（`/trigger ab_codex set 1..9`）。**W2 解锁树**：8 节点共 500 印记（0/15/30/50/70/90/110/135），觉醒祭坛 `(1869,252,2103)`（`/trigger ab_unlock set 1..8` 购买、`set 9` 查看）、契约祭坛 `(1869,252,2097)`（`/trigger ab_contract_pick set 0..13`：1–3 候选、4–13 直选、0 清），N5 需碑词 ≥8、N7/N8 需图鉴 ≥20/30；N8 回声室暂只占位（BGM 待 C5）。**W3 每日深渊**：4 利（金穗 / 丰碑 / 轻盈 / 先手）+ 4 弊（枯水 / 荒芜 / 孤勇 / 迟滞）按日期哈希；日晷 `(1876.5,252,2103.5)` 或 `/trigger ab_daily set 1` 看面板、`set 2` 开始；首胜 +5（N7 后 +8），评分 `act*300+stage*100+kill*10+gold/2+runmarks*20+win*500` 写本局最优。**P0-1**：13 处多目标 `damage` + 2 处 `tp` 等改为单实体（`as @a[...] run damage @s`），`e2e_v4` 增加 failed-load 硬失败门禁，新增 `tests/test_pack_static.py` 静态扫描；探针服重建脚本 `tools/e2e_probe_server.py` + `tools/bot-e2e/rcon.py`。**以上全部离线验证；实机 `e2e_v4` 2/2 覆盖 PASS（attempt2 首领战败北）、b4 89/0、b5 105/0；游侠 / 图鉴 / 祭坛 / 每日 / 选职 / P3 通关未做实机验收**。

切片 11 在切片 10 之上合入第 9 轮 A/B/C 三线与第 8 轮 PR-0 冻结。**C3-1 内容层**：秘卷 28→44（游侠 14 张 + 守约/积宝 2 张中立）、遗物 8→20（补 `rarity`）、奇遇 12→20（13–20，含三条事件链与 `arrows` 效果键）、契约 10 条、词缀 8 种（+分裂/荆棘）、游侠职业（class 2，30 印记，被动「远目」）与 5 个技能（震荡波/余震 + 箭雨/追猎箭/穿云箭/回风）；守约/积宝、遗物 9–20、游侠 kit、事件 13–20 与事件链静态生效，1.20.1 治疗归一化为 4 HP 粒度（事件 13/15/17/18/20 与遗物 14）。**游侠 4 个主动技能、猎印与箭矢消耗、契约效果/选择、分裂/荆棘、游侠被动、遗物按职业过滤、B2 碑文池扩池均未实装**（`ab_skill` 未注册、无 `ab_class set 2` → 选职入口缺失、`ab_shot`/`ab_bolt` 无判定），14 张游侠卡在实机流程不可达；剑士牌组改从 30 张剑士池抽，遗物池含 20 件。**C4 侧栏 HUD 14 行**：阶段、生命、金币、印记、本局、秘卷、遗物 x/20、碑词 x/12、契约、每日、图鉴 x/60、连杀、已触、里侧（标题为 `ab_hud` 显示名「悬赏深渊」；`hud/*` 15 个文件、`sidebar_update` 固定调用 14 行函数、假名占位 752）；C4 公共注册 7 本局状态 + 13 持久字段 + 2 个 `#daily` + 4 个待接线 trigger（`ab_codex`/`ab_unlock`/`ab_daily`/`ab_contract_pick`）。**C3 Boss 二/三阶段**：三首领狂暴线 50%→65%，35% 进 P3（101 塌墙落石 / 201 圣咏火柱 / 301 碑影落碑；`#run ab_beat` 共享节拍 + `#run ab_p3add` 增援预算）。**PR-0 冻结**：卡池按 `class` 过滤（剑士 30 / 游侠 44 数据就绪）、lint 专名白名单 74 项 + `contracts`/`classes`/`skills` 分类；U1–U6 待决。**以上 C3-1 动态项、C4 HUD 与 Boss P2/P3 全部未实机验证**；C2 九区仍只离线就绪；旧十房仍是唯一运行时；仍无选职入口（游侠不可选）。

切片 10 在切片 9 之上做了两件事。**一是 B10 投词祭坛的实机验收与顺序修复**：`tools/e2e_b10.py` 在探针服 + mineflayer 真实右键下跑出 **89 项 PASS / 0 FAIL**（证据 `tests/evidence/b10-e2e-*`，含 v4 复跑），并修掉成功投词后仍追加「祭坛上没有字可收…」空手提示的顺序问题——现在成功投词只回执长出的那一寸，空手投才回空手提示（离线 `test_word_altar_ingame` **453 项 PASS**，含顺序回归断言）。**二是卷三 C2 的九区 31 模板与三主题随包带入**：营地 1 个 + 三幕各 10 类房间（入口 / 三间战斗房 / 精英 / 休整 / 奇遇 / 商店 / 岔路 / 王座），第一幕「叠墙聚落」、第二幕「肋穹厅堂」、第三幕「白地碑林」；三幕各占独立翼区（x=2432..2671，z=2432..2831），31 条 forceload 区块盒占 200 区块（旧十房 44，合计 244/256），新增 `world/zones_forceload` / `zones_setup` / `zones_cleanup` / `zones_act/1..3` / `zones_sync_act` 7 个入口函数。**九区模板只做离线生成/校验，`runtime_wired=false`，不会随开局自动摆放，旧十房 `rooms/` 的运行时、坐标、`world/setup` 与旧 E2E 均未改动；C2 实机未验证**（真实 `/place template`、开顶昼夜/天气、静水不流、TPS ≥19.5、三幕实机走通、真人试玩）。**不改战斗数值与原有路线奖励。**

切片 9 的 **B10 投词祭坛** 仍在：读碑时会磨掉碑名的末字并把这一个字收进随身（每块碑只磨一次，一次只带一字；随身有字时读新碑不会掉字也不磨损新碑）；到**奇遇房**祭坛前**右键**，或 `/trigger ab_altar set 1` 把字投下——**字 / 遇 / 遗 → 桥**（橡木木板桥面 + 栅栏）、**去 / 竟 / 歇 → 水**（錾制深板岩池沿 + 3 格水源）、**章 / 取 / 物 / 伏 / 刃 → 路**（土径 + 石缘）。首次投下在祭坛东侧长出一寸 5×3×3 的结构并播报，成功投词后只回执长出的那一寸（不再追加空手提示），重复投同类只消耗字并回执、不叠加；已长出的寸在每局开局由 `word_altar/apply` 复原。

切片 8 的 **B9 存在型精英** 仍在：每幕第一次走进精英房时，房间中央会出现一位「存在」——第一幕「借光者」、第二幕「未完成的婚礼」、第三幕「折叠者」。它每 80 tick（4 秒）换一次姿态，聊天栏会播报当前姿态；当它停在**可安抚**的姿态时，聊天栏会出现 `[ 安抚 ]` 与 `[ 摆脱 ]` 按钮，或直接 `/trigger ab_soothe set 1`（安抚）/ `set 2`（摆脱）。在正确拍子安抚 → 得一件随机遗物（遗物集齐则 +10 金币），该幕不再出现；错拍 → 惊动，姿态归零重来；摆脱 → 该幕不再出现，但无奖励。每个存在每幕只能处理一次；清场会请走它，新局会彻底清理。**不改战斗数值、不新增 `ab_phase` 阶段**；**实机 E2E 48 项 PASS**（真实探针服 + mineflayer 发 `/trigger`；真人点击与第三幕分支未验）。

切片 7 的 **B8 裂缝回廊** 仍在：每幕在岔路三选一后，没选的那两条路会被记成「裂缝」；第二、三幕第一次走进战斗房 A 时弹出「裂缝回廊」菜单——`ab_pick1` / `ab_pick2` 选一条裂缝，`ab_pick3` 绕开。战斗/精英裂缝会在本场正常敌潮之外再刷出该节点本幕的一波敌人，清完后额外给金币、印记（精英另有遗物），再继续本场战斗；休整裂缝先治疗；奇遇/商店裂缝处理完自动回到战斗。`ab_phase` 多了第 7 阶段（裂缝菜单）。**B8 已在切片 9 前补做实机 E2E（`e2e_b8.py` 647 项 PASS）。**

1. 解压 `dist/bounty-abyss-v4.0.0-slice.12.zip` 到新文件夹，得到 `datapack/`、`resourcepack/` 与 `README.md`。
2. 把 `datapack/` 里的内容放进存档的 `<世界>/datapacks/bounty_abyss/`；把 `resourcepack/BountyAbyssResources.zip` 复制成 `<世界>/resources.zip`。
3. 用 1.20.1 进世界，聊天栏点「开始挑战」或 `/trigger ab_start set 1`；首次开始会在远处自动放置十间房并传送，**等 2–3 秒**。本切片仍由这 10 间旧房承担实际流程；卷三 C2 的 31 个九区模板与 `world/zones_*` 入口不会随开局自动摆放；可选职（营地两座石台：剑士直接选、游侠需 N3「第二枚箭袋」30 印记），剑士牌组从 30 张剑士池抽、游侠池 44 张；侧栏为 14 行 + 标题（见「已知限制」）。
4. 清光房间里的敌人，等聊天栏提示「前路已开」，再走进**铁栅门 / 裂隙**进入下一间；岔路、事件、商店与抽秘卷照旧用聊天栏按钮或 `/trigger`。第二、三幕第一次进战斗房 A 时会先弹裂缝回廊（点击或 `ab_pick1/2/3`）。每幕第一次进精英房时房间中央出现「存在」，看准可安抚的姿态再用 `ab_soothe set 1` 安抚或 `set 2` 摆脱。
5. 每间房先做旧的五件事（摸 / 听 / 等 / 说 / 读，`/trigger ab_verb set 1..5` 兜底）；然后**说词**：`/trigger ab_word set 1..9`（1 灯 2 门 3 影 4 火 5 石 6 水 7 字 8 风 9 归）——说错了没关系，同一房再说不覆盖别的房，后说的词覆盖本房旧词。再去房中央的 2×2 滑石上站 2.5 秒 → 翻到里侧；侧栏第 14 行「里侧 x/2」（标题为「悬赏深渊」，共 14 行）。
6. 一局结束（或中途退出再进）后，聊天栏会提示「碑林记下了这一局」——点「[ 读最近的碑 ]」，或走到营地三面的碑前**右键**，或 `/trigger ab_read set 1`..`12`（13 = 最近的碑）；下一局入口大厅会浮着上一碑的实词，游荡的灯按碑的类别换节律，到过岔路会让岔路地板多一道裂纹。翻过的房在下局开局前仍是里侧，开局 `world/setup` 复位。读碑时会磨掉碑名末字并拾得一字（每碑一次、一次一字）；到奇遇房祭坛前右键或 `/trigger ab_altar set 1` 投下，祭坛东侧长出一寸桥 / 水 / 路。 到营地南墙日晷（或 `/trigger ab_daily set 1`）看今日契约/增益/减益，`set 2` 或点按钮开始每日局；觉醒祭坛 `/trigger ab_unlock set 1..8` 购买解锁（9 查看）、契约祭坛 `/trigger ab_contract_pick set 1..3` 选候选（0 清、4–13 直选）、选职石台右键选剑士/游侠；旧 camp 12 处书架可看 60 条图鉴（`/trigger ab_codex set 1..9` 翻页）。
7. 已知限制：运行时仍只有第一幕的旧十间房、C2 九区 31 模板只做离线生成与校验（`runtime_wired=false`，C2 实机未验）；**游侠 / 图鉴 / 觉醒祭坛 / 契约祭坛 / 选职石台 / 日晷每日局 / P3 通关均未做实机验收**（离线与 `e2e_v4` 覆盖通过）；C5 美术与声场、C6 测试计划仅设计稿（N8 回声室只占位）；`test_e2e_b4.py --final` / `test_e2e_b5.py --final` 离线未过（缺回归摘要，属遗留）；B10 投词祭坛 89 / B8 647 / B9 48 实机沿用未重跑；BGM 由数据包手动触发；说词只认 `/trigger ab_word set 1..9`；**尚未真人试玩**（游侠技能/猎印/箭矢手感、图鉴书架与页面、祭坛与选职石台右键、日晷与每日局、P3 落点/增援战斗体感、C2 九区观感、HUD 14 行与 BGM 听感均未验收）；细节与验证状态见 [docs/versions/v4-slice.12.md](../../docs/versions/v4-slice.12.md)。

## 一分钟上手

1. 把 `dist/bounty-abyss-v3.0.0.zip` 复制到存档的 `datapacks/` 目录（新存档自动加载，旧存档 `/reload` 后生效）。
2. 进入世界，执行 `/reload`（或 `/function abyss:player/init`），聊天栏会出现「开始挑战」按钮；也可以直接输入：

   ```
   /trigger ab_start set 1
   ```

3. 开局固定三选一（狂怒 / 余震铭文 / 坚壁），之后每清完一波或首领都会停下来让你三选一。点击聊天栏按钮，或输入 `/trigger ab_pick1 set 1`（`ab_pick2` / `ab_pick3`）。
4. 每幕第 2 波清空后会出现**三选一岔路**（死战 / 精英伏击 / 余烬营地 / 命运岔口 / 流浪商人）：战斗/精英清场后拿金币印记（精英还掉遗物），休整回血，事件三选一，商店可花金币买遗物/秘卷/治疗。选完岔路进入首领前抽牌。
5. 清完所有敌人后进入下一阶段；**首领半血会狂暴并召唤援军**。打完第三幕首领即胜利，或随时 `/trigger ab_abandon set 1` 放弃本局（印记保留）。
6. 战斗中右键手里的「余震符文」（钓鱼竿）释放职业技能 **震荡波**（范围伤害）。冷却与数值显示在物品说明里。

> 需要创造/作弊权限才能使用 `/trigger`。数据包不会接管世界规则、天气与背包；只改动玩家身上的 `ab_*` 分数、临时标签与竞技场方块。

## 你会玩到什么（V3）

| 系统 | 内容 |
|---|---|
| 三幕结构 | 锈铁斗场 → 余烬回廊 → 永夜王座，每幕 2 个普通阶段 + 1 个首领阶段，第 2 波后插入三选一岔路 |
| 岔路（V3） | 5 类节点：死战（+12 金 +1 印记）/ 精英伏击（+8 金 +2 印记 +1 遗物）/ 余烬营地（回 8 血）/ 命运岔口（事件）/ 流浪商人（商店），权重 30/22/16/20/16 |
| 事件（V3） | 12 个三选一随机事件，含确定性选项与 50%/60%/70% 概率赌注；伤害不致死、货币扣到 0 为止 |
| 遗物（V3） | 8 件被动遗物（回血/金币/冷却/力量/生命上限/幕间金币/重抽折扣/击杀回血），单局不重复，集齐后折算金币 |
| 商店（V3） | 遗物盲盒 18 金 / 秘卷残页 12 金 / 疗伤药膏 10 金，各限购 1 次；集齐/满血时拒绝且不扣款 |
| 敌人 | 18 种基础敌人 + 6 个新精英变体（词缀：重甲、狂怒、疾风、巨躯、咒抗、再生） |
| 首领 | 劫掠督军（80 HP）、烈焰君王（120 HP）、深渊领主（180 HP），半血狂暴并召唤援军 |
| 秘卷 | **28 张**（V2 新增 12 张），普通/稀有/史诗三档，可重复拿并升级（一局最多 9 次三选一） |
| 流派 | **fury / shock / guard / hunt** 4 个标签；达到 8/7/6/6 级自动触发 4 条协同（沸潮、共振场、铁壁、猎杀本能） |
| 波次变体 | 三幕中间阶段各有 2 个随机变体（50/50），敌人编成与词缀不同 |
| 核心联动 | 余震铭文 + 共鸣核心 + 回响核心 + 过载核心 + 屠兽者 → 余震单击最高 14（精英/首领），硬上限 10 基础伤 / 6 格 / 60 tick |
| 生存轴 | 坚壁、铁皮、圣泉、饮锋者、不动如山（吸收 2 分钟）、背水一战、重整旗鼓、不死鸟之羽 |
| 经济 | 清波 / 首领得金币；重抽 5 金（幸运硬币可降到 3）；首领战后每幕可休整一次：20 金回 8 血；商店按商品标价 |
| 永久成长 | 每局结算获得「深渊印记」，死亡/放弃也保留，为 V5 解锁树铺路 |
| 界面 | 抽牌界面显示标签等级/阈值、已激活协同；岔路/事件/商店显示金币、生命与可点击选项；`/trigger ab_deck set 1` 随时看构筑与遗物 |

完整卡表、协同、词缀、变体见 [docs/versions/v2.md](../../docs/versions/v2.md)；岔路、事件、遗物、商店见 [docs/versions/v3.md](../../docs/versions/v3.md)。

## 操作速查

| 操作 | 命令 |
|---|---|
| 开始 / 重开 | `/trigger ab_start set 1`（进行中需先放弃或由管理员重置） |
| 选择秘卷 | 点击聊天栏按钮，或 `/trigger ab_pick1 set 1`、`ab_pick2`、`ab_pick3` |
| 选择岔路 / 事件选项 | 同样用 `/trigger ab_pick1/2/3 set 1`：phase 3 选路、phase 4 选事件选项 |
| 商店购买 / 离开 | `/trigger ab_shop1 set 1`（遗物盲盒 18 金）、`ab_shop2`（秘卷残页 12 金）、`ab_shop3`（疗伤药膏 10 金）、`ab_leave` 离开（仅 phase 5） |
| 查看牌组、协同与遗物 | `/trigger ab_deck set 1` 或点击「查看牌组」按钮 |
| 重抽（5 金） | `/trigger ab_reroll set 1` 或点击按钮 |
| 首领后休整（20 金，每幕一次） | `/trigger ab_buy set 1` 或点击按钮（非休整期会被拒绝） |
| 使用职业技能 | 右键「余震符文」 |
| 放弃本局 | `/trigger ab_abandon set 1` |
| 读碑（营地碑林） | 右键碑身，或 `/trigger ab_read set 1`..`12`（13 = 最近的碑） |
| 触发动词层（兜底） | `/trigger ab_verb set 1`..`5`（1 摸 2 听 3 等 4 说 5 读；当前房生效；6 或未开局只给提示） |
| 开关玩法说明 | `/trigger ab_help set 1` |
| 管理员清场 | `/function abyss:admin/reset` |

## 设计与平衡（V3）

- **决策密度优先**：每次抽牌只出 3 张，拿牌即成构筑；抽牌时先看标签与协同进度，再决定拿升级、补新轴还是贪代价牌。
- **硬上限而非滚雪球**：震荡波基础伤害/范围/冷却经卡牌加成后封顶 10 / 6 格 / 60 tick；回响与屠兽的 +2 是封顶后的追加，单击上限 14。
- **代价牌**：赤契、玻璃大炮给强度但每波扣金币；过载核心加伤但每次释放自伤 1；风险直接落在当波结算上。
- **开局确定、过程随机**：开局固定 `狂怒 + 余震铭文 + 坚壁`；随后抽牌池含 V2 新牌，波次变体 50/50。
- **首领半血有记忆点**：三个首领各有不同的狂暴效果与召唤援军。
- **经济克制**：治疗被限制在首领后的休整期且每幕一次，金币还可用于重抽与后续版本商店。
- **受击无敌帧教训**：同一 tick 连续 `/damage` 会被无敌帧吞掉，因此主伤害与附加伤害必须在同一次 `/damage` 中结算（V2 已改为普通/精英两套合并伤害函数）。
- **岔路是节奏阀门**：每幕第 2 波后强制选 3 条路，权重偏向战斗/精英，但休整、事件、商店提供金币/遗物/秘卷的替代获取；岔路只换节点奖励，清波的卡牌修正、协同与遗物照常生效。
- **事件是明码赌博**：选项先写清风险与收益，概率选项 50%–70% 明示；事件伤害不致死、货币扣到 0 为止，避免一次坏运气直接结束一局。
- **遗物不重复、不失效**：单局 8 件不重复；集齐后遗物来源折算 +10 金；商店每个商品每店限购 1 次，集齐/满血/满级时拒绝且不扣款。

## 验证状态（V3）

| 判据 | 实测 | 结论 |
|---|---|---|
| 生成器校验 + 离线不变量（28 牌、标签、协同、6 词缀、8 遗物、12 事件、5 节点、1 万局地图模拟、1.20.1 禁用语法） | `tests/test_build.py`：**222 PASS / 0 FAIL**，生成 581 函数 / 69 谓词 / 653 文件 | PASS |
| 1.20.1 服务端加载（Fabric 0.16.10 + Fabric API 0.92.13 + Carpet 1.4.112） | `reload` 后日志 `Bounty Abyss V3 loaded`，无 `Failed to load function` | PASS |
| V3 场景实测（Carpet 假人 + RCON） | `tests/e2e_v3.py`：**106 PASS / 0 FAIL**；覆盖岔路生成/5 类节点全流程/12 个事件含概率分支/8 件遗物/商店三件商品与拒绝路径/V2 清波回归 | PASS |
| V2 场景回归 | `tests/e2e_v2.py`：**48 PASS / 0 FAIL** | PASS |
| 整局流程回归（含岔路/事件/商店） | `tests/e2e_rcon.py`：**44 PASS / 25 步**；印记 363 → 392 | PASS |
| 发布包 | `dist/bounty-abyss-v3.0.0.zip`，653 条目，249,868 字节 | PASS |
| 真实客户端原型（Mineflayer 4.39.1，1.20.1 离线模式） | 登录/聊天/标题/音效 PASS；actionbar HUD、真实战斗击杀归因 FAIL（未复测 V3），详见 [客户端 E2E 调研](../../docs/research/2026-12-28-client-e2e.md) | **部分验证** |
| 真人手感、单局时长、难度曲线、HUD/按钮视觉 | 未做真人试玩与客户端目视检查 | **未验证** |

证据文件：`tests/evidence/v3-offline.txt`、`tests/evidence/v3-e2e.txt`、`tests/evidence/v3-e2e-v2-regression.txt`、`tests/evidence/v3-e2e-playthrough.txt`；客户端原型证据在 `docs/research/2026-12-28-client-e2e.md` 与 `tools/bot-e2e/evidence/`。测试服是 Fabric 1.20.1，RCON 只用于驱动假人，**不进入发布包，也不是游玩前置**。

## 验证状态（V4 切片 2 · 碑林）

| 判据 | 实测 | 结论 |
|---|---|---|
| 离线不变量 + 碑林接线 | `test_build.py` **278 PASS**；`test_stele.py` **282 PASS**；`test_stele_pool.py` PASS（9/9 节）；`test_stele_ingame.py` **456 PASS**；`test_resources.py` PASS；`gen_world.py --check` 10/10 | PASS |
| 切片包确定性与结构 | `make_slice.py` → `dist/bounty-abyss-v4.0.0-slice.2.zip`（770 条目，1,104,052 B，sha256 `391e8eb5…00e40e`）；`test_slice.py` **54 PASS / 0 FAIL** | PASS |
| CI（GitHub Actions，Linux 离线） | run [52377122065](https://github.com/key11342467-oss/mc-master-lab/actions/runs/52377122065) → `success`（2026-12-28T20:17:01Z） | PASS |
| B2 碑林实机（Fabric 1.20.1 + Carpet + Mineflayer bot，RCON 驱动） | `tools/e2e_b2.py`：**91 PASS / 0 FAIL**（03:47）：胜/败/放弃/静默四种刻碑、回绕、读碑、越界/空槽、重启持久、干净停服 | PASS |
| 自动通关 `e2e_v4.py`（M1-5） | 6 轮 20 次 attempt 仅 1 次通关（03:16，attempt 2 通关、覆盖 6/6）；03:22/03:33/03:48/03:55 各 0/3、04:02 0/5 → 稳定性待调优；`test_e2e_v4.py` 175 PASS | **部分验证（不稳定）** |
| HUD | 假玩家名修复后 `failed_load=0`，bot 捕获 6 行侧栏（03:16） | PASS（协议层） |
| 真机右键碑身、碑文观感、真人试玩、多人 | 未做（右键用 `advancement grant` 验函数链；`/trigger ab_read` 兜底） | **未验证** |

证据：`tests/evidence/b2-e2e-playthrough.txt`（91 项）、`b2-e2e-rcon.jsonl`、`b2-e2e-bot.jsonl`、`b2-e2e-server.log`、`tests/evidence/v4-e2e-*`、`docs/research/2026-12-29-b2-stele-grove.md`、`docs/research/2026-12-29-b2-stele-pool.md`、`docs/versions/v4-slice.2.md`。

## 验证状态（V4 切片 12 · 内容与成长）

| 判据 | 实测 | 结论 |
|---|---|---|
| 离线：构建 + 文本 | `test_build.py` PASS（**1,453 函数 / 172 谓词 / 1,683 构建文件**；磁盘数据包 1,727 文件 = 1,683 + 44 结构 / 4,716,595 B）；`lint_corpus.py --quiet` **1,474 条**（碑文 87 / 叙事 1,026 / 界面 361）+ pack **2,305 组件 / 8,253 出现**，0 违规 / 0 未分类；`gen_world.py --check` 10/10 房 + **31/31 zone templates** + 3/3 一寸结构 + `forceload 200+44=244/256` | PASS |
| 第 10 轮五线（离线） | `test_c3_data` **116 PASS**；`test_c32_behavior` **296 PASS**（33 行为 / 64 `beh/*` / 8 词缀 / 10 契约）；`test_c33_ranger` **341 PASS**（4 技能 / 猎印 / 箭矢 / 选职 / 14 卡动态）；`test_w1_codex` **924 PASS**（60 条 9 页 / 首见 92·152 / 12 书架）；`test_c4_unlock` **260 PASS**（8 节点 / 两祭坛 / 选职门）；`test_c4_daily` **209 PASS**（4 利 4 弊 / 哈希 / 评分 / 日晷）；`test_c4_systems` PASS | PASS |
| P0-1 门禁与探针服 | `test_pack_static.py` **10 PASS / 0 FAIL**（1,453 函数扫描，R1–R4 0 违规：`damage`/`tp`/`data`/`attribute` 多目标清零）；`e2e_v4` failed-load gate（`5a9eef9` 后 PASS/0）；`tools/e2e_probe_server.py` + `tools/bot-e2e/rcon.py` 探针服重建脚本 | PASS |
| 全量离线回归 | `.tools/round-6/run_suite.py` **27/27 PASS**：`test_build`、`test_resources`、`test_stele`/`_pool`/`_ingame`/`_echo`、`test_echo_ingame`、`test_verb_texts` 2,104、`test_verb_ingame` 118、`test_confirm_ingame` 184、`test_flip_ingame` 101、`test_presence_ingame` 239、`test_word_altar_ingame` 453、`test_c3_data` 116、`test_c4_systems`、`test_c32_behavior` 296、`test_c33_ranger` 341、`test_w1_codex` 924、`test_pack_static` 10、`test_lint_corpus` 270、`test_slice` PASS、`test_e2e_b8 --final` 280、`test_e2e_v4` 离线 210 | PASS |
| 切片 12 包 | `make_slice.py` → `dist/bounty-abyss-v4.0.0-slice.12.zip`（**1,730 条目，1,852,070 B**，sha256 `5a1d45be371d42b85e2d6f96ce1e2937c0e5dac2455514e7b2c28f8c1b5054de`）；`test_slice.py` PASS（README 325 项必须串）；切片 1–11 zip 未被改动 | PASS |
| 实机：`e2e_v4` / b4 / b5 | `e2e_v4` **2/2 覆盖 PASS**（`5a9eef9` 后：attempt1 78.2 s event→goal；attempt2 68.9 s shop→defeat_boss，覆盖满足但首领战败北；failed_load PASS/0）；`e2e_b4` **89/0**、`e2e_b5` **105/0** | PASS（覆盖）/ 通关部分未验 |
| 实机：P3 通关 / 三幕 / C2 九区 / 游侠·图鉴·祭坛·每日·选职 | 未跑：P3 全流程通关、三幕实机、C2 九区（`/place template`/昼夜/静水/TPS）、游侠技能与选职石台、图鉴书架、觉醒/契约祭坛、日晷与每日局 | **未验证** |
| 实机：B8 / B9 / B10 | B8 `e2e_b8.py` 647 PASS、B9 `e2e_b9.py` 48 PASS、B10 `e2e_b10.py` 89 PASS 沿用；本切片未重跑 | PASS（沿用） |
| 遗留 / 未实施 | `test_e2e_b4.py --final` / `test_e2e_b5.py --final` 离线 FAIL 2 / 5（缺 b2/b3(/b4) 回归摘要；不在 CI/run_suite）；C5 美术与声场 / C6 测试计划仅设计稿；U1 幕名待决 | 未通过 / 未实施 |
| 真人观感 / 真人流程 | 未做（游侠技能/猎印/箭矢手感、图鉴书架与页面、祭坛与选职石台右键、日晷与每日局、Boss P3 落点/增援战斗体感与通关、C2 九区观感、HUD 14 行与 BGM 听感） | **未验证** |

证据：`tests/evidence/v4-*`、`b4-*`、`b5-*`；`docs/research/2026-12-29-c32-behavior.md`、`c33-ranger.md`、`w1-codex.md`、`w2-unlock.md`、`w3-daily.md`、`e2e-v4-stability.md`；`docs/design/2026-12-29-c5-art-sound.md`、`c6-test-plan.md`；`docs/versions/v4-slice.12.md`。旧切片 11 记录保留在下方。

## 验证状态（V4 切片 11 · 内容层与侧栏）

| 判据 | 实测 | 结论 |
|---|---|---|
| 离线：构建 + 文本 | `test_build.py` PASS（**1,125 函数 / 159 谓词 / 1,336 构建文件**；磁盘数据包 1,380 文件 = 1,336 + 44 结构 / 3,591,894 B）；`lint_corpus.py --quiet` **1,256 条**（碑文 87 / 叙事 873 / 界面 296）+ pack **1,605 组件**，0 违规 / 0 未分类；`gen_world.py --check` 10/10 房 + **31/31 zone templates** + 3/3 一寸结构 + `forceload 200+44=244/256` | PASS |
| C3-1 内容层（离线） | `test_c3_data.py` **127 PASS / 0 FAIL**：44 卡 / 20 遗物 / 20 事件 / 10 契约 / 8 词缀 / 游侠数据与 5 技能；`validate_c3_data`；事件 13–20 的 `acts`/`chain_only`/`next` 与三条事件链；游侠 kit 接线；守约/积宝、遗物 9–20 静态注入；1.20.1 治疗归一化（事件 13/15/17/18/20、遗物 14）；**游侠 4 主动技能、契约效果、分裂/荆棘、箭矢消耗未实装，14 张游侠卡不可达** | PASS（静态） |
| C4 侧栏 HUD + 公共注册（离线） | `test_c4_systems.py` PASS：14 行 + `ab_hud` 显示名标题；`hud/*` 15 个文件、`sidebar_update` 固定调用 14 行函数、假名 752；7 本局状态进 `STATE_OBJECTIVES`、13 持久字段进 `C4_PERSISTENT_OBJECTIVES`、2 个 `#daily`、4 个待接线 trigger；`reset_scores` 不清持久；`ab_skill` 未注册 | PASS（离线） |
| C3 Boss 二/三阶段（离线） | `test_build.py` PASS：enrage 0.65 + p3 0.35、`boss/p3` 23 函数、`ab_beat`/`ab_p3add`、增援上限与落点 `schedule`；`gen_world.py --check` PASS | PASS（离线） |
| 全量离线回归 | 主会话正在并行跑全量回归（本切片发布只跑构建 / gen_world --check / lint / C3-1 / C4 / slice）；分线报告记录的计数迁移：`test_confirm_ingame` 184、`test_presence_ingame` 239、`test_flip_ingame` 101、`test_verb_ingame` 118、`test_word_altar_ingame` 453、`test_e2e_v4` 196、`test_build` 428 | 以主会话回归为准 |
| 切片 11 包 | `make_slice.py` → `dist/bounty-abyss-v4.0.0-slice.11.zip`（**1,383 条目，1,648,489 B**，sha256 `4d2c2bc710a27e027e09daa57b83eab7187ee2394aef03470d828703fb28701a`）；`test_slice.py` PASS；切片 1–10 zip 未被改动 | PASS |
| 实机：C3-1 动态项 / HUD / Boss P2/P3 | 未跑：游侠技能与选职、契约效果、分裂/荆棘、29–42 游侠卡动态效果、侧栏 14 行实机排版与 1.20.1 行数上限、Boss 65%/35% 进入与落点/增援、`e2e_rcon` 45% 断言、`e2e_v4` 复跑 | **未验证** |
| 实机：C2 九区 / B10 / B8 / B9 | C2 仍未验；B10 `e2e_b10.py` 89 PASS、B8 `e2e_b8.py` 647 PASS、B9 `e2e_b9.py` 48 PASS 沿用；本切片未重跑 | **沿用 / 未验证** |
| 真人观感 / 真人流程 | 未做（HUD 14 行观感、游侠与契约、P3 战斗体感、C2 九区 31 模板/三主题观感与三幕走通、B10 真人右键手感、B9 点击与第三幕分支） | **未验证** |

证据：`docs/research/2026-12-29-c31-data-report.md`、`2026-12-29-w4-hud-report.md`、`2026-12-29-boss-p3-report.md`、`docs/design/2026-12-29-c3-c4-pr0-freeze.md`、`docs/versions/v4-slice.11.md`。旧切片 10 记录保留在下方。

## 验证状态（V4 切片 10 · 九区模板）

| 判据 | 实测 | 结论 |
|---|---|---|
| 离线：构建 + 文本 | `test_build.py` PASS（**956 函数 / 75 谓词 / 1,083 构建文件**；数据包磁盘 1,127 文件 = 1,083 + 44 结构，pack 无 diff）；`lint_corpus.py --quiet` **1,062 条**（碑文 87 / 叙事 755 / 界面 220）+ pack **1,405 组件** 0 违规；`gen_world.py --check` 10/10 房 + **31/31 zone templates** + 3/3 一寸结构 + `forceload 200+44=244/256`；`test_gen_world.py` PASS | PASS |
| C2 九区模板 + 三主题（离线） | 31 个结构 NBT（camp 1 + act1/2/3 × 10；`abyss:zones/*`）；三幕独立翼区 `game.json["world"]["zones"]`（x=2432..2671，z=2432..2831）；31 条 forceload 区块盒 = 200 区块，旧 44 合计 244/256；7 个 `world/zones_*` 入口（`zones_forceload` / `zones_setup` / `zones_cleanup` / `zones_act/1..3` / `zones_sync_act`）；`runtime_wired=false`、`staging.run_start_hook="not_wired"`，旧十房 `rooms/` 运行时/坐标/`world/setup`/`run/start` 零改动 | PASS |
| B10 投词祭坛实机 + 修复 | `tools/e2e_b10.py` **89 PASS / 0 FAIL**（探针服 + mineflayer 真实右键；证据 `tests/evidence/b10-e2e-{bot.jsonl,playthrough.txt,rcon.jsonl,server.log}` 与 `b10-e2e-v4-*`）；修掉成功投词后追加「祭坛上没有字可收…」空手提示；`test_word_altar_ingame.py` **453 PASS**（含顺序回归断言） | PASS |
| 全量离线回归 | `test_gen_world`；`test_resources`；`test_stele` / `test_stele_pool` / `test_stele_ingame` / `test_stele_echo` / `test_echo_ingame`；`test_verb_texts` / `test_verb_ingame`；`test_confirm_ingame`；`test_flip_ingame`；`test_presence_ingame`；`test_word_altar_ingame`；`test_lint_corpus`；`test_e2e_b8 --final`；`test_e2e_b4` 178；`test_e2e_b5` 215；`test_e2e_v4` 196；`test_slice` PASS（详见 `docs/versions/v4-slice.10.md` §4） | PASS |
| `e2e_v4` 自动通关（B10 复跑） | B10 合入后复跑 2/2 通关（覆盖事件 + 商店），144.6 s / 72.9 s；`test_e2e_v4.py` 196 PASS | PASS |
| 切片 10 包 | `make_slice.py` → `dist/bounty-abyss-v4.0.0-slice.10.zip`（**1,130 条目，1,540,649 B**，sha256 `144a75de3049e26a1f96f66ae485b1b5f43794a7223a246aa3ed98ff233bd69e`）；`test_slice.py` PASS；切片 1–9 zip 未被改动 | PASS |
| 实机：C2 九区模板 / 三主题 | 未跑：真实 `/place template`、开顶昼夜/天气、静水不流、TPS ≥19.5、三幕实机走通、真人试玩 | **未验证** |
| 实机：B8 / B9 / B2–B5 | B8 `e2e_b8.py` 647 PASS、B9 `e2e_b9.py` 48 PASS、B2–B5 回归 91/106/89/105（B8 轮）；本切片未重跑 | **PASS（沿用）** |
| 真人观感 / 真人流程 | 未做（九区 31 模板/三主题观感与三幕走通、B10 真人右键手感、桥/水/路观感、`[ 安抚 ]`/`[ 摆脱 ]`、第三幕分支） | **未验证** |

证据：`tests/evidence/b10-e2e-*`、`docs/research/2026-12-29-b10-word-altar-e2e.md`、`docs/research/2026-12-29-c2-nine-zone-templates.md`、`docs/versions/v4-slice.10.md`。旧切片 9 记录保留在下方。

## 验证状态（V4 切片 9 · 投词祭坛）

| 判据 | 实测 | 结论 |
|---|---|---|
| 离线：构建 + 文本 + 回归 | `test_build.py` PASS（**949 函数 / 75 谓词 / 1,076 构建文件**；数据包磁盘 1,089 文件 = 1,076 + 13 结构）；`lint_corpus.py` **1,062 条**（碑文 87 / 叙事 755 / 界面 220）+ pack **1,405 组件** 0 违规；`test_word_altar_ingame.py` **452 PASS**；`test_presence_ingame.py` 239；`test_lint_corpus.py` 178；`test_confirm_ingame.py` 183；`test_flip_ingame.py` 101；`test_verb_ingame.py` 118；`test_stele_ingame.py` 456；`test_stele_echo.py` 645；`test_echo_ingame.py` 149；`test_verb_texts.py` 2104/2104；`gen_world.py --check` 10/10 房 + 3/3 一寸结构 | PASS |
| B10 投词祭坛（离线） | `test_word_altar_ingame.py` 断言：配置正反例；33 个 `word_altar/*` 函数；读碑掉词（11 词 / 87 条映射、每槽一次磨损、持字 full、空手 drop）；祭坛两入口（`ab_altar` trigger + `altar_offer` 进度）；固定映射桥/水/路；首次长出 / 重复幂等 / 消耗持字 / `apply` 复原；3 个 5×3×3 结构 NBT 与确定性 | PASS |
| 实机：B10 投词祭坛 | 未跑（本切片未起服；函数/进度加载、右键祭坛 interaction 命中、`place template` 桥/水/路、读碑输出顺序、`apply` 复原、跨局/`/reload` 持久全部未验；无 `e2e_b10.py`） | **未验证** |
| 实机：B8 裂缝回廊 | `tools/e2e_b8.py`：**647 PASS / 0 FAIL**（129 s；B9 合并包 `64d9a5c`；六分支 + 岔路五类节点 + 4 次刻碑；切片 9 前补验，见下「B8 实机 E2E」） | **PASS（切片 9 前）** |
| 实机：B9 存在型精英 | 切片 8 记录：`tools/e2e_b9.py` **48 PASS / 0 FAIL**（探针服 + mineflayer 真实 `/trigger`，61.9 s）；本切片未重跑 | **PASS（切片 8）** |
| `e2e_v4` 自动通关稳定性 | 基线 3 轮：覆盖 3/3、6/6 通关、事件 0/4 智能 → 改动后 3 轮：覆盖 3/3、**7/7 通关**、事件 3/3 智能、0 苹果入场 3 次全胜、Boss 战 11.7–18.5s、均轮 258.9s vs 194.5s（未提速）；`test_e2e_v4.py` **196 PASS**；B10 合入后未重跑 | PASS |
| 切片 9 包 | `make_slice.py` → `dist/bounty-abyss-v4.0.0-slice.9.zip`（**1,092 条目，1,290,664 B**，sha256 `59e5aa3545db9d8643e746ac8e2270b5af425005223ff373de1539001e280fda`）；`test_slice.py` PASS；切片 1–8 zip 未被改动 | PASS |
| 实机：B2–B5 / 文本探针回归 | 本切片未重跑；沿用 B8 E2E 轮（B9 合并包）的 B2–B5 实机 **91/106/89/105**、`gen_world` 10/10 与切片 6 文本探针 22 项 | **PASS（沿用）** |
| 真人观感 / 真人流程 | 未做（真人右键祭坛 / 读碑掉词链路、桥/水/路外观、真人点击 `[ 安抚 ]`/`[ 摆脱 ]`、act3 折叠者实机分支、遗物集齐 10 金分支） | **未验证** |
| 卷三 C0/C1 | 切片 9 时点：设计稿 PASS（`docs/design/2026-12-29-c1-nine-zones.md`）；用户 17:13 拍板：肋穹厅堂保留 + 专名白名单、叠墙井院补位保留；C2–C6 未开始，未入切片 9 包；切片 10 已带入 C2 九区模板（离线就绪，见上） | 设计已交付 |

证据：`tests/evidence/v4-e2e-stability-summary.json`、`v4-e2e-stability-{baseline,fixed}-r*.txt`、`b8-e2e-*`、`b9-e2e-*`、`docs/versions/v4-slice.9.md`、`docs/research/2026-12-29-b10-word-altar.md`、`docs/research/2026-12-29-e2e-v4-stability.md`；切片 7/8 的证据见 `docs/versions/v4-slice.7.md`、`v4-slice.8.md`。

### B8 实机 E2E（2026-12-29 15:40，切片 9 前补验）

| 判据 | 实测 | 结论 |
|---|---|---|
| `tools/e2e_b8.py`：三次开局覆盖六分支（绕开/战斗/精英/休整/事件/商店）+ 岔路五类节点 + 4 次刻碑 | **647 PASS / 0 FAIL**（A 组 269 / I 组 368 / Z 组 6；129 s；`RiftB8Bot`；主树 `64d9a5c` B9 合并包，pack 1,052 文件） | PASS |
| 奖励/回血/遗物/菜单/顺序/清理/持久 | 战斗 12+2×lv7 / 印 1；精英 8+2×lv7 / 印 2 + 遗物 0→1；休整 Health 12→20；本波公式（含 syn4 +3、relic2 +3 等）；先「裂隙肃清」后「本波肃清」；victory 与 3 次 abandon 共 4 次刻碑（head=4、st_mode 1/3） | PASS |
| B9 合并包回归 | B2 91 / B3 106 / B4 89 / B5 105 / `gen_world` 10/10 / 离线全绿 | PASS |
| `tests/test_e2e_b8.py --final` | **280 PASS / 0 FAIL** | PASS |

证据：`tests/evidence/b8-e2e-{playthrough.txt,rcon.jsonl,bot.jsonl,server.log}`；报告：`docs/research/2026-12-29-b8-rift-e2e.md`。  
未验证：真人观感/真人鼠标点击、遗物集齐 +10 金实机分支、第三幕全部 by-design 组合、多人。切片 6/7 的证据见 `docs/versions/v4-slice.6.md`、`v4-slice.7.md`。

## 已知限制（V3 / V4 切片 12）

- 仅 1 个可选职业（剑士）；游侠仅有数据与静态 kit（class 2，`ab_class` 恒 1、无选职入口，不可选）；无局外解锁树/热度/每日契约（W1 图鉴 / W2 解锁树与契约 / W3 每日深渊均未实现，C4 只注册字段与触发器；V5）；无第四幕/无尽回廊/觉醒终极技/全量图鉴（V6）。
- V4 切片 12 仍只有第一幕的旧十间房在跑；卷三 C2 九区 31 模板 / 三主题随包带入但 `runtime_wired=false`，未接入旧运行时，**C2 实机未验证**（真实 `/place template` 与 64 个 `ab_zone_gate` 标记、开顶昼夜/天气/刷怪、6 个水模板静水不流、31 条 forceload（200 区块）+ 旧 44 = 244/256 的实机 TPS ≥19.5、三幕实机走通、真人试玩与观感）；游侠 / 图鉴 / 觉醒祭坛 / 契约祭坛 / 选职石台 / 日晷每日局 / P3 通关均未做实机验收：`minecraft.used:bow/crossbow` 触发时机与去抖、`clear @s minecraft:arrow 0` 计数、猎印 20 tick 衰减观感、书架/祭坛/石台/日晷右键与逐格碰撞、61 行图鉴翻页、每日首胜落库与跨日、500 印记节奏、N6 复活体感、契约/利/弊组合与游侠/每日平衡；Boss 二/三阶段（65% / 35%）离线验证，`e2e_v4` attempt2 在首领战败北 → P3 全流程通关未验；`e2e_v4` 只断言 event/shop/reward/goal/defeat_boss，不逐条验证游侠/图鉴/契约/每日；`test_e2e_b4.py --final` / `test_e2e_b5.py --final` 离线未过（缺 b2/b3(/b4) 回归摘要，不在 CI / `run_suite`）；B10 投词祭坛已补实机 E2E（`e2e_b10.py` 89 项 PASS）并修掉成功投词后追加空手提示的顺序问题（离线 453 PASS），真人鼠标手感、真实战斗刻碑后读碑、桥/水/路观感与水面流动、多人、整服重启持久仍未验；B8 裂缝回廊实机 647、B9 存在型精英 48 沿用未重跑，真人点击菜单/`[ 安抚 ]`/`[ 摆脱 ]` 与第三幕分支、遗物集齐 +10 金分支未验；`e2e_v4` 2/2 覆盖 PASS（attempt1 78.2 s event→goal；attempt2 68.9 s shop→defeat_boss 但覆盖满足；failed_load PASS/0），b4 89/0、b5 105/0；C5 的 BGM/SFX/图标/贴图未制作（N8 回声室只占位），C6 的 G/E 矩阵与 `tests/evidence/c6/` 未开始；B7 只改文字与 lint 分档（规则外的比喻/术语可能漏检，旧名留在历史文档）；真实客户端自动化原型仍有 2 项未过（actionbar HUD、真实战斗击杀归因）；说词只认 `/trigger ab_word set 1..9`；满额或已翻时静默不提示；静默碑近似语义；概率事件 success/fail 双短语；`ab_confirm`（`#cw`/`#fl`/`#c_cnt`）与 `ab_vflag` 等为全局单份（多人未定义）。

- B7 只改文字与 lint 分档：`textlint` 是规则表 + 正则，规则外的比喻/术语可能漏检；英文、数字、符号、命令/ID 不查；`pack/` 内文案只走 4 条风格规则（界面的宽松档）；事件叙述已按叙事档清零「金币/遗物/秘卷」，机制与界面文案仍保留这些术语；旧名留在历史文档与历史证据中；新事件文案为人工重写 + 机检通过，未做读者测试与语感评测，B1 的 18 条双读法仍待人工抽样。
- 真实客户端自动化原型仍有 2 项未过（actionbar HUD、真实战斗击杀归因），且未对 V3 复测；真人手感、平衡和时长仍需试玩校准。
- 事件/商店/遗物数值为手调，尚未做自动平衡模拟。
- 数据包要求 Java 版 1.20.1（`pack_format 15`），不兼容基岩版或其他版本。

## 目录

```
projects/bounty-abyss/
  game.json            # 所有可调内容：职业/技能/44 张卡/敌人与 33 行为/首领/三幕/经济/协同/词缀/遗物/路线/事件/商店/契约/图鉴/解锁树/每日
  tools/build.py       # 生成 1.20.1 数据包（唯一事实来源）
  tools/package.py     # 打发布 zip
  tools/map_sim.py     # 岔路/事件生成模拟（1 万局，被离线测试调用）
  tools/gen_world.py   # V4 十间房 + C2 九区 31 模板结构生成/校验
  tools/stele.py       # B1 战记碑生成器（材料→碑文，离线/供 B2 语料）
  tools/stele_pool.py  # B2 碑文语料库生成器（60 桶 87 条）
  tools/stele_echo.py  # B3 实词映射生成器（87 条碑文 → 83 实词）
- 可选 2 个职业（剑士 / 游侠；游侠需 N3「第二枚箭袋」30 印记，营地选职石台）；无热度/第四幕/无尽回廊/觉醒终极技/全量图鉴（V6）；C5 美术与声场、C6 测试计划未实施；U1 幕名 / Boss 名迁移待决。
  tools/verb_texts.py  # B4 动词层文本（45 组 90 条）校验/查表
  tools/verb_ingame.py # B4 动词层接线（触石/滑石/浮字/重复触/HUD/兜底）
  tools/confirm_ingame.py # B5 确认协议接线（九词触发/记词/翻面触发/重置/提示）
  tools/confirm_words.json # B5 归纳词表（9 词 × 12 词簇）
  tools/flip_ingame.py # B6 里侧翻面接线（九房 ops/保护格/浮字/音效/额度）
  tools/flip_texts.json # B6 翻面浮字文本（9 房 × 2 行）
  tools/textlint.py    # 碑文/叙事/界面三档文风 lint
  tools/lint_corpus.py # B7 全量语料三档 lint（六类 JSON 源 + pack 扫描）
  tools/b7_text_probe.py # B7 实机文本探针（4 条代表路径，22 项）
  tools/word_altar_ingame.py # B10 投词祭坛接线（读碑掉词 / 祭坛投词 / 桥·水·路结构）
  tools/presence_ingame.py # B9 存在型精英接线（姿态节律 / 安抚 / 摆脱 / 清场）
  tools/make_slice.py  # V4 切片发布包（确定性）打包
  tools/e2e_v4.py      # M1-5 自动通关驱动（探针服 + bot）
  tools/e2e_b2.py      # B2 碑林实机 E2E（RCON + bot）
  tools/e2e_b3.py      # B3 三回响实机 E2E（RCON + bot）
  tools/e2e_b4.py      # B4 动词层实机 E2E（RCON + bot）
  tools/e2e_b5.py      # B5/B6 确认与翻面实机 E2E（RCON + bot）
  tools/e2e_b8.py      # B8 裂缝回廊实机 E2E（RCON + bot；647 项）
  tools/e2e_b9.py      # B9 存在型精英实机 E2E（RCON + bot；48 项）
  tools/e2e_b10.py     # B10 投词祭坛实机 E2E（RCON + bot；89 项）
  tools/e2e_probe_server.py # 探针服重建（--check/--provision/--reset-world/--maintenance）
  tools/bot-e2e/rcon.py # RCON 客户端（探针服与实机 E2E 共用）
  tests/test_build.py  # 离线不变量测试（含 1 万局地图模拟）
  tests/test_stele*.py # B1/B2 碑文离线测试（引擎/语料/数据包接线）
  tests/test_stele_echo.py / test_echo_ingame.py  # B3 实词映射 / 三回响接线
  tests/test_verb_texts.py / test_verb_ingame.py  # B4 文本 / 动词层接线
  tests/test_confirm_ingame.py / test_flip_ingame.py / test_e2e_b5.py  # B5/B6 接线 / 翻面 / 实机证据校验
  tests/test_lint_corpus.py # B7 全量语料/分档/旧名/pack 扫描 270 PASS
  tests/test_c3_data.py # C3-1 内容层数据/注入/治疗归一化 116 PASS
  tests/test_c4_systems.py # C4 侧栏 HUD 与公共注册
  tests/test_c32_behavior.py # C3-2 行为/词缀/契约 296 PASS
  tests/test_c33_ranger.py # C3-3 游侠闭环 341 PASS
  tests/test_w1_codex.py # C4-W1 图鉴 924 PASS
  tests/test_c4_unlock.py # C4-W2 解锁树/祭坛/选职 260 PASS
  tests/test_c4_daily.py # C4-W3 每日/日晷 209 PASS
  tests/test_pack_static.py # P0-1 静态门禁（damage/tp/data/attribute 单实体）
  tests/test_e2e_v4.py # e2e_v4 离线单测 210 PASS
  tests/test_word_altar_ingame.py # B10 投词祭坛离线验收 453 PASS
  tests/test_presence_ingame.py # B9 存在型精英离线验收 239 PASS
  tests/test_gen_world.py # C2 九区 31 模板 / 三主题 / forceload 布局离线校验
  tests/test_e2e_b8.py  # B8 实机证据/报告/回归校验（--final 280 PASS）
  tests/e2e_rcon.py    # 真服务端 RCON 整局回归（含岔路/事件/商店）
  tests/e2e_v2.py      # 真服务端 RCON V2 场景回归
  tests/e2e_v3.py      # 真服务端 RCON V3 场景测试（岔路/事件/遗物/商店）
  tests/e2e_b2.py      # 真服务端 B2 碑林场景测试（刻碑/读碑/静默/重启）
  tests/evidence/      # 各版测试证据
  pack/                # 生成器输出（可直接丢进 datapacks/）
  dist/                # 发布包
```

---

V3 在三幕循环里插入岔路、12 个事件、8 件遗物与商店，让每局路线与资源分配都不再固定。V4 选择「世界化」：把整局游戏搬进会走、会推门、会读碑的 3D 地牢（[债与碑 · 碑林远征](../../docs/design/2026-12-28-vnext-concept.md)），**切片 12 已可试玩**（先看 [docs/versions/v4-slice.12.md](../../docs/versions/v4-slice.12.md)）：十间房走门 + 营地碑林 + 世界三回响 + 五动词 + 说词确认 + 里侧翻面 + 文本整肃 + 裂缝回廊 + 存在型精英 + 投词祭坛 + 卷三 C3 内容与游侠闭环（44 张秘卷 / 20 件遗物 / 20 场奇遇 / 10 条生效契约 / 8 种词缀含分裂·荆棘 / 33 种敌人行为 / 游侠 4 技能 + 猎印 + 箭矢 + 选职 / 60 条图鉴 / 8 节点觉醒树 + 两祭坛 / 每日深渊 + 日晷）+ C4 侧栏 HUD 14 行 + Boss 二/三阶段（65% / 35%）+ P0-1 修复与 failed-load 门禁。一局留下的痕迹会刻成碑、回响在下一局，而每间房还能被说「翻」到里侧，精英房里有一位等你在正确拍子安抚的存在，读碑掉下的字还能投进祭坛，让世界长出一寸桥、水或路；觉醒树与每日深渊让每局之间有积累与变化。切片 10 随包带入的卷三 C2 九区 31 模板与三主题仍离线就绪（`runtime_wired=false`，实机未验证）；**游侠 / 图鉴 / 祭坛 / 每日 / 选职 / P3 通关实机未验**；C5 美术与声场、C6 测试计划仅设计稿；之后是 C5/C6 实施、C2 运行时接入与卷四验收。完整路线见 [docs/versions/README.md](../../docs/versions/README.md)。
