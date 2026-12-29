scoreboard players set #run ab_choose_ev 20
scoreboard players set #run ab_choose_opt 3
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/20/3
tellraw @s [{"text":"你把缆绳重新系好，坐在舟沿看水。水面没有一丝波纹。","color":"green"}]
