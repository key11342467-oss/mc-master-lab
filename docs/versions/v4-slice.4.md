# V4 切片 4 · 动词层（4.0.0-slice.4）

> 后续：已被切片 5 接续（`v4.0.0-slice.5`：B5 确认协议 + B6 里侧翻面）→ [v4-slice.5.md](v4-slice.5.md)。
> 状态：**已验证并发布**（离线全绿 + B4 实机 89 项 + B2 回归 91 项 + B3 回归 106 项全绿；真人观感 / 真人鼠标右键 / 多人未验证；`e2e_v4` 自动通关仍不稳定）· 2026-12-29（Asia/Shanghai）· Minecraft Java 1.20.1 · 数据包 `pack_format 15`
> 发布：B4 特性/测试/切片 `7c1c42c` → 文档回填 `0c71054` → 收口补记 `14aa0ab`（tag `v4.0.0-slice.4` 指向）；push `origin/main` + tag；CI：run `52411614721` / `52411849066` / `52412205544` → `success`
> 日期：2026-12-29 · 基线：`v4.0.0-slice.3`（`bfbb177`）→ 本切片 · 目标：**B4 空白动词层**（九室 × 五动词：摸 · 听 · 等 · 说 · 读）
> 依据：[V4 任务板](../plans/2026-12-28-v4-taskboard.md) 卷二 B4；[B4 设计/实现报告](../research/2026-12-29-b4-verb.md)；[B4 文本报告](../research/2026-12-29-b4-verb-texts.md)；[B4 实机报告](../research/2026-12-29-b4-verb-e2e.md)

## 1. 相比切片 3 的增量

| 项 | 切片 3 | 切片 4 |
|---|---|---|
| 世界交互 | 营地碑林（B2）+ 三回响（B3） | **B4 五动词**：除营地外的 9 间房各有 5 个可触处——摸（纹石）· 听（回音石）· 等（2×2 滑石）· 说（低语石）· 读（刻字石）；**首触才出字**（该动词 2 行浮字 + 提示音），**重复触只给短句**（不重复出字） |
| 等待 | 无 | 站上滑石 50 tick（2.5s）才触发；走开重计；持续站着每 80 tick 给一次短句 |
| 兜底 | 读碑 `/trigger ab_read` | `/trigger ab_verb set 1..5`（1 摸 2 听 3 等 4 说 5 读；当前房生效；非法值/未开局给提示） |
| HUD | 6 行侧栏 | 第 7 行 **「已触 x/5」**（每间房独立计数，开局清零；在「连杀」下方、分数 3） |
| 数据包 | 682 函数 / 75 谓词 / 761 文件 | **743 函数 / 75 谓词 / 869 文件**（+61 函数：`verb/touch/{1..9}/{m,l,w,s,r}` 45、`verb/pad/{1..9}` 9、`verb/tick|request|reset|cleanup|hint|touch_adv` 6、`hud/verb` 1；**36 条单 criterion 进度 `abyss:verb_touch_{v}_{r}` + 12 条 `abyss:stele_read_{K}`**——实机发现 `rewards.function` 只在整条进度完成时执行，原「36 criteria 合 1 条」与 B2「12 criteria 合 1 条」均不触发，已拆；+ `ab_vflag` 记分板与 `ab_verb` 触发器） |
| 离线测试 | 456 碑林接线 + 282 引擎 + 9/9 池 + 645 实词 + 149 回响 + 279 构建 + 54 切片 | **+ `test_verb_texts.py` 9/9 节（2104/2104 断言）+ `test_verb_ingame.py` 118 PASS + `test_e2e_b4.py --final` 178 PASS**；`test_build` **279 PASS**（743/75/869）；`test_stele_ingame` **456 PASS**、`test_echo_ingame` **149 PASS**、`test_e2e_v4` **175 PASS**（HUD 行数随第 7 行更新）；`test_slice` **54 PASS** |
| 实机 E2E | `e2e_b3.py` 106 项 + `e2e_b2.py` 回归 91 项 | **`e2e_b4.py` 89 项** + `e2e_b2.py` 回归 91 PASS / 0 FAIL + `e2e_b3.py` 回归 106 PASS / 0 FAIL |
| 资源包 | 20 条目 / 10 图标 / 1 BGM / 5 音效 | 不变（20 条目 707,984 B） |
| 切片包 | 774 条目 / 1,108,577 B | **882 条目 / 1,170,835 B**（sha256 `318d4d92…eccfd4`） |

