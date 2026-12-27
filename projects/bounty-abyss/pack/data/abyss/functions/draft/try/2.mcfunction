function abyss:draft/roll_rarity
scoreboard players set #card ab_tmp 0
execute if score #rarity ab_tmp matches 1 run function abyss:draft/take/1
execute if score #rarity ab_tmp matches 2 run function abyss:draft/take/2
execute if score #rarity ab_tmp matches 3 run function abyss:draft/take/3
function abyss:draft/check
execute if score #ok ab_tmp matches 1 run scoreboard players operation #offer2 ab_tmp = #card ab_tmp
