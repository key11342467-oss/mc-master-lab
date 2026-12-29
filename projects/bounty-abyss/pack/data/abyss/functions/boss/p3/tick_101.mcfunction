execute as @e[type=minecraft:marker,tag=ab_p3_rock] at @s run particle minecraft:smoke ~ ~0.2 ~ 0.9 0.1 0.9 0.01 3 normal
execute if score #run ab_beat matches 100 run function abyss:boss/p3/101/rock_warn
execute if score #run ab_beat matches 200 run function abyss:boss/p3/101/rock_warn
execute if score #run ab_beat matches 300 run function abyss:boss/p3/101/rock_warn
execute if score #run ab_beat matches 400 run function abyss:boss/p3/101/rock_warn
execute if score #run ab_beat matches 500 run function abyss:boss/p3/101/rock_warn
execute if score #run ab_beat matches 0 run function abyss:boss/p3/101/rock_warn
execute if score #run ab_beat matches 200 run function abyss:boss/p3/101/add
execute if score #run ab_beat matches 400 run function abyss:boss/p3/101/add
execute if score #run ab_beat matches 0 run function abyss:boss/p3/101/add
