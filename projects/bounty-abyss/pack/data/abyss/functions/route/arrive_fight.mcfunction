function abyss:draft/clear_offers
scoreboard players set #run ab_visit_fight 1
scoreboard players set #run ab_phase 1
function abyss:run/effects
function abyss:run/wave_start
function abyss:route/wave/1
title @s times 5 40 10
title @s title [{"text":"岔路 · 死战","color":"gold","bold":true}]
title @s subtitle [{"text":"死战开始——清空敌人后继续前行。","color":"red"}]
tellraw @s [{"text":"[岔路] ","color":"gold","bold":true},{"text":"死战开始——清空敌人后继续前行。","color":"gold"}]
playsound minecraft:entity.zombie.ambient master @s ~ ~ ~ 0.6 0.8
