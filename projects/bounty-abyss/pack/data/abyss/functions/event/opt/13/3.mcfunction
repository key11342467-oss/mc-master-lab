scoreboard players set #run ab_choose_ev 13
scoreboard players set #run ab_choose_opt 3
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/13/3
tellraw @s [{"text":"你照原样绕好三圈，绳头仍旧垂在水里。","color":"green"}]
