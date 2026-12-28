# 2026-12-29 路 M1-2 世界房间切换（V4 世界化第二步）

> 结论先行：**M1-2 实机 PASS**（2026-12-28 23:5x，探针服 `25567`）。`ab_phase 6` 走进下一个房间生效；10 个房间模板在实机通过 `/place template` 放置；`run/start` 进入口，阶段 1→战斗 A、阶段 2→战斗 B、第 2 波后进岔路大厅，路线进战斗/精英/休整/事件/商店各房，首领进 Boss 房；`/trigger ab_pick*` 触发兜底保留。V3 全部 E2E 回归通过。

## 1. 做了什么

- **流程改造**：`ab_phase=6` 为“走进下一个房间”状态；门口/走位触发后 `room/enter` 把玩家传到目标房间中心（原点 + 13.5, 1, 13.5）并开波。
  - `run/start` → 入口房（entrance）
  - 普通阶段 1 → combat_a；阶段 2 → combat_b
  - 阶段 2 清场后 → 岔路大厅（fork），由 `route/enter_*` 进入对应房型：fight→combat_a（按幕复用 combat_b）、elite/rest/event/shop 各自房间
  - 首领 → boss 房
- **出生点修正**：`game.json` 的 `world.spawn_points` 与 `gen_world.py` 的 `DEFAULT_SPAWNS` 统一改为 10/13/16 网格：`[[10,1,10],[16,1,10],[10,1,16],[16,1,16],[10,1,13],[16,1,13],[13,1,10],[13,1,16]]`。原因：旧点 (19,1,19) 贴近 combat_b 的柱子 (18,18)，毒蛛半宽 0.7 的碰撞箱与柱子方块重叠导致窒息每秒掉血，`e2e_v2.py` 健康池测试因此失败（排查记录见提交与任务板）。`gen_world.verify_room` 的“出生点为空气”检查改为仅对 combat_a/combat_b/elite 房间执行（event 房 (13,1,10) 有 soul_lantern）。
- **构建**：`gen_world.py` 10 房间自检 + `world/setup`（10 条 `place template`）+ forceload 接入 `build.py`。

## 2. 判据 → 实测 → 结论

| 判据 | 实测 | 结论 |
|---|---|---|
| 离线生成 | `python projects\bounty-abyss\tools\build.py` → `built 悬赏深渊 · Bounty Abyss V3 v3.0.0`，`functions=600 predicates=69 rooms=10 files=672` | PASS |
| 离线单测 | `python projects\bounty-abyss\tests\test_build.py` → `RESULT: PASS`（含新增 world 相关检查） | PASS |
| 实机放置 10 房间 | RCON 执行 `function abyss:world/setup` → 1869 条命令成功、无“Failed to place”，房间方块（含 `deepslate_tiles` 柱子等）核对一致 | PASS |
| V3 分项 E2E | `python projects\bounty-abyss\tests\e2e_v3.py` → `RESULT: PASS (117 checks)` | PASS |
| V2 回归 E2E | `python projects\bounty-abyss\tests\e2e_v2.py` → `RESULT: PASS (48 checks)` | PASS |
| 全流程 E2E | `python projects\bounty-abyss\tests\e2e_rcon.py` → `RESULT: PASS (marks 57 -> 88, steps=27)`；EVENTS 含 walk/route/shop/heal/victory 等 | PASS |
| 真实客户端画面 | 未用真实客户端（视觉/新出生点在画面中的观感未看） | 未验证 |

测试环境：`.tools\probe-server`（Fabric 1.20.1 + Carpet，世界 `bounty-demo-v3-world-20261228`，端口 25567、RCON 25577，RCON 密码走环境变量不写入仓库）。测试后停服释放端口。

## 3. 产物

- `projects/bounty-abyss/game.json`（spawn_points 修正）
- `projects/bounty-abyss/tools/build.py`（M1-2 房间切换流程）
- `projects/bounty-abyss/tools/gen_world.py`（DEFAULT_SPAWNS、verify_room 条件检查）
- `projects/bounty-abyss/tests/{test_build.py,e2e_v2.py,e2e_v3.py,e2e_rcon.py}`
- `projects/bounty-abyss/pack/`（重建，672 files）
- 任务板 `docs/plans/2026-12-28-v4-taskboard.md`（M1-2 勾选）

## 4. 遗留

- 真实客户端（用户视角）内的房间切换与视觉验收到 M1-4/M1-6 一并做。
- 事件/商店房间内的真实右键交互未验证（E2E 走 `/trigger ab_pick*` / `/trigger ab_shop*` 兜底）。
