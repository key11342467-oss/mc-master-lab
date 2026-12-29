tag @s add beh_blink_2
tag @s add beh_done
execute at @a[tag=ab_owner,limit=1] run tp @s ^ ^ ^-4
effect give @s minecraft:speed 2 0 true
execute at @s run particle minecraft:witch ~ ~1 ~ 0.3 0.3 0.3 0.05 12 normal
playsound minecraft:entity.enderman.teleport master @a ~ ~ ~ 0.6 1.1
