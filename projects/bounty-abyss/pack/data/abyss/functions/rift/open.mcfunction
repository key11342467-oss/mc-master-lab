scoreboard players set #run ab_rift_gate 1
scoreboard players set #run ab_phase 7
function abyss:rift/show
title @s times 5 40 10
title @s title [{"text":"裂缝回廊","color":"light_purple","bold":true}]
title @s subtitle [{"text":"未选择的路在低语","color":"gray"}]
playsound minecraft:entity.enderman.teleport master @s ~ ~ ~ 0.6 1.2
playsound bounty_abyss:sfx_event master @s ~ ~ ~ 0.6 0.9
