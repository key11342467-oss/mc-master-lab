# 顺序执行随机谓词：前面的失败才轮到后面；全部失败则落入 fallback。
scoreboard players set @s bounty_target 0
execute if predicate bounty:roll/1 run scoreboard players set @s bounty_target 1
execute if score @s bounty_target matches 0 if predicate bounty:roll/2 run scoreboard players set @s bounty_target 2
execute if score @s bounty_target matches 0 if predicate bounty:roll/3 run scoreboard players set @s bounty_target 3
execute if score @s bounty_target matches 0 if predicate bounty:roll/4 run scoreboard players set @s bounty_target 4
execute if score @s bounty_target matches 0 if predicate bounty:roll/5 run scoreboard players set @s bounty_target 5
execute if score @s bounty_target matches 0 if predicate bounty:roll/6 run scoreboard players set @s bounty_target 6
execute if score @s bounty_target matches 0 if predicate bounty:roll/7 run scoreboard players set @s bounty_target 7
execute if score @s bounty_target matches 0 if predicate bounty:roll/8 run scoreboard players set @s bounty_target 8
execute if score @s bounty_target matches 0 if predicate bounty:roll/9 run scoreboard players set @s bounty_target 9
execute if score @s bounty_target matches 0 if predicate bounty:roll/10 run scoreboard players set @s bounty_target 10
execute if score @s bounty_target matches 0 if predicate bounty:roll/11 run scoreboard players set @s bounty_target 11
execute if score @s bounty_target matches 0 run scoreboard players set @s bounty_target 1
