# B10 读碑掉词：第 12 碑（由 stele/read/12 在题名之后调用，#st_read 是条目编号）
scoreboard players set #wa_fresh ab_waltar 0
function abyss:word_altar/read_map
execute if score #wa_word ab_waltar matches 1.. if score #worn12 ab_waltar matches 1 run function abyss:word_altar/worn
execute if score #wa_word ab_waltar matches 1.. if score #worn12 ab_waltar matches 0 if score @s ab_waltar matches 1.. run function abyss:word_altar/full
execute if score #wa_word ab_waltar matches 1.. if score #worn12 ab_waltar matches 0 unless score @s ab_waltar matches 1.. run scoreboard players set #wa_fresh ab_waltar 1
execute if score #wa_fresh ab_waltar matches 1 run scoreboard players set #worn12 ab_waltar 1
execute if score #wa_fresh ab_waltar matches 1 run function abyss:word_altar/drop
