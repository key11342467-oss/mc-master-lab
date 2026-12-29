execute at @s run summon minecraft:marker ~ ~ ~ {Tags:["ab_beh_warn","ab_beh_stomp"]}
execute at @e[type=minecraft:marker,tag=ab_beh_stomp,limit=1] run particle minecraft:smoke ~ ~0.2 ~ 1.0 0.1 1.0 0.01 20 normal
execute at @e[type=minecraft:marker,tag=ab_beh_stomp,limit=1] run playsound minecraft:entity.ravager.stunned master @a ~ ~ ~ 0.7 0.7
schedule function abyss:beh/stomp_hit 16t
