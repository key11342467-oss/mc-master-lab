# 2026-12-29 · e2e_v4 自动通关稳定性 + 探针服重建（第 6 轮并行线 C）

> 结论先行：**PASS（探针服重建 + 基线 + 3 处 bot 修复 + driver 2 处健壮性修复；改动后 3 轮均覆盖 PASS、7/7 attempts 通关，事件识别 0/4 → 3/3 智能命中）**。原 `.tools/probe-server`、`.tools/rcon.py`、`tools/bot-e2e/node_modules` 均被清理，已全部恢复/回退；离线单测全绿；未改 `game.json/pack/build.py/gen_world.py/make_slice.py/dist`。需要说明：基线本身在重建服上 3/3 轮通过（04:08 回退版 bot 首次实机复跑），改动后同样 3/3 轮通过且 7/7 attempts 通关，改动主要修掉确定性缺陷（事件 fallback、stale playerdata 卡死、探针服夜间自然怪、reroll 无上限），**未提速**（改动后均轮耗时 258.9s vs 基线 194.5s，因 fix-r3 用了 3 次 attempt）。

## 1. 依据来源与成功判据

依据来源：
- 任务板 `docs/plans/2026-12-28-v4-taskboard.md` 指针⑤：「`e2e_v4` 自动通关稳定性（实机 6 轮 20 次仅 1 次通关）独立 TODO」；委派卡 `.tools/round-6/delegation-card.md` 线 C。
- 历史报告 `docs/research/2026-12-29-m1-e2e-playthrough.md`：R3 03:16 首轮 1/3 PASS（证据被覆盖）；R4–R8 连续 0 通关；04:08 回退“门口预吃”恢复“战斗房 2 苹果”策略后未再实机复跑。
- 代码：`projects/bounty-abyss/tools/e2e_v4.py`、`tools/bot-e2e/m1_playthrough.mjs`、`projects/bounty-abyss/tests/test_e2e_v4.py`。
- 实测环境：开工时 `.tools/` 仅 `_b8_patch10.py`/`round-6`/空日志；`e2e_v4.py` 依赖 `SERVER_DIR=.tools/probe-server` 与 `from rcon import Rcon`；bot 依赖 `mineflayer@4.39.1`（`package-lock.json` 锁定）。

成功判据：
1. 探针服恢复：`e2e_v4.py --dry-check` OK；真实起服、bot ready 并完成 attempt。
2. 基线：改动前同参数 `--attempts 5` 至少一组完整数据（尝试/通关/覆盖/耗时/失败分类/证据）。
3. 改动 + 复跑：不改禁止文件；同参数复跑，有「基线 vs 改动后」对比。
4. 证据 `tests/evidence/v4-e2e-*` + 本报告；`test_e2e_v4.py` 全绿（含新增离线校验）。
5. 收尾：RCON stop、端口 25567/25577 释放、无残留 java / bot node。

## 2. 探针服重建（PASS）

