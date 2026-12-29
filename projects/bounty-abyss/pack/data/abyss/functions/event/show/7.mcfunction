execute unless entity @s[tag=ab_cx_v_stone_tablet] run function abyss:codex/entry/v_stone_tablet
tellraw @s [{"text":"【","color":"gold"},{"text":"石碑低语","color":"gold","bold":true},{"text":"】","color":"gold"}]
tellraw @s [{"text":"半埋的黑色石碑上，古文字在石面上缓缓流动。","color":"white"}]
tellraw @s [{"text":"  [ ","color":"dark_gray"},{"text":"1","color":"yellow","bold":true},{"text":" ] ","color":"dark_gray"},{"text":"解读（50% 成功）","color":"aqua","bold":true},{"text":"   "},{"text":"[ 选择 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_pick1 set 1"},"hoverEvent":{"action":"show_text","contents":"一半几率获得 4 枚印记，一半几率失去 4 点生命（生命不足时不会致死）"}}]
tellraw @s [{"text":"        一半几率获得 4 枚印记，一半几率失去 4 点生命（生命不足时不会致死）","color":"gray"}]
tellraw @s [{"text":"  [ ","color":"dark_gray"},{"text":"2","color":"yellow","bold":true},{"text":" ] ","color":"dark_gray"},{"text":"砸碎","color":"aqua","bold":true},{"text":"   "},{"text":"[ 选择 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_pick2 set 1"},"hoverEvent":{"action":"show_text","contents":"获得 8 金币"}}]
tellraw @s [{"text":"        获得 8 金币","color":"gray"}]
tellraw @s [{"text":"  [ ","color":"dark_gray"},{"text":"3","color":"yellow","bold":true},{"text":" ] ","color":"dark_gray"},{"text":"离开","color":"aqua","bold":true},{"text":"   "},{"text":"[ 选择 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_pick3 set 1"},"hoverEvent":{"action":"show_text","contents":"不触碰流动的文字"}}]
tellraw @s [{"text":"        不触碰流动的文字","color":"gray"}]