## 2. B4 五动词（设计）

**一句话**：世界不预先写满——每一间房都留了五层空白，只有玩家真的去摸、听、等、说、读，那一层才落成字。未触发的层不出现任何东西。

| # | 动词 | 触点（每房一块） | 字色 | 首触 | 重复触 |
|---|---|---|---|---|---|
| 1 | 摸 | 纹石 `chiseled_deepslate`（1×1 地面石 + 1.1×2.0 `interaction`） | 白 `white` | 2 行浮字 + `block.amethyst_block.chime` | 聊天栏短句 + `resonate` |
| 2 | 听 | 回音石 `amethyst_block` | 青 `aqua` | 同上 | 同上 |
| 3 | 等 | 滑石 `mossy_stone_bricks`（**2×2** 踩踏面，站上 50 tick 触发） | 黄 `yellow` | 同上（首次满 50 tick） | 持续站着每 80 tick 一次短句 |
| 4 | 说 | 低语石 `lodestone` | 紫 `light_purple` | 同上 | 同上 |
| 5 | 读 | 刻字石 `chiseled_polished_blackstone` | 绿 `green` | 同上 | 同上 |

- **锚点**：每房 4 块触石在四角（局部 `(3,3)/(23,3)/(3,23)/(23,23)`），滑石 2×2 靠中轴；布局由 `gen_world.py` 逐格校验（触石上方空气、滑石脚下实心、不压柱/门/家具）；`verb_ingame.validate_config` 在构建期调用 `gen_world.build_room` 复核。
- **首触判定**：`ab_vflag` 记分板（45 个旗标 `#v{房}{m,l,w,s,r}` + 9 个房间计数 `#v{房}c` + 运行时 `#v_first/#v_wait/#v_onpad/#v_show`）；首次触 → 旗标 1、计数 +1、浮字 2 行、音效、刷新 HUD；重复触 → 只出短句。
- **滑石节律**：`verb/tick` 每 tick 检测 `@a[tag=ab_owner]` 是否站在任一 2×2 滑石上（`@s[x=ox+px, y=oy+1, z=oz+pz, dx=2.0, dy=2.0, dz=2.0]`，完整覆盖 2×2）；在石上累计 `#v_wait`，离开清零；首触后继续站 80 tick 出一次短句。
- **兜底**：`/trigger ab_verb set 1..5` → `verb/request` 经 `ab_room`→verb.rooms 序号映射（`_ab_room_of`）分派到当前房对应 `verb/touch/{房}/{v}`；6 或未开局 → 聊天栏提示。
- **每局重置**：`run/start` 顺序 `world/setup(2) → reset_scores(3) → verb/reset(4) → echo/apply(5)`，`open_draft` 后 `verb/hint`；`run/cleanup` 调 `verb/cleanup` 清浮字（触石/滑石/标签/命中箱由 `world/setup` 重放恢复）。`ab_vflag` 不在 `STATE_OBJECTIVES`（与 `ab_stele` 一样是档案/局内混合），由 `verb/reset` 显式清零。
- **HUD**：`hud/sidebar_update` 末尾调 `hud/verb`；按 `ab_room`（经 `_ab_room_of` 映射）取 `#v{房}c` → `§8已触§fN§8/5` 分数 3；仅 `ab_phase 2..6` 显示。
- **文本**：45 组 90 条（首触 2 行 15–23 字、重复 5–10 字），全部过 `textlint --kind narrative`（45/45 + 45/45 零违规零警告），与 87 条碑文 0 撞句；首字分布 它×40 / 石×3 / 四 / 赊（重复句 10 条以「它」开头）。全部为**手写权威语料** `tools/verb_texts.json`，`tools/verb_texts.py --check`（23 项）与 `tests/test_verb_texts.py`（2104 断言、32 种篡改注入应失败）双重校验。

