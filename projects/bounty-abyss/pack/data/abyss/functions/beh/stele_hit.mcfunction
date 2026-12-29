execute at @e[type=minecraft:marker,tag=ab_beh_stele,limit=1] run particle minecraft:large_smoke ~ ~0.3 ~ 1.2 0.2 1.2 0.02 30 normal
execute at @e[type=minecraft:marker,tag=ab_beh_stele,limit=1] run playsound minecraft:block.anvil.land master @a ~ ~ ~ 0.9 0.5
execute at @e[type=minecraft:marker,tag=ab_beh_stele,limit=1] as @a[tag=ab_owner,distance=..2.5] run damage @s 4 minecraft:generic
kill @e[type=minecraft:marker,tag=ab_beh_stele]
