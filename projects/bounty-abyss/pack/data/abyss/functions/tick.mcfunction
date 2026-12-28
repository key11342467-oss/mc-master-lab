execute as @a at @s run function abyss:player/tick
execute as @a[tag=ab_owner] at @s run function abyss:run/tick
function abyss:stele/quiet_tick
execute in minecraft:overworld if score #run ab_paint_wait matches 1 if entity @e[type=minecraft:interaction,tag=ab_stele_int_1] if entity @e[type=minecraft:interaction,tag=ab_stele_int_4] if entity @e[type=minecraft:interaction,tag=ab_stele_int_8] if entity @e[type=minecraft:interaction,tag=ab_stele_int_12] run function abyss:stele/paint_ready
function abyss:echo/tick
function abyss:verb/tick
