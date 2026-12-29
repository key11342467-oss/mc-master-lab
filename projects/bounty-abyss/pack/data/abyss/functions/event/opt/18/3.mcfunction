scoreboard players set #run ab_choose_ev 18
scoreboard players set #run ab_choose_opt 3
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/18/3
tellraw @s [{"text":"你把碑背转向土里。土是松的，碑只陷进去半尺就停住了。","color":"green"}]
