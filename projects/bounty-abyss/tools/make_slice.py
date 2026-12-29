#!/usr/bin/env python3
"""Offline deterministic packer for the Bounty Abyss V4 slice release.

Builds `dist/bounty-abyss-v4.0.0-slice.11.zip` (a player-facing "slice" release,
not the final V4) from files that already exist in the repo:

    README.md                              generated install & play guide
    slice-manifest.json                    counts + sha256 of the bundled content
    datapack/...                           every file under projects/bounty-abyss/pack
    resourcepack/BountyAbyssResources.zip  the M1-3 resource pack, copied verbatim

The outer zip is deterministic: entries are written in a fixed order with a
fixed timestamp (SLICE_DATE), 0644 regular-file attributes and a fixed
create_system, so two runs over the same inputs are byte-identical (same
sha256).  Nothing outside `--out` is written.  No Minecraft server or client
is needed or started.

Usage:
    python projects/bounty-abyss/tools/make_slice.py
    python projects/bounty-abyss/tools/make_slice.py --out D:/tmp/slice.zip
    python projects/bounty-abyss/tools/make_slice.py --pack <dir> --resourcepack <zip> --out <zip>
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import sys
import zipfile
import zlib
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
DEFAULT_PACK = PROJECT / "pack"
DEFAULT_RESOURCEPACK = PROJECT / "assets" / "resourcepack" / "BountyAbyssResources.zip"
GAME_JSON = PROJECT / "game.json"

SLICE_VERSION = "4.0.0-slice.11"
SLICE_TAG = "v4.0.0-slice.11"
SLICE_NAME = "V4 世界化切片 11 · 内容层与侧栏"
SLICE_ZIP_NAME = f"bounty-abyss-v{SLICE_VERSION}.zip"
DEFAULT_OUT = PROJECT / "dist" / SLICE_ZIP_NAME

# Zip entry metadata, shared by every entry. Keeping these fixed is what makes
# the archive byte-identical across builds (same approach as package.py).
SLICE_DATE = (2026, 12, 29, 0, 0, 0)
EXT_ATTR = 0o644 << 16
CREATE_SYSTEM = 3  # Unix, so the archive does not depend on the build OS

RESOURCEPACK_ENTRY = "resourcepack/BountyAbyssResources.zip"
MANIFEST_ENTRY = "slice-manifest.json"
README_ENTRY = "README.md"

# How `sha256.contents` / `sha256.datapack` are computed; also embedded in the
# manifest so a third party can re-derive the digests from the archive.
DIGEST_RULE = (
    "sha256 over 'arcname\\0file_sha256\\n' for entries in archive order; "
    "'contents' and 'bytes.total' exclude slice-manifest.json"
)

README = f"""# 悬赏深渊 · Bounty Abyss — V4 世界化切片 11 · 内容层与侧栏（{SLICE_TAG}）

> 这是 V4「世界化」的**第十一个切片版**：V3 完整规则 + 第一幕十间 3D 房间 + 营地碑林 + 世界三回响 + 空白动词层 + 确认协议与里侧翻面 + 文本整肃 + 裂缝回廊 + 存在型精英 + 投词祭坛 + 卷三 C2 九区 31 模板与三主题 + **卷三 C3-1 内容层 + C4 侧栏 HUD 14 行 + C3 Boss 二/三阶段 + 第 8 轮 PR-0 冻结**。它在切片 10 的基础上做了四件事：一是带入 **C3-1 内容层**——秘卷 28→**44** 张（新增 14 张游侠卡 + 2 张中立卡「守约」「积宝」）、遗物 8→**20** 件（9–20 全部补 `rarity`）、奇遇 12→**20** 场（新增 13–20，含 3 条事件链 13→14 / 15→16 / 17→18）、**10 条契约**、**8 种词缀**（+分裂/荆棘）、游侠职业数据与 **5 个技能**（震荡波（余震）+ 4 个游侠主动技能）；二是带入 **C4 侧栏 HUD 14 行**（阶段、生命、金币、印记、本局、秘卷、遗物 x/20、碑词 x/12、契约、每日、图鉴 x/60、连杀、已触 x/5、里侧 x/2）与 C4 公共注册（7 个本局状态、13 个持久字段、4 个 trigger 占位）；三是 **C3 Boss 二/三阶段**：三首领狂暴线 50%→**65%**，35% 进入第三阶段，劫掠督军「塌墙」落石、烈焰君王「圣咏」火柱、深渊领主「碑影」落碑，配共享战斗节拍 `#run ab_beat` 与增援预算 `#run ab_p3add`；四是 **第 8 轮 PR-0 冻结落地**：卡池按职业 `class` 过滤（剑士池 30 张 / 游侠池 44 张）、文本 lint 专名白名单（74 项）与新分类。**实机边界：C3-1 数据层为静态生效（游侠 4 个主动技能、契约效果、分裂/荆棘词缀与箭矢消耗尚未实现），C4 侧栏 HUD 与 Boss 二/三阶段未做实机验证，`ab_codex` / `ab_unlock` / `ab_daily` / `ab_contract_pick` 已注册但未接线、`ab_skill` 未注册；C2 九区模板仍是 `runtime_wired=false`，运行时仍由旧十间房承担。** **不改动原有路线奖励与普通战斗数值；首领战新增二/三阶段机制。** 它不是 V4 正式版，也不是最终平衡；后续切片会继续加内容。**安装前请备份存档。**

## 环境要求

- **Minecraft Java 版 1.20.1**（数据包与资源包均为 `pack_format 15`）。
- 世界需开启**作弊/管理员权限**（`/trigger` 与 `/function` 需要 OP）。
- 单人存档或局域网主机均可；同一时间只允许一名玩家挑战（多人时其他玩家会收到提示）。
- 本切片承接切片 6 已通过探针服自动验收的内容（自动通关脚本、碑林 E2E、三回响 E2E、动词层 E2E、确认与翻面 E2E、文本探针，均用真实客户端登录/聊天/走门/断线重连）；**切片 7 的裂缝回廊已补做实机 E2E（`e2e_b8.py` 647 项 PASS）**；**切片 8 的存在型精英已通过探针服自动验收（真实登录玩家发 `/trigger`，48 项 PASS）**；**切片 9 的投词祭坛已补做实机 E2E（`tools/e2e_b10.py` 89 项 PASS / 0 FAIL，探针服 + mineflayer 真实右键），成功投词后不再追加空手提示的修复随切片 10 带入（离线 `test_word_altar_ingame.py` 453 项 PASS）**；**切片 10 的卷三 C2 九区 31 模板与三主题只做了离线验收（生成/校验/接线/回归），实机未验证**（真实 `/place template`、开顶昼夜/天气、静水不流、TPS ≥19.5、三幕实机走通、真人试玩均未验）；**切片 11 新增的 C3-1 内容层、C4 侧栏 HUD 14 行、Boss 二/三阶段与 PR-0 冻结只做了离线验收（构建/数据校验/静态注入/lint/测试），实机未验证**（C3-1 事件链与游侠技能、HUD 14 行 + 显示名标题的排版与宽度、Boss 三阶段落点/增援/TPS、`e2e_v4` 与 `e2e_rcon` 实机复跑均未验）；`e2e_v4` 自动通关脚本在切片 10 时已调稳（基线 3 轮 6/6 通关 → 改动后 3 轮 7/7 通关、事件识别 3/3 智能，实机 3+3 轮覆盖 PASS，未提速；B10 合入后复跑 2/2 通关，覆盖事件 + 商店，144.6 s / 72.9 s；**切片 11 未重跑实机 E2E**）；**真人试玩、肉眼观感、其他启动器/版本/服务端核心未验证**。

## 安装

1. 把压缩包里的 `datapack/` **里面的全部内容**复制到存档的数据包目录，目录名用 `bounty_abyss`：
   - 正确：`<world>/datapacks/bounty_abyss/pack.mcmeta` 与 `<world>/datapacks/bounty_abyss/data/abyss/...`
   - 错误：`<world>/datapacks/bounty_abyss/datapack/pack.mcmeta`（多套了一层）
   - `<world>` 是存档文件夹，例如 `.minecraft/saves/<存档名>/`。
2. 把 `resourcepack/BountyAbyssResources.zip` 复制到**存档根目录**（与 `level.dat` 同一层），并重命名为 `resources.zip`：
   - 正确：`<world>/resources.zip`；不要解压，文件名必须是 `resources.zip`，不要放进 `resourcepacks/`。
   - 本资源包不覆盖原版字体和音效；不装资源包时数据包仍能加载，只是没有图标、BGM 和音效（游戏内未验证）。
