# Cast profile: base + card levels + active synergies, then caps.
scoreboard players set #dmg ab_tmp 4
scoreboard players set #rad ab_tmp 4
scoreboard players set #cd ab_tmp 100
scoreboard players set #t1 ab_tmp 2
scoreboard players operation #t1 ab_tmp *= #run ab_lv5
scoreboard players operation #dmg ab_tmp += #t1 ab_tmp
scoreboard players set #t1 ab_tmp 1
scoreboard players operation #t1 ab_tmp *= #run ab_lv12
scoreboard players operation #dmg ab_tmp += #t1 ab_tmp
scoreboard players set #t1 ab_tmp 1
scoreboard players operation #t1 ab_tmp *= #run ab_lv16
scoreboard players operation #dmg ab_tmp += #t1 ab_tmp
scoreboard players set #t1 ab_tmp 2
scoreboard players operation #t1 ab_tmp *= #run ab_lv22
scoreboard players operation #dmg ab_tmp += #t1 ab_tmp
scoreboard players set #t1 ab_tmp 2
scoreboard players operation #t1 ab_tmp *= #run ab_lv24
scoreboard players operation #dmg ab_tmp += #t1 ab_tmp
scoreboard players set #t1 ab_tmp 1
scoreboard players operation #t1 ab_tmp *= #run ab_lv5
scoreboard players operation #rad ab_tmp += #t1 ab_tmp
scoreboard players set #t1 ab_tmp 1
scoreboard players operation #t1 ab_tmp *= #run ab_lv24
scoreboard players operation #rad ab_tmp += #t1 ab_tmp
scoreboard players set #t1 ab_tmp 10
scoreboard players operation #t1 ab_tmp *= #run ab_lv5
scoreboard players operation #cd ab_tmp -= #t1 ab_tmp
scoreboard players set #t1 ab_tmp 20
scoreboard players operation #t1 ab_tmp *= #run ab_lv12
scoreboard players operation #cd ab_tmp -= #t1 ab_tmp
scoreboard players set #t1 ab_tmp 15
scoreboard players operation #t1 ab_tmp *= #run ab_lv16
scoreboard players operation #cd ab_tmp -= #t1 ab_tmp
scoreboard players set #t1 ab_tmp 10
scoreboard players operation #t1 ab_tmp *= #run ab_lv22
scoreboard players operation #cd ab_tmp -= #t1 ab_tmp
execute if score #run ab_syn2 matches 1 run scoreboard players add #dmg ab_tmp 1
execute if score #run ab_syn2 matches 1 run scoreboard players add #rad ab_tmp 1
execute if score #run ab_syn2 matches 1 run scoreboard players remove #cd ab_tmp 10
execute if score #run ab_relic11 matches 1 run scoreboard players add #dmg ab_tmp 1
execute if score #run ab_relic3 matches 1 run scoreboard players remove #cd ab_tmp 10
execute if score #run ab_relic12 matches 1 run scoreboard players remove #cd ab_tmp 8
execute if score #run ab_contract matches 7 run scoreboard players remove #cd ab_tmp 15
execute if score #dmg ab_tmp matches 11.. run scoreboard players set #dmg ab_tmp 10
execute if score #dmg ab_tmp matches ..0 run scoreboard players set #dmg ab_tmp 1
execute if score #rad ab_tmp matches 7.. run scoreboard players set #rad ab_tmp 6
execute if score #rad ab_tmp matches ..0 run scoreboard players set #rad ab_tmp 1
execute if score #run ab_contract matches 7 run scoreboard players remove #cd ab_tmp 15
execute if score #cd ab_tmp matches ..59 run scoreboard players set #cd ab_tmp 60
execute if score #rad ab_tmp matches 1 at @s store result score #hits ab_tmp if entity @e[tag=ab_enemy,distance=..1]
execute if score #rad ab_tmp matches 2 at @s store result score #hits ab_tmp if entity @e[tag=ab_enemy,distance=..2]
execute if score #rad ab_tmp matches 3 at @s store result score #hits ab_tmp if entity @e[tag=ab_enemy,distance=..3]
execute if score #rad ab_tmp matches 4 at @s store result score #hits ab_tmp if entity @e[tag=ab_enemy,distance=..4]
execute if score #rad ab_tmp matches 5 at @s store result score #hits ab_tmp if entity @e[tag=ab_enemy,distance=..5]
execute if score #rad ab_tmp matches 6 at @s store result score #hits ab_tmp if entity @e[tag=ab_enemy,distance=..6]
scoreboard players set #t1 ab_tmp 0
scoreboard players operation #t1 ab_tmp = #run ab_kills
scoreboard players set #t2 ab_tmp 5
scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp
scoreboard players set #t2 ab_tmp 20
scoreboard players operation #t1 ab_tmp *= #t2 ab_tmp
scoreboard players operation #t1 ab_tmp *= #run ab_lv13
scoreboard players operation #cd ab_tmp -= #t1 ab_tmp
execute if score #cd ab_tmp matches ..59 run scoreboard players set #cd ab_tmp 60
scoreboard players set #b_all ab_tmp 0
scoreboard players set #b_spec ab_tmp 0
execute if score #run ab_lv21 matches 1.. if score #hits ab_tmp matches 3.. run scoreboard players set #b_all ab_tmp 2
execute if score #run ab_lv27 matches 1.. run scoreboard players set #b_spec ab_tmp 2
scoreboard players operation #tdmg ab_tmp = #dmg ab_tmp
scoreboard players operation #tdmg ab_tmp += #b_all ab_tmp
scoreboard players operation #sdmg ab_tmp = #tdmg ab_tmp
scoreboard players operation #sdmg ab_tmp += #b_spec ab_tmp
scoreboard players operation #run ab_cooldown = #cd ab_tmp
execute if score #tdmg ab_tmp matches 1 if score #rad ab_tmp matches 1 run function abyss:skill/1/strike/1/1
execute if score #tdmg ab_tmp matches 2 if score #rad ab_tmp matches 1 run function abyss:skill/1/strike/2/1
execute if score #tdmg ab_tmp matches 3 if score #rad ab_tmp matches 1 run function abyss:skill/1/strike/3/1
execute if score #tdmg ab_tmp matches 4 if score #rad ab_tmp matches 1 run function abyss:skill/1/strike/4/1
execute if score #tdmg ab_tmp matches 5 if score #rad ab_tmp matches 1 run function abyss:skill/1/strike/5/1
execute if score #tdmg ab_tmp matches 6 if score #rad ab_tmp matches 1 run function abyss:skill/1/strike/6/1
execute if score #tdmg ab_tmp matches 7 if score #rad ab_tmp matches 1 run function abyss:skill/1/strike/7/1
execute if score #tdmg ab_tmp matches 8 if score #rad ab_tmp matches 1 run function abyss:skill/1/strike/8/1
execute if score #tdmg ab_tmp matches 9 if score #rad ab_tmp matches 1 run function abyss:skill/1/strike/9/1
execute if score #tdmg ab_tmp matches 10 if score #rad ab_tmp matches 1 run function abyss:skill/1/strike/10/1
execute if score #tdmg ab_tmp matches 11 if score #rad ab_tmp matches 1 run function abyss:skill/1/strike/11/1
execute if score #tdmg ab_tmp matches 12 if score #rad ab_tmp matches 1 run function abyss:skill/1/strike/12/1
execute if score #sdmg ab_tmp matches 1 if score #rad ab_tmp matches 1 run function abyss:skill/1/special/1/1
execute if score #sdmg ab_tmp matches 2 if score #rad ab_tmp matches 1 run function abyss:skill/1/special/2/1
execute if score #sdmg ab_tmp matches 3 if score #rad ab_tmp matches 1 run function abyss:skill/1/special/3/1
execute if score #sdmg ab_tmp matches 4 if score #rad ab_tmp matches 1 run function abyss:skill/1/special/4/1
execute if score #sdmg ab_tmp matches 5 if score #rad ab_tmp matches 1 run function abyss:skill/1/special/5/1
execute if score #sdmg ab_tmp matches 6 if score #rad ab_tmp matches 1 run function abyss:skill/1/special/6/1
execute if score #sdmg ab_tmp matches 7 if score #rad ab_tmp matches 1 run function abyss:skill/1/special/7/1
execute if score #sdmg ab_tmp matches 8 if score #rad ab_tmp matches 1 run function abyss:skill/1/special/8/1
execute if score #sdmg ab_tmp matches 9 if score #rad ab_tmp matches 1 run function abyss:skill/1/special/9/1
execute if score #sdmg ab_tmp matches 10 if score #rad ab_tmp matches 1 run function abyss:skill/1/special/10/1
execute if score #sdmg ab_tmp matches 11 if score #rad ab_tmp matches 1 run function abyss:skill/1/special/11/1
execute if score #sdmg ab_tmp matches 12 if score #rad ab_tmp matches 1 run function abyss:skill/1/special/12/1
execute if score #sdmg ab_tmp matches 13 if score #rad ab_tmp matches 1 run function abyss:skill/1/special/13/1
execute if score #sdmg ab_tmp matches 14 if score #rad ab_tmp matches 1 run function abyss:skill/1/special/14/1
execute if score #tdmg ab_tmp matches 1 if score #rad ab_tmp matches 2 run function abyss:skill/1/strike/1/2
execute if score #tdmg ab_tmp matches 2 if score #rad ab_tmp matches 2 run function abyss:skill/1/strike/2/2
execute if score #tdmg ab_tmp matches 3 if score #rad ab_tmp matches 2 run function abyss:skill/1/strike/3/2
execute if score #tdmg ab_tmp matches 4 if score #rad ab_tmp matches 2 run function abyss:skill/1/strike/4/2
execute if score #tdmg ab_tmp matches 5 if score #rad ab_tmp matches 2 run function abyss:skill/1/strike/5/2
execute if score #tdmg ab_tmp matches 6 if score #rad ab_tmp matches 2 run function abyss:skill/1/strike/6/2
execute if score #tdmg ab_tmp matches 7 if score #rad ab_tmp matches 2 run function abyss:skill/1/strike/7/2
execute if score #tdmg ab_tmp matches 8 if score #rad ab_tmp matches 2 run function abyss:skill/1/strike/8/2
execute if score #tdmg ab_tmp matches 9 if score #rad ab_tmp matches 2 run function abyss:skill/1/strike/9/2
execute if score #tdmg ab_tmp matches 10 if score #rad ab_tmp matches 2 run function abyss:skill/1/strike/10/2
execute if score #tdmg ab_tmp matches 11 if score #rad ab_tmp matches 2 run function abyss:skill/1/strike/11/2
execute if score #tdmg ab_tmp matches 12 if score #rad ab_tmp matches 2 run function abyss:skill/1/strike/12/2
execute if score #sdmg ab_tmp matches 1 if score #rad ab_tmp matches 2 run function abyss:skill/1/special/1/2
execute if score #sdmg ab_tmp matches 2 if score #rad ab_tmp matches 2 run function abyss:skill/1/special/2/2
execute if score #sdmg ab_tmp matches 3 if score #rad ab_tmp matches 2 run function abyss:skill/1/special/3/2
execute if score #sdmg ab_tmp matches 4 if score #rad ab_tmp matches 2 run function abyss:skill/1/special/4/2
execute if score #sdmg ab_tmp matches 5 if score #rad ab_tmp matches 2 run function abyss:skill/1/special/5/2
execute if score #sdmg ab_tmp matches 6 if score #rad ab_tmp matches 2 run function abyss:skill/1/special/6/2
execute if score #sdmg ab_tmp matches 7 if score #rad ab_tmp matches 2 run function abyss:skill/1/special/7/2
execute if score #sdmg ab_tmp matches 8 if score #rad ab_tmp matches 2 run function abyss:skill/1/special/8/2
execute if score #sdmg ab_tmp matches 9 if score #rad ab_tmp matches 2 run function abyss:skill/1/special/9/2
execute if score #sdmg ab_tmp matches 10 if score #rad ab_tmp matches 2 run function abyss:skill/1/special/10/2
execute if score #sdmg ab_tmp matches 11 if score #rad ab_tmp matches 2 run function abyss:skill/1/special/11/2
execute if score #sdmg ab_tmp matches 12 if score #rad ab_tmp matches 2 run function abyss:skill/1/special/12/2
execute if score #sdmg ab_tmp matches 13 if score #rad ab_tmp matches 2 run function abyss:skill/1/special/13/2
execute if score #sdmg ab_tmp matches 14 if score #rad ab_tmp matches 2 run function abyss:skill/1/special/14/2
execute if score #tdmg ab_tmp matches 1 if score #rad ab_tmp matches 3 run function abyss:skill/1/strike/1/3
execute if score #tdmg ab_tmp matches 2 if score #rad ab_tmp matches 3 run function abyss:skill/1/strike/2/3
execute if score #tdmg ab_tmp matches 3 if score #rad ab_tmp matches 3 run function abyss:skill/1/strike/3/3
execute if score #tdmg ab_tmp matches 4 if score #rad ab_tmp matches 3 run function abyss:skill/1/strike/4/3
execute if score #tdmg ab_tmp matches 5 if score #rad ab_tmp matches 3 run function abyss:skill/1/strike/5/3
execute if score #tdmg ab_tmp matches 6 if score #rad ab_tmp matches 3 run function abyss:skill/1/strike/6/3
execute if score #tdmg ab_tmp matches 7 if score #rad ab_tmp matches 3 run function abyss:skill/1/strike/7/3
execute if score #tdmg ab_tmp matches 8 if score #rad ab_tmp matches 3 run function abyss:skill/1/strike/8/3
execute if score #tdmg ab_tmp matches 9 if score #rad ab_tmp matches 3 run function abyss:skill/1/strike/9/3
execute if score #tdmg ab_tmp matches 10 if score #rad ab_tmp matches 3 run function abyss:skill/1/strike/10/3
execute if score #tdmg ab_tmp matches 11 if score #rad ab_tmp matches 3 run function abyss:skill/1/strike/11/3
execute if score #tdmg ab_tmp matches 12 if score #rad ab_tmp matches 3 run function abyss:skill/1/strike/12/3
execute if score #sdmg ab_tmp matches 1 if score #rad ab_tmp matches 3 run function abyss:skill/1/special/1/3
execute if score #sdmg ab_tmp matches 2 if score #rad ab_tmp matches 3 run function abyss:skill/1/special/2/3
execute if score #sdmg ab_tmp matches 3 if score #rad ab_tmp matches 3 run function abyss:skill/1/special/3/3
execute if score #sdmg ab_tmp matches 4 if score #rad ab_tmp matches 3 run function abyss:skill/1/special/4/3
execute if score #sdmg ab_tmp matches 5 if score #rad ab_tmp matches 3 run function abyss:skill/1/special/5/3
execute if score #sdmg ab_tmp matches 6 if score #rad ab_tmp matches 3 run function abyss:skill/1/special/6/3
execute if score #sdmg ab_tmp matches 7 if score #rad ab_tmp matches 3 run function abyss:skill/1/special/7/3
execute if score #sdmg ab_tmp matches 8 if score #rad ab_tmp matches 3 run function abyss:skill/1/special/8/3
execute if score #sdmg ab_tmp matches 9 if score #rad ab_tmp matches 3 run function abyss:skill/1/special/9/3
execute if score #sdmg ab_tmp matches 10 if score #rad ab_tmp matches 3 run function abyss:skill/1/special/10/3
execute if score #sdmg ab_tmp matches 11 if score #rad ab_tmp matches 3 run function abyss:skill/1/special/11/3
execute if score #sdmg ab_tmp matches 12 if score #rad ab_tmp matches 3 run function abyss:skill/1/special/12/3
execute if score #sdmg ab_tmp matches 13 if score #rad ab_tmp matches 3 run function abyss:skill/1/special/13/3
execute if score #sdmg ab_tmp matches 14 if score #rad ab_tmp matches 3 run function abyss:skill/1/special/14/3
execute if score #tdmg ab_tmp matches 1 if score #rad ab_tmp matches 4 run function abyss:skill/1/strike/1/4
execute if score #tdmg ab_tmp matches 2 if score #rad ab_tmp matches 4 run function abyss:skill/1/strike/2/4
execute if score #tdmg ab_tmp matches 3 if score #rad ab_tmp matches 4 run function abyss:skill/1/strike/3/4
execute if score #tdmg ab_tmp matches 4 if score #rad ab_tmp matches 4 run function abyss:skill/1/strike/4/4
execute if score #tdmg ab_tmp matches 5 if score #rad ab_tmp matches 4 run function abyss:skill/1/strike/5/4
execute if score #tdmg ab_tmp matches 6 if score #rad ab_tmp matches 4 run function abyss:skill/1/strike/6/4
execute if score #tdmg ab_tmp matches 7 if score #rad ab_tmp matches 4 run function abyss:skill/1/strike/7/4
execute if score #tdmg ab_tmp matches 8 if score #rad ab_tmp matches 4 run function abyss:skill/1/strike/8/4
execute if score #tdmg ab_tmp matches 9 if score #rad ab_tmp matches 4 run function abyss:skill/1/strike/9/4
execute if score #tdmg ab_tmp matches 10 if score #rad ab_tmp matches 4 run function abyss:skill/1/strike/10/4
execute if score #tdmg ab_tmp matches 11 if score #rad ab_tmp matches 4 run function abyss:skill/1/strike/11/4
execute if score #tdmg ab_tmp matches 12 if score #rad ab_tmp matches 4 run function abyss:skill/1/strike/12/4
execute if score #sdmg ab_tmp matches 1 if score #rad ab_tmp matches 4 run function abyss:skill/1/special/1/4
execute if score #sdmg ab_tmp matches 2 if score #rad ab_tmp matches 4 run function abyss:skill/1/special/2/4
execute if score #sdmg ab_tmp matches 3 if score #rad ab_tmp matches 4 run function abyss:skill/1/special/3/4
execute if score #sdmg ab_tmp matches 4 if score #rad ab_tmp matches 4 run function abyss:skill/1/special/4/4
execute if score #sdmg ab_tmp matches 5 if score #rad ab_tmp matches 4 run function abyss:skill/1/special/5/4
execute if score #sdmg ab_tmp matches 6 if score #rad ab_tmp matches 4 run function abyss:skill/1/special/6/4
execute if score #sdmg ab_tmp matches 7 if score #rad ab_tmp matches 4 run function abyss:skill/1/special/7/4
execute if score #sdmg ab_tmp matches 8 if score #rad ab_tmp matches 4 run function abyss:skill/1/special/8/4
execute if score #sdmg ab_tmp matches 9 if score #rad ab_tmp matches 4 run function abyss:skill/1/special/9/4
execute if score #sdmg ab_tmp matches 10 if score #rad ab_tmp matches 4 run function abyss:skill/1/special/10/4
execute if score #sdmg ab_tmp matches 11 if score #rad ab_tmp matches 4 run function abyss:skill/1/special/11/4
execute if score #sdmg ab_tmp matches 12 if score #rad ab_tmp matches 4 run function abyss:skill/1/special/12/4
execute if score #sdmg ab_tmp matches 13 if score #rad ab_tmp matches 4 run function abyss:skill/1/special/13/4
execute if score #sdmg ab_tmp matches 14 if score #rad ab_tmp matches 4 run function abyss:skill/1/special/14/4
execute if score #tdmg ab_tmp matches 1 if score #rad ab_tmp matches 5 run function abyss:skill/1/strike/1/5
execute if score #tdmg ab_tmp matches 2 if score #rad ab_tmp matches 5 run function abyss:skill/1/strike/2/5
execute if score #tdmg ab_tmp matches 3 if score #rad ab_tmp matches 5 run function abyss:skill/1/strike/3/5
execute if score #tdmg ab_tmp matches 4 if score #rad ab_tmp matches 5 run function abyss:skill/1/strike/4/5
execute if score #tdmg ab_tmp matches 5 if score #rad ab_tmp matches 5 run function abyss:skill/1/strike/5/5
execute if score #tdmg ab_tmp matches 6 if score #rad ab_tmp matches 5 run function abyss:skill/1/strike/6/5
execute if score #tdmg ab_tmp matches 7 if score #rad ab_tmp matches 5 run function abyss:skill/1/strike/7/5
execute if score #tdmg ab_tmp matches 8 if score #rad ab_tmp matches 5 run function abyss:skill/1/strike/8/5
execute if score #tdmg ab_tmp matches 9 if score #rad ab_tmp matches 5 run function abyss:skill/1/strike/9/5
execute if score #tdmg ab_tmp matches 10 if score #rad ab_tmp matches 5 run function abyss:skill/1/strike/10/5
execute if score #tdmg ab_tmp matches 11 if score #rad ab_tmp matches 5 run function abyss:skill/1/strike/11/5
execute if score #tdmg ab_tmp matches 12 if score #rad ab_tmp matches 5 run function abyss:skill/1/strike/12/5
execute if score #sdmg ab_tmp matches 1 if score #rad ab_tmp matches 5 run function abyss:skill/1/special/1/5
execute if score #sdmg ab_tmp matches 2 if score #rad ab_tmp matches 5 run function abyss:skill/1/special/2/5
execute if score #sdmg ab_tmp matches 3 if score #rad ab_tmp matches 5 run function abyss:skill/1/special/3/5
execute if score #sdmg ab_tmp matches 4 if score #rad ab_tmp matches 5 run function abyss:skill/1/special/4/5
execute if score #sdmg ab_tmp matches 5 if score #rad ab_tmp matches 5 run function abyss:skill/1/special/5/5
execute if score #sdmg ab_tmp matches 6 if score #rad ab_tmp matches 5 run function abyss:skill/1/special/6/5
execute if score #sdmg ab_tmp matches 7 if score #rad ab_tmp matches 5 run function abyss:skill/1/special/7/5
execute if score #sdmg ab_tmp matches 8 if score #rad ab_tmp matches 5 run function abyss:skill/1/special/8/5
execute if score #sdmg ab_tmp matches 9 if score #rad ab_tmp matches 5 run function abyss:skill/1/special/9/5
execute if score #sdmg ab_tmp matches 10 if score #rad ab_tmp matches 5 run function abyss:skill/1/special/10/5
execute if score #sdmg ab_tmp matches 11 if score #rad ab_tmp matches 5 run function abyss:skill/1/special/11/5
execute if score #sdmg ab_tmp matches 12 if score #rad ab_tmp matches 5 run function abyss:skill/1/special/12/5
execute if score #sdmg ab_tmp matches 13 if score #rad ab_tmp matches 5 run function abyss:skill/1/special/13/5
execute if score #sdmg ab_tmp matches 14 if score #rad ab_tmp matches 5 run function abyss:skill/1/special/14/5
execute if score #tdmg ab_tmp matches 1 if score #rad ab_tmp matches 6 run function abyss:skill/1/strike/1/6
execute if score #tdmg ab_tmp matches 2 if score #rad ab_tmp matches 6 run function abyss:skill/1/strike/2/6
execute if score #tdmg ab_tmp matches 3 if score #rad ab_tmp matches 6 run function abyss:skill/1/strike/3/6
execute if score #tdmg ab_tmp matches 4 if score #rad ab_tmp matches 6 run function abyss:skill/1/strike/4/6
execute if score #tdmg ab_tmp matches 5 if score #rad ab_tmp matches 6 run function abyss:skill/1/strike/5/6
execute if score #tdmg ab_tmp matches 6 if score #rad ab_tmp matches 6 run function abyss:skill/1/strike/6/6
execute if score #tdmg ab_tmp matches 7 if score #rad ab_tmp matches 6 run function abyss:skill/1/strike/7/6
execute if score #tdmg ab_tmp matches 8 if score #rad ab_tmp matches 6 run function abyss:skill/1/strike/8/6
execute if score #tdmg ab_tmp matches 9 if score #rad ab_tmp matches 6 run function abyss:skill/1/strike/9/6
execute if score #tdmg ab_tmp matches 10 if score #rad ab_tmp matches 6 run function abyss:skill/1/strike/10/6
execute if score #tdmg ab_tmp matches 11 if score #rad ab_tmp matches 6 run function abyss:skill/1/strike/11/6
execute if score #tdmg ab_tmp matches 12 if score #rad ab_tmp matches 6 run function abyss:skill/1/strike/12/6
execute if score #sdmg ab_tmp matches 1 if score #rad ab_tmp matches 6 run function abyss:skill/1/special/1/6
execute if score #sdmg ab_tmp matches 2 if score #rad ab_tmp matches 6 run function abyss:skill/1/special/2/6
execute if score #sdmg ab_tmp matches 3 if score #rad ab_tmp matches 6 run function abyss:skill/1/special/3/6
execute if score #sdmg ab_tmp matches 4 if score #rad ab_tmp matches 6 run function abyss:skill/1/special/4/6
execute if score #sdmg ab_tmp matches 5 if score #rad ab_tmp matches 6 run function abyss:skill/1/special/5/6
execute if score #sdmg ab_tmp matches 6 if score #rad ab_tmp matches 6 run function abyss:skill/1/special/6/6
execute if score #sdmg ab_tmp matches 7 if score #rad ab_tmp matches 6 run function abyss:skill/1/special/7/6
execute if score #sdmg ab_tmp matches 8 if score #rad ab_tmp matches 6 run function abyss:skill/1/special/8/6
execute if score #sdmg ab_tmp matches 9 if score #rad ab_tmp matches 6 run function abyss:skill/1/special/9/6
execute if score #sdmg ab_tmp matches 10 if score #rad ab_tmp matches 6 run function abyss:skill/1/special/10/6
execute if score #sdmg ab_tmp matches 11 if score #rad ab_tmp matches 6 run function abyss:skill/1/special/11/6
execute if score #sdmg ab_tmp matches 12 if score #rad ab_tmp matches 6 run function abyss:skill/1/special/12/6
execute if score #sdmg ab_tmp matches 13 if score #rad ab_tmp matches 6 run function abyss:skill/1/special/13/6
execute if score #sdmg ab_tmp matches 14 if score #rad ab_tmp matches 6 run function abyss:skill/1/special/14/6
execute if score #run ab_lv21 matches 1.. if score #hits ab_tmp matches 3.. at @s run effect give @s minecraft:absorption 5 0 true
execute if score #run ab_lv21 matches 1.. if score #hits ab_tmp matches 3.. at @s run particle minecraft:witch ~ ~1.2 ~ 0.5 0.4 0.5 0.03 16 normal
execute if score #run ab_lv27 matches 1.. at @s run particle minecraft:crit ~ ~1.2 ~ 0.4 0.4 0.4 0.04 12 normal
execute if score #run ab_lv23 matches 1 if score #rad ab_tmp matches 1 run function abyss:skill/1/venom1/1
execute if score #run ab_lv23 matches 2 if score #rad ab_tmp matches 1 run function abyss:skill/1/venom2/1
execute if score #run ab_lv23 matches 1 if score #rad ab_tmp matches 2 run function abyss:skill/1/venom1/2
execute if score #run ab_lv23 matches 2 if score #rad ab_tmp matches 2 run function abyss:skill/1/venom2/2
execute if score #run ab_lv23 matches 1 if score #rad ab_tmp matches 3 run function abyss:skill/1/venom1/3
execute if score #run ab_lv23 matches 2 if score #rad ab_tmp matches 3 run function abyss:skill/1/venom2/3
execute if score #run ab_lv23 matches 1 if score #rad ab_tmp matches 4 run function abyss:skill/1/venom1/4
execute if score #run ab_lv23 matches 2 if score #rad ab_tmp matches 4 run function abyss:skill/1/venom2/4
execute if score #run ab_lv23 matches 1 if score #rad ab_tmp matches 5 run function abyss:skill/1/venom1/5
execute if score #run ab_lv23 matches 2 if score #rad ab_tmp matches 5 run function abyss:skill/1/venom2/5
execute if score #run ab_lv23 matches 1 if score #rad ab_tmp matches 6 run function abyss:skill/1/venom1/6
execute if score #run ab_lv23 matches 2 if score #rad ab_tmp matches 6 run function abyss:skill/1/venom2/6
execute at @s run particle minecraft:sonic_boom ~ ~1.2 ~ 0.1 0.1 0.1 0 1 normal
execute at @s run particle minecraft:crit ~ ~1.2 ~ 2.6 0.5 2.6 0.05 50 normal
execute at @s run particle minecraft:end_rod ~ ~1.0 ~ 2.0 0.3 1.8 0.02 24 normal
playsound minecraft:item.trident.thunder master @s ~ ~ ~ 0.7 1.1
execute if score #run ab_lv22 matches 1.. run damage @s 1 minecraft:magic
