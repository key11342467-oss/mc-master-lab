execute at @e[type=minecraft:marker,tag=ab_beh_stomp,limit=1] run particle minecraft:smoke ~ ~0.3 ~ 1.2 0.2 1.2 0.02 30 normal
execute at @e[type=minecraft:marker,tag=ab_beh_stomp,limit=1] run playsound minecraft:entity.ravager.stunned master @a ~ ~ ~ 0.9 0.5
execute at @e[type=minecraft:marker,tag=ab_beh_stomp,limit=1] run damage @a[tag=ab_owner,distance=..3] 3 minecraft:generic
execute at @e[type=minecraft:marker,tag=ab_beh_stomp,limit=1] run effect give @a[tag=ab_owner,distance=..3] minecraft:slowness 2 0 true
kill @e[type=minecraft:marker,tag=ab_beh_stomp]
