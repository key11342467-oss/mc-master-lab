scoreboard players remove @s ab_gold 10
execute if score @s ab_gold matches ..0 run scoreboard players set @s ab_gold 0
scoreboard players set #marks ab_tmp 3
scoreboard players set #bonus ab_tmp 0
function abyss:marks_award
