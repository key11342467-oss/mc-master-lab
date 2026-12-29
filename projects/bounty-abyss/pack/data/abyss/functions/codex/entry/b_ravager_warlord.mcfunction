# 图鉴 boss/ravager_warlord：劫掠督军（首见 +3 印记；N5 古碑拓片再 +1）
tag @s add ab_cx_b_ravager_warlord
scoreboard players add @s ab_codex_count 1
scoreboard players add @s ab_codex_b 1
scoreboard players add @s ab_marks 3
# N5 古碑拓片（tag 镜像）：首见印记 +1
execute if entity @s[tag=ab_unlock_5] run scoreboard players add @s ab_marks 1
tellraw @s [{"text":"[图鉴新条目] ","color":"light_purple","bold":true},{"text":"劫掠督军","color":"white","bold":true},{"text":"  首见 +","color":"gray"},{"text":"3","color":"white"},{"text":" 印记","color":"gray"}]
