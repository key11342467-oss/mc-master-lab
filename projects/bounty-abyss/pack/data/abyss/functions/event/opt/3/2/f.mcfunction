scoreboard players set #run ab_choose_ev 3
scoreboard players set #run ab_choose_opt 2
scoreboard players set #run ab_choose_br 0
function abyss:event/fx/3/2/f
tellraw @s [{"text":"运气不在你这边，你失去 5 金。","color":"yellow"}]
