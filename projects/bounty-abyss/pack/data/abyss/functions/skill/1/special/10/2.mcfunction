# 震荡波 champion strike: 10 damage / 2 blocks (elite and boss)
execute at @s as @e[tag=ab_enemy,distance=..2,tag=ab_elite] run damage @s 10 minecraft:player_attack by @a[tag=ab_owner,limit=1]
execute at @s as @e[tag=ab_enemy,distance=..2,tag=ab_boss] run damage @s 10 minecraft:player_attack by @a[tag=ab_owner,limit=1]
