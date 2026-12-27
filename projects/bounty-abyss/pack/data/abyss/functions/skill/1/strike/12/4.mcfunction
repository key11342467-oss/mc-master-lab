# 震荡波 normal strike: 12 damage / 4 blocks (non-elite, non-boss)
execute at @s as @e[tag=ab_enemy,distance=..4,tag=!ab_elite,tag=!ab_boss] run damage @s 12 minecraft:player_attack by @a[tag=ab_owner,limit=1]
