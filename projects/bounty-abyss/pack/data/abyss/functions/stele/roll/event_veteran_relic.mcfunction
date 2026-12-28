# event_veteran_relic：2 选 1（前缀和；第 i 个概率 1/(n-i+1)）
scoreboard players set #t1 ab_tmp 0
execute if score #t1 ab_tmp matches 0 if predicate abyss:stele/pick/2/1 run scoreboard players set #t1 ab_tmp 48
execute if score #t1 ab_tmp matches 0 run scoreboard players set #t1 ab_tmp 49
scoreboard players operation #st_sel ab_stele = #t1 ab_tmp
