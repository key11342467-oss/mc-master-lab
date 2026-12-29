execute at @e[type=minecraft:marker,tag=ab_beh_ring,limit=1] run particle minecraft:crit ~ ~0.3 ~ 1.2 0.2 1.2 0.02 30 normal
execute at @e[type=minecraft:marker,tag=ab_beh_ring,limit=1] run playsound minecraft:block.bell.use master @a ~ ~ ~ 0.9 0.5
execute at @e[type=minecraft:marker,tag=ab_beh_ring,limit=1] as @a[tag=ab_owner,distance=..4] run damage @s 3 minecraft:generic
execute at @e[type=minecraft:marker,tag=ab_beh_ring,limit=1] run effect give @a[tag=ab_owner,distance=..4] minecraft:slowness 2 0 true
kill @e[type=minecraft:marker,tag=ab_beh_ring]
