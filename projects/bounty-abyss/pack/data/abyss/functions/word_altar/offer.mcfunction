# B10 祭坛投词入口：/trigger ab_altar set 1 或右键祭坛 interaction（进度 altar_offer）
# 顺序敏感：先判空手（empty），再判持字（offer_word 末尾清 @s ab_waltar）
execute unless score @s ab_waltar matches 1..11 run function abyss:word_altar/empty
execute if score @s ab_waltar matches 1..11 run function abyss:word_altar/offer_word
