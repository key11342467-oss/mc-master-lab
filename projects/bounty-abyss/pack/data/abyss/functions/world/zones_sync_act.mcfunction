# C2 按 #run ab_act 分派当前幕 10 模板（未接入旧 runtime；迁移时由 run/start / run/next_act 调用）
execute if score #run ab_act matches 1 run function abyss:world/zones_act/1
execute if score #run ab_act matches 2 run function abyss:world/zones_act/2
execute if score #run ab_act matches 3 run function abyss:world/zones_act/3
