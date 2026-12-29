scoreboard players set #cost ab_tmp 10
execute if score #run ab_contract matches 6 run scoreboard players set #cost ab_tmp 15
scoreboard players set #h ab_tmp 0
execute store result score #h ab_tmp run data get entity @s Health 1
execute if score #h ab_tmp >= #run ab_maxhp run tellraw @s [{"text":"生命已满，无需治疗。","color":"gray"}]
execute if score #h ab_tmp < #run ab_maxhp run scoreboard players operation @s ab_gold -= #cost ab_tmp
execute if score #h ab_tmp < #run ab_maxhp run scoreboard players set #run ab_bought3 1
execute if score #h ab_tmp < #run ab_maxhp run effect give @s minecraft:instant_health 1 1 true
execute if score #h ab_tmp < #run ab_maxhp run playsound minecraft:item.honey_bottle.drink master @s ~ ~ ~ 0.8 1.0
execute if score #h ab_tmp < #run ab_maxhp run tellraw @s [{"text":"花费 ","color":"green"},{"score":{"name":"#cost","objective":"ab_tmp"}},{"text":" 金币，回复 8 点生命。","color":"green"}]
function abyss:shop/show
