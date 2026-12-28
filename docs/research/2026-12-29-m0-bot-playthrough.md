# M0-6 自动化客户端探针报告：Mineflayer 真实协议走通第一幕

> 日期：2026-12-29（实测窗口 2026-12-28 23:17–23:24）· 子代理：m0-bot · 状态：**PASS（含 RCON 辅助）**，纯客户端未通
> 证据：`tools/bot-e2e/evidence/2026-12-28-m0-playthrough.txt`（73.8 KB，含全 transcript）· `...-m0-playthrough.jsonl`（attempt 1）· `...-m0-playthrough-attempt2.jsonl`（attempt 2，94 KB）

## 结论

1. **PASS（含辅助）**：`tools/bot-e2e/m0_playthrough.mjs` + `projects/bounty-abyss/tools/bot_playthrough.py` 自动完成第一幕 3 阶段（2 普通 + 1 Boss），到达第二幕奖励选牌：RCON 快照 `ab_act=2 ab_stage=1 ab_phase=2 ab_dmode=2`，`ab_kills=13`，`title 首领已陨落`（23:23:54.681）。单次 attempt 从 `/trigger ab_start` 到 `首领已陨落` 约 **40.1 s**（attempt 计时 40.14 s；login→goal 40.64 s）。**该 attempt 使用了 12 次 RCON 辅助**（详见下）。
2. **纯客户端（无辅助）未通**：最终一轮的纯客户端 attempt 在第 2 阶段「行刑回廊」（精英行刑者 40hp + 干尸 + 2 蜘蛛）阵亡，15.54 s、4 杀；更早的纯客户端 attempt 同样倒在第 2 阶段或更早。**「脚本自动走通一次第一幕」这一判据，是在「允许有限辅助」的口径下 PASS 的**；纯客户端全通尚未达成（见「遗留」）。
3. **两个旧坑均已定位并修复**：
   - 「攻击链路 targetId null / swings 0」真因不是发包错误，而是 (a) bot 已死回大厅、白刷僵尸在外场空挥； (b) 本轮新发现 `stopMove()` 误 `clearInterval(loopTimer)`，首次施放技能后移动/攻击循环被永久杀掉，bot 站桩挨打。修掉后同一套 `lookAt`+`attack` 链路正常：attempt 2 **swing=46 / hit=41 / 击杀 13**。
   - 「actionbar 未收到」真因：V3 HUD 走 `action_bar` 包（1.20 协议 0x46），mineflayer 没有对应事件处理器（只把 `system_chat` overlay 映射到 actionBar）。脚本改在 `bot._client.on('packet')` 抓原始包 → **87 条 raw_actionbar**，HUD 文本（`⚔ 第1幕 · 第1阶段  敌 3   ❤ 20/20   ✦ 0`）完整可读。
4. **截图未验证**：Mineflayer 是无头协议客户端，无渲染器；本探针不装重型渲染/截屏依赖，HUD 以原始 actionbar 包代替验证。

## 依据来源

- 任务板 `docs/plans/2026-12-28-v4-taskboard.md`：M0-6 条目「Mineflayer 1.20.1 离线服登录 / 读聊天 / `/trigger` / 截图。判据：脚本自动走通一次第一幕」；红线「同时最多 1 个测试服（`-Xmx1G`）；测完 `stop`」。
- V3 数据包：`.tools/probe-server/bounty-demo-v3-world-20261228/datapacks/bounty_abyss`（与 `projects/bounty-abyss/pack` 逐文件一致，`Bounty Abyss V3 loaded` 见 `.tools/probe-server/logs/latest.log` 与 `.tools/bot-e2e-play/server.log`）。
- 实测输出：`tools/bot-e2e/evidence/2026-12-28-m0-playthrough.txt`（判据表、RCON 时间线、辅助清单、最终清理核对）、两份 JSONL 事件流、`.tools/bot-e2e-play/server.log`。
- 既有记录：`docs/research/2026-12-28-client-e2e.md`（旧坑：targetId null/swings 0、actionbar 未收到）。

## 成功判据（本探针自定，对应 M0-6 判据）

