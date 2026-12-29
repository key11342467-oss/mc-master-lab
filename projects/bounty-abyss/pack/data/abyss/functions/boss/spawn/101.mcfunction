# boss 101: 劫掠督军
scoreboard players set #run ab_bmax 0
execute unless score #run ab_contract matches 1 unless score #run ab_contract matches 2 unless score #run ab_contract matches 5 run scoreboard players set #run ab_bmax 80
execute if score #run ab_contract matches 1 run scoreboard players set #run ab_bmax 80
execute if score #run ab_contract matches 2 run scoreboard players set #run ab_bmax 100
execute if score #run ab_contract matches 5 run scoreboard players set #run ab_bmax 104
scoreboard players set #run ab_bphase 0
scoreboard players set #run ab_beat 0
scoreboard players set #run ab_p3add 0
execute in minecraft:overworld run kill @e[type=minecraft:marker,tag=ab_p3warn]
scoreboard players set #run ab_bossid 101
execute in minecraft:overworld if score #run ab_contract matches 1 run summon minecraft:ravager 2109.0 252.0 1908.0 {Tags:["ab_enemy","ab_boss","ab_kind_boss_101"],PersistenceRequired:1b,CustomName:'{"text":"劫掠督军","color":"red","italic":false}',Health:80.0f,Attributes:[{Name:"generic.max_health",Base:80.0d},{Name:"generic.attack_damage",Base:7d},{Name:"generic.movement_speed",Base:0.312d},{Name:"generic.armor",Base:6d},{Name:"generic.knockback_resistance",Base:0.6d},{Name:"generic.follow_range",Base:48d}],HandDropChances:[0.0f,0.0f],ArmorDropChances:[0.0f,0.0f,0.0f,0.0f],DeathLootTable:"minecraft:empty"}
execute in minecraft:overworld if score #run ab_contract matches 2 run summon minecraft:ravager 2109.0 252.0 1908.0 {Tags:["ab_enemy","ab_boss","ab_kind_boss_101"],PersistenceRequired:1b,CustomName:'{"text":"劫掠督军","color":"red","italic":false}',Health:100.0f,Attributes:[{Name:"generic.max_health",Base:100.0d},{Name:"generic.attack_damage",Base:7d},{Name:"generic.movement_speed",Base:0.24d},{Name:"generic.armor",Base:6d},{Name:"generic.knockback_resistance",Base:0.6d},{Name:"generic.follow_range",Base:48d}],HandDropChances:[0.0f,0.0f],ArmorDropChances:[0.0f,0.0f,0.0f,0.0f],DeathLootTable:"minecraft:empty"}
execute in minecraft:overworld if score #run ab_contract matches 5 run summon minecraft:ravager 2109.0 252.0 1908.0 {Tags:["ab_enemy","ab_boss","ab_kind_boss_101"],PersistenceRequired:1b,CustomName:'{"text":"劫掠督军","color":"red","italic":false}',Health:104.0f,Attributes:[{Name:"generic.max_health",Base:104.0d},{Name:"generic.attack_damage",Base:7d},{Name:"generic.movement_speed",Base:0.24d},{Name:"generic.armor",Base:6d},{Name:"generic.knockback_resistance",Base:0.6d},{Name:"generic.follow_range",Base:48d}],HandDropChances:[0.0f,0.0f],ArmorDropChances:[0.0f,0.0f,0.0f,0.0f],DeathLootTable:"minecraft:empty"}
execute in minecraft:overworld unless score #run ab_contract matches 1 unless score #run ab_contract matches 2 unless score #run ab_contract matches 5 run summon minecraft:ravager 2109.0 252.0 1908.0 {Tags:["ab_enemy","ab_boss","ab_kind_boss_101"],PersistenceRequired:1b,CustomName:'{"text":"劫掠督军","color":"red","italic":false}',Health:80f,Attributes:[{Name:"generic.max_health",Base:80d},{Name:"generic.attack_damage",Base:7d},{Name:"generic.movement_speed",Base:0.24d},{Name:"generic.armor",Base:6d},{Name:"generic.knockback_resistance",Base:0.6d},{Name:"generic.follow_range",Base:48d}],HandDropChances:[0.0f,0.0f],ArmorDropChances:[0.0f,0.0f,0.0f,0.0f],DeathLootTable:"minecraft:empty"}
execute if score #run ab_relic18 matches 1 run effect give @s minecraft:absorption 300 1 true
execute if score #run ab_relic19 matches 1 run effect give @s minecraft:instant_health 1 0 true
function abyss:boss/bar/101
title @s times 5 40 10
title @s title [{"text":"首领战 · 劫掠督军","color":"red","bold":true}]
title @s subtitle [{"text":"锈铁斗场之主","color":"gold"}]
tellraw @s [{"text":"☠ 首领现身：","color":"red","bold":true},{"text":"劫掠督军","color":"light_red","bold":true},{"text":"  锈铁斗场之主","color":"gray"}]
playsound minecraft:entity.ender_dragon.growl master @s ~ ~ ~ 0.8 0.8
