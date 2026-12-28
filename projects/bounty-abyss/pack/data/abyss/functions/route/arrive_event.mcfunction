function abyss:draft/clear_offers
scoreboard players set #run ab_phase 4
function abyss:event/roll
function abyss:event/show
title @s times 5 40 10
title @s title [{"text":"奇遇","color":"gold","bold":true}]
title @s subtitle [{"text":"命运的分岔","color":"gray"}]
playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.5 1.6
playsound bounty_abyss:sfx_event master @s ~ ~ ~ 0.8 1.0
