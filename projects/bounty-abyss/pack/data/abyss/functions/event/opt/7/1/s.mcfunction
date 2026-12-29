scoreboard players set #run ab_choose_ev 7
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/7/1/s
tellraw @s [{"text":"碑文在眼前一行行亮起，你获得 4 枚印记。","color":"green"}]
