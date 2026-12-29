scoreboard players set #run ab_beat 0
# Cards 9 / 20 / 26: buffs at wave start
execute if score #run ab_lv9 matches 1 run effect give @s minecraft:absorption 120 0 true
execute if score #run ab_lv9 matches 2 run effect give @s minecraft:absorption 120 1 true
execute if score #run ab_lv20 matches 1 run effect give @s minecraft:strength 8 0 true
execute if score #run ab_lv20 matches 2 run effect give @s minecraft:strength 10 1 true
execute if score #run ab_lv26 matches 1 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 4
execute if score #run ab_lv26 matches 2 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 8
execute if score #run ab_relic9 matches 1 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 3
execute if score #run ab_relic15 matches 1 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 2
execute if score #run ab_relic9 matches 1 run scoreboard players add @s ab_gold 1
execute if score #run ab_relic9 matches 1 run scoreboard players add #run ab_gold_total 1
execute if score #run ab_relic15 matches 1 run scoreboard players add @s ab_gold 2
execute if score #run ab_relic15 matches 1 run scoreboard players add #run ab_gold_total 2
scoreboard players set #refill17 ab_relic17 0
execute if score #run ab_class matches 2 run function abyss:ranger/wave_start
