# B10 祭坛投词：水已有一寸，不再重铺
execute if score #wa_word ab_waltar matches 4 run tellraw @s {"text":"祭坛收下去，水已有一寸，不再长。","color":"gray"}
execute if score #wa_word ab_waltar matches 5 run tellraw @s {"text":"祭坛收下竟，水已有一寸，不再长。","color":"gray"}
execute if score #wa_word ab_waltar matches 6 run tellraw @s {"text":"祭坛收下歇，水已有一寸，不再长。","color":"gray"}
