function abyss:relic/grant_random
execute if score #run ab_contract matches 2 run function abyss:relic/grant_extra
execute if score #ok ab_tmp matches 0 run scoreboard players add @s ab_gold 10
