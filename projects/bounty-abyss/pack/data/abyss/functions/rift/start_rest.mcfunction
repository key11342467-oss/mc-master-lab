scoreboard players set #run ab_rift1 0
scoreboard players set #run ab_rift2 0
scoreboard players set #run ab_rift_gate 0
scoreboard players set #run ab_rift_on 0
function abyss:draft/clear_offers
effect give @s minecraft:instant_health 1 1 true
execute at @s run particle minecraft:heart ~ ~1.2 ~ 0.4 0.4 0.4 0.02 10 normal
playsound minecraft:item.honey_bottle.drink master @s ~ ~ ~ 0.8 1.0
tellraw @s [{"text":"[裂缝] ","color":"light_purple","bold":true},{"text":"你在裂缝中的余烬营地休整，回复 8 点生命。","color":"green"}]
function abyss:rift/resume_fight
