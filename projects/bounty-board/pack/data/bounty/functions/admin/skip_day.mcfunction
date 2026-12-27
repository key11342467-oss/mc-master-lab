# 管理员 / 测试：跳过剩余计时，立刻进入下一个游戏日（在线玩家下一刻领取新悬赏）。
function bounty:new_day
tellraw @a [{"text":"[每日悬赏] ","color":"gold","bold":true},{"text":"管理员跳过了今天，新的悬赏即将发放。","color":"gray"}]
