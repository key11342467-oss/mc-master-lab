# C4 W2 契约落盘回执：@s ab_contract 已写入后播报并刷新契约页
execute if score @s ab_contract matches 1 run tellraw @s [{"text":"[契约] ","color":"gold","bold":true},{"text":"已选择：","color":"gray"},{"text":"薄暮","color":"white","bold":true},{"text":" — 敌人移速 +30%，金币收益 +40%。","color":"gray"}]
execute if score @s ab_contract matches 2 run tellraw @s [{"text":"[契约] ","color":"gold","bold":true},{"text":"已选择：","color":"gray"},{"text":"丰饶","color":"white","bold":true},{"text":" — 精英房、存在安抚与事件的遗物回报各多 1 件；敌人生命 +25%。","color":"gray"}]
execute if score @s ab_contract matches 3 run tellraw @s [{"text":"[契约] ","color":"gold","bold":true},{"text":"已选择：","color":"gray"},{"text":"贫困","color":"white","bold":true},{"text":" — 商店不能购买；选牌改为 4 选 1。","color":"gray"}]
execute if score @s ab_contract matches 4 run tellraw @s [{"text":"[契约] ","color":"gold","bold":true},{"text":"已选择：","color":"gray"},{"text":"猎杀","color":"white","bold":true},{"text":" — 精英词缀 +1；印记收益 ×1.5（向上取整）。","color":"gray"}]
execute if score @s ab_contract matches 5 run tellraw @s [{"text":"[契约] ","color":"gold","bold":true},{"text":"已选择：","color":"gray"},{"text":"复苏","color":"white","bold":true},{"text":" — 每幕一次：生命掉到三成以下时自动回复 8 生命；首领生命 +30%。","color":"gray"}]
execute if score @s ab_contract matches 6 run tellraw @s [{"text":"[契约] ","color":"gold","bold":true},{"text":"已选择：","color":"gray"},{"text":"重赏","color":"white","bold":true},{"text":" — 战斗与精英房金币 +50%；商店价格 +50%。","color":"gray"}]
execute if score @s ab_contract matches 7 run tellraw @s [{"text":"[契约] ","color":"gold","bold":true},{"text":"已选择：","color":"gray"},{"text":"轻装","color":"white","bold":true},{"text":" — 最大生命 -6；全部主动技能冷却缩短 15 tick。","color":"gray"}]
execute if score @s ab_contract matches 8 run tellraw @s [{"text":"[契约] ","color":"gold","bold":true},{"text":"已选择：","color":"gray"},{"text":"增援","color":"white","bold":true},{"text":" — 每波每种敌人多 1 只；每波清空金币 +4。","color":"gray"}]
execute if score @s ab_contract matches 9 run tellraw @s [{"text":"[契约] ","color":"gold","bold":true},{"text":"已选择：","color":"gray"},{"text":"偷闲","color":"white","bold":true},{"text":" — 休整回复减半；每幕开始时获得 6 金币。","color":"gray"}]
execute if score @s ab_contract matches 10 run tellraw @s [{"text":"[契约] ","color":"gold","bold":true},{"text":"已选择：","color":"gray"},{"text":"贪利","color":"white","bold":true},{"text":" — 每击杀 1 个敌人获得 1 金币；每幕开始时失去 2 生命。","color":"gray"}]
playsound minecraft:block.amethyst_block.chime master @s ~ ~ ~ 0.6 1.2
function abyss:contract/show
