# C3-3 箭雨（技能 2）：鱼竿右键入口；冷却槽 ab_cooldown；消耗 4 支箭
function abyss:ranger/count_arrows
scoreboard players set #ok ab_tmp 0
execute if score #run ab_arrows matches 4.. run scoreboard players set #ok ab_tmp 1
execute if score #ok ab_tmp matches 0 run title @s actionbar [{"text":"箭矢不足：箭雨需要 4 支箭","color":"yellow"}]
execute if score #ok ab_tmp matches 1 run clear @s minecraft:arrow 4
execute if score #ok ab_tmp matches 1 run scoreboard players remove #run ab_arrows 4
execute if score #ok ab_tmp matches 1 run function abyss:skill/2_cast
