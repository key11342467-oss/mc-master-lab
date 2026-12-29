# B9 存在型精英：按 幕+soothe_pose 判定安抚成功 / 扰动
execute if score #run ab_presence matches 1 if score #run ab_pres_pose matches 1 run function abyss:presence/soothe_ok
execute if score #run ab_presence matches 2 if score #run ab_pres_pose matches 2 run function abyss:presence/soothe_ok
execute if score #run ab_presence matches 3 if score #run ab_pres_pose matches 2 run function abyss:presence/soothe_ok
execute if score #run ab_presence matches 1 unless score #run ab_pres_pose matches 1 run function abyss:presence/disturb
execute if score #run ab_presence matches 2 unless score #run ab_pres_pose matches 2 run function abyss:presence/disturb
execute if score #run ab_presence matches 3 unless score #run ab_pres_pose matches 2 run function abyss:presence/disturb
