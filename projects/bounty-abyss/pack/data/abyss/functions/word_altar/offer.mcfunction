# B10 祭坛投词入口：/trigger ab_altar set 1 或右键祭坛 interaction（进度 altar_offer）
execute if score @s ab_waltar matches 1..11 run function abyss:word_altar/offer_word
execute unless score @s ab_waltar matches 1..11 run function abyss:word_altar/empty
