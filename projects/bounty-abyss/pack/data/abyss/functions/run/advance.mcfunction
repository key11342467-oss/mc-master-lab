scoreboard players set #run ab_phase 1
function abyss:run/effects
execute if score #run ab_newact matches 1 run function abyss:run/act_intro
function abyss:spawn/current
