scoreboard players set #run ab_choose_ev 18
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/18/1
tellraw @s [{"text":"你逐字读完。碑面渗出一层水光，碑边的草叶伏了下去。","color":"green"}]
