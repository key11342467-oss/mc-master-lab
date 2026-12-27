# Refresh passive card buffs; called after each card pick and wave start.
execute if score #run ab_lv1 matches 1 run effect give @s minecraft:strength infinite 0 true
execute if score #run ab_lv1 matches 2 run effect give @s minecraft:strength infinite 1 true
execute if score #run ab_lv1 matches 3 run effect give @s minecraft:strength infinite 2 true
scoreboard players set #t1 ab_tmp 4
scoreboard players operation #t1 ab_tmp *= #run ab_lv2
scoreboard players set #run ab_maxhp 20
scoreboard players operation #run ab_maxhp += #t1 ab_tmp
execute if score #run ab_lv2 matches 1 run effect give @s minecraft:health_boost infinite 0 true
execute if score #run ab_lv2 matches 2 run effect give @s minecraft:health_boost infinite 1 true
execute if score #run ab_lv2 matches 3 run effect give @s minecraft:health_boost infinite 2 true
execute if score #run ab_lv2 matches 4 run effect give @s minecraft:health_boost infinite 3 true
execute if score #run ab_lv3 matches 1 run effect give @s minecraft:resistance infinite 0 true
execute if score #run ab_lv3 matches 2 run effect give @s minecraft:resistance infinite 1 true
execute if score #run ab_lv4 matches 1 run effect give @s minecraft:speed infinite 0 true
execute if score #run ab_lv4 matches 2 run effect give @s minecraft:speed infinite 1 true
execute if score #run ab_lv4 matches 3 run effect give @s minecraft:speed infinite 2 true
