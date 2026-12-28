# 震荡波 champion strike: 11 damage / 3 blocks (elite and boss)
execute at @s as @e[tag=ab_enemy,distance=..3,tag=ab_elite] run damage @s 11 minecraft:player_attack by @a[tag=ab_owner,limit=1]
execute at @s as @e[tag=ab_enemy,distance=..3,tag=ab_boss] run damage @s 11 minecraft:player_attack by @a[tag=ab_owner,limit=1]
execute if entity @e[tag=ab_enemy,distance=..3,tag=ab_elite] run playsound bounty_abyss:sfx_hit master @s ~ ~ ~ 0.55 1.0
execute if entity @e[tag=ab_enemy,distance=..3,tag=ab_boss] run playsound bounty_abyss:sfx_hit master @s ~ ~ ~ 0.55 1.0
