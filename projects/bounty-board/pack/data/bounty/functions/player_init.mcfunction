# 新玩家初始化：积分清零，标记已初始化；接单由 tick 里的日期差检查完成。
tag @s add bounty.init
scoreboard players set @s bounty_points 0
scoreboard players set @s bounty_target 0
scoreboard players set @s bounty_track 0
scoreboard players set @s bounty_done 1
scoreboard players set @s bounty_rerolled 0
scoreboard players set @s bounty_reroll 0
scoreboard players set @s bounty_day -1
