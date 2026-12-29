# C3-3 续弦（卡 32）：每 3 击杀（2 级每 2 击杀）回复 1 支箭
scoreboard players set #t1 ab_tmp 0
execute if score #run ab_lv32 matches 1 run scoreboard players operation #t1 ab_tmp = #run ab_kills
execute if score #run ab_lv32 matches 1 run scoreboard players set #t2 ab_tmp 3
execute if score #run ab_lv32 matches 1 run scoreboard players operation #t1 ab_tmp %= #t2 ab_tmp
execute if score #run ab_lv32 matches 1 if score #t1 ab_tmp matches 0 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 1
execute if score #run ab_lv32 matches 2 run scoreboard players operation #t1 ab_tmp = #run ab_kills
execute if score #run ab_lv32 matches 2 run scoreboard players set #t2 ab_tmp 2
execute if score #run ab_lv32 matches 2 run scoreboard players operation #t1 ab_tmp %= #t2 ab_tmp
execute if score #run ab_lv32 matches 2 if score #t1 ab_tmp matches 0 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 1
