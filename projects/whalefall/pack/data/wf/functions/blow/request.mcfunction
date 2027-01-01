scoreboard players set @s wf_blow 0
scoreboard players enable @s wf_blow
execute unless dimension minecraft:overworld run tellraw @s {"text":"[鲸歌号角] 只能在主世界的深海里吹响。","color":"red"}
execute if dimension minecraft:overworld unless predicate wf:holding_horn run tellraw @s {"text":"[鲸歌号角] 你需要把鲸歌号角握在主手里再吹响。","color":"red"}
execute if dimension minecraft:overworld if predicate wf:holding_horn unless biome ~ ~ ~ #minecraft:is_deep_ocean run tellraw @s {"text":"[鲸歌号角] 这里的水太浅。去找深海（深海 / 冷水深海 / 冻洋深海 / 暖水深海）。","color":"red"}
execute if dimension minecraft:overworld if predicate wf:holding_horn if biome ~ ~ ~ #minecraft:is_deep_ocean if score #boss wf_state matches 1 run tellraw @s {"text":"[鲸落] 鲸灵已经在现世了。","color":"red"}
execute if dimension minecraft:overworld if predicate wf:holding_horn if biome ~ ~ ~ #minecraft:is_deep_ocean if score #boss wf_state matches 0 run function wf:boss/spawn
