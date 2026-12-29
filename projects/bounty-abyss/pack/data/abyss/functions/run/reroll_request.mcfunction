scoreboard players set #t1 ab_tmp 5
execute if score #run ab_daily_on matches 1 if score #run ab_daily_n matches 3 run scoreboard players add #t1 ab_tmp 2
execute if score #run ab_relic7 matches 1 run scoreboard players remove #t1 ab_tmp 2
execute if score #t1 ab_tmp matches ..0 run scoreboard players set #t1 ab_tmp 0
scoreboard players set #t2 ab_tmp 0
execute if entity @s[tag=ab_unlock_4] if score #run ab_free_reroll matches 1 run scoreboard players set #t2 ab_tmp 1
execute unless entity @s[tag=ab_owner] run tellraw @s [{"text":"你不在悬赏中。","color":"gray"}]
execute if entity @s[tag=ab_owner] unless score #run ab_phase matches 2 run tellraw @s [{"text":"现在没有在选择秘卷，无法重抽。","color":"gray"}]
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #run ab_dmode matches 0 run tellraw @s [{"text":"起始秘卷固定，不可重抽；之后每波都可以重抽。","color":"yellow"}]
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #run ab_dmode matches 1.. if score #t2 ab_tmp matches 1 run function abyss:run/reroll_free
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #run ab_dmode matches 1.. if score #t2 ab_tmp matches 0 if score @s ab_gold < #t1 ab_tmp run tellraw @s [{"text":"金币不足，重抽需要 ","color":"yellow"},{"score":{"name":"#t1","objective":"ab_tmp"}},{"text":" 金。","color":"yellow"}]
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #run ab_dmode matches 1.. if score #t2 ab_tmp matches 0 if score @s ab_gold >= #t1 ab_tmp run function abyss:run/reroll_do
