# C3-3 箭雨 逐目标命中：基础 #run ab_sdmg + 带印 #rm + 8 格以外 #rl，随后封顶 8
scoreboard players operation #rd ab_tmp = #run ab_sdmg
execute if entity @s[tag=ab_mark] run scoreboard players operation #rd ab_tmp += #rm ab_tmp
execute if score #rd ab_tmp matches 9.. run scoreboard players set #rd ab_tmp 8
execute if score #rd ab_tmp matches ..0 run scoreboard players set #rd ab_tmp 1
execute if score #rd ab_tmp matches 1 run function abyss:skill/2/strike/1
execute if score #rd ab_tmp matches 2 run function abyss:skill/2/strike/2
execute if score #rd ab_tmp matches 3 run function abyss:skill/2/strike/3
execute if score #rd ab_tmp matches 4 run function abyss:skill/2/strike/4
execute if score #rd ab_tmp matches 5 run function abyss:skill/2/strike/5
execute if score #rd ab_tmp matches 6 run function abyss:skill/2/strike/6
execute if score #rd ab_tmp matches 7 run function abyss:skill/2/strike/7
execute if score #rd ab_tmp matches 8 run function abyss:skill/2/strike/8
