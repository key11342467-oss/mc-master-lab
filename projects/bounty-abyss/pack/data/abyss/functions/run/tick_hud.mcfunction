scoreboard players set #run ab_tick 0
execute store result score @s ab_vita run data get entity @s Health 1
scoreboard players set #run ab_enemies 0
execute in minecraft:overworld as @e[tag=ab_enemy] run scoreboard players add #run ab_enemies 1
function abyss:hud
execute if score #run ab_guide matches ..1200 if score #run ab_phase matches 1 run function abyss:hud/guide/1
execute if score #run ab_guide matches ..1200 if score #run ab_phase matches 2 run function abyss:hud/guide/2
execute if score #run ab_guide matches ..1200 if score #run ab_phase matches 3 run function abyss:hud/guide/3
execute if score #run ab_guide matches ..1200 if score #run ab_phase matches 4 run function abyss:hud/guide/4
execute if score #run ab_guide matches ..1200 if score #run ab_phase matches 5 run function abyss:hud/guide/5
execute if score #run ab_guide matches ..1200 if score #run ab_phase matches 6 run function abyss:hud/guide/6
execute if score #run ab_guide matches ..1200 if score #run ab_phase matches 7 run function abyss:hud/guide/7
execute in minecraft:overworld if entity @e[tag=ab_boss] if score #run ab_bossid matches 101 run function abyss:boss/bar/101
execute in minecraft:overworld if entity @e[tag=ab_boss] if score #run ab_bossid matches 201 run function abyss:boss/bar/201
execute in minecraft:overworld if entity @e[tag=ab_boss] if score #run ab_bossid matches 301 run function abyss:boss/bar/301
execute in minecraft:overworld if entity @e[tag=ab_boss] store result bossbar abyss:boss value run data get entity @e[tag=ab_boss,limit=1] Health 1
execute unless entity @e[tag=ab_boss] run bossbar set abyss:boss visible false
function abyss:hud/sidebar_update
