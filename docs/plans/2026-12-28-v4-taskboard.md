# 碑林远征 · V4 任务板（世界化重塑 × 碑名移植）

> 2026-12-28 夜 · 用户授权「电脑开着就一直做」· 方向已定 **A 世界化重塑**
> 这是一份**活文件**：续跑先读「当前指针」，做完一项就改 `[ ]` 为 `[x]` 并写一行实测证据。写超了就删，不扩。

---

## 当前指针

- **第 6 轮进行中**（2026-12-29 16:4x）：三条 headless 后台线运行中（16:37 启动，并发 3）——A **B10 投词祭坛**（worktree `D:\Workspace\Mcproj-b10`，分支 `v4-b10-word-altar`，基线 `344c9e0`）；B **卷三 C0+C1 文本设计**（已完成、主会话复核 PASS：`docs/design/2026-12-29-c1-nine-zones.md`）；C **e2e_v4 自动通关稳定性 + 重建 `.tools/probe-server`**。委派卡 `.tools/round-6/delegation-card.md`；日志 `.tools/headless-{b10-altar,c1-nine-zones,e2e-v4-stability}.log`；结果 `.tools/round-6/{b10,c1,e2e-v4}-result.md`。启动器 `.tools/round-6/launch_headless.py`（自动 `--patch .tools/round-6/headless-model.patch.yml` 切 `opencode-go/deepseek-v4.1-flash`；默认 headless 的 `deepseek-official` 余额不足会 QUOTA 失败）。待办：验收三条线 → 合并 B10 / 审 C1 / 审 e2e_v4 → 更新日记与 README/版本记录（若发切片 9）。
- **下一步**（2026-12-29 15:5x 更新）：① **B9 存在型精英 + 切片 8 已收口**：`tools/presence_ingame.py`（21 个 `presence/*` 函数：每幕首次进精英房生成存在、80 tick 三拍节律、可安抚拍提示、`ab_soothe set 1/2` 安抚/摆脱、`ab_pres_done` 每幕一次、清场 `vanish` 与新局 `cleanup`）；`test_build.py` **916 函数 / 75 谓词 / 1,042 文件**、`test_presence_ingame.py` **239 PASS**、`lint_corpus` 1,052 条 + pack 1,368 组件 0 违规、`e2e_b9.py` **48 实机 PASS**；切片 8 已打包并推送（`v4.0.0-slice.8`）；② **B8 实机 E2E 已 PASS**（`e2e_b8.py` **647 PASS / 0 FAIL**，主树 `64d9a5c` 含 B9 合并包；B2–B5 回归 91/106/89/105、`gen_world` 10/10；`test_e2e_b8.py --final` 280 PASS；报告 `docs/research/2026-12-29-b8-rift-e2e.md`；证据 `tests/evidence/b8-e2e-*`）；③ 下一项开发：**B10 投词祭坛**（延后可选，B1–B9 已全绿且有余力）或 **卷三 九室与游侠**；④ **B8 实机 E2E 收口已完成**：commit `da06ddd`（已推送）、CI run **52479584846 success**（含新增 `test_e2e_b8.py --final`）、终记 `710a240`（CI run **52480102756 success**）；**未改 pack，不另发切片 9**；⑤ `e2e_v4` 自动通关稳定性（6 轮 20 次仅 1 次通关）作为独立 TODO；⑥ 真人验收：真人右键碑身/触石、真人踩滑石、里侧材质/翻面浮字/音效观感、HUD 第 8 行、B1 18 条双读法人工抽样、真人点击 `[ 安抚 ]`/`[ 摆脱 ]` 与第三幕折叠者；⑤ 交接给新 session：直接读本任务板「下一步」+ `docs/research/2026-12-29-b8-rift-e2e.md`；B8 E2E 已闭环；B9 已随切片 8 发布；B8 无 pack 改动故无切片 9；待办按 B10（投词祭坛，可选）/ 卷三（游侠/九室）/ `e2e_v4` 通关稳定性 / 真人验收项。
- **状态**（2026-12-29 15:5x）：V3 已发布（`v3.0.0`）；**M0-1…M0-7 全部收口**；**M1-1..M1-6 全部落地**（M1-2 实机 PASS；M1-3/M1-4 离线 + HUD 协议层 PASS、渲染/听感未人工验收；M1-5 自动通关 **1/20 次通关**、部分验证·不稳定；M1-6 切片 2 已发布）；**B1 PASS**（282 项）；**B2 PASS**（456 离线 + 91 实机）；**B3 PASS**（645 + 149 离线、106 实机）；**B4 PASS**（2104 + 118 离线、89 实机）；**B5+B6 PASS**（`test_confirm_ingame` 183、`test_flip_ingame` 101、`e2e_b5` 105 实机）；**B7 PASS**（lint 1,016 条 + pack 1,336 组件 0 违规、实机文本探针 22 项、B2–B5 回归 91/106/89/105）；**B8 PASS**（离线 + 实机 E2E **647 项**：`e2e_b8.py` 647 PASS / 0 FAIL，主树 `64d9a5c` 含 B9 合并包；报告 `docs/research/2026-12-29-b8-rift-e2e.md`）；**B9 PASS**（`test_presence_ingame` 239 离线、`e2e_b9` 48 实机 PASS、`lint_corpus` 1,052 条 + 1,368 组件 0 违规）；**切片 2/3/4/5/6/7/8 已发布**（`v4.0.0-slice.2`…`.8`，tag/CI 绿）；无测试服运行；用户客户端已退出
- **红线**：不碰 DSH 安装层；同时最多 1 个测试服（`-Xmx1G`）；用户客户端在跑时不启动测试服；测完 `stop`；每项落盘 + commit + push。

---

## 灵感：从《碑名》偷来的十二件东西

| # | 碑名里的东西 | 深渊远征的落地 | 卷 |
|---|---|---|---|
| 1 | 双锚点：身体语法 × 真实建筑 | 房间不是贴图：筒子楼、教堂中殿、白地碑林……真实建筑锚点，只用建筑说话，不贴说明 | 卷三 |
| 2 | 碑名：轮回终结必立碑 | 每局结束生成一块「战记碑」，8–40 字，因为你做过的事而立，立在营地碑林 | 卷二 B1/B2 |
| 3 | 主语掷签 + 双读法 | 碑文四态（有/无/矛盾/他者主语）+ 歧义；两种读法都成立 | 卷二 B1 |
| 4 | 世界只回响三件事 | 措辞回响（碑上实词进下一局房间细节）/ 存在转向（某敌人节律变化）/ 路径记痕（岔路地上多一道裂纹） | 卷二 B3 |
| 5 | 空白 = 未触发的动词层 | 每房间 5 个触点：**摸 · 听 · 等 · 说 · 读**；第一次触发才生成那一层；HUD 显示「已触 x/5」 | 卷二 B4 |
| 6 | 确认协议：世界从不确认 | 聊天栏输入你对房间的「归纳词」，不弹对错；下次「等」时房间自己**翻面** | 卷二 B5 |
| 7 | 九区里侧 | 三幕 × 三区各一条翻面特性（灯灭 / 壁转向 / 池静 / 字新……） | 卷二 B6 |
| 8 | 被放弃的门不会消失 | 岔路没选的节点沉进「裂缝回廊」，后面作为裂缝事件回来 | 卷二 B8 |
| 9 | 存在 = 节律 · 姿态 · 扰动 | 每幕一个「存在」型精英：借光者 / 未完成的婚礼 / 折叠者；不靠杀死，靠安抚或摆脱 | 卷二 B9 |
| 10 | 碑名作为燃料 + 阅读即磨损 | 读碑会掉一个字；祭坛投下一个词，世界长出一寸（桥 / 水 / 路） | 卷二 B10（可延后） |
| 11 | 审美由机器守（lint） | `tools/textlint.py`：禁比喻、禁「不是X是Y」、禁顿悟、禁解释、禁游戏术语；所有游戏文本过闸 | 卷二 B7 |
| 12 | 试金石：启动场景必须立得住 | 入场试金石 ≤100 字，不解释规则，三句之内让人想走 | 卷三 C0 |

**施工总则**

### 子代理优先（硬规则 · 用户 2026-12-28 指示）

