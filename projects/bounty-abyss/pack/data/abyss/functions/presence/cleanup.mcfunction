# B9 存在型精英：清状态与实体（run/start 与 run/cleanup）
scoreboard players set #run ab_presence 0
scoreboard players set #run ab_pres_pose 0
scoreboard players set #run ab_pres_beat 0
scoreboard players set #run ab_pres_done 0
execute in minecraft:overworld run kill @e[tag=ab_presence]
