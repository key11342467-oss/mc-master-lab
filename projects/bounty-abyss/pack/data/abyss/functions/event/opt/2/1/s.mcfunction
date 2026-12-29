scoreboard players set #run ab_choose_ev 2
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/2/1/s
tellraw @s [{"text":"锁头应声而断，箱底躺着 15 枚金片和一枚印记！","color":"green"}]
