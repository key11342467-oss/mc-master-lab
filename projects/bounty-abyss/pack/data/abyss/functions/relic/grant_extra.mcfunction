scoreboard players set #ok1 ab_tmp 0
execute if score #ok ab_tmp matches 1 run scoreboard players set #ok1 ab_tmp 1
function abyss:relic/grant_random
execute if score #ok ab_tmp matches 1 run scoreboard players set #ok1 ab_tmp 1
scoreboard players operation #ok ab_tmp = #ok1 ab_tmp
