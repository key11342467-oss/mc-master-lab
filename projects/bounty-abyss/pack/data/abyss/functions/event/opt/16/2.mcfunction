scoreboard players set #run ab_choose_ev 16
scoreboard players set #run ab_choose_opt 2
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/16/2
tellraw @s [{"text":"你把灰重新抹平。铜环上的刻字不见了，环沿却亮了一分。","color":"green"}]
