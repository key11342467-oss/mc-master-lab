scoreboard players set #h ab_tmp 0
execute store result score #h ab_tmp run data get entity @s Health 1
execute if score #h ab_tmp matches 4.. run damage @s 3 minecraft:magic
function abyss:relic/grant_random
execute if score #run ab_contract matches 2 run function abyss:relic/grant_extra
execute if score #ok ab_tmp matches 0 run scoreboard players add @s ab_gold 10
