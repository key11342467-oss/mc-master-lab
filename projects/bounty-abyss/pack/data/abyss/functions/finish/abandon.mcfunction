function abyss:finish/bank
title @s times 5 40 10
title @s title [{"text":"已离开深渊","color":"gray","bold":true}]
title @s subtitle [{"text":"已获得的印记会保留。","color":"gray"}]
function abyss:finish/summary
scoreboard players set #st_mode ab_stele 3
function abyss:stele/carve
function abyss:run/cleanup
function abyss:stele/notify