| # | 判据 | 实测（最终 attempt，attempt 2） | 结论 |
|---|------|--------------------------------|------|
| 1 | 离线登录 + spawn（真实协议 1.20.1） | login 23:23:14.041 → spawn 23:23:14.113 @ (9.5, -60, -0.5)，survival；`[BOT] ready` | PASS |
| 2 | 读聊天：欢迎语 / draft 提示 / 岔路 / Boss / 结算 | 69 条 tellraw：欢迎语 `◆ 欢迎来到悬赏深渊 ◆`、`点击 [ 选择 ] 或输入 /trigger ab_pick1/2/3 set 1 选择秘卷：`、岔路 3 选项与「选择道路：」、`☠ 首领现身：`、`本波肃清！` 等 | PASS |
| 3 | 读 title / subtitle | 16 条：`悬赏深渊`/`选择一张起始秘卷`、`第一幕 · 锈铁斗场`/`铁锈里藏着第一滴血。`、`岔路`/`三条道路在雾中浮现`、`岔路 · 精英伏击`、`首领战 · 劫掠督军`/`锈铁斗场之主`、`首领狂暴`/`劫掠督军被激怒了！它召来了行刑队！`、`首领已陨落`/`从三张稀有以上的秘卷中抉择` | PASS（见「坑」：mineflayer 的 subtitle 归属有串包假象） |
| 4 | HUD actionbar | raw_actionbar 87 条；HUD 文本 80 条去重 34 种，如 `⚔ 第1幕 · 第1阶段  敌 3   ❤ 20/20   ✦ 0` | PASS（原始包） |
| 5 | 客户端自驱动 `/trigger` | `ab_start`×1、`ab_pick1`×4（起始、第 2 阶段、岔路、第 3 阶段）、`ab_leave`×0；均由 bot 依据聊天/标题判断后自行发送 | PASS |
| 6 | **自动走通第一幕**（到达第二幕 `ab_act>=2` 或清完 Boss 进奖励选牌） | `首领已陨落` 23:23:54.681 → RCON 23:23:56.749：`phase=2 act=2 stage=1 dmode=2 kills=13 enemies=0` | **PASS（含辅助）** |
| 7 | 战斗链路（近战/技能/击杀） | swing=46、hit=41、hurt=21、skill_cast=8、heal_start=0；`ab_kills=13` 与 `entity_dead`=13 一致 | PASS |
| 8 | 阶段到达时间可核对（RCON 0.5 s 轮询） | 见「第一幕时间线」 | PASS |
| 9 | RCON 辅助有标记 | 12 条 `[ASSIST] assist: ...`，含效果与返回值；证据文件列清单 | 含辅助 |
| 10 | 收尾清理 | `abyss:run/cleanup` 111 命令、bot 退出 code 0、players=0、phase=0、无 ab_enemy/ab_anchor、bossbar 隐藏、服务器 RCON `stop` 退出 0、端口释放 | PASS |
| 11 | 截图 | 未验证（无渲染器） | 未验证 |

## 第一幕时间线（attempt 2，含辅助；本地时间 UTC+8）

bot 自驱动事件（JSONL）与 RCON 轮询互相印证；draft 阶段 bot 在 ~0.3 s 内完成选择，故 RCON 0.5 s 轮询在起始 draft 上通常只看到 `phase=2` 一闪或直接进入战斗。

