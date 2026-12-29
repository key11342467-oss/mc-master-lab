scoreboard players set #t1 ab_tmp 0
scoreboard players operation #t1 ab_tmp = @s ab_gold
scoreboard players set #t2 ab_tmp 10
scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp
execute if score #t1 ab_tmp matches 4.. run scoreboard players set #t1 ab_tmp 3
scoreboard players operation #run ab_run_marks += #t1 ab_tmp
