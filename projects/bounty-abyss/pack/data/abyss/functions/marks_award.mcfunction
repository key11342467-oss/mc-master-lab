# 输入 #marks ab_tmp（基础）、#bonus ab_tmp（固定加值）
execute if score #run ab_contract matches 4 run scoreboard players operation #t1 ab_tmp = #marks ab_tmp
execute if score #run ab_contract matches 4 run scoreboard players set #t2 ab_tmp 3
execute if score #run ab_contract matches 4 run scoreboard players operation #t1 ab_tmp *= #t2 ab_tmp
execute if score #run ab_contract matches 4 run scoreboard players add #t1 ab_tmp 1
execute if score #run ab_contract matches 4 run scoreboard players set #t2 ab_tmp 2
execute if score #run ab_contract matches 4 run scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp
execute if score #run ab_contract matches 4 run scoreboard players operation #marks ab_tmp = #t1 ab_tmp
scoreboard players operation #marks ab_tmp += #bonus ab_tmp
execute if score #marks ab_tmp matches ..0 run scoreboard players set #marks ab_tmp 0
scoreboard players operation #run ab_run_marks += #marks ab_tmp
