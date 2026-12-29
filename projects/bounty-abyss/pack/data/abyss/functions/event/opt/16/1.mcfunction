scoreboard players set #run ab_choose_ev 16
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/16/1
tellraw @s [{"text":"你照着刻字念了一遍。厅里的回声齐了一拍，刻字却淡了下去。你记下那一页，扶着铜环缓了一会儿。","color":"green"}]
