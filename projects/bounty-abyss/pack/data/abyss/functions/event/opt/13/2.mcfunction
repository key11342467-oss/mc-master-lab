scoreboard players set #run ab_choose_ev 13
scoreboard players set #run ab_choose_opt 2
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/13/2
tellraw @s [{"text":"铜钱落水，响了一声才到底。井沿的凉气慢慢收了。","color":"green"}]
