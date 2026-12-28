execute unless score @s ab_class matches 1.. run scoreboard players set @s ab_class 1
execute unless score @s ab_marks matches 0.. run scoreboard players add @s ab_marks 0
execute unless score @s ab_vita matches 0.. run scoreboard players add @s ab_vita 0
execute unless score @s ab_death_seen matches 0.. run scoreboard players operation @s ab_death_seen = @s ab_deaths
execute unless entity @s[tag=ab_init] run function abyss:player/init
execute if score #run ab_quiet matches 1 if entity @s[tag=ab_owner] run function abyss:stele/quiet_greet
function abyss:player/triggers
