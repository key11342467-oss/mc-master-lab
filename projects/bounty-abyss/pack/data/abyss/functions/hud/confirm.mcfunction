# B5 确认协议侧栏行：本局已翻面数（分数 2，在「已触」之下）
execute if score #run ab_phase matches 1..7 if score #c_cnt ab_confirm matches 0 run scoreboard players set §8里侧§f0§8/2 ab_hud 2
execute if score #run ab_phase matches 1..7 if score #c_cnt ab_confirm matches 1 run scoreboard players set §8里侧§f1§8/2 ab_hud 2
execute if score #run ab_phase matches 1..7 if score #c_cnt ab_confirm matches 2 run scoreboard players set §8里侧§f2§8/2 ab_hud 2
