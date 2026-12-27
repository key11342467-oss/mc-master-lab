scoreboard players set #alive ab_tmp 0
execute in minecraft:overworld as @e[tag=ab_enemy] run scoreboard players add #alive ab_tmp 1
scoreboard players operation #delta ab_tmp = #run ab_alive_prev
scoreboard players operation #delta ab_tmp -= #alive ab_tmp
execute if score #delta ab_tmp matches 1.. run function abyss:run/on_kills
scoreboard players operation #run ab_alive_prev = #alive ab_tmp
execute in minecraft:overworld if entity @e[tag=ab_boss] if score #run ab_bphase matches 0 run function abyss:boss/check
execute if score #run ab_lv11 matches 1.. if score #run ab_phx matches 0 run function abyss:run/phoenix_check
execute if score #alive ab_tmp matches 0 run function abyss:run/cleared
