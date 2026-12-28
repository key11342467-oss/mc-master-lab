scoreboard players set #run ab_choose_ev 3
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 0
function abyss:event/fx/3/1/f
tellraw @s [{"text":"骰子停在一点——你失去 10 金。","color":"yellow"}]
