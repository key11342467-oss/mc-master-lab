scoreboard players set #run ab_phase 3
scoreboard players set #run ab_hit_fork 1
scoreboard players set #run ab_dmode 1
function abyss:draft/clear_offers
function abyss:route/roll
function abyss:route/show
title @s times 5 40 10
title @s title [{"text":"岔路","color":"gold","bold":true}]
title @s subtitle [{"text":"三条道路在雾中浮现","color":"gray"}]
playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.6 1.3
