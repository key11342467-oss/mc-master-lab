execute if score #run ab_act matches 1 if score #run ab_stage matches 1 run function abyss:spawn/a1s1
execute if score #run ab_act matches 1 if score #run ab_stage matches 2 run function abyss:spawn/a1s2
execute if score #run ab_act matches 2 if score #run ab_stage matches 1 run function abyss:spawn/a2s1
execute if score #run ab_act matches 2 if score #run ab_stage matches 2 run function abyss:spawn/a2s2
execute if score #run ab_act matches 3 if score #run ab_stage matches 1 run function abyss:spawn/a3s1
execute if score #run ab_act matches 3 if score #run ab_stage matches 2 run function abyss:spawn/a3s2
execute if score #run ab_stage matches 3 if score #run ab_act matches 1..3 run function abyss:boss/roll
