# V4 切片 3 · 回响（4.0.0-slice.3）

> 状态：**已验证并发布**（离线全绿 + B3 三回响实机 106 项 + B2 回归 91 项全绿；真人观感 / 真机右键 / 多人未验证；`e2e_v4` 自动通关仍不稳定）· 2026-12-29（Asia/Shanghai）· Minecraft Java 1.20.1 · 数据包 `pack_format 15`
> 发布：B3 特性/测试/切片 `afde820` → 文档回填 `6170347` → 收口补记 `bfbb177`（tag `v4.0.0-slice.3` 指向）；push `origin/main` + tag；CI：run `52387139095` / `52387341098` → `success`
> 发布包：`projects/bounty-abyss/dist/bounty-abyss-v4.0.0-slice.3.zip`（774 条目，1,108,577 字节，sha256 `9f4a40a452340bdf7fd9daf1313c2db5f6923c1d62e3dcf1fd2f8be64c5512ce`）
> 定位：切片 2 补上了局与局之间的**记忆**（营地碑林）；切片 3 让下一局的世界**回应**上一块碑——**B3 世界三回响**：措辞回响（上一碑实词） / 存在转向（一盏游荡的灯按碑的类别换节律） / 路径记痕（岔路大厅地板裂纹）。仍是 V4 预览，**不是 V4 正式版**（不含动词层、确认协议、里侧特性、游侠、九室与最终平衡）。

## 1. 相比切片 2 的增量

| 项 | 切片 2 | 切片 3 |
|---|---|---|
| 营地碑林（B2） | 12 槽刻碑 / 读碑 / 静默 / 持久 | 不变（B2 回归 91 项全过） |
| 下一局的世界 | 无（碑只留在营地） | **B3 三回响**：入口大厅上一碑实词 + 游荡的灯（急 / 常 / 缓 / 停）+ 岔路裂纹累计（最多 6 道） |
| 数据包 | 678 函数 / 75 谓词 / 757 文件 | **682 函数 / 75 谓词 / 761 文件**（+4 函数：`echo/record|apply|tick|step`；`load`/`tick`/`run/start`/`run/open_fork`/`stele/carve` 接线；+`ab_hit_fork`、`ab_echo` 两个 objective） |
| 离线测试 | 456 碑林接线 + 282 引擎 + 9/9 池 + 278 构建 | **+645 实词映射（8/8 节）+ 149 三回响接线**；`test_build` **279 PASS**（+记分板 token 形状全包扫描）；`test_slice` **54 PASS** |
| 实机 E2E | `e2e_b2.py` 91 项 | **`e2e_b3.py` 106 项** + `e2e_b2.py` 回归 91 项 |
| 资源包 | 20 条目 / 10 图标 / 1 BGM / 5 音效 | 不变（20 条目 707,984 B） |

## 2. B3 三回响（设计）

只做三件（任务板 B3），不扩项：

1. **措辞回响**：下一局开局时，入口大厅西墙浮出**上一块碑里的一个实词**（金色大字，2–4 字；`tools/stele_echo.json` 把 87 条碑文逐条映射到一个连续子串实词，`white` 4 条为 `null`）；上一块是「无字」碑则无字。
2. **存在转向**：入口大厅多一盏**「游荡的灯」**（原版 `minecraft:allay`：`NoAI`、`NoGravity`、`Silent`、`Invulnerable`、`PersistenceRequired`、命名「游荡的灯」），节律由**上一块碑的类别**决定：
   - 急（15 秒一圈）：`未竟`（败北）、`逢遇`（奇遇）、`破伏`（精英）、`交刃`（战斗）；
   - 缓（50 秒一圈）：`终章`（胜利）、`拾遗`（遗物）、`暂歇`（休息）；
   - 常速（30 秒一圈）：`无字`（白碑）、`易物`（商店）；
   - 停（0）：`自去`（放弃）、`未取`（回避奇遇）——悬在入口北侧不动，面朝出生点。
   - 走点：四个角点 `(9.5, 2.7, 9.5) → (17.5, 2.7, 9.5) → (17.5, 2.7, 17.5) → (9.5, 2.7, 17.5)` 循环（local → 世界 `+1904/+251/+2080`）。
3. **路径记痕**：每到过一次岔路大厅（`run/open_fork` 时置 `ab_hit_fork=1`），**下一局**岔路大厅地板多一道黑石裂纹（`minecraft:blackstone`，每道 5 格）；随到过岔路的局数累计，**最多 6 道**；第 1 道在东北角，依次补西侧、南侧走廊。

