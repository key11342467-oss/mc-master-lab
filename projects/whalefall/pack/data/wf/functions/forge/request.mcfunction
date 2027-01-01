scoreboard players set @s wf_forge 0
scoreboard players enable @s wf_forge
scoreboard players set @s wf_tmp 0
execute store result score @s wf_tmp run clear @s minecraft:prismarine_crystals{whalefall:"shard"} 0
execute if score @s wf_tmp matches 4.. run function wf:forge/do
execute if score @s wf_tmp matches ..3 run function wf:forge/lack
