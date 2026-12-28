scoreboard players set #run ab_choose_ev 10
scoreboard players set #run ab_choose_opt 2
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/10/2
tellraw @s [{"text":"你捂住耳朵继续走，脚下踢到 4 枚金币。","color":"green"}]
