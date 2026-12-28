function abyss:finish/bank
title @s times 10 60 20
title @s title [{"text":"深渊吞没了你","color":"red","bold":true}]
title @s subtitle [{"text":"已得印记留了下来，下一次带着构筑回来。","color":"gray"}]
playsound minecraft:entity.wither.death master @s ~ ~ ~ 0.6 1.0
function abyss:finish/summary
scoreboard players set #st_mode ab_stele 2
function abyss:stele/carve
function abyss:run/cleanup
function abyss:stele/notify
