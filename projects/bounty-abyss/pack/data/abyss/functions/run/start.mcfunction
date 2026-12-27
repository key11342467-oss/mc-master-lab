execute in minecraft:overworld run function abyss:arena/ensure
kill @e[tag=ab_anchor]
execute at @s run summon minecraft:armor_stand ~ ~ ~ {Tags:["ab_anchor"],Invisible:1b,Marker:1b,NoGravity:1b,Invulnerable:1b,Small:1b}
function abyss:run/reset_scores
scoreboard players set #run ab_phase 2
scoreboard players set #run ab_act 1
scoreboard players set #run ab_stage 1
scoreboard players set #run ab_newact 1
scoreboard players operation #run ab_class = @s ab_class
function abyss:run/clear_kit
function abyss:run/clear_run_effects
execute if score #run ab_class matches 1 run function abyss:kit/blade
execute in minecraft:overworld run tp @s 2000.5 252.0 2000.5 0 0
effect give @s minecraft:instant_health 1 20 true
scoreboard players set @s ab_use 0
scoreboard players set @s ab_gold 0
scoreboard players operation @s ab_death_seen = @s ab_deaths
tag @s add ab_owner
function abyss:run/open_draft
playsound minecraft:block.beacon.activate master @s ~ ~ ~ 0.6 1.3
