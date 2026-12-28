scoreboard players set #run ab_choose_ev 12
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/12/1
tellraw @s [{"text":"火光烘暖了身体，你回复了 8 点生命。","color":"green"}]
