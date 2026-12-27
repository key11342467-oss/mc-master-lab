# 先置 done，保证同一 tick / 同一玩家只结算一次。
scoreboard players set @s bounty_done 1
scoreboard players add @s bounty_points 2
give @s minecraft:emerald 4
xp add @s 60 points
title @s title {"text":"悬赏完成","color":"green","bold":true}
title @s subtitle [{"text":"末影人","color":"yellow"},{"text":" · +2 积分","color":"gray"}]
tellraw @s [{"text":"[悬赏完成] ","color":"green","bold":true},{"text":"击杀 ","color":"gray"},{"text":"末影人","color":"yellow"},{"text":"，奖励 +2 积分、4 绿宝石、60 经验。","color":"gray"}]
playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.7 1
