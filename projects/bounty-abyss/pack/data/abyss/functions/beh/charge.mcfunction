tag @s add beh_charging
execute at @s run particle minecraft:enchanted_hit ~ ~1 ~ 0.4 0.3 0.4 0.05 12 normal
playsound minecraft:entity.ravager.roar master @a ~ ~ ~ 0.6 1.2
title @s actionbar {"text":"精英冲锋","color":"red","bold":true}
schedule function abyss:beh/charge_step1 2t
