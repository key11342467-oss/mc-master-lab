# B10 祭坛长出一寸：路（置已长出标记 → 放结构 → 按词播报 raised）
scoreboard players set #raised_road ab_waltar 1
function abyss:word_altar/place/road
execute if score #wa_word ab_waltar matches 7 run tellraw @s {"text":"祭坛收下章，路长出一寸。","color":"green"}
execute if score #wa_word ab_waltar matches 8 run tellraw @s {"text":"祭坛收下取，路长出一寸。","color":"green"}
execute if score #wa_word ab_waltar matches 9 run tellraw @s {"text":"祭坛收下物，路长出一寸。","color":"green"}
execute if score #wa_word ab_waltar matches 10 run tellraw @s {"text":"祭坛收下伏，路长出一寸。","color":"green"}
execute if score #wa_word ab_waltar matches 11 run tellraw @s {"text":"祭坛收下刃，路长出一寸。","color":"green"}
playsound minecraft:block.beacon.activate master @s ~ ~ ~ 0.6 1.2
