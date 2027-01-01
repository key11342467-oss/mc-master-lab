scoreboard players add @a wf_life_ticks 1
execute as @a[scores={wf_deaths=1..}] run function wf:life/reset
execute as @a[scores={wf_tide=1..}] run function wf:ritual/request
execute as @a[scores={wf_help=1..}] run function wf:guide/give
execute as @a[scores={wf_forge=1..}] at @s run function wf:forge/request
execute as @a[scores={wf_blow=1..}] at @s run function wf:blow/request
execute as @a[scores={wf_pend=1..}] store result score @s wf_hp run data get entity @s Health 1000
execute as @a[scores={wf_pend=1..,wf_hp=1..}] run function wf:ritual/after_respawn
execute as @a[scores={wf_stay=1..}] at @s run function wf:ending/stay
execute as @a[scores={wf_again=1..}] at @s run function wf:ending/again
execute if score #boss wf_state matches 1 unless entity @e[type=minecraft:elder_guardian,tag=wf_whale] as @a[tag=wf_fighter] if score @s wf_fid = #boss wf_fid at @s run function wf:boss/win
execute if score #boss wf_state matches 1 unless entity @e[type=minecraft:elder_guardian,tag=wf_whale] run function wf:boss/win_nobody
execute if score #boss wf_state matches 1 store result score #hp wf_boss_hp run data get entity @e[type=minecraft:elder_guardian,tag=wf_whale,limit=1] Health 100
execute if score #boss wf_state matches 1 run scoreboard players operation #pct wf_boss_hp = #hp wf_boss_hp
execute if score #boss wf_state matches 1 run scoreboard players operation #pct wf_boss_hp /= #c300 wf_const
execute if score #boss wf_state matches 1 store result bossbar wf:whale value run scoreboard players get #pct wf_boss_hp
execute if score #boss wf_state matches 1 run bossbar set wf:whale players @a
execute if score #boss wf_state matches 1 as @a[tag=wf_fighter] run effect clear @s minecraft:mining_fatigue
execute if score #boss wf_state matches 0 at @e[type=minecraft:marker,tag=wf_force] run forceload remove ~-32 ~-32 ~32 ~32
execute if score #boss wf_state matches 0 if entity @e[type=minecraft:marker,tag=wf_force] run kill @e[type=minecraft:marker,tag=wf_force]
execute as @a[tag=wf_fighter] unless score #boss wf_state matches 1 run tag @s remove wf_fighter
execute as @a[tag=wf_fighter] unless score @s wf_fid = #boss wf_fid run tag @s remove wf_fighter
