# C3-3 游侠波始：被动「远目」0 箭补到 8 支；重置回风匣每波补箭旗标（9/15 波始发箭已先结算）
function abyss:ranger/count_arrows
scoreboard players set #ok ab_tmp 0
execute if score #run ab_arrows matches 0 run scoreboard players set #ok ab_tmp 1
execute if score #ok ab_tmp matches 1 run scoreboard players set #run ab_arrows 8
execute if score #ok ab_tmp matches 1 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 8
scoreboard players set #refill17 ab_relic17 0
