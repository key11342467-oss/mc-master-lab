function abyss:route/roll_node
scoreboard players set #ok ab_tmp 1
execute if score #node ab_tmp matches 0 run scoreboard players set #ok ab_tmp 0
execute if score #offer1 ab_tmp matches 1.. if score #node ab_tmp = #offer1 ab_tmp run scoreboard players set #ok ab_tmp 0
execute if score #offer2 ab_tmp matches 1.. if score #node ab_tmp = #offer2 ab_tmp run scoreboard players set #ok ab_tmp 0
execute if score #offer3 ab_tmp matches 1.. if score #node ab_tmp = #offer3 ab_tmp run scoreboard players set #ok ab_tmp 0
execute if score #ok ab_tmp matches 1 run scoreboard players operation #offer2 ab_tmp = #node ab_tmp
