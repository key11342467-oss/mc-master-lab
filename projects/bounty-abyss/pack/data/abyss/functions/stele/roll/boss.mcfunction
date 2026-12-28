# boss：3 选 1（前缀和；第 i 个概率 1/(n-i+1)）
scoreboard players set #t1 ab_tmp 0
execute if score #t1 ab_tmp matches 0 if predicate abyss:stele/pick/3/1 run scoreboard players set #t1 ab_tmp 17
execute if score #t1 ab_tmp matches 0 if predicate abyss:stele/pick/3/2 run scoreboard players set #t1 ab_tmp 18
execute if score #t1 ab_tmp matches 0 run scoreboard players set #t1 ab_tmp 19
scoreboard players operation #st_sel ab_stele = #t1 ab_tmp
