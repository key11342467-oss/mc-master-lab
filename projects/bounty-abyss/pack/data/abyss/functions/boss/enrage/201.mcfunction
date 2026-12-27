scoreboard players set #run ab_bphase 1
execute in minecraft:overworld run effect give @e[tag=ab_boss,limit=1] minecraft:speed infinite 0 true
execute in minecraft:overworld run effect give @e[tag=ab_boss,limit=1] minecraft:resistance infinite 0 true
execute in minecraft:overworld run summon minecraft:blaze 1993.5 252.0 2000.5 {Tags:["ab_enemy"],PersistenceRequired:1b,CustomName:'{"text":"余烬火灵","color":"white","italic":false}',Health:26f,Attributes:[{Name:"generic.max_health",Base:26d},{Name:"generic.attack_damage",Base:6d},{Name:"generic.movement_speed",Base:0.28d},{Name:"generic.armor",Base:0d},{Name:"generic.knockback_resistance",Base:0d},{Name:"generic.follow_range",Base:48d}],HandDropChances:[0.0f,0.0f],ArmorDropChances:[0.0f,0.0f,0.0f,0.0f],DeathLootTable:"minecraft:empty"}
execute in minecraft:overworld run summon minecraft:magma_cube 2007.5 252.0 2000.5 {Tags:["ab_enemy"],PersistenceRequired:1b,CustomName:'{"text":"余烬熔团","color":"white","italic":false}',Health:18f,Attributes:[{Name:"generic.max_health",Base:18d},{Name:"generic.attack_damage",Base:4d},{Name:"generic.movement_speed",Base:0.22d},{Name:"generic.armor",Base:2d},{Name:"generic.knockback_resistance",Base:0d},{Name:"generic.follow_range",Base:48d}],HandDropChances:[0.0f,0.0f],ArmorDropChances:[0.0f,0.0f,0.0f,0.0f],DeathLootTable:"minecraft:empty",Size:2}
title @s times 5 40 10
title @s title [{"text":"首领狂暴","color":"red","bold":true}]
title @s subtitle [{"text":"烈焰君王引爆了余烬，王座开始燃烧！","color":"gold"}]
tellraw @s [{"text":"[首领狂暴] ","color":"red","bold":true},{"text":"烈焰君王引爆了余烬，王座开始燃烧！","color":"gold"}]
playsound minecraft:entity.wither.spawn master @s ~ ~ ~ 0.8 1.0
