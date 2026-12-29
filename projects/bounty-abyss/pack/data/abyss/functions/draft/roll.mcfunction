scoreboard players set #offer1 ab_tmp 0
scoreboard players set #offer2 ab_tmp 0
scoreboard players set #offer3 ab_tmp 0
scoreboard players set #offer4 ab_tmp 0
scoreboard players set #card ab_tmp 0
scoreboard players set #ok ab_tmp 0
function abyss:draft/roll_slot1
function abyss:draft/roll_slot2
function abyss:draft/roll_slot3
execute if score #run ab_contract matches 3 run function abyss:draft/roll_slot4
