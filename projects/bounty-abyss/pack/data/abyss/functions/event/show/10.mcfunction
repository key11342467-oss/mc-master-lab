execute unless entity @s[tag=ab_cx_v_abyss_echo] run function abyss:codex/entry/v_abyss_echo
tellraw @s [{"text":"【","color":"gold"},{"text":"深渊回响","color":"gold","bold":true},{"text":"】","color":"gold"}]
tellraw @s [{"text":"深渊的低语沿着岩壁爬来，一声声，唤着你的名字。","color":"white"}]
tellraw @s [{"text":"  [ ","color":"dark_gray"},{"text":"1","color":"yellow","bold":true},{"text":" ] ","color":"dark_gray"},{"text":"倾听（50% 成功）","color":"aqua","bold":true},{"text":"   "},{"text":"[ 选择 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_pick1 set 1"},"hoverEvent":{"action":"show_text","contents":"一半几率获得一张随机秘卷，一半几率失去 2 枚印记"}}]
tellraw @s [{"text":"        一半几率获得一张随机秘卷，一半几率失去 2 枚印记","color":"gray"}]
tellraw @s [{"text":"  [ ","color":"dark_gray"},{"text":"2","color":"yellow","bold":true},{"text":" ] ","color":"dark_gray"},{"text":"屏蔽","color":"aqua","bold":true},{"text":"   "},{"text":"[ 选择 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_pick2 set 1"},"hoverEvent":{"action":"show_text","contents":"获得 4 金币"}}]
tellraw @s [{"text":"        获得 4 金币","color":"gray"}]
tellraw @s [{"text":"  [ ","color":"dark_gray"},{"text":"3","color":"yellow","bold":true},{"text":" ] ","color":"dark_gray"},{"text":"离开","color":"aqua","bold":true},{"text":"   "},{"text":"[ 选择 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_pick3 set 1"},"hoverEvent":{"action":"show_text","contents":"快步穿过这片区域"}}]
tellraw @s [{"text":"        快步穿过这片区域","color":"gray"}]
