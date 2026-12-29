scoreboard players set #run ab_choose_ev 10
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/10/1/s
tellraw @s [{"text":"低语在你面前凝成一卷卷轴，落进你怀里。","color":"green"}]
