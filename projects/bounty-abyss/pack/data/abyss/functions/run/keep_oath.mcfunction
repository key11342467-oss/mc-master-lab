scoreboard players set #run ab_lv15_act 1
execute if score #run ab_lv43 matches 2 run effect give @s minecraft:resistance 6 0 true
execute if score #run ab_lv43 matches 1 run effect give @s minecraft:resistance 4 0 true
execute at @s run particle minecraft:totem_of_undying ~ ~1 ~ 0.4 0.6 0.4 0.1 24 normal
title @s actionbar [{"text":"守约","color":"gold","bold":true},{"text":"  抗性提升 I","color":"yellow"}]
