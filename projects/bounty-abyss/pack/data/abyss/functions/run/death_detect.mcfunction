scoreboard players operation @s ab_death_seen = @s ab_deaths
execute if score #run ab_phase matches 1..7 run function abyss:run/on_death
