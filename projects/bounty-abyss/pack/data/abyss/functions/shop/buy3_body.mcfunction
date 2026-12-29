execute if entity @s[tag=ab_owner] if score #run ab_phase matches 5 if score #run ab_bought3 matches 1 run tellraw @s [{"text":"疗伤药膏已经售出了。","color":"yellow"}]
scoreboard players set #cost ab_tmp 10
execute if score #run ab_contract matches 6 run scoreboard players set #cost ab_tmp 15
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 5 if score #run ab_bought3 matches 0 if score @s ab_gold < #cost ab_tmp run tellraw @s [{"text":"金币不足，疗伤药膏需要 ","color":"yellow"},{"score":{"name":"#cost","objective":"ab_tmp"}},{"text":" 金。","color":"yellow"}]
execute if entity @s[tag=ab_owner] if score #run ab_phase matches 5 if score #run ab_bought3 matches 0 if score @s ab_gold >= #cost ab_tmp run function abyss:shop/buy3_do