**生效时机与状态**：
- 刻碑（`stele/carve` 末尾 `echo/record`）记下 `#echo_pid = #st_sel`；若本局到过岔路，`#echo_crack += 1`（封顶 6）。`#echo_*` 是 `ab_echo` objective 的档案分数（跨局保留，`load` 用 `add 0` 零初始化，`/reload` 不覆盖已有回响）。
- 开局（`run/start`）：`world/setup`（重放房间模板）→ `run/reset_scores`（清 `ab_hit_fork` 等）→ **`echo/apply`**：清旧浮字与旧灯、按 `#echo_pid` 放实词、按家族定 `#echo_period`、召灯（停→锚点；否则→航点 0）、按 `#echo_crack` 落裂纹、清计时/航点。
- 运行：`tick` 调 `echo/tick`——灯在场时 `#echo_w_t += 1`；达到周期 → `echo/step`（计时归零、`#echo_w_pos = (wp+1) % 4`、`tp` 灯到下一航点）。周期 0 不 step。
- 因此：上一局的灯与浮字留在原地直到**下一局开局**才被替换；裂纹在刻碑那一刻**当前局地板不变**，下一局开局才落；静默刻碑同样记 `#echo_pid/#echo_crack`。
- 兼容：`ab_hit_fork` 在 `STATE_OBJECTIVES`（每局清零）；`ab_echo` 为档案 objective；`run/cleanup` 不 kill 灯与浮字（由下次 `echo/apply` 替换）。

## 3. 验收判据与实测

| 判据 | 实测 | 结论 |
|---|---|---|
| 离线：构建 + 三回响接线 + 实词映射 + 回归 | `test_build.py` **279 PASS**（`BUILD: 682 functions, 75 predicates, 761 files`）；`test_stele_echo.py` **645 PASS / 0 FAIL**（8/8 节）；`test_echo_ingame.py` **149 PASS / 0 FAIL**；`test_stele.py` 282 PASS；`test_stele_pool.py` PASS（9/9 节）；`test_stele_ingame.py` 456 PASS；`test_resources.py` PASS（20 条目 / 10 图标 / 6 音效事件）；`gen_world.py --check` 10/10 rooms OK | **PASS** |
| 实机：B3 三回响 E2E（Fabric 1.20.1 + Carpet + Mineflayer + RCON） | `tools/e2e_b3.py`：**106 PASS / 0 FAIL**（05:05；无碑开局 / 走岔路 / 自去停 / 未竟急 / 终章缓 / 未竟再急 / 重进持久 / 断线静默 / 白碑常速 / 清场 / 日志干净 / 干净停服） | **PASS** |
| 实机：B2 回归（B3 改动后） | `tools/e2e_b2.py`：**91 PASS / 0 FAIL**（05:06；四种刻碑、回绕、读碑、重启持久、静默、advancement 探针） | **PASS** |
| 切片包确定性与结构 | `make_slice.py` → `dist/bounty-abyss-v4.0.0-slice.3.zip`（774 条目，1,108,577 B，sha256 `9f4a40a4…5512ce`）；`test_slice.py` **54 PASS / 0 FAIL**；切片 1/2 的 zip 未被改动 | **PASS** |
| CI（GitHub Actions，Linux 离线） | run `52387139095`（afde820）/ `52387341098`（6170347）→ `success` | **PASS** |
| 真人观感 / 真机右键碑身 / 多人 | 未做（实词浮字位置与字号、灯的走位观感、裂纹可见度、真人右键读碑、多人并发均未人工验收） | **未验证** |
| `e2e_v4` 自动通关（M1-5） | 切片 2 遗留 1/20 次通关（不稳定），切片 3 未重跑（`test_e2e_v4.py` 175 PASS 仍在） | **部分验证（不稳定）** |

> 证据：实机报告 `tests/evidence/b3-e2e-playthrough.txt`（106 行判定表）+ `b3-e2e-rcon.jsonl`、`b3-e2e-bot.jsonl`、`b3-e2e-server.log`；B2 回归 `tests/evidence/b2-e2e-*`（run5 刷新）；研究/实现报告 `docs/research/2026-12-29-b3-echo.md`、实词表 `docs/research/2026-12-29-b3-echo-words.md`；离线命令见 §5。

## 4. 实机覆盖（`e2e_b3.py`，106 项）

