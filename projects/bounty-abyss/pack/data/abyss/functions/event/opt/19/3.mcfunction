scoreboard players set #run ab_choose_ev 19
scoreboard players set #run ab_choose_opt 3
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/19/3
tellraw @s [{"text":"你吹灭了灯。灯灭时，石台缝里钻出一线细风，把纸角掀了掀。","color":"green"}]
