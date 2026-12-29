scoreboard players set #run ab_choose_ev 2
scoreboard players set #run ab_choose_opt 2
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/2/2
tellraw @s [{"text":"你以痛为引，箱盖缓缓掀开，吐出 8 枚金片。","color":"green"}]
