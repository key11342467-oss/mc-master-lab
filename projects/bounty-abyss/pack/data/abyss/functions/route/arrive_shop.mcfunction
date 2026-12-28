function abyss:draft/clear_offers
scoreboard players set #run ab_phase 5
scoreboard players set #run ab_bought1 0
scoreboard players set #run ab_bought2 0
scoreboard players set #run ab_bought3 0
function abyss:shop/show
title @s times 5 40 10
title @s title [{"text":"流浪商人","color":"aqua","bold":true}]
title @s subtitle [{"text":"用金币换取力量","color":"gray"}]
playsound minecraft:entity.villager.ambient master @s ~ ~ ~ 0.7 1.0
