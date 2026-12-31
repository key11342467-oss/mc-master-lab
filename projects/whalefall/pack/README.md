# 鲸落 Whale Fall 数据包 v0.1.0

由 `projects/whalefall/tools/build.py` 生成，勿手改。

## 是什么
在末日海洋中，每次死亡就是一次「落潮」：你会从旧岸死去、在新岸（水平偏移 900 格）醒来，
旧岸立下 **回潮匣**（木桶=快捷栏+护甲、箱子=主背包）， **鲸歌** 按 等级/坚持天数 结算并永久累积，
新命格每次随机（8 种，各有祝福与代价），左手之物随轮回保留。鲸歌 ≥3 解锁永久生命提升 I。

## 命令
- `/trigger wf_tide` — 主动落潮（须在主世界、脚下与头顶都是空气或水；同服 1 人进行中时锁定）
- `/trigger wf_help` — 重发规则提示与《潮汐手记》

## 安装
把 `pack/`（即本目录内容）整体放到存档的 `datapacks/whalefall/`，`/reload`（或首次加载）即可；
首次进服会收到《潮汐手记》与面包。注意：落潮瞬间会临时打开 `keepInventory`，重生后还原为 false。

## 验证
- 自动化 E2E（mineflayer + RCON，Forge 1.20.1-47.2.0 服务端）：**38/38 PASS**（2026-12-31），
  证据见 `projects/whalefall/evidence/2026-12-31/e2e-whalefall-38of38.txt`

## 设计要点（v0.1）
- 新岸 = 从旧岸按四方向轮流偏移 900 格（+x / +z / -x / -z）；出生点先设在 y=310 的空气处（直接设在实心方块里会失效回退到世界出生点），重生后 `after_respawn` 用 `spreadplayers ~ ~ 0 16 false @s` 贴地纠偏并重设出生点
- 玩家原地死在旧岸：死亡地点 = 回潮匣位置，所以新发的**恢复罗盘**指向回潮匣
- 只保留左手之物（通过 `keepInventory` 窗口），其余清空；回潮匣 = 脚下木桶（快捷栏 9 + 护甲 4）+ 头顶箱子（主背包 27）
- 临时盔甲架标记 `wf_anchor`/`wf_dest` 在落潮与 `after_respawn` 两处清理（`wf_anchor` 在落潮时用掉即清）

## 文件
- `data/wf/` — 全部逻辑（load/tick/join、ritual、fate、unlock、ui、引导）
- 设计与调研见仓库 `docs/design/2026-12-31-whale-fall.md` 与 `research/整合包深度调研-2026-12.md`
