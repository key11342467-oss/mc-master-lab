function abyss:draft/clear_offers
scoreboard players set #run ab_visit_rest 1
execute unless score #run ab_contract matches 9 run effect give @s minecraft:instant_health 1 1 true
execute if score #run ab_contract matches 9 run effect give @s minecraft:instant_health 1 0 true
execute at @s run particle minecraft:heart ~ ~1.2 ~ 0.4 0.4 0.4 0.02 10 normal
playsound minecraft:item.honey_bottle.drink master @s ~ ~ ~ 0.8 1.0
execute unless score #run ab_contract matches 9 run tellraw @s [{"text":"[岔路] ","color":"gold","bold":true},{"text":"你在余烬营地休整，回复 8 点生命。","color":"green"}]
execute if score #run ab_contract matches 9 run tellraw @s [{"text":"[岔路] ","color":"gold","bold":true},{"text":"你在余烬营地休整，回复 4 点生命。","color":"green"}]
function abyss:route/complete
