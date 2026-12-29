# B9 存在型精英：奖励（记 done → 清状态/实体 → 随机遗物，集齐则 10 金币）
scoreboard players operation #run ab_pres_done = #run ab_act
scoreboard players set #run ab_presence 0
scoreboard players set #run ab_pres_pose 0
scoreboard players set #run ab_pres_beat 0
execute in minecraft:overworld run kill @e[tag=ab_presence]
function abyss:relic/grant_random
execute if score #run ab_contract matches 2 run function abyss:relic/grant_extra
execute if score #ok ab_tmp matches 0 run scoreboard players add @s ab_gold 10
execute if score #ok ab_tmp matches 0 run tellraw @s [{"text":"[存在] ","color":"gold","bold":true},{"text":"遗物已集齐，改为获得 10 金币。","color":"yellow"}]
