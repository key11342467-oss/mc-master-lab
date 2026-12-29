function abyss:draft/clear_offers
scoreboard players set #run ab_visit_elite 1
scoreboard players set #run ab_phase 1
function abyss:run/effects
function abyss:run/wave_start
function abyss:route/wave/2
title @s times 5 40 10
title @s title [{"text":"岔路 · 精英伏击","color":"gold","bold":true}]
title @s subtitle [{"text":"精英现身——击败它以获得遗物。","color":"red"}]
tellraw @s [{"text":"[岔路] ","color":"gold","bold":true},{"text":"精英现身——击败它以获得遗物。","color":"gold"}]
playsound minecraft:entity.wither.spawn master @s ~ ~ ~ 0.6 0.8
function abyss:presence/spawn
