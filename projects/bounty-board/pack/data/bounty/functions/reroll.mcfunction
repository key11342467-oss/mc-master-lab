# 玩家用 /trigger bounty_reroll set 1 请求重选；计分板触发后需重新 enable。
scoreboard players set @s bounty_reroll 0
scoreboard players enable @s bounty_reroll
execute if score @s bounty_done matches 1 run tellraw @s [{"text":"[悬赏] ","color":"gold","bold":true},{"text":"今天的悬赏已经完成，明天再重选吧。","color":"gray"}]
execute if score @s bounty_done matches 0 if score @s bounty_rerolled matches 1 run tellraw @s [{"text":"[悬赏] ","color":"gold","bold":true},{"text":"今天已经重选过一次了，明天再来。","color":"gray"}]
execute if score @s bounty_done matches 0 if score @s bounty_rerolled matches 0 run function bounty:reroll_do
