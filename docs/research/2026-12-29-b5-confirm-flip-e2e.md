# B5 确认协议 + B6 里侧翻面 实机 E2E 报告

> 日期：2026-12-29 · 状态：**实跑通过，105 PASS / 0 FAIL** · 驱动 `projects/bounty-abyss/tools/e2e_b5.py` · bot `tools/bot-e2e/b4_verb_bot.mjs` · 离线单测 `projects/bounty-abyss/tests/test_e2e_b5.py`
> 证据：`projects/bounty-abyss/tests/evidence/b5-e2e-{playthrough.txt,rcon.jsonl,bot.jsonl,server.log}`
> 覆盖：B5 确认协议（说词只记不确认 → 站「等」滑石 50 tick 触发翻面；额度 2；词按房保留（同一局内，收局/开局清空）、翻面跨局保留（收局不清方块，下一局开局重放模板复位））＋ B6 里侧翻面（9 房三类：视觉 / 灯光 / 方块替换；翻面浮字与额外 aqua 句；保护格不被翻动）

## 1. 环境与方法

### 1.1 依据来源与成功判据

- **依据来源**：`game.json` 的 `confirm` / `flip` 块；`tools/confirm_words.json`（9 词 × 9 簇 × 12 词 = 108）；`tools/flip_texts.json`（9 房 × 2 行模板，恰一行含 `{word}`）；`tools/confirm_ingame.py`、`tools/flip_ingame.py`；`pack/data/abyss/functions/confirm/*`（23 文件）、`flip/*`（90 文件）；`docs/research/2026-12-29-b5-world-survey.md`（世界勘察与保护格）；`docs/research/2026-12-29-b4-verb.md`（五动词与滑石触面）。
- **成功判据**：① `python tools/e2e_b5.py` 退出码 0，`b5-e2e-playthrough.txt` 105 项全 PASS；② 证据四件套齐全可解析、`server.log` 无加载/执行错误且正常启停、`/reload` 重载成功；③ 回归 `e2e_b2.py` 91 PASS、`e2e_b3.py` 106 PASS、`e2e_b4.py` 89 PASS、`gen_world.py --check` 10/10、`test_e2e_b5.py --final` 全绿；④ 结束探针服停止、无残留 java、main pack 恢复。
- **不判**：音效/浮字观感（资源包与客户端渲染，协议层只判 `playsound` 指令与文本 NBT）；真人鼠标右键、真人踩滑石、多人（单玩家全局档案）；B1 双读法人工抽样。

### 1.2 环境

- 主机/工作树：Windows，`D:\Workspace\Mcproj` 主树；项目根 `projects/bounty-abyss`；build 快照 **857 函数 / 75 谓词 / 983 生成文件**（生成器计数；另含 10 个 `.nbt` 房间结构，pack 盘上 993 文件；B5/B6 新增 confirm 23 + flip 90 函数、`ab_confirm` 档案、`ab_word` 触发器、HUD 第 8 行「里侧 x/2」）。
- 探针服：`.tools/probe-server`（Fabric 1.20.1 + Carpet），端口 `25567` / RCON `25577`，world `world-probe`（`bounty-demo-v3-world-20261228`），`-Xmx1G`；同一时间只跑 1 个测试服；起跑前确认无其他 java。
- bot：mineflayer 4.39.1（`tools/bot-e2e/node_modules`），离线账号 `FlipB5Bot`，脚本 `tools/bot-e2e/b4_verb_bot.mjs`（stdin：`chat/use/entities/quit/exit`；JSONL 事件：`login/spawn/message/chat/chat_sent/title/subtitle/actionbar/entity/use/end/kicked`）。
- 实跑时刻/门禁：2026-12-29 **10:24 → 10:27**（约 3 分钟；run1 10:24:06 → run2 10:25:24 → run3 10:26:06）；起跑前无其他 java（`Get-Process java` 空），端口空闲；内存 >10 GB。
- 复现：`cd projects/bounty-abyss; $env:PYTHONIOENCODING='utf-8'; python tools/e2e_b5.py`；离线校验 `python tests/test_e2e_b5.py --final`。

### 1.3 方法与口径

