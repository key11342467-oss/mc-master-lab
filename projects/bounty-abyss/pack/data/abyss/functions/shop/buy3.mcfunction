execute unless entity @s[tag=ab_owner] run tellraw @s [{"text":"你不在悬赏中。","color":"gray"}]
execute if entity @s[tag=ab_owner] unless score #run ab_phase matches 5 run tellraw @s [{"text":"现在不在商店中。","color":"gray"}]
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 5 if score #run ab_bought3 matches 1 run tellraw @s [{"text":"疗伤药膏已经售出了。","color":"yellow"}]
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 5 if score #run ab_bought3 matches 0 if score @s ab_gold matches ..9 run tellraw @s [{"text":"金币不足，疗伤药膏需要 10 金。","color":"yellow"}]
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 5 if score #run ab_bought3 matches 0 if score @s ab_gold matches 10.. run function abyss:shop/buy3_do
