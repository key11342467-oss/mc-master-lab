scoreboard players set #k0 ab_tmp 0
execute if data entity @s Inventory[{Slot:103b}] run scoreboard players set #k0 ab_tmp 1
scoreboard players set #k1 ab_tmp 0
execute if data entity @s Inventory[{Slot:102b}] run scoreboard players set #k1 ab_tmp 1
scoreboard players set #k2 ab_tmp 0
execute if data entity @s Inventory[{Slot:101b}] run scoreboard players set #k2 ab_tmp 1
scoreboard players set #k3 ab_tmp 0
execute if data entity @s Inventory[{Slot:100b}] run scoreboard players set #k3 ab_tmp 1
scoreboard players set #k4 ab_tmp 0
execute if data entity @s Inventory[{Slot:-106b}] run scoreboard players set #k4 ab_tmp 1
scoreboard players set #k5 ab_tmp 0
execute if data entity @s Inventory[{Slot:0b}] run scoreboard players set #k5 ab_tmp 1
scoreboard players set #k6 ab_tmp 0
execute if data entity @s Inventory[{Slot:1b}] run scoreboard players set #k6 ab_tmp 1
scoreboard players set #k7 ab_tmp 0
execute if data entity @s Inventory[{Slot:2b}] run scoreboard players set #k7 ab_tmp 1
scoreboard players set #k8 ab_tmp 0
execute if data entity @s Inventory[{Slot:3b}] run scoreboard players set #k8 ab_tmp 1
scoreboard players set #k9 ab_tmp 0
execute if data entity @s Inventory[{Slot:4b}] run scoreboard players set #k9 ab_tmp 1
scoreboard players set #k10 ab_tmp 0
execute if data entity @s Inventory[{Slot:8b}] run scoreboard players set #k10 ab_tmp 1
execute if score #k0 ab_tmp matches 0 run item replace entity @s armor.head with minecraft:iron_helmet{abyss_kit:1b,display:{Name:'{"text":"悬赏头盔","color":"gray","italic":false}'},Unbreakable:1b}
execute if score #k0 ab_tmp matches 1 run give @s minecraft:iron_helmet{abyss_kit:1b,display:{Name:'{"text":"悬赏头盔","color":"gray","italic":false}'},Unbreakable:1b} 1
execute if score #k1 ab_tmp matches 0 run item replace entity @s armor.chest with minecraft:iron_chestplate{abyss_kit:1b,display:{Name:'{"text":"悬赏胸甲","color":"gray","italic":false}'},Unbreakable:1b}
execute if score #k1 ab_tmp matches 1 run give @s minecraft:iron_chestplate{abyss_kit:1b,display:{Name:'{"text":"悬赏胸甲","color":"gray","italic":false}'},Unbreakable:1b} 1
execute if score #k2 ab_tmp matches 0 run item replace entity @s armor.legs with minecraft:iron_leggings{abyss_kit:1b,display:{Name:'{"text":"悬赏护腿","color":"gray","italic":false}'},Unbreakable:1b}
execute if score #k2 ab_tmp matches 1 run give @s minecraft:iron_leggings{abyss_kit:1b,display:{Name:'{"text":"悬赏护腿","color":"gray","italic":false}'},Unbreakable:1b} 1
execute if score #k3 ab_tmp matches 0 run item replace entity @s armor.feet with minecraft:iron_boots{abyss_kit:1b,display:{Name:'{"text":"悬赏战靴","color":"gray","italic":false}'},Unbreakable:1b}
execute if score #k3 ab_tmp matches 1 run give @s minecraft:iron_boots{abyss_kit:1b,display:{Name:'{"text":"悬赏战靴","color":"gray","italic":false}'},Unbreakable:1b} 1
execute if score #k4 ab_tmp matches 0 run item replace entity @s weapon.offhand with minecraft:shield{abyss_kit:1b,display:{Name:'{"text":"悬赏盾牌","color":"gray","italic":false}'},Unbreakable:1b}
execute if score #k4 ab_tmp matches 1 run give @s minecraft:shield{abyss_kit:1b,display:{Name:'{"text":"悬赏盾牌","color":"gray","italic":false}'},Unbreakable:1b} 1
execute if score #k5 ab_tmp matches 0 run item replace entity @s hotbar.0 with minecraft:iron_sword{abyss_kit:1b,display:{Name:'{"text":"悬赏之刃","color":"gold","italic":false}'},Unbreakable:1b,Enchantments:[{id:"minecraft:sharpness",lvl:1}]}
execute if score #k5 ab_tmp matches 1 run give @s minecraft:iron_sword{abyss_kit:1b,display:{Name:'{"text":"悬赏之刃","color":"gold","italic":false}'},Unbreakable:1b,Enchantments:[{id:"minecraft:sharpness",lvl:1}]} 1
execute if score #k6 ab_tmp matches 0 run item replace entity @s hotbar.1 with minecraft:bow{abyss_kit:1b,display:{Name:'{"text":"备用长弓","color":"gray","italic":false}'},Unbreakable:1b,Enchantments:[{id:"minecraft:power",lvl:1}]}
execute if score #k6 ab_tmp matches 1 run give @s minecraft:bow{abyss_kit:1b,display:{Name:'{"text":"备用长弓","color":"gray","italic":false}'},Unbreakable:1b,Enchantments:[{id:"minecraft:power",lvl:1}]} 1
execute if score #k7 ab_tmp matches 0 run item replace entity @s hotbar.2 with minecraft:golden_apple{abyss_kit:1b,display:{Name:'{"text":"深渊金苹果","color":"gold","italic":false}'}} 2
execute if score #k7 ab_tmp matches 1 run give @s minecraft:golden_apple{abyss_kit:1b,display:{Name:'{"text":"深渊金苹果","color":"gold","italic":false}'}} 2
execute if score #k8 ab_tmp matches 0 run item replace entity @s hotbar.3 with minecraft:cooked_beef{abyss_kit:1b,display:{Name:'{"text":"深渊口粮","color":"gold","italic":false}'}} 8
execute if score #k8 ab_tmp matches 1 run give @s minecraft:cooked_beef{abyss_kit:1b,display:{Name:'{"text":"深渊口粮","color":"gold","italic":false}'}} 8
execute if score #k9 ab_tmp matches 0 run item replace entity @s hotbar.4 with minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 24
execute if score #k9 ab_tmp matches 1 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 24
execute if score #k10 ab_tmp matches 0 run item replace entity @s hotbar.8 with minecraft:fishing_rod{abyss_kit:1b,display:{Name:'{"text":"余震符文","color":"aqua","italic":false}',Lore:['{"text":"右键：震荡波","color":"gray","italic":false}','{"text":"基础：4 伤 / 4 格 / 5 秒冷却","color":"gray","italic":false}','{"text":"升级上限：10 伤 / 6 格 / 3 秒","color":"gray","italic":false}']},Unbreakable:1b}
execute if score #k10 ab_tmp matches 1 run give @s minecraft:fishing_rod{abyss_kit:1b,display:{Name:'{"text":"余震符文","color":"aqua","italic":false}',Lore:['{"text":"右键：震荡波","color":"gray","italic":false}','{"text":"基础：4 伤 / 4 格 / 5 秒冷却","color":"gray","italic":false}','{"text":"升级上限：10 伤 / 6 格 / 3 秒","color":"gray","italic":false}']},Unbreakable:1b} 1
