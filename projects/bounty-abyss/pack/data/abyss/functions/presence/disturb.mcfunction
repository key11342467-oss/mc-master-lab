# B9 存在型精英：安抚时机不对（姿态回到 0，节律重新开始）
execute if score #run ab_presence matches 1 run tellraw @s {"text":"它挪开了一点距离，节律重新开始。","color":"red"}
execute if score #run ab_presence matches 2 run tellraw @s {"text":"宾客们散开，又聚拢在一起。节律重新开始。","color":"red"}
execute if score #run ab_presence matches 3 run tellraw @s {"text":"它重新展开了一些。节律重新开始。","color":"red"}
scoreboard players set #run ab_pres_pose 0
scoreboard players set #run ab_pres_beat 80
function abyss:presence/pose_bar
