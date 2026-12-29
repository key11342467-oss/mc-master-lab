execute if entity @s[tag=beh_heal_aura_2] unless entity @s[tag=beh_heal_aura_3] run tag @s add beh_heal_aura_3
execute if entity @s[tag=beh_heal_aura_1] unless entity @s[tag=beh_heal_aura_2] run tag @s add beh_heal_aura_2
execute unless entity @s[tag=beh_heal_aura_1] run tag @s add beh_heal_aura_1
execute at @s run effect give @e[tag=ab_enemy,distance=..4] minecraft:instant_health 1 0 true
execute at @s run particle minecraft:heart ~ ~1 ~ 0.4 0.3 0.4 0.02 10 normal