## 3. 验收判据与实测

| 判据 | 实测 | 结论 |
|---|---|---|
| 离线：构建 + 文本 + 接线 + 回归 | `test_build.py` PASS（`BUILD: 743 functions, 75 predicates, 869 files`）；`test_verb_texts.py` **9/9 节，2104/2104**；`test_verb_ingame.py` **118 PASS / 0 FAIL**；`test_stele_ingame.py` **456 PASS**；`test_echo_ingame.py` **149 PASS**；`test_stele.py` 282；`test_stele_pool.py` 9/9；`test_resources.py` PASS；`test_e2e_v4.py` **175 PASS**；`test_e2e_b4.py --final` **178 PASS**（报告/证据校验）；`test_slice.py` **54 PASS**；`gen_world.py --check` 10/10 | **PASS** |
| 实机：B4 动词层 E2E（Fabric 1.20.1 + Carpet + Mineflayer + RCON） | `tools/e2e_b4.py`：**89 PASS / 0 FAIL**（89 项；A–I 九组 + 部署/启停；含真实右键 D3：mineflayer `use_entity` → `player_interacted_with_entity` → 单 criterion 进度 `abyss:verb_touch_m_6` → `touch/6/m`；4 次刻碑 + 4 道裂纹；证据 `tests/evidence/b4-e2e-*`） | **PASS** |
| 实机：B2 回归（B4 改动后） | `tools/e2e_b2.py`：91 PASS / 0 FAIL | **PASS** |
| 实机：B3 回归（B4 改动后） | `tools/e2e_b3.py`：106 PASS / 0 FAIL | PASS |
| 切片包确定性与结构 | `make_slice.py` → `dist/bounty-abyss-v4.0.0-slice.4.zip`（882 条目，1,170,835 B，sha256 `318d4d9251a896cca6fcf99d565c0def2ad6f92c89e94610bd0cb3d061eccfd4`）；`test_slice.py` **54 PASS / 0 FAIL**；切片 1/2/3 的 zip 未被改动 | **PASS** |
| CI（GitHub Actions，Linux 离线） | run `52411614721`（7c1c42c）/ `52411849066`（0c71054）/ `52412205544`（14aa0ab）→ `success` | PASS |
| 真人观感 / 真人鼠标右键 / 多人 | 未做（浮字大小/位置与可读性、滑石等待手感、音效与 HUD 第 7 行的屏幕观感、真人鼠标右键/踩踏触发、多人并发；协议层真实右键 D3 已过） | **未验证** |
| `e2e_v4` 自动通关（M1-5） | 切片 2 遗留 1/20 次通关（不稳定）；本切片未重跑（`test_e2e_v4.py` 175 PASS 保持） | **部分验证（不稳定）** |

## 4. 实机覆盖（`e2e_b4.py`，89 项）

- **89 项 = A 初始/清场 8 + B 首触四动词 21 + C 等（滑石）5 + D 休整房/真实右键 9 + E 岔路/放弃刻碑 6 + F 静默/回响 13 + G 终章（常/缓）13 + H 未竟（急）8 + I 日志 1 + 其他（部署/启停/收尾）5**；逐项见 `tests/evidence/b4-e2e-playthrough.txt`。
- **真实右键（D3）**：mineflayer `use_entity`（`mouse=2` 命中点 + `mouse=0`）→ 服务端 `player_interacted_with_entity` → 单 criterion 进度 `abyss:verb_touch_m_6` 完成 → `verb/touch_adv` 分派 → `touch/6/m`：interaction NBT 记录出现、`#v6m`=1、`#v6c`=2、浮字 14 行、HUD 2/5。
- 复现：`python tools/e2e_b4.py`（约 95 s；证据四件套写 `tests/evidence/b4-e2e-*`）。

