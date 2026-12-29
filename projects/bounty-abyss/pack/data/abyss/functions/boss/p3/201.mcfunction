scoreboard players set #run ab_bphase 2
title @s times 5 40 10
title @s subtitle [{"text":"第三阶段 · 圣咏","color":"gold"}]
tellraw @s [{"text":"[首领三阶段] ","color":"red","bold":true},{"text":"厅中的铜环一齐发亮，四面的烛火矮了半截。","color":"gold"}]
playsound minecraft:entity.blaze.ambient master @s ~ ~ ~ 0.8 0.9
execute if score #run ab_relic18 matches 1 run effect give @s minecraft:speed 8 0 true
execute if score #run ab_relic18 matches 1 run effect give @s minecraft:absorption 8 0 true
