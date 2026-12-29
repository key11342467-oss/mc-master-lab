kill @e[type=minecraft:marker,tag=ab_p3_stele2]
execute at @e[tag=ab_boss,limit=1] run summon minecraft:marker ~-7 252 ~ {Tags:["ab_p3warn","ab_p3_stele","ab_p3_stele2"]}
execute at @e[type=minecraft:marker,tag=ab_p3_stele2,limit=1] run particle minecraft:large_smoke ~ ~0.2 ~ 1.5 0.1 1.5 0.01 25 normal
execute at @e[type=minecraft:marker,tag=ab_p3_stele2,limit=1] run playsound minecraft:block.stone.break master @a ~ ~ ~ 0.6 0.6
schedule function abyss:boss/p3/301/stele_hit_2 30t