3. 进入该存档；存档若已开着，输入 `/reload` 或重进一次。聊天栏出现 `悬赏深渊 · Bounty Abyss V3 loaded. Use /trigger ab_help set 1` 即加载成功（本切片沿用 V3 规则与数据版本号，所以加载消息里仍是 V3；压缩包与文档标为 V4 切片 11）；首次进服会看到「开始挑战」「查看玩法」按钮。
4. 输入 `/trigger ab_help set 1` 可随时打开/关闭玩法说明。
5. 点「开始挑战」或输入 `/trigger ab_start set 1`。**首次开始挑战时，游戏会自动放置 10 间房间，请稍等 2-3 秒**再走动；期间不要传送或重登。营地里的十二块碑和碑文会在开局后自动摆好；入口大厅的实词、灯与岔路裂纹会在开局后落位；九间可探索房里的触石、滑石与石名也会在开局时摆好。说词与翻面不需要额外放置：词由聊天命令记录，翻面在局内站滑石时即时改方块。**本切片仍由这 10 间旧房承担实际流程；卷三 C2 的 31 个九区模板与 `world/zones_*` 入口不会随开局自动摆放（见「已知限制」）。** C3-1 的新内容已随数据生效：奇遇房会抽到新增的 8 场奇遇（含 3 条事件链），商店/精英/奇遇的遗物池扩到 20 件，秘卷抽取按职业过滤——当前默认剑士池 30 张（旧 28 张 + 守约、积宝）；14 张游侠卡、游侠技能与契约在选职/接线实装前不可达（见「已知限制」）。

> 卸载：删除 `<world>/datapacks/bounty_abyss/` 与 `<world>/resources.zip` 即可；玩家身上的 `ab_*` 分数/标签无害，可忽略。碑林记录在存档记分板里，卸载数据包后不再显示。

## 操作速查

| 想做什么 | 怎么操作 |
| --- | --- |
| 开始 / 重开 | 点聊天栏「开始挑战」或 `/trigger ab_start set 1`；进行中需先 `/trigger ab_abandon set 1` 放弃当前局再开 |
| 移动 / 普通攻击 | 正常 WASD 移动；**左键**攻击 |
| 主动技能 | **右键「余震符文」（钓鱼竿）**释放范围震荡波；不是潜行键，也不需要双击潜行；基础 4 伤/4 格/5 秒，秘卷可升至 10 伤/6 格/3 秒；**游侠 4 个主动技能（箭雨 / 追猎箭 / 穿云箭 / 回风）尚未实装，不可用** |
| 选秘卷 / 岔路 / 事件选项 | 点聊天栏按钮，或 `/trigger ab_pick1 set 1`、`ab_pick2 set 1`、`ab_pick3 set 1` |
| 走进下一间房 | 清完当前房间后，走进**铁栅门**（踩到门 1.8 格内自动传送）；岔路大厅先点选岔路，再走进任意一道铁栅门 |
| 商店购买 | `/trigger ab_shop1 set 1`（遗物盲盒 18 金）、`ab_shop2 set 1`（秘卷残页 12 金）、`ab_shop3 set 1`（疗伤药膏 10 金），各限购 1 次 |
| 离开商店 | `/trigger ab_leave set 1`（仅商店阶段可用） |
| **裂缝回廊** | 第二、三幕第一次进入战斗房 A 时出现（上一幕岔路**没选的两条路**）：`ab_pick1` / `ab_pick2` 选一条裂缝去经历；`ab_pick3` 绕开（清空这两条裂缝记录，直接开打，本幕不再弹出） |
| **存在型精英** | 每幕第一次进精英房时中央出现「存在」，姿态每 4 秒（80 tick）换一拍，动作栏显示当前姿态；等它摆出可安抚姿态时 `/trigger ab_soothe set 1` 安抚（得遗物，集齐改发 10 金）；摆错会惊动它、节律重来；`/trigger ab_soothe set 2` 摆脱（无奖励）；清场会自行散去；每幕只出现一次 |
| **投词祭坛** | 读碑会磨掉碑名末字并拾得一字（每块碑只磨一次，一次只带一字）；到**奇遇房**的祭坛前**右键**，或用 `/trigger ab_altar set 1` 投下——按固定表长出一寸**桥**（木板桥面 + 木栏）/ **水**（深板岩池沿 + 水源）/ **路**（土径 + 石缘）；每种只长一寸，重复投只回执；成功投词后只回执长出的那一寸，不再追加空手提示，空手投才回「祭坛上没有字可收」；随身有字时读新碑不会掉字、也不磨损新碑 |
| 重抽 | `/trigger ab_reroll set 1`（5 金；幸运硬币可降至 3 金） |
| 首领后休整 | 首领战后的秘卷三选一界面输入 `/trigger ab_buy set 1`（20 金回 8 血，每幕一次） |
| 查看牌组 / 遗物 | `/trigger ab_deck set 1` |
| **触石（摸 / 听 / 说 / 读）** | 走到房间里的纹石 / 回音石 / 低语石 / 刻字石旁，**右键石头**；或用 `/trigger ab_verb set 1`…`5`（1 摸 2 听 3 等 4 说 5 读，作用于当前房） |
| **等** | 站到**滑石**（2×2 苔石）上别动，等 2.5 秒（50 tick）触发；之后每 4 秒（80 tick）给一句短话；走开就重计。若该房已记下词且本局额度未满，站满 50 tick 即触发该房**翻面** |
| **说词（确认协议）** | 在房间里用聊天栏输入 `/trigger ab_word set 1`…`9`（1 灯、2 门、3 影、4 火、5 石、6 水、7 字、8 风、9 归）；**只记下词，不做任何确认/对错提示**；越界（≥10）只回一句「没听清」；局外说词只回一句「不是说话的时候」 |
| **翻面（里侧）** | 记下词后站上**那间房**的滑石 2.5 秒 → 房间翻到里侧；每局最多翻 **2** 间，已翻再站不重翻；词按房保留（同局各房独立，收局/开局清空）；翻面跨局保留到下一局开局（重放模板复位）；`/reload` 不丢词 |
| **读碑** | 走到营地碑林，**右键碑身**；或 `/trigger ab_read set 1`…`12` 读指定碑，`/trigger ab_read set 13` 读最近的碑 |
| 放弃本局 | `/trigger ab_abandon set 1`（已得印记保留；本局会在碑林留下一块「自去」碑） |
| 玩法说明开关 | `/trigger ab_help set 1` |

> 本轮新增的 `/trigger ab_codex`、`ab_unlock`、`ab_daily`、`ab_contract_pick` 四个触发器**已经注册但尚未接线、没有派发**；`/trigger ab_skill` **尚未注册**（C3-3）。它们目前都不能用，请勿当作可用命令；接线方为 W1 图鉴 / W2 解锁树与契约 / W3 每日深渊与 C3-3 游侠技能。

流程：一局 3 幕，每幕 2 个普通阶段 + 1 个首领阶段。每幕第 2 波清完后先走进铁栅门到岔路大厅，在聊天栏三选一（死战 / 精英伏击 / 余烬营地 / 命运岔口 / 流浪商人，三条路随机出现），再走进任意一道铁栅门前往对应房间，完成后进入首领房。**裂缝回廊**：第二、三幕第一次进入战斗房 A 时，上一幕岔路**没选的两条路**会以裂缝回廊出现——`ab_pick1` / `ab_pick2` 选一条：战斗/精英裂缝会在本场正常敌潮之外再刷出该节点的一波敌人，打完后额外结算该节点的金币、印记（精英另有遗物），随后继续本场战斗；休整裂缝先治疗再继续；奇遇/商店裂缝让你先处理完再继续；`ab_pick3` 绕开直接开打。每幕只弹一次；绕开会清空这两条裂缝记录；下一幕的裂缝由上一幕岔路的未选路记录。清完敌人后屏幕会提示「前路已开」，跟着提示走即可。死亡或放弃会结束本局，已得「深渊印记」保留；每局结束都会在营地碑林刻一块碑。**每局开局时，上一块碑会回响到这一局的世界里**：入口大厅浮出上一碑的实词与一盏游荡的灯，到过岔路的局会在岔路大厅留下裂纹。**每间可探索的房间里藏着五层字**：摸、听、等、说、读各一层，第一次触到才显出两行，之后只给一句短话；侧栏的「已触 x/5」记着这间房碰过几处。**确认协议与翻面**：在房间里说「归纳词」只记下；下次在**该房**站上滑石（2.5 秒）房间就翻到里侧——入口 133 格金块生铜绿、战斗房 A 檐灯换魂灯、战斗房 B 黑石换深板岩、岔路金块生铜绿/海晶变荧石、精英房地面灯全灭、休整房营火变魂火、事件房祭坛镀金、商店旗帜红白互换、王座红幡换白幡；每局最多翻 2 间，已翻不重翻，词按房保留、跨局保留；侧栏多一行「里侧 x/2」。**存在型精英**：每幕第一次走进精英房时，房间中央出现一个「存在」——第一幕借光者（点灯/低首/远望，低首时可安抚）、第二幕未完成的婚礼（迎宾/起舞/静默，静默时可安抚）、第三幕折叠者（展开/合拢/静止，静止时可安抚）；姿态每 4 秒换一拍，动作栏显示当前姿态；可安抚姿态时聊天栏出现提示与按钮，`/trigger ab_soothe set 1` 安抚成功得一件遗物（集齐改发 10 金币），摆错会惊动它并重置节拍；`/trigger ab_soothe set 2` 可摆脱（无奖励）；清场时它自行散去；每幕只出现一次，新局重置。**投词祭坛**：读碑时题名之后、正文之前会磨掉该碑家族名的末字并把这一字收进随身（11 个互异单字：字 / 竟 / 去 / 章 / 取 / 遇 / 遗 / 物 / 伏 / 歇 / 刃；每块碑只磨一次，一次只带一字）；随身有字时读新碑只提示先投下，不掉字也不磨损新碑。到奇遇房「三阶蜡烛祭坛」前**右键**（或 `/trigger ab_altar set 1`）投词：字、遇、遗 → 桥；去、竟、歇 → 水；章、取、物、伏、刃 → 路。首次投下在祭坛东侧长出一寸结构，成功投词后只回执长出的那一寸（不再追加空手提示，空手投才回「祭坛上没有字可收」）；重复投同类只消耗字并回执；已长出的寸在每局开局由 `word_altar/apply` 复原。 **C3-1 内容**：奇遇房事件池由 12 场扩到 20 场（新增 13–20；13→14、15→16、17→18 三条链，链尾只由链头带出、不进常规池；常规池 17 条）；遗物池扩到 20 件，商店遗物盲盒与精英/奇遇掉落都从 20 件里抽；牌组面板与抽取按职业过滤，当前默认剑士（class 1）池 30 张（旧 28 张 + 守约、积宝），14 张游侠卡与游侠 4 技能、契约、分裂/荆棘词缀等仍待后续切片。 **首领战**：三首领血量首次降到 **65%** 以下进二阶段（原 50%），再降到 **35%** 以下进第三阶段——劫掠督军「塌墙」每 100 tick 在玩家脚下预警落石并周期性召援（上限 4），烈焰君王「圣咏」每 100 tick 在 boss 四角 ±5 格预警火柱（同时给自己加速 4 秒）并召援（上限 2），深渊领主「碑影」每 120 tick 在 boss ±7 格四向预警落碑（每块间隔 8 tick）并召援（上限 2）；伤害均为 `minecraft:generic`、只打玩家，落点先出粒子/音效预警（落石 20 tick、火柱 24 tick、落碑 30 tick）再落下。

