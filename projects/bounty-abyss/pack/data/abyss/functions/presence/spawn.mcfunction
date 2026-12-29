# B9 存在型精英：清旧实体，按 ab_act 出现（已在本幕处理过则不重生）
execute in minecraft:overworld run kill @e[tag=ab_presence]
scoreboard players set #run ab_presence 0
scoreboard players set #run ab_pres_pose 0
scoreboard players set #run ab_pres_beat 0
execute if score #run ab_act matches 1 unless score #run ab_pres_done matches 1 run function abyss:presence/begin/1
execute if score #run ab_act matches 2 unless score #run ab_pres_done matches 2 run function abyss:presence/begin/2
execute if score #run ab_act matches 3 unless score #run ab_pres_done matches 3 run function abyss:presence/begin/3
