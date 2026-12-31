scoreboard players set #lock wf_state 1
scoreboard players set @s wf_pend 1
scoreboard players add @s wf_lives 1
scoreboard players set #g wf_tmp 2
scoreboard players operation #l wf_tmp = @s wf_lvl
scoreboard players operation #l wf_tmp /= #c5 wf_const
execute if score #l wf_tmp matches 7.. run scoreboard players set #l wf_tmp 6
scoreboard players operation #g wf_tmp += #l wf_tmp
execute if score @s wf_life_ticks matches 24000.. run scoreboard players add #g wf_tmp 1
scoreboard players operation @s wf_gain = #g wf_tmp
scoreboard players operation @s wf_song += #g wf_tmp
setblock ~ ~ ~ minecraft:barrel[facing=up]
setblock ~ ~1 ~ minecraft:chest[facing=south]
item replace block ~ ~ ~ container.0 from entity @s hotbar.0
item replace block ~ ~ ~ container.1 from entity @s hotbar.1
item replace block ~ ~ ~ container.2 from entity @s hotbar.2
item replace block ~ ~ ~ container.3 from entity @s hotbar.3
item replace block ~ ~ ~ container.4 from entity @s hotbar.4
item replace block ~ ~ ~ container.5 from entity @s hotbar.5
item replace block ~ ~ ~ container.6 from entity @s hotbar.6
item replace block ~ ~ ~ container.7 from entity @s hotbar.7
item replace block ~ ~ ~ container.8 from entity @s hotbar.8
item replace block ~ ~ ~ container.9 from entity @s armor.head
item replace block ~ ~ ~ container.10 from entity @s armor.chest
item replace block ~ ~ ~ container.11 from entity @s armor.legs
item replace block ~ ~ ~ container.12 from entity @s armor.feet
item replace block ~ ~1 ~ container.0 from entity @s inventory.0
item replace block ~ ~1 ~ container.1 from entity @s inventory.1
item replace block ~ ~1 ~ container.2 from entity @s inventory.2
item replace block ~ ~1 ~ container.3 from entity @s inventory.3
item replace block ~ ~1 ~ container.4 from entity @s inventory.4
item replace block ~ ~1 ~ container.5 from entity @s inventory.5
item replace block ~ ~1 ~ container.6 from entity @s inventory.6
item replace block ~ ~1 ~ container.7 from entity @s inventory.7
item replace block ~ ~1 ~ container.8 from entity @s inventory.8
item replace block ~ ~1 ~ container.9 from entity @s inventory.9
item replace block ~ ~1 ~ container.10 from entity @s inventory.10
item replace block ~ ~1 ~ container.11 from entity @s inventory.11
item replace block ~ ~1 ~ container.12 from entity @s inventory.12
item replace block ~ ~1 ~ container.13 from entity @s inventory.13
item replace block ~ ~1 ~ container.14 from entity @s inventory.14
item replace block ~ ~1 ~ container.15 from entity @s inventory.15
item replace block ~ ~1 ~ container.16 from entity @s inventory.16
item replace block ~ ~1 ~ container.17 from entity @s inventory.17
item replace block ~ ~1 ~ container.18 from entity @s inventory.18
item replace block ~ ~1 ~ container.19 from entity @s inventory.19
item replace block ~ ~1 ~ container.20 from entity @s inventory.20
item replace block ~ ~1 ~ container.21 from entity @s inventory.21
item replace block ~ ~1 ~ container.22 from entity @s inventory.22
item replace block ~ ~1 ~ container.23 from entity @s inventory.23
item replace block ~ ~1 ~ container.24 from entity @s inventory.24
item replace block ~ ~1 ~ container.25 from entity @s inventory.25
item replace block ~ ~1 ~ container.26 from entity @s inventory.26
item replace entity @s hotbar.0 with air
item replace entity @s hotbar.1 with air
item replace entity @s hotbar.2 with air
item replace entity @s hotbar.3 with air
item replace entity @s hotbar.4 with air
item replace entity @s hotbar.5 with air
item replace entity @s hotbar.6 with air
item replace entity @s hotbar.7 with air
item replace entity @s hotbar.8 with air
item replace entity @s inventory.0 with air
item replace entity @s inventory.1 with air
item replace entity @s inventory.2 with air
item replace entity @s inventory.3 with air
item replace entity @s inventory.4 with air
item replace entity @s inventory.5 with air
item replace entity @s inventory.6 with air
item replace entity @s inventory.7 with air
item replace entity @s inventory.8 with air
item replace entity @s inventory.9 with air
item replace entity @s inventory.10 with air
item replace entity @s inventory.11 with air
item replace entity @s inventory.12 with air
item replace entity @s inventory.13 with air
item replace entity @s inventory.14 with air
item replace entity @s inventory.15 with air
item replace entity @s inventory.16 with air
item replace entity @s inventory.17 with air
item replace entity @s inventory.18 with air
item replace entity @s inventory.19 with air
item replace entity @s inventory.20 with air
item replace entity @s inventory.21 with air
item replace entity @s inventory.22 with air
item replace entity @s inventory.23 with air
item replace entity @s inventory.24 with air
item replace entity @s inventory.25 with air
item replace entity @s inventory.26 with air
item replace entity @s armor.head with air
item replace entity @s armor.chest with air
item replace entity @s armor.legs with air
item replace entity @s armor.feet with air
scoreboard players add #dir wf_state 1
execute if score #dir wf_state matches 4.. run scoreboard players set #dir wf_state 0
execute if score #dir wf_state matches 0 positioned ~900 310 ~ run spawnpoint @s ~ ~ ~ 0
execute if score #dir wf_state matches 1 positioned ~ 310 ~900 run spawnpoint @s ~ ~ ~ 0
execute if score #dir wf_state matches 2 positioned ~-900 310 ~ run spawnpoint @s ~ ~ ~ 0
execute if score #dir wf_state matches 3 positioned ~ 310 ~-900 run spawnpoint @s ~ ~ ~ 0
gamerule keepInventory true
function wf:fate/draw
title @s times 10 50 20
title @s title {"text":"落潮","color":"aqua","bold":true}
title @s subtitle {"text":"旧的我沉入海底，新的我随潮而上。","color":"gray"}
playsound minecraft:entity.player.levelup master @s ~ ~ ~ 1 0.6
kill @s
