# boss 301: 深渊领主
scoreboard players set #run ab_bmax 0
execute unless score #run ab_contract matches 1 unless score #run ab_contract matches 2 unless score #run ab_contract matches 5 run scoreboard players set #run ab_bmax 180
execute if score #run ab_contract matches 1 run scoreboard players set #run ab_bmax 180
execute if score #run ab_contract matches 2 run scoreboard players set #run ab_bmax 225
execute if score #run ab_contract matches 5 run scoreboard players set #run ab_bmax 234
scoreboard players set #run ab_bphase 0
scoreboard players set #run ab_beat 0
scoreboard players set #run ab_p3add 0
execute in minecraft:overworld run kill @e[type=minecraft:marker,tag=ab_p3warn]
scoreboard players set #run ab_bossid 301
execute in minecraft:overworld if score #run ab_contract matches 1 run summon minecraft:wither_skeleton 2109.0 252.0 1908.0 {Tags:["ab_enemy","ab_boss","ab_kind_boss_301"],PersistenceRequired:1b,CustomName:'{"text":"深渊领主","color":"red","italic":false}',Health:180.0f,Attributes:[{Name:"generic.max_health",Base:180.0d},{Name:"generic.attack_damage",Base:9d},{Name:"generic.movement_speed",Base:0.39d},{Name:"generic.armor",Base:10d},{Name:"generic.knockback_resistance",Base:0.7d},{Name:"generic.follow_range",Base:48d}],HandDropChances:[0.0f,0.0f],ArmorDropChances:[0.0f,0.0f,0.0f,0.0f],DeathLootTable:"minecraft:empty",HandItems:[{id:"minecraft:iron_sword",Count:1b},{}],ActiveEffects:[{Id:5b,Amplifier:1b,Duration:999999,ShowParticles:0b,ShowIcon:1b}]}
execute in minecraft:overworld if score #run ab_contract matches 2 run summon minecraft:wither_skeleton 2109.0 252.0 1908.0 {Tags:["ab_enemy","ab_boss","ab_kind_boss_301"],PersistenceRequired:1b,CustomName:'{"text":"深渊领主","color":"red","italic":false}',Health:225.0f,Attributes:[{Name:"generic.max_health",Base:225.0d},{Name:"generic.attack_damage",Base:9d},{Name:"generic.movement_speed",Base:0.3d},{Name:"generic.armor",Base:10d},{Name:"generic.knockback_resistance",Base:0.7d},{Name:"generic.follow_range",Base:48d}],HandDropChances:[0.0f,0.0f],ArmorDropChances:[0.0f,0.0f,0.0f,0.0f],DeathLootTable:"minecraft:empty",HandItems:[{id:"minecraft:iron_sword",Count:1b},{}],ActiveEffects:[{Id:5b,Amplifier:1b,Duration:999999,ShowParticles:0b,ShowIcon:1b}]}
execute in minecraft:overworld if score #run ab_contract matches 5 run summon minecraft:wither_skeleton 2109.0 252.0 1908.0 {Tags:["ab_enemy","ab_boss","ab_kind_boss_301"],PersistenceRequired:1b,CustomName:'{"text":"深渊领主","color":"red","italic":false}',Health:234.0f,Attributes:[{Name:"generic.max_health",Base:234.0d},{Name:"generic.attack_damage",Base:9d},{Name:"generic.movement_speed",Base:0.3d},{Name:"generic.armor",Base:10d},{Name:"generic.knockback_resistance",Base:0.7d},{Name:"generic.follow_range",Base:48d}],HandDropChances:[0.0f,0.0f],ArmorDropChances:[0.0f,0.0f,0.0f,0.0f],DeathLootTable:"minecraft:empty",HandItems:[{id:"minecraft:iron_sword",Count:1b},{}],ActiveEffects:[{Id:5b,Amplifier:1b,Duration:999999,ShowParticles:0b,ShowIcon:1b}]}
execute in minecraft:overworld unless score #run ab_contract matches 1 unless score #run ab_contract matches 2 unless score #run ab_contract matches 5 run summon minecraft:wither_skeleton 2109.0 252.0 1908.0 {Tags:["ab_enemy","ab_boss","ab_kind_boss_301"],PersistenceRequired:1b,CustomName:'{"text":"深渊领主","color":"red","italic":false}',Health:180f,Attributes:[{Name:"generic.max_health",Base:180d},{Name:"generic.attack_damage",Base:9d},{Name:"generic.movement_speed",Base:0.3d},{Name:"generic.armor",Base:10d},{Name:"generic.knockback_resistance",Base:0.7d},{Name:"generic.follow_range",Base:48d}],HandDropChances:[0.0f,0.0f],ArmorDropChances:[0.0f,0.0f,0.0f,0.0f],DeathLootTable:"minecraft:empty",HandItems:[{id:"minecraft:iron_sword",Count:1b},{}],ActiveEffects:[{Id:5b,Amplifier:1b,Duration:999999,ShowParticles:0b,ShowIcon:1b}]}
execute if score #run ab_relic18 matches 1 run effect give @s minecraft:absorption 300 1 true
execute if score #run ab_relic19 matches 1 run effect give @s minecraft:instant_health 1 0 true
function abyss:boss/bar/301
title @s times 5 40 10
title @s title [{"text":"首领战 · 深渊领主","color":"red","bold":true}]
title @s subtitle [{"text":"永夜王座之主","color":"gold"}]
tellraw @s [{"text":"☠ 首领现身：","color":"red","bold":true},{"text":"深渊领主","color":"light_red","bold":true},{"text":"  永夜王座之主","color":"gray"}]
playsound minecraft:entity.ender_dragon.growl master @s ~ ~ ~ 0.8 0.8
