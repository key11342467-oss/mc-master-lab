execute at @s as @a[tag=ab_owner,distance=..4] run damage @s 2 minecraft:generic
execute at @s run particle minecraft:crit ~ ~1 ~ 0.3 0.3 0.3 0.05 10 normal
playsound minecraft:enchant.thorns.hit master @a ~ ~ ~ 0.6 1.0
scoreboard players operation @s ab_ehp_prev = @s ab_ehp
