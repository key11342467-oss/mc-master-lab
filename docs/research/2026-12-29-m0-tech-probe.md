# 2026-12-29 · M0 试金石总报告（V4 技术验证）

> 结论先行：**M0-1 / M0-2 / M0-3 / M0-4 / M0-5 全部通过（各有未验证项，见下表）；M0-6 自动化客户端 PASS（含 RCON 辅助），纯客户端未通过。** Gate 满足：可以进入 M1 第一幕切片。所有实测均在 2026-12-28 22:40–23:27 完成；当前无测试服运行（仅用户客户端 Java PID 5500），25567/25577 已释放。

## 1. 依据与判据

- 任务来源：`docs/plans/2026-12-28-v4-taskboard.md` 卷零 M0-1…M0-7 与 Gate（M0-1、M0-2、M0-4 至少经降级方案可用；否则调整 M1 范围）。
- 红线：不碰 DSH 安装层/profile/插件；同时最多 1 个测试服（`-Xmx1G`）；用户客户端在跑时不强杀；测完 `stop`；不提交 `.tools/`。
- 逐项判据见各分报告（下表的「报告」列）。

## 2. 总表（判据 → 实测 → 结论）

| 项 | 实测（关键数字） | 结论 | 未验证 / 遗留 | 报告 |
|---|---|---|---|---|
| M0-1 结构模板 | 纯 Python 生成 `abyss:probe_room`（2210 B gzip，DataVersion 3465），实机 `/place template` 落地，800 格全量比对 `Test passed, count: 800`，二次放置覆盖干净 | **PASS**（离线+实机） | `/reload` 热加载结构未验；build.py `write_pack` 会 rmtree `pack/`，M1 需接入构建 | `docs/research/2026-12-28-m0-structure-probe.md` |
| M0-2 资源包 | 10 个图标 + 80×32 图标表 + 2 张贴图 + `custom_model_data` + `font/default.json` bitmap（U+E000..U+E009）；`resources.zip` 18 条目 7164 B；离线校验 8/8 PASS | **PASS（离线）** | **游戏内 `world/resources.zip` 自动加载与重进存档未验证**（M1 实机必验）；降级：手动 resourcepacks / 服务端 resource-pack URL | `docs/research/2026-12-29-m0-resourcepack-probe.md` |
| M0-3 声音 | 5 首 BGM（41.1–53.3 s 立体声，循环接缝测试 PASS）+ 10 SFX；PCM 确定性 15/15 maxdiff=0；3.45 MB | **PASS（离线）** | 游戏内 `/playsound` 与循环听感未验证；sounds.json 无官方 loop 字段（只能按 tick 重触发）；复现需 `soundfile` 装到 `%TEMP%\m0-audio-deps` | `docs/research/2026-12-28-m0-audio-probe.md` |
| M0-4 展示实体 | 22 项判据 PASS（6 个标本 summon/NBT 全对；30 个混合展示实体 10 s 窗口 `gametime` 200 ticks/10.000 s = **20.00 TPS** 无告警；advancement 检测 `player_hurt_entity` 可用；`execute if data` 读 interaction NBT 可用） | **PASS**（1 项未验证） | **真实客户端右键触发 `player_interacted_with_entity` 未验证**（Carpet `use` 不走网络包；字节码推断可触发）；降级：盔甲架/告示牌/展示框 | `docs/research/2026-12-28-m0-display-probe.md` |
| M0-5 侧栏 HUD | 9/9 PASS：5 行（阶段 12 / 金币 80 / 印记 45 / 遗物 3 / 连杀 7）在落定快照稳定；初标题与改名客户端都读到；`§` 色码假玩家名可做标签 | **PASS**（协议层） | 画面观感（颜色/位置）未验证；侧栏按分数降序，V4 需定固定行序 | `docs/research/2026-12-29-m0-hud-probe.md` |
| M0-6 自动化客户端 | Mineflayer 4.39.1 离线登录/聊天/标题/actionbar/trigger 全 PASS；**脚本自动走通第一幕 PASS（含辅助）**：40.14 s 从 `ab_start` 到第二幕奖励选牌（RCON act=2 stage=1 phase=2 dmode=2 kills=13）；辅助 12 条（resistance III×1、回血×4、RCON damage×7 命中 4 次共 40 伤） | **PASS（含辅助）** / **纯客户端 FAIL** | 纯客户端在「行刑回廊」变体 15.54 s 阵亡（4 击杀）；截图未验证（无渲染器）；仅测第一幕到第二幕止；单次实测未统计成功率；`at_lobby` None 守卫为跑后修改仅 py_compile | `docs/research/2026-12-29-m0-bot-playthrough.md`、`tools/bot-e2e/evidence/2026-12-28-m0-playthrough*.{txt,jsonl}` |
| M0-7 总报告 | 本文件 | **PASS**（文档） | 真人实机观感与 M1 实机（资源包/声音/右键）留给 M1-4/M1-5 验证 | 本文件 |

