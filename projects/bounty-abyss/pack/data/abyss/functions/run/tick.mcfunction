execute if score @s ab_deaths > @s ab_death_seen run function abyss:run/death_detect
execute if score #run ab_cooldown matches 1.. run scoreboard players remove #run ab_cooldown 1
execute if score #run ab_class matches 2 if score #run ab_cd2 matches 1.. run scoreboard players remove #run ab_cd2 1
execute if score #run ab_class matches 2 if score #run ab_cd3 matches 1.. run scoreboard players remove #run ab_cd3 1
execute if score #run ab_class matches 2 if score #run ab_cd4 matches 1.. run scoreboard players remove #run ab_cd4 1
execute if score #run ab_shot_lock matches 1.. run scoreboard players remove #run ab_shot_lock 1
execute if score #run ab_phase matches 1..7 if score #run ab_act matches 1 run function abyss:run/bgm_tick
execute if score #run ab_phase matches 1 run function abyss:run/tick_fighting
execute if score #run ab_phase matches 1 if score #run ab_presence matches 1..3 run function abyss:presence/tick
execute if score #run ab_phase matches 6 run function abyss:room/gate_tick
execute if score #run ab_phase matches 8 run function abyss:run/tick_respawn
execute if score @s ab_use matches 1.. run function abyss:run/tick_use
scoreboard players add #run ab_time 1
scoreboard players add #run ab_tick 1
scoreboard players add #run ab_guide 1
execute if score #run ab_class matches 2 run function abyss:ranger/tick
execute if score #run ab_tick matches 10.. run function abyss:run/tick_hud
