scoreboard players set #echo_w_t ab_echo 0
scoreboard players add #echo_w_pos ab_echo 1
execute if score #echo_w_pos ab_echo matches 4.. run scoreboard players set #echo_w_pos ab_echo 0
execute in minecraft:overworld if score #echo_w_pos ab_echo matches 0 run tp @e[type=minecraft:allay,tag=ab_echo_wanderer,limit=1] 1913.5 253.7 2089.5 -45.0 0.0
execute in minecraft:overworld if score #echo_w_pos ab_echo matches 1 run tp @e[type=minecraft:allay,tag=ab_echo_wanderer,limit=1] 1921.5 253.7 2089.5 45.0 0.0
execute in minecraft:overworld if score #echo_w_pos ab_echo matches 2 run tp @e[type=minecraft:allay,tag=ab_echo_wanderer,limit=1] 1921.5 253.7 2097.5 135.0 0.0
execute in minecraft:overworld if score #echo_w_pos ab_echo matches 3 run tp @e[type=minecraft:allay,tag=ab_echo_wanderer,limit=1] 1913.5 253.7 2097.5 -135.0 0.0