- **开局前清场**：档案分数（`#echo_pid/#echo_crack/#echo_w_t/#echo_w_pos/#echo_period`、`ab_hit_fork`、`ab_stele/#st*`、`ab_head/ab_last_stele`）清零；清碑/回响实体；重放 `world/setup` 恢复地板；读 `state` 确认。
- **A 无上一碑**：`ab_start` → `#echo_pid=0`、`#echo_period=30`（默认常速）、无浮字、灯在航点 0；检查灯五标志（`NoAI/NoGravity/Silent/Invulnerable/PersistenceRequired`）与名字「游荡的灯」、`ab_hit_fork=0`；`echo/tick` 走点后 `wp` 递增且位置对齐航点（±1 容忍）。
- **走真正到岔路的流程**：`execute as @p run function abyss:room/enter/8`（与走门同一到达路径）→ `run/open_fork` 被 `room/arrive_stage` 触发 → `ab_hit_fork=1`；随后 `finish/abandon`。
- **B 自去 → 停**：`#echo_pid` 落 `abandon_1` 桶、`#echo_crack=1`、`#st_mode=3`；下一局：浮字 = `words[pid]`、`#echo_period=0`、灯在「停」锚点 `(1917.5, 253.9, 2089.5)`、2 秒内不动、wp 恒 0；裂道 1 的 5 格黑石在 `(2064..2068, 251, 2080..2090)` 一带；走岔路 → 放弃 → `crack=2`。
- **C 未竟 → 急**：`finish/defeat` → `#echo_pid` 落 `death_1` 桶、`crack=3`；下一局浮字 = `words[pid]`、`#echo_period=15`；按 `#echo_w_t` 换算首步时刻（`≈ (15 - wt0)/20` 秒，±0.5s）并确认后续至少 2 步、wp 与位置对齐（±1）；裂道 1..3。
- **D 终章 → 缓**：`finish/victory` → `#echo_pid` 落 `boss` 桶、`crack=4`；下一局 `#echo_period=50`、首步时刻按 `(50 - wt0)/20` 秒、之后 1.2 秒内不再走；裂道 1..4。
- **E 不走岔路不累计**：该局 `ab_hit_fork=0`，`defeat` → `crack` 仍为 4（`#echo_crack` 不增）；下一局仍为缓。
- **F 重进持久**：停服（`stop`）→ 重启 → 重连：`#echo_pid=6`、`#echo_crack=4`、`#echo_period=15`、1 个浮字、1 盏灯均在（浮字 = `words[pid5]`、灯在上一局航点、裂道 1..4）；开局后浮字 = `words[pid6]`、`#echo_period` 重算（该局上一碑为 `white` → 30）、灯在航点 0、裂道仍 4。
- **G 断线静默 + 白碑**：走岔路 → bot 真实断线 → 200 tick 后静默刻碑（`#st_mode=4`、`#echo_pid` 落 `white` 桶、`#st7` 同步、`crack=5`、`phase=0`、`#run ab_quiet=1`）；重连 `quiet_greet`「上一局没有走到尽头，碑替你记下了」+ 读碑按钮、`quiet=0`、回营地中心；旧回响（1 浮字 1 灯、裂道 1..4）留在场；下一局开局：`#echo_pid` 为白碑 → 无浮字、`#echo_period=30`、灯在航点 0、裂道 1..5。
- **H 清场与日志**：档案/实体/裂纹/地板恢复；`server-b3-*.log` 无 `Can't keep up` / `Failed to load` / `ERROR` 等坏模式；停服后端口释放；主树 `main` 的 pack 部署回探针服。

**收敛过程（测试脚本自身问题，非产品缺陷）**：run1 **88 PASS / 13 FAIL**（`allay_pos` 用整份 NBT 正则误匹配 `Motion:[0,0,0]` → 改 `data get entity … Pos`；裂纹断言应在「下一局开局」而非刻碑后；缓灯时间窗被 RCON 耗时吃掉 → 改为按 `#echo_w_t` 换算）→ run2 **105 PASS / 1 FAIL**（急灯位置在读数间跨了一步 → 位置容忍 wp±1）→ run3 **106 PASS / 0 FAIL**。日志 `.tools/b3-e2e-run{1,2,3}.log`。

