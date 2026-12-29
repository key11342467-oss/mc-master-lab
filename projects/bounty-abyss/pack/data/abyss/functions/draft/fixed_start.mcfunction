scoreboard players set #offer1 ab_tmp 1
scoreboard players set #offer2 ab_tmp 5
scoreboard players set #offer3 ab_tmp 2
scoreboard players set #offer4 ab_tmp 0
execute if score #run ab_contract matches 3 run function abyss:draft/roll_slot4
