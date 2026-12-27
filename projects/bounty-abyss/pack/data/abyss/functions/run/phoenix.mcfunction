scoreboard players set #run ab_phx 1
effect give @s minecraft:instant_health 1 1 true
effect give @s minecraft:absorption 6 1 true
effect give @s minecraft:resistance 3 0 true
execute at @s run particle minecraft:totem_of_undying ~ ~1 ~ 0.4 0.6 0.4 0.1 60 normal
playsound minecraft:item.totem.use master @s ~ ~ ~ 0.9 1.0
title @s actionbar [{"text":"不死鸟之羽燃起！","color":"gold","bold":true},{"text":"  回复 8 生命 · 吸收 II 6 秒 · 抗性 I 3 秒","color":"yellow"}]
