# M1-2: after picking a card, walk to the next room instead of spawning in place
scoreboard players set #run ab_next 0
execute if score #run ab_stage matches 1 run scoreboard players set #run ab_next 2
execute if score #run ab_stage matches 2 run scoreboard players set #run ab_next 3
execute if score #run ab_stage matches 3 run scoreboard players set #run ab_next 9
function abyss:room/walk_prompt
scoreboard players set #run ab_phase 6
