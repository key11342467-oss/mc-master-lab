scoreboard players set #run ab_choose_ev 19
scoreboard players set #run ab_choose_opt 2
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/19/2
tellraw @s [{"text":"你展开那张纸。纸上只画着一道弯线，线尾点了三个墨点。","color":"green"}]
