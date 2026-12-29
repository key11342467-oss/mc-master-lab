execute store result score #t1 ab_tmp if entity @e[tag=ab_enemy,distance=..8]
execute if score #t1 ab_tmp matches 2.. at @s run effect give @e[tag=ab_enemy,distance=..8] minecraft:speed 3 0 true
execute if score #t1 ab_tmp matches 2.. at @s run particle minecraft:cloud ~ ~1 ~ 0.5 0.2 0.5 0.02 8 normal
