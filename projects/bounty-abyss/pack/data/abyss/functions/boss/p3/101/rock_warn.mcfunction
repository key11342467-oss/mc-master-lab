kill @e[type=minecraft:marker,tag=ab_p3_rock]
execute at @a[tag=ab_owner,limit=1] run summon minecraft:marker ~ ~ ~ {Tags:["ab_p3warn","ab_p3_rock"]}
execute at @e[type=minecraft:marker,tag=ab_p3_rock,limit=1] run particle minecraft:smoke ~ ~0.2 ~ 1.0 0.1 1.0 0.01 20 normal
execute at @e[type=minecraft:marker,tag=ab_p3_rock,limit=1] run playsound minecraft:block.stone.break master @a ~ ~ ~ 0.7 0.7
schedule function abyss:boss/p3/101/rock_hit 20t
