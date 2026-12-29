# C4 W2 契约候选：三槽全空时按日期哈希生成 3 个不重复候选（1..5；觉醒 N7 后 1..10）
# base = day % cap；候选 = base+1, base+2, base+3（超过 cap 回绕）；day 未注入回退 20261229
scoreboard players set #t1 ab_tmp 5
execute if entity @s[tag=ab_unlock_7] run scoreboard players set #t1 ab_tmp 10
scoreboard players set #t2 ab_tmp 20261229
execute if score #daily ab_day matches 20000101..29991231 run scoreboard players operation #t2 ab_tmp = #daily ab_day
scoreboard players operation #t3 ab_tmp = #t2 ab_tmp
scoreboard players operation #t3 ab_tmp %= #t1 ab_tmp
scoreboard players operation #t2 ab_tmp = #t3 ab_tmp
scoreboard players add #t2 ab_tmp 1
scoreboard players operation @s ab_ct_offer1 = #t2 ab_tmp
scoreboard players operation #t2 ab_tmp = #t3 ab_tmp
scoreboard players add #t2 ab_tmp 2
execute if score #t2 ab_tmp > #t1 ab_tmp run scoreboard players operation #t2 ab_tmp -= #t1 ab_tmp
scoreboard players operation @s ab_ct_offer2 = #t2 ab_tmp
scoreboard players operation #t2 ab_tmp = #t3 ab_tmp
scoreboard players add #t2 ab_tmp 3
execute if score #t2 ab_tmp > #t1 ab_tmp run scoreboard players operation #t2 ab_tmp -= #t1 ab_tmp
scoreboard players operation @s ab_ct_offer3 = #t2 ab_tmp
