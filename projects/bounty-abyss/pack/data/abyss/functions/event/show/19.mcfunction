execute unless entity @s[tag=ab_cx_v_untended_lamp] run function abyss:codex/entry/v_untended_lamp
tellraw @s [{"text":"【","color":"gold"},{"text":"无人收的灯","color":"gold","bold":true},{"text":"】","color":"gold"}]
tellraw @s [{"text":"岔口的石台上搁着一盏还亮着的灯，灯下压着一张折好的纸。","color":"white"}]
tellraw @s [{"text":"  [ ","color":"dark_gray"},{"text":"1","color":"yellow","bold":true},{"text":" ] ","color":"dark_gray"},{"text":"提灯就走","color":"aqua","bold":true},{"text":"   "},{"text":"[ 选择 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_pick1 set 1"},"hoverEvent":{"action":"show_text","contents":"获得 1 件随机遗物。"}}]
tellraw @s [{"text":"        获得 1 件随机遗物。","color":"gray"}]
tellraw @s [{"text":"  [ ","color":"dark_gray"},{"text":"2","color":"yellow","bold":true},{"text":" ] ","color":"dark_gray"},{"text":"展开那张纸","color":"aqua","bold":true},{"text":"   "},{"text":"[ 选择 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_pick2 set 1"},"hoverEvent":{"action":"show_text","contents":"获得 2 枚印记。"}}]
tellraw @s [{"text":"        获得 2 枚印记。","color":"gray"}]
tellraw @s [{"text":"  [ ","color":"dark_gray"},{"text":"3","color":"yellow","bold":true},{"text":" ] ","color":"dark_gray"},{"text":"吹灭灯","color":"aqua","bold":true},{"text":"   "},{"text":"[ 选择 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_pick3 set 1"},"hoverEvent":{"action":"show_text","contents":"回复 4 生命，获得 2 金币。"}}]
tellraw @s [{"text":"        回复 4 生命，获得 2 金币。","color":"gray"}]
