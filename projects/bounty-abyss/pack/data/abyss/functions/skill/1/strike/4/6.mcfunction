# 震荡波 normal strike: 4 damage / 6 blocks (non-elite, non-boss)
execute at @s as @e[tag=ab_enemy,distance=..6,tag=!ab_elite,tag=!ab_boss] run damage @s 4 minecraft:player_attack by @a[tag=ab_owner,limit=1]
