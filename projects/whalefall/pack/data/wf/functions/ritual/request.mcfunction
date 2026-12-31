scoreboard players set @s wf_tide 0
scoreboard players enable @s wf_tide
execute unless dimension minecraft:overworld run tellraw @s {"text":"[鲸落] 只能在主世界的岸上落潮。","color":"red"}
execute if dimension minecraft:overworld if score #lock wf_state matches 1 run tellraw @s {"text":"[鲸落] 潮水还在送你去新岸，稍等片刻。","color":"red"}
execute if dimension minecraft:overworld if score #lock wf_state matches 0 at @s run function wf:ritual/begin
