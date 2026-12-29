tag @s add ab_init
scoreboard players add @s ab_marks 0
execute unless score @s ab_class matches 1.. run scoreboard players set @s ab_class 1
scoreboard players set @s ab_contract_pick -1
scoreboard players operation @s ab_death_seen = @s ab_deaths
function abyss:player/welcome
