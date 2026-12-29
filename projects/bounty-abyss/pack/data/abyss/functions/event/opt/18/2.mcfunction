scoreboard players set #run ab_choose_ev 18
scoreboard players set #run ab_choose_opt 2
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/18/2
tellraw @s [{"text":"你抄下能认出的几个字。纸页折好时，边角已经洇湿。","color":"green"}]
