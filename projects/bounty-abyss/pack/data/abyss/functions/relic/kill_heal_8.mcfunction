scoreboard players operation #t1 ab_tmp = #run ab_kills
scoreboard players set #t2 ab_tmp 8
scoreboard players operation #t1 ab_tmp %= #t2 ab_tmp
execute if score #t1 ab_tmp matches 0 run effect give @s minecraft:instant_health 1 0 true
