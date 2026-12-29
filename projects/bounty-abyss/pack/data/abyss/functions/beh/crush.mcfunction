execute at @s as @a[tag=ab_owner,distance=..2.5] run damage @s 6 minecraft:generic
execute at @s as @a[tag=ab_owner,distance=..2.5] run tp @s ^ ^ ^2
title @s actionbar {"text":"猛击","color":"red","bold":true}
playsound minecraft:entity.player.attack.knockback master @a ~ ~ ~ 0.8 1.0
