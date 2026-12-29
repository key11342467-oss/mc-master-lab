# B9 存在型精英：让它散去（不获得遗物）
execute if score #run ab_presence matches 1 run tellraw @s {"text":"【借光者】收起了光，散去了。","color":"gray"}
execute if score #run ab_presence matches 2 run tellraw @s {"text":"【未完成的婚礼】熄了灯，散去了。","color":"gray"}
execute if score #run ab_presence matches 3 run tellraw @s {"text":"【折叠者】合拢，散去了。","color":"gray"}
scoreboard players operation #run ab_pres_done = #run ab_act
scoreboard players set #run ab_presence 0
scoreboard players set #run ab_pres_pose 0
scoreboard players set #run ab_pres_beat 0
execute in minecraft:overworld run kill @e[tag=ab_presence]
playsound minecraft:block.beacon.deactivate master @s ~ ~ ~ 0.5 1.2
