scoreboard players set #cost ab_tmp 18
execute if score #run ab_contract matches 6 run scoreboard players set #cost ab_tmp 27
scoreboard players operation @s ab_gold -= #cost ab_tmp
scoreboard players set #run ab_bought1 1
scoreboard players set #run ab_bought 1
function abyss:relic/grant_random
function abyss:shop/show
playsound minecraft:entity.experience_orb.pickup master @s ~ ~ ~ 0.7 1.2
playsound bounty_abyss:sfx_coin master @s ~ ~ ~ 0.7 1.0
