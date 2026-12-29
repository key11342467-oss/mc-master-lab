execute unless entity @s[tag=ab_owner] run tellraw @s [{"text":"你不在悬赏中。","color":"gray"}]
execute if entity @s[tag=ab_owner] unless score #run ab_phase matches 5 run tellraw @s [{"text":"现在不在商店中。","color":"gray"}]
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 5 if score #run ab_bought1 matches 1 run tellraw @s [{"text":"遗物盲盒已经售出了。","color":"yellow"}]
scoreboard players set #t2 ab_tmp 1
execute if score #run ab_relic1 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if score #run ab_relic2 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if score #run ab_relic3 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if score #run ab_relic4 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if score #run ab_relic5 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if score #run ab_relic6 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if score #run ab_relic7 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if score #run ab_relic8 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if score #run ab_relic9 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if score #run ab_relic10 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if score #run ab_relic11 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if score #run ab_relic12 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if score #run ab_relic13 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if score #run ab_relic14 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if score #run ab_relic15 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if score #run ab_relic16 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if score #run ab_relic17 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if score #run ab_relic18 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if score #run ab_relic19 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if score #run ab_relic20 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 5 if score #run ab_bought1 matches 0 if score #t2 ab_tmp matches 1 run tellraw @s [{"text":"遗物已集齐，商人没有可卖的遗物了。","color":"gray"}]
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 5 if score #run ab_bought1 matches 0 if score #t2 ab_tmp matches 0 if score @s ab_gold matches ..17 run tellraw @s [{"text":"金币不足，遗物盲盒需要 18 金。","color":"yellow"}]
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 5 if score #run ab_bought1 matches 0 if score #t2 ab_tmp matches 0 if score @s ab_gold matches 18.. run function abyss:shop/buy1_do
