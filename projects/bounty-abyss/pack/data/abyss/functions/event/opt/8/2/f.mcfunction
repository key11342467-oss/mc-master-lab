scoreboard players set #run ab_choose_ev 8
scoreboard players set #run ab_choose_opt 2
scoreboard players set #run ab_choose_br 0
function abyss:event/fx/8/2/f
tellraw @s [{"text":"线索是假的，你白跑一趟还赔了 6 枚金片。","color":"yellow"}]
