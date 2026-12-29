scoreboard players set #run ab_choose_ev 15
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/15/1
scoreboard players set #run ab_evnext 16
tellraw @s [{"text":"你添了一截新烛。火苗稳住，厅里的暗处往后退了半尺。","color":"green"}]
