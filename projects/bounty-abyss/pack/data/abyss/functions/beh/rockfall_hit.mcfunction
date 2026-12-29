execute at @e[type=minecraft:marker,tag=ab_beh_rockfall,limit=1] run particle minecraft:smoke ~ ~0.3 ~ 1.2 0.2 1.2 0.02 30 normal
execute at @e[type=minecraft:marker,tag=ab_beh_rockfall,limit=1] run playsound minecraft:block.stone.break master @a ~ ~ ~ 0.9 0.5
execute at @e[type=minecraft:marker,tag=ab_beh_rockfall,limit=1] as @a[tag=ab_owner,distance=..2] run damage @s 3 minecraft:generic
kill @e[type=minecraft:marker,tag=ab_beh_rockfall]
