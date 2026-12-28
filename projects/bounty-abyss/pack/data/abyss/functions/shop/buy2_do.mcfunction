function abyss:reward/card_random
execute if score #ok ab_tmp matches 1.. run scoreboard players remove @s ab_gold 12
execute if score #ok ab_tmp matches 1.. run scoreboard players set #run ab_bought2 1
execute if score #ok ab_tmp matches 1.. run scoreboard players set #run ab_bought 2
execute if score #ok ab_tmp matches 0 run tellraw @s [{"text":"没有可用的秘卷（可能都已满级），金币未扣。","color":"yellow"}]
function abyss:shop/show
