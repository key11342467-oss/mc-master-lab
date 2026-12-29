scoreboard players set #ok ab_tmp 0
execute if score #run ab_event matches 1 run scoreboard players set #ok ab_tmp 1
execute if score #run ab_event matches 2 run scoreboard players set #ok ab_tmp 1
execute if score #run ab_event matches 3 run scoreboard players set #ok ab_tmp 1
execute if score #run ab_event matches 4 run scoreboard players set #ok ab_tmp 1
execute if score #run ab_event matches 5 run scoreboard players set #ok ab_tmp 1
execute if score #run ab_event matches 6 run scoreboard players set #ok ab_tmp 1
execute if score #run ab_event matches 7 run scoreboard players set #ok ab_tmp 1
execute if score #run ab_event matches 8 run scoreboard players set #ok ab_tmp 1
execute if score #run ab_event matches 9 run scoreboard players set #ok ab_tmp 1
execute if score #run ab_event matches 10 run scoreboard players set #ok ab_tmp 1
execute if score #run ab_event matches 11 run scoreboard players set #ok ab_tmp 1
execute if score #run ab_event matches 12 run scoreboard players set #ok ab_tmp 1
execute if score #run ab_event matches 13 run scoreboard players set #ok ab_tmp 1
execute if score #run ab_event matches 14 run scoreboard players set #ok ab_tmp 1
execute if score #run ab_event matches 15 run scoreboard players set #ok ab_tmp 1
execute if score #run ab_event matches 16 run scoreboard players set #ok ab_tmp 1
execute if score #run ab_event matches 17 run scoreboard players set #ok ab_tmp 1
execute if score #run ab_event matches 18 run scoreboard players set #ok ab_tmp 1
execute if score #run ab_event matches 19 run scoreboard players set #ok ab_tmp 1
execute if score #run ab_event matches 20 run scoreboard players set #ok ab_tmp 1
execute if score #ok ab_tmp matches 0 run tellraw @s [{"text":"这里没有这个选项。","color":"yellow"}]
execute if score #ok ab_tmp matches 1 run function abyss:event/choose1