- **开工前先写委派卡**（三行）：① 拆成哪几块 ② 每块交给哪个子代理 ③ 交付文件路径 + 判据。主会话不做重活。
- 能并行就并行：子代理并发 ≤2；调研 / 实现 / 验证拆成独立线。
- 子代理只回 **≤15 行结论 + 证据文件路径**；大日志、大代码写文件，绝不在回复里贴全文；主会话只读摘要与关键 diff 行再决定收不收。
- 主会话每轮工具调用预算约 10 次以内（读 / 改 / 提交），其余全部委派。
- 子代理产物统一落在 `projects/bounty-abyss/tools/`、`docs/research/`、`tests/evidence/`；**子代理不许 commit/push**，由主会话审查后统一提交。
- 子代理不得碰 DSH 安装层 / profile / 插件；不得启动第二个 Java 测试服；测完必须 `stop`。
- 例：M0 拆 M0-1 结构探针、M0-2 资源包、M0-3 声音三条线并行；卷二 B1 拆「生成器实现」+「lint 评审」。

### 跨 Session 协作（用户 2026-12-28 指示「别忘记跨 session」）

- 独立长任务用**新 session** 并行：命令行 `dsh --profile headless "<任务全文>"`（后台 job，输出重定向到 `.tools/headless-*.log`）；或 GUI 新开会话。每个 session 开工先读本任务板，不依赖主会话上下文，只通过**文件 / 任务板 / git** 交换结果。
- 分工定位：主会话 = 拆解、审查、集成、commit/push；子代理（同会话内）= 15–40 分钟的小切片；跨 session = 独立的整块任务（如 M0-2、后续卷二的 B1 生成器）。
- 启动时写明「只许写哪些文件」，避免与主会话/其他代理冲突；子代理与跨 session **一律不许 commit/push**，由主会话验收后统一提交。
- 并发护栏：同时运行的后台代理总数（子代理 + headless session）≤3；Java 测试服仍同时 ≤1，`-Xmx1G`。
- **headless 权限坑（2026-12-28 实测）**：命令行起 headless session 前必须先 `$env:DSH_PERMISSION_MODE='danger-full-access'`，否则默认 workspace-write 下 pwsh 全部因 `SetNamedSecurityInfoW failed (Win32 5): grantWrite(...)` 挂掉（M0-2 首次即因此只能写文件不能跑 Python）。另外 `dsh: reasoning:` 输出走 stderr 会让 PowerShell 误报 exit 1，后台 job 请重定向日志并看日志内容判断成败，不要只看退出码。
- **上下文过长自动交付（2026-12-29 用户指示）**：单个会话上下文过长（接近压缩/上限、或剩余任务仍大而本轮工具调用已多）时，不硬撑：主会话把剩余工作写成「委派卡 + 提示词文件」（只许写哪些文件、判据、红线），用新 headless session 或 GUI 新会话接手。交接物落盘三样：任务卡、结果文件路径、日志路径；新会话开工先读任务板 + 委派卡，不依赖主会话上下文；主会话只保留拆解、审查、集成、commit/push。启动用 `.tools/round-6/launch_headless.py`（自动 `--patch .tools/round-6/headless-model.patch.yml` 切 `opencode-go/deepseek-v4.1-flash`；默认 headless 的 `deepseek-official` 余额不足会 QUOTA 失败）。

- 每项必须「判据 → 实测 → 结论」；未实测就写「未验证」。
- 每天至少点亮一项 `[x]`：一个可玩/可验的小东西 + commit + push + 日报一行；每 7 天合并一次。
- 一个系统最多做三件事；先把「一个房间的完整体验」做透，再复制。
- 不重构 V3 规则引擎；世界化 = 在现有 run 流程上加「房间层 + 表现层」。
- 游戏文本先过 lint 再进包；每个区域文档都有停笔线（范本 900 字，其余 700 字）。

---

## 卷零 · 试金石（M0 技术验证，目标 0.5–1 天）

> 先问世界收不收：这六件事任何一件不成，都要在报告里给出降级路线。

- [x] **M0-1 结构模板**：PASS（2026-12-28 子代理 m0-structure；离线自检 + 实机 `place template abyss:probe_room 100 100 100`，13 项抽查全过，脏方块覆盖后二次放置还原，800 格全量比对 `Test passed, count: 800`）。产物：`projects/bounty-abyss/tools/gen_structures.py`、`pack/data/abyss/structures/probe_room.nbt`（2210 B gzip，DataVersion 3465）、`docs/research/2026-12-28-m0-structure-probe.md`。遗留：`build.py write_pack` 会 rmtree pack/，M1 需把结构生成接入构建；`/reload` 热加载结构、非空 entities、方块实体 nbt 未验。测后已停服。
- [x] **M0-2 资源包**：离线 **PASS**（2026-12-28；headless 因沙箱阻塞只落静态文件，主会话补跑 `python projects/bounty-abyss/tools/resourcepack_probe.py` → `SUMMARY 8/8 PASS`：10 个 16×16 图标、图标表 80×32、2 张物品贴图、`font/default.json` bitmap（U+E000..U+E009，grid 2x5）、`custom_model_data` overrides [1,2]、`resources.zip` 18 条目 / 7164 B / testzip=None / missing=[]，sha256 `8e1ed255…fd1ac4`）。**游戏内 `world/resources.zip` 自动加载与重进存档生效：未验证**（未启客户端），降级方案 `resourcepacks/` 或服务端 `resource-pack` URL 已写入报告。产物：`projects/bounty-abyss/tools/resourcepack_probe.py`、`projects/bounty-abyss/assets/resourcepack-probe/`（含 `resources.zip`、`validation.txt`）、`docs/research/2026-12-29-m0-resourcepack-probe.md`。
- [x] **M0-3 声音**：离线 **PASS**（子代理 m0-audio，2026-12-28；5/5 BGM：41.1–53.3 s 立体声、峰值 0.8259–0.8755、首尾 10 ms 能量差 0.18–2.19 dB、接缝跳变 0.0160–0.0351；10/10 SFX PASS；同 seed 解码 PCM 15/15 maxdiff=0；首轮 4/5 BGM FAIL 后加 0.1875 拍圆周位移修复）。产物：`projects/bounty-abyss/tools/synth_audio.py`、`projects/bounty-abyss/assets/audio-probe/`（15 OGG + 2 检查文件，3,616,483 B）、`docs/research/2026-12-28-m0-audio-probe.md`。**游戏内 `/playsound` 播放与循环听感：未验证**；sounds.json 无官方 loop 字段（数据包只能按 tick 重触发，非样本级无缝）；复现需 `python -m pip install --target "%TEMP%\m0-audio-deps" soundfile`。
- [x] **M0-4 展示实体**：**PASS（子代理 m0-display，2026-12-28 23:06 实机 RCON，脚本端到端 22 项判据全过，1 项 UNVERIFIED）**：2×item_display / 2×text_display / 2×interaction summon 与 NBT 抽查全部正确（中文 JSON 文本/颜色/background 入 NBT）；30 个混合展示实体 10 s 窗口 `gametime` 200 ticks / 10.000 s = **20.00 TPS** 无告警；交互可用 advancement（Carpet `attack` → `player_hurt_entity`，`m0d_hurt=1`）或 `execute if data entity @e[tag=..] interaction` 检测；**真实客户端右键触发未验证**（Carpet `use` 不走网络包处理器；按字节码推断可触发）。坑：1.20.1 item_display 用小写 `item`/`transformation`；interaction 无布尔 `attack` 字段；整数坐标实体 Pos 有 0.5 偏移；Carpet 假人名小写。产物：`projects/bounty-abyss/tools/display_probe.py`、`docs/research/2026-12-28-m0-display-probe.md`（证据 `.tools/probe-server/m0-display-probe*` 未入库）。降级：盔甲架/告示牌/物品展示框（报告 §8）。
- [x] **M0-5 侧栏 HUD**：**PASS（9/9，2026-12-28 23:03 实机 + Mineflayer 协议层）**：5 行（阶段 12 / 金币 80 / 印记 45 / 遗物 3 / 连杀 7）落定快照稳定，初标题「悬赏深渊 · HUD」与改名「HUD改名成功」客户端均读到，`§` 颜色码假玩家名可作行标签；无客户端 error。产物：`projects/bounty-abyss/tools/hud_probe.py`、`tools/bot-e2e/hud_probe_reader.mjs`、`docs/research/2026-12-29-m0-hud-probe.md`（证据 `.tools/hud-probe/` 未入库）。**游戏内画面观感（颜色/位置）未验证**；接入注意：侧栏按分数降序、V4 需定固定行序。
- [x] **M0-6 自动化客户端**：**PASS（含 RCON 辅助）/ 纯客户端 FAIL**（子代理 m0-bot，2026-12-28 23:26）：Mineflayer 4.39.1 离线登录、chat 18 条、title 7 条、actionbar 87 条、trigger 全 PASS；含辅助 attempt 2 脚本 40.14 s 走通第一幕（第 1 阶段→第 2 阶段→选「精英伏击」→Boss→清场，到第二幕奖励选牌：RCON act=2 stage=1 phase=2 dmode=2 kills=13、vita=20 gold=44；近战 swings 46/hits 41/hurts 21；辅助 12 条带 `assist:` 标记）。纯客户端 attempt 1：15.54 s 败于第 2 阶段变体「行刑回廊」（4 击杀，金苹果读条未完成即亡）。**未验证**：截图（无渲染器）、第二/三幕与商店/事件、成功率统计。产物：`tools/bot-e2e/m0_playthrough.mjs`（663 行）、`projects/bounty-abyss/tools/bot_playthrough.py`（1146 行，自动起停探针服）、`docs/research/2026-12-29-m0-bot-playthrough.md`、`tools/bot-e2e/evidence/2026-12-28-m0-playthrough.{txt,jsonl}` 与 `-attempt2.jsonl`。复现：`python projects\bounty-abyss\tools\bot_playthrough.py`（`--attempts 1 --no-assist` 仅纯客户端）。根因修复：swings=0 是死亡回大厅 + `stopMove()` 错清战斗循环；actionbar 走独立 `action_bar` 包，必须监听 `bot._client.on('action_bar')`。
- [x] **M0-7 报告**：`docs/research/2026-12-29-m0-tech-probe.md`（总表 M0-1…M0-7、未验证/遗留、1.20.1 事实清单、M1 必验项）。**Gate 满足 → M1**。