- **真实玩家路径**：bot 登录后以 `/trigger ab_start set 1` 开局（`run/start` → `ab_phase=2`）；「说词」用真实聊天栏命令 `/trigger ab_word set 6`（B5 的输入通道）；「等」= bot `tp` 站上 2×2 滑石中心，走自然 tick（50 tick 首触 / 80 tick 重复 / 离位清零）；「已翻面」等状态用 RCON `scoreboard players get`、`execute if block`、`data get entity`、实体/方块计数判定。
- **翻面落格**：E2E 不只看分数，逐房核对 **方块真实变化**——全查类（改 ≤25 格：combat_a 16 / fork 25 / elite 8 / rest 10 / shop 2 / boss 2 格）与采样类（entrance 133、combat_b 1127、event 49 各取 24 格固定采样），并要求 8 个保护格（4 触石 + 4 滑石）原样未动。
- **浮字**：`ab_flip_txt` 共 166 行（9 房 × 2 base × 9 词 = 162 + 额外 aqua 4 行），按 `ab_flip_{room}` / `ab_flip_w{w}` / `_l1` `_l2` / `_x{n}_{m}` 标签、文本、颜色（gold+yellow / aqua）、坐标与 `Pos` 逐条核对。
- **确认无反馈**：说词成功时 `msgs=[]`（无 tellraw）；越界词 10 → 恰好一条「没听清」；局外 → 恰好一条「不是说话的时候」；依据 `gamerule sendCommandFeedback false` 抑制 `/trigger` 自带反馈。
- **清场与复位**：`world/setup` 按 tag 清旧 48 interaction / 45 标签 / 浮字，再重放 9 房模板与触石/滑石；`run/start` 顺序 `world/setup → reset_scores → verb/reset → confirm/reset → echo/apply`；`confirm/reset` 清 9×(cw,fl)+c_cnt 并杀 `ab_flip_txt`（**不清方块**——收局不动世界，故翻面保留到下一局，直到下局 `world/setup` 重放模板）；`/reload` 只跑 `load`（archive 的 cw/fl/c_cnt 保留）。

## 2. 覆盖组设计

