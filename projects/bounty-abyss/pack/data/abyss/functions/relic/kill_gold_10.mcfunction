scoreboard players operation #t1 ab_tmp = #run ab_kills
scoreboard players set #t2 ab_tmp 6
scoreboard players operation #t1 ab_tmp %= #t2 ab_tmp
execute if score #t1 ab_tmp matches 0 run scoreboard players add @s ab_gold 1
execute if score #t1 ab_tmp matches 0 run scoreboard players add #run ab_gold_total 1
