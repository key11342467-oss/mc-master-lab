# 按 #st_mode 选碑：1 胜利→boss；2 败北→death_{幕}；3 放弃→abandon_{幕}；4 静默→quiet_pick
execute if score #st_mode ab_stele matches 1 run function abyss:stele/roll/boss
execute if score #st_mode ab_stele matches 2 if score #run ab_act matches 1 run function abyss:stele/roll/death_1
execute if score #st_mode ab_stele matches 2 if score #run ab_act matches 2 run function abyss:stele/roll/death_2
execute if score #st_mode ab_stele matches 2 if score #run ab_act matches 3 run function abyss:stele/roll/death_3
execute if score #st_mode ab_stele matches 3 if score #run ab_act matches 1 run function abyss:stele/roll/abandon_1
execute if score #st_mode ab_stele matches 3 if score #run ab_act matches 2 run function abyss:stele/roll/abandon_2
execute if score #st_mode ab_stele matches 3 if score #run ab_act matches 3 run function abyss:stele/roll/abandon_3
execute if score #st_mode ab_stele matches 4 run function abyss:stele/quiet_pick
