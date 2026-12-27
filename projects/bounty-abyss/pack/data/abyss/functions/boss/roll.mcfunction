function abyss:run/wave_start
scoreboard players set #run ab_bossid 0
execute if score #run ab_act matches 1 if score #run ab_bossid matches 0 run scoreboard players set #run ab_bossid 101
execute if score #run ab_act matches 2 if score #run ab_bossid matches 0 run scoreboard players set #run ab_bossid 201
execute if score #run ab_act matches 3 if score #run ab_bossid matches 0 run scoreboard players set #run ab_bossid 301
execute if score #run ab_bossid matches 101 run function abyss:boss/spawn/101
execute if score #run ab_bossid matches 201 run function abyss:boss/spawn/201
execute if score #run ab_bossid matches 301 run function abyss:boss/spawn/301
