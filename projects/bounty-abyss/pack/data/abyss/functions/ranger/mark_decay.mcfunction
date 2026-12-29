# C3-3 猎印衰减（每 20 tick 调用一次）：剩余秒 -1，归零去 tag
execute as @e[tag=ab_mark] run scoreboard players remove @s ab_mark 1
execute as @e[tag=ab_mark] if score @s ab_mark matches ..0 run tag @s remove ab_mark
