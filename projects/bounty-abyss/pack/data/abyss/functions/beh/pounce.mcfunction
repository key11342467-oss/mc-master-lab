tag @s add beh_pouncing
execute at @s facing entity @a[tag=ab_owner,limit=1] eyes run tp @s ^ ^ ^3
execute at @s as @a[tag=ab_owner,distance=..2.5] run damage @s 3 minecraft:generic
schedule function abyss:beh/pounce2 10t