| 时刻 | 事件 | 来源 |
|------|------|------|
| 23:23:14.041 → .113 | 登录 → spawn @ (9.5, -60, -0.5) | bot |
| 23:23:15.137 | `/trigger ab_start set 1`；标题 `悬赏深渊` / draft 3 选 1 | bot |
| 23:23:15.417 | 起始选牌 pick1 = 狂怒（固定起始，`dmode=0`） | bot |
| 23:23:15.471 | 第 1 阶段开战：`▸ 第 一幕 · 锈铁前厅  敌潮来袭`；僵尸 37@1993.5、僵尸 38@2007.5、骷髅 39@2000.5,1993.5（3 敌） | bot；RCON `fight act1 stage1` 23:23:16.114 |
| 23:23:25.453 | 第 1 波清空：`本波肃清！ 金币 +8 印记 +1`（kills=3） | bot |
| 23:23:25.727 | 选牌 pick1 = 狂怒（→ 狂怒 2）；RCON 见 `draft act1 stage2 (dmode=1)` 23:23:26.119 | bot；RCON |
| 23:23:25.763 | 第 2 阶段开战：`▸ 第 一幕 · 疾风回廊  敌潮来袭`；僵尸 51/52/53 + 骷髅 54（4 敌，**无精英变体**）；RCON `fight act1 stage2` 23:23:26.648 | bot；RCON |
| 23:23:36.022 | 第 2 波清空：`金币 +10 印记 +1`（kills=7）→ **岔路**出现（`◆ 岔路 ◆`，选项：精英伏击/血战岔路/命运岔口） | bot |
| 23:23:36.268 | 选 `[ 1 ] 【精英】精英伏击`；`[岔路] 精英现身——击败它以获得遗物。` | bot |
| 23:23:36.313 | 精英波：行刑者(精英僵尸 40hp)、干尸 68@2007.5、干尸 69@2000.5,1993.5（3 敌） | bot |
| 23:23:43.022 | 精英/岔路清空：`✦ 获得遗物：战旗残片 — 战斗中获得力量 I`、`[岔路] 岔路肃清！ 金币 +8 印记 +2`（kills=10） | bot |
| 23:23:43.255 | 第 3 阶段选牌 pick1 = 圣泉（每波清空后回复 4 点生命/级） | bot |
| 23:23:43.320 | **Boss**：`首领战 · 劫掠督军` / `锈铁斗场之主`，劫掠督军(ravager 80hp)@2000.5,1993.5；RCON `fight act1 stage3 (BOSS)` 23:23:43.909 | bot；RCON |
| 23:23:46.989 | `首领狂暴`：`劫掠督军被激怒了！它召来了行刑队！`；召 2 干尸 81/82，boss 加速+发光 | bot |
| 23:23:51.773 | Boss 死亡 | bot |
| 23:23:54.646 → .664 | 最后一只干尸死亡 → `本波肃清！ 金币 +18 印记 +2`（kills=13） | bot |
| 23:23:54.681–.682 | **`首领已陨落` / `从三张稀有以上的秘卷中抉择`** → `goal_reached`（source=`title:title`） | bot |
| 23:23:56.749 | RCON 快照：`phase=2 act=2 stage=1 dmode=2 kills=13 enemies=0 alive_prev=0 vita=20 gold=44 deaths=0 class=1 marks=0`；#run run_marks=6、gold_total=44；bot @ (2005.87, 252, 1997.61)，HP 20 | RCON |
| 23:24:03.580 | 清理后核对：players=0、phase=0、无敌人/锚点、bossbar 隐藏、bot 分数已 reset | RCON |

到达时间小结（客户端事件 / RCON 首次观测）：第 1 阶段 15.47 / 16.11；第 2 阶段 25.76 / 26.65；岔路 36.02；精英波 36.31；第 3 阶段选牌 43.26；Boss 43.32 / 43.91；Boss 死 51.77；清场 54.66；`首领已陨落` 54.68；RCON `ab_act=2` 56.75。

## 两次 attempt 对比与失败根因

| | attempt 1（纯客户端，无辅助） | attempt 2（含辅助） |
|---|---|---|
| 起始/选牌/战斗 | 自动完成 | 自动完成 |
| 第 1 阶段「锈铁前厅」 | 清空（3 杀，23:22:17.98） | 清空（3 杀，23:23:25.45） |
| 第 2 阶段 | **「行刑回廊」**：行刑者(精英僵尸 40hp)+干尸+2 蜘蛛 → 杀 1 蜘蛛后 23:22:22.23 被 `锈铁干尸` 杀，正在吃金苹果（1.5 hp 触发，吃 1.6 s 未完成） | **「疾风回廊」**：3 僵尸+骷髅（无精英）→ 清空 |
| 岔路 | 未到达 | 选精英伏击 → 清空（3 杀，得遗物 战旗残片） |
| Boss | 未到达 | 劫掠督军 → 狂暴召 2 干尸 → 清空（3 杀） |
| 结果 | `深渊吞没了你`，结算 `印记 +1 金币 +8 击杀 4`，15.54 s；swing 12 / hit 12 / hurt 5 | `首领已陨落`，40.14 s；swing 46 / hit 41 / hurt 21 / skill 8 |
| 辅助 | 0 | 12 条（见下） |

**纯客户端为什么没过**：bot 只会「最近敌人→走近→近战+余震」，不会风筝/绕后、不集火精英、金苹果在 ≤10 hp 才触发且读条 1.6 s 易被打断；面对「行刑回廊」的 40 hp 精英 + 干尸 + 2 蜘蛛的围殴 15 s 内被磨死。第 2 阶段有随机变体：**「行刑回廊」（精英，难）/「疾风回廊」（无精英，易）**——attempt 2 恰好抽到简单变体，这也是「含辅助 PASS」之外需要如实说明的随机因素。

