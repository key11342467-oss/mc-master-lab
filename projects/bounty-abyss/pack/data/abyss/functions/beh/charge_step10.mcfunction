execute as @e[tag=ab_enemy,tag=beh_charging] at @s facing entity @a[tag=ab_owner,limit=1] eyes run tp @s ^ ^ ^0.6
execute as @e[tag=ab_enemy,tag=beh_charging] at @s as @a[tag=ab_owner,distance=..2.5] run damage @s 5 minecraft:generic
tag @e[tag=ab_enemy,tag=beh_charging] remove beh_charging