**旧原型两项失败已修复（S4 顺带完成）**：actionbar 走独立 `action_bar` 包（mineflayer 高层事件收不到，改监听 `bot._client.on('action_bar')`）；击杀归因链路修复后 run3 5/5 PASS（`#run ab_kills` 0→1、`AbyssBot e2e_kills` 0→1、`attack_end=target_dead`）。见 `docs/research/2026-12-28-client-e2e.md`、`tools/bot-e2e/README.md`。遗留：`block.beacon.activate` 在 bot 侧未观察到（未定位，不影响功能）。

## 3. 探针过程中查明的 1.20.1 事实（写 build 时直接用）

- 结构 NBT：gzip 根复合（无名字），`DataVersion=3465`，`size/palette/blocks/entities`；`pos` 是 0 基偏移；`/place template <id> <pos>` 锚定 (0,0,0)，占用 pos..pos+size-1；显式空气会覆盖；palette 单数格式可用。
- 展示实体：`item_display` 用小写 `item`/`transformation`；`interaction` 没有布尔 `attack` 字段；整数坐标实体 Pos 会变成 `n+0.5`；Carpet 假人名实际小写（记分板名字大小写敏感）。
- 侧栏 HUD：`scoreboard players set "§6金币" <obj> <score>` 成功且返回 `Set [...]`（非空 ≠ 失败）；客户端登录时分数包逐条到达（1..5 行中间态正常）；`scoreboard objectives modify <obj> displayname {...}` 可热改。
- Mineflayer：1.20.1 actionbar 在 `action_bar` 包；击杀归因需解决攻击链路；同一时间只允许一名 `ab_owner`（并发 bot 会抢 owner，跑前确认 `list` 为空且 `#run ab_phase`=0）。
- 数据包对 RCON 的反应：`/trigger` 只能由玩家执行；`scoreboard players set` 的返回文本不能当作失败判据。
- **M1 必验项清单**：存档 `resources.zip` 自动加载与重进生效（真实客户端）；`/playsound` 循环听感；真实客户端右键 interaction 触发 advancement；HUD 画面观感；纯客户端战斗 AI（M1-5 的 e2e_v4 若要用辅助，须如实标注）。

## 4. 下一步（M1 第一幕切片）

- 按任务板卷一是 6 项：M1-1 世界化坐标（营地 + 入口 + 战斗×2 + 精英 + 休整 + 事件 + 商店 + 岔路大厅 + Boss）、M1-2 房间切换（phase 6 走门/interaction/踏板 + `/trigger` 兜底 + V3 E2E 回归）、M1-3 首幕美术（10 模板 + 10 图标 + 1 BGM + 5 SFX）、M1-4 HUD+60 秒引导、M1-5 e2e_v4、M1-6 切片发布 `v4.0.0-slice.1`。
- 设计约束：不重构 V3 规则引擎；世界化=在现有 run 流程上加房间层+表现层；先做透一个房间的完整体验再复制；卷三再铺三幕九区。
- 施工要点（来自 M0）：`gen_world.py` 生成 10 个房间模板；`build.py write_pack` 接入结构生成（现在会清空 pack/）；HUD 用 `ab_hud` objective + 假玩家色名行、固定行序待定；房间切换可复用 `player_hurt_entity` / `execute if data` 检测踏板/点击。
