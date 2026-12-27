execute unless entity @s[tag=ab_owner] run tellraw @s [{"text":"你当前不在悬赏中，无法查看构筑。","color":"gray"}]
execute if entity @s[tag=ab_owner] run function abyss:run/deck_show