**接线阶段的产品侧修复**：`build.py` 的记分板假玩家 holder 在 1.20.1 **不能含空格**（`#run ab_echo_pid` 这类双 token 写法整行解析失败并拖垮 `load`）→ 改用单 token 的 `#echo_pid/#echo_crack/#echo_w_t/#echo_w_pos/#echo_period`；并在 `test_build.py` 增加「全包 `scoreboard players` 命令 token 形状扫描」（该守卫在切片 2 的 `ed7e096` 之前就曾以 `#run ab_...` 形式踩过同类问题）。另：`echo/apply` 必须在 `world/setup` 与 `run/reset_scores` 之后（否则模板重放会把裂纹/ `ab_hit_fork` 冲掉）。

## 5. 复现

```powershell
Set-Location D:\Workspace\Mcproj\projects\bounty-abyss
$env:PYTHONIOENCODING='utf-8'
python tools\build.py
python tests\test_build.py          # 279 PASS / 682 funcs / 75 preds / 761 files
python tests\test_stele.py          # 282 PASS
python tests\test_stele_pool.py     # 9/9 节
python tests\test_stele_ingame.py   # 456 PASS
python tests\test_stele_echo.py     # 645 PASS
python tests\test_echo_ingame.py    # 149 PASS
python tests\test_resources.py      # PASS
python tools\gen_world.py --check   # 10/10 rooms OK
python tools\make_slice.py          # -> dist\bounty-abyss-v4.0.0-slice.3.zip
python tests\test_slice.py          # 54 PASS
# 实机（需探针服空闲；-Xmx1G；跑完自动停服并恢复主树 pack；约 1.5 分钟）
python tools\e2e_b3.py              # 106 PASS / 0 FAIL
python tools\e2e_b2.py              # 91 PASS / 0 FAIL（B2 回归）
```

## 6. 未验证 / 限制

- **真人观感**：入口大厅西墙实词浮字的大小/位置/亮度、游荡的灯（原版悦灵无 AI）的形象与走位观感、岔路地板黑石裂纹的可见度——未人工验收。
- **真机右键碑身**：仍用 `advancement grant` 等价探针 + `/trigger ab_read` 验证后续链路；真人右键未验证。
- **多人**：回响档案为全局单份（与 B2 相同），多玩家各自进度未定义；灯为单只共享实体。
- **边界**：每次开局只回响最近一块碑；实词只放 2–4 字连续子串（不做整句）；灯的节律按碑的类别而非具体事件；裂纹只记「到过岔路大厅」的次数（不区分选了哪条路）；白碑参与（无字 / 常速 / 裂纹照常累计）。
- **自动通关**：`e2e_v4` 仍不稳定（切片 2 记录：6 轮 20 次仅 1 次通关），本切片未重跑；`test_e2e_v4.py` 175 PASS 保持。
- **美术与后续**：只有第一幕有专门场景；动词层（B4）、确认协议（B5）、里侧特性（B6）、lint 全量接入（B7）、游侠、九室与最终平衡不在本切片。

## 7. 发布物

- `dist/bounty-abyss-v4.0.0-slice.3.zip`（774 条目，1,108,577 B，sha256 `9f4a40a452340bdf7fd9daf1313c2db5f6923c1d62e3dcf1fd2f8be64c5512ce`）
- `docs/versions/v4-slice.3.md`（本文）、`docs/research/2026-12-29-b3-echo.md`、`docs/research/2026-12-29-b3-echo-words.md`
- 新文件：`tools/echo_ingame.py`（401 行）、`tools/stele_echo.py`（426 行）、`tools/stele_echo.json`、`tools/e2e_b3.py`（620 行）、`tests/test_stele_echo.py`（633 行）、`tests/test_echo_ingame.py`（522 行）、`tests/evidence/b3-e2e-*`
- 改动：`game.json`（`echo` 块）、`tools/build.py`（+`ab_hit_fork`/`ab_echo`、`echo/apply|record|tick` 接线）、`tools/stele_ingame.py`（`carve` 调 `echo/record`）、`tools/make_slice.py`、`tests/test_slice.py`、`tests/test_build.py`、`.github/workflows/ci.yml`、`tests/evidence/b2-e2e-*`（run5 刷新）
- 切片 1、切片 2 的 zip 保留在 `dist/`，不再单独发 tag；切片 2 文档见 [v4-slice.2.md](v4-slice.2.md)。

## 8. 提交与 CI

- B3 + 切片 3：`afde820`
- 文档回填 `6170347`；收口补记 `bfbb177`（tag `v4.0.0-slice.3` 指向）
- CI：run `52387139095` / `52387341098` → `success`（Linux 离线：Bounty Board + Bounty Abyss 构建/不变量 + V4 模板/资源包/碑文/池/回响/切片 3 全链）
