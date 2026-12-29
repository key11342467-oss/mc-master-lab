execute as @e[type=minecraft:marker,tag=ab_p3_stele] at @s run particle minecraft:large_smoke ~ ~0.2 ~ 1.5 0.1 1.5 0.01 3 normal
execute if score #run ab_beat matches 120 run function abyss:boss/p3/301/stele_cast
execute if score #run ab_beat matches 240 run function abyss:boss/p3/301/stele_cast
execute if score #run ab_beat matches 360 run function abyss:boss/p3/301/stele_cast
execute if score #run ab_beat matches 480 run function abyss:boss/p3/301/stele_cast
execute if score #run ab_beat matches 0 run function abyss:boss/p3/301/stele_cast
execute if score #run ab_beat matches 200 run function abyss:boss/p3/301/add
execute if score #run ab_beat matches 400 run function abyss:boss/p3/301/add
execute if score #run ab_beat matches 0 run function abyss:boss/p3/301/add
