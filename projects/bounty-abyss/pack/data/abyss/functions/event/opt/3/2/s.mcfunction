scoreboard players set #run ab_choose_ev 3
scoreboard players set #run ab_choose_opt 2
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/3/2/s
tellraw @s [{"text":"小赌怡情，你赢得 10 金。","color":"green"}]
