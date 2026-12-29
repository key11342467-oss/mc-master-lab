# B10 祭坛长出一寸：水（置已长出标记 → 放结构 → 按词播报 raised）
scoreboard players set #raised_water ab_waltar 1
function abyss:word_altar/place/water
execute if score #wa_word ab_waltar matches 4 run tellraw @s {"text":"祭坛收下去，水长出一寸。","color":"green"}
execute if score #wa_word ab_waltar matches 5 run tellraw @s {"text":"祭坛收下竟，水长出一寸。","color":"green"}
execute if score #wa_word ab_waltar matches 6 run tellraw @s {"text":"祭坛收下歇，水长出一寸。","color":"green"}
playsound minecraft:block.beacon.activate master @s ~ ~ ~ 0.6 1.2
