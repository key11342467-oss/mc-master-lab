# 今日第一次重选：只换目标，不重置重选额度；保留当前任务日。
function bounty:roll
function bounty:bind
scoreboard players set @s bounty_rerolled 1
scoreboard players enable @s bounty_reroll
tellraw @s [{"text":"[悬赏] ","color":"gold","bold":true},{"text":"已使用今日唯一一次重选，目标已更新。","color":"gray"}]
function bounty:announce
playsound minecraft:ui.button.click master @s ~ ~ ~ 0.6 1
