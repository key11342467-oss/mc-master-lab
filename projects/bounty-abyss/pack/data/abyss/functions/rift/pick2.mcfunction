execute if score #run ab_phase matches 7 if score #run ab_rift2 matches 0 run tellraw @s [{"text":"裂缝的这一侧是空的。","color":"yellow"}]
execute if score #run ab_phase matches 7 if score #run ab_rift2 matches 1.. run function abyss:rift/select2
