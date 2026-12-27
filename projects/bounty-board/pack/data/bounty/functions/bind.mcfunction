# 接单时保存当前累计击杀数，避免把接单前的击杀算进悬赏。
execute if score @s bounty_target matches 1 run scoreboard players operation @s bounty_track = @s bounty_k_zombie
execute if score @s bounty_target matches 2 run scoreboard players operation @s bounty_track = @s bounty_k_skel
execute if score @s bounty_target matches 3 run scoreboard players operation @s bounty_track = @s bounty_k_spider
execute if score @s bounty_target matches 4 run scoreboard players operation @s bounty_track = @s bounty_k_drowned
execute if score @s bounty_target matches 5 run scoreboard players operation @s bounty_track = @s bounty_k_creeper
execute if score @s bounty_target matches 6 run scoreboard players operation @s bounty_track = @s bounty_k_ender
execute if score @s bounty_target matches 7 run scoreboard players operation @s bounty_track = @s bounty_k_witch
execute if score @s bounty_target matches 8 run scoreboard players operation @s bounty_track = @s bounty_k_blaze
execute if score @s bounty_target matches 9 run scoreboard players operation @s bounty_track = @s bounty_k_wither
execute if score @s bounty_target matches 10 run scoreboard players operation @s bounty_track = @s bounty_k_piglin
execute if score @s bounty_target matches 11 run scoreboard players operation @s bounty_track = @s bounty_k_warden
