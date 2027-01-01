scoreboard players set @s wf_ending 1
scoreboard players set @s wf_bless 1
title @s times 10 80 30
title @s title {"text":"留下","color":"green","bold":true}
title @s subtitle {"text":"你选择留在这条海岸。","color":"gray"}
tellraw @s [{"text":"[鲸落] ","color":"aqua","bold":true},{"text":"你选择留下。鲸灵的歌沉进你的呼吸里——从此深海不再拒绝你（永久潮涌能量，落潮后仍保留）。","color":"white"}]
effect give @s minecraft:conduit_power infinite 0 true
playsound minecraft:block.conduit.activate master @s ~ ~ ~ 1 0.8
