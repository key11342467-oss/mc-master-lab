# B10 祭坛投词后果：桥（已长出只回执；无论首次/重复都消耗持字）
execute if score #raised_bridge ab_waltar matches 1 run function abyss:word_altar/again/bridge
execute if score #raised_bridge ab_waltar matches 0 run function abyss:word_altar/raise/bridge
scoreboard players set @s ab_waltar 0
