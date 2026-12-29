execute as @e[tag=ab_enemy,tag=beh_pouncing] at @s facing entity @a[tag=ab_owner,limit=1] eyes run tp @s ^ ^ ^3
execute as @e[tag=ab_enemy,tag=beh_pouncing] at @s as @a[tag=ab_owner,distance=..2.5] run damage @s 3 minecraft:generic
tag @e[tag=ab_enemy,tag=beh_pouncing] remove beh_pouncing
