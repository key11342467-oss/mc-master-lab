execute if score #ok ab_tmp matches 0 run scoreboard players operation #card ab_tmp = #offer2 ab_tmp
execute if score #ok ab_tmp matches 0 run function abyss:shop/check_card
execute if score #ok ab_tmp matches 1 run function abyss:draft/apply
execute if score #ok ab_tmp matches 1 run function abyss:draft/picked
execute if score #ok ab_tmp matches 1 run scoreboard players set #ok ab_tmp 2
