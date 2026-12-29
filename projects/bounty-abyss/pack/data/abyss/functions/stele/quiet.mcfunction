# 静默刻碑：phase 8（死亡待重生）记作 death_{幕}（mode 2），phase 1..7 记作 abandon（mode 4）
# 不提示；玩家回来时由 quiet_greet 告知（/reload 后由 load 调 quiet_greet via player/tick）
scoreboard players set #st_mode ab_stele 0
execute if score #run ab_phase matches 8 run scoreboard players set #st_mode ab_stele 2
execute if score #run ab_phase matches 1..7 run scoreboard players set #st_mode ab_stele 4
execute if score #st_mode ab_stele matches 1.. run function abyss:stele/carve
execute if score #st_mode ab_stele matches 1.. run function abyss:run/reset_scores
execute if score #st_mode ab_stele matches 1.. run scoreboard players set #run ab_quiet 1
