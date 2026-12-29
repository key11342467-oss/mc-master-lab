# B9 存在型精英：清场消散（未被安抚 / 摆脱）
execute if score #run ab_presence matches 1 run tellraw @s {"text":"清场之后，【借光者】散去了。","color":"gray"}
execute if score #run ab_presence matches 2 run tellraw @s {"text":"清场之后，【未完成的婚礼】散去了。","color":"gray"}
execute if score #run ab_presence matches 3 run tellraw @s {"text":"清场之后，【折叠者】散去了。","color":"gray"}
execute if score #run ab_presence matches 1..3 run scoreboard players set #run ab_pres_pose 0
execute if score #run ab_presence matches 1..3 run scoreboard players set #run ab_pres_beat 0
execute if score #run ab_presence matches 1..3 run scoreboard players operation #run ab_pres_done = #run ab_act
execute in minecraft:overworld if score #run ab_presence matches 1..3 run kill @e[tag=ab_presence]
execute if score #run ab_presence matches 1..3 run scoreboard players set #run ab_presence 0
