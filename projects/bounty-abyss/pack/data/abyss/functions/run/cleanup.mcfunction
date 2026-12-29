execute in minecraft:overworld run kill @e[tag=ab_enemy]
execute in minecraft:overworld run kill @e[tag=ab_anchor]
execute in minecraft:overworld run kill @e[type=item,x=1840,y=245,z=1870,dx=300,dy=25,dz=250]
function abyss:verb/cleanup
function abyss:presence/cleanup
function abyss:confirm/reset
bossbar set abyss:boss players
bossbar set abyss:boss visible false
stopsound @s music bounty_abyss:bgm_act1
scoreboard objectives setdisplay sidebar
scoreboard players reset * ab_hud
execute in minecraft:overworld run tp @s 1869.5 252.0 2093.5 0 0
function abyss:run/clear_kit
function abyss:run/clear_run_effects
effect give @s minecraft:instant_health 1 20 true
scoreboard players set @s ab_gold 0
scoreboard players set @s ab_use 0
scoreboard players operation @s ab_death_seen = @s ab_deaths
tag @s remove ab_owner
execute if score #run ab_contract matches 7 run attribute @s minecraft:generic.max_health base set 20
function abyss:run/reset_scores
execute store result score @s ab_vita run data get entity @s Health 1
scoreboard players set #daily ab_daily_pending 0
