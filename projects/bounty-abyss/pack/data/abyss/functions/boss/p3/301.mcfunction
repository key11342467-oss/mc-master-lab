scoreboard players set #run ab_bphase 2
title @s times 5 40 10
title @s subtitle [{"text":"第三阶段 · 碑影","color":"gold"}]
tellraw @s [{"text":"[首领三阶段] ","color":"red","bold":true},{"text":"四池静水同时起纹，碑面转向了你。","color":"gold"}]
playsound minecraft:entity.wither.spawn master @s ~ ~ ~ 0.8 0.9
execute in minecraft:overworld run summon minecraft:wither_skeleton 2106.0 252.0 1898.0 {Tags:["ab_enemy"],PersistenceRequired:1b,CustomName:'{"text":"永夜骑士","color":"white","italic":false}',Health:34f,Attributes:[{Name:"generic.max_health",Base:34d},{Name:"generic.attack_damage",Base:8d},{Name:"generic.movement_speed",Base:0.29d},{Name:"generic.armor",Base:6d},{Name:"generic.knockback_resistance",Base:0d},{Name:"generic.follow_range",Base:48d}],HandDropChances:[0.0f,0.0f],ArmorDropChances:[0.0f,0.0f,0.0f,0.0f],DeathLootTable:"minecraft:empty",HandItems:[{id:"minecraft:stone_sword",Count:1b},{}]}
scoreboard players add #run ab_p3add 1
execute if score #run ab_relic18 matches 1 run effect give @s minecraft:speed 8 0 true
execute if score #run ab_relic18 matches 1 run effect give @s minecraft:absorption 8 0 true
