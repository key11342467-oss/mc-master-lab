# B5 确认协议：翻面 combat_a（额度 -1、词被收下后清空）
scoreboard players set #fl2 ab_confirm 1
scoreboard players add #c_cnt ab_confirm 1
function abyss:flip/2
execute if score #cw2 ab_confirm matches 1 run function abyss:flip/text/2/1
execute if score #cw2 ab_confirm matches 2 run function abyss:flip/text/2/2
execute if score #cw2 ab_confirm matches 3 run function abyss:flip/text/2/3
execute if score #cw2 ab_confirm matches 4 run function abyss:flip/text/2/4
execute if score #cw2 ab_confirm matches 5 run function abyss:flip/text/2/5
execute if score #cw2 ab_confirm matches 6 run function abyss:flip/text/2/6
execute if score #cw2 ab_confirm matches 7 run function abyss:flip/text/2/7
execute if score #cw2 ab_confirm matches 8 run function abyss:flip/text/2/8
execute if score #cw2 ab_confirm matches 9 run function abyss:flip/text/2/9
scoreboard players set #cw2 ab_confirm 0
function abyss:hud/sidebar_update