| 项 | 实测 |
|---|---|
| 目录 | `D:\Workspace\Mcproj\.tools\probe-server`（gitignore） |
| Fabric installer | `https://maven.fabricmc.net/net/fabricmc/fabric-installer/2.0.1/fabric-installer-2.0.1.jar`（310,216 B，SHA256 `156F5DAF…E2715F71`） |
| 安装命令 | `java.exe -jar fabric-installer-2.0.1.jar server -mcversion 1.20.1 -downloadMinecraft -dir .tools\probe-server` → Fabric Loader **0.20.1**、`server.jar` 47,791,053 B（SHA256 `3AF73A9D…21B79E0`）、`fabric-server-launch.jar`、`libraries/` |
| Fabric API | Modrinth `fabric-api` 首个 1.20.1 版 **0.92.13+1.20.1** → `mods/fabric-api-0.92.13+1.20.1.jar`（2,137,259 B，`https://cdn.modrinth.com/data/P7dR8mSH/versions/yrEIcolH/fabric-api-0.92.13%2B1.20.1.jar`） |
| Carpet | Modrinth `carpet`（TQTTVgYE）唯一 1.20.1 版 **1.4.112+v230608** → `mods/fabric-carpet-1.20-1.4.112+v230608.jar`（1,577,482 B，`https://cdn.modrinth.com/data/TQTTVgYE/versions/K0Wj117C/fabric-carpet-1.20-1.4.112%2Bv230608.jar`） |
| eula | 首次起服生成 `eula.txt` 后改 `eula=true` |
| 世界 | `bounty-demo-v3-world-20261228`；`level-type=minecraft\:flat`，显式 `generator-settings={"biome":"minecraft:plains","layers":[bedrock 1, dirt 2, grass_block 1],"structures":{"structures":{}}}`（初始 `{}` 会报 `No key layers in MapLike[{}]` 并回退，删除重建世界后无该错误） |
| server.properties | `server-port=25567`、`enable-rcon=true`、`rcon.port=25577`、`rcon.password=probe_local_20261227`、`level-name=bounty-demo-v3-world-20261228`、`online-mode=false`、`spawn-protection=0`、`difficulty=easy`（服务端默认）、`gamemode=survival`、`max-players=5`、`view-distance=8`、`simulation-distance=6`、`allow-flight=true`、`sync-chunk-writes=false`、`spawn-monsters=false`、`spawn-animals=false` |
| 启动 | `java.exe -Xmx1G -XX:MaxMetaspaceSize=256M -XX:+UseG1GC -jar fabric-server-launch.jar nogui`（日志实测加载 46 个 mod，含 carpet / fabric-api） |

被清理的本地依赖与恢复：
- `.tools/rcon.py` 缺失 → 最小 RCON 客户端放 `.tools/probe-server/rcon.py`；`e2e_v4.py::RconSession.connect` 依次把 `ROOT/.tools`、`SERVER_DIR` 加入 `sys.path`（未越界新建 `.tools/rcon.py`；`run_e2e.py` 等其它脚本如要复用需主会话补 `.tools/rcon.py`）。
- `tools/bot-e2e/node_modules` 缺失 → `npm.cmd ci --no-audit --no-fund`（91 包，mineflayer 4.39.1）。

探针服维护（本轮踩到的两个坑，写进报告）：
1. **夜间自然刷怪污染**：世界时间约 17:01 入夜后，自然生成的僵尸/骷髅/蜘蛛/苦力怕出现在 y=-60 地表与暗角，bot 的 `hostiles()` 只算水平距离 → 把地表怪算作目标、在房内与未打标签（无 `ab_enemy`）的残留怪缠斗（17:02–17:14 的首批改动后数据因此作废）。修复：`spawn-monsters=false`+`spawn-animals=false`，RCON 持久化 `gamerule doMobSpawning false`、`doDaylightCycle false`、`time set 6000`，清理地表 17 只 + 房内 18 只残留自然怪。基线 3 轮全部发生在白天（基线日志无 creeper 等非数据包怪击杀），不受影响。
2. **stale playerdata 卡死**：离线玩家断线位置保存在 `playerdata/<uuid>.dat`；若上一轮在房间/战斗中被中断，下一轮同名 bot 登录直接出生在 `combat_a`，bot 把 `room != camp` 当作已开始而不发 `/trigger ab_start`，空转到超时。修复：driver 启动前按离线 UUID（`md5("OfflinePlayer:"+name)`）删除计划用户名的 `.dat/.dat_old`（只删计划内用户名，不动他人）；r3 启动日志实测删除 2 个 stale 文件。

## 3. 基线（改动前 04:08 版 bot，同参数 `--attempts 5`）

冒烟（`--once`，prefix `v4-e2e-stability-smoke`）：1 次 attempt `defeat_boss` 158.9s；3 次 fork reroll；事件 `event_unknown` 走 fallback；进 Boss 时 HP 9.59 且 **0 苹果**（combat_b 吃完 2 个 + 事件掉 4 HP）；Boss 战 8.7s 阵亡。

| 轮 | 结果 | 总耗时 | attempts | attempt 明细（outcome/耗时/路线/reroll/事件/Boss 入场 HP/入场苹果/Boss 战） | 覆盖 |
|---|---|---|---|---|---|
| base-r1 | PASS | 203.2s | 2 | a1 goal 97.7s event r1 fallback 17.73 1个 17.2s；a2 goal 72.9s shop r0 — 19.44 1个 23.2s | 6/6 |
| base-r2 | PASS | 215.5s | 2 | a1 goal 95.7s event r1 fallback 18.33 1个 16.3s；a2 goal 87.7s shop r1 — 20 1个 14.1s | 6/6 |
| base-r3 | PASS | 164.8s | 2 | a1 goal 56.8s event r0 fallback 20 0个 12.7s；a2 goal 67.7s shop r0 — 24 1个 22.0s | 6/6 |

