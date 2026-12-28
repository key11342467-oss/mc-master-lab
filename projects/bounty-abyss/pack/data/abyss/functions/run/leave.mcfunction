execute unless entity @s[tag=ab_owner] run tellraw @s [{"text":"你不在悬赏中。","color":"gray"}]
execute if entity @s[tag=ab_owner] unless score #run ab_phase matches 5 run tellraw @s [{"text":"现在不在商店中。","color":"gray"}]
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 5 run function abyss:shop/leave
