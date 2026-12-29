scoreboard players set #run ab_choose_ev 8
scoreboard players set #run ab_choose_opt 2
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/8/2/s
tellraw @s [{"text":"你顺着线索找到了藏匿的赏金——18 枚金片入袋。","color":"green"}]
