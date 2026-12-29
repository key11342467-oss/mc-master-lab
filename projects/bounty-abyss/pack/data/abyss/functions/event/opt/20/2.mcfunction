scoreboard players set #run ab_choose_ev 20
scoreboard players set #run ab_choose_opt 2
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/20/2
tellraw @s [{"text":"水很快渗进鞋里，凉得人打了个颤。舟底滑出一卷油纸包好的旧页。","color":"green"}]
