# B9 存在型精英：走一拍（姿态 0→1→2→0）
scoreboard players add #run ab_pres_pose 1
execute if score #run ab_pres_pose matches 3.. run scoreboard players set #run ab_pres_pose 0
scoreboard players set #run ab_pres_beat 80
function abyss:presence/pose_bar
execute if score #run ab_presence matches 1 if score #run ab_pres_pose matches 1 run function abyss:presence/prompt/1
execute if score #run ab_presence matches 2 if score #run ab_pres_pose matches 2 run function abyss:presence/prompt/2
execute if score #run ab_presence matches 3 if score #run ab_pres_pose matches 2 run function abyss:presence/prompt/3
