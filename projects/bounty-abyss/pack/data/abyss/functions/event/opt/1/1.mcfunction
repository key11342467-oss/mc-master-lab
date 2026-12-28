scoreboard players set #run ab_choose_ev 1
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/1/1
tellraw @s [{"text":"温热的泉水涌入喉咙，伤口愈合了。","color":"green"}]
