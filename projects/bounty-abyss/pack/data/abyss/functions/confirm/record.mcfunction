# B5 确认协议：把 @s ab_word 记到当前房（静默；不发消息、不放音效）
execute if score #run ab_room matches 1 run scoreboard players operation #cw1 ab_confirm = @s ab_word
execute if score #run ab_room matches 2 run scoreboard players operation #cw2 ab_confirm = @s ab_word
execute if score #run ab_room matches 3 run scoreboard players operation #cw3 ab_confirm = @s ab_word
execute if score #run ab_room matches 4 run scoreboard players operation #cw5 ab_confirm = @s ab_word
execute if score #run ab_room matches 5 run scoreboard players operation #cw6 ab_confirm = @s ab_word
execute if score #run ab_room matches 6 run scoreboard players operation #cw7 ab_confirm = @s ab_word
execute if score #run ab_room matches 7 run scoreboard players operation #cw8 ab_confirm = @s ab_word
execute if score #run ab_room matches 8 run scoreboard players operation #cw4 ab_confirm = @s ab_word
execute if score #run ab_room matches 9 run scoreboard players operation #cw9 ab_confirm = @s ab_word
execute unless score #run ab_room matches 1..9 run tellraw @s {"text":"不是说话的时候——先回营地开一局，进了房再说。","color":"gray"}
