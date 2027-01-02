# 《鲸落 Whale Fall》0.3「潮痕」客户端资源包

为《鲸落 Whale Fall》0.3「潮痕」提供三件关键物品的自定义图标与物品模型，由数据包通过
`CustomModelData` 101 / 102 / 103 触发。

- 适用版本：Minecraft Java Edition 1.20.1（`pack_format: 15`）
- 资源包标识：`whalefall`（自定义模型与纹理命名空间）

## 包内容

| 路径 | 说明 |
| --- | --- |
| `pack.mcmeta` | 资源包元数据，`pack_format: 15`，中文描述 |
| `pack.png` | 128×128 资源包图标（深海、月、鲸与潮汐） |
| `assets/whalefall/textures/item/shard.png` | 鲸歌残片（16×16，透明底） |
| `assets/whalefall/textures/item/horn.png` | 鲸歌号角（16×16，透明底） |
| `assets/whalefall/textures/item/heart.png` | 鲸灵之心（16×16，透明底） |
| `assets/whalefall/models/item/{shard,horn,heart}.json` | 自研物品模型（`minecraft:item/generated`） |
| `assets/minecraft/models/item/prismarine_crystals.json` | 原版海晶砂粒模型覆盖（CMD 101） |
| `assets/minecraft/models/item/goat_horn.json` | 原版山羊角模型覆盖（CMD 102） |
| `assets/minecraft/models/item/heart_of_the_sea.json` | 原版海洋之心模型覆盖（CMD 103） |

## CustomModelData 对应表

| 数据包展示物品 | 原版物品 ID | CustomModelData | 目标模型 | 纹理 |
| --- | --- | --- | --- | --- |
| 鲸歌残片 | `minecraft:prismarine_crystals` | 101 | `whalefall:item/shard` | `whalefall:item/shard` |
| 鲸歌号角 | `minecraft:goat_horn` | 102 | `whalefall:item/horn` | `whalefall:item/horn` |
| 鲸灵之心 | `minecraft:heart_of_the_sea` | 103 | `whalefall:item/heart` | `whalefall:item/heart` |

覆盖文件把 `custom_model_data` 的 override 放在 `overrides` 数组最前面，其余原版
override（如 `goat_horn` 的 `tooting` 分支）与顺序原样保留，因此普通物品外观不受影响。

## 如何启用

1. 客户端：把整个 `resourcepack/` 文件夹（或把其中 `pack.mcmeta`、`pack.png`、`assets/`
   置于 zip 根目录后打包成 `.zip`）放入 `.minecraft/resourcepacks/`。
2. 在游戏「选项 → 资源包」中启用「鲸落 Whale Fall 0.3 潮痕」，并建议置于列表顶部。
3. 安装主数据包（0.3「潮痕」）后，物品会自动带上对应 CustomModelData。
   手动测试可用 1.20.1 命令：
   `/give @s minecraft:prismarine_crystals{CustomModelData:101} 1`
   `/give @s minecraft:goat_horn{CustomModelData:102} 1`
   `/give @s minecraft:heart_of_the_sea{CustomModelData:103} 1`

## 来源声明

- `shard.png`、`horn.png`、`heart.png` 与 `pack.png`：原创像素画，使用 Pillow 逐像素
  按设计稿绘制，未使用网络素材或其它受版权保护的图片。
- 三个原版物品模型覆盖以 Mojang 官方 1.20.1 客户端 jar 内
  `assets/minecraft/models/item/{prismarine_crystals,goat_horn,heart_of_the_sea}.json`
  为底。jar 由官方 version manifest 下载，SHA-1 为
  `0c3ec587af28e5a785c0b4a7b8a30f9a8f78f838`。原版 JSON 原件另存于
  `projects/whalefall/vanilla/models/item/` 作为对照。覆盖文件只在 `overrides`
  最前追加一条 `custom_model_data` 分支，原 `parent`、`textures`、`display` 与
  其余 `overrides` 均保持不变。
- 自研理由：项目内及常见资源包中没有授权清晰且符合 0.3「潮痕」视觉的三件物品素材，
  因此用 Pillow 自绘图标；原版模型结构直接取自官方客户端 jar，不自行臆造。

## 已知限制

- 必须启用本资源包，才能看到三件物品的新图标；未启用时数据包仍可正常运行，只是显示
  原版外观。
- 本包覆盖了 `prismarine_crystals`、`goat_horn`、`heart_of_the_sea` 三个原版物品
  模型文件；不含对应 CustomModelData 的物品仍使用原版模型。
- 图标与预览图仅经过图像层面的尺寸、透明度与放大目视检查；**游戏内实际观感尚未在
  实机客户端验证**，如主代理未跑实机，请勿视为已在游戏内生效。
- 生成脚本位于本地 `.tools/whalefall-rp/`（不纳入仓库），图标设计稿与构建过程可
  由脚本复现。