基线合计（3 轮正式）：覆盖 **3/3 PASS**；attempt 通关 **6/6**（合并 smoke 7 次 6 通关 = 85.7%）；失败分类 `goal=6, defeat_boss=1`；事件选择 **0/4 智能**（4 次全 `fallback/event_unknown`）；Boss 入场 0 苹果 2 次（r3-a1 靠 3×狂怒 硬杀、smoke 阵亡）；Boss 战 8.7–23.2s；reroll 0–3 次/次。

## 4. 失败分类与根因

| 失败分类 | 次数（基线） | 根因 |
|---|---|---|
| `defeat_boss`（Boss 0 苹果/弱构筑入场） | smoke 1；正式 0 | ① 事件名识别失效：`event/show/N` 的 `【事件名】` 整行消息比“奇遇”标题/选项提示早 0.1–1.5s 到达（此时 `event_open` 未触发、房间还是 fork），旧代码 `if (event.active || room==event)` 丢弃 → 永远 fallback 选项 1（smoke 石碑低语白掉 4 HP）；② combat_b 在 2 苹果规则下可把两个都吃完；③ Boss 房长风筝（600–800ms/刀）把战斗拖到 14–23s，狂暴后 2 干尸持续磨血。 |
| 超时/卡死（隐藏） | 0（正式） | 中断后 stale playerdata 让同名 bot 出生在房内空转（本轮修）；夜间自然怪混入（本轮修探针服）。 |
| 覆盖缺 event/shop | 0 | fork 随机三选一缺目标节点时靠合法 abandon+reroll 重开；上限 4 时最坏 160s+。 |

## 5. 改动

`tools/bot-e2e/m1_playthrough.mjs`：
1. **事件名悬挂**：`parseEventName` 改为匹配整行 `【…】`（仅 12 个 `event/show` 使用该格式）；任意时刻记录 `pendingEvent{name,at}`，`openEvent()` 与 `doPick()` 用 `currentEventName()`（10s 内有效）取用，`event_pick`/`run_restart` 清空；`event_open` 带 `event` 字段、`event_name` 带 `pending`。
2. **苹果保底**：combat_b/路线房 `apples>=2 && hp<=16` 只用 1 个；剩 1 个时仅 `hp<=11`（且 `meleeNear<=2 || hp<=11`）才吃；第一幕仅 `apples>=2 && hp<=10` 或 `apples===1 && hp<=6` 才吃（阈值由旧 13/10/8 调整）。
3. **`--fork-restarts` 默认 4 → 2**：每次 reroll 重打 combat_a+combat_b 约 30s 且再暴露一次死亡风险；缺失节点交给 driver 自适应 attempt。
4. **Boss 战压上输出**：Boss 房每刀后撤由 600–800ms 改为 **180ms**（`if (bossRoom) retreatMs = 180`），缩短 Boss 战、减少狂暴后磨血。

`projects/bounty-abyss/tools/e2e_v4.py`：
- `RconSession.connect` 增加 `SERVER_DIR` 回退路径（`.tools/rcon.py` 被清理时可用）。
- 新增 `offline_uuid` + `clean_stale_playerdata`：启动前删除计划用户名 stale playerdata；覆盖 PASS 时另存 `v4-e2e-playthrough-pass.txt`。
- 新增纯函数 `classify_attempt(events, outcome)`（`goal/timeout/defeat_boss/defeat_stage2/defeat_stage1/defeat_<room>/error_<reason>`），写入每条 attempt 证据、`attempt classes` 汇总与最终打印。
- 文案/计划输出同步 fork reroll 默认 2 与 playerdata 清理。

