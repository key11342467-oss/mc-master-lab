title @s times 5 40 10
title @s title [{"text":"前路已开","color":"gold","bold":true}]
execute if score #run ab_next matches 0 run title @s subtitle [{"text":"→ 营地","color":"gray"}]
execute if score #run ab_next matches 1 run title @s subtitle [{"text":"→ 入口大厅","color":"gray"}]
execute if score #run ab_next matches 2 run title @s subtitle [{"text":"→ 战斗房","color":"gold"}]
execute if score #run ab_next matches 3 run title @s subtitle [{"text":"→ 战斗房 · 深处","color":"gold"}]
execute if score #run ab_next matches 4 run title @s subtitle [{"text":"→ 精英伏击","color":"red"}]
execute if score #run ab_next matches 5 run title @s subtitle [{"text":"→ 余烬营地","color":"green"}]
execute if score #run ab_next matches 6 run title @s subtitle [{"text":"→ 奇遇","color":"light_purple"}]
execute if score #run ab_next matches 7 run title @s subtitle [{"text":"→ 流浪商人","color":"aqua"}]
execute if score #run ab_next matches 8 run title @s subtitle [{"text":"→ 岔路大厅","color":"gold"}]
execute if score #run ab_next matches 9 run title @s subtitle [{"text":"→ 首领王座","color":"red"}]
tellraw @s [{"text":"[深渊] ","color":"gold","bold":true},{"text":"走向任意一道铁栅门，前往下一间房。","color":"yellow"}]
playsound minecraft:block.iron_door.open master @s ~ ~ ~ 0.7 1.0
