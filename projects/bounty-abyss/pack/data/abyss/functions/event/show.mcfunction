execute store result score @s ab_vita run data get entity @s Health 1
tellraw @s [{"text":"◆ ","color":"gold"},{"text":"","font":"bounty_abyss:icons"},{"text":" ","color":"gold"},{"text":"奇遇","color":"gold","bold":true},{"text":" ◆  ","color":"gold"},{"text":"","font":"bounty_abyss:icons"},{"text":" ","color":"gray"},{"score":{"name":"@s","objective":"ab_gold"}},{"text":"   ","color":"dark_gray"},{"text":"","font":"bounty_abyss:icons"},{"text":" ","color":"gray"},{"score":{"name":"@s","objective":"ab_vita"}},{"text":"/","color":"dark_gray"},{"score":{"name":"#run","objective":"ab_maxhp"}}]
execute if score #run ab_event matches 1 run function abyss:event/show/1
execute if score #run ab_event matches 2 run function abyss:event/show/2
execute if score #run ab_event matches 3 run function abyss:event/show/3
execute if score #run ab_event matches 4 run function abyss:event/show/4
execute if score #run ab_event matches 5 run function abyss:event/show/5
execute if score #run ab_event matches 6 run function abyss:event/show/6
execute if score #run ab_event matches 7 run function abyss:event/show/7
execute if score #run ab_event matches 8 run function abyss:event/show/8
execute if score #run ab_event matches 9 run function abyss:event/show/9
execute if score #run ab_event matches 10 run function abyss:event/show/10
execute if score #run ab_event matches 11 run function abyss:event/show/11
execute if score #run ab_event matches 12 run function abyss:event/show/12
execute if score #run ab_event matches 13 run function abyss:event/show/13
execute if score #run ab_event matches 14 run function abyss:event/show/14
execute if score #run ab_event matches 15 run function abyss:event/show/15
execute if score #run ab_event matches 16 run function abyss:event/show/16
execute if score #run ab_event matches 17 run function abyss:event/show/17
execute if score #run ab_event matches 18 run function abyss:event/show/18
execute if score #run ab_event matches 19 run function abyss:event/show/19
execute if score #run ab_event matches 20 run function abyss:event/show/20
tellraw @s [{"text":"点击 [ 选择 ] 或输入 /trigger ab_pick1/2/3 set 1 做出选择：","color":"yellow"}]
tellraw @s [{"text":"可选：","color":"dark_gray"},{"text":"[ 放弃本次悬赏 ]","color":"red","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_abandon set 1"},"hoverEvent":{"action":"show_text","contents":"结束本局，保留已得印记"}},{"text":"   "},{"text":"[ 查看构筑 ]","color":"light_purple","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_deck set 1"},"hoverEvent":{"action":"show_text","contents":"查看持有的秘卷、流派层数、协同与遗物"}}]