**收敛过程**：首跑 **71 PASS / 19 FAIL**（18 项脚本口径：位置解析误中 `transformation.translation`、`ctx.exists` 选择器、十字累计、D3 实体 y、裂纹时序、灯基线；1 项产品根因：36 criteria 合 1 条 advancement 的奖励函数永不触发）→ 拆 36 条 `verb_touch_{v}_{r}` + 12 条 `stele_read_{K}` 单 criterion 进度 → 二跑 **88 PASS / 2 FAIL**（G6 灯步进 `w_pos mod 4` 与 H4 竞态）→ 统一 `check_lamp` 基线 → **89 PASS / 0 FAIL**。B3 回归首轮 1 项（灯 `wt0` 基线竞态）修后 106/0。

**B2/B3 回归**：`e2e_b2.py` **91 PASS / 0 FAIL**（07:21；interaction 断言 48；4b `advancement grant … only abyss:stele_read_1`）；`e2e_b3.py` **106 PASS / 0 FAIL**（07:26）；`gen_world.py --check` **10/10**；离线：`test_build` PASS（743/75/869）、`test_verb_ingame` 118、`test_stele_ingame` 456、`test_echo_ingame` 149、`test_verb_texts` 2104/2104、`test_stele` 282、`test_e2e_v4` 175、`test_slice` 54、`test_e2e_b4 --final` 178。

## 5. 复现

```powershell
Set-Location D:\Workspace\Mcproj\projects\bounty-abyss
$env:PYTHONIOENCODING='utf-8'
python tools\build.py
python tests\test_build.py          # PASS / 743 funcs / 75 preds / 869 files
python tests\test_verb_texts.py     # 9/9 节，2104/2104
python tests\test_verb_ingame.py    # 118 PASS
python tests\test_stele.py          # 282 PASS
python tests\test_stele_pool.py     # 9/9 节
python tests\test_stele_ingame.py   # 456 PASS
python tests\test_echo_ingame.py    # 149 PASS
python tests\test_e2e_v4.py         # 175 PASS
python tests\test_resources.py      # PASS
python tools\gen_world.py --check   # 10/10 rooms OK
python tools\make_slice.py          # -> dist\bounty-abyss-v4.0.0-slice.4.zip
python tests\test_slice.py          # 54 PASS
# 实机（需探针服空闲；-Xmx1G；跑完自动停服并恢复主树 pack；约 2 分钟）
python tools\e2e_b4.py              # 89 PASS / 0 FAIL
python tools\e2e_b2.py              # 91 PASS / 0 FAIL（B2 回归）
python tools\e2e_b3.py              # 106 PASS / 0 FAIL（B3 回归）
```

## 6. 未验证 / 限制

- **真人观感**：浮字的大小/位置/亮度与两行可读性、滑石 2.5s 等待的手感、音效、HUD 第 7 行在屏幕上的实际观感——未人工验收。
- **真机右键/踩踏**：B4 触石真实右键已由 mineflayer 协议栈打通（D3：`use_entity` → `player_interacted_with_entity` → 单 criterion 进度 → `touch/6/m`）；B2 碑身真实右键本轮未重测（4b 用 `advancement grant … only abyss:stele_read_1` 协议层替身）；**真人鼠标右键、真人踩滑石**未验证；`e2e_b4` 的踩滑石由 bot 实际站位 + RCON 驱动（服务端行为）。
- **多人**：`ab_vflag` 为全局单份（与 B2/B3 相同），多玩家各自进度未定义；`#v_wait` 为全局共享，两个玩家同时站滑石会相互影响。
- **边界**：每间房每动词只出一次首触文本（无随机/无多套）；重复触短句固定跟随该动词的 `repeat`（无语境变化）；「等」的首触失败条件只有离开滑石；触石无碰撞箱（`interaction` 不可阻挡移动），点击/交互判定按 1.1×2.0 命中箱。
- **自动通关**：`e2e_v4` 仍不稳定（切片 2 记录：6 轮 20 次仅 1 次通关），本切片未重跑；`test_e2e_v4.py` 175 PASS 保持。
- **美术与后续**：只有第一幕有专门场景；B5 确认协议、B6 里侧特性、B7 lint 全量接入、B8/B9、游侠、九室与最终平衡不在本切片。

