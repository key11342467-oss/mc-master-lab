# C3-3 踏风（卡 34）：每次释放箭技后获得速度 I 2/3/4 秒（不含回风）
execute if score #run ab_lv34 matches 1 run effect give @s minecraft:speed 2 0 true
execute if score #run ab_lv34 matches 2 run effect give @s minecraft:speed 3 0 true
execute if score #run ab_lv34 matches 3 run effect give @s minecraft:speed 4 0 true
