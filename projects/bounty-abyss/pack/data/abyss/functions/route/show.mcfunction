execute store result score @s ab_vita run data get entity @s Health 1
tellraw @s [{"text":"◆ ","color":"gold"},{"text":"岔路","color":"gold","bold":true},{"text":" ◆  ","color":"gold"},{"text":"","font":"bounty_abyss:icons"},{"text":" ","color":"gray"},{"score":{"name":"@s","objective":"ab_gold"}},{"text":"   ","color":"dark_gray"},{"text":"","font":"bounty_abyss:icons"},{"text":" ","color":"gray"},{"score":{"name":"@s","objective":"ab_vita"}},{"text":"/","color":"dark_gray"},{"score":{"name":"#run","objective":"ab_maxhp"}},{"text":"   第 ","color":"gray"},{"score":{"name":"#run","objective":"ab_act"}},{"text":" 幕 · 第 ","color":"gray"},{"score":{"name":"#run","objective":"ab_stage"}},{"text":" 阶段","color":"gray"}]
tellraw @s [{"text":"三条岔路——选一条，走进对应的房间，随后进入首领战。","color":"gray"}]
execute if score #offer1 ab_tmp matches 1 run function abyss:route/line/1/fight
execute if score #offer1 ab_tmp matches 2 run function abyss:route/line/1/elite
execute if score #offer1 ab_tmp matches 3 run function abyss:route/line/1/rest
execute if score #offer1 ab_tmp matches 4 run function abyss:route/line/1/event
execute if score #offer1 ab_tmp matches 5 run function abyss:route/line/1/shop
execute if score #offer2 ab_tmp matches 1 run function abyss:route/line/2/fight
execute if score #offer2 ab_tmp matches 2 run function abyss:route/line/2/elite
execute if score #offer2 ab_tmp matches 3 run function abyss:route/line/2/rest
execute if score #offer2 ab_tmp matches 4 run function abyss:route/line/2/event
execute if score #offer2 ab_tmp matches 5 run function abyss:route/line/2/shop
execute if score #offer3 ab_tmp matches 1 run function abyss:route/line/3/fight
execute if score #offer3 ab_tmp matches 2 run function abyss:route/line/3/elite
execute if score #offer3 ab_tmp matches 3 run function abyss:route/line/3/rest
execute if score #offer3 ab_tmp matches 4 run function abyss:route/line/3/event
execute if score #offer3 ab_tmp matches 5 run function abyss:route/line/3/shop
tellraw @s [{"text":"点击 [ 选择 ] 或输入 /trigger ab_pick1/2/3 set 1 选择道路：","color":"yellow"}]
tellraw @s [{"text":"可选：","color":"dark_gray"},{"text":"[ 放弃本次悬赏 ]","color":"red","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_abandon set 1"},"hoverEvent":{"action":"show_text","contents":"结束本局，保留已得印记"}},{"text":"   "},{"text":"[ 查看构筑 ]","color":"light_purple","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_deck set 1"},"hoverEvent":{"action":"show_text","contents":"查看持有的秘卷、流派层数、协同与遗物"}}]
