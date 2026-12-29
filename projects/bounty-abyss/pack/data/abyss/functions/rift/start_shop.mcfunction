scoreboard players set #run ab_rift1 0
scoreboard players set #run ab_rift2 0
scoreboard players set #run ab_rift_gate 0
scoreboard players set #run ab_rift_on 0
scoreboard players set #run ab_rift_on 1
function abyss:draft/clear_offers
scoreboard players set #run ab_phase 5
scoreboard players set #run ab_bought1 0
scoreboard players set #run ab_bought2 0
scoreboard players set #run ab_bought3 0
function abyss:shop/show
title @s times 5 40 10
title @s title [{"text":"裂缝回廊","color":"light_purple","bold":true}]
title @s subtitle [{"text":"流浪商人停在另一条路上","color":"gray"}]
playsound minecraft:entity.villager.ambient master @s ~ ~ ~ 0.7 1.0
