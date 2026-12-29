scoreboard players set #run ab_choose_ev 14
scoreboard players set #run ab_choose_opt 3
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/14/3
tellraw @s [{"text":"你把井口盖好，坐回石沿。凉气从板缝里漏出来，过了一会儿也散了。","color":"green"}]