| 组 | 验收点 | 路径 / 方法 | 关键断言（期望） |
|---|---|---|---|
| A 初始/清场（6） | 词表/翻面配置自洽；清场后实体、分数、基线、保护格 | 读 `validate_config`；全局扫；`world/setup` 后逐格核 | 9 词=灯门影火石水字风归；9 簇×12；额度 2；9 房 kind∈{visual,light,block}、改动格数 133/16/1127/25/8/10/49/2/2；清场 48 interaction / 45 标签 / 0 动词浮字 / 0 翻面浮字 / 0 碑文；c_cnt=0、9×(cw,fl)=0、phase=0、room=0；72 处保护格（9 房 × 8）全就位 |
| B 确认协议（5） | 局外说词；房内说词只记不确认；越界词；/reload；50 tick 翻面 | `/trigger ab_word`；`/reload`；站入口滑石 | B0 局外 → 只一条「不是说话的时候」，不记词不翻面；B1 房内说 6 → `#cw1=6`、`msgs=[]`、`fl1=0`、HUD 仍 0/2+已触 0/5；B2 说 10 → 一条「没听清」，cw 不变；B3 `/reload` 后 `confirm/hint` 可调、cw1=6、phase=2、room=1、48/45 不变；B4 50 tick → `fl1=1`、`c_cnt=1`、`cw1=0`、浮字 2、HUD 里侧 1/2 + 已触 1/5 |
| C 九房翻面（27） | 每房「浮字 / 落格 / 保护」三查 | 站该房滑石 50 tick；全查/采样落格；保护格 | 浮字：base 2 行（gold+yellow）+ 额外 aqua（fork 1 / shop 2 / boss 1）+ 坐标 + `_l1/_l2` tag；落格：entrance 133 格金→铜绿、combat_a 8 檐灯→soul_lantern+8 菌光→海晶、combat_b 四族黑石→四族深板岩+回写触石、fork 21 金→铜绿+4 海晶→荧石、elite 8 地面灯灭、rest 4 营火→魂火+6 檐灯→魂灯、event 49 祭坛→黑石/鎏金/錾制、shop 2 旗互换、boss 2 红幡→白幡；保护：4 触石 + 4 滑石不动 |
| D 多房语义（17） | 已翻不重翻（4.6s）；每房词独立；满 2 间额度挡；改口以最后词为准；进房落点在滑石；保留词翻面；商店即说；王座 | 多局编排：进房 → 说词 → 站/等 → 检查后 abandon 换局 | D1 已翻后再站 4.6s 不重翻、不重发浮字；D2–D7：岔路/战斗房 A/B/休整/精英/事件/商店/王座 的「说词只记 → 站等翻 → 别房词不串」；D3 满 2 间（c_cnt=2）后第三间说 2 只记词，站 3.4s 不翻（fl2=0、c_cnt 仍 2）；D4a 休整进房即说 4 再改口 9 → 以「归」翻面；D4c/D5b/D5c 相邻房各记词、分别翻、回 A 用保留词翻 A；D6c 进商店立即说 8、50 tick 前登记 → 翻 |
| E 六局编排（43） | 逐局基线/开局提示/HUD/新局清空；收局不清方块；末局局外说词 | 每局：开局 → 核基线/提示/HUD → 清空 → 翻面 → abandon → 核保留 → 下一局 | 每局 `E*e`：9 房基线全回（含被翻房）；`E*b` 开局提示含「它不答话」；`E*c` HUD 里侧 0/2 + 已触 0/5；`E*d` 新局清空（cw/fl/c_cnt=0）；`E*f` abandon 清场；`E*g` 收局不重置方块（上局翻面保留到下一局，直到下局 `world/setup`）；E11 六局结束局外说 6 仍只「不是说话的时候」 |
| G 日志（2） | 运行期无加载/执行错误；证据体量 | 扫 `server.log`；计数 | 0 坏行（`Failed to execute`/`Unknown function`/`Failed to load`/`parse error` 等）；rcon ≥600 条、bot ≥30 事件 |
| 其他（5） | 部署/启动/banner/bot/停服 | 脚本自动 | 部署 983 文件、`Done (` 出现、banner 出现、bot spawn、干净停服且端口释放 |

**六局编排（E 组）**：局 1 入口「等→水」+ 岔路「等→石」（战斗房 A 说 2 等 3.4s 被额度挡）；局 2 休整 4→改口 9→归 + 精英说 1 等→灯；局 3 战斗房 A 说 2 / B 说 5 → B 翻 → 回 A 用保留词翻；局 4 事件说 7 等→字 + 商店即说 8 等→风；局 5 王座说 9 等→归；局 6 九房基线复原后 abandon，再局外说词。

## 3. 判据 → 实测

| 判据 | 实测 | 结论 |
|---|---|---|
| `e2e_b5.py` 退出码 0 / 105 项全 PASS | `RESULT: 105 PASS / 0 FAIL / 105 (exit=0)`；playthrough 表 105 行 PASS（A 6 / B 5 / C 27 / D 17 / E 43 / G 2 / 其他 5） | PASS |
| 确认协议：说词不确认、不翻面 | B1/B0/B2 实测 `msgs=[]`、cw=6、fl=0；局外/越界各恰好 1 条提示；E11 复验 | PASS |
| 翻面触发与额度 | B4 50 tick 翻入口；D3 满 2 间时第三间站 3.4s 不翻（c_cnt=2、fl2=0）；D1 已翻站 4.6s 不重翻 | PASS |
| 9 房翻面落格真实生效 | 全查 25/25（fork）、10/10（rest）、8/8（elite）、16/16（combat_a）、2/2（shop）、2/2（boss）；采样 24/133（entrance）、24/1127（combat_b）、24/49（event）；保护 9×8 格全原位 | PASS |
| 翻面浮字（166 行） | C 组逐房核对：18 条 base（金/黄、坐标、`_l1/_l2`）+ 4 条额外 aqua；`ab_flip_txt` 实計 166；B4/E 组「不重发」通过 | PASS |
| 收局不清方块 / 新局回基线 | E1g–E5g 翻面保留；E2e–E6e 九房基线全回；E1f–E6f abandon 清场 | PASS |
| `/reload` 重载与保留 | B3：reload 后 `confirm/hint` 可调、cw1=6、phase=2、48/45 不变；server.log `Reloading` 1 次且无错 | PASS |
| 服务端日志无错 | `b5-e2e-server.log` 2377 行；坏行 0；`Done (`、`Stopping`×2、`Reloading`×1；`abyss` 数据包加载 | PASS |
| 证据完整 | playthrough 147 行/17.9 KB、rcon 3002 行/489.6 KB、bot 857 行/119.8 KB、server.log 2377 行/182.1 KB | PASS |
| 干净停服 | 探针服停止、端口释放；main pack 已部署回探针服 | PASS |
| `test_e2e_b5.py --final` | 见 §6（离线最终数字） | PASS |

