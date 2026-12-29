scoreboard players set #run ab_choose_ev 14
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/14/1
tellraw @s [{"text":"你顺着绳滑下去。井底堆着旧砖，砖缝里卡着一只油布包，包角压着一截铜环。","color":"green"}]
