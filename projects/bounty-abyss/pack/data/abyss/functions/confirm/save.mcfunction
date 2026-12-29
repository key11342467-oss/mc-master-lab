# B5 确认协议 save：局内（ab_phase 1..6）静默登记；局外只提示
execute if score #run ab_phase matches 1..6 run function abyss:confirm/record
execute unless score #run ab_phase matches 1..6 run tellraw @s {"text":"不是说话的时候——先回营地开一局，进了房再说。","color":"gray"}
