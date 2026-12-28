scoreboard players set #run ab_next 0
execute if score #run ab_node matches 1 run scoreboard players set #run ab_next 2
execute if score #run ab_node matches 2 run scoreboard players set #run ab_next 4
execute if score #run ab_node matches 3 run scoreboard players set #run ab_next 5
execute if score #run ab_node matches 4 run scoreboard players set #run ab_next 6
execute if score #run ab_node matches 5 run scoreboard players set #run ab_next 7
function abyss:room/walk_prompt
scoreboard players set #run ab_phase 6
