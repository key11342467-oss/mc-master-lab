# boss 201: 烈焰君王
scoreboard players set #run ab_bmax 0
execute unless score #run ab_contract matches 1 unless score #run ab_contract matches 2 unless score #run ab_contract matches 5 run scoreboard players set #run ab_bmax 120
execute if score #run ab_contract matches 1 run scoreboard players set #run ab_bmax 120
execute if score #run ab_contract matches 2 run scoreboard players set #run ab_bmax 150
execute if score #run ab_contract matches 5 run scoreboard players set #run ab_bmax 156
scoreboard players set #run ab_bphase 0
scoreboard players set #run ab_beat 0
scoreboard players set #run ab_p3add 0
execute in minecraft:overworld run kill @e[type=minecraft:marker,tag=ab_p3warn]
scoreboard players set #run ab_bossid 201
execute in minecraft:overworld if score #run ab_contract matches 1 run summon minecraft:blaze 2109.0 252.0 1908.0 {Tags:["ab_enemy","ab_boss","ab_kind_boss_201"],PersistenceRequired:1b,CustomName:'{"text":"烈焰君王","color":"red","italic":false}',Health:120.0f,Attributes:[{Name:"generic.max_health",Base:120.0d},{Name:"generic.attack_damage",Base:7d},{Name:"generic.movement_speed",Base:0.39d},{Name:"generic.armor",Base:4d},{Name:"generic.knockback_resistance",Base:0.4d},{Name:"generic.follow_range",Base:48d}],HandDropChances:[0.0f,0.0f],ArmorDropChances:[0.0f,0.0f,0.0f,0.0f],DeathLootTable:"minecraft:empty",ActiveEffects:[{Id:5b,Amplifier:0b,Duration:999999,ShowParticles:0b,ShowIcon:1b}]}
execute in minecraft:overworld if score #run ab_contract matches 2 run summon minecraft:blaze 2109.0 252.0 1908.0 {Tags:["ab_enemy","ab_boss","ab_kind_boss_201"],PersistenceRequired:1b,CustomName:'{"text":"烈焰君王","color":"red","italic":false}',Health:150.0f,Attributes:[{Name:"generic.max_health",Base:150.0d},{Name:"generic.attack_damage",Base:7d},{Name:"generic.movement_speed",Base:0.3d},{Name:"generic.armor",Base:4d},{Name:"generic.knockback_resistance",Base:0.4d},{Name:"generic.follow_range",Base:48d}],HandDropChances:[0.0f,0.0f],ArmorDropChances:[0.0f,0.0f,0.0f,0.0f],DeathLootTable:"minecraft:empty",ActiveEffects:[{Id:5b,Amplifier:0b,Duration:999999,ShowParticles:0b,ShowIcon:1b}]}
execute in minecraft:overworld if score #run ab_contract matches 5 run summon minecraft:blaze 2109.0 252.0 1908.0 {Tags:["ab_enemy","ab_boss","ab_kind_boss_201"],PersistenceRequired:1b,CustomName:'{"text":"烈焰君王","color":"red","italic":false}',Health:156.0f,Attributes:[{Name:"generic.max_health",Base:156.0d},{Name:"generic.attack_damage",Base:7d},{Name:"generic.movement_speed",Base:0.3d},{Name:"generic.armor",Base:4d},{Name:"generic.knockback_resistance",Base:0.4d},{Name:"generic.follow_range",Base:48d}],HandDropChances:[0.0f,0.0f],ArmorDropChances:[0.0f,0.0f,0.0f,0.0f],DeathLootTable:"minecraft:empty",ActiveEffects:[{Id:5b,Amplifier:0b,Duration:999999,ShowParticles:0b,ShowIcon:1b}]}
execute in minecraft:overworld unless score #run ab_contract matches 1 unless score #run ab_contract matches 2 unless score #run ab_contract matches 5 run summon minecraft:blaze 2109.0 252.0 1908.0 {Tags:["ab_enemy","ab_boss","ab_kind_boss_201"],PersistenceRequired:1b,CustomName:'{"text":"烈焰君王","color":"red","italic":false}',Health:120f,Attributes:[{Name:"generic.max_health",Base:120d},{Name:"generic.attack_damage",Base:7d},{Name:"generic.movement_speed",Base:0.3d},{Name:"generic.armor",Base:4d},{Name:"generic.knockback_resistance",Base:0.4d},{Name:"generic.follow_range",Base:48d}],HandDropChances:[0.0f,0.0f],ArmorDropChances:[0.0f,0.0f,0.0f,0.0f],DeathLootTable:"minecraft:empty",ActiveEffects:[{Id:5b,Amplifier:0b,Duration:999999,ShowParticles:0b,ShowIcon:1b}]}
execute if score #run ab_relic18 matches 1 run effect give @s minecraft:absorption 300 1 true
execute if score #run ab_relic19 matches 1 run effect give @s minecraft:instant_health 1 0 true
function abyss:boss/bar/201
title @s times 5 40 10
title @s title [{"text":"首领战 · 烈焰君王","color":"red","bold":true}]
title @s subtitle [{"text":"余烬回廊之主","color":"gold"}]
tellraw @s [{"text":"☠ 首领现身：","color":"red","bold":true},{"text":"烈焰君王","color":"light_red","bold":true},{"text":"  余烬回廊之主","color":"gray"}]
playsound minecraft:entity.ender_dragon.growl master @s ~ ~ ~ 0.8 0.8
