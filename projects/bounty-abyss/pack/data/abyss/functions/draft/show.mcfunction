execute store result score @s ab_vita run data get entity @s Health 1
tellraw @s [{"text":"◆ ","color":"gold"},{"text":"悬赏深渊","color":"gold","bold":true},{"text":" ◆  ","color":"gold"},{"text":"","font":"bounty_abyss:icons"},{"text":" ","color":"gray"},{"score":{"name":"@s","objective":"ab_gold"}},{"text":"   ","color":"dark_gray"},{"text":"","font":"bounty_abyss:icons"},{"text":" ","color":"gray"},{"score":{"name":"@s","objective":"ab_vita"}},{"text":"/","color":"dark_gray"},{"score":{"name":"#run","objective":"ab_maxhp"}},{"text":"   第 ","color":"gray"},{"score":{"name":"#run","objective":"ab_act"}},{"text":" 幕 · 第 ","color":"gray"},{"score":{"name":"#run","objective":"ab_stage"}},{"text":" 阶段","color":"gray"}]
tellraw @s [{"text":"  流派  ","color":"dark_gray"},{"text":"","font":"bounty_abyss:icons"},{"text":" ","color":"dark_gray"},{"text":"狂怒 ","color":"red"},{"score":{"name":"#run","objective":"ab_tag_fury"}},{"text":"   ","color":"dark_gray"},{"text":"","font":"bounty_abyss:icons"},{"text":" ","color":"dark_gray"},{"text":"余震 ","color":"aqua"},{"score":{"name":"#run","objective":"ab_tag_shock"}},{"text":"   ","color":"dark_gray"},{"text":"","font":"bounty_abyss:icons"},{"text":" ","color":"dark_gray"},{"text":"壁垒 ","color":"gold"},{"score":{"name":"#run","objective":"ab_tag_guard"}},{"text":"   ","color":"dark_gray"},{"text":"","font":"bounty_abyss:icons"},{"text":" ","color":"dark_gray"},{"text":"猎手 ","color":"green"},{"score":{"name":"#run","objective":"ab_tag_hunt"}}]
execute if score #run ab_syn1 matches 1 run tellraw @s [{"text":"  ✦ 协同：","color":"gold"},{"text":"沸潮","color":"gold","bold":true},{"text":" — 力量 +1，最大生命 +4。","color":"yellow"}]
execute if score #run ab_syn2 matches 1 run tellraw @s [{"text":"  ✦ 协同：","color":"gold"},{"text":"共振场","color":"gold","bold":true},{"text":" — 余震伤害 +1、范围 +1、冷却 -10 tick（不突破上限）。","color":"yellow"}]
execute if score #run ab_syn3 matches 1 run tellraw @s [{"text":"  ✦ 协同：","color":"gold"},{"text":"铁壁","color":"gold","bold":true},{"text":" — 最大生命 +4；每波清空额外回复 4 生命。","color":"yellow"}]
execute if score #run ab_syn4 matches 1 run tellraw @s [{"text":"  ✦ 协同：","color":"gold"},{"text":"猎杀本能","color":"gold","bold":true},{"text":" — 每波清空额外获得 3 金币与 4 支箭。","color":"yellow"}]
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
execute if score #offer1 ab_tmp matches 17 run function abyss:draft/line/1/17
execute if score #offer1 ab_tmp matches 18 run function abyss:draft/line/1/18
execute if score #offer1 ab_tmp matches 19 run function abyss:draft/line/1/19
execute if score #offer1 ab_tmp matches 20 run function abyss:draft/line/1/20
execute if score #offer1 ab_tmp matches 21 run function abyss:draft/line/1/21
execute if score #offer1 ab_tmp matches 22 run function abyss:draft/line/1/22
execute if score #offer1 ab_tmp matches 23 run function abyss:draft/line/1/23
execute if score #offer1 ab_tmp matches 24 run function abyss:draft/line/1/24
execute if score #offer1 ab_tmp matches 25 run function abyss:draft/line/1/25
execute if score #offer1 ab_tmp matches 26 run function abyss:draft/line/1/26
execute if score #offer1 ab_tmp matches 27 run function abyss:draft/line/1/27
execute if score #offer1 ab_tmp matches 28 run function abyss:draft/line/1/28
execute if score #offer1 ab_tmp matches 29 run function abyss:draft/line/1/29
execute if score #offer1 ab_tmp matches 30 run function abyss:draft/line/1/30
execute if score #offer1 ab_tmp matches 31 run function abyss:draft/line/1/31
execute if score #offer1 ab_tmp matches 32 run function abyss:draft/line/1/32
execute if score #offer1 ab_tmp matches 33 run function abyss:draft/line/1/33
execute if score #offer1 ab_tmp matches 34 run function abyss:draft/line/1/34
execute if score #offer1 ab_tmp matches 35 run function abyss:draft/line/1/35
execute if score #offer1 ab_tmp matches 36 run function abyss:draft/line/1/36
execute if score #offer1 ab_tmp matches 37 run function abyss:draft/line/1/37
execute if score #offer1 ab_tmp matches 38 run function abyss:draft/line/1/38
execute if score #offer1 ab_tmp matches 39 run function abyss:draft/line/1/39
execute if score #offer1 ab_tmp matches 40 run function abyss:draft/line/1/40
execute if score #offer1 ab_tmp matches 41 run function abyss:draft/line/1/41
execute if score #offer1 ab_tmp matches 42 run function abyss:draft/line/1/42
execute if score #offer1 ab_tmp matches 43 run function abyss:draft/line/1/43
execute if score #offer1 ab_tmp matches 44 run function abyss:draft/line/1/44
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
execute if score #offer2 ab_tmp matches 17 run function abyss:draft/line/2/17
execute if score #offer2 ab_tmp matches 18 run function abyss:draft/line/2/18
execute if score #offer2 ab_tmp matches 19 run function abyss:draft/line/2/19
execute if score #offer2 ab_tmp matches 20 run function abyss:draft/line/2/20
execute if score #offer2 ab_tmp matches 21 run function abyss:draft/line/2/21
execute if score #offer2 ab_tmp matches 22 run function abyss:draft/line/2/22
execute if score #offer2 ab_tmp matches 23 run function abyss:draft/line/2/23
execute if score #offer2 ab_tmp matches 24 run function abyss:draft/line/2/24
execute if score #offer2 ab_tmp matches 25 run function abyss:draft/line/2/25
execute if score #offer2 ab_tmp matches 26 run function abyss:draft/line/2/26
execute if score #offer2 ab_tmp matches 27 run function abyss:draft/line/2/27
execute if score #offer2 ab_tmp matches 28 run function abyss:draft/line/2/28
execute if score #offer2 ab_tmp matches 29 run function abyss:draft/line/2/29
execute if score #offer2 ab_tmp matches 30 run function abyss:draft/line/2/30
execute if score #offer2 ab_tmp matches 31 run function abyss:draft/line/2/31
execute if score #offer2 ab_tmp matches 32 run function abyss:draft/line/2/32
execute if score #offer2 ab_tmp matches 33 run function abyss:draft/line/2/33
execute if score #offer2 ab_tmp matches 34 run function abyss:draft/line/2/34
execute if score #offer2 ab_tmp matches 35 run function abyss:draft/line/2/35
execute if score #offer2 ab_tmp matches 36 run function abyss:draft/line/2/36
execute if score #offer2 ab_tmp matches 37 run function abyss:draft/line/2/37
execute if score #offer2 ab_tmp matches 38 run function abyss:draft/line/2/38
execute if score #offer2 ab_tmp matches 39 run function abyss:draft/line/2/39
execute if score #offer2 ab_tmp matches 40 run function abyss:draft/line/2/40
execute if score #offer2 ab_tmp matches 41 run function abyss:draft/line/2/41
execute if score #offer2 ab_tmp matches 42 run function abyss:draft/line/2/42
execute if score #offer2 ab_tmp matches 43 run function abyss:draft/line/2/43
execute if score #offer2 ab_tmp matches 44 run function abyss:draft/line/2/44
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
execute if score #offer3 ab_tmp matches 17 run function abyss:draft/line/3/17
execute if score #offer3 ab_tmp matches 18 run function abyss:draft/line/3/18
execute if score #offer3 ab_tmp matches 19 run function abyss:draft/line/3/19
execute if score #offer3 ab_tmp matches 20 run function abyss:draft/line/3/20
execute if score #offer3 ab_tmp matches 21 run function abyss:draft/line/3/21
execute if score #offer3 ab_tmp matches 22 run function abyss:draft/line/3/22
execute if score #offer3 ab_tmp matches 23 run function abyss:draft/line/3/23
execute if score #offer3 ab_tmp matches 24 run function abyss:draft/line/3/24
execute if score #offer3 ab_tmp matches 25 run function abyss:draft/line/3/25
execute if score #offer3 ab_tmp matches 26 run function abyss:draft/line/3/26
execute if score #offer3 ab_tmp matches 27 run function abyss:draft/line/3/27
execute if score #offer3 ab_tmp matches 28 run function abyss:draft/line/3/28
execute if score #offer3 ab_tmp matches 29 run function abyss:draft/line/3/29
execute if score #offer3 ab_tmp matches 30 run function abyss:draft/line/3/30
execute if score #offer3 ab_tmp matches 31 run function abyss:draft/line/3/31
execute if score #offer3 ab_tmp matches 32 run function abyss:draft/line/3/32
execute if score #offer3 ab_tmp matches 33 run function abyss:draft/line/3/33
execute if score #offer3 ab_tmp matches 34 run function abyss:draft/line/3/34
execute if score #offer3 ab_tmp matches 35 run function abyss:draft/line/3/35
execute if score #offer3 ab_tmp matches 36 run function abyss:draft/line/3/36
execute if score #offer3 ab_tmp matches 37 run function abyss:draft/line/3/37
execute if score #offer3 ab_tmp matches 38 run function abyss:draft/line/3/38
execute if score #offer3 ab_tmp matches 39 run function abyss:draft/line/3/39
execute if score #offer3 ab_tmp matches 40 run function abyss:draft/line/3/40
execute if score #offer3 ab_tmp matches 41 run function abyss:draft/line/3/41
execute if score #offer3 ab_tmp matches 42 run function abyss:draft/line/3/42
execute if score #offer3 ab_tmp matches 43 run function abyss:draft/line/3/43
execute if score #offer3 ab_tmp matches 44 run function abyss:draft/line/3/44
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 1 run function abyss:draft/line/4/1
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 2 run function abyss:draft/line/4/2
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 3 run function abyss:draft/line/4/3
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 4 run function abyss:draft/line/4/4
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 5 run function abyss:draft/line/4/5
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 6 run function abyss:draft/line/4/6
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 7 run function abyss:draft/line/4/7
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 8 run function abyss:draft/line/4/8
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 9 run function abyss:draft/line/4/9
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 10 run function abyss:draft/line/4/10
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 11 run function abyss:draft/line/4/11
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 12 run function abyss:draft/line/4/12
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 13 run function abyss:draft/line/4/13
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 14 run function abyss:draft/line/4/14
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 15 run function abyss:draft/line/4/15
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 16 run function abyss:draft/line/4/16
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 17 run function abyss:draft/line/4/17
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 18 run function abyss:draft/line/4/18
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 19 run function abyss:draft/line/4/19
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 20 run function abyss:draft/line/4/20
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 21 run function abyss:draft/line/4/21
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 22 run function abyss:draft/line/4/22
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 23 run function abyss:draft/line/4/23
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 24 run function abyss:draft/line/4/24
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 25 run function abyss:draft/line/4/25
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 26 run function abyss:draft/line/4/26
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 27 run function abyss:draft/line/4/27
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 28 run function abyss:draft/line/4/28
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 29 run function abyss:draft/line/4/29
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 30 run function abyss:draft/line/4/30
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 31 run function abyss:draft/line/4/31
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 32 run function abyss:draft/line/4/32
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 33 run function abyss:draft/line/4/33
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 34 run function abyss:draft/line/4/34
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 35 run function abyss:draft/line/4/35
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 36 run function abyss:draft/line/4/36
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 37 run function abyss:draft/line/4/37
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 38 run function abyss:draft/line/4/38
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 39 run function abyss:draft/line/4/39
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 40 run function abyss:draft/line/4/40
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 41 run function abyss:draft/line/4/41
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 42 run function abyss:draft/line/4/42
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 43 run function abyss:draft/line/4/43
execute if score #run ab_contract matches 3 if score #offer4 ab_tmp matches 44 run function abyss:draft/line/4/44
execute if score #run ab_contract matches 3 run tellraw @s [{"text":"契约·贫困：可选四张秘卷，第 4 张用 /trigger ab_pick1 set 4 选择。","color":"gold"}]
tellraw @s [{"text":"点击 [ 选择 ] 或输入 /trigger ab_pick1/2/3 set 1 选择秘卷：","color":"yellow"}]
execute if score #run ab_dmode matches 2 if score #run ab_heal_used matches 0 run tellraw @s [{"text":"可选：","color":"dark_gray"},{"text":"[ 休整 · 20 金 +8 HP ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_buy set 1"},"hoverEvent":{"action":"show_text","contents":"首领战后的休整期，每幕一次：花金币回复生命"}},{"text":"   "},{"text":"[ 重抽 · 5 金 ]","color":"aqua","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_reroll set 1"},"hoverEvent":{"action":"show_text","contents":"重新抽取三个选项"}},{"text":"   "},{"text":"[ 放弃本次悬赏 ]","color":"red","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_abandon set 1"},"hoverEvent":{"action":"show_text","contents":"结束本局，保留已得印记"}},{"text":"   "},{"text":"[ 查看构筑 ]","color":"light_purple","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_deck set 1"},"hoverEvent":{"action":"show_text","contents":"查看持有的秘卷、流派层数与协同进度"}}]
execute unless score #run ab_dmode matches 2 run tellraw @s [{"text":"可选：","color":"dark_gray"},{"text":"[ 休整：首领战后开放 ]","color":"dark_gray"},{"text":"   "},{"text":"[ 重抽 · 5 金 ]","color":"aqua","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_reroll set 1"},"hoverEvent":{"action":"show_text","contents":"重新抽取三个选项"}},{"text":"   "},{"text":"[ 放弃本次悬赏 ]","color":"red","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_abandon set 1"},"hoverEvent":{"action":"show_text","contents":"结束本局，保留已得印记"}},{"text":"   "},{"text":"[ 查看构筑 ]","color":"light_purple","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_deck set 1"},"hoverEvent":{"action":"show_text","contents":"查看持有的秘卷、流派层数与协同进度"}}]
execute if score #run ab_dmode matches 2 if score #run ab_heal_used matches 1.. run tellraw @s [{"text":"可选：","color":"dark_gray"},{"text":"[ 休整：本幕已使用 ]","color":"dark_gray"},{"text":"   "},{"text":"[ 重抽 · 5 金 ]","color":"aqua","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_reroll set 1"},"hoverEvent":{"action":"show_text","contents":"重新抽取三个选项"}},{"text":"   "},{"text":"[ 放弃本次悬赏 ]","color":"red","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_abandon set 1"},"hoverEvent":{"action":"show_text","contents":"结束本局，保留已得印记"}},{"text":"   "},{"text":"[ 查看构筑 ]","color":"light_purple","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_deck set 1"},"hoverEvent":{"action":"show_text","contents":"查看持有的秘卷、流派层数与协同进度"}}]
