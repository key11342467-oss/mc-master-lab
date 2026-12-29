# C3-3 追猎箭 逐目标命中：基础 #run ab_sdmg + 带印 #rm + 8 格以外 #rl，随后封顶 16
scoreboard players operation #rd ab_tmp = #run ab_sdmg
execute if entity @s[tag=ab_mark] run scoreboard players operation #rd ab_tmp += #rm ab_tmp
execute if entity @s[distance=8.01..] run scoreboard players operation #rd ab_tmp += #rl ab_tmp
execute if score #rd ab_tmp matches 17.. run scoreboard players set #rd ab_tmp 16
execute if score #rd ab_tmp matches ..0 run scoreboard players set #rd ab_tmp 1
execute if score #rd ab_tmp matches 1 run function abyss:skill/3/strike/1
execute if score #rd ab_tmp matches 2 run function abyss:skill/3/strike/2
execute if score #rd ab_tmp matches 3 run function abyss:skill/3/strike/3
execute if score #rd ab_tmp matches 4 run function abyss:skill/3/strike/4
execute if score #rd ab_tmp matches 5 run function abyss:skill/3/strike/5
execute if score #rd ab_tmp matches 6 run function abyss:skill/3/strike/6
execute if score #rd ab_tmp matches 7 run function abyss:skill/3/strike/7
execute if score #rd ab_tmp matches 8 run function abyss:skill/3/strike/8
execute if score #rd ab_tmp matches 9 run function abyss:skill/3/strike/9
execute if score #rd ab_tmp matches 10 run function abyss:skill/3/strike/10
execute if score #rd ab_tmp matches 11 run function abyss:skill/3/strike/11
execute if score #rd ab_tmp matches 12 run function abyss:skill/3/strike/12
execute if score #rd ab_tmp matches 13 run function abyss:skill/3/strike/13
execute if score #rd ab_tmp matches 14 run function abyss:skill/3/strike/14
execute if score #rd ab_tmp matches 15 run function abyss:skill/3/strike/15
execute if score #rd ab_tmp matches 16 run function abyss:skill/3/strike/16
