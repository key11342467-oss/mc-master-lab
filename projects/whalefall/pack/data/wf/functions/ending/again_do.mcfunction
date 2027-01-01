execute unless dimension minecraft:overworld run tellraw @s {"text":"[鲸落] 再落潮只能在主世界的岸上开始。","color":"red"}
execute if dimension minecraft:overworld if score #lock wf_state matches 1 run tellraw @s {"text":"[鲸落] 潮水还在送你去新岸，稍等片刻。","color":"red"}
execute if dimension minecraft:overworld if score #lock wf_state matches 0 unless block ~ ~ ~ minecraft:air unless block ~ ~ ~ minecraft:water run tellraw @s {"text":"[鲸落] 请站在开阔处（脚下需是空气或水）再落潮。","color":"red"}
execute if dimension minecraft:overworld if score #lock wf_state matches 0 unless block ~ ~1 ~ minecraft:air unless block ~ ~1 ~ minecraft:water run tellraw @s {"text":"[鲸落] 头顶需要是空气或水（不要站在低矮的洞穴里落潮）。","color":"red"}
execute if dimension minecraft:overworld if score #lock wf_state matches 0 if block ~ ~ ~ minecraft:air if block ~ ~1 ~ minecraft:air run function wf:ending/again_start
execute if dimension minecraft:overworld if score #lock wf_state matches 0 if block ~ ~ ~ minecraft:air if block ~ ~1 ~ minecraft:water run function wf:ending/again_start
execute if dimension minecraft:overworld if score #lock wf_state matches 0 if block ~ ~ ~ minecraft:water if block ~ ~1 ~ minecraft:air run function wf:ending/again_start
execute if dimension minecraft:overworld if score #lock wf_state matches 0 if block ~ ~ ~ minecraft:water if block ~ ~1 ~ minecraft:water run function wf:ending/again_start
