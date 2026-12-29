scoreboard players set #run ab_choose_ev 17
scoreboard players set #run ab_choose_opt 2
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/17/2
tellraw @s [{"text":"你蹲下掬了一捧水。水是凉的，咽下去后人清醒了些。","color":"green"}]
