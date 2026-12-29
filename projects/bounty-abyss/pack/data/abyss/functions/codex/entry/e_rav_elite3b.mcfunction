# 图鉴 enemy/rav_elite3b：精英·永夜掠食者（首见 +2 印记；N5 古碑拓片再 +1）
tag @s add ab_cx_e_rav_elite3b
scoreboard players add @s ab_codex_count 1
scoreboard players add @s ab_codex_e 1
scoreboard players add @s ab_marks 2
# N5 古碑拓片（tag 镜像）：首见印记 +1
execute if entity @s[tag=ab_unlock_5] run scoreboard players add @s ab_marks 1
tellraw @s [{"text":"[图鉴新条目] ","color":"light_purple","bold":true},{"text":"精英·永夜掠食者","color":"white","bold":true},{"text":"  首见 +","color":"gray"},{"text":"2","color":"white"},{"text":" 印记","color":"gray"}]
