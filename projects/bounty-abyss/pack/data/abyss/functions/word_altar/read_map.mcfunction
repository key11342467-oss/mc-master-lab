# B10 读碑掉词：按碑条目家族末字的词编号写入 #wa_word（0 未知；11 词来自 stele.families 末字）
scoreboard players set #wa_word ab_waltar 0
execute if score #st_read ab_stele matches 1..4 run scoreboard players set #wa_word ab_waltar 1
execute if score #st_read ab_stele matches 5..10 run scoreboard players set #wa_word ab_waltar 5
execute if score #st_read ab_stele matches 11..16 run scoreboard players set #wa_word ab_waltar 4
execute if score #st_read ab_stele matches 17..19 run scoreboard players set #wa_word ab_waltar 7
execute if score #st_read ab_stele matches 20..31 run scoreboard players set #wa_word ab_waltar 8
execute if score #st_read ab_stele matches 32..55 run scoreboard players set #wa_word ab_waltar 2
execute if score #st_read ab_stele matches 56..79 run scoreboard players set #wa_word ab_waltar 3
execute if score #st_read ab_stele matches 80..81 run scoreboard players set #wa_word ab_waltar 9
execute if score #st_read ab_stele matches 82..83 run scoreboard players set #wa_word ab_waltar 10
execute if score #st_read ab_stele matches 84..85 run scoreboard players set #wa_word ab_waltar 6
execute if score #st_read ab_stele matches 86..87 run scoreboard players set #wa_word ab_waltar 11
