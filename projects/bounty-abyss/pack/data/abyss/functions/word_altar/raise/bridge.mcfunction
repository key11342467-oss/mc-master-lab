# B10 祭坛长出一寸：桥（置已长出标记 → 放结构 → 按词播报 raised）
scoreboard players set #raised_bridge ab_waltar 1
function abyss:word_altar/place/bridge
execute if score #wa_word ab_waltar matches 1 run tellraw @s {"text":"祭坛收下字，桥长出一寸。","color":"green"}
execute if score #wa_word ab_waltar matches 2 run tellraw @s {"text":"祭坛收下遇，桥长出一寸。","color":"green"}
execute if score #wa_word ab_waltar matches 3 run tellraw @s {"text":"祭坛收下遗，桥长出一寸。","color":"green"}
playsound minecraft:block.beacon.activate master @s ~ ~ ~ 0.6 1.2
