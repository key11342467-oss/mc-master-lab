execute store result score @s ab_vita run data get entity @s Health 1
scoreboard players set #t3 ab_tmp 0
execute if score #run ab_relic1 matches 1 run scoreboard players add #t3 ab_tmp 1
execute if score #run ab_relic2 matches 1 run scoreboard players add #t3 ab_tmp 1
execute if score #run ab_relic3 matches 1 run scoreboard players add #t3 ab_tmp 1
execute if score #run ab_relic4 matches 1 run scoreboard players add #t3 ab_tmp 1
execute if score #run ab_relic5 matches 1 run scoreboard players add #t3 ab_tmp 1
execute if score #run ab_relic6 matches 1 run scoreboard players add #t3 ab_tmp 1
execute if score #run ab_relic7 matches 1 run scoreboard players add #t3 ab_tmp 1
execute if score #run ab_relic8 matches 1 run scoreboard players add #t3 ab_tmp 1
scoreboard players set #t2 ab_tmp 1
execute if score #run ab_relic1 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if score #run ab_relic2 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if score #run ab_relic3 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if score #run ab_relic4 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if score #run ab_relic5 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if score #run ab_relic6 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if score #run ab_relic7 matches 0 run scoreboard players set #t2 ab_tmp 0
execute if score #run ab_relic8 matches 0 run scoreboard players set #t2 ab_tmp 0
tellraw @s [{"text":"◆ ","color":"aqua"},{"text":"","font":"bounty_abyss:icons"},{"text":" ","color":"aqua"},{"text":"流浪商人","color":"aqua","bold":true},{"text":" ◆  ","color":"aqua"},{"text":"","font":"bounty_abyss:icons"},{"text":" ","color":"gray"},{"score":{"name":"@s","objective":"ab_gold"}},{"text":"   ","color":"dark_gray"},{"text":"","font":"bounty_abyss:icons"},{"text":" ","color":"gray"},{"score":{"name":"@s","objective":"ab_vita"}},{"text":"/","color":"dark_gray"},{"score":{"name":"#run","objective":"ab_maxhp"}}]
tellraw @s [{"text":"用金币换取力量（每项限购一次）：","color":"gray"}]
execute if score #run ab_bought1 matches 1.. run tellraw @s [{"text":"  [ 1 ] ","color":"dark_gray"},{"text":"遗物盲盒","color":"dark_gray","bold":true},{"text":"  — 已售出","color":"dark_gray"}]
execute if score #run ab_bought1 matches 0 if score #t2 ab_tmp matches 1 run tellraw @s [{"text":"  [ 1 ] ","color":"dark_gray"},{"text":"遗物盲盒","color":"dark_gray","bold":true},{"text":"  — 遗物已集齐","color":"dark_gray"}]
execute if score #run ab_bought1 matches 0 if score #t2 ab_tmp matches 0 run tellraw @s [{"text":"  [ ","color":"dark_gray"},{"text":"1","color":"yellow","bold":true},{"text":" ] ","color":"dark_gray"},{"text":"遗物盲盒","color":"light_purple","bold":true},{"text":"  随机获得一件未拥有的遗物（18 金）","color":"gray"},{"text":"   "},{"text":"[ 购买 · 18 金 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_shop1 set 1"},"hoverEvent":{"action":"show_text","contents":"随机获得一件未拥有的遗物"}}]
execute if score #run ab_bought2 matches 1.. run tellraw @s [{"text":"  [ 2 ] ","color":"dark_gray"},{"text":"秘卷残页","color":"dark_gray","bold":true},{"text":"  — 已售出","color":"dark_gray"}]
execute if score #run ab_bought2 matches 0 run tellraw @s [{"text":"  [ ","color":"dark_gray"},{"text":"2","color":"yellow","bold":true},{"text":" ] ","color":"dark_gray"},{"text":"秘卷残页","color":"aqua","bold":true},{"text":"  随机获得并升级一张可用秘卷（12 金）","color":"gray"},{"text":"   "},{"text":"[ 购买 · 12 金 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_shop2 set 1"},"hoverEvent":{"action":"show_text","contents":"随机获得并升级一张可用秘卷"}}]
execute if score #run ab_bought3 matches 1.. run tellraw @s [{"text":"  [ 3 ] ","color":"dark_gray"},{"text":"疗伤药膏","color":"dark_gray","bold":true},{"text":"  — 已售出","color":"dark_gray"}]
execute if score #run ab_bought3 matches 0 run tellraw @s [{"text":"  [ ","color":"dark_gray"},{"text":"3","color":"yellow","bold":true},{"text":" ] ","color":"dark_gray"},{"text":"疗伤药膏","color":"green","bold":true},{"text":"  回复 8 点生命（10 金）","color":"gray"},{"text":"   "},{"text":"[ 购买 · 10 金 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_shop3 set 1"},"hoverEvent":{"action":"show_text","contents":"花费 10 金币回复 8 点生命"}}]
tellraw @s [{"text":"已拥有遗物（","color":"gray"},{"score":{"name":"#t3","objective":"ab_tmp"}},{"text":"/8）：","color":"gray"}]
execute if score #t3 ab_tmp matches 0 run tellraw @s [{"text":"  （暂无遗物）","color":"dark_gray"}]
execute if score #run ab_relic1 matches 1 run tellraw @s [{"text":"  ","color":"dark_gray"},{"text":"","font":"bounty_abyss:icons"},{"text":" ","color":"light_purple"},{"text":"赤石护符","color":"light_purple","bold":true},{"text":" — 每波清空后回复 4 点生命","color":"gray"}]
execute if score #run ab_relic2 matches 1 run tellraw @s [{"text":"  ","color":"dark_gray"},{"text":"","font":"bounty_abyss:icons"},{"text":" ","color":"light_purple"},{"text":"聚金磁石","color":"light_purple","bold":true},{"text":" — 每波清空额外获得 3 金币","color":"gray"}]
execute if score #run ab_relic3 matches 1 run tellraw @s [{"text":"  ","color":"dark_gray"},{"text":"","font":"bounty_abyss:icons"},{"text":" ","color":"light_purple"},{"text":"回响铃铛","color":"light_purple","bold":true},{"text":" — 主动技能冷却缩短 10 tick","color":"gray"}]
execute if score #run ab_relic4 matches 1 run tellraw @s [{"text":"  ","color":"dark_gray"},{"text":"","font":"bounty_abyss:icons"},{"text":" ","color":"light_purple"},{"text":"战旗残片","color":"light_purple","bold":true},{"text":" — 战斗中获得力量 I","color":"gray"}]
execute if score #run ab_relic5 matches 1 run tellraw @s [{"text":"  ","color":"dark_gray"},{"text":"","font":"bounty_abyss:icons"},{"text":" ","color":"light_purple"},{"text":"巨人炉芯","color":"light_purple","bold":true},{"text":" — 最大生命 +4","color":"gray"}]
execute if score #run ab_relic6 matches 1 run tellraw @s [{"text":"  ","color":"dark_gray"},{"text":"","font":"bounty_abyss:icons"},{"text":" ","color":"light_purple"},{"text":"商人的印章","color":"light_purple","bold":true},{"text":" — 进入新的一幕时获得 6 金币","color":"gray"}]
execute if score #run ab_relic7 matches 1 run tellraw @s [{"text":"  ","color":"dark_gray"},{"text":"","font":"bounty_abyss:icons"},{"text":" ","color":"light_purple"},{"text":"幸运硬币","color":"light_purple","bold":true},{"text":" — 重抽费用减少 2 金币","color":"gray"}]
execute if score #run ab_relic8 matches 1 run tellraw @s [{"text":"  ","color":"dark_gray"},{"text":"","font":"bounty_abyss:icons"},{"text":" ","color":"light_purple"},{"text":"猎手图腾","color":"light_purple","bold":true},{"text":" — 每击杀 8 个敌人回复 4 点生命","color":"gray"}]
tellraw @s [{"text":"可选：","color":"dark_gray"},{"text":"[ 离开商店 ]","color":"yellow","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_leave set 1"},"hoverEvent":{"action":"show_text","contents":"离开商店，准备首领战"}},{"text":"   "},{"text":"[ 放弃本次悬赏 ]","color":"red","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_abandon set 1"},"hoverEvent":{"action":"show_text","contents":"结束本局，保留已得印记"}},{"text":"   "},{"text":"[ 查看构筑 ]","color":"light_purple","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_deck set 1"},"hoverEvent":{"action":"show_text","contents":"查看持有的秘卷、流派层数、协同与遗物"}}]
