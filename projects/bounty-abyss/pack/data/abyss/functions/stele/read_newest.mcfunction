# 读最近的碑：按 #run ab_last_stele 分派到 read/{K}
execute if score #run ab_last_stele matches 1 run function abyss:stele/read/1
execute if score #run ab_last_stele matches 2 run function abyss:stele/read/2
execute if score #run ab_last_stele matches 3 run function abyss:stele/read/3
execute if score #run ab_last_stele matches 4 run function abyss:stele/read/4
execute if score #run ab_last_stele matches 5 run function abyss:stele/read/5
execute if score #run ab_last_stele matches 6 run function abyss:stele/read/6
execute if score #run ab_last_stele matches 7 run function abyss:stele/read/7
execute if score #run ab_last_stele matches 8 run function abyss:stele/read/8
execute if score #run ab_last_stele matches 9 run function abyss:stele/read/9
execute if score #run ab_last_stele matches 10 run function abyss:stele/read/10
execute if score #run ab_last_stele matches 11 run function abyss:stele/read/11
execute if score #run ab_last_stele matches 12 run function abyss:stele/read/12
execute unless score #run ab_last_stele matches 1..12 run tellraw @s [{"text":"碑林里还没有碑。","color":"gray"}]
