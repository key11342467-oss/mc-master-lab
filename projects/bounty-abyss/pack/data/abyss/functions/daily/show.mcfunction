# C4 W3 日晷页（≤11 行）：右键进度 abyss:daily_open 的奖励函数；首行 revoke 以便重复触发
advancement revoke @s only abyss:daily_open
# 与 daily/apply 共用同一段生成代码：ensure + 日期哈希（#d1/#d2/#d3）
function abyss:daily/ensure
scoreboard players operation #t1 ab_tmp = #daily ab_day
scoreboard players set #t2 ab_tmp 9973
scoreboard players operation #t1 ab_tmp %= #t2 ab_tmp
scoreboard players operation #t2 ab_tmp = #t1 ab_tmp
scoreboard players operation #t2 ab_tmp *= #t1 ab_tmp
scoreboard players set #t3 ab_tmp 100
scoreboard players operation #d1 ab_tmp = #t2 ab_tmp
scoreboard players operation #d1 ab_tmp /= #t3 ab_tmp
scoreboard players operation #d1 ab_tmp += #t1 ab_tmp
scoreboard players set #t3 ab_tmp 10
scoreboard players operation #d1 ab_tmp %= #t3 ab_tmp
scoreboard players add #d1 ab_tmp 1
scoreboard players set #t3 ab_tmp 1000
scoreboard players operation #d2 ab_tmp = #t2 ab_tmp
scoreboard players operation #d2 ab_tmp /= #t3 ab_tmp
scoreboard players set #t3 ab_tmp 4
scoreboard players operation #d2 ab_tmp %= #t3 ab_tmp
scoreboard players add #d2 ab_tmp 1
scoreboard players set #t3 ab_tmp 10000
scoreboard players operation #d3 ab_tmp = #t2 ab_tmp
scoreboard players operation #d3 ab_tmp /= #t3 ab_tmp
scoreboard players set #t3 ab_tmp 4
scoreboard players operation #d3 ab_tmp %= #t3 ab_tmp
scoreboard players add #d3 ab_tmp 1
tellraw @s [{"text":"◆ ","color":"aqua"},{"text":"日晷 · 每日深渊 ","color":"aqua","bold":true},{"text":"日期 ","color":"gray"},{"score":{"name":"#daily","objective":"ab_day"}}]
execute if score #d1 ab_tmp matches 1 run tellraw @s [{"text":"契约 ","color":"gold"},{"text":"薄暮","color":"white","bold":true},{"text":"（契约 1） ","color":"dark_gray"},{"text":"敌人移速 +30%，金币收益 +40%。","color":"gray"}]
execute if score #d1 ab_tmp matches 2 run tellraw @s [{"text":"契约 ","color":"gold"},{"text":"丰饶","color":"white","bold":true},{"text":"（契约 2） ","color":"dark_gray"},{"text":"精英房、存在安抚与事件的遗物回报各多 1 件；敌人生命 +25%。","color":"gray"}]
execute if score #d1 ab_tmp matches 3 run tellraw @s [{"text":"契约 ","color":"gold"},{"text":"贫困","color":"white","bold":true},{"text":"（契约 3） ","color":"dark_gray"},{"text":"商店不能购买；选牌改为 4 选 1。","color":"gray"}]
execute if score #d1 ab_tmp matches 4 run tellraw @s [{"text":"契约 ","color":"gold"},{"text":"猎杀","color":"white","bold":true},{"text":"（契约 4） ","color":"dark_gray"},{"text":"精英词缀 +1；印记收益 ×1.5（向上取整）。","color":"gray"}]
execute if score #d1 ab_tmp matches 5 run tellraw @s [{"text":"契约 ","color":"gold"},{"text":"复苏","color":"white","bold":true},{"text":"（契约 5） ","color":"dark_gray"},{"text":"每幕一次：生命掉到三成以下时自动回复 8 生命；首领生命 +30%。","color":"gray"}]
execute if score #d1 ab_tmp matches 6 run tellraw @s [{"text":"契约 ","color":"gold"},{"text":"重赏","color":"white","bold":true},{"text":"（契约 6） ","color":"dark_gray"},{"text":"战斗与精英房金币 +50%；商店价格 +50%。","color":"gray"}]
execute if score #d1 ab_tmp matches 7 run tellraw @s [{"text":"契约 ","color":"gold"},{"text":"轻装","color":"white","bold":true},{"text":"（契约 7） ","color":"dark_gray"},{"text":"最大生命 -6；全部主动技能冷却缩短 15 tick。","color":"gray"}]
execute if score #d1 ab_tmp matches 8 run tellraw @s [{"text":"契约 ","color":"gold"},{"text":"增援","color":"white","bold":true},{"text":"（契约 8） ","color":"dark_gray"},{"text":"每波每种敌人多 1 只；每波清空金币 +4。","color":"gray"}]
execute if score #d1 ab_tmp matches 9 run tellraw @s [{"text":"契约 ","color":"gold"},{"text":"偷闲","color":"white","bold":true},{"text":"（契约 9） ","color":"dark_gray"},{"text":"休整回复减半；每幕开始时获得 6 金币。","color":"gray"}]
execute if score #d1 ab_tmp matches 10 run tellraw @s [{"text":"契约 ","color":"gold"},{"text":"贪利","color":"white","bold":true},{"text":"（契约 10） ","color":"dark_gray"},{"text":"每击杀 1 个敌人获得 1 金币；每幕开始时失去 2 生命。","color":"gray"}]
execute if score #d2 ab_tmp matches 1 run tellraw @s [{"text":"利 ","color":"green"},{"text":"金穗","color":"green","bold":true},{"text":" · ","color":"dark_gray"},{"text":"金币获取 ×1.3","color":"gray"}]
execute if score #d2 ab_tmp matches 2 run tellraw @s [{"text":"利 ","color":"green"},{"text":"丰碑","color":"green","bold":true},{"text":" · ","color":"dark_gray"},{"text":"每阶段结算印记 +1","color":"gray"}]
execute if score #d2 ab_tmp matches 3 run tellraw @s [{"text":"利 ","color":"green"},{"text":"轻盈","color":"green","bold":true},{"text":" · ","color":"dark_gray"},{"text":"每阶段开始获得速度 II 60 秒","color":"gray"}]
execute if score #d2 ab_tmp matches 4 run tellraw @s [{"text":"利 ","color":"green"},{"text":"先手","color":"green","bold":true},{"text":" · ","color":"dark_gray"},{"text":"每阶段开始获得 1 张随机秘卷","color":"gray"}]
execute if score #d3 ab_tmp matches 1 run tellraw @s [{"text":"弊 ","color":"red"},{"text":"枯水","color":"red","bold":true},{"text":" · ","color":"dark_gray"},{"text":"金币获取 ×0.7","color":"gray"}]
execute if score #d3 ab_tmp matches 2 run tellraw @s [{"text":"弊 ","color":"red"},{"text":"荒芜","color":"red","bold":true},{"text":" · ","color":"dark_gray"},{"text":"每阶段结算印记 -1（下限 0）","color":"gray"}]
execute if score #d3 ab_tmp matches 3 run tellraw @s [{"text":"弊 ","color":"red"},{"text":"孤勇","color":"red","bold":true},{"text":" · ","color":"dark_gray"},{"text":"重抽价格 +2 金","color":"gray"}]
execute if score #d3 ab_tmp matches 4 run tellraw @s [{"text":"弊 ","color":"red"},{"text":"迟滞","color":"red","bold":true},{"text":" · ","color":"dark_gray"},{"text":"每阶段开始获得缓慢 I 30 秒","color":"gray"}]
tellraw @s [{"text":"今日最佳 ","color":"gray"},{"score":{"name":"@s","objective":"ab_daily_today"}},{"text":" · 历史最佳 ","color":"gray"},{"score":{"name":"@s","objective":"ab_daily_best"}},{"text":"（","color":"dark_gray"},{"score":{"name":"@s","objective":"ab_daily_bestd"}},{"text":"）","color":"dark_gray"}]
execute unless entity @s[tag=ab_unlock_7] if score @s ab_daily_clear = #daily ab_day run tellraw @s [{"text":"首胜 ","color":"gray"},{"text":"已领","color":"green"},{"text":"（+5 印记）","color":"gray"}]
execute unless entity @s[tag=ab_unlock_7] unless score @s ab_daily_clear = #daily ab_day run tellraw @s [{"text":"首胜 ","color":"gray"},{"text":"未领","color":"yellow"},{"text":"（+5 印记）","color":"gray"}]
execute if entity @s[tag=ab_unlock_7] if score @s ab_daily_clear = #daily ab_day run tellraw @s [{"text":"首胜 ","color":"gray"},{"text":"已领","color":"green"},{"text":"（+8 印记）","color":"gray"}]
execute if entity @s[tag=ab_unlock_7] unless score @s ab_daily_clear = #daily ab_day run tellraw @s [{"text":"首胜 ","color":"gray"},{"text":"未领","color":"yellow"},{"text":"（+8 印记）","color":"gray"}]
tellraw @s [{"text":"规则：每日一签，契约、利与弊当天固定；可挑战多局，首胜额外得印记，败局与弃局也记录得分。","color":"gray"}]
tellraw @s [{"text":"[开始每日]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_daily set 2"},"hoverEvent":{"action":"show_text","contents":"开始今日的每日深渊"}}]
