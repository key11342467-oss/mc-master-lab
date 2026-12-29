# B10 祭坛投词后果：水（已长出只回执；无论首次/重复都消耗持字）
execute if score #raised_water ab_waltar matches 1 run function abyss:word_altar/again/water
execute if score #raised_water ab_waltar matches 0 run function abyss:word_altar/raise/water
scoreboard players set @s ab_waltar 0
