scoreboard players set #cost ab_tmp 12
execute if score #run ab_contract matches 6 run scoreboard players set #cost ab_tmp 18
function abyss:reward/card_random
execute if score #ok ab_tmp matches 1.. run scoreboard players operation @s ab_gold -= #cost ab_tmp
execute if score #ok ab_tmp matches 1.. run scoreboard players set #run ab_bought2 1
execute if score #ok ab_tmp matches 1.. run scoreboard players set #run ab_bought 2
execute if score #ok ab_tmp matches 0 run tellraw @s [{"text":"没有可用的秘卷（可能都已满级），金币未扣。","color":"yellow"}]
function abyss:shop/show