## 这个切片有什么新东西

- **卷三 C3-1 内容层（新；数据/静态生效，动态项未实装）**：
  - **规模**：秘卷 **44** 张（29–42 共 14 张游侠卡 + 43 守约 / 44 积宝 2 张中立；`class` 字段 42 张游侠专属、2 张通用）、遗物 **20** 件（9–20，全部补 `rarity`；旧 8 件效果/文案零改）、奇遇 **20** 场（13–20；事件级 `acts`、`chain_only`、选项级 `next` 链、效果键 `arrows`）、**10 条契约**（1–5 基础、6–10 挂 `ab_unlock_7`）、**8 种词缀**（+分裂 split / 荆棘 thorns）、游侠职业（class 2，解锁 30 印记、标签 `ab_unlock_3`、被动「远目」）与 **5 个技能**（震荡波（余震）+ 箭雨 / 追猎箭 / 穿云箭 / 回风）。
  - **静态生效（已接入现有注入点）**：守约（第 15 层后受致命伤保留 1 血并回抗性/加速）、积宝（结算把金币 1/10 封顶 3 转入本局印记）；遗物 9/15 弦音盒/铜弦匣（波始发箭 + 金币）、10/17 猎获袋/回风匣（击杀得金/箭）、11 砺石（技能伤害）、12 风铃（技能冷却 +8）、14 赤铜哨（半血以下清场回 8 血）、18 守夜灯（首领战开场 8 点伤害吸收）、19 悬赏令残页（首领战开场回 4 血、首领清场 +2 印记）、20 备份弦（每幕开场 6 箭 + 1 金）；游侠 kit（`kit/ranger`）；事件 13–20 的金币/生命/印记/遗物/秘卷效果与三条事件链（`event/roll` 先消费 `#run ab_evnext`，链尾不出现在常规池）。
  - **1.20.1 治疗归一化**：`instant_health` 在 1.20.1 只认 4 的倍数，正数回复统一按 4 HP 粒度取整（事件 13 选 3 回 4、15 选 1 回 8、17 选 2 回 4、18 选 3 回 8、20 选 3 回 4；遗物 14 赤铜哨 6→8）；负数扣血仍走 `/damage`（-3/-2 保留）。
  - **未实装**：游侠 4 个主动技能函数（`skill/use/2..5`）、`ab_skill` 触发器、`ab_shot`/`ab_bolt` 判定、猎印与箭矢消耗/补给、14 张游侠卡动态效果、契约钩子与契约选择、分裂/荆棘词缀函数、游侠被动「远目」、选职入口、B2 碑文池扩池（新事件/遗物仍回退白碑）、遗物按职业过滤。
  - 离线验收：`test_c3_data.py` **127 PASS / 0 FAIL**；`test_build.py` PASS；`test_lint_corpus.py` **267 PASS**；`gen_world --check` PASS；`test_slice.py` PASS。**实机未验证**（事件链奇遇体验、新遗物叠加、游侠 kit 平衡均未实机跑）。
  - 详见 `docs/research/2026-12-29-c31-data-report.md` 与 `docs/versions/v4-slice.11.md`。
- **C4 侧栏 HUD 14 行 + C4 公共注册（新；实机未验）**：
  - **侧栏 14 行**：阶段（`第N幕·N阶段`）、生命、金币、印记、本局印记（行内显示 `本局+N`）、秘卷（牌组张数）、遗物 `x/20`、碑词 `x/12`、契约（`无` / 名称）、每日（`未开启` / 名称）、图鉴 `x/60`、连杀、已触 `x/5`、里侧 `x/2`（`confirm` 行，B5 翻面数）；标题为 `ab_hud` 显示名「悬赏深渊」，不占独立行。`hud/sidebar_update` 固定调用 14 个行函数（`stage → hp → gold → marks → runmarks → deck → relics → stele → contract → daily → codex → kills → verb → confirm`），`hud/*` 共 15 个文件；行分数 15..2。
  - **C4 公共注册**：7 个本局状态（`ab_daily_on/win/c/p/n`、`ab_free_reroll`、`ab_revive_used`）进 `STATE_OBJECTIVES`；13 个持久字段（`ab_codex_*` 6 项、`ab_stele_read`、`ab_unlock_mask`、`ab_daily_*` 5 项）进 `C4_PERSISTENT_OBJECTIVES`（`player/tick` 补 0，不受 `reset_scores`/`cleanup` 清零）；`#daily ab_day` / `#daily ab_daily_pending` 两个全局；4 个触发器 `ab_codex`、`ab_unlock`、`ab_daily`、`ab_contract_pick` 追加进 `TRIGGERS`（18→22，仅清零 + enable，无派发，**未接线**）。
  - **假名占位**：14 行共 **752** 个行名（`9/81/201/101/101/26/21/13/11/17/61/101/6/3`）；契约 / 每日行优先读 `game.json`，缺失回退冻结表；`#run ab_daily_on` 恒 0 → 每日行固定显示「未开启」；图鉴/解锁/每日等数据未接入，行内数字恒为 0/占位。
  - 离线验收：`test_c4_systems.py` PASS、`test_build.py` PASS、`test_confirm_ingame.py` 184 PASS、`test_e2e_v4.py` 的 HUD 段通过；**实机 14 行 + 显示名标题的上限/宽度、bot 正则与观感未验证**；W1（图鉴）/ W2（解锁树与契约）/ W3（每日深渊）未实现，接线方为后续切片。
  - 详见 `docs/research/2026-12-29-w4-hud-report.md` 与 `docs/versions/v4-slice.11.md`。
- **C3 Boss 二/三阶段（新；实机未验）**：
  - **二阶段 65%**：三首领 `enrage.threshold` 0.50→**0.65**（101 劫掠督军 52、201 烈焰君王 78、301 深渊领主 117）；**三阶段 35%**（阈值 28 / 42 / 63）；`#run ab_bphase` 0→1→2，第三阶段以 `title` 字幕播报「塌墙 / 圣咏 / 碑影」。
  - **101 塌墙**：每 100 战斗 tick（beat 100..500/0）在玩家当前位置落石（20 tick 预警 → 半径 2.5 内 4 伤）；进 P3 召 `h_rust`×2，每 200 tick 再召 2（`ab_p3add` 上限 4）。**201 圣咏**：每 100 tick 在 boss 四角 ±5 格（y=252）预警火柱（24 tick → 半径 3 内 5 伤），同拍给自己速度 I 4 秒；每 200 tick 召 `mag_ember`×1（上限 2）。**301 碑影**：每 120 tick 在 boss ±7 格四向预警落碑（30 tick → 半径 3 内 6 伤，四块以 8 tick 间隔依次预警）；进 P3 召 `ws_abyss`×1，每 200 tick 再召 1（上限 2）。
  - **节拍**：`#run ab_beat` 每战斗 tick +1、600 归零（仅 `ab_phase 1` 推进），新局/每波开始/首领出生归零；`#run ab_p3add` 记录本场 P3 累计增援预算（不随增援死亡递减）。
  - 离线验收：`test_build.py` PASS、`test_lint_corpus.py` 267 PASS、`test_gen_world.py` PASS；**实机未验证**（三 Boss 进 P3、落点可躲性与命中率、增援上限、`e2e_rcon` 45% 断言、`e2e_v4` 3 轮通关与时长、`schedule`/marker 时序、TPS ≥19.5 均未验）。
  - 详见 `docs/research/2026-12-29-boss-p3-report.md` 与 `docs/versions/v4-slice.11.md`。