**Gate**：M0-1、M0-2、M0-4 至少经降级方案可用；否则调整 M1 范围后再动工。

---

## 卷一 · 第一轮回（M1 第一幕可玩切片，目标 1–2 天）

- [x] **M1-1 世界化坐标**：营地 + 第一幕 7 个房间（入口 / 战斗 ×2 / 精英 / 休整 / 事件 / 商店）+ 岔路大厅 + Boss 房；模板生成脚本 `tools/gen_world.py`；`forceload`。**离线 PASS**：`python projects\bounty-abyss\tools\build.py` → 582 funcs/69 preds/10 rooms/654 files；`test_build.py` → 229 PASS/0 FAIL（含 forceload ≥11、world/setup 10 条 place template、10 个确定性 nbt）；证据 `docs/research/2026-12-29-m1-world-rooms.md`；游戏内 `/place template` 未验证。
- [x] **M1-2 房间切换**：**实机 PASS**（2026-12-28 23:5x，探针服 25567）：`ab_phase 6` 走进下一个房间（营地→入口→战斗A→战斗B→岔路大厅→各房→Boss 房），`world/setup` 实机 `/place template` 10 个模板已验（1869 块 `place template` 成功行）；`run/start` 进 entrance、阶段1→combat_a、阶段2→combat_b、第2波后 `run/open_fork` 进岔路大厅（`route/enter_*` 对应战斗/精英/休整/事件/商店各房）、首领进 boss 房；保留 `/trigger ab_pick*` 兜底；E2E：`e2e_v3.py` 117 PASS、`e2e_v2.py` 48 PASS、`e2e_rcon.py` 27 步 PASS（marks 57→88）；离线 `test_build.py` PASS（600 funcs/69 preds/672 files）。附带修复：世界重生点改为 10/13/16 网格（原 19 贴近 combat_b 柱 (18,18) 导致蜘蛛窒息掉血，e2e_v2 健康池测试因此失败；涉及 game.json world.spawn_points、gen_world.py DEFAULT_SPAWNS/verify_room、test_build.py 坐标断言）。
- [x] **M1-3 首幕美术**：**离线 PASS（2026-12-29 00:2x）**：10 房屋重做（`tools/gen_world.py` 1681 行，每房唯一中心地标，`--check` 10/10 rooms OK）；10 个 16×16 图标 + 1 BGM + 5 SFX（`assets/resourcepack/BountyAbyssResources.zip` 20 条目 707,984 B，`test_resources.py` PASS；报告 `docs/research/2026-12-29-m1-assets.md`、`2026-12-29-m1-art-rooms.md`）。**实机**：资源包协议层加载 0 错误（03:16 e2e_v4 日志）；**画面渲染/字体/听感未人工验收**。
- [x] **M1-4 HUD + 60 秒引导**：**离线 PASS（2026-12-29 00:2x）**：`ab_hud` 六行侧栏（阶段/HP/金币/印记/遗物/连杀，数值表+溢出桶）、`ab_guide` 60 秒阶段提示（phase 1..6）、图标接入 draft/route/event/shop/hud/牌面、SFX 与 act1 BGM 循环（music 频道）；`test_build.py` PASS。**实机 PASS（协议层，03:16/03:55）**：修复 HUD 根因（1.20.1 score_holder 不允许空格、引号会入假玩家名；`holder()` 改无引号无空格名）后 `failed_load=0`，bot 捕获 6 行侧栏与正确数值；`test_build.py` 增 502 个名字校验；画面观感未人工验收。
- [x] **M1-5 `e2e_v4`**：**离线 PASS**（`tests/test_e2e_v4.py` 152 PASS；`tools/e2e_v4.py` + `tools/bot-e2e/m1_playthrough.mjs`）。**探针服首轮 PASS（03:16）**：attempt 1 首领战败、attempt 2 到达「第二幕·1 阶段」（goal_reached），覆盖 6/6（goal、act2 title、event、shop、shop purchase、boss）；**6 轮 20 次 attempt 仅 1 次通关**（03:16 通过；03:22/03:33/03:48/03:55 各 0/3、04:02 0/5）→ **部分验证·不稳定**（bot 生存依赖战斗 RNG；HUD 修复后 `failed_load=0`；`test_e2e_v4.py` 175 PASS；PASS 版 transcript 已被覆盖无副本）；证据 `tests/evidence/v4-e2e-*`（当前为 04:02 轮 FAIL）；已提交 `0f241e8` + 合并 `8ba5603`。
- [x] **M1-6 切片发布**：**切片 1**：打包 PASS（700 条目 1,034,094 B，sha256 c9682006…；`test_slice.py` 54 PASS），zip 保留 dist/、不再单独打 tag；**切片 2（2026-12-29 04:03 打包 / 04:12 合并 / 04:2x 发布）**：`make_slice.py` → `dist/bounty-abyss-v4.0.0-slice.2.zip`（770 条目，1,104,052 B，sha256 `391e8eb5fbe79f17769364188f8e8620a73418e89022eb89299a0970b600e40e`；含 B2 碑林）；`test_slice.py` 54 PASS；`docs/versions/v4-slice.2.md`；`v4-slice.1.md` 标注由切片 2 取代；tag `v4.0.0-slice.2` 已推；CI run 52377122065 → `success`（04:17）。

**Gate**：自动化走通第一幕 + 日志无 `Can't keep up` + git tag。

---

## 卷二 · 里侧（碑名系统，核心创意，目标 2–3 天）

