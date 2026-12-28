scoreboard players set #run ab_bphase 1
execute in minecraft:overworld run effect give @e[tag=ab_boss,limit=1] minecraft:speed infinite 0 true
execute in minecraft:overworld run effect give @e[tag=ab_boss,limit=1] minecraft:glowing infinite 0 true
execute in minecraft:overworld run summon minecraft:husk 2106.0 252.0 1898.0 {Tags:["ab_enemy"],PersistenceRequired:1b,CustomName:'{"text":"锈铁干尸","color":"white","italic":false}',Health:24f,Attributes:[{Name:"generic.max_health",Base:24d},{Name:"generic.attack_damage",Base:5d},{Name:"generic.movement_speed",Base:0.24d},{Name:"generic.armor",Base:2d},{Name:"generic.knockback_resistance",Base:0d},{Name:"generic.follow_range",Base:48d}],HandDropChances:[0.0f,0.0f],ArmorDropChances:[0.0f,0.0f,0.0f,0.0f],DeathLootTable:"minecraft:empty"}
execute in minecraft:overworld run summon minecraft:husk 2112.0 252.0 1898.0 {Tags:["ab_enemy"],PersistenceRequired:1b,CustomName:'{"text":"锈铁干尸","color":"white","italic":false}',Health:24f,Attributes:[{Name:"generic.max_health",Base:24d},{Name:"generic.attack_damage",Base:5d},{Name:"generic.movement_speed",Base:0.24d},{Name:"generic.armor",Base:2d},{Name:"generic.knockback_resistance",Base:0d},{Name:"generic.follow_range",Base:48d}],HandDropChances:[0.0f,0.0f],ArmorDropChances:[0.0f,0.0f,0.0f,0.0f],DeathLootTable:"minecraft:empty"}
title @s times 5 40 10
title @s title [{"text":"首领狂暴","color":"red","bold":true}]
title @s subtitle [{"text":"劫掠督军被激怒了！它召来了行刑队！","color":"gold"}]
tellraw @s [{"text":"[首领狂暴] ","color":"red","bold":true},{"text":"劫掠督军被激怒了！它召来了行刑队！","color":"gold"}]
playsound minecraft:entity.wither.spawn master @s ~ ~ ~ 0.8 1.0
