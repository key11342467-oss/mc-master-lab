# act 3 stage 2: 2 variant(s)
function abyss:run/wave_start
scoreboard players set #variant ab_tmp 0
execute if score #variant ab_tmp matches 0 if predicate abyss:spawn/3/2/v1 run scoreboard players set #variant ab_tmp 1
execute if score #variant ab_tmp matches 0 run scoreboard players set #variant ab_tmp 2
execute if score #variant ab_tmp matches 1 run function abyss:spawn/a3s2/v1
execute if score #variant ab_tmp matches 2 run function abyss:spawn/a3s2/v2
