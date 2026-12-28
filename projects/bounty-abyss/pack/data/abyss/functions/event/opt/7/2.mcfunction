scoreboard players set #run ab_choose_ev 7
scoreboard players set #run ab_choose_opt 2
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/7/2
tellraw @s [{"text":"碑身裂开，底座里滚出 8 枚金币。","color":"green"}]
