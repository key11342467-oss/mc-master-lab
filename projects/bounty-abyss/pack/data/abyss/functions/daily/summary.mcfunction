# C4 W3 每日结算行（finish/summary 末尾 if #run ab_daily_on==1 调用）：读 #daily ab_tmp / @s ab_daily_today|best
tellraw @s [{"text":"每日得分 ","color":"aqua","bold":true},{"score":{"name":"#daily","objective":"ab_tmp"}},{"text":" · 今日最佳 ","color":"gray"},{"score":{"name":"@s","objective":"ab_daily_today"}},{"text":" · 历史最佳 ","color":"gray"},{"score":{"name":"@s","objective":"ab_daily_best"}}]
execute if score #t3 ab_tmp matches 1.. run tellraw @s [{"text":"每日首胜 ","color":"gold"},{"text":"印记 +","color":"light_purple"},{"score":{"name":"#t3","objective":"ab_tmp"}}]
