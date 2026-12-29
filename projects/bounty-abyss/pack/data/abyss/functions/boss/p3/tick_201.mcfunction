execute as @e[type=minecraft:marker,tag=ab_p3_pillar] at @s run particle minecraft:flame ~ ~0.2 ~ 1.6 0.1 1.6 0.01 3 normal
execute if score #run ab_beat matches 100 run function abyss:boss/p3/201/pillar_warn
execute if score #run ab_beat matches 100 in minecraft:overworld run effect give @e[tag=ab_boss,limit=1] minecraft:speed 4 0 true
execute if score #run ab_beat matches 200 run function abyss:boss/p3/201/pillar_warn
execute if score #run ab_beat matches 200 in minecraft:overworld run effect give @e[tag=ab_boss,limit=1] minecraft:speed 4 0 true
execute if score #run ab_beat matches 300 run function abyss:boss/p3/201/pillar_warn
execute if score #run ab_beat matches 300 in minecraft:overworld run effect give @e[tag=ab_boss,limit=1] minecraft:speed 4 0 true
execute if score #run ab_beat matches 400 run function abyss:boss/p3/201/pillar_warn
execute if score #run ab_beat matches 400 in minecraft:overworld run effect give @e[tag=ab_boss,limit=1] minecraft:speed 4 0 true
execute if score #run ab_beat matches 500 run function abyss:boss/p3/201/pillar_warn
execute if score #run ab_beat matches 500 in minecraft:overworld run effect give @e[tag=ab_boss,limit=1] minecraft:speed 4 0 true
execute if score #run ab_beat matches 0 run function abyss:boss/p3/201/pillar_warn
execute if score #run ab_beat matches 0 in minecraft:overworld run effect give @e[tag=ab_boss,limit=1] minecraft:speed 4 0 true
execute if score #run ab_beat matches 200 run function abyss:boss/p3/201/add
execute if score #run ab_beat matches 400 run function abyss:boss/p3/201/add
execute if score #run ab_beat matches 0 run function abyss:boss/p3/201/add
