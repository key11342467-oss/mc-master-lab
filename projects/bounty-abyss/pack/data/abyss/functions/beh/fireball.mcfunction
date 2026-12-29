execute at @a[tag=ab_owner,limit=1] run summon minecraft:marker ~ ~ ~ {Tags:["ab_beh_warn","ab_beh_fireball"]}
execute at @e[type=minecraft:marker,tag=ab_beh_fireball,limit=1] run particle minecraft:flame ~ ~0.2 ~ 1.0 0.1 1.0 0.01 20 normal
execute at @e[type=minecraft:marker,tag=ab_beh_fireball,limit=1] run playsound minecraft:entity.blaze.shoot master @a ~ ~ ~ 0.7 0.7
schedule function abyss:beh/fireball_hit 20t
