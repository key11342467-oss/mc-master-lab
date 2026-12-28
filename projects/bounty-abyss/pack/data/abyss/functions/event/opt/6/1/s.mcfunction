scoreboard players set #run ab_choose_ev 6
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/6/1/s
tellraw @s [{"text":"雾气散开，一件遗物落入你的手中！","color":"green"}]
