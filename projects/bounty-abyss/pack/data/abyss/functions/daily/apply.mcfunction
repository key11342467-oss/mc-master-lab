# C4 W3 每日开局（run/start；仅 pending==1 生效）：ensure + 哈希（输出 #d1/#d2/#d3）→ 写 #run ab_daily_*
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
execute if score #daily ab_daily_pending matches 1 run scoreboard players set #run ab_daily_on 1
execute if score #daily ab_daily_pending matches 1 run scoreboard players set #run ab_daily_win 0
execute if score #daily ab_daily_pending matches 1 run scoreboard players operation #run ab_contract = #d1 ab_tmp
execute if score #daily ab_daily_pending matches 1 run scoreboard players operation #run ab_daily_c = #d1 ab_tmp
execute if score #daily ab_daily_pending matches 1 run scoreboard players operation #run ab_daily_p = #d2 ab_tmp
execute if score #daily ab_daily_pending matches 1 run scoreboard players operation #run ab_daily_n = #d3 ab_tmp
execute if score #daily ab_daily_pending matches 1 run tellraw @s [{"text":"[每日] ","color":"aqua","bold":true},{"text":"今日签 · 契约 ","color":"gray"},{"score":{"name":"#d1","objective":"ab_tmp"}},{"text":" · 利 ","color":"gray"},{"score":{"name":"#d2","objective":"ab_tmp"}},{"text":" · 弊 ","color":"gray"},{"score":{"name":"#d3","objective":"ab_tmp"}},{"text":"  "},{"text":"[查看今日签]","color":"aqua","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_daily set 1"},"hoverEvent":{"action":"show_text","contents":"查看今日契约、利与弊"}}]
execute if score #daily ab_daily_pending matches 1 run function abyss:daily/on_stage
execute if score #daily ab_daily_pending matches 1 run scoreboard players set #daily ab_daily_pending 0
# 不调用 contract/apply：由 run/start 在 daily/apply 之后统一调用一次（C3-2；PR-0 冻结）
