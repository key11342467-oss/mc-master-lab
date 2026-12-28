scoreboard players set #run ab_choose_ev 3
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/3/1/s
tellraw @s [{"text":"骰子停在六点——你押中了，赢得 20 金！","color":"green"}]
