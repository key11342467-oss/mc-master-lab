execute if entity @s[tag=beh_leap_2] unless entity @s[tag=beh_leap_3] run tag @s add beh_leap_3
execute if entity @s[tag=beh_leap_1] unless entity @s[tag=beh_leap_2] run tag @s add beh_leap_2
execute unless entity @s[tag=beh_leap_1] run tag @s add beh_leap_1
execute at @s facing entity @a[tag=ab_owner,limit=1] eyes run tp @s ^ ^ ^3
execute at @s as @a[tag=ab_owner,distance=..2.5] run damage @s 3 minecraft:generic
execute at @s run particle minecraft:cloud ~ ~ ~ 0.3 0.1 0.3 0.02 8 normal
playsound minecraft:entity.fox.leap master @a ~ ~ ~ 0.7 1.0
