scoreboard players set #run ab_bphase 1
execute in minecraft:overworld run effect give @e[tag=ab_boss,limit=1] minecraft:speed infinite 1 true
execute in minecraft:overworld run effect give @e[tag=ab_boss,limit=1] minecraft:strength infinite 2 true
execute in minecraft:overworld run summon minecraft:piglin_brute 2106.0 252.0 1898.0 {Tags:["ab_enemy"],PersistenceRequired:1b,CustomName:'{"text":"深渊蛮兵","color":"white","italic":false}',Health:36f,Attributes:[{Name:"generic.max_health",Base:36d},{Name:"generic.attack_damage",Base:8d},{Name:"generic.movement_speed",Base:0.27d},{Name:"generic.armor",Base:8d},{Name:"generic.knockback_resistance",Base:0.4d},{Name:"generic.follow_range",Base:48d}],HandDropChances:[0.0f,0.0f],ArmorDropChances:[0.0f,0.0f,0.0f,0.0f],DeathLootTable:"minecraft:empty",HandItems:[{id:"minecraft:golden_axe",Count:1b},{}]}
execute in minecraft:overworld run summon minecraft:piglin_brute 2112.0 252.0 1898.0 {Tags:["ab_enemy"],PersistenceRequired:1b,CustomName:'{"text":"深渊蛮兵","color":"white","italic":false}',Health:36f,Attributes:[{Name:"generic.max_health",Base:36d},{Name:"generic.attack_damage",Base:8d},{Name:"generic.movement_speed",Base:0.27d},{Name:"generic.armor",Base:8d},{Name:"generic.knockback_resistance",Base:0.4d},{Name:"generic.follow_range",Base:48d}],HandDropChances:[0.0f,0.0f],ArmorDropChances:[0.0f,0.0f,0.0f,0.0f],DeathLootTable:"minecraft:empty",HandItems:[{id:"minecraft:golden_axe",Count:1b},{}]}
title @s times 5 40 10
title @s title [{"text":"首领狂暴","color":"red","bold":true}]
title @s subtitle [{"text":"深渊领主撕开了王座！永夜骑士团听令！","color":"gold"}]
tellraw @s [{"text":"[首领狂暴] ","color":"red","bold":true},{"text":"深渊领主撕开了王座！永夜骑士团听令！","color":"gold"}]
playsound minecraft:entity.wither.spawn master @s ~ ~ ~ 0.8 1.0
