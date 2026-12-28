scoreboard players set #run ab_choose_ev 2
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 0
function abyss:event/fx/2/1/f
tellraw @s [{"text":"陷阱触发，毒针扎进你的手臂——失去 4 点生命。","color":"yellow"}]