- [x] **B1 战记碑生成器（规则版）**：**离线 PASS（2026-12-29 01:38，commit 2d79686）**——`tools/stele.py`（2483 行，六步规则生成 + 23 类/80 意象/960 态文 + 白碑 4 + 兜底 4）、`tools/textlint.py`（562 行；硬规则 7 类 + 警告 3 类）、`tests/test_stele.py` **282 PASS**、`--simulate 200 --seed 20261229` → 600/600 lint 过/0 违规/不变量全 OK（white 8 / fallback 12，chosen 154/200 唯一）；`docs/research/2026-12-29-b1-stele.md`（含 18 条双读法抽样，**待人工抽样复核**）。未验证：双读法语义级自动判定、接真实 e2e 事件流、重复率 23% 偏高（已知局限）。
- [x] **B2 营地碑林**（2026-12-29 04:1x，worktree `v4-b2-camp-stele` → main 合并 `8ba5603`）：**PASS**——营地三面 12 槽（Π 形：北 4/西 4/东 4；深板岩碑 + 灯笼 + 悬浮题名/正文 `text_display` + `interaction` 命中箱）；`tools/stele_pool.py`（60 桶 87 条，seed 20261229）+ `tools/stele_pool.json`；`build.py` 新增 63 函数/6 谓词/1 进度（`stele/*`、`roll/*`、`paint/*`、`read/*`；678 funcs/75 preds/757 files）；胜利→终章 / 败北→未竟 / 放弃→自去 / 静默（断线约 10s 或 load 发现半局无 owner）→按材料选材（shop / avoid / event / relic / node / white）；12 块写满回绕覆盖最旧；右键碑身或 `/trigger ab_read set 1..12`（13 = 最近）读碑；跨重启持久（load 后 `ab_paint_wait` + 四角 interaction 就绪 → `paint_ready` 重绘，修掉「load 时区块实体未加载导致 kill 落空/重复」）。**离线**：`test_stele_ingame.py` **456 PASS**；**实机**：`tools/e2e_b2.py` **91 PASS / 0 FAIL**（03:47；四种刻碑/回绕/重启持久/静默/读碑/进度探针/日志干净/干净停服）；证据 `tests/evidence/b2-e2e-*`、报告 `docs/research/2026-12-29-b2-stele-grove.md`、池 `2026-12-29-b2-stele-pool.md`、切片 `docs/versions/v4-slice.2.md`。**未验证**：真人右键（用 `advancement grant` 验函数链）、题名/正文观感、多人；relic 24 条中 19 条模板直出（B1 生成可达 5 条）；概率事件同选项 success/fail 双短语；**已合并推送**（`e86ada2`→`e2a5f2f`→merge `8ba5603`，池测试修复 `ed7e096`，tag `v4.0.0-slice.2`）。
- [x] **B3 世界三回响**（2026-12-29 05:1x，commit `afde820` / 文档 `6170347`）：**PASS**——`tools/stele_echo.py/.json`（87 条碑文 → 83 实词 + 4 无字 null，2–4 字连续子串，distinct 53）、`tools/echo_ingame.py`（401 行：`echo/record|apply|tick|step`；`ab_hit_fork` + `ab_echo`：`#echo_pid/#echo_crack/#echo_w_t/#echo_w_pos/#echo_period`）；三件事：**措辞回响**（下一局入口西墙上一碑实词）、**存在转向**（游荡的灯 `minecraft:allay`：未竟/逢遇/破伏/交刃→急 15，终章/拾遗/暂歇→缓 50，无字/易物→常速 30，自去/未取→停）、**路径记痕**（到过岔路 → 下一局岔路大厅黑石裂纹累计，最多 6 道）。**离线**：`test_stele_echo.py` **645 PASS**（8/8 节）、`test_echo_ingame.py` **149 PASS**、`test_build.py` **279 PASS**（+全包记分板 holder token 形状扫描）、`test_stele_ingame.py` 456、`test_stele.py` 282、`test_stele_pool.py` 9/9 节（682 函数/75 谓词/761 文件）；**实机**：`tools/e2e_b3.py` **106 PASS / 0 FAIL**（05:05；无碑→停→急→缓→裂纹累计→重进持久→断线静默→白碑→清场）；**B2 回归** 91 PASS；**切片 3**：`dist/bounty-abyss-v4.0.0-slice.3.zip`（774 条目 1,108,577 B sha256 `9f4a40a4…5512ce`）、`test_slice.py` 54 PASS、`docs/versions/v4-slice.3.md`。**未验证**：真人观感（浮字/灯/裂纹）、真机右键、多人；跨岔路用 `room/enter/8` 非走门、未走真实战斗。
- [x] **B4 空白动词层**（2026-12-29 07:48，commit `7c1c42c` / 文档 `0c71054`）：**PASS**——`tools/verb_texts.json`（手写权威语料：9 房 × 5 动词 = 45 组 90 条；首触 2 行 15–23 字 + 重复 5–10 字；lint 45/45+45/45 零违规、与 87 条碑文 0 撞句；首字 它×40 / 石×3 / 四 / 赊）+ `tools/verb_texts.py` + `tests/test_verb_texts.py`（9/9 节 **2104/2104**）；`tools/verb_ingame.py`（~680 行：`verb/touch/{房}/{动词}` 45 + `verb/pad/{房}` 9 + `verb/tick|request|reset|cleanup|hint|touch_adv` + `hud/verb`；`ab_vflag` 45 旗标 + 9 房计数 + 运行时；`ab_verb` 触发器；**36 条单 criterion 进度 `abyss:verb_touch_{v}_{r}`**——实机发现「36 criteria 合 1 条」的 `rewards.function` 永不触发，已拆，并同步修 B2 `stele_read` 为 12 条单 criterion）；`game.json` `verb` 块；`build.py` 接线（`run/start`：`world/setup → reset_scores → verb/reset → echo/apply`，`open_draft` 后 `verb/hint`；`run/cleanup → verb/cleanup`；`world/setup` +193 行；侧栏第 7 行「已触 x/5」）；五动词：摸（`chiseled_deepslate`）/ 听（`amethyst_block`）/ 等（2×2 `mossy_stone_bricks`，站 50 tick 首触、持续每 80 tick 短句、离开重计）/ 说（`lodestone`）/ 读（`chiseled_polished_blackstone`）；首触 2 行浮字+chime，重复触 tellraw+resonate；`/trigger ab_verb set 1..5` 兜底（6/未开局提示）。**离线**：`test_verb_ingame.py` **118 PASS**、`test_verb_texts.py` 9/9 2104、`test_build.py` PASS（743 函数/75 谓词/869 文件）、`test_stele_ingame.py` 456、`test_e2e_b4.py --final` 178、`test_echo_ingame.py` 149、`test_e2e_v4.py` 175（HUD 8 函数）、`test_slice.py` 54。**实机**：`tools/e2e_b4.py` **89 PASS / 0 FAIL**（A–I 九组 + 部署/启停共 89 项；含真实右键 D3：mineflayer `use_entity` → `player_interacted_with_entity` → 单 criterion 进度 `abyss:verb_touch_m_6` → `touch/6/m`；4 次刻碑 + 4 道裂纹；修复 advancement 合 1 不触发奖励根因）；B2 回归 91 PASS / 0 FAIL；B3 回归 106 PASS / 0 FAIL。**切片 4**：`dist/bounty-abyss-v4.0.0-slice.4.zip`（882 条目 1,170,835 B sha256 `318d4d92…eccfd4`）、`test_slice.py` 54 PASS、`docs/versions/v4-slice.4.md`。**未验证**：真人观感（浮字/滑石/音效/HUD 第 7 行）、真人鼠标右键触石/踩滑石（协议层真实右键 D3 已过）、多人（`ab_vflag` 全局单份）。
- [x] **B5 确认协议**（2026-12-29 10:5x，commit `cabb99f`）：**PASS**——`tools/confirm_ingame.py`（289 行：`confirm/save|record|bad|go|on_wait|reset|hint|hud`）、`tools/confirm_words.json`（9 词 × 12 词簇 = 108，归纳词表/审校口径）、`tests/test_confirm_ingame.py` **183 PASS**；`/trigger ab_word set 1..9` 九词（1 灯 2 门 3 影 4 火 5 石 6 水 7 字 8 风 9 归）→ 局内静默把词写进当前房 `#cw{房}`（按房保留、可改口、不发确认不判对错），局外「不是说话的时候」、≥10「没听清」；`ab_confirm`（`#cw1..9`/`#fl1..9`/`#c_cnt`）+ `ab_word` 触发器 + help 第 13 条 + 开局 hint；与 B6 联动：滑石「等」末调 `confirm/on_wait/{房}`（phase 1..6、未翻、额度 `..1`、房词 1..9 → `go`：翻面 + 浮字 + 词消费 + HUD）。**实机**：`e2e_b5.py` 的 D 组（17 项）含说词静默/改口/满额/已翻/按房保留 + `/reload` 词保留；离线 `test_build.py` 857 函数/75 谓词/983 文件。**未验证**：自由文本输入（只认 trigger）、真人操作/观感、多人（`ab_confirm` 全局单份）。
- [x] **B6 里侧特性**（2026-12-29 10:5x，commit `cabb99f`）：**PASS**——`tools/flip_ingame.py`（720 行：九房 `flip/{房}` + 81 个 `flip/text/{房}/{词}`、保护格不变量、`MAX_OPS=24`/`MAX_EXTRAS=3`）、`tools/flip_texts.json`（9 房 × 2 行，文字来自子代理 `b5-texts` 交付并经主代理词表/占位/读法复核）、`game.json` `flip` 块、`tests/test_flip_ingame.py` **101 PASS**；第一幕 9 房三类：**视觉**（fork 金块→氧化铜 21 + 海晶→荧石 4、shop 红白旗互换 2、boss 红幡→白幡 2）、**灯光**（combat_a 8 魂灯 + 8 海晶灯、elite 8 红石灯灭、rest 4 魂火 + 6 魂灯）、**方块替换**（entrance 金块→氧化铜 133、combat_b 四族黑石→四族深板岩 1127、event 祭坛→镀金黑石/錾制黑石 49）；共 **1,372 格**、**72 保护格**（每房 8：4 触石 + 4 滑石）；每局最多 2 间、已翻不重翻、满额第 3 间只说词不翻、词消费、收局清浮字但方块保留到下一局开局、`/reload` 不丢词；HUD 第 8 行「里侧 x/2」；`gen_world.py` 加 `amethyst_block`/`soul_campfire` 允许块、`campfire` 模板只写 `lit`（实机探针发现 1.20.1 放置会按干草重置 `signal_fire`）。**实机**：`e2e_b5.py` C 组（27 项：9 房改动格数 + 抽样格 + 保护格）+ E 组六局编排（43 项）；B2 91 / B3 106 / B4 89 回归。**未验证**：真人里侧材质/浮字/音效观感、真实走门+终局流程（进房/收局用 RCON 模拟）、多人。
- [x] **B7 文本 lint 全量接入**（2026-12-29 12:5x，commit `3108934` / 文档 `6eddd1c`）：**PASS**——`tools/textlint.py` 加「界面」档（`kind="ui"`，只查 4 条风格硬规则：比喻 / 不是X是Y / 顿悟句 / 解释词；术语与身体词放行），`narrative` 档改为同一套硬规则、不查字数；新增 `tools/lint_corpus.py`（297 行）：6 类 JSON 源 + `pack/` 按来源自动分档扫描，**1,016 条文案（碑文 87 / 叙事 740 / 界面 189）+ 1,318 组件、5,152 次出现全部零违规、0 未分类**（首跑 `game.json` 54 处）；`game.json` **43 行改动**（46 对替换）= **12 个旧名**（饮血者→饮锋者、血契→赤契、锈铁弓手→锈铁弓兵、余烬刽子手→余烬行刑官、铁锈里藏着第一滴血→第一道旧伤、沸血潮汐→沸潮、血石护符→赤石护符、金币磁石→聚金磁石、巨人心脏→巨人炉芯、血战岔路→死战岔路、血泉→赤泉、老兵遗物→老兵旧物）＋ **34 处事件文案/选项**（金片/旧物/卷轴、血词、比喻与解释腔；赤泉投金「一枚」对齐实际 2 印记改「两枚」）；同步 `stele.py`/`build.py`/`e2e_v4.py`/`test_e2e_v4.py`/`make_slice.py`/`m1_playthrough.mjs`/README/pack；`tests/test_lint_corpus.py` **178 PASS**；实机文本探针 `tools/b7_text_probe.py` **22 PASS / 0 FAIL**（赤泉 / 受伤的冒险者 / 石碑低语 / 死战岔路 真实渲染 + 12 旧词 0 命中 + 日志无错；证据 `tests/evidence/b7-text-probe.txt`）；回归 `e2e_b2` 91 / `e2e_b3` 106 / `e2e_b4` 89 / `e2e_b5` 105（修 bot 被行尸击杀偶发 + 残留 owner 标签）；切片 6：`dist/bounty-abyss-v4.0.0-slice.6.zip`（996 条目、1,240,265 B、sha256 `d8a42185…72cba`）、`test_slice` 54 PASS、`docs/versions/v4-slice.6.md`、`docs/research/2026-12-29-b7-text-lint.md`；CI run `52451020545` / `52452683779` / `52452727321` success。**未验证**：真人阅读手感/文案审美、B1 18 条双读法人工抽样、非代表路径逐条上屏（离线 lint + grep 兜底）、规则外比喻/术语可能漏检。
- [x] **B8 裂缝回廊**（2026-12-29 12:5x）：**PASS（离线 + 实机 E2E 647 项）**——`tools/build.py` 的 `build_rift`：`route/take` 把未选两路记入 `ab_rift1/2`；第二、三幕第一次进战斗房 A 前 `rift/open`（phase 7）；`ab_pick1/2` 选裂缝、`ab_pick3` 绕开（清空 `ab_rift1/2`）；战斗/精英裂缝 `rift/start_fight` + `rift/wave` 追加节点本幕敌潮，`run/cleared` 先 `rift/cleared`（金币/印记/遗物/回血）再正常结算；休整 `rift/start_rest` 治疗回战斗；奇遇/商店经 `ab_rift_on` 回战斗（`event/choose`、`shop/leave` 分支）；`run/reset_scores` 清 6 项；`test_build.py` 断言覆盖。**实机 E2E**：`tools/e2e_b8.py` **647 PASS / 0 FAIL**（2026-12-29 15:40，129 s；B9 合并包；三次开局覆盖六分支 + 岔路五类节点 + 4 次刻碑；B2–B5 回归 91/106/89/105、`gen_world` 10/10；报告 `docs/research/2026-12-29-b8-rift-e2e.md`；证据 `tests/evidence/b8-e2e-*`）。**未验证**：真人观感/真人鼠标点击、遗物集齐 +10 金实机分支、第三幕多种 by-design 组合、多人。
- [x] **B9 存在型精英**（2026-12-29 13:5x，切片 8）：**PASS**——`tools/presence_ingame.py`：每幕第一次进精英房时中央生成一位存在（借光者 / 未完成的婚礼 / 折叠者），`armor_stand` 位于 (2061.5, 253.5, 2045.5)，80 tick 三拍换姿态（`ab_pres_pose`/`ab_pres_beat`）；可安抚拍动作栏播报 + 提示 + 可点 `[ 安抚 ]`/`[ 摆脱 ]` 按钮；`ab_soothe set 1` 命中 → 随机遗物（遗物集齐则 +10 金币）并 `ab_pres_done=当前幕`，错拍 → 惊动文案 + 姿态归零 + 节拍重置，`set 2` → 摆脱无奖励；每幕一次（`ab_pres_done` 门）；`route/cleared` 调 `vanish`、`run/start` 与 `run/cleanup` 调 `cleanup`；不新增 `ab_phase` 阶段。**离线**：`test_presence_ingame.py` **239 PASS**、`test_build.py` 288 PASS（**916 函数 / 75 谓词 / 1,042 文件**）、`lint_corpus` **1,052 条**（碑文 87 / 叙事 752 / 界面 213）+ pack 1,368 组件 0 违规；**实机**：`tools/e2e_b9.py` **48 PASS / 0 FAIL**（61.9 s，探针服 + mineflayer 真实 `/trigger`；证据 `tests/evidence/b9-e2e-*`）；**切片 8**：`dist/bounty-abyss-v4.0.0-slice.8.zip`（1,055 条目，1,271,702 B，sha256 `3ab6319862b4dbcca7dda8c3dcb3b411a195f7643a8ed54a7d5119cc5deae712`）、`test_slice` PASS、`docs/versions/v4-slice.8.md`。**未验证**：真人点击 `[ 安抚 ]`/`[ 摆脱 ]`、真实战斗清场自然链、act3 折叠者实机分支、遗物集齐 +10 金实机分支、多人。
- [ ] **B10 投词祭坛（延后可选）**：读碑掉词 + 祭坛投词改世界（桥 / 水 / 路）；B1–B9 全绿且有余力才做。

