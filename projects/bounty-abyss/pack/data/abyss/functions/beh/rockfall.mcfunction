execute at @a[tag=ab_owner,limit=1] run summon minecraft:marker ~ ~ ~ {Tags:["ab_beh_warn","ab_beh_rockfall"]}
execute at @e[type=minecraft:marker,tag=ab_beh_rockfall,limit=1] run particle minecraft:smoke ~ ~0.2 ~ 1.0 0.1 1.0 0.01 20 normal
execute at @e[type=minecraft:marker,tag=ab_beh_rockfall,limit=1] run playsound minecraft:block.stone.break master @a ~ ~ ~ 0.7 0.7
schedule function abyss:beh/rockfall_hit 20t
