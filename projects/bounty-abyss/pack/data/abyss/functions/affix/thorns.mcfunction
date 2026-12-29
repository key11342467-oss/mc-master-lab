# 每 5 tick 扫描荆棘词缀；每 20 tick 最多反伤一次
scoreboard players operation #t1 ab_tmp = #run ab_beat
scoreboard players set #t2 ab_tmp 5
scoreboard players operation #t1 ab_tmp %= #t2 ab_tmp
execute if score #t1 ab_tmp matches 0 as @e[tag=ab_enemy,tag=aff_thorns] at @s run function abyss:affix/thorns_scan