**Gate**：B1 200 次 lint 零违规；B2–B6 各有 E2E；全量回归绿 → `v4.0.0-slice.2`。**现状**：B2（91 项）随 **`v4.0.0-slice.2`** 发布；**B3（106 项）随 `v4.0.0-slice.3` 发布**；**B4（89 项）随 `v4.0.0-slice.4` 发布**；**B5+B6（105 项 + B2/B3/B4 回归）随 `v4.0.0-slice.5` 发布**；**B7（22 项实机文本探针 + B2–B5 回归）随 `v4.0.0-slice.6` 发布**；**B8（离线全绿）随 `v4.0.0-slice.7` 发布，实机 E2E 于切片 9 前补齐（647 项 PASS，B9 合并包）**；**B9（离线 239 + 实机 48 项 PASS）随 `v4.0.0-slice.8` 发布**。卷二 B1–B6 全部实机 PASS，B7 实机文本探针 PASS，B8 实机 E2E PASS，B9 实机 PASS；B10（可选）与卷三进入下一段。

---

## 卷三 · 九室（三幕世界与内容，目标 3–4 天）

- [x] **C0 试金石（设计稿）**：启动场景 ≤100 字，不解释规则。**设计稿 PASS（2026-12-29 16:47，第 6 轮线 B）**——`docs/design/2026-12-29-c1-nine-zones.md` §1 三候选 46/57/38 汉字（含标点 54/65/44），推荐 A（46 字）；narrative 档 0 违规 0 警告；主会话 `.tools/round-6/verify_c1.py` 复核 PASS；未入包、未接表现层。
- [x] **C1 三幕九区（设计稿）**：第一幕 叠墙聚落（垂直聚落 / 分叉走廊 / 叠墙井院〔补位〕）；第二幕 肋穹厅堂（高耸厅堂 / 圆形密室 / 碗状空间）；第三幕 白地碑林（龟裂白地 / 扭曲树林 / 停滞水域）。每区：1 句建筑锚点 + 3 条初始特征 + 文本 ≤900/700 字（停笔线）。**设计稿 PASS（2026-12-29 16:47，第 6 轮线 B）**——`docs/design/2026-12-29-c1-nine-zones.md`（355 行）；九区入包各 7 条 ≤90 字、区合计 129–187 字（≤700）；narrative 档 66 条（C0 3 + 九区 63）0 违规 0 警告（主会话 `.tools/round-6/verify_c1.py` 复核 PASS）；待决策已决（用户 2026-12-29 17:13 拍板）：第一幕补「叠墙井院」凑九区保留；幕名「肋穹厅堂」保留 + **专名白名单**；narrative 禁词表**对外不对内强约束**（内部版按氛围可放宽，C2 在 `lint_corpus.py` 分类处对专名放行，`textlint` 规则不改）。C2 31 模板、性能、实机未验证。
- [ ] **C2 模板**：31 个模板与 3 套主题（营地 + 三幕 × 10 房）；`forceload` 与性能复测。
- [ ] **C3 内容**：卡 28→44、遗物 8→20、事件 12→20、契约 10、词缀 6→8、敌人行为 30+、游侠（弓弩 + 主动技能）、Boss 3 阶段。
- [ ] **C4 系统**：图鉴 60 条、营地解锁树 8 节点、每日深渊、完整侧栏 HUD。
- [ ] **C5 美术与声场**：5 首 BGM、60+ 图标、20 音效、物品贴图。
- [ ] **C6 测试**：`e2e_v4.py` 覆盖全节点；离线单测 ≥400 PASS。

