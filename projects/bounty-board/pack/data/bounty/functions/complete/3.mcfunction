# 先置 done，保证同一 tick / 同一玩家只结算一次。
scoreboard players set @s bounty_done 1
scoreboard players add @s bounty_points 1
give @s minecraft:emerald 2
xp add @s 30 points
title @s title {"text":"悬赏完成","color":"green","bold":true}
title @s subtitle [{"text":"蜘蛛","color":"yellow"},{"text":" · +1 积分","color":"gray"}]
tellraw @s [{"text":"[悬赏完成] ","color":"green","bold":true},{"text":"击杀 ","color":"gray"},{"text":"蜘蛛","color":"yellow"},{"text":"，奖励 +1 积分、2 绿宝石、30 经验。","color":"gray"}]
playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.7 1
