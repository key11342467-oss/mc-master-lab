# executed as the owner; check a gate marker within 1.8 blocks of the player
execute at @s if entity @e[type=minecraft:marker,tag=ab_gate,distance=..1.8] run function abyss:room/travel
