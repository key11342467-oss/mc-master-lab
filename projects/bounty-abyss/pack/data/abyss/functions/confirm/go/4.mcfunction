# B5 确认协议：翻面 fork（额度 -1、词被收下后清空）
scoreboard players set #fl4 ab_confirm 1
scoreboard players add #c_cnt ab_confirm 1
function abyss:flip/4
execute if score #cw4 ab_confirm matches 1 run function abyss:flip/text/4/1
execute if score #cw4 ab_confirm matches 2 run function abyss:flip/text/4/2
execute if score #cw4 ab_confirm matches 3 run function abyss:flip/text/4/3
execute if score #cw4 ab_confirm matches 4 run function abyss:flip/text/4/4
execute if score #cw4 ab_confirm matches 5 run function abyss:flip/text/4/5
execute if score #cw4 ab_confirm matches 6 run function abyss:flip/text/4/6
execute if score #cw4 ab_confirm matches 7 run function abyss:flip/text/4/7
execute if score #cw4 ab_confirm matches 8 run function abyss:flip/text/4/8
execute if score #cw4 ab_confirm matches 9 run function abyss:flip/text/4/9
scoreboard players set #cw4 ab_confirm 0
function abyss:hud/sidebar_update
