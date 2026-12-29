execute at @s if entity @a[tag=ab_owner,distance=..1.2] as @a[tag=ab_owner,distance=..1.2] run damage @s 3 minecraft:generic
execute at @s if entity @a[tag=ab_owner,distance=..1.2] run kill @s
execute at @s if entity @a[tag=ab_owner,distance=1.3..] facing entity @a[tag=ab_owner,limit=1] eyes run tp @s ^ ^ ^0.5
