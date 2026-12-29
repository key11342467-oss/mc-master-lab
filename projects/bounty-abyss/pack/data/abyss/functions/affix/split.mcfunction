# 每 20 tick 扫描分裂词缀（aff_split，未触发 ab_split_done）
scoreboard players operation #t1 ab_tmp = #run ab_beat
scoreboard players set #t2 ab_tmp 20
scoreboard players operation #t1 ab_tmp %= #t2 ab_tmp
execute if score #t1 ab_tmp matches 0 as @e[tag=ab_enemy,tag=aff_split,tag=!ab_split_done] at @s run function abyss:affix/split_one