`projects/bounty-abyss/tests/test_e2e_v4.py`：更新 R4 标记；新增 R5 标记（事件悬挂/苹果阈值/reroll 默认 2/Boss 180ms/playerdata）；`classify_attempt` 8 例、`offline_uuid` 向量 `1b0a832d-29de-33bb-864d-b8666e93b7fd`、`clean_stale_playerdata` 临时目录用例、rcon 回退路径断言、稳定性报告/汇总 JSON/基线+改动后快照交付检查。

未改：`game.json`、`pack/**`、`build.py`、`gen_world.py`、`make_slice.py`、`dist/**`、`test_slice.py`、README、任务板、CI。

## 6. 改动后复跑（同参数 `--attempts 5`，探针服已关自然刷怪并固定白天）

| 轮 | 结果 | 总耗时 | attempts | attempt 明细（outcome/耗时/路线/reroll/事件/Boss 入场 HP/入场苹果/Boss 战） | 覆盖 |
|---|---|---|---|---|---|
| fix-r1 | PASS | 274.5s | 2 | a1 goal 105.7s event r1 smart 荆棘之门 12 1个 18.5s；a2 goal 93.3s shop r1 — 20 0个 11.7s（4×狂怒/圣泉） | 6/6 |
| fix-r2 | PASS | 190.6s | 2 | a1 goal 60.2s event r0 smart 受伤的冒险者 20 1个 13.7s；a2 goal 64.2s shop r0 — 24 1个 15.6s | 6/6 |
| fix-r3 | PASS | 311.6s | 3 | a1 goal 62.0s event r0 smart 失落宝箱 20 1个 14.9s；a2 goal 128.4s shop r2 两次缺 shop→fallback rest — 18.41 0个 13.5s（3.45 HP 过关）；a3 goal 61.7s 自适应 shop r0 — 23.36 2个 16.3s（shop_bought 1） | 6/6 |

改动后合计（3 轮 7 次 attempt）：覆盖 **3/3 PASS**；attempt 通关 **7/7**；失败分类 `goal=7`；事件选择 **3/3 智能**（`荆棘之门/受伤的冒险者/失落宝箱`，0 次 `event_unknown`，`event_name/event_open/event_pick` 均带事件名与 `policy=smart`）；Boss 入场 0 苹果 3 次全部通关（`apples@boss=[1,0,1,1,0,2]`）；Boss 战 11.7–18.5s（基线 8.7–23.2s）；reroll 最多 2 次（fix-r3 a2 连续两次缺 shop，按上限 2 停手走 fallback rest 仍通关，再由自适应 attempt 3 补 shop）；attempt 耗时 60.2–128.4s；均轮耗时 258.9s（基线 194.5s，受 fix-r3 多一次 attempt 影响，不宣称提速）。

### 6.1 fix-r3 说明（自适应与 reroll 上限实例）
- a1：event 偏好，0 reroll；`失落宝箱` 用 smart 规则（HP≥17 选 1）→ Boss 20 HP 入场、14.9s 击杀。
- a2：shop 偏好，连续两次 fork 未出现 shop（概率约 0.4³=6.4%）；`--fork-restarts 2` 到上限后不再重开，fallback 选 slot1（休整）→ 18.41 HP 进 Boss、0 苹果、13.5s 击杀（剩 3.45 HP）。这次 attempt 不计 shop 覆盖。
- a3：driver 自适应把 attempt 3 从 `any` 改为 `shop`；一次拿到 shop，买 1 件遗物（`shop_bought=1`），Boss 23.36 HP + 2 苹果入场，16.3s 击杀 → 覆盖 6/6 PASS。
- r3 启动日志：`stale playerdata removed (2): 1b0a832d-….dat, 790f5a44-….dat`（上一轮同名玩家保存位置被清）。
- 3 轮服务端日志均在启动/reload 后出现 1 次 `Can't keep up!`（如 `Running 5352ms`，`tps_min≈3.7` 是静态估计），发生在机器人开始前，Boss 战期间无卡顿记录；未阻塞通关。

## 7. 判据 → 实测 → 结论

