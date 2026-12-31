execute unless block ~ ~ ~ minecraft:air unless block ~ ~ ~ minecraft:water run tellraw @s {"text":"[鲸落] 请站在开阔处（脚下需是空气或水）再落潮。","color":"red"}
execute unless block ~ ~1 ~ minecraft:air unless block ~ ~1 ~ minecraft:water run tellraw @s {"text":"[鲸落] 头顶需要是空气或水（不要站在低矮的洞穴里落潮）。","color":"red"}
execute if block ~ ~ ~ minecraft:air if block ~ ~1 ~ minecraft:air run function wf:ritual/do
execute if block ~ ~ ~ minecraft:air if block ~ ~1 ~ minecraft:water run function wf:ritual/do
execute if block ~ ~ ~ minecraft:water if block ~ ~1 ~ minecraft:air run function wf:ritual/do
execute if block ~ ~ ~ minecraft:water if block ~ ~1 ~ minecraft:water run function wf:ritual/do
