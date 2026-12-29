# C4 W3 每日金币倍率（金穗/枯水）：作用于 #gold ab_tmp 入账前；先利后弊（同日 13/10 → 7/10）
execute if score #run ab_daily_on matches 1 if score #run ab_daily_p matches 1 run scoreboard players set #t1 ab_tmp 13
execute if score #run ab_daily_on matches 1 if score #run ab_daily_p matches 1 run scoreboard players operation #gold ab_tmp *= #t1 ab_tmp
execute if score #run ab_daily_on matches 1 if score #run ab_daily_p matches 1 run scoreboard players set #t1 ab_tmp 10
execute if score #run ab_daily_on matches 1 if score #run ab_daily_p matches 1 run scoreboard players operation #gold ab_tmp /= #t1 ab_tmp
execute if score #run ab_daily_on matches 1 if score #run ab_daily_n matches 1 run scoreboard players set #t1 ab_tmp 7
execute if score #run ab_daily_on matches 1 if score #run ab_daily_n matches 1 run scoreboard players operation #gold ab_tmp *= #t1 ab_tmp
execute if score #run ab_daily_on matches 1 if score #run ab_daily_n matches 1 run scoreboard players set #t1 ab_tmp 10
execute if score #run ab_daily_on matches 1 if score #run ab_daily_n matches 1 run scoreboard players operation #gold ab_tmp /= #t1 ab_tmp
