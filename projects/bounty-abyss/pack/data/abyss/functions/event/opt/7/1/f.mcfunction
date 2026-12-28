scoreboard players set #run ab_choose_ev 7
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 0
function abyss:event/fx/7/1/f
tellraw @s [{"text":"碑文刺入脑海——你失去 4 点生命。","color":"yellow"}]
