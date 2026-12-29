execute at @e[type=minecraft:marker,tag=ab_p3_stele2,limit=1] run particle minecraft:large_smoke ~ ~0.3 ~ 1.4 0.2 1.4 0.02 30 normal
execute at @e[type=minecraft:marker,tag=ab_p3_stele2,limit=1] run playsound minecraft:block.anvil.land master @a ~ ~ ~ 0.8 0.7
execute at @e[type=minecraft:marker,tag=ab_p3_stele2,limit=1] as @a[tag=ab_owner,distance=..3] run damage @s 6 minecraft:generic
kill @e[type=minecraft:marker,tag=ab_p3_stele2]