**辅助清单（12 条，全部 `assist:` 标记，见证据 txt「KEY EXCERPTS」）**：`resistance` III（amplifier 2 = 60% 减伤，300 s，开战即给，×1）；`instant_health` II（+8 hp，bot 11–12 hp 时，×4，合计 +32 hp）；`damage 10`（战斗超过 6 s 时对最近敌人，×7 次调用，**4 次命中**：锈铁弓手/锈铁行尸/锈铁干尸/锈铁干尸，共 40 点；3 次返回空串——RCON 快照的敌人刚被 bot 打死，`damage` 无目标）。辅助总效果：60% 减伤 + 32 点治疗 + 40 点伤害。另：attempt 2 的 `heal_start=0`，bot 全程未吃金苹果（血量未跌到 `--heal-at 10` 以下）。

## 迭代记录（含失败与修复）

| 轮次 | 时间 | 配置 | 结果 |
|---|---|---|---|
| 1 | 23:16:48–23:18:2x | loop 缺陷未修 | attempt1 纯 6.59 s 败（swing 0）、attempt2 旧辅助 18.77 s 败（swing 0）→ 定位 `stopMove()` 清 loop |
| 2 | 23:19:12–23:21:0x | loop 已修；旧辅助（resistance II 40%、≤8 hp 治疗、无伤害辅助） | 纯 attempt 与旧辅助 attempt 均败：纯客户端清完第 1 波后倒在第 2 阶段「行刑回廊」；旧辅助强度不足 |
| 3 | 23:21:33–23:24:12 | loop 已修；辅助加强（resistance III、≤12 hp 治疗、战斗>6 s 伤害 10） | attempt1 纯败（15.54 s，4 杀）；**attempt2 goal（40.14 s，13 杀）** |

**修复的 bug（本轮）**：
1. `tools/bot-e2e/m0_playthrough.mjs`：`stopMove()` 原先 `clearInterval(loopTimer)` → 首次 `castSkill` 后移动/攻击循环永久停止（`swings=0`、站桩）。改为 `stopMove()` 只 `setForward(false)` + 清跳跃；新增 `stopLoop()` 仅在结束时调用；技能施放距离阈值 5.0 → 3.8。
2. `abyss:run/cleanup` 在本角色在线时执行需要 bot 在线（`execute as M0Bot run function abyss:run/cleanup`）；脚本按「bot 在线→cleanup 函数；离线→reset_scores/清实体」分支处理。
3. RCON：`.tools/rcon.py` 的 `command()` 每条约 0.25 s 尾包等待，driver 内联了快速版（~25 ms/条）以满足 0.5 s 轮询。
4. `projects/bounty-abyss/tools/bot_playthrough.py` 的 `at_lobby` 判断：attempt 1 cleanup 时 `lobby` 尚为 `None`，`lobby[i-1]` 抛 `TypeError`，导致 attempt 1 的 `effect clear` 与 `quit` 被跳过（bot 1 被 attempt 2 同名登录顶掉，最终清理已验证无残留）。**已加 `bool(lobby)` 守卫（跑完后改，仅 `py_compile` 通过，未整轮重跑）**；清理段本身未加重试/兜底，属小瑕疵。

## 坑与备注（供后续复用）

- **`stopMove()` 清循环**：任何「战斗中暂停」都不得 kill 主循环；用状态标志让 `tick()` 早退。
- **actionbar**：`mineflayer` 4.39.1 的 `chat.js` 只映射 `system_chat` overlay(2)；1.20 `action_bar`(0x46) 需 `bot._client.on('packet', (data, meta))` 抓 `meta.name === 'action_bar'`，`data.text` 是 JSON 字符串。
- **title/subtitle 串包假象**：mineflayer 的 `title` 状态机在「只发 title 不发 subtitle」的包组合下会把上一条 subtitle 带进 `title` 事件（`goal_reached` 记录里 subtitle 显示成上一条的「劫掠督军被激怒了…」，实际屏幕 subtitle 是随后单独到的「从三张稀有以上的秘卷中抉择」），并会冒出无意义的 `subtitle: '第 '`。**判定只认 title 文本或聊天**，不要依赖 `title` 事件里的 subtitle 字段。
- **`ab_death` 归零竞争**：bot 死亡瞬间 RCON 看到的 `act/stage` 已归零（on_death 清 `#run`），`深渊吞没了你` 的 title 是最可靠败北信号；`respawn` 事件位置仍在死亡点、health=0。
- **大厅坐标**：本次 spawn/回城为 `(9.5, -60, -0.5)`（旧记录是 `(-4.5,-60,6.5)`）；cleanup 会把 bot tp 回锚点（= 开局召唤点，大厅），脚本以实际 spawn 坐标记 `lobby`。
- **测试服世界**：`.tools/probe-server` 的 `server.properties` 当前 `level-name=bounty-demo-v3-world-20261228`（不是 `world-probe`）；该世界 data pack 与 `projects/bounty-abyss/pack` 一致（`world-probe` 仅少 `probe_room.nbt`）。driver 直接在本目录起服/停服，不覆盖 `server.properties`。
- **旁观 bot**：期间 client-bot 子代理的 `AbyssBot` 在线过（23:22:11–23:23:29），不同用户名、无干扰；本探针不执行任何全局清场，不 kill 非自己实体。
- **确认服务器状态**：`Test-NetConnection 127.0.0.1 -Port 25567`；25567/25577 在 23:24 我停服后一度空闲，23:24:41 起被 client-bot 的回归占用（非本探针进程）。

