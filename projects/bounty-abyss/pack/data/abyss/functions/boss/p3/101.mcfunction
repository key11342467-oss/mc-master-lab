scoreboard players set #run ab_bphase 2
title @s times 5 40 10
title @s subtitle [{"text":"第三阶段 · 塌墙","color":"gold"}]
tellraw @s [{"text":"[首领三阶段] ","color":"red","bold":true},{"text":"墙根裂了，井口开始落土。","color":"gold"}]
playsound minecraft:entity.ravager.roar master @s ~ ~ ~ 0.8 0.9
execute in minecraft:overworld run summon minecraft:husk 2106.0 252.0 1898.0 {Tags:["ab_enemy"],PersistenceRequired:1b,CustomName:'{"text":"锈铁干尸","color":"white","italic":false}',Health:24f,Attributes:[{Name:"generic.max_health",Base:24d},{Name:"generic.attack_damage",Base:5d},{Name:"generic.movement_speed",Base:0.24d},{Name:"generic.armor",Base:2d},{Name:"generic.knockback_resistance",Base:0d},{Name:"generic.follow_range",Base:48d}],HandDropChances:[0.0f,0.0f],ArmorDropChances:[0.0f,0.0f,0.0f,0.0f],DeathLootTable:"minecraft:empty"}
execute in minecraft:overworld run summon minecraft:husk 2112.0 252.0 1898.0 {Tags:["ab_enemy"],PersistenceRequired:1b,CustomName:'{"text":"锈铁干尸","color":"white","italic":false}',Health:24f,Attributes:[{Name:"generic.max_health",Base:24d},{Name:"generic.attack_damage",Base:5d},{Name:"generic.movement_speed",Base:0.24d},{Name:"generic.armor",Base:2d},{Name:"generic.knockback_resistance",Base:0d},{Name:"generic.follow_range",Base:48d}],HandDropChances:[0.0f,0.0f],ArmorDropChances:[0.0f,0.0f,0.0f,0.0f],DeathLootTable:"minecraft:empty"}
scoreboard players add #run ab_p3add 2
execute if score #run ab_relic18 matches 1 run effect give @s minecraft:speed 8 0 true
execute if score #run ab_relic18 matches 1 run effect give @s minecraft:absorption 8 0 true