- **第 8 轮 PR-0 冻结落地（卡池 class 过滤 + lint 白名单/分类）**：
  - **卡池按职业过滤**：`build.card_pools` 按 `class` 分池（通用卡进所有池、专属卡只进本职业池）；当前生成的是剑士池（`class_id=1`）**30 张**（旧 28 张 + 守约/积宝），游侠池 **44 张**为数据就绪（未生成/未可达）；`draft/check` 保留 class 条件作双保险。
  - **文本 lint**：`PROPER_NOUNS` 冻结 **74** 项专名白名单，新增 `contracts` / `classes` / `skills` 等分类；新文本全部入档并通过 lint（`texts=1,256`：碑文 87 / 叙事 873 / 界面 296，`pack_components=1,605`，0 违规 / 0 未分类）。
  - **冻结规范**：`docs/design/2026-12-29-c3-c4-pr0-freeze.md` 固化 C3/C4 共享接口、命名、计数、坐标与错误表；**U1–U6 待用户拍板**（已按默认实现，详见「已知限制」）。
  - 详见 `docs/versions/v4-slice.11.md`。
- **卷三 C2 九区 31 模板 + 三主题（切片 10；离线就绪，未接入运行时）**：
  - **31 个卷三九区模板**：`abyss:zones/camp`（营地，1 个）+ 三幕各 10 类房间（`entrance` 入口、`combat_a` / `combat_b` / `combat_c` 三间战斗房、`elite` 精英、`rest` 休整、`event` 奇遇、`shop` 商店、`fork` 岔路、`boss` 王座），共 31 个结构 NBT，位于 `pack/data/abyss/structures/zones/`；旧十房 `abyss:rooms/*` 原样保留。
  - **三套主题**：第一幕「叠墙聚落」、第二幕「肋穹厅堂」、第三幕「白地碑林」，营地共用；17 个开顶、14 个封顶；水只出现在 6 个模板里（第一幕战斗房 C 3 处共 16 格、第三幕战斗房 C 3 处 380/380/379 格），全部 `level=0` 静水。
  - **三幕独立翼布局**：`game.json["world"]["zones"]` 定义三幕各自的独立翼区（x=2432..2671，z=2432..2831）；营地 + 31 个区块对齐的房间盒与 31 条 forceload 区块盒（200 区块），旧十房 + 竞技场占用 44 区块，合计 244/256 区块/维度，无重叠、留 12 格余量。
  - **7 个新入口函数**：`world/zones_forceload`（31 条 forceload）、`world/zones_setup`（forceload → 清旧 `ab_zone_gate` → 摆 31 个模板 → 放 64 个门标记）、`world/zones_act/1`..`3`（单幕 10 个模板）、`world/zones_sync_act`（按 `#run ab_act` 派发）、`world/zones_cleanup`（清 64 个标记 + 移除 31 条 forceload）。
  - **不接入旧运行时**：`runtime_wired=false`、`staging.run_start_hook="not_wired"`；旧十房 `rooms/` 的运行时/坐标、`world/setup`、`run/start`、`run/next_act` 与 `load`（仍只 forceload 旧 44 区块）零改动，旧 E2E 保持兼容。**切片 10 里九区模板只做离线生成/校验，不会随开局自动摆放。**
  - **离线验收**：`gen_world.py --check` → 10/10 rooms + 31/31 zone templates + 3/3 word-altar + 244/256 forceload PASS；新增 `tests/test_gen_world.py` PASS；`test_build.py` 956 函数 / 75 谓词 / 1,083 文件（切片 10 时）；切片 11 现 **1,125 函数 / 159 谓词 / 1,336 构建文件**；离线构建 / 校验 / 专项测试绿，全量回归由主会话并行复核。**实机未验证**（真实 `/place template`、开顶昼夜/天气、静水不流、TPS ≥19.5、三幕实机走通、真人试玩均未验，见「已知限制」）。
  - 详见 `docs/versions/v4-slice.10.md` 与 `docs/research/2026-12-29-c2-nine-zone-templates.md`。
- **B10 投词祭坛（切片 9；切片 10 补实机验收与修复）**：
  - **读碑掉词**：读碑（右键碑身或 `/trigger ab_read set 1`..`12`，13 = 最近的碑）时，题名之后、正文之前调用 `word_altar/read/{{槽位}}`：按碑的家族名末字确定性掉落（11 个互异单字），收进随身（`@s ab_waltar` 1..11；一次只带一字）。每块碑只能磨一次（`#worn1..12`）：已磨过的碑再读照常出题名/正文并提示磨损，不再掉字；随身有字时读新碑不会掉字、也不磨损该碑（提示先投下）。
  - **祭坛投词**：奇遇房「三阶蜡烛祭坛」前召唤了一个 `interaction`（tag `ab_altar_int`，1.8×2.8，位于 (2057.0, 252.0, 1949.5)），**右键**触发进度 `abyss:altar_offer`；也可用 `/trigger ab_altar set 1`。空手只回一句提示；持字则按固定表把词投成世界的一寸。
  - **固定映射（词 → 桥 / 水 / 路）**：字、遇、遗 → **桥**（橡木木板桥面 15 + 橡木栅栏 10）；去、竟、歇 → **水**（錾制深板岩池沿 12 + 3 格水源）；章、取、物、伏、刃 → **路**（土径 5 + 石缘：圆石 3 / 苔石 5 / 石砖 2）。
  - **长出一寸**：三种效果各有 5×3×3 结构 NBT（`abyss:word_altar/{{bridge,water,road}}`），放在奇遇房祭坛东侧（本地 (15,1,10) / (15,1,13) / (15,1,16)，世界 (2063,252,1946/1949/1952)）；首次投下 `place template` 长出一寸并播报，重复投同类只消耗字并回执、不再叠加；每局开局 `run/start` 在 `world/setup` 与 `echo/apply` 之后由 `word_altar/apply` 复原已长出的寸。
  - **状态与接入**：新增档案 objective `ab_waltar`（`@s ab_waltar` 当前持字、`#worn1..12` 各碑磨损、`#raised_bridge/water/road` 三种是否长出；跨局、跨 `/reload` 保留，`run/reset_scores` 不清）；新增 `/trigger ab_altar`；帮助新增第 14 条；不改战斗数值、房间模板、B2 碑林、B9 存在与原有路线奖励。
  - **实机验收与顺序修复（切片 10）**：`tools/e2e_b10.py` **89 项 PASS / 0 FAIL**（2026-12-29 复跑；探针服 + mineflayer 真实右键）。修掉「成功投词后仍追加『祭坛上没有字可收…』空手提示」：`word_altar/offer.mcfunction` 先判空手、成功投词后只回执并有播报；`test_word_altar_ingame.py` 增至 **453 项 PASS**（含顺序回归断言）。
  - 离线验收 `tests/test_word_altar_ingame.py` **453 项 PASS**；其余实机未验：真人右键手感、真实战斗刻碑后读碑、桥 / 水 / 路观感与水面流动、多人、整服重启持久（`/reload` 与下一局开局复原已在实机验证，见「已知限制」）。
  - 详见 `docs/versions/v4-slice.9.md`（设计）与 `docs/versions/v4-slice.10.md`（实机验收与修复）。
- **B9 存在型精英（切片 8）**：
  - **会呼吸的存在**：每幕第一次走进精英房时，房间中央生成一个 armor_stand 存在（不可见、无敌、无重力、静音、持久），按幕取三位之一：借光者 / 未完成的婚礼 / 折叠者；名字用标题与动作栏显示。
  - **姿态节律**：每 80 tick（4 秒）换一拍，三姿态循环（0→1→2→0），动作栏播报 `名字 · 姿态`；到达可安抚姿态时才提示 `此刻可以安抚。`，并给聊天栏可点的 `[ 安抚 ]` / `[ 摆脱 ]` 按钮。
  - **安抚**：`/trigger ab_soothe set 1`（可点按钮或命令）。姿态正确 → 播成功文案、给一件随机遗物（遗物集齐时 +10 金币）、标记本幕已处理、实体消失；姿态不对 → 播惊动文案、姿态回到 0、节拍重置 80 tick、实体保留。
  - **摆脱**：`/trigger ab_soothe set 2` 随时可摆脱（无奖励），同样标记本幕已处理、实体消失；无存在时触发只回一句提示。
  - **清场 / 新局**：`route/cleared` 入口先让存在散去（记本幕已处理）；新局 `run/start` / `run/cleanup` 清状态与实体，下一局可重新出现。
  - **不改原有流程**：不改变战斗数值、房间与路线奖励；新增 `/trigger ab_soothe`（1 安抚 / 2 摆脱），新增 4 个状态计分项（`ab_presence` / `ab_pres_pose` / `ab_pres_beat` / `ab_pres_done`），21 个 `abyss:presence/*` 函数；不新增 `ab_phase` 阶段、`ab_phase` 语义不变；`game.json` 新增 `presence` 块。
  - 实机 E2E（探针服 + mineflayer 真实 `/trigger`）**48 项 PASS**，证据 `tests/evidence/b9-e2e-playthrough.txt`。
  - 详见 `docs/versions/v4-slice.8.md`。
