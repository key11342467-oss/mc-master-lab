# C3-3 游侠 run/tick：弓/弩计次差值检测（ab_shot_lock 去抖）
execute if score #run ab_shot_lock matches 0 if score @s ab_shot > #shot_prev ab_shot run function abyss:ranger/shot
execute if score #run ab_shot_lock matches 0 if score @s ab_bolt > #bolt_prev ab_bolt run function abyss:ranger/bolt
scoreboard players operation #shot_prev ab_shot = @s ab_shot
scoreboard players operation #bolt_prev ab_bolt = @s ab_bolt
# 猎印每 20 tick 递减 1 秒（#run ab_time % 20 == 0）
scoreboard players operation #t1 ab_tmp = #run ab_time
scoreboard players set #t2 ab_tmp 20
scoreboard players operation #t1 ab_tmp %= #t2 ab_tmp
execute if score #t1 ab_tmp matches 0 run function abyss:ranger/mark_decay
execute if score #run ab_relic17 matches 1 if score #refill17 ab_relic17 matches 0 run function abyss:ranger/refill17