| 判据 | 实测 | 结论 |
|---|---|---|
| 探针服重建 + dry-check | 46 mods 加载（carpet/fabric-api），`--dry-check` → `DRY-CHECK: OK`；`Done 8.1s`；RCON 正常；端口释放 | PASS |
| 真实起服 + 至少一次 run | smoke `--once` bot ready +2.6s 完成 1 attempt；正式轮 5 组 × 2 attempts | PASS |
| 基线数据 | 3 轮 `--attempts 5`：3/3 覆盖 PASS、6/6 通关、事件 0/4 智能、smoke defeat_boss（0 苹果/fallback） | PASS |
| 修复 + 同参数复跑 | 3 轮全部覆盖 PASS、7/7 attempts goal；事件 3/3 smart；苹果/Boss 战/reroll/playerdata 修复生效 | PASS（详见 §6/§6.1） |
| 离线回归 | `node --check` OK；`test_e2e_v4.py` 196 PASS / 0 FAIL（含新增 R5 校验与汇总证据） | PASS |
| 边界（未写禁止文件） | `git status` 仅允许清单内文件；`.tools/**`、`node_modules` 被 gitignore | PASS |
| 收尾 | RCON stop，端口 25567/25577 无监听，无 java/javaw 与 bot node 残留 | PASS |

## 8. 未验证 / 遗留 / 回退

- **真实客户端画面/听感**：仍未验证（本驱动只做协议层；HUD/音效为协议包捕获）。
- **样本量**：改动后 3 轮 7 次 attempt（7/7 通关）样本仍有限；历史上「6 轮 20 次 1 通关」的波动主要来自随机秘卷/事件/战斗房组合，本报告不宣称“任何构筑都能通关”。改动前 smoke 的 `defeat_boss`（事件 fallback + 0 苹果入场）是真实失败样本，但其随机种子不可复现，改动后未做同种子对照，只证明缺陷已按机制修复且 3 轮新样本全过。
- **耗时**：改动后均轮 258.9s > 基线 194.5s（fix-r3 3 次 attempt、fix-r1 慢启动）；本改动不以提速为目标；若主会话要求更快，可把 `fork-restarts` 降到 1 或让 `any` 更早路由，但需另测覆盖率。
- **探针服配置依赖**：必须保留 `spawn-monsters=false` / `spawn-animals=false` 与 `doMobSpawning=false`、`doDaylightCycle=false`、`time 6000`，否则入夜后自然怪会污染 bot（`hostiles()` 只按水平距离筛选）。若主会话重建探针服，需按 §2 重放这些设置。
- **`.tools/rcon.py` 未创建**（严格遵守可写边界）：`run_e2e.py` 等仍直接 `from rcon import Rcon` 的旧脚本需主会话自行补文件或同样加 `SERVER_DIR` 回退。
- **事件选择规则未重估**：`荆棘之门` 在 HP≥18 时仍选 -8HP/+16g（fix-r1 a1 因此 12 HP 进 Boss 并险胜）；其余事件规则沿用旧表。可继续观察是否下调该阈值。
- **Boss 后撤 180ms**：让 fix-r1 a1 在 12 HP 入场时 18.5s 过关，但更激进的站桩是否对所有构筑都更优未做 A/B 大样本；回退方式：把 `if (bossRoom) retreatMs = 180` 改回 `(bot.health <= 9 || apples === 0) ? 800 : 600`。
- **证据覆盖**：历史 04:02 的 `v4-e2e-playthrough.txt` 已被本轮运行覆盖；旧 `v4-e2e-attempt*.jsonl` 仍保留在 evidence。本轮基线/改动后快照均另存 `v4-e2e-stability-baseline-r*.txt` / `v4-e2e-stability-fixed-r*.txt` 与 `v4-e2e-playthrough-pass.txt`。

## 9. 产物

- `.tools/probe-server/**`（Fabric 1.20.1 + Fabric API 0.92.13 + Carpet 1.4.112 + 平坦世界 + `rcon.py` + `server.properties`）
- `tools/bot-e2e/m1_playthrough.mjs`、`projects/bounty-abyss/tools/e2e_v4.py`、`projects/bounty-abyss/tests/test_e2e_v4.py`
- `projects/bounty-abyss/tests/evidence/v4-e2e-stability-{base,base2,base3,fix,fix2,fix3,smoke}-*`、`v4-e2e-stability-{baseline,fixed}-r*.txt`、`v4-e2e-stability-summary.json`、`v4-e2e-playthrough.txt`、`v4-e2e-playthrough-pass.txt`
- 本报告；结果 `.tools/round-6/e2e-v4-result.md`