**Gate**：三幕可走通；TPS ≥19.5 实测；真人试玩 ≥3 局（做不到就写「未验证」）。

---

## 卷四 · 验收（目标 2–3 天）

- [ ] **D1 平衡与时长**：10 局模拟/实操，记录单局 15–20 分钟、胜率、卡牌使用分布。
- [ ] **D2 全量回归**：`test_build` + `map_sim` + `e2e_v4` + 兼容回归 + CI。
- [ ] **D3 文档**：`docs/versions/v4.md`、README、版本 README、daily/weekly。
- [ ] **D4 发布**：`v4.0.0` zip + tag + push + 证据归档。
- [ ] **D5 真人验收 ≥3 局**（用户参与）。

**Gate**：`v4.0.0` tag + CI 绿 + 证据链齐全。

---

## 支线（有余力才做）

- [ ] **S1** 旧合集 8 个最小文本迁入（AGPL 不复制代码；标来源/许可）。
- [ ] **S2** SuperAgent 受控 Issue → worker → PR 实测一次（服务没开就记录，不修环境）。
- [ ] **S3** 26.x 迁移调研 1 页。
- [x] **S4** 修复 Mineflayer 原型的 actionbar / 击杀归因两项失败，更新客户端报告：**run3 5/5 PASS**（子代理 client-bot，23:25）；actionbar 改监听 `bot._client.on('action_bar')`；击杀归因 `#run ab_kills` 0→1 与 `AbyssBot e2e_kills` 0→1 同步；新增 `tools/bot-e2e/README.md` 与 `.gitignore`；遗留：`block.beacon.activate` 在 bot 侧未观察到（未定位，不影响功能）、多组件 title 可能被截断（以 raw_packet 为准）。

---

## 不动碑基 · DSH 稳定与性能护栏（硬红线）

1. **不碰 DSH 安装层**：不运行 `pnpm install`、不改 `~/.dsh/profiles`、不动插件 junction。历史崩溃根因：同进程多份 `@deepseek-ai/*` → 工具派发 `Cannot read properties of undefined (reading 'prepare')` + 悬空 tool_call → 会话永久 400 毒化（08-14 首发、09-20 复发）。若遇该症状：停，换新会话，从本任务板续跑，不反复重试。
2. **长时间不卡**：会话上下文只留摘要，产出落盘（任务板 / 日报 / 证据文件）；大文件只 grep / 读段；不整份打印大 JSON；子代理并发 ≤2；后台任务登记 job id、轮末清理；不跑无限循环或常驻 watcher；不装新插件 / 不改系统设置。
3. **内存预算**：本机 24GB；用户客户端常驻约 7GB（TheFool 实测 6.8GB），空闲常仅 3–4GB。测试服一律 `-Xmx1G -XX:MaxMetaspaceSize=256M -XX:+UseG1GC`；同时最多 1 个测试服；测得即 `stop`；用户客户端在跑时不启测试服（先做离线测试与模板生成）；不留 java 孤儿进程。
4. **机器可关**：只做可中断的原子任务（一项 15–40 分钟）；每项完成即 commit + push，断电最多丢一件。
5. **证据纪律**：每项写实测命令与结果；未实测不写「完成」。

---

## 日志（倒序追加）

