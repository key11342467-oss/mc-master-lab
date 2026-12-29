scoreboard players set #run ab_choose_ev 6
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/6/1/s
tellraw @s [{"text":"雾气散开，一件旧物落进你的怀里！","color":"green"}]
