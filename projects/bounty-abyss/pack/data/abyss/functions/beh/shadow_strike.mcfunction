tag @s add beh_done_shadow_strike
tag @s add beh_done
execute at @a[tag=ab_owner,limit=1] run tp @s ^1.5 ^ ^-4
effect give @s minecraft:speed 2 0 true
execute at @s run particle minecraft:soul ~ ~1 ~ 0.3 0.3 0.3 0.05 10 normal
playsound minecraft:entity.enderman.teleport master @a ~ ~ ~ 0.6 1.1
