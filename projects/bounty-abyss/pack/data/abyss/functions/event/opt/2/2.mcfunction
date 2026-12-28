scoreboard players set #run ab_choose_ev 2
scoreboard players set #run ab_choose_opt 2
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/2/2
tellraw @s [{"text":"你以血为引，箱子缓缓打开，吐出 8 枚金币。","color":"green"}]
