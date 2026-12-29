# B10 祭坛投词：把玩家持字展开到临时 #wa_word，再按固定表分派到桥 / 水 / 路
scoreboard players set #wa_word ab_waltar 0
execute if score @s ab_waltar matches 1 run scoreboard players set #wa_word ab_waltar 1
execute if score @s ab_waltar matches 2 run scoreboard players set #wa_word ab_waltar 2
execute if score @s ab_waltar matches 3 run scoreboard players set #wa_word ab_waltar 3
execute if score @s ab_waltar matches 4 run scoreboard players set #wa_word ab_waltar 4
execute if score @s ab_waltar matches 5 run scoreboard players set #wa_word ab_waltar 5
execute if score @s ab_waltar matches 6 run scoreboard players set #wa_word ab_waltar 6
execute if score @s ab_waltar matches 7 run scoreboard players set #wa_word ab_waltar 7
execute if score @s ab_waltar matches 8 run scoreboard players set #wa_word ab_waltar 8
execute if score @s ab_waltar matches 9 run scoreboard players set #wa_word ab_waltar 9
execute if score @s ab_waltar matches 10 run scoreboard players set #wa_word ab_waltar 10
execute if score @s ab_waltar matches 11 run scoreboard players set #wa_word ab_waltar 11
execute if score #wa_word ab_waltar matches 1..3 run function abyss:word_altar/offer/bridge
execute if score #wa_word ab_waltar matches 4..6 run function abyss:word_altar/offer/water
execute if score #wa_word ab_waltar matches 7..11 run function abyss:word_altar/offer/road
