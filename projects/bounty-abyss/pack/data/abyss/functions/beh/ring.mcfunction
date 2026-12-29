execute at @s run summon minecraft:marker ~ ~ ~ {Tags:["ab_beh_warn","ab_beh_ring"]}
execute at @e[type=minecraft:marker,tag=ab_beh_ring,limit=1] run particle minecraft:crit ~ ~0.2 ~ 1.0 0.1 1.0 0.01 20 normal
execute at @e[type=minecraft:marker,tag=ab_beh_ring,limit=1] run playsound minecraft:block.bell.use master @a ~ ~ ~ 0.7 0.7
schedule function abyss:beh/ring_hit 24t
