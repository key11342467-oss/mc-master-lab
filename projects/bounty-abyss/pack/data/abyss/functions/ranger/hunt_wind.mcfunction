# C3-3 猎风（卡 33）：每次击杀 ab_cd2 -10 tick/级，剩余冷却不低过 30 tick
scoreboard players set #t1 ab_tmp 10
scoreboard players operation #t1 ab_tmp *= #run ab_lv33
scoreboard players operation #t2 ab_tmp = #run ab_cd2
scoreboard players operation #t2 ab_tmp -= #t1 ab_tmp
execute if score #run ab_cd2 matches 31.. if score #t2 ab_tmp matches ..29 run scoreboard players set #t2 ab_tmp 30
execute if score #run ab_cd2 matches 31.. run scoreboard players operation #run ab_cd2 = #t2 ab_tmp
