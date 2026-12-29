# C3-3 连珠（卡 39）：本次施放若消耗蓄能（#vl=1）则清零，否则计数 +1（封顶 3）
execute if score #vl ab_tmp matches 1 run scoreboard players set #run ab_lz 0
execute if score #vl ab_tmp matches 0 if score #run ab_lz matches ..2 run scoreboard players add #run ab_lz 1
