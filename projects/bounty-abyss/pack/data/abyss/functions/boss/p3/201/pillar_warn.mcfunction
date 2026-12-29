kill @e[type=minecraft:marker,tag=ab_p3_pillar]
execute at @e[tag=ab_boss,limit=1] run summon minecraft:marker ~5 252 ~5 {Tags:["ab_p3warn","ab_p3_pillar"]}
execute at @e[tag=ab_boss,limit=1] run summon minecraft:marker ~5 252 ~-5 {Tags:["ab_p3warn","ab_p3_pillar"]}
execute at @e[tag=ab_boss,limit=1] run summon minecraft:marker ~-5 252 ~5 {Tags:["ab_p3warn","ab_p3_pillar"]}
execute at @e[tag=ab_boss,limit=1] run summon minecraft:marker ~-5 252 ~-5 {Tags:["ab_p3warn","ab_p3_pillar"]}
execute as @e[type=minecraft:marker,tag=ab_p3_pillar] at @s run particle minecraft:flame ~ ~0.2 ~ 1.6 0.1 1.6 0.01 20 normal
execute as @e[type=minecraft:marker,tag=ab_p3_pillar] at @s run playsound minecraft:block.fire.ambient master @a ~ ~ ~ 0.8 0.8
schedule function abyss:boss/p3/201/pillar_hit 24t