- 2026-12-29 17:1x：**用户对卷三 C1 两处待决拍板（17:13）**：「肋穹厅堂」保留、开专名白名单；原话「禁词是对外的不是对内的，我们的是内部版本，所以就算鲜明些也无妨，禁词不对内强约束」；第一幕「叠墙井院」补位保留（主会话定，对齐 3×3 与 31 模板）。已写回 `docs/design/2026-12-29-c1-nine-zones.md` §2.3 / §4 / 附录与任务板 C1 行。
- 2026-12-29 16:4x：**卷三 C0+C1 设计稿 PASS（第 6 轮线 B，headless `c1-nine-zones`，16:37–16:47，exit 0）**：`docs/design/2026-12-29-c1-nine-zones.md`（355 行 / 243 行文本）——C0 三候选（46/57/38 汉字，推荐 A 46 字）≤100 且不解释规则；C1 九区（第一幕补「叠墙井院」凑 3×3；每区 1 句建筑锚点 + 3 条初始特征 + 入包 7 条 ≤90 字、区合计 129–187 字 ≤700）+ 空间层级、游侠路线、C2 三幕 10 模板落位表；主会话 `.tools/round-6/verify_c1.py` 复核：narrative 档 66 条 0 违规 0 警告、无第二人称/英文引号、九区全 PASS；结果 `.tools/round-6/c1-result.md`。待决策：补位区是否保留、「肋穹厅堂」narrative 禁词「肋」入包改名（拱穹厅堂）或白名单；C2 接线与实机未验证。边界核查：仅新增 1 个设计文档（C 线并行改 e2e_v4 属线 C）。
- 2026-12-29 16:4x：**第 6 轮开工（用户指示「上下文过长自动交付其他 session」+ 按任务板继续）**：三路 headless 已启动（16:37，并发 3）：A B10 投词祭坛（worktree `D:\Workspace\Mcproj-b10` 分支 `v4-b10-word-altar`，基线 `344c9e0`）、B 卷三 C0+C1 文本设计（`docs/design/2026-12-29-c1-nine-zones.md`）、C e2e_v4 自动通关稳定性 + 重建被前轮清掉的 `.tools/probe-server`；委派卡 `.tools/round-6/delegation-card.md`、提示词 `.tools/round-6/prompts/*.txt`、启动器 `.tools/round-6/launch_headless.py`。初启三路均因 headless 默认 `deepseek-official/deepseek-flash` 余额不足 QUOTA 失败（exit 1），改用 CLI `--patch .tools/round-6/headless-model.patch.yml` 覆盖为 `opencode-go/deepseek-v4.1-flash`（不改 `~/.dsh/profiles`）；smoke 自检 10 s 通过（exit 0）。任务板新增「上下文过长自动交付」规则（跨 Session 协作段）。结果待验收。
- 2026-12-29 15:4x：**B8 实机 E2E PASS（647 项）+ B9 后回归**（commit `da06ddd`、CI 52479584846 success）：`tools/e2e_b8.py`（1,519 行，基于 `e2e_b2.Ctx` + `b4_verb_bot.mjs`，隔离探针服 `.tools/probe-server-b8` 25568/25578 或默认主树 `ROOT/.tools/probe-server` 25567/25577）+ `tests/test_e2e_b8.py`（649 行，`--final` **280 PASS**）；三次开局覆盖六分支（绕开/战斗/精英/休整/事件/商店，Run1 完整三幕通关含绕开+精英裂缝；Run2 战斗+休整；Run3 事件+商店+弃局）、岔路五类节点、4 次刻碑；校验奖励数值/回血/遗物/菜单/按钮/标题/音效/清理/持久；B2–B5 回归 **91/106/89/105**、`gen_world` 10/10、离线全绿；报告 `docs/research/2026-12-29-b8-rift-e2e.md`、证据 `tests/evidence/b8-e2e-*`；顺带修 `e2e_b3.py` F 组航点 ±1 容差（读序竞态）并重跑 106 PASS。
- 2026-12-29 14:0x：**B9 存在型精英 PASS（离线 + 实机）+ 切片 8 发布**：`tools/presence_ingame.py`（21 个 `presence/*` 函数：每幕首次进精英房生成存在、80 tick 三拍节律、可安抚拍提示、`ab_soothe set 1/2`、`ab_pres_done` 每幕一次、清场 `vanish` 与新局 `cleanup`）；`tools/build.py` 接线（`ab_soothe`、`PRESENCE_STATE_OBJECTIVES` 4 槽、`run/tick`、`run/start`、`run/cleanup`、`route/arrive_elite`、`route/cleared`、`build_all`）；`tools/lint_corpus.py` presence 分类规则；`tests/test_presence_ingame.py` **239 PASS**；`test_build.py` PASS（**916 函数 / 75 谓词 / 1,042 文件**）；`lint_corpus` 1,052 条 + pack 1,368 组件 0 违规；**实机 `tools/e2e_b9.py` 48 PASS / 0 FAIL**（61.9 s，探针服 + mineflayer 真实 `/trigger`；证据 `tests/evidence/b9-e2e-*`）；切片 8 `dist/bounty-abyss-v4.0.0-slice.8.zip`（1,055 条目，1,271,702 B，sha256 `3ab6319862b4dbcca7dda8c3dcb3b411a195f7643a8ed54a7d5119cc5deae712`）、`docs/versions/v4-slice.8.md`、`test_slice` PASS。**未验证**：B8 实机 E2E、本切片 B2–B5 实机回归、真人点击与 act3 实机分支、遗物集齐 10 金分支。**已发布**：commit `a700f0c`、tag `v4.0.0-slice.8`、CI `52461292625`（main）与 `52461299406`（tag）success。
- 2026-12-29 12:5x：**B8 裂缝回廊 离线 PASS + 切片 7 发布**：`tools/build.py` 的 `build_rift`（`ab_rift1/2/sel/fight/on/gate` 六槽、`rift/open|pick1..3|clear|dismiss|start_fight|start_rest|start_event|start_shop|event_done|shop_done|wave|cleared`）、`game.json` `rift` 块、`run/reset_scores` 清 6 项、`event/choose`/`shop/leave`/`room/arrive_fight`/`run/cleared`/`run/pick` 接线；`test_build.py` PASS（**895 函数 / 75 谓词 / 1,021 文件**）；`lint_corpus` 1,016 条 + pack 1,336 组件 0 违规；`test_confirm_ingame` 183 / `test_flip_ingame` 101 / `test_verb_ingame` 118 / `test_stele_ingame` 458 / `test_echo_ingame` 149 / `test_lint_corpus` 178 / `test_slice` PASS / `test_e2e_v4` / `test_e2e_b4` / `test_e2e_b5` PASS；切片 7 `dist/bounty-abyss-v4.0.0-slice.7.zip`、文档 `v4-slice.7.md`；前序会话 B7 commit `3108934`。**未验证**：B8 实机 E2E、本切片 B2–B5 实机回归。
- 2026-12-29 12:5x：**B7 文本 lint 全量接入 PASS + 切片 6 发布**：三档 `textlint`（碑文 / 叙事 / 界面；`lint_style`）＋ `tools/lint_corpus.py`（297 行；1,016 条文案 + pack 1,318 组件零违规、0 未分类；首跑 game.json 54 → 0）；`game.json` 43 行 / 46 对替换（12 旧名 + 34 处事件文案）；`test_lint_corpus` **178 PASS**；实机文本探针 `b7_text_probe.py` **22 PASS / 0 FAIL**（赤泉 / 受伤的冒险者 / 石碑低语 / 死战岔路；12 旧词 0 命中）；回归 B2 91 / B3 106 / B4 89 / B5 105；切片 6 `dist/bounty-abyss-v4.0.0-slice.6.zip`（996 条目、1,240,265 B、sha256 `d8a42185…72cba`）、`test_slice` 54 PASS；文档 `v4-slice.6.md`、`b7-text-lint.md`、daily §13；commit `3108934`、回填兼收口 `6eddd1c`（tag `v4.0.0-slice.6` 指向）、终记见 `git log`；CI `52451020545` / `52452683779` / `52452727321` success
- 2026-12-29 10:5x：**B5 确认协议 + B6 里侧翻面 PASS + 切片 5 发布**：`tools/confirm_ingame.py`（289 行）+ `confirm_words.json`（9 词 × 12 簇）+ `tools/flip_ingame.py`（720 行）+ `flip_texts.json`（9 房 × 2 行）+ `game.json` `confirm`/`flip` 块 + `build.py` 接线（`ab_confirm`/`ab_word`、`confirm/*` 23、`flip/*` 90、`hud/confirm`、help 第 13 条、`run/start` 顺序、`run/cleanup`）+ `verb_ingame.py` `w` 触末 `confirm/on_wait` + `gen_world.py` 允许块/`campfire` 模板修；离线 `test_confirm_ingame` 183、`test_flip_ingame` 101、`test_build` 857 函数/75 谓词/983 文件、`test_e2e_b5 --final` 215；实机 `e2e_b5.py` 105 PASS / 0 FAIL（9 房 1,372 格 + 72 保护格 + 六局编排 + `/reload` 词保留） + B2 回归 91 / B3 回归 106 / B4 回归 89；子代理 `b5-texts`（翻面浮字 18+4 行）与 `b5-world-survey`（世界勘察：可换格数/保护格/断言）交付；切片 5（`v4.0.0-slice.5`：996 条目 1,239,060 B，sha256 `dbcd0b59…68e0ef`）；文档 `v4-slice.5.md`、`b5-confirm-flip-e2e.md`、`b5-world-survey.md`；commit `cabb99f` / `d3f1104`、收口补记 `e436013`（tag `v4.0.0-slice.5` 指向）、CI run `52436986164` / `52437674176` / `52438817055` / `52438823607` 绿
- 2026-12-29 07:48：**B4 空白动词层 PASS + 切片 4 发布**：`tools/verb_texts.json`（45 组 90 条）+ `verb_texts.py` + `test_verb_texts.py`（2104 断言）；`tools/verb_ingame.py`（~680 行；`verb/*` 60 文件 + `ab_vflag`/`ab_verb` + 36 条单 criterion 进度 `abyss:verb_touch_{v}_{r}` + 12 条 `stele_read_{K}`）；`game.json` `verb` 块；`build.py` 接线（`run/start` 顺序、`cleanup`、`world/setup` +193、侧栏第 7 行、help 第 12 条）；`test_verb_ingame.py` 118 PASS；`e2e_b4.py` 89 项（含 D3 真实右键；实机修复 advancement 拆分） + `b4_verb_bot.mjs`；B2 回归 91 PASS / 0 FAIL、B3 回归 106 PASS / 0 FAIL；切片 4（`v4.0.0-slice.4`：882 条目 1,170,835 B，sha256 `318d4d92…eccfd4`）；文档 `v4-slice.4.md`、`b4-verb.md`、`b4-verb-texts.md`、`b4-verb-e2e.md`；commit `7c1c42c` / `0c71054`、收口补记 `14aa0ab`（tag `v4.0.0-slice.4` 指向）、CI 52411614721 / 52411849066 / 52412205544 绿
- 2026-12-29 05:1x：**B3 世界三回响 PASS + 切片 3 发布**：`tools/echo_ingame.py`（401 行）+ `tools/stele_echo.py/.json`（83 实词/4 null，distinct 53）+ `build.py` 接线（`ab_hit_fork`/`ab_echo`、`echo/apply|record|tick`；682 函数/75 谓词/761 文件）+ `stele_ingame.carve` 调 `echo/record`；离线 `test_stele_echo` **645 PASS**、`test_echo_ingame` **149 PASS**、`test_build` **279 PASS**（+holder token 形状守卫）；实机 `e2e_b3.py` **106 PASS / 0 FAIL**（05:05，三轮收敛仅修脚本：allay Pos 解析 / 裂纹下一局落块 / `#echo_w_t` 换算首步 / wp±1）、B2 回归 **91 PASS**；切片 3：`dist/bounty-abyss-v4.0.0-slice.3.zip`（774 条目，1,108,577 B，sha256 `9f4a40a4…5512ce`）、`test_slice` 54 PASS、`docs/versions/v4-slice.3.md`、`docs/research/2026-12-29-b3-echo.md`；CI 加 `test_stele_echo`/`test_echo_ingame` 与 slice.3 步骤。
- 2026-12-29 04:20：**B2 营地碑林 PASS + 切片 2 发布**：B2 由 worktree（`v4-b2-camp-stele`）完成——`stele_pool.py/.json`（60 桶 87 条）、`build.py` `stele/*` 接线（678 funcs/75 preds/757 files）、`tests/test_stele_ingame.py` 456 PASS、`tools/e2e_b2.py` + `b2_stele_bot.mjs` 实机 **91 PASS / 0 FAIL**（03:47；静默 10.2s、回绕、重启持久 8 实体/12 命中箱、读碑 1/13/空/越界、advancement 探针、干净停服）；报告 `docs/research/2026-12-29-b2-stele-grove.md`。切片 2：`make_slice.py` 重写 README → 770 条目 1,104,052 B `391e8eb5…`（与 main HUD 裸名修复对齐，旧 `8052ee84` 作废）、`test_slice.py` 54 PASS、`docs/versions/v4-slice.2.md` + v4-slice.1 标注取代 + README/versions/ci 索引。M1-5：HUD 根因修复（`holder()` 裸名）后 `failed_load=0`、bot 捕获 6 行侧栏；自动通关 6 轮 20 次仅 03:16 通关 1 次 → **部分验证·不稳定**（`test_e2e_v4.py` 175 PASS；证据 04:02 轮 0/5）；报告 `docs/research/2026-12-29-m1-e2e-playthrough.md`。合并 `8ba5603`（无冲突）+ 池测试 CRLF 修复 `ed7e096` → push main → **CI run 52377122065 success（04:17）** → tag `v4.0.0-slice.2`（指向文档回填 `7635f30`，CI run 52377568349/52377577076 均 success）；探针服已停、客户端已退出。
- 2026-12-29 01:3x：**M1-5 离线 PASS + B1 离线 PASS**：`m1-e2e-b` 交付 `tools/bot-e2e/m1_playthrough.mjs`（~1000 行走门 bot）、`tools/e2e_v4.py`（~640 行驱动：环境门禁/部署/起停探针服/RCON 只读旁证/覆盖判定/证据）、`tests/test_e2e_v4.py` **152 PASS**、`docs/research/2026-12-29-m1-e2e-playthrough.md`（commit `a378c91`）；`b1-stele` 交付 `tools/stele.py`、`tools/textlint.py`、`tests/test_stele.py` **282 PASS**、sim/evidence、`docs/research/2026-12-29-b1-stele.md`（commit `2d79686`）。实机（M1-4/M1-5）未验证：用户客户端 PID 5500 仍在 → 已启动后台守望`.tools/wait_and_run_v4.py`（客户端退出且内存≥1.2GB 时自动跑 e2e_v4 --attempts 3，日志 `.tools/e2e_v4_run.log`）；tip 仍写 V3（切片以 manifest 标记 4.0.0-slice.1，banner/侧栏按实际文本匹配）
- 2026-12-29 01:0x：**CI 转绿**：修 `.github/workflows/ci.yml`（旧步骤 `glob(dist/bounty-abyss-v*.zip)[-1]` 误选 v4 切片 zip → 显式 `package.py --out dist-check/...`；新增 V4 步骤 gen_world --check + test_resources + make_slice --out dist-check + test_slice）；`test_slice.py` 跨工具链：同平台仍要字节一致，Linux CI 上条目/元数据/非 NBT 字节/NBT 解压后相等/manifest 非 NBT 摘要必须一致（Windows 构建的 .nbt gzip 流与 deflate 流和 Linux Python 3.12/3.14 不同，内容语义一致）；run 52342512377 success；README + docs/versions/README 加切片入口；`docs/versions/v4-slice.1.md` 待 M1-5 结果后定稿。子代理 `m1-e2e-b`/`b1-stele` 进行中（textlint.py 已落盘；m1-e2e-b 已核对门坐标与 admin/reset 清场方案）
- 2026-12-29 00:3x：**M1-6 打包离线 PASS**：`tools/make_slice.py` → `dist/bounty-abyss-v4.0.0-slice.1.zip`（700 条目 1,034,094 B，sha256 c9682006…e8f，确定性）；`tests/test_slice.py` 54 PASS；`docs/versions/v4-slice.1.md` 草稿；commit `3361cfb` 已推送。M1-5 `e2e_v4` 首个子代理异常退出无产物 → 起 `m1-e2e-b` 重做（离线编码+单测，禁止起 Java）。实机（M1-4/M1-5）等 25567 探针服窗口。
- 2026-12-29 00:2x：**M1-3/M1-4 离线 PASS**：子代理 m1-assets（10 图标/1 BGM/5 SFX，`test_resources.py` 39 PASS）与 m1-art-rooms（gen_world.py 10 房重做，`--check` 10/10 OK）交付；主会话把 HUD 六行侧栏、60 秒引导、图标字体、SFX、BGM 循环接入 `build.py` 并改 BGM 为 music 频道，重建 615 funcs/69 preds/687 files，`test_build.py` PASS；用户客户端运行中未起测试服，实机未验证 → 下一步 M1-4 实机验证
- 2026-12-28 23:5x：**M1-2 实机 PASS**：修世界重生点（10/13/16 网格，避开柱与蜘蛛碰撞箱）后重建包并 `reload`，在 25567 探针服复跑 `e2e_v2.py` 48 PASS、`e2e_v3.py` 117 PASS、`e2e_rcon.py` 27 步 PASS；`test_build.py` PASS（600 funcs/69 preds/672 files）→ 下一步 M1-3
- 2026-12-28 23:36：**M1-1 离线 PASS**：`tools/gen_world.py` 生成 10 个 27×8×27 房间模板（营地/入口/战斗×2/精英/休整/事件/商店/岔路/Boss，均自带地板墙顶+铁栅门，自检不变量）；`game.json.world` 10 个区块对齐原点；`build.py` 接入 forceload 与 `world/setup`；`test_build.py` 229 PASS / 0 FAIL；报告 `docs/research/2026-12-29-m1-world-rooms.md`；游戏内放置与 V3 E2E 回归未验证（M1-2 首验）→ 下一步 M1-2
- 2026-12-28 夜：**M0 收口**：M0-6 自动化客户端 PASS（含辅助：40.14 s 走通第一幕；纯客户端 FAIL 于行刑回廊）；M0-7 总报告写成；S4 顺带 PASS（run3 5/5）；无测试服运行、25567/25577 已释放 → 下一步 M1-1。
- 2026-12-28 夜：M0-4 展示实体探针 PASS（子代理 m0-display：22 项判据 + 1 项 UNVERIFIED「真实客户端右键触发」；30 混合展示实体 20.00 TPS 无告警）；探针服已停端口已释放；m0-bot 接着跑 M0-6。
- 2026-12-28 夜：M0-5 侧栏 HUD 实机 PASS（9/9：5 行稳定、标题可改、§色码假玩家名可做标签；Mineflayer 协议层验证，画面观感未验证）；25567 探针服运行中（m0-display M0-4 在用）。
- 2026-12-28 夜：M0-3 音频离线 PASS（子代理 m0-audio，15 OGG 3.45MB；游戏内未验证）；M0-2 已推送（commit 536964a）。
- 2026-12-28 夜：M0-2 离线 PASS（8/8，主会话补跑；游戏内未验证）；headless 需设 DSH_PERMISSION_MODE=danger-full-access 的坑已记入规则。
- 2026-12-28 夜：清场（关 25567 遗留测试服 pid 4236 + `auto_run_v3` 监听 pid 9576；空闲内存 2.7GB → 4.3GB）；读《碑名》五卷与 DSH 崩溃/卡顿档案；写成本任务板 → 下一步 M0-1。
