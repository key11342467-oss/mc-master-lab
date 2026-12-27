# 先置 done，保证同一 tick / 同一玩家只结算一次。
scoreboard players set @s bounty_done 1
scoreboard players add @s bounty_points 5
give @s minecraft:emerald 16
xp add @s 200 points
title @s title {"text":"悬赏完成","color":"green","bold":true}
title @s subtitle [{"text":"监守者","color":"yellow"},{"text":" · +5 积分","color":"gray"}]
tellraw @s [{"text":"[悬赏完成] ","color":"green","bold":true},{"text":"击杀 ","color":"gray"},{"text":"监守者","color":"yellow"},{"text":"，奖励 +5 积分、16 绿宝石、200 经验。","color":"gray"}]
playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.7 1
