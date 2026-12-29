scoreboard players set #run ab_rift1 0
scoreboard players set #run ab_rift2 0
scoreboard players set #run ab_rift_gate 0
scoreboard players set #run ab_rift_on 0
scoreboard players set #run ab_rift_on 1
function abyss:draft/clear_offers
scoreboard players set #run ab_phase 4
function abyss:event/roll
function abyss:event/show
title @s times 5 40 10
title @s title [{"text":"裂缝回廊","color":"light_purple","bold":true}]
title @s subtitle [{"text":"另一条路上的奇遇","color":"gray"}]
playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.5 1.6
playsound bounty_abyss:sfx_event master @s ~ ~ ~ 0.8 1.0
