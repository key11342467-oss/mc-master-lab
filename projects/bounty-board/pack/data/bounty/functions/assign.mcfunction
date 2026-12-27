# 发一个新悬赏：重掷目标、快照统计、允许 /trigger 重选。
scoreboard players set @s bounty_done 0
scoreboard players set @s bounty_rerolled 0
function bounty:roll
function bounty:bind
scoreboard players enable @s bounty_reroll
function bounty:announce
scoreboard players operation @s bounty_day = #day bounty_gday
