scoreboard players operation #run ab_rift_fight = #run ab_rift_sel
scoreboard players set #run ab_rift1 0
scoreboard players set #run ab_rift2 0
scoreboard players set #run ab_rift_gate 0
scoreboard players set #run ab_rift_on 0
function abyss:draft/clear_offers
scoreboard players set #run ab_phase 1
function abyss:run/effects
execute if score #run ab_newact matches 1 run function abyss:run/act_intro
function abyss:run/wave_start
function abyss:rift/wave
title @s times 5 40 10
title @s title [{"text":"裂缝回廊","color":"light_purple","bold":true}]
title @s subtitle [{"text":"裂隙中的敌潮","color":"red"}]
tellraw @s [{"text":"[裂缝] ","color":"light_purple","bold":true},{"text":"未选择的路在此回响——清空敌人！","color":"gold"}]
playsound minecraft:entity.wither.spawn master @s ~ ~ ~ 0.5 0.8
