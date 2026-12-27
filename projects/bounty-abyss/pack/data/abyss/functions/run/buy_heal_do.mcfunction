scoreboard players set #h ab_tmp 0
execute store result score #h ab_tmp run data get entity @s Health 1
execute if score #h ab_tmp >= #run ab_maxhp run tellraw @s [{"text":"生命已满，无需治疗。","color":"gray"}]
execute if score #h ab_tmp < #run ab_maxhp run scoreboard players remove @s ab_gold 20
execute if score #h ab_tmp < #run ab_maxhp run scoreboard players add #run ab_heal_used 1
execute if score #h ab_tmp < #run ab_maxhp run effect give @s minecraft:instant_health 1 1 true
execute if score #h ab_tmp < #run ab_maxhp run playsound minecraft:item.honey_bottle.drink master @s ~ ~ ~ 0.8 1.0
execute if score #h ab_tmp < #run ab_maxhp run tellraw @s [{"text":"花费 20 金币，回复 8 点生命（本幕休整已用）。","color":"green"}]
execute if score #h ab_tmp < #run ab_maxhp run function abyss:draft/show
