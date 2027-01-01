scoreboard players set #boss wf_state 1
scoreboard players add #boss wf_fid 1
tag @a remove wf_fighter
tag @s add wf_fighter
scoreboard players operation @s wf_fid = #boss wf_fid
execute at @s run forceload add ~-32 ~-32 ~32 ~32
execute at @s run summon minecraft:marker ~ ~ ~ {Tags:["wf_force"]}
execute at @s run summon minecraft:elder_guardian ~ ~ ~ {Tags:["wf_whale"],CustomName:'{"text":"鲸灵","color":"aqua","bold":true}',CustomNameVisible:1b,Health:300.0f,Attributes:[{Name:"minecraft:generic.max_health",Base:300.0d}],PersistenceRequired:1b}
bossbar set wf:whale players @a
bossbar set wf:whale value 100
bossbar set wf:whale visible true
title @s times 10 60 20
title @s title {"text":"鲸灵","color":"aqua","bold":true}
title @s subtitle {"text":"深海之下，有什么醒了。","color":"gray"}
tellraw @a [{"text":"[鲸落] ","color":"aqua","bold":true},{"selector":"@s","color":"yellow"},{"text":" 在深海吹响了鲸歌号角——鲸灵自海沟升起！","color":"white"}]
playsound minecraft:entity.ender_dragon.growl hostile @a ~ ~ ~ 1 0.5
