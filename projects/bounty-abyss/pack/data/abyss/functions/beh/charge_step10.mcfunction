execute as @e[tag=ab_enemy,tag=beh_charging] at @s facing entity @a[tag=ab_owner,limit=1] run tp @s ^ ^ ^0.6
execute as @e[tag=ab_enemy,tag=beh_charging] at @s run damage @a[tag=ab_owner,distance=..2.5] 5 minecraft:generic
tag @e[tag=ab_enemy,tag=beh_charging] remove beh_charging