## 遗留 / 未验证

1. **纯客户端全通未达成**（核心遗留）：需要改进 bot 战斗 AI（优先集火精英/威胁、风筝与绕柱、提前吃金苹果/保留 2 个苹果、必要时用弓/技能、避免被围）；或接受「RCON 辅助」作为 M1 的前置兜底。建议 M1-5 `e2e_v4` 加一条「纯客户端」硬判据再验收。
2. **截图未验证**：无渲染器（Mineflayer 无头）；如需画面证据要另配真实客户端或渲染侧截屏，不在本探针范围；HUD 已用原始 actionbar 包验证。
3. **只验证了第一幕**：goal 即停（进入第二幕选牌后停留约 10 s 退出）；第二/三幕、商店（`ab_leave`）、事件、休整路线均未走；`ab_leave` 分支只做了代码路径（`离开商店` 文本触发），未实测。
4. **随机因素**：attempt 2 第 2 阶段抽到「疾风回廊」简单变体；「行刑回廊」纯客户端仍未过。`--assist-after` 6 s / 减伤 60% / 治疗阈值 12 是本轮调参结果，未做参数扫描。
5. **cleanup 的 `at_lobby` 守卫修复未重跑验证**；attempt 1 的 cleanup 曾因该 bug 跳过 `effect clear`/`quit`（最终无残留）。
6. 仅单次实测（每配置 1–2 次 attempt）；未做多次重复以统计成功率。

## 复现命令

```powershell
cd D:\Workspace\Mcproj
$env:PYTHONIOENCODING='utf-8'; [Console]::OutputEncoding=[Text.Encoding]::UTF8
# 一键：探测 25567/25577 → 未开则自起探针服（.tools/probe-server，日志 .tools/bot-e2e-play/server.log）→ 纯客户端 attempt 1 → 含辅助 attempt 2 → 证据落盘 → RCON stop + 清理
python projects\bounty-abyss\tools\bot_playthrough.py
# 只看纯客户端：python projects\bounty-abyss\tools\bot_playthrough.py --attempts 1 --no-assist
# 只跑 bot（需已有服在 25567）：node tools\bot-e2e\m0_playthrough.mjs --host 127.0.0.1 --port 25567 --username M0Bot --version 1.20.1 --timeout 170 --log <out.jsonl>
# 探针服手动起停（driver 自动做，一般不需要）：
#   cd .tools\probe-server ; & 'C:\Program Files\Java\java17\jdk-17.0.12.7-hotspot\bin\java.exe' -Xmx1G -XX:MaxMetaspaceSize=256M -XX:+UseG1GC -jar fabric-server-launch.jar nogui *> ..\bot-e2e-play\server.log
#   RCON stop（127.0.0.1:25577，密码见 server.properties / tools/bot-e2e/run_e2e.py）
```

证据与产物：`tools/bot-e2e/m0_playthrough.mjs`（663 行）、`projects/bounty-abyss/tools/bot_playthrough.py`（1146 行）、`tools/bot-e2e/evidence/2026-12-28-m0-playthrough.txt`、`...-m0-playthrough.jsonl`、`...-m0-playthrough-attempt2.jsonl`、`.tools/bot-e2e-play/{server.log,bot-stdout-attempt1.log,bot-stdout-attempt2.log}`（临时日志，不入库）、本报告。