**口径说明**：① `ab_word` 触发值 1..9 对应九词（灯门影火石水字风归），房间由当前 `#run ab_room` 决定，词按下标与房间一一对应（1=灯…9=归，各房同一套词表、仅翻面文案用该房的「词」）；② 休整房/商店的 `room/enter` 落点正在滑石上，D4a 进房连发 4→9 两词（50 tick 前以「归」翻面，改口语义）、D6c 进商店立即说 8；若机器更慢导致 50 tick 先到，会表现为 D4a/D6c FAIL 而非误过；③ 说词后「无任何消息」的前提是 `sendCommandFeedback false`，如实测所示 `/trigger` 自身无反馈，而 tellraw 的 bad_word/outside/hint 不受影响。

## 4. 未验证项、边界、失败与修正

**未验证**
- 真人观感：翻面浮字（位置/字号/遮挡）、额外 aqua 句、音效（`beacon.power_select` 实际听感）、HUD 第 8 行「里侧 x/2」像素级渲染、下界合金/铜绿等材质观感；协议层只判指令/文本/NBT。
- 真人客户端路径：真人鼠标右键触石（协议层已由 mineflayer 右键 D3 验证）、真人踩滑石、真人聊天栏输入 `/trigger ab_word`；B1 双读法人工抽样。
- 多人：`ab_confirm`/`ab_vflag`/`#run` 均为全局单份档案，非每玩家独立；同服多玩家未验证。
- 性能：翻面 fill 1127 格（combat_b）与 133 格（entrance）在探针服无卡顿观测；未做帧率/服务器 MSPT 压测。
- 移动端/手柄/触屏输入未验证；聊天栏输入 `/trigger ab_word set N` 对长命令的客户端补全未验证。

**失败与修正（实跑中发现并修）**
1. **休整房营火状态不匹配**（首跑 99 PASS / 6 FAIL）：模板 `rest` 的营火是 `campfire[lit=true,signal_fire=true]`，而 `flip` 配置最初把 `soul_campfire` 写成仅 `[lit=true]`，A4/E2e/E3e/E6e/C6b/E2g 6 项失败；修：`flip_ingame` 按模板状态表校验/生成 `soul_campfire[lit=true,signal_fire=true]`（并把 `soul_campfire` 加入 `gen_world` 允许块与光源表），重跑 105/0。
2. **`e2e_b4` 回归失败（32 FAIL）**：上局以「未竟」结束未 abandon，玩家数据残留 `ab_owner` 标签 → 下局 `/trigger ab_start` 被 `lobby/start_request` 拒绝（「你已在悬赏深渊中…」）；修：`e2e_b4.reset_verb_env` 增加 `tag @a remove ab_owner`，并重跑 `e2e_b4` 恢复 89/0。
3. **`e2e_b5.py` 自身两处**：E6 局基线计数与六局编排时序；D4a/D6c 的 50 tick 窗口按「进房即说」设计（见口径②）；均已按设计固定。
4. **B5/B6 开发期（离线/探针发现，已修）**：`flip_texts.json` 首行 `{word}` 仅部分房在首行（fork/shop/boss 在第二行）→ 断言改为「恰有一行含 `{word}`」；`confirm` 词表两处越界地名词（进出口/暗影处 → 门廊/暗角）修正；战斗房 B 自说词翻面需要 `enable ab_word`；`run/cleanup` 补 `confirm/reset`；HUD 第 8 行 holder 用 `§8里侧§f{c}§8/2`（无空格名）。

