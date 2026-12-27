# 先置 done，保证同一 tick / 同一玩家只结算一次。
scoreboard players set @s bounty_done 1
scoreboard players add @s bounty_points 3
give @s minecraft:emerald 8
xp add @s 100 points
title @s title {"text":"悬赏完成","color":"green","bold":true}
title @s subtitle [{"text":"猪灵蛮兵","color":"yellow"},{"text":" · +3 积分","color":"gray"}]
tellraw @s [{"text":"[悬赏完成] ","color":"green","bold":true},{"text":"击杀 ","color":"gray"},{"text":"猪灵蛮兵","color":"yellow"},{"text":"，奖励 +3 积分、8 绿宝石、100 经验。","color":"gray"}]
playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.7 1
