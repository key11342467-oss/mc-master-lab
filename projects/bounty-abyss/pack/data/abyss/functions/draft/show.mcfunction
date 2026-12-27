execute store result score @s ab_vita run data get entity @s Health 1
tellraw @s [{"text":"◆ ","color":"gold"},{"text":"悬赏深渊","color":"gold","bold":true},{"text":" ◆  ","color":"gold"},{"text":"金币 ","color":"gray"},{"score":{"name":"@s","objective":"ab_gold"}},{"text":"   ❤ ","color":"red"},{"score":{"name":"@s","objective":"ab_vita"}},{"text":"/","color":"dark_gray"},{"score":{"name":"#run","objective":"ab_maxhp"}},{"text":"   第 ","color":"gray"},{"score":{"name":"#run","objective":"ab_act"}},{"text":" 幕 · 第 ","color":"gray"},{"score":{"name":"#run","objective":"ab_stage"}},{"text":" 阶段","color":"gray"}]
execute if score #offer1 ab_tmp matches 1 run function abyss:draft/line/1/1
execute if score #offer1 ab_tmp matches 2 run function abyss:draft/line/1/2
execute if score #offer1 ab_tmp matches 3 run function abyss:draft/line/1/3
execute if score #offer1 ab_tmp matches 4 run function abyss:draft/line/1/4
execute if score #offer1 ab_tmp matches 5 run function abyss:draft/line/1/5
execute if score #offer1 ab_tmp matches 6 run function abyss:draft/line/1/6
execute if score #offer1 ab_tmp matches 7 run function abyss:draft/line/1/7
execute if score #offer1 ab_tmp matches 8 run function abyss:draft/line/1/8
execute if score #offer1 ab_tmp matches 9 run function abyss:draft/line/1/9
execute if score #offer1 ab_tmp matches 10 run function abyss:draft/line/1/10
execute if score #offer1 ab_tmp matches 11 run function abyss:draft/line/1/11
execute if score #offer1 ab_tmp matches 12 run function abyss:draft/line/1/12
execute if score #offer1 ab_tmp matches 13 run function abyss:draft/line/1/13
execute if score #offer1 ab_tmp matches 14 run function abyss:draft/line/1/14
execute if score #offer1 ab_tmp matches 15 run function abyss:draft/line/1/15
execute if score #offer1 ab_tmp matches 16 run function abyss:draft/line/1/16
execute if score #offer2 ab_tmp matches 1 run function abyss:draft/line/2/1
execute if score #offer2 ab_tmp matches 2 run function abyss:draft/line/2/2
execute if score #offer2 ab_tmp matches 3 run function abyss:draft/line/2/3
execute if score #offer2 ab_tmp matches 4 run function abyss:draft/line/2/4
execute if score #offer2 ab_tmp matches 5 run function abyss:draft/line/2/5
execute if score #offer2 ab_tmp matches 6 run function abyss:draft/line/2/6
execute if score #offer2 ab_tmp matches 7 run function abyss:draft/line/2/7
execute if score #offer2 ab_tmp matches 8 run function abyss:draft/line/2/8
execute if score #offer2 ab_tmp matches 9 run function abyss:draft/line/2/9
execute if score #offer2 ab_tmp matches 10 run function abyss:draft/line/2/10
execute if score #offer2 ab_tmp matches 11 run function abyss:draft/line/2/11
execute if score #offer2 ab_tmp matches 12 run function abyss:draft/line/2/12
execute if score #offer2 ab_tmp matches 13 run function abyss:draft/line/2/13
execute if score #offer2 ab_tmp matches 14 run function abyss:draft/line/2/14
execute if score #offer2 ab_tmp matches 15 run function abyss:draft/line/2/15
execute if score #offer2 ab_tmp matches 16 run function abyss:draft/line/2/16
execute if score #offer3 ab_tmp matches 1 run function abyss:draft/line/3/1
execute if score #offer3 ab_tmp matches 2 run function abyss:draft/line/3/2
execute if score #offer3 ab_tmp matches 3 run function abyss:draft/line/3/3
execute if score #offer3 ab_tmp matches 4 run function abyss:draft/line/3/4
execute if score #offer3 ab_tmp matches 5 run function abyss:draft/line/3/5
execute if score #offer3 ab_tmp matches 6 run function abyss:draft/line/3/6
execute if score #offer3 ab_tmp matches 7 run function abyss:draft/line/3/7
execute if score #offer3 ab_tmp matches 8 run function abyss:draft/line/3/8
execute if score #offer3 ab_tmp matches 9 run function abyss:draft/line/3/9
execute if score #offer3 ab_tmp matches 10 run function abyss:draft/line/3/10
execute if score #offer3 ab_tmp matches 11 run function abyss:draft/line/3/11
execute if score #offer3 ab_tmp matches 12 run function abyss:draft/line/3/12
execute if score #offer3 ab_tmp matches 13 run function abyss:draft/line/3/13
execute if score #offer3 ab_tmp matches 14 run function abyss:draft/line/3/14
execute if score #offer3 ab_tmp matches 15 run function abyss:draft/line/3/15
execute if score #offer3 ab_tmp matches 16 run function abyss:draft/line/3/16
tellraw @s [{"text":"点击 [ 选择 ] 或输入 /trigger ab_pick1/2/3 set 1 选择秘卷：","color":"yellow"}]
execute if score #run ab_dmode matches 2 if score #run ab_heal_used matches 0 run tellraw @s [{"text":"可选：","color":"dark_gray"},{"text":"[ 休整 · 20 金 +8 HP ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_buy set 1"},"hoverEvent":{"action":"show_text","contents":"首领战后的休整期，每幕一次：花金币回复生命"}},{"text":"   "},{"text":"[ 重抽 · 5 金 ]","color":"aqua","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_reroll set 1"},"hoverEvent":{"action":"show_text","contents":"重新抽取三个选项"}},{"text":"   "},{"text":"[ 放弃本次悬赏 ]","color":"red","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_abandon set 1"},"hoverEvent":{"action":"show_text","contents":"结束本局，保留已得印记"}}]
execute unless score #run ab_dmode matches 2 run tellraw @s [{"text":"可选：","color":"dark_gray"},{"text":"[ 休整：首领战后开放 ]","color":"dark_gray"},{"text":"   "},{"text":"[ 重抽 · 5 金 ]","color":"aqua","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_reroll set 1"},"hoverEvent":{"action":"show_text","contents":"重新抽取三个选项"}},{"text":"   "},{"text":"[ 放弃本次悬赏 ]","color":"red","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_abandon set 1"},"hoverEvent":{"action":"show_text","contents":"结束本局，保留已得印记"}}]
execute if score #run ab_dmode matches 2 if score #run ab_heal_used matches 1.. run tellraw @s [{"text":"可选：","color":"dark_gray"},{"text":"[ 休整：本幕已使用 ]","color":"dark_gray"},{"text":"   "},{"text":"[ 重抽 · 5 金 ]","color":"aqua","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_reroll set 1"},"hoverEvent":{"action":"show_text","contents":"重新抽取三个选项"}},{"text":"   "},{"text":"[ 放弃本次悬赏 ]","color":"red","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_abandon set 1"},"hoverEvent":{"action":"show_text","contents":"结束本局，保留已得印记"}}]
