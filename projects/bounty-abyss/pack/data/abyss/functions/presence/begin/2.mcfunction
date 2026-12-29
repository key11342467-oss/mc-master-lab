# B9 存在型精英：第 2 幕「未完成的婚礼」出现
scoreboard players set #run ab_presence 2
scoreboard players set #run ab_pres_pose 0
scoreboard players set #run ab_pres_beat 80
execute in minecraft:overworld run summon minecraft:armor_stand 2061.5 253.5 2045.5 {Tags:["ab_presence"],CustomName:'{"text":"未完成的婚礼","color":"gold","bold":true}',CustomNameVisible:1b,Invisible:1b,NoGravity:1b,Invulnerable:1b,Silent:1b,PersistenceRequired:1b}
title @s times 5 40 10
title @s title {"text":"未完成的婚礼","color":"gold","bold":true}
title @s subtitle {"text":"【未完成的婚礼】在精英房中央铺开。它在等一个姿态。","color":"yellow"}
tellraw @s [{"text":"【未完成的婚礼】在精英房中央铺开。它在等一个姿态。","color":"yellow"}]
playsound minecraft:block.amethyst_block.chime master @s ~ ~ ~ 0.7 1.2
function abyss:presence/pose_bar
