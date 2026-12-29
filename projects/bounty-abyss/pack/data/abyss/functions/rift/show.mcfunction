execute store result score @s ab_vita run data get entity @s Health 1
tellraw @s [{"text":"◆ ","color":"light_purple"},{"text":"裂缝回廊","color":"light_purple","bold":true},{"text":" ◆  ","color":"light_purple"},{"text":"","font":"bounty_abyss:icons"},{"text":" ","color":"gray"},{"score":{"name":"@s","objective":"ab_gold"}},{"text":"   ","color":"dark_gray"},{"text":"","font":"bounty_abyss:icons"},{"text":" ","color":"gray"},{"score":{"name":"@s","objective":"ab_vita"}},{"text":"/","color":"dark_gray"},{"score":{"name":"#run","objective":"ab_maxhp"}},{"text":"   第 ","color":"gray"},{"score":{"name":"#run","objective":"ab_act"}},{"text":" 幕","color":"gray"}]
tellraw @s [{"text":"未选择的路在裂缝中回响——借其难度，或拾其馈赠；也可绕开，继续前行。","color":"gray"}]
execute if score #run ab_rift1 matches 1 run function abyss:rift/line/1/fight
execute if score #run ab_rift1 matches 2 run function abyss:rift/line/1/elite
execute if score #run ab_rift1 matches 3 run function abyss:rift/line/1/rest
execute if score #run ab_rift1 matches 4 run function abyss:rift/line/1/event
execute if score #run ab_rift1 matches 5 run function abyss:rift/line/1/shop
execute if score #run ab_rift2 matches 1 run function abyss:rift/line/2/fight
execute if score #run ab_rift2 matches 2 run function abyss:rift/line/2/elite
execute if score #run ab_rift2 matches 3 run function abyss:rift/line/2/rest
execute if score #run ab_rift2 matches 4 run function abyss:rift/line/2/event
execute if score #run ab_rift2 matches 5 run function abyss:rift/line/2/shop
tellraw @s [{"text":"  [ ","color":"dark_gray"},{"text":"3","color":"yellow","bold":true},{"text":" ] ","color":"dark_gray"},{"text":"【绕开】","color":"gray","bold":true},{"text":"不入裂缝，继续前行","color":"gray"},{"text":"   "},{"text":"[ 绕开 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_pick3 set 1"},"hoverEvent":{"action":"show_text","contents":"不取裂缝中的路，直接开始战斗"}}]
tellraw @s [{"text":"点击 [ 选择 ] / [ 绕开 ] 或输入 /trigger ab_pick1/2/3 set 1 做出选择：","color":"yellow"}]
tellraw @s [{"text":"可选：","color":"dark_gray"},{"text":"[ 放弃本次悬赏 ]","color":"red","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_abandon set 1"},"hoverEvent":{"action":"show_text","contents":"结束本局，保留已得印记"}},{"text":"   "},{"text":"[ 查看构筑 ]","color":"light_purple","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_deck set 1"},"hoverEvent":{"action":"show_text","contents":"查看持有的秘卷、流派层数、协同与遗物"}}]
