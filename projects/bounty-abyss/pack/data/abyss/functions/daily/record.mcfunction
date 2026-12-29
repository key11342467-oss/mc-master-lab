# C4 W3 每日记分（finish/bank）：不改 #m/#g/#k；#daily ab_tmp=本局得分、#t3 ab_tmp=首胜印记数(0=未发)
function abyss:daily/ensure
execute if score #run ab_daily_on matches 1 run scoreboard players set #t3 ab_tmp 0
execute if score #run ab_daily_on matches 1 run scoreboard players set #daily ab_tmp 0
execute if score #run ab_daily_on matches 1 run scoreboard players set #t1 ab_tmp 300
execute if score #run ab_daily_on matches 1 run scoreboard players operation #t1 ab_tmp *= #run ab_act
execute if score #run ab_daily_on matches 1 run scoreboard players operation #daily ab_tmp += #t1 ab_tmp
execute if score #run ab_daily_on matches 1 run scoreboard players set #t1 ab_tmp 100
execute if score #run ab_daily_on matches 1 run scoreboard players operation #t1 ab_tmp *= #run ab_stage
execute if score #run ab_daily_on matches 1 run scoreboard players operation #daily ab_tmp += #t1 ab_tmp
execute if score #run ab_daily_on matches 1 run scoreboard players set #t1 ab_tmp 10
execute if score #run ab_daily_on matches 1 run scoreboard players operation #t1 ab_tmp *= #run ab_kills
execute if score #run ab_daily_on matches 1 run scoreboard players operation #daily ab_tmp += #t1 ab_tmp
execute if score #run ab_daily_on matches 1 run scoreboard players operation #t1 ab_tmp = #run ab_gold_total
execute if score #run ab_daily_on matches 1 run scoreboard players set #t2 ab_tmp 2
execute if score #run ab_daily_on matches 1 run scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp
execute if score #run ab_daily_on matches 1 run scoreboard players operation #daily ab_tmp += #t1 ab_tmp
execute if score #run ab_daily_on matches 1 run scoreboard players set #t1 ab_tmp 20
execute if score #run ab_daily_on matches 1 run scoreboard players operation #t1 ab_tmp *= #run ab_run_marks
execute if score #run ab_daily_on matches 1 run scoreboard players operation #daily ab_tmp += #t1 ab_tmp
execute if score #run ab_daily_on matches 1 run scoreboard players set #t1 ab_tmp 500
execute if score #run ab_daily_on matches 1 run scoreboard players operation #t1 ab_tmp *= #run ab_daily_win
execute if score #run ab_daily_on matches 1 run scoreboard players operation #daily ab_tmp += #t1 ab_tmp
# 今日/历史最佳：严格 >（同分不覆盖）；bestd 记录达成历史最佳的日期
execute if score #run ab_daily_on matches 1 if score #daily ab_tmp > @s ab_daily_today run scoreboard players operation @s ab_daily_today = #daily ab_tmp
execute if score #run ab_daily_on matches 1 if score #daily ab_tmp > @s ab_daily_best run scoreboard players operation @s ab_daily_bestd = #daily ab_day
execute if score #run ab_daily_on matches 1 if score #daily ab_tmp > @s ab_daily_best run scoreboard players operation @s ab_daily_best = #daily ab_tmp
# 首胜：胜局且 ab_daily_clear != 今日 → +5（tag ab_unlock_7 时 +8）直接进 @s ab_marks，并写 ab_daily_clear
execute if score #run ab_daily_on matches 1 if score #run ab_daily_win matches 1 unless score @s ab_daily_clear = #daily ab_day run scoreboard players set #t3 ab_tmp 5
execute if score #run ab_daily_on matches 1 if score #t3 ab_tmp matches 1.. if entity @s[tag=ab_unlock_7] run scoreboard players set #t3 ab_tmp 8
execute if score #run ab_daily_on matches 1 if score #t3 ab_tmp matches 1.. run scoreboard players operation @s ab_marks += #t3 ab_tmp
execute if score #run ab_daily_on matches 1 if score #t3 ab_tmp matches 1.. run scoreboard players operation @s ab_daily_clear = #daily ab_day
