# C3-3 猎印：挂印/刷新（#mk ab_tmp = 秒数，同一目标取较长者）；实体 tag + 分数 ab_mark
scoreboard players add @s ab_mark 0
execute if score @s ab_mark < #mk ab_tmp run scoreboard players operation @s ab_mark = #mk ab_tmp
tag @s add ab_mark
