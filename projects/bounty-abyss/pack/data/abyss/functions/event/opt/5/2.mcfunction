scoreboard players set #run ab_choose_ev 5
scoreboard players set #run ab_choose_opt 2
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/5/2
tellraw @s [{"text":"你搜走了他的钱袋，背后却挨了他绝望的一刀。","color":"green"}]