- **B8 裂缝回廊（切片 7）**：
  - **未选的路**：每幕岔路三选一后，另外两条路会记进「裂缝」（`ab_rift1` / `ab_rift2`）；第二、三幕第一次进入战斗房 A 时弹出「裂缝回廊」菜单（`ab_pick1` / `ab_pick2` 选一条，`ab_pick3` 绕开）。
  - **借其难度**：战斗/精英裂缝在正常阶段敌潮上追加该节点的一波敌人（同一房间、同幕数值），清场后额外结算该节点的金币与印记，精英另有遗物；随后继续本场战斗。
  - **拾其馈赠**：休整裂缝先治疗再开打；奇遇/商店裂缝按原有事件/商店界面处理（选项/离开后自动回到战斗，不走岔路完成流程）。
  - **每幕一次**：进入战斗房 A 时若带着裂缝就弹一次（`ab_rift_gate` 防同帧直接开打）；选择或绕开都会清空两条裂缝记录，下一幕的裂缝由上一幕岔路三选一重新记录（`ab_rift1` / `ab_rift2`）。
  - **不改原有流程**：不新增 `/trigger` 命令，不改原有路线奖励、阶段推进与三幕结构；`ab_phase` 增加第 7 阶段（裂缝菜单）。
  - 实机 E2E（`tools/e2e_b8.py`）**647 项 PASS**，证据 `tests/evidence/b8-e2e-playthrough.txt`。
  - 详见 `docs/versions/v4-slice.7.md`。
- **B7 文本整肃**：
  - **三档 lint**：`tools/textlint.py` 新增「界面」档（`kind="ui"`），与碑文（8–40 字 + 硬规则 + 双读法）、叙事（硬规则、不查字数）、界面（只查 4 条风格硬规则：比喻 / 不是X是Y / 顿悟句 / 解释词）分工；`tools/lint_corpus.py` 把六类源（`game.json` 的事件、遗物、敌人、首领、引言、界面文案，以及碑池、回响词、动词层、确认词、翻面文案、数据包内提示）按来源自动分档后逐条扫描。B7 接入时全量 1016 条（碑文 87 / 叙事 740 / 界面 189）**零违规**；切片 11 现全量 **1,256 条**（碑文 87 / 叙事 873 / 界面 296）+ pack **1,605 组件**，仍零违规。
  - **12 个旧名**：饮血者→饮锋者、血契→赤契、锈铁弓手→锈铁弓兵、余烬刽子手→余烬行刑官、沸血潮汐→沸潮、血石护符→赤石护符、金币磁石→聚金磁石、巨人心脏→巨人炉芯、血战岔路→死战岔路、血泉→赤泉、老兵遗物→老兵旧物，另含第一幕副题「铁锈里藏着第一滴血」→「铁锈里藏着第一道旧伤」；怪物名、遗物名、路线名、事件名、函数名同步替换，旧名只保留在 v1–v3 与 slice.1–2 历史文档。
  - **34 处事件文案（46 对替换，命中 43 行）**：事件正文、结果、选项与提示按叙事档重写（如赤泉、受伤的冒险者、石碑低语等），全部通过 `textlint`；实机文本探针用真实客户端抓取聊天 / 标题 / `title` 输出（赤泉、受伤的冒险者、石碑低语、死战岔路，**22 项 PASS**，见 `tests/evidence/b7-text-probe.txt`）。
  - **不动**：不改玩法、数值、ID、方块与房间结构，`ab_*` 触发器与命令保持不变。
  - 详见 `docs/research/2026-12-29-b7-text-lint.md`。
- **B5 确认协议 + B6 里侧翻面（新）**：
  - **说词**：九词 `灯 门 影 火 石 水 字 风 归`，在房间内用 `/trigger ab_word set 1`…`9` 说；**只记下词，不做任何确认/对错提示**；越界（≥10）只给一句「没听清」；局外说词只给「不是说话的时候」。
  - **翻面**：记下词后，站上**那间房**的滑石 2.5 秒 → 该房翻到「里侧」，并浮出翻面两行字（金/黄，按该房的词渲染；岔路/商店/王座另有 1–2 行 aqua 短句）；每局最多翻 **2** 间，已翻再站不重翻；词按房保留（同一局内相邻房互不覆盖，收局/开局清空；`/reload` 不丢词）、翻面跨局保留（收局不清方块，下一局开局重放模板复位）。
  - **九房里侧**（三幕 × 三区：视觉 / 灯光 / 方块替换）：入口 133 格金块→铜绿；战斗房 A 8 盏檐灯→魂灯 + 8 处菌光→海晶灯；战斗房 B 四族黑石→四族深板岩（1127 格）；岔路 21 格金块→铜绿 + 4 格海晶→荧石；精英房地面 8 盏灯全灭；休整房 4 处营火→魂火 + 6 盏檐灯→魂灯；事件房祭坛 49 格→黑石/鎏金/錾制黑石；商店两面旗红白互换；王座两面红幡→白幡。触石与滑石（每房 8 格保护格）永不被翻动。
  - **HUD**：侧栏在「已触 x/5」下多一行「里侧 x/2」；开局提示多一句「它不答话」。
  - 词表 9 词 × 9 簇 × 12 词 = 108，翻面文案 9 房 × 2 行（各房恰一行含 `{{word}}`）+ 4 行额外；详见 `docs/research/2026-12-29-b5-confirm-flip-e2e.md`。
- **B4 空白动词层**：九间可探索房间（入口、战斗 a、战斗 b、精英、休整、奇遇、商店、岔路、首领王座）各有五处可触——
  - **摸**（纹石 `chiseled_deepslate`，白字）、**听**（回音石 `amethyst_block`，青字）、**说**（低语石 `lodestone`，紫字）、**读**（刻字石 `chiseled_polished_blackstone`，绿字）：**右键石头**；**等**（滑石 `mossy_stone_bricks`，2×2，黄字）：站上去等 2.5 秒。每块石头旁有一块小石名（摸 / 听 / 等 / 说 / 读），不用猜。
  - **首触才出字**：第一次触到哪一层，那层两行字才在石头上方浮出来（2 行，每行 6–13 字，共 15–23 字）；没触过的层不会出现任何字。
  - **重复触只给短话**：同一层再触（或再站满 4 秒），聊天栏只给一句 5–10 字的短话，不再出字、不涨计数。
  - **HUD「已触 x/5」**：侧栏在「连杀」下面多一行，显示当前房间触过几层；换房从 0 起、回旧房又记起来。
  - **兜底**：`/trigger ab_verb set 1`…`5`（1 摸 2 听 3 等 4 说 5 读，作用于当前房）；越界或没开局会给提示。
  - **重置与收尾**：新局开始清掉所有层与浮字；一局结束浮字收走，触石、滑石与石名保留。
  - 文本 45 组 90 条（45 条首触两行 + 45 条重复短句），过 `textlint` 零违规；与碑池 87 条不撞句；详见 `docs/research/2026-12-29-b4-verb-texts.md`。
- **B3 世界三回响**：世界只回应三件事——
  - **措辞回响**：下一局开局时，入口大厅西墙浮出上一块碑里的一个实词（金色大字，2–4 字）；上一块是「无字」碑则无字。
  - **存在转向**：入口大厅多一盏「游荡的灯」（原版悦灵，无 AI、静音、无敌），沿四角巡游；节律由上一块碑的类别决定：`未竟 / 逢遇 / 破伏 / 交刃` → 急（15 秒一圈）；`终章 / 拾遗 / 暂歇` → 缓（50 秒一圈）；`无字 / 易物` → 常速（30 秒一圈）；`自去 / 未取` → 停（悬在入口北侧不动）。
  - **路径记痕**：到过岔路大厅的局，会在下一局岔路大厅的地板上多一道黑石裂纹；随到过岔路的局数累计，最多六道（六道位置不同）；第一道在东北角，依次补到西侧和南侧走廊。
  - 生效时机：回响在**下一局开局**时摆放/重置；上一局的灯与浮字留在原地直到下一局开始；裂纹在下一局开局才落到地面（刻碑那一刻当前局地板不变）。
  - 白碑（无字）也参与：无实词；灯常速；裂纹照常累计。
