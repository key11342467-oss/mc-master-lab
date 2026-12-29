# B5 确认协议：翻面 event（额度 -1、词被收下后清空）
scoreboard players set #fl7 ab_confirm 1
scoreboard players add #c_cnt ab_confirm 1
function abyss:flip/7
execute if score #cw7 ab_confirm matches 1 run function abyss:flip/text/7/1
execute if score #cw7 ab_confirm matches 2 run function abyss:flip/text/7/2
execute if score #cw7 ab_confirm matches 3 run function abyss:flip/text/7/3
execute if score #cw7 ab_confirm matches 4 run function abyss:flip/text/7/4
execute if score #cw7 ab_confirm matches 5 run function abyss:flip/text/7/5
execute if score #cw7 ab_confirm matches 6 run function abyss:flip/text/7/6
execute if score #cw7 ab_confirm matches 7 run function abyss:flip/text/7/7
execute if score #cw7 ab_confirm matches 8 run function abyss:flip/text/7/8
execute if score #cw7 ab_confirm matches 9 run function abyss:flip/text/7/9
scoreboard players set #cw7 ab_confirm 0
function abyss:hud/sidebar_update
