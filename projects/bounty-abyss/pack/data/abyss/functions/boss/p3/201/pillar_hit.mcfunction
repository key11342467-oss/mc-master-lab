execute as @e[type=minecraft:marker,tag=ab_p3_pillar] at @s run particle minecraft:flame ~ ~0.3 ~ 1.4 0.2 1.4 0.02 30 normal
execute as @e[type=minecraft:marker,tag=ab_p3_pillar] at @s run playsound minecraft:entity.generic.explode master @a ~ ~ ~ 0.8 1.1
execute as @e[type=minecraft:marker,tag=ab_p3_pillar] at @s run damage @a[tag=ab_owner,distance=..3] 5 minecraft:generic
kill @e[type=minecraft:marker,tag=ab_p3_pillar]