- **B2 营地碑林**：
  - 营地三面环立 **十二块碑**（北 4 / 西 4 / 东 4）；每局结束自动刻一块，题名 `第 N 碑 · <类>`：`终章`（胜利）、`未竟`（败北）、`自去`（放弃）、`无字`（白碑）、`未取`（回避奇遇）、`逢遇`（经历奇遇）、`拾遗`（拿过遗物）、`易物`（买过东西）、`破伏`（精英）、`暂歇`（休息）、`交刃`（战斗）。这十一个类别同时决定下一局「游荡的灯」的节律。
  - 碑文 9–17 字、一到两行（金色题名 + 白色正文），按该局真实做过的事从 87 条离线碑文池里取：胜/败/放弃按结局与幕取；中途离开（静默）按事实精确选——买过东西→商店、回避/选择过的事件→对应事件、拿过遗物→对应遗物、走过的岔路→对应节点，都没有则落白碑。
  - 读碑：**右键碑身**或 `/trigger ab_read set 1`…`12`，聊天栏依次显示题名与正文；`13` 读最近的碑；空槽会提示「（第 K 块碑还空着。）」。十二槽写满后回绕覆盖最旧的一块。
  - 静默记碑：中途关游戏或断线不会丢——离开约 10 秒（200 tick）后自动刻碑；下次进服回到营地，并看到「上一局没有走到尽头，碑替你记下了」与读碑按钮。
  - 持久：碑文与轮转位置存于存档记分板，重启服务端仍在（约 2–4 秒后完成重绘）。
  - 提示：胜/败/放弃后聊天栏出现「碑林记下了这一局。[ 读最近的碑 ]」按钮（`/trigger ab_read set 13` 兜底）。
- **M1 世界化（第一幕）**：
  - 10 间 27×8×27 房间：营地、入口大厅、战斗房、战斗房·深处、精英伏击、余烬营地、奇遇、流浪商人、岔路大厅、首领王座，各有主题与中心地标。
  - 清场后「前路已开」→ 走进铁栅门换房；第 2 波后先到岔路大厅选路线；原 `/trigger ab_pick*` 保底仍可用。
  - 侧边栏 HUD 八行：阶段、生命、金币、印记、遗物、连杀、已触（切片 4 起「已触 x/5」）、里侧（切片 5 起「里侧 x/2」）；切片 11 起扩展为 **14 行**（见上）。
  - 开局 60 秒引导：按当前阶段在动作栏提示下一步该做什么。
  - 10 个图标 + 1 首第一幕 BGM + 5 个音效（需正确安装资源包）。
- **V3 完整规则（已按 C3-1 扩容）**：44 张秘卷（当前剑士池 30 张）、20 件遗物、20 个奇遇、8 种精英词缀、4 条流派协同、18 种基础敌人 + 3 个首领、商店/重抽/休整/牌组/放弃。
- **兼容**：V3 的 `/trigger ab_*` 操作方式保留；原有 `ab_*` 分数继续沿用。

## 已知限制

