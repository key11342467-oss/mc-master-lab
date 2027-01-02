# 鲸落 Whale Fall 数据包 v0.2.0

由 `projects/whalefall/tools/build.py` 生成，勿手改。

## 是什么
每次死亡就是一次「落潮」：旧岸留下回潮匣（木桶=快捷栏+护甲、箱子=主背包），只带左手物品，
被冲上 900 格之外的新岸，抽到新的命格（8 种，祝福与代价同在），按等级/存活天数结算鲸歌。
鲸歌累积解锁永久祝福（3 / 8 / 15 / 25）。

## 0.3 潮痕：资源包与落点
- 三件终局物品的 NBT 追加 `CustomModelData`：鲸歌残片 101、鲸歌号角 102、鲸灵之心 103；配合配套资源包（`whalefall-<版本>-tide-skins.zip`，pack_format 15）显示专属图标
- 资源包随整理包（.mrpack）的 `overrides/resourcepacks/` 分发；只装数据包时需单独安装资源包，并在「选项 → 资源包」中启用
- 落潮重生贴地后，清除落点脚部与头部的草、蕨等可替换植被，避免 `spreadplayers` 落在高草中导致下一次落潮被拒绝
- 0.3 仍以数据包规则为核心；0.2 的终局流程与数值不变

## 0.2 终局：鲸落
- 鲸歌残片：追加到 4 张原版箱子战利品表（沉船宝藏 50%、埋藏宝藏 60%、海底废墟大 50%、海底废墟小 25%）
- `/trigger wf_forge`：背包 ≥4 枚残片 → 消耗 4 枚，铸成【鲸歌号角】（山羊角，梦之歌音色）
- `/trigger wf_blow`：主世界 + 主手握着号角 + 站在 #minecraft:is_deep_ocean → 召唤【鲸灵】（远古守卫者，300 血，Boss 条）
- 击败鲸灵：获得【鲸灵之心】+3 鲸歌，出现结局二选一（每场胜利只能选一次）
  - 留下（`/trigger wf_stay`）：永久潮涌能量（跨世保留）
  - 再落潮一次（`/trigger wf_again`）：校验主世界 / 无落潮占用 / 脚下头顶开阔后，+5 鲸歌并立刻落潮；不满足时提示原因且不消耗本次选择

## 命令
- `/trigger wf_tide` — 落潮（主世界、脚下与头顶都是空气或水；同服同时只允许一场）
- `/trigger wf_help` — 重发规则提示与《潮汐手记》
- `/trigger wf_forge` — 用 4 枚鲸歌残片铸号角
- `/trigger wf_blow` — 在深海吹响号角
- `/trigger wf_stay` / `/trigger wf_again` — 鲸灵战后的结局选择（胜利时才会启用）

## 安装
把 `pack/` 整体放到存档 `datapacks/whalefall/`，`/reload` 或首次加载即可。
首次进服会收到《潮汐手记》与面包。落潮瞬间临时打开 `keepInventory`，重生后还原为 false。
使用潮痕材质包时，另装 `whalefall-<版本>-tide-skins.zip` 到 `resourcepacks/` 或直接使用 `.mrpack`（已含于 `overrides/resourcepacks/`），并在「选项 → 资源包」启用。

## 验证
- 0.1：E2E 38/38 PASS（forge 1.20.1-47.3.1），证据 `projects/whalefall/evidence/2026-12-31/`
- 0.2：E2E 67/67 PASS，证据 `projects/whalefall/evidence/2027-01-01/`
- 0.3：E2E 67/67 PASS（含 101/102/103 三件物品的 CMD 校验）；静态 14/14、资源包 10/10；证据 `projects/whalefall/evidence/2027-01-02/`
- 资源包图标在真实客户端中的显示效果尚未人工验证；E2E 只验证了物品 NBT 的 CMD 值

## 设计要点
- 新岸 = 四方向轮流偏移 900 格；出生点先设在 y=310 空气处，重生后 spreadplayers 贴地纠偏，并清掉落点脚部/头部的可替换植被（高草曾导致占位检查失败）
- 玩家原地死在旧岸：死亡地点 = 回潮匣位置，恢复罗盘指向回潮匣
- 只保留左手之物；回潮匣 = 脚下木桶（快捷栏 9 + 护甲 4）+ 头顶箱子（主背包 27）
- 鲸歌号角：1.20.1 的山羊角乐器是内置注册表（不能由数据包新增），故用原版 dream_goat_horn 音色 + `whalefall:"horn"` NBT 标记；吹响用 `/trigger wf_blow`（山羊角使用不触发 using_item 进度）
- 鲸灵 = 带 `wf_whale` 标签的远古守卫者（300 血，PersistenceRequired，Boss 条 wf:whale，战斗期间持续清除战斗者挖掘疲劳）；吹号时以 `wf_force` 标记 + `forceload` 强制加载战场 5×5 区块，走远不会因区块卸载被误判胜利，战后自动撤销
- 鲸灵战只认同时通过标签 `wf_fighter` 与战斗编号 `wf_fid == #boss wf_fid` 校验的吹号者发奖；吹号者离线或编号过期时不发奖，由 `boss/win_nobody` 播报收尾
- 潮痕外观：三件物品带 `CustomModelData`（101/102/103），资源包用原版物品模型 override 指向 `whalefall:item/{shard,horn,heart}`；模型基于项目 `vanilla/models/item/` 中的原版 JSON，不改原版贴图

## 文件
- `data/wf/` — 全部逻辑（load/tick/join、ritual、fate、unlock、forge、blow、boss、ending、ui、引导）
- `data/minecraft/loot_tables/chests/` — 4 张原版箱子表覆盖（原版原件见 `projects/whalefall/vanilla/`）
- `resourcepack/`（仓库）：潮痕资源包源文件（pack_format 15，12 个文件）
- 设计见仓库 `docs/design/2026-12-31-whale-fall.md` 与 `docs/research/整合包深度调研-2026-12.md`