## 7. 发布物

- `dist/bounty-abyss-v4.0.0-slice.4.zip`（882 条目，1,170,835 B，sha256 `318d4d9251a896cca6fcf99d565c0def2ad6f92c89e94610bd0cb3d061eccfd4`）
- `docs/versions/v4-slice.4.md`（本文）、`docs/research/2026-12-29-b4-verb.md`、`docs/research/2026-12-29-b4-verb-texts.md`、`docs/research/2026-12-29-b4-verb-e2e.md`
- 新文件：`tools/verb_ingame.py`（~680 行）、`tools/verb_texts.py`、`tools/verb_texts.json`、`tools/e2e_b4.py`、`tools/bot-e2e/b4_verb_bot.mjs`、`tests/test_verb_texts.py`、`tests/test_verb_ingame.py`、`tests/test_e2e_b4.py`、`tests/evidence/b4-e2e-*`
- 改动：`game.json`（`verb` 块）、`tools/build.py`（`ab_vflag`/`ab_verb`、`verb/*` 接线、`hud/verb`、第 12 条 help、`run/start|cleanup`、`world/setup`、`build_verb`）、`tools/verb_ingame.py`（实机修复：36 条单 criterion 进度）、`tools/stele_ingame.py`（同构修复：12 条 `stele_read_{K}`）、`tools/e2e_b2.py`（48 interaction + grant 探针）、`tools/e2e_b3.py`（灯检查基线）、`tests/test_verb_ingame.py`、`tests/test_stele_ingame.py`、`tests/test_echo_ingame.py`、`tests/test_e2e_v4.py`（HUD 8 函数）、`tools/make_slice.py`、`tests/test_slice.py`、`tests/test_build.py`、`.github/workflows/ci.yml`
- 切片 1/2/3 的 zip 保留在 `dist/`，不再单独发 tag；切片 3 文档见 [v4-slice.3.md](v4-slice.3.md)。

## 8. 提交与 CI

- `7c1c42c`：B4 特性（`verb_ingame.py`/`verb_texts.*`/`e2e_b4.py`/`b4_verb_bot.mjs`/`test_e2e_b4.py`/`test_verb_ingame.py`/`game.json`/`build.py`/`pack/`）+ 实机证据 + 切片 4（`make_slice.py`/`test_slice.py`/`dist/bounty-abyss-v4.0.0-slice.4.zip`）+ 文档（`v4-slice.4.md`、`b4-verb.md`、`b4-verb-texts.md`、`b4-verb-e2e.md`、README/versions/taskboard/daily/ci）；含实机根因修复：`verb_touch` 36 条 + `stele_read` 12 条单 criterion 进度拆分。
- 文档回填 `0c71054`；收口补记 `14aa0ab`（tag `v4.0.0-slice.4` 指向）；push `origin/main` + tag；切片 4 包：882 条目，1,170,835 B，sha256 `318d4d9251a896cca6fcf99d565c0def2ad6f92c89e94610bd0cb3d061eccfd4`。
- CI：run `52411614721`（7c1c42c）/ `52411849066`（0c71054）/ `52412205544`（14aa0ab）→ `success`（Linux 离线：Bounty Board + Bounty Abyss 构建/不变量 + V4 模板/资源包/碑文/池/回响/动词/切片 4 全链）