- **C3-1 数据层的边界（静态生效 / 动态未实装）**：44 张秘卷、20 件遗物、20 场奇遇、10 条契约、8 种词缀、游侠职业与 5 个技能的数据与校验已入 `game.json`；**已生效**的只有静态注入点（守约、积宝、遗物 9–20 的静态/条件效果、游侠 kit、事件 13–20 的金币/生命/印记/遗物/秘卷与事件链、1.20.1 治疗归一化）；**未实装**：游侠 4 个主动技能（`skill/use/2..5` 不存在，`ab_skill` 未注册）、`ab_shot`/`ab_bolt` 判定、猎印与箭矢消耗/补给、14 张游侠卡动态效果、契约效果与契约选择/锁（`contracts` 只有数据，无运行时消费者）、分裂/荆棘词缀函数（不进精英词缀池）、游侠被动「远目」、选职入口（无人把 `ab_class` 设为 2，`ab_class` 默认 1，故 14 张游侠卡、游侠 5 技能、游侠池在实机流程里不可达；`kit/ranger` 与 `run/start` 的 `#run ab_class matches 2` 分支为死路径）、遗物按职业过滤（剑士仍可能随机到 13/16 纯游侠件）、B2 碑文池扩池（新事件/遗物回退白碑、`quiet_pick` 不含它们）；事件 `arrows` 键只有占位（`# arrows: deferred to C3-3`）；**未实机验证**：事件链奇遇体验、新遗物与旧遗物叠加、剑士池 30 张的抽取分布、游侠 kit 实战平衡。
- **C4 侧栏 HUD 的边界**：14 行固定顺序（阶段 / 生命 / 金币 / 印记 / 本局 / 秘卷 / 遗物 x/20 / 碑词 x/12 / 契约 / 每日 / 图鉴 x/60 / 连杀 / 已触 x/5 / 里侧 x/2）+ `ab_hud` 显示名标题「悬赏深渊」（`hud/*` 共 15 个文件 = 14 个行函数 + `sidebar_update`；`sidebar_update` 固定调用 14 个行函数，行分数 15..2）；**假名占位**：14 行共 752 个行名（`9/81/201/101/101/26/21/13/11/17/61/101/6/3`），数据未接入时显示 0/占位；契约 / 每日名优先读 `game.json`（缺失回退冻结表），「每日」行因 `#run ab_daily_on` 恒 0 固定显示「未开启」，图鉴 / 解锁 / 每日数据未接入；新增 4 个 trigger `ab_codex` / `ab_unlock` / `ab_daily` / `ab_contract_pick` 只注册、无派发（W1 图鉴 / W2 解锁树与契约 / W3 每日深渊未实现），`ab_skill` 未注册；**未实机验证**：14 行 + 标题在 1.20.1 侧栏的行数上限、最宽行是否溢出、观感、bot 正则、`e2e_v4` / `e2e_rcon` 复跑。
- **Boss 二/三阶段的边界**：三首领 `enrage.threshold=0.65`、`p3.threshold=0.35`（P2 阈值 101=52、201=78、301=117；P3 阈值 28/42/63）；P3 机制只用 vanilla `marker` + `schedule` + `/damage … minecraft:generic`（只打玩家，受护甲/吸收减免）；`#run ab_p3add` 是每场累计预算（不随增援死亡递减；101 P3 合计最多 4 只、201/301 各 2 只；101 若 P2 两只仍存活场上可达 6 只）；201/301 落点竖直贴 `world.floor_y+1=252`，换 C2 地面高度需同步；201/301 音效为自选（`entity.blaze.ambient` / `entity.wither.spawn`），未按设计核对；**未实机验证**：三 Boss 进 P3、落点可躲/命中率、增援上限、`e2e_rcon` 45% 断言、`e2e_v4` 3 轮通关与时长（设计预计 +8–12 秒/局）、`schedule … 0t/20t/…` 与 marker 在 1.20.1 的时序、`minecraft:generic` 与护甲/吸收的实际交互、TPS ≥19.5。
- **PR-0 冻结的边界（U1–U6 待决）**：本轮按默认落地的冻结项——卡池按 `class` 过滤、`PROPER_NOUNS` 74 项专名白名单与 `contracts` / `classes` / `skills` 分类、C4 命名/计数/坐标；**U1 幕名/Boss 名迁移（留 C6，现仍 锈铁斗场/余烬回廊/永夜王座）**、**U2 每日=日期查表（无 RNG 种子）**、**U3 图鉴 60 构成（敌 21 + 区 9 + 首领 3 + 遗物 20 + 事件 7）**、**U4 500 印记与十局节奏（0/15/30/50/70/90/110/135）**、**U5 游侠门槛 30 印记与契约 6–10 挂 `ab_unlock_7`**、**U6 每日 e2e 固定日 20270107**——均按默认实现/冻结、待用户拍板；图鉴/解锁树/每日/契约选择等属 W1–W3，未实装。
- **运行时仍只有第一幕的旧十间房**：第二、三幕按 V3 规则继续复用同一套 10 间房；本切片随包带入了卷三 C2 的 31 个九区模板与三主题，但 `runtime_wired=false`，不会随开局自动摆放，旧十房流程/坐标/`world/setup`/`run/start` 全部未接（见「九区模板（C2）的边界」）。
- **真人试玩与观感未验证**：自动通关与碑林 / 三回响 / 动词层 / 确认与翻面 / 裂缝回廊 / 存在型精英 E2E 已在探针服跑通（真实客户端登录/聊天/走门/断线重连；投词祭坛已由 `e2e_b10.py` 补做真实右键 89 项 PASS），但**真人肉眼观感**——侧边栏 HUD、60 秒引导、图标字体、BGM/音效、十间房渲染、九区 31 模板与三主题的画面/开顶昼夜/天气、营地里碑的题名/正文位置与字号/颜色、入口大厅的实词浮字与游荡的灯、岔路裂纹的可见度、九间房里触石与石名的位置、首触两行浮字的字号/遮挡/可见性、滑石踩踏面——未验证；**真人右键碑身与右键触石**未人工验收（协议层已由 mineflayer 真实右键通过：B2 读碑、B4 D3 触石 `player_interacted_with_entity` → 单 criterion 进度 → 奖励函数；真人鼠标操作与观感仍待复核）。
- **真人通关时长与性能未验证**：完整第一幕的真人通关时长、TPS / `Can't keep up` 尚未测量；C2 的 31 条 forceload（200 区块）与 31 个模板的实机 TPS 也未测；离线测试与自动脚本通过不代表游戏内完全流畅。触石/石名/浮字全部是实体展示（清场后约 48 命中箱 + 45 石名；首触浮字每层 2 个，翻面浮字最多 166 行），60 秒自动清理动词浮字；未做 TPS 压测，详见 `docs/research/2026-12-29-b4-verb-e2e.md` 与 `docs/research/2026-12-29-b5-confirm-flip-e2e.md`。
- **多人语义**：同一时间只允许一名玩家挑战；碑林、回响、动词层、确认与翻面按单人/单机语义设计——「已触」计数与首触旗标、`ab_confirm`（词/已翻/额度）、`ab_word` 触发器均为全局单份档案（与 `#run` 同约定），静默记碑只在没有任何人处于挑战中时计时，多人服务器上的行为未定义；游荡的灯是单只共享实体。
- **碑林与回响已知取舍**：概率奇遇的 success/fail 两个分支共用同一事件选项的一条碑文（每个事件 2 条：选项 1、选项 2；`dice_gamble` 的选项 2 取 fail 分支）；静默记碑只选与事实精确吻合的条目（不猜）；白碑 4 条。B1 的 18 条双读法仍待人工抽样复核。
- **三回响的边界**：每次开局只回响**最近一块碑**；措辞回响只放 2–4 字实词（不做整句拼接）；灯的节律按碑的类别决定，不按具体事件；裂纹只记「到过岔路大厅」的次数（最多六道），不区分选了哪条路；裂纹在下一局开局才落地（刻碑后当前局地板不变）；上一局的灯与浮字保留到下一局开局才被替换。B3 只做这三件，不含确认协议与里侧特性。
- **动词层的边界**：每房 5 层只做「首触出两行字 + 重复触短句 + 已触 x/5」；「说」不是自由输入（确认协议用独立的 `/trigger ab_word` 九词输入）；五动词不做组合、不按遗物/事件改变文案（固定 45 组 90 条）；每层首触后永远算已触（本局内不可逆，新局清零）；等按 20 tick/秒计（卡顿只会更慢，不会误触）；营地（第 0 间）没有动词层；触石/滑石/石名在 `world/setup` 时整体重放，「等」的驻留计数在离开滑石或换房时清零；`/trigger ab_verb set N` 在未开局或房间不是 1..9 时只给提示。
- **确认与翻面的边界**：词表固定九词（`灯门影火石水字风归`），房间由当前 `#run ab_room` 决定，同一套词在各房翻面文案里按该房的词渲染；说词不做任何确认/对错提示，越界只回「没听清」，局外说词只回「不是说话的时候」；只有局内（`ab_phase 2..6`）站滑石才翻面，每局最多 2 间，已翻再站不重翻；翻面只改当前局世界（收局不清方块、下一局开局重放模板复位），`/reload` 不丢词；每房 8 个保护格（4 触石 + 4 滑石）永不被翻动；翻面不改变战斗数值、不改变敌人生成，只改方块与浮字/音效；翻面浮字只在该房触发时出现（不随新局重放）；未做「说错词」惩罚与「翻面后悔」机制。
- **裂缝回廊的边界**：只在第二、三幕进入战斗房 A 时触发（第一幕没有上一幕岔路可记）；每条裂缝只复现节点类型与同幕数值，不改变岔路本身的规则；战斗/精英裂缝的敌人与正常阶段敌潮同场，需一并清空；奇遇/商店裂缝复用原有事件与商店（不新增商品/事件，离开后回战斗）；绕开清空两条裂缝记录，本幕不再弹出；下一幕的裂缝由上一幕岔路三选一记录；不做裂缝专属房间与专属美术；未做实机 E2E 验证（离线生成/文案/状态流已测）。
- **存在型精英的边界**：只在每幕第一次进入精英房（`route/arrive_elite` → `presence/spawn`）时出现，每幕一次（`ab_pres_done == ab_act` 时不再生成）；姿态固定 3 个、节律固定 80 tick，不随遗物/事件改变；安抚成功只奖励「随机遗物 / 集齐 10 金币」一种，不做专属遗物或额外剧情；摆脱无奖励，也不惩罚；清场（`route/cleared`）与新局（`run/start`、`run/cleanup`）会清掉实体与状态；存在不参与战斗、不给敌人加 buff，也不影响路线/阶段推进；套用单机/单人全局档案语义，多人并发行为未定义；实机 E2E 用 RCON 模拟 `route/arrive_elite` / `route/cleared` 入口（真实战斗全灭链路未走），真人点击 `[ 安抚 ]` / `[ 摆脱 ]` 与真人观感未验证；act3 存在的实机分支未测（离线生成/校验覆盖）。
- **投词祭坛的边界**：每种效果只长出一寸（`#raised_bridge` / `#raised_water` / `#raised_road` 幂等），重复投同类词只消耗持字并回执「已有一寸」，不做多段增长；`/trigger ab_altar set 1` 不按距离门控（任意位置可投，与 `ab_read` 抽象入口一致），物理右键由祭坛前的 `interaction` 承接；磨损目前只在读碑聊天里体现（`worn` 提示 + 不再掉字），世界内碑文 `text_display` 不会缺字；`@s ab_waltar` 按玩家分开，`#worn1..12` / `#raised_*` 是全局共享档案（与 B2 碑林、B6 翻面同构），多人未做隔离；**切片 10 已补实机 E2E（`tools/e2e_b10.py` 89 项 PASS / 0 FAIL）**：函数/进度加载（0 解析错误）、真右键祭坛 interaction 命中、`place template` 的桥栏 / 水源 / 土径放置、读碑聊天顺序（含成功投词后不再追加空手提示）、`run/start` 复原与 `/reload`/重登持久均已走通；剩余未验：真人鼠标手感、真实战斗刻碑后读碑、桥/水/路观感与水面是否流动、多人、整服重启持久。
- **九区模板（C2）的边界**：31 个模板 / 三主题只做离线生成与校验（`gen_world.py --check`、`test_gen_world.py` 及全量离线回归），`world/zones_forceload|zones_setup|zones_cleanup|zones_act/1..3|zones_sync_act` 7 个函数仅编译进包、未接入旧运行时；旧十房 `rooms/` 的运行时、坐标、`world/setup`、`run/start`、`run/next_act` 与 `load`（仍只 forceload 旧 44 区块）零改动。**九区实机未验证**：真实 `/place template` 摆放与 64 个 `ab_zone_gate` 标记、开顶房间的昼夜/天气/刷怪、6 个水模板的静水不流、31 条 forceload（200 区块）+ 旧 44 = 244/256 的实机 TPS（目标 ≥19.5）、三幕实机走通、真人试玩与观感均未验；旧 `ab_zone_gate` 清理与 forceload 移除只做了离线检查。
- **自动通关脚本（e2e_v4）**：已调稳——基线 3 轮覆盖 3/3、6/6 通关，改动后 3 轮覆盖 3/3、7/7 通关（事件识别 3/3 智能，Boss 入场 0 苹果 3 次全胜，Boss 战 11.7–18.5s，均轮 258.9s 未提速；B10 合入后复跑 2/2 通关，覆盖事件 + 商店，144.6 s / 72.9 s）；真机画面/听感仍未验证，样本量有限，不宣称任何构筑都能通关。
- **文本整肃的边界**：B7 只改文字（改名、事件文案、lint 分档），不改玩法、数值、结构、ID 与数据包命令；`textlint` 的三档规则是「碑文 / 叙事 / 界面」，界面档只查 4 条风格硬规则（比喻 / 不是X是Y / 顿悟句 / 解释词），术语与身体词放行、不套碑文句法；英文、数字、符号与命令/ID/资源名不在检查范围；旧名保留在历史版本文档（v1–v3、slice.1–2）里不改；真人观感与文案审美未验证，B1 的 18 条双读法仍待人工抽样复核；新文案为人工重写 + 机检通过，未做读者测试与语感评测。
- **资源包位置**：必须放 `<world>/resources.zip`（与 `level.dat` 同层）才会生效；放到 `resourcepacks/` 或只装数据包时，图标/BGM/音效不会出现。
- 首次放置房间约 2-3 秒；期间传送或重登可能导致房间/门标记不完整（未验证，建议重开一局）。
- 与光影、其他资源包、模组、服务端插件/核心的兼容性未验证。
- 切片版不包含 V4 后续内容：选职入口与游侠运行时（4 个主动技能、契约效果、分裂/荆棘、箭矢消耗）、C4 W1–W3（图鉴 / 解锁树与契约 / 每日深渊）、九区运行时接入与第二/三幕独立流程、C5/C6 与最终平衡、真人试玩结论。
- **B8 裂缝回廊已补做实机 E2E**：切片 7 发布时曾标注「裂缝回廊未做实机验收」，现已补跑 `e2e_b8.py` **647 项 PASS**（菜单点击、同场双波敌人清场、额外奖励、奇遇/商店返回战斗）；真人鼠标点击与遗物集齐 +10 金分支仍未验。
- **B10 投词祭坛已补做实机 E2E**：切片 9 发布时曾标注「投词祭坛未做实机验证」，切片 10 已补跑 `e2e_b10.py` **89 项 PASS / 0 FAIL**，并修掉成功投词后追加空手提示的顺序 bug（`test_word_altar_ingame.py` 453 项 PASS）；真人鼠标手感与桥 / 水 / 路观感仍未验。

