execute at @s run damage @a[tag=ab_owner,distance=..2.5] 4 minecraft:generic
execute at @s run particle minecraft:sweep_attack ~ ~1 ~ 1.5 0.2 1.5 0.02 16 normal
playsound minecraft:entity.player.attack.sweep master @a ~ ~ ~ 0.8 1.0
