scoreboard players set #run ab_choose_ev 4
scoreboard players set #run ab_choose_opt 2
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/4/2
tellraw @s [{"text":"低语在耳边回荡，你获得 2 枚印记。","color":"green"}]
