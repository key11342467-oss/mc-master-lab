scoreboard players set #run ab_choose_ev 6
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 0
function abyss:event/fx/6/1/f
tellraw @s [{"text":"箱子炸开一团黑雾——你失去 8 点生命。","color":"yellow"}]
