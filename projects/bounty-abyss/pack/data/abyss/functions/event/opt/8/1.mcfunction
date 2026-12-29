scoreboard players set #run ab_choose_ev 8
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/8/1
tellraw @s [{"text":"金片入袋，告示后的机关也在你小臂上划出一道口子。","color":"green"}]
