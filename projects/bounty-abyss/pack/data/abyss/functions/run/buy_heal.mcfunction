execute unless entity @s[tag=ab_owner] run tellraw @s [{"text":"你不在悬赏中。","color":"gray"}]
execute if entity @s[tag=ab_owner] unless score #run ab_phase matches 2 run tellraw @s [{"text":"只能在挑选秘卷时治疗。","color":"yellow"}]
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 unless score #run ab_dmode matches 2 run tellraw @s [{"text":"休整只在首领战后的秘卷奖励中出现。","color":"yellow"}]
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #run ab_dmode matches 2 if score #run ab_heal_used matches 1.. run tellraw @s [{"text":"本幕休整已经使用过了。","color":"yellow"}]
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #run ab_dmode matches 2 if score #run ab_heal_used matches 0 if score @s ab_gold matches ..19 run tellraw @s [{"text":"金币不足，治疗需要 20 金。","color":"yellow"}]
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 2 if score #run ab_dmode matches 2 if score #run ab_heal_used matches 0 if score @s ab_gold matches 20.. run function abyss:run/buy_heal_do
