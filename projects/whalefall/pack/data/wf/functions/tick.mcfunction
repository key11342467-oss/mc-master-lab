scoreboard players add @a wf_life_ticks 1
execute as @a[scores={wf_deaths=1..}] run function wf:life/reset
execute as @a[scores={wf_tide=1..}] run function wf:ritual/request
execute as @a[scores={wf_help=1..}] run function wf:guide/give
execute as @a[scores={wf_pend=1..}] store result score @s wf_hp run data get entity @s Health 1000
execute as @a[scores={wf_pend=1..,wf_hp=1..}] run function wf:ritual/after_respawn
