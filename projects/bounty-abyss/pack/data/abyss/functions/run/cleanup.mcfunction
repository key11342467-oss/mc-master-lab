execute in minecraft:overworld run kill @e[tag=ab_enemy]
execute in minecraft:overworld run kill @e[type=item,x=1985,y=250,z=1985,dx=30,dy=14,dz=30]
bossbar set abyss:boss players
bossbar set abyss:boss visible false
execute in minecraft:overworld run tp @s @e[tag=ab_anchor,sort=nearest,limit=1]
kill @e[tag=ab_anchor]
function abyss:run/clear_kit
function abyss:run/clear_run_effects
effect give @s minecraft:instant_health 1 20 true
scoreboard players set @s ab_gold 0
scoreboard players set @s ab_use 0
scoreboard players operation @s ab_death_seen = @s ab_deaths
tag @s remove ab_owner
function abyss:run/reset_scores
execute store result score @s ab_vita run data get entity @s Health 1
