# C4 W2 觉醒祭坛落账：#t=节点号；双写 tag @s add ab_unlock_N 与 @s ab_unlock_mask += 2^(N-1)
execute if score #t ab_tmp matches 1 run scoreboard players add @s ab_unlock_mask 1
execute if score #t ab_tmp matches 1 run tag @s add ab_unlock_1
execute if score #t ab_tmp matches 1 run tellraw @s [{"text":"[觉醒] ","color":"gold","bold":true},{"text":"N1 启程","color":"green","bold":true},{"text":" — 每局起始金币 +4","color":"gray"}]
execute if score #t ab_tmp matches 2 run scoreboard players remove @s ab_marks 15
execute if score #t ab_tmp matches 2 run scoreboard players add @s ab_unlock_mask 2
execute if score #t ab_tmp matches 2 run tag @s add ab_unlock_2
execute if score #t ab_tmp matches 2 run tellraw @s [{"text":"[觉醒] ","color":"gold","bold":true},{"text":"N2 拾荒手","color":"green","bold":true},{"text":" — 每阶段结算金币 +2","color":"gray"}]
execute if score #t ab_tmp matches 3 run scoreboard players remove @s ab_marks 30
execute if score #t ab_tmp matches 3 run scoreboard players add @s ab_unlock_mask 4
execute if score #t ab_tmp matches 3 run tag @s add ab_unlock_3
execute if score #t ab_tmp matches 3 run tellraw @s [{"text":"[觉醒] ","color":"gold","bold":true},{"text":"N3 第二枚箭袋","color":"green","bold":true},{"text":" — 解锁游侠","color":"gray"}]
execute if score #t ab_tmp matches 4 run scoreboard players remove @s ab_marks 50
execute if score #t ab_tmp matches 4 run scoreboard players add @s ab_unlock_mask 8
execute if score #t ab_tmp matches 4 run tag @s add ab_unlock_4
execute if score #t ab_tmp matches 4 run tellraw @s [{"text":"[觉醒] ","color":"gold","bold":true},{"text":"N4 旧牌匣","color":"green","bold":true},{"text":" — 每局首次重抽免费","color":"gray"}]
execute if score #t ab_tmp matches 5 run scoreboard players remove @s ab_marks 70
execute if score #t ab_tmp matches 5 run scoreboard players add @s ab_unlock_mask 16
execute if score #t ab_tmp matches 5 run tag @s add ab_unlock_5
execute if score #t ab_tmp matches 5 run tellraw @s [{"text":"[觉醒] ","color":"gold","bold":true},{"text":"N5 古碑拓片","color":"green","bold":true},{"text":" — 每局开局 1 张随机秘卷；图鉴首见印记 +1","color":"gray"}]
execute if score #t ab_tmp matches 6 run scoreboard players remove @s ab_marks 90
execute if score #t ab_tmp matches 6 run scoreboard players add @s ab_unlock_mask 32
execute if score #t ab_tmp matches 6 run tag @s add ab_unlock_6
execute if score #t ab_tmp matches 6 run tellraw @s [{"text":"[觉醒] ","color":"gold","bold":true},{"text":"N6 复燃之羽","color":"green","bold":true},{"text":" — 每局一次：生命≤25% 时回复 8 生命 + 吸收 II 6 秒","color":"gray"}]
execute if score #t ab_tmp matches 7 run scoreboard players remove @s ab_marks 110
execute if score #t ab_tmp matches 7 run scoreboard players add @s ab_unlock_mask 64
execute if score #t ab_tmp matches 7 run tag @s add ab_unlock_7
execute if score #t ab_tmp matches 7 run tellraw @s [{"text":"[觉醒] ","color":"gold","bold":true},{"text":"N7 日晷","color":"green","bold":true},{"text":" — 每日首胜印记 +5 → +8；解锁契约 6–10","color":"gray"}]
execute if score #t ab_tmp matches 8 run scoreboard players remove @s ab_marks 135
execute if score #t ab_tmp matches 8 run scoreboard players add @s ab_unlock_mask 128
execute if score #t ab_tmp matches 8 run tag @s add ab_unlock_8
execute if score #t ab_tmp matches 8 run tellraw @s [{"text":"[觉醒] ","color":"gold","bold":true},{"text":"N8 回声室","color":"green","bold":true},{"text":" — 解锁隐藏曲目 2 首 + Boss 三阶段变奏 + 营地留声机","color":"gray"},{"text":" · 待 C5","color":"dark_gray"}]
playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.8 1.2
function abyss:unlock/show
