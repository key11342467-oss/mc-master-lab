scoreboard players set #run ab_contract_act 1
effect give @s minecraft:instant_health 1 1 true
execute at @s run particle minecraft:totem_of_undying ~ ~1 ~ 0.4 0.6 0.4 0.1 48 normal
playsound minecraft:item.totem.use master @s ~ ~ ~ 0.8 1.1
title @s actionbar [{"text":"契约·复苏","color":"gold","bold":true},{"text":"  回复 8 生命","color":"yellow"}]
