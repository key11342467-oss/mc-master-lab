# 静默局选碑（只选与事实精确吻合的条目）
# 优先级：商店 > 回避的事件 > 所选事件（精确到选项+分支）> 遗物 > 岔路节点 > 到访 > 白碑
execute if score #st_sel ab_stele matches 0 if score #run ab_bought matches 1 run scoreboard players set #st_sel ab_stele 80
execute if score #st_sel ab_stele matches 0 if score #run ab_bought matches 2 run scoreboard players set #st_sel ab_stele 81
execute if score #st_sel ab_stele matches 0 if score #run ab_avoid_ev matches 1 run scoreboard players set #st_sel ab_stele 20
execute if score #st_sel ab_stele matches 0 if score #run ab_avoid_ev matches 2 run scoreboard players set #st_sel ab_stele 21
execute if score #st_sel ab_stele matches 0 if score #run ab_avoid_ev matches 3 run scoreboard players set #st_sel ab_stele 22
execute if score #st_sel ab_stele matches 0 if score #run ab_avoid_ev matches 4 run scoreboard players set #st_sel ab_stele 23
execute if score #st_sel ab_stele matches 0 if score #run ab_avoid_ev matches 5 run scoreboard players set #st_sel ab_stele 24
execute if score #st_sel ab_stele matches 0 if score #run ab_avoid_ev matches 6 run scoreboard players set #st_sel ab_stele 25
execute if score #st_sel ab_stele matches 0 if score #run ab_avoid_ev matches 7 run scoreboard players set #st_sel ab_stele 26
execute if score #st_sel ab_stele matches 0 if score #run ab_avoid_ev matches 8 run scoreboard players set #st_sel ab_stele 27
execute if score #st_sel ab_stele matches 0 if score #run ab_avoid_ev matches 9 run scoreboard players set #st_sel ab_stele 28
execute if score #st_sel ab_stele matches 0 if score #run ab_avoid_ev matches 10 run scoreboard players set #st_sel ab_stele 29
execute if score #st_sel ab_stele matches 0 if score #run ab_avoid_ev matches 11 run scoreboard players set #st_sel ab_stele 30
execute if score #st_sel ab_stele matches 0 if score #run ab_avoid_ev matches 12 run scoreboard players set #st_sel ab_stele 31
execute if score #st_sel ab_stele matches 0 if score #run ab_choose_ev matches 1 if score #run ab_choose_opt matches 1 if score #run ab_choose_br matches 1 run scoreboard players set #st_sel ab_stele 32
execute if score #st_sel ab_stele matches 0 if score #run ab_choose_ev matches 1 if score #run ab_choose_opt matches 2 if score #run ab_choose_br matches 1 run scoreboard players set #st_sel ab_stele 33
execute if score #st_sel ab_stele matches 0 if score #run ab_choose_ev matches 2 if score #run ab_choose_opt matches 1 if score #run ab_choose_br matches 1 run scoreboard players set #st_sel ab_stele 34
execute if score #st_sel ab_stele matches 0 if score #run ab_choose_ev matches 2 if score #run ab_choose_opt matches 2 if score #run ab_choose_br matches 1 run scoreboard players set #st_sel ab_stele 35
execute if score #st_sel ab_stele matches 0 if score #run ab_choose_ev matches 3 if score #run ab_choose_opt matches 1 if score #run ab_choose_br matches 1 run scoreboard players set #st_sel ab_stele 36
execute if score #st_sel ab_stele matches 0 if score #run ab_choose_ev matches 3 if score #run ab_choose_opt matches 2 if score #run ab_choose_br matches 0 run scoreboard players set #st_sel ab_stele 37
execute if score #st_sel ab_stele matches 0 if score #run ab_choose_ev matches 4 if score #run ab_choose_opt matches 1 if score #run ab_choose_br matches 1 run scoreboard players set #st_sel ab_stele 38
execute if score #st_sel ab_stele matches 0 if score #run ab_choose_ev matches 4 if score #run ab_choose_opt matches 2 if score #run ab_choose_br matches 1 run scoreboard players set #st_sel ab_stele 39
execute if score #st_sel ab_stele matches 0 if score #run ab_choose_ev matches 5 if score #run ab_choose_opt matches 1 if score #run ab_choose_br matches 1 run scoreboard players set #st_sel ab_stele 40
execute if score #st_sel ab_stele matches 0 if score #run ab_choose_ev matches 5 if score #run ab_choose_opt matches 2 if score #run ab_choose_br matches 1 run scoreboard players set #st_sel ab_stele 41
execute if score #st_sel ab_stele matches 0 if score #run ab_choose_ev matches 6 if score #run ab_choose_opt matches 1 if score #run ab_choose_br matches 1 run scoreboard players set #st_sel ab_stele 42
execute if score #st_sel ab_stele matches 0 if score #run ab_choose_ev matches 6 if score #run ab_choose_opt matches 2 if score #run ab_choose_br matches 1 run scoreboard players set #st_sel ab_stele 43
execute if score #st_sel ab_stele matches 0 if score #run ab_choose_ev matches 7 if score #run ab_choose_opt matches 1 if score #run ab_choose_br matches 1 run scoreboard players set #st_sel ab_stele 44
execute if score #st_sel ab_stele matches 0 if score #run ab_choose_ev matches 7 if score #run ab_choose_opt matches 2 if score #run ab_choose_br matches 1 run scoreboard players set #st_sel ab_stele 45
execute if score #st_sel ab_stele matches 0 if score #run ab_choose_ev matches 8 if score #run ab_choose_opt matches 1 if score #run ab_choose_br matches 1 run scoreboard players set #st_sel ab_stele 46
execute if score #st_sel ab_stele matches 0 if score #run ab_choose_ev matches 8 if score #run ab_choose_opt matches 2 if score #run ab_choose_br matches 1 run scoreboard players set #st_sel ab_stele 47
execute if score #st_sel ab_stele matches 0 if score #run ab_choose_ev matches 9 if score #run ab_choose_opt matches 1 if score #run ab_choose_br matches 1 run scoreboard players set #st_sel ab_stele 48
execute if score #st_sel ab_stele matches 0 if score #run ab_choose_ev matches 9 if score #run ab_choose_opt matches 2 if score #run ab_choose_br matches 1 run scoreboard players set #st_sel ab_stele 49
execute if score #st_sel ab_stele matches 0 if score #run ab_choose_ev matches 10 if score #run ab_choose_opt matches 1 if score #run ab_choose_br matches 1 run scoreboard players set #st_sel ab_stele 50
execute if score #st_sel ab_stele matches 0 if score #run ab_choose_ev matches 10 if score #run ab_choose_opt matches 2 if score #run ab_choose_br matches 1 run scoreboard players set #st_sel ab_stele 51
execute if score #st_sel ab_stele matches 0 if score #run ab_choose_ev matches 11 if score #run ab_choose_opt matches 1 if score #run ab_choose_br matches 1 run scoreboard players set #st_sel ab_stele 52
execute if score #st_sel ab_stele matches 0 if score #run ab_choose_ev matches 11 if score #run ab_choose_opt matches 2 if score #run ab_choose_br matches 1 run scoreboard players set #st_sel ab_stele 53
execute if score #st_sel ab_stele matches 0 if score #run ab_choose_ev matches 12 if score #run ab_choose_opt matches 1 if score #run ab_choose_br matches 1 run scoreboard players set #st_sel ab_stele 54
execute if score #st_sel ab_stele matches 0 if score #run ab_choose_ev matches 12 if score #run ab_choose_opt matches 2 if score #run ab_choose_br matches 1 run scoreboard players set #st_sel ab_stele 55
execute if score #st_sel ab_stele matches 0 if score #run ab_last_relic matches 1 if score #run ab_relic_cnt matches 1 run scoreboard players set #st_sel ab_stele 56
execute if score #st_sel ab_stele matches 0 if score #run ab_last_relic matches 1 if score #run ab_relic_cnt matches 2 run scoreboard players set #st_sel ab_stele 57
execute if score #st_sel ab_stele matches 0 if score #run ab_last_relic matches 1 if score #run ab_relic_cnt matches 3.. run scoreboard players set #st_sel ab_stele 58
execute if score #st_sel ab_stele matches 0 if score #run ab_last_relic matches 2 if score #run ab_relic_cnt matches 1 run scoreboard players set #st_sel ab_stele 59
execute if score #st_sel ab_stele matches 0 if score #run ab_last_relic matches 2 if score #run ab_relic_cnt matches 2 run scoreboard players set #st_sel ab_stele 60
execute if score #st_sel ab_stele matches 0 if score #run ab_last_relic matches 2 if score #run ab_relic_cnt matches 3.. run scoreboard players set #st_sel ab_stele 61
execute if score #st_sel ab_stele matches 0 if score #run ab_last_relic matches 3 if score #run ab_relic_cnt matches 1 run scoreboard players set #st_sel ab_stele 62
execute if score #st_sel ab_stele matches 0 if score #run ab_last_relic matches 3 if score #run ab_relic_cnt matches 2 run scoreboard players set #st_sel ab_stele 63
execute if score #st_sel ab_stele matches 0 if score #run ab_last_relic matches 3 if score #run ab_relic_cnt matches 3.. run scoreboard players set #st_sel ab_stele 64
execute if score #st_sel ab_stele matches 0 if score #run ab_last_relic matches 4 if score #run ab_relic_cnt matches 1 run scoreboard players set #st_sel ab_stele 65
execute if score #st_sel ab_stele matches 0 if score #run ab_last_relic matches 4 if score #run ab_relic_cnt matches 2 run scoreboard players set #st_sel ab_stele 66
execute if score #st_sel ab_stele matches 0 if score #run ab_last_relic matches 4 if score #run ab_relic_cnt matches 3.. run scoreboard players set #st_sel ab_stele 67
execute if score #st_sel ab_stele matches 0 if score #run ab_last_relic matches 5 if score #run ab_relic_cnt matches 1 run scoreboard players set #st_sel ab_stele 68
execute if score #st_sel ab_stele matches 0 if score #run ab_last_relic matches 5 if score #run ab_relic_cnt matches 2 run scoreboard players set #st_sel ab_stele 69
execute if score #st_sel ab_stele matches 0 if score #run ab_last_relic matches 5 if score #run ab_relic_cnt matches 3.. run scoreboard players set #st_sel ab_stele 70
execute if score #st_sel ab_stele matches 0 if score #run ab_last_relic matches 6 if score #run ab_relic_cnt matches 1 run scoreboard players set #st_sel ab_stele 71
execute if score #st_sel ab_stele matches 0 if score #run ab_last_relic matches 6 if score #run ab_relic_cnt matches 2 run scoreboard players set #st_sel ab_stele 72
execute if score #st_sel ab_stele matches 0 if score #run ab_last_relic matches 6 if score #run ab_relic_cnt matches 3.. run scoreboard players set #st_sel ab_stele 73
execute if score #st_sel ab_stele matches 0 if score #run ab_last_relic matches 7 if score #run ab_relic_cnt matches 1 run scoreboard players set #st_sel ab_stele 74
execute if score #st_sel ab_stele matches 0 if score #run ab_last_relic matches 7 if score #run ab_relic_cnt matches 2 run scoreboard players set #st_sel ab_stele 75
execute if score #st_sel ab_stele matches 0 if score #run ab_last_relic matches 7 if score #run ab_relic_cnt matches 3.. run scoreboard players set #st_sel ab_stele 76
execute if score #st_sel ab_stele matches 0 if score #run ab_last_relic matches 8 if score #run ab_relic_cnt matches 1 run scoreboard players set #st_sel ab_stele 77
execute if score #st_sel ab_stele matches 0 if score #run ab_last_relic matches 8 if score #run ab_relic_cnt matches 2 run scoreboard players set #st_sel ab_stele 78
execute if score #st_sel ab_stele matches 0 if score #run ab_last_relic matches 8 if score #run ab_relic_cnt matches 3.. run scoreboard players set #st_sel ab_stele 79
execute if score #st_sel ab_stele matches 0 if score #run ab_node matches 1 run function abyss:stele/roll/fight
execute if score #st_sel ab_stele matches 0 if score #run ab_node matches 2 run function abyss:stele/roll/elite
execute if score #st_sel ab_stele matches 0 if score #run ab_node matches 3 run function abyss:stele/roll/rest
execute if score #st_sel ab_stele matches 0 if score #run ab_visit_elite matches 1 run function abyss:stele/roll/elite
execute if score #st_sel ab_stele matches 0 if score #run ab_visit_rest matches 1 run function abyss:stele/roll/rest
execute if score #st_sel ab_stele matches 0 if score #run ab_visit_fight matches 1 run function abyss:stele/roll/fight
execute if score #st_sel ab_stele matches 0 run function abyss:stele/roll/white
