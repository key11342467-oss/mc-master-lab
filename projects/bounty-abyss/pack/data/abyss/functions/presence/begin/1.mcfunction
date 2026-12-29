# B9 存在型精英：第 1 幕「借光者」出现
scoreboard players set #run ab_presence 1
scoreboard players set #run ab_pres_pose 0
scoreboard players set #run ab_pres_beat 80
execute in minecraft:overworld run summon minecraft:armor_stand 2061.5 253.5 2045.5 {Tags:["ab_presence"],CustomName:'{"text":"借光者","color":"gold","bold":true}',CustomNameVisible:1b,Invisible:1b,NoGravity:1b,Invulnerable:1b,Silent:1b,PersistenceRequired:1b}
title @s times 5 40 10
title @s title {"text":"借光者","color":"gold","bold":true}
title @s subtitle {"text":"【借光者】出现在精英房中央。留意它的姿态，在合适的一刻安抚。","color":"yellow"}
tellraw @s [{"text":"【借光者】出现在精英房中央。留意它的姿态，在合适的一刻安抚。","color":"yellow"}]
playsound minecraft:block.amethyst_block.chime master @s ~ ~ ~ 0.7 1.2
function abyss:presence/pose_bar
