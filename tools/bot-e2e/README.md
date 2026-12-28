# bot-e2e — Bounty Abyss real-client E2E (mineflayer, Java 1.20.1)

真实协议客户端原型：用 **mineflayer 4.39.1**（minecraft-protocol 1.68.0 + minecraft-data 3.120.0，Node ≥18，本机实测 Node 24.19.0）离线登录 Java 1.20.1 测试服，验证聊天 / title / subtitle / actionbar / 音效事件，并用真实 `bot.attack()` 击杀做归因。

> 为什么选 mineflayer：高层封装了登录、spawn、实体追踪、`bot.attack()`、`nearestEntity()`，省去手写协议状态机；同时保留 `bot._client.on('packet')` 与 `bot._client.on('action_bar')`，表现层断言仍可落到原始包。1.20.1 的 actionbar 是**独立的 `action_bar` 包**，mineflayer 高层 `actionBar` 事件收不到它，必须用原始包监听。

## 用法

```powershell
# 依赖（node_modules 不入库）
cd tools\bot-e2e; npm.cmd ci

# 单独运行客户端探针（离线登录）
node bot-e2e.mjs --host 127.0.0.1 --port 25567 --username AbyssBot --version 1.20.1 --timeout 120 --log events.jsonl

# 一键端到端（自己起停服务器 / 复用已在跑的服务器且不关它；密码只从环境变量读）
$env:RCON_PASSWORD = '<RCON 密码>'
python run_e2e.py --bot-name AbyssBot --timeout 200
```

- `bot-e2e.mjs` 参数：`--host --port --username --version --timeout --log`，可选 `--auto-start --auto-pick <1|2|3> --auto-attack --attack-ms`。stdin 控制：`chat <文本>`、`attack <实体名> [ms]`、`attack-stop`、`status`、`quit`。事件以 JSONL 打印到 stdout（每行一个 `type`：`login/spawn/message/chat/actionbar/title/sound/raw_packet/attack_*/entity_*/status/...`）。
- `run_e2e.py` 流程：确保数据包含 `bounty_abyss` → 启动 bot → `op` bot → `/trigger ab_start set 1`（断言选牌聊天 + title/subtitle）→ `ab_pick1` → 给 bot `resistance`（仅保命）→ 召唤 1 HP `ab_enemy` 僵尸 → `attack zombie` → 断言 `#run ab_kills` 与 `e2e_kills` 同时 +1 → 校验 actionbar/音效 → 放弃挑战清理 → 仅关闭自建服务器 → 写 `evidence/2026-12-28-client-e2e.txt`。
- 共享服务器上**先确认没有其他 bot / `ab_owner` 在跑**（`list`、`execute if entity @a[tag=ab_owner]`、`#run ab_phase`=0），否则数据包“同一时间只允许一人挑战”的规则会让触发被拒（run2 就是这么失败的）。
- `run_e2e.py` 里的 `ROOT` / `JAVA` / `NODE` 路径与 `.tools/rcon.py` 是本机绝对路径，换机器需改；RCON 密码只从 `RCON_PASSWORD` 环境变量读取。

## 文件

| 文件 | 说明 |
|---|---|
| `bot-e2e.mjs` | 客户端探针 |
| `run_e2e.py` | RCON 编排 + 断言 + 证据 |
| `package.json` / `package-lock.json` | 依赖（仅 `mineflayer@4.39.1`，精确版本） |
| `evidence/2026-12-28-client-e2e.txt` | 最近一次（run3）证据：判据表、原始包摘录、完整转录 |
| `evidence/run1/`、`evidence/run3/` | 两次运行快照（run3 为 V3 pack、全 PASS） |
| `evidence/bot-events.jsonl` | 最近一次原始事件流 |
| `hud_probe_reader.mjs`、`m0_playthrough.mjs` | 其他支线的 M0/HUD 探针（非本原型，保留勿删） |
| `inspect_events.py` | 事件流精简时间线分析小工具 |

## 限制（详见 `docs/research/2026-12-28-client-e2e.md`）

- `block.beacon.activate` 在 bot 侧未观察到（数据包有 `playsound`，其它 `playsound` 正常）；待查。
- 多组件 title 可能被 mineflayer 截断，以 `raw_packet:set_title_text/subtitle` 为准。
- bot 不会走位；击杀测试靠 RCON 把 1 HP 僵尸召到身边，并给 bot resistance 保命。
- 本原型只验证到 V3 第一幕选牌与击杀链路，不等于真人客户端画面验收通过。
