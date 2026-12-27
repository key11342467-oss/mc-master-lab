scoreboard players operation #run ab_kills += #delta ab_tmp
execute if score #run ab_lv8 matches 1.. run scoreboard players operation #run ab_blood += #delta ab_tmp
execute if score #run ab_lv8 matches 1.. run function abyss:run/blood_tick
execute if score #run ab_lv8 matches 1.. run function abyss:run/blood_tick
execute if score #run ab_lv8 matches 1.. run function abyss:run/blood_tick
