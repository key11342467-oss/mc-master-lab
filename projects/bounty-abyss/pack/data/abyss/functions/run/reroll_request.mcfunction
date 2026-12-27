execute unless entity @s[tag=ab_owner] run tellraw @s [{"text":"你不在悬赏中。","color":"gray"}]
execute if entity @s[tag=ab_owner] unless score #run ab_phase matches 2 run tellraw @s [{"text":"现在没有在选择秘卷，无法重抽。","color":"gray"}]
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #run ab_dmode matches 0 run tellraw @s [{"text":"起始秘卷固定，不可重抽；之后每波都可以重抽。","color":"yellow"}]
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #run ab_dmode matches 1.. if score @s ab_gold matches ..4 run tellraw @s [{"text":"金币不足，重抽需要 5 金。","color":"yellow"}]
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #run ab_dmode matches 1.. if score @s ab_gold matches 5.. run function abyss:run/reroll_do
