# C3-3 回风匣（遗物 17）：每波首次箭矢少于 below 时补到 to（按当前数量补足）
execute if score #run ab_relic17 matches 1 if score #refill17 ab_relic17 matches 0 run function abyss:ranger/count_arrows
scoreboard players set #ok ab_tmp 0
execute if score #run ab_relic17 matches 1 if score #refill17 ab_relic17 matches 0 if score #run ab_arrows matches ..3 run scoreboard players set #ok ab_tmp 1
execute if score #ok ab_tmp matches 1 if score #run ab_arrows matches 0 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 8
execute if score #ok ab_tmp matches 1 if score #run ab_arrows matches 1 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 7
execute if score #ok ab_tmp matches 1 if score #run ab_arrows matches 2 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 6
execute if score #ok ab_tmp matches 1 if score #run ab_arrows matches 3 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 5
execute if score #ok ab_tmp matches 1 run scoreboard players set #run ab_arrows 8
execute if score #ok ab_tmp matches 1 run scoreboard players set #refill17 ab_relic17 1
