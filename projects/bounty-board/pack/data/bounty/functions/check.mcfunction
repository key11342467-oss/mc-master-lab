# 击杀数 > 接单时快照 即完成；done 置 1 后不再检查。
execute if score @s bounty_target matches 1 if score @s bounty_k_zombie > @s bounty_track run function bounty:complete/1
execute if score @s bounty_target matches 2 if score @s bounty_k_skel > @s bounty_track run function bounty:complete/2
execute if score @s bounty_target matches 3 if score @s bounty_k_spider > @s bounty_track run function bounty:complete/3
execute if score @s bounty_target matches 4 if score @s bounty_k_drowned > @s bounty_track run function bounty:complete/4
execute if score @s bounty_target matches 5 if score @s bounty_k_creeper > @s bounty_track run function bounty:complete/5
execute if score @s bounty_target matches 6 if score @s bounty_k_ender > @s bounty_track run function bounty:complete/6
execute if score @s bounty_target matches 7 if score @s bounty_k_witch > @s bounty_track run function bounty:complete/7
execute if score @s bounty_target matches 8 if score @s bounty_k_blaze > @s bounty_track run function bounty:complete/8
execute if score @s bounty_target matches 9 if score @s bounty_k_wither > @s bounty_track run function bounty:complete/9
execute if score @s bounty_target matches 10 if score @s bounty_k_piglin > @s bounty_track run function bounty:complete/10
execute if score @s bounty_target matches 11 if score @s bounty_k_warden > @s bounty_track run function bounty:complete/11
