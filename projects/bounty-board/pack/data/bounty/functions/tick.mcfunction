# 每日悬赏令 · tick
scoreboard players add #clock bounty_clock 1
execute if score #clock bounty_clock matches 24000.. run function bounty:new_day
execute as @a[tag=!bounty.init] run function bounty:player_init
execute as @a unless score @s bounty_day = #day bounty_gday run function bounty:assign
execute as @a[scores={bounty_done=0}] run function bounty:check
execute as @a[scores={bounty_reroll=1..}] run function bounty:reroll
