# /trigger ab_read 入口：1..12 读指定碑；13 读最近的碑（碑林提示按钮用 13）
execute if score @s ab_read matches 1 run function abyss:stele/read/1
execute if score @s ab_read matches 2 run function abyss:stele/read/2
execute if score @s ab_read matches 3 run function abyss:stele/read/3
execute if score @s ab_read matches 4 run function abyss:stele/read/4
execute if score @s ab_read matches 5 run function abyss:stele/read/5
execute if score @s ab_read matches 6 run function abyss:stele/read/6
execute if score @s ab_read matches 7 run function abyss:stele/read/7
execute if score @s ab_read matches 8 run function abyss:stele/read/8
execute if score @s ab_read matches 9 run function abyss:stele/read/9
execute if score @s ab_read matches 10 run function abyss:stele/read/10
execute if score @s ab_read matches 11 run function abyss:stele/read/11
execute if score @s ab_read matches 12 run function abyss:stele/read/12
execute if score @s ab_read matches 13 run function abyss:stele/read_newest
execute unless score @s ab_read matches 1..13 run tellraw @s [{"text":"碑的编号是 1 到 12；13 是最近的碑。","color":"yellow"}]
