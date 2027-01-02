clear @s minecraft:prismarine_crystals{whalefall:"shard"} 4
give @s minecraft:goat_horn{whalefall:"horn",CustomModelData:102,instrument:"minecraft:dream_goat_horn",display:{Name:'{"text":"鲸歌号角","color":"aqua","bold":true,"italic":false}',Lore:['{"text":"握住它，潜入深海（深海 / 冷水深海 / 冻洋深海 / 暖水深海）。","color":"gray","italic":false}','{"text":"输入 /trigger wf_blow，吹响它。","color":"gray","italic":false}']}} 1
tellraw @s [{"text":"[鲸歌号角] ","color":"aqua","bold":true},{"text":"4 枚残片合而为一，号角在你手中发烫。握住它，潜入深海，输入 ","color":"white"},{"text":"/trigger wf_blow","color":"yellow"},{"text":" 吹响它。","color":"white"}]
title @s times 10 50 20
title @s title {"text":"鲸歌号角","color":"aqua","bold":true}
title @s subtitle {"text":"海的另一半歌，在你手里。","color":"gray"}
playsound minecraft:block.anvil.use master @s ~ ~ ~ 1 0.8
