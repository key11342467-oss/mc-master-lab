scoreboard players operation #t1 ab_tmp = #run ab_kills
scoreboard players set #t2 ab_tmp 6
scoreboard players operation #t1 ab_tmp %= #t2 ab_tmp
execute if score #t1 ab_tmp matches 0 if score #run ab_class matches 2 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 2
