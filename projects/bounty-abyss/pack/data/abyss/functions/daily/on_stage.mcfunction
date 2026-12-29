# C4 W3 阶段开始词缀（仅每日局）：轻盈/迟滞速度效果 + 先手随机秘卷
execute if score #run ab_daily_on matches 1 if score #run ab_daily_p matches 3 run effect give @s minecraft:speed 60 1 true
execute if score #run ab_daily_on matches 1 if score #run ab_daily_p matches 4 run function abyss:reward/card_random
execute if score #run ab_daily_on matches 1 if score #run ab_daily_n matches 4 run effect give @s minecraft:slowness 30 0 true
