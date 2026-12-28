# B3 存在转向：灯在场时累计计时；到该家族周期触发一步
execute in minecraft:overworld if entity @e[type=minecraft:allay,tag=ab_echo_wanderer] run scoreboard players add #echo_w_t ab_echo 1
execute if score #echo_period ab_echo matches 15 if score #echo_w_t ab_echo matches 15.. run function abyss:echo/step
execute if score #echo_period ab_echo matches 30 if score #echo_w_t ab_echo matches 30.. run function abyss:echo/step
execute if score #echo_period ab_echo matches 50 if score #echo_w_t ab_echo matches 50.. run function abyss:echo/step