## 文件与校验

- `datapack/`：数据包全部文件（原样打包）——**1,380 文件 / 3,591,894 B**（1,125 函数 / 159 谓词 / 49 进度 / 2 标签 / pack.mcmeta + 44 个结构 NBT：旧十房 10 + 九区模板 31 + 投词祭坛 3）；`resourcepack/BountyAbyssResources.zip`：资源包（原样嵌入，20 条目 / 707,984 B）。
- `slice-manifest.json`：文件计数与内容 sha256，可用于核对压缩包完整性。
- 文本 lint：`[OK] texts=1,256 (stele=87 narrative=873 ui=296) violations=0 unclassified=0 problems=0 pack_components=1,605`。
- 版本说明见仓库 `docs/versions/v4-slice.11.md`；本切片对应 git 标签 `v4.0.0-slice.11`（切片 1–10 的 zip 仍保留在 `dist/`，不再单独发 tag）。
"""


class SliceError(Exception):
    """An input/output problem that should be reported without a traceback."""


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _tree_sha256(entries: list[tuple[str, bytes]]) -> str:
    """sha256 over 'arcname\\0file_sha256\\n' lines, in the given order."""
    digest = hashlib.sha256()
    for arcname, data in entries:
        digest.update(arcname.encode("utf-8"))
        digest.update(b"\0")
        digest.update(_sha256(data).encode("ascii"))
        digest.update(b"\n")
    return digest.hexdigest()


def load_base(game_json: Path) -> dict[str, object]:
    """Read the base release metadata the slice is built on (V3 ...)."""
    if not game_json.is_file():
        raise SliceError(f"game.json not found: {game_json}")
    try:
        game = json.loads(game_json.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SliceError(f"cannot read game.json ({game_json}): {exc}") from exc
    missing = [key for key in ("release", "version", "pack_format") if key not in game]
    if missing:
        raise SliceError(f"game.json is missing required keys: {', '.join(missing)}")
    return {
        "release": game["release"],
        "version": game["version"],
        "pack_format": game["pack_format"],
    }


def collect_datapack(pack: Path) -> list[tuple[str, bytes]]:
    """Every file under the pack dir, as ('datapack/<rel>', bytes), sorted by rel path."""
    if not pack.is_dir():
        raise SliceError(f"datapack directory not found: {pack}")
    if not (pack / "pack.mcmeta").is_file():
        raise SliceError(f"pack.mcmeta not found under datapack directory: {pack}")
    files = sorted(
        (path for path in pack.rglob("*") if path.is_file()),
        key=lambda path: path.relative_to(pack).as_posix(),
    )
    if not files:
        raise SliceError(f"datapack directory is empty: {pack}")
    entries: list[tuple[str, bytes]] = []
    for path in files:
        rel = path.relative_to(pack).as_posix()
        try:
            data = path.read_bytes()
        except OSError as exc:
            raise SliceError(f"cannot read datapack file {path}: {exc}") from exc
        entries.append((f"datapack/{rel}", data))
    return entries


def read_resourcepack(resourcepack: Path) -> bytes:
    """Read the resource pack zip and verify it is a healthy, non-empty zip."""
    if resourcepack.is_dir():
        raise SliceError(f"resourcepack must be a .zip file, not a directory: {resourcepack}")
    if not resourcepack.is_file():
        raise SliceError(f"resourcepack zip not found: {resourcepack}")
    try:
        data = resourcepack.read_bytes()
    except OSError as exc:
        raise SliceError(f"cannot read resourcepack {resourcepack}: {exc}") from exc
    if not data:
        raise SliceError(f"resourcepack zip is empty: {resourcepack}")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as inner:
            if not inner.namelist():
                raise SliceError(f"resourcepack zip has no entries: {resourcepack}")
            bad = inner.testzip()
    except SliceError:
        raise
    except (zipfile.BadZipFile, zlib.error, EOFError) as exc:
        raise SliceError(f"resourcepack is not a valid zip: {resourcepack} ({exc})") from exc
    if bad is not None:
        raise SliceError(f"resourcepack zip is corrupt: {resourcepack} (first bad entry: {bad})")
    return data


def build_manifest(
    base: dict[str, object],
    content_entries: list[tuple[str, bytes]],
    datapack_entries: list[tuple[str, bytes]],
) -> dict[str, object]:
    """Build slice-manifest.json; deterministic (no timestamps or host paths)."""
    readme = content_entries[0][1]
    resourcepack = content_entries[-1][1]
    return {
        "slice": SLICE_TAG,
        "version": SLICE_VERSION,
        "name": SLICE_NAME,
        "base": base,
        "counts": {
            "datapack": len(datapack_entries),
            "resourcepack": 1,
            "readme": 1,
            "manifest": 1,
            "total": len(content_entries) + 1,
        },
        "bytes": {
            "datapack": sum(len(data) for _, data in datapack_entries),
            "resourcepack": len(resourcepack),
            "readme": len(readme),
            "total": sum(len(data) for _, data in content_entries),
        },
        "sha256": {
            "contents": _tree_sha256(content_entries),
            "datapack": _tree_sha256(datapack_entries),
            "resourcepack": _sha256(resourcepack),
            "readme": _sha256(readme),
        },
        "digest_rule": DIGEST_RULE,
    }


def _write_zip(entries: list[tuple[str, bytes]]) -> bytes:
    """Write entries into an in-memory zip with fixed metadata (deterministic)."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for arcname, data in entries:
            info = zipfile.ZipInfo(arcname, date_time=SLICE_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = EXT_ATTR
            info.create_system = CREATE_SYSTEM
            zf.writestr(info, data)
    return buf.getvalue()


def build_slice(
    pack: Path = DEFAULT_PACK,
    resourcepack: Path = DEFAULT_RESOURCEPACK,
    out: Path = DEFAULT_OUT,
    *,
    game_json: Path = GAME_JSON,
) -> dict[str, object]:
    """Build the slice zip at `out`; return a summary dict. Raises SliceError."""
    pack = Path(pack)
    resourcepack = Path(resourcepack)
    out = Path(out)

    if out.is_dir():
        raise SliceError(f"--out is a directory, expected a .zip path: {out}")
    if out.resolve() == resourcepack.resolve():
        raise SliceError(f"--out must not overwrite the resourcepack source: {resourcepack}")
    pack_resolved = pack.resolve()
    out_resolved = out.resolve()
    if out_resolved == pack_resolved or pack_resolved in out_resolved.parents:
        raise SliceError(f"--out must not be inside the datapack directory: {out}")

    base = load_base(Path(game_json))
    datapack_entries = collect_datapack(pack)
    resourcepack_bytes = read_resourcepack(resourcepack)

    readme_bytes = README.encode("utf-8")
    content_entries: list[tuple[str, bytes]] = (
        [(README_ENTRY, readme_bytes)]
        + datapack_entries
        + [(RESOURCEPACK_ENTRY, resourcepack_bytes)]
    )
    manifest = build_manifest(base, content_entries, datapack_entries)
    manifest_bytes = (
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    ).encode("utf-8")

    ordered: list[tuple[str, bytes]] = (
        [(README_ENTRY, readme_bytes), (MANIFEST_ENTRY, manifest_bytes)]
        + datapack_entries
        + [(RESOURCEPACK_ENTRY, resourcepack_bytes)]
    )
    blob = _write_zip(ordered)

    tmp = out.with_name(out.name + ".tmp")
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_bytes(blob)
        os.replace(tmp, out)
    except OSError as exc:
        raise SliceError(f"cannot write output {out}: {exc}") from exc
    finally:
        if tmp.exists():
            tmp.unlink()

    return {
        "out": out,
        "entries": len(ordered),
        "datapack": len(datapack_entries),
        "resourcepack": 1,
        "readme": 1,
        "manifest_entries": 1,
        "size": len(blob),
        "sha256": _sha256(blob),
        "manifest": manifest,
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build the deterministic Bounty Abyss V4 slice release zip "
        "(datapack + resourcepack + README + manifest). Offline only."
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUT,
        help=f"output zip path (default: {DEFAULT_OUT})",
    )
    parser.add_argument(
        "--pack",
        type=Path,
        default=DEFAULT_PACK,
        help=f"datapack directory (default: {DEFAULT_PACK})",
    )
    parser.add_argument(
        "--resourcepack",
        type=Path,
        default=DEFAULT_RESOURCEPACK,
        help=f"resourcepack zip (default: {DEFAULT_RESOURCEPACK})",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        summary = build_slice(
            pack=args.pack,
            resourcepack=args.resourcepack,
            out=args.out,
        )
    except SliceError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(
        f"packaged {summary['entries']} entries "
        f"(datapack={summary['datapack']}, resourcepack={summary['resourcepack']}, "
        f"readme={summary['readme']}, manifest={summary['manifest_entries']}), "
        f"{summary['size']} bytes"
    )
    print(f"sha256: {summary['sha256']}")
    print(f"out: {summary['out']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
