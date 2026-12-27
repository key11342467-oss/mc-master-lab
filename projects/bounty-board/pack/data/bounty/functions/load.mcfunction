# 每日悬赏令 · load
# 重复 /reload 不会重置全局计时；add 0 只在分数缺失时创建分数。
scoreboard objectives add bounty_clock dummy
scoreboard objectives add bounty_gday dummy
scoreboard objectives add bounty_target dummy
scoreboard objectives add bounty_track dummy
scoreboard objectives add bounty_done dummy
scoreboard objectives add bounty_day dummy
scoreboard objectives add bounty_points dummy
scoreboard objectives add bounty_rerolled dummy
scoreboard objectives add bounty_reroll trigger
scoreboard objectives add bounty_k_zombie minecraft.killed:zombie
scoreboard objectives add bounty_k_skel minecraft.killed:skeleton
scoreboard objectives add bounty_k_spider minecraft.killed:spider
scoreboard objectives add bounty_k_drowned minecraft.killed:drowned
scoreboard objectives add bounty_k_creeper minecraft.killed:creeper
scoreboard objectives add bounty_k_ender minecraft.killed:enderman
scoreboard objectives add bounty_k_witch minecraft.killed:witch
scoreboard objectives add bounty_k_blaze minecraft.killed:blaze
scoreboard objectives add bounty_k_wither minecraft.killed:wither_skeleton
scoreboard objectives add bounty_k_piglin minecraft.killed:piglin_brute
scoreboard objectives add bounty_k_warden minecraft.killed:warden
scoreboard objectives modify bounty_points displayname {"text":"悬赏积分","color":"gold"}
scoreboard objectives setdisplay sidebar bounty_points
scoreboard players add #clock bounty_clock 0
scoreboard players add #day bounty_gday 0

