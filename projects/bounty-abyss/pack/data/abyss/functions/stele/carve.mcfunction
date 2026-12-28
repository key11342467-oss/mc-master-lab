# 刻碑：按 #st_mode 选碑（choose）→ 兜底白碑 → 最新槽 #run ab_head 推进（1..12 循环）→ 写入 #stK → 全量重绘
scoreboard players set #st_sel ab_stele 0
function abyss:stele/choose
execute if score #st_sel ab_stele matches 0 run scoreboard players set #st_sel ab_stele 1
scoreboard players add #run ab_head 1
execute if score #run ab_head matches 13.. run scoreboard players set #run ab_head 1
execute if score #run ab_head matches 1 run scoreboard players operation #st1 ab_stele = #st_sel ab_stele
execute if score #run ab_head matches 2 run scoreboard players operation #st2 ab_stele = #st_sel ab_stele
execute if score #run ab_head matches 3 run scoreboard players operation #st3 ab_stele = #st_sel ab_stele
execute if score #run ab_head matches 4 run scoreboard players operation #st4 ab_stele = #st_sel ab_stele
execute if score #run ab_head matches 5 run scoreboard players operation #st5 ab_stele = #st_sel ab_stele
execute if score #run ab_head matches 6 run scoreboard players operation #st6 ab_stele = #st_sel ab_stele
execute if score #run ab_head matches 7 run scoreboard players operation #st7 ab_stele = #st_sel ab_stele
execute if score #run ab_head matches 8 run scoreboard players operation #st8 ab_stele = #st_sel ab_stele
execute if score #run ab_head matches 9 run scoreboard players operation #st9 ab_stele = #st_sel ab_stele
execute if score #run ab_head matches 10 run scoreboard players operation #st10 ab_stele = #st_sel ab_stele
execute if score #run ab_head matches 11 run scoreboard players operation #st11 ab_stele = #st_sel ab_stele
execute if score #run ab_head matches 12 run scoreboard players operation #st12 ab_stele = #st_sel ab_stele
scoreboard players operation #run ab_last_stele = #run ab_head
function abyss:echo/record
function abyss:stele/paint_all