**边界**：① 翻面只在 `#run ab_phase 2..6`（局内）可触发；局外说词只提示不记词；② 玩家站滑石 50 tick 首触、之后每 80 tick 短句不重翻；已翻房再站不重翻（D1）；③ 额度 2 按 `#c_cnt` 全局计，跨房生效；④ 每局 `world/setup` 重放模板把上局翻面复原，收局不清方块（因此局间可观察保留）；⑤ 六局编排 kill 掉 bot 重连在同一账号上（离线模式 uuid 固定），词/额度在局内保留、局间清空。

## 5. 证据路径

- `projects/bounty-abyss/tests/evidence/b5-e2e-playthrough.txt`（147 行：A–G 六组 + 其他；105 项判据→结果 + 口径/备注/清理；尾部 `RESULT: 105 PASS / 0 FAIL / 105`）
- `projects/bounty-abyss/tests/evidence/b5-e2e-rcon.jsonl`（3002 行，RCON 命令+响应；含 `world/setup`、`room/enter`、`trigger ab_word` 覆写、`data get entity … Pos`）
- `projects/bounty-abyss/tests/evidence/b5-e2e-bot.jsonl`（857 行，mineflayer 事件流；含 `chat_sent`、`message`、`title`「已离开深渊」、`spawn`/`login`）
- `projects/bounty-abyss/tests/evidence/b5-e2e-server.log`（2377 行，探针服日志；`Done (`、`Reloading`、`Stopping`，0 坏行）
- 复现：`python tools/e2e_b5.py`（全会话）；静态契约：`python tests/test_e2e_b5.py --final`。

## 6. 回归

- 实机（同一 pack 上）：`e2e_b2=91 PASS / 0 FAIL`（10:14 重跑绿）；`e2e_b3=106 PASS / 0 FAIL`（10:16 重跑绿）；`e2e_b4=89 PASS / 0 FAIL`（10:21 重跑绿）；`e2e_b5=105 PASS / 0 FAIL`（本次）。
- 离线：`gen_world --check` **10/10**；`test_build` 857 函数 / 75 谓词 / 983 文件；`test_confirm_ingame` 183；`test_flip_ingame` 101；`test_verb_ingame` 118；`test_stele_ingame` 456；`test_echo_ingame` 149；`test_stele` 282；`test_verb_texts` 2104/2104；`test_stele_pool` 9/9；`test_e2e_b4 --final` 178；`test_e2e_v4` PASS；`test_slice` 待切片 5 重打后复核。
- 回归摘要已写入 playthrough：「e2e_b2=91 …；e2e_b3=106 …；e2e_b4=89 …；gen_world --check 10/10；离线 …」。

## 7. 改动范围、自评与限制

- **改动**：产品代码 = `build.py`（confirm/flip 接线、`ab_confirm`/`ab_word`、`run/start` 顺序、`cleanup`、HUD 第 8 行、help、load 初始化）、`gen_world.py`（`soul_campfire` 加入允许块/光源表）、`game.json`（`confirm`/`flip` 块）；新增 `tools/confirm_ingame.py`、`tools/flip_ingame.py`、`tools/confirm_words.json`、`tools/flip_texts.json`。测试/证据 = `tools/e2e_b5.py`、`tests/test_e2e_b5.py`、`tests/test_confirm_ingame.py`、`tests/test_flip_ingame.py`、`tests/evidence/b5-e2e-*`。文档 = 本报告、`v4-slice.5.md`、README/任务板/daily。
- **自评**：B5/B6 在「真实协议栈 + 真实方块/实体/聊天栏」层面闭环：确认不反馈、翻面触发与额度、9 房落格/浮字/保护、收局保留与下局复位、`/reload` 保留全部有实测判据；105 项全部 PASS、6 局编排覆盖 9 房全部翻面与额度/保留语义。局限：表现层（声音/观感/字体/HUD 渲染）与真人输入路径未验；多人单份档案；翻面 fill 的性能未压测；机器人计时依赖 50 tick 窗口（慢机可能显现 D4a/D6c 敏感）。
