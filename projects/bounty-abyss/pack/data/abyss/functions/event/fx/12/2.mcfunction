scoreboard players remove @s ab_gold 6
execute if score @s ab_gold matches ..0 run scoreboard players set @s ab_gold 0
function abyss:reward/card_random
execute if score #ok ab_tmp matches 0 run scoreboard players add @s ab_gold 8
