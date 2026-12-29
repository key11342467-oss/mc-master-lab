scoreboard players set #run ab_choose_ev 19
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/19/1
tellraw @s [{"text":"你提起灯。灯柄是凉的，灯罩里却烫，走出一段路才看到袖口被燎了一角。","color":"green"}]
