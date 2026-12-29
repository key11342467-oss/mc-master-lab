# B5 确认协议：翻面 elite（额度 -1、词被收下后清空）
scoreboard players set #fl5 ab_confirm 1
scoreboard players add #c_cnt ab_confirm 1
function abyss:flip/5
execute if score #cw5 ab_confirm matches 1 run function abyss:flip/text/5/1
execute if score #cw5 ab_confirm matches 2 run function abyss:flip/text/5/2
execute if score #cw5 ab_confirm matches 3 run function abyss:flip/text/5/3
execute if score #cw5 ab_confirm matches 4 run function abyss:flip/text/5/4
execute if score #cw5 ab_confirm matches 5 run function abyss:flip/text/5/5
execute if score #cw5 ab_confirm matches 6 run function abyss:flip/text/5/6
execute if score #cw5 ab_confirm matches 7 run function abyss:flip/text/5/7
execute if score #cw5 ab_confirm matches 8 run function abyss:flip/text/5/8
execute if score #cw5 ab_confirm matches 9 run function abyss:flip/text/5/9
scoreboard players set #cw5 ab_confirm 0
function abyss:hud/sidebar_update
