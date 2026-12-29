execute if entity @s[tag=ab_owner] if score #run ab_phase matches 5 if score #run ab_bought2 matches 1 run tellraw @s [{"text":"秘卷残页已经售出了。","color":"yellow"}]
scoreboard players set #cost ab_tmp 12
execute if score #run ab_contract matches 6 run scoreboard players set #cost ab_tmp 18
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 5 if score #run ab_bought2 matches 0 if score @s ab_gold < #cost ab_tmp run tellraw @s [{"text":"金币不足，秘卷残页需要 ","color":"yellow"},{"score":{"name":"#cost","objective":"ab_tmp"}},{"text":" 金。","color":"yellow"}]
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 5 if score #run ab_bought2 matches 0 if score @s ab_gold >= #cost ab_tmp run function abyss:shop/buy2_do
