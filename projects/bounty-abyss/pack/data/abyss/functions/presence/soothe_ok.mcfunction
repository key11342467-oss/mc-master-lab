# B9 存在型精英：安抚成功（播报 → 动作条 → reward）
execute if score #run ab_presence matches 1 run tellraw @s {"text":"【借光者】低下了头，交出一件遗物。","color":"green"}
execute if score #run ab_presence matches 2 run tellraw @s {"text":"【未完成的婚礼】静了下来，交出一件遗物。","color":"green"}
execute if score #run ab_presence matches 3 run tellraw @s {"text":"【折叠者】静止下来，交出一件遗物。","color":"green"}
execute if score #run ab_presence matches 1 run title @s actionbar {"text":"借光者","color":"gold"}
execute if score #run ab_presence matches 2 run title @s actionbar {"text":"未完成的婚礼","color":"gold"}
execute if score #run ab_presence matches 3 run title @s actionbar {"text":"折叠者","color":"gold"}
function abyss:presence/reward
playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.7 1.0
