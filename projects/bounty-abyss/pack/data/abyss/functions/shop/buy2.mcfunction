execute unless entity @s[tag=ab_owner] run tellraw @s [{"text":"你不在悬赏中。","color":"gray"}]
execute if entity @s[tag=ab_owner] unless score #run ab_phase matches 5 run tellraw @s [{"text":"现在不在商店中。","color":"gray"}]
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 5 if score #run ab_bought2 matches 1 run tellraw @s [{"text":"秘卷残页已经售出了。","color":"yellow"}]
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 5 if score #run ab_bought2 matches 0 if score @s ab_gold matches ..11 run tellraw @s [{"text":"金币不足，秘卷残页需要 12 金。","color":"yellow"}]
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 5 if score #run ab_bought2 matches 0 if score @s ab_gold matches 12.. run function abyss:shop/buy2_do
