# 震荡波 normal strike: 10 damage / 5 blocks (non-elite, non-boss)
execute at @s as @e[tag=ab_enemy,distance=..5,tag=!ab_elite,tag=!ab_boss] run damage @s 10 minecraft:player_attack by @a[tag=ab_owner,limit=1]
execute if entity @e[tag=ab_enemy,distance=..5,tag=!ab_elite,tag=!ab_boss] run playsound bounty_abyss:sfx_hit master @s ~ ~ ~ 0.55 1.0
