scoreboard players set #run ab_phase 2
execute if score #run ab_dmode matches 0 run function abyss:draft/fixed_start
execute if score #run ab_dmode matches 1.. run function abyss:draft/roll
function abyss:draft/show
execute if score #run ab_dmode matches 0 run title @s title [{"text":"悬赏深渊","color":"gold","bold":true}]
execute if score #run ab_dmode matches 0 run title @s subtitle [{"text":"选择一张起始秘卷","color":"gray"}]
execute if score #run ab_dmode matches 0 run title @s times 5 40 10
execute if score #run ab_dmode matches 2 run title @s title [{"text":"首领已陨落","color":"gold","bold":true}]
execute if score #run ab_dmode matches 2 run title @s subtitle [{"text":"从三张稀有以上的秘卷中抉择","color":"gray"}]
execute if score #run ab_dmode matches 2 run title @s times 5 40 10
