# B9 存在型精英：按 幕+姿态 显示动作条（{pose} 替换为姿态名）
execute if score #run ab_presence matches 1 if score #run ab_pres_pose matches 0 run title @s actionbar {"text":"借光者 · 点灯","color":"aqua"}
execute if score #run ab_presence matches 1 if score #run ab_pres_pose matches 1 run title @s actionbar {"text":"借光者 · 低首","color":"aqua"}
execute if score #run ab_presence matches 1 if score #run ab_pres_pose matches 2 run title @s actionbar {"text":"借光者 · 远望","color":"aqua"}
execute if score #run ab_presence matches 2 if score #run ab_pres_pose matches 0 run title @s actionbar {"text":"未完成的婚礼 · 迎宾","color":"aqua"}
execute if score #run ab_presence matches 2 if score #run ab_pres_pose matches 1 run title @s actionbar {"text":"未完成的婚礼 · 起舞","color":"aqua"}
execute if score #run ab_presence matches 2 if score #run ab_pres_pose matches 2 run title @s actionbar {"text":"未完成的婚礼 · 静默","color":"aqua"}
execute if score #run ab_presence matches 3 if score #run ab_pres_pose matches 0 run title @s actionbar {"text":"折叠者 · 展开","color":"aqua"}
execute if score #run ab_presence matches 3 if score #run ab_pres_pose matches 1 run title @s actionbar {"text":"折叠者 · 合拢","color":"aqua"}
execute if score #run ab_presence matches 3 if score #run ab_pres_pose matches 2 run title @s actionbar {"text":"折叠者 · 静止","color":"aqua"}
