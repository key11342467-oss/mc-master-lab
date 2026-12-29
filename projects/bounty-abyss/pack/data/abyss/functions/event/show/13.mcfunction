execute unless entity @s[tag=ab_cx_v_well_knot] run function abyss:codex/entry/v_well_knot
tellraw @s [{"text":"【","color":"gold"},{"text":"井台绳结","color":"gold","bold":true},{"text":"】","color":"gold"}]
tellraw @s [{"text":"井台的石沿上绕着三圈新绳，绳头垂进水里，井口腾着凉气。","color":"white"}]
tellraw @s [{"text":"  [ ","color":"dark_gray"},{"text":"1","color":"yellow","bold":true},{"text":" ] ","color":"dark_gray"},{"text":"提起井绳","color":"aqua","bold":true},{"text":"   "},{"text":"[ 选择 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_pick1 set 1"},"hoverEvent":{"action":"show_text","contents":"获得 2 金币与 6 支箭；随后进入下一段。"}}]
tellraw @s [{"text":"        获得 2 金币与 6 支箭；随后进入下一段。","color":"gray"}]
tellraw @s [{"text":"  [ ","color":"dark_gray"},{"text":"2","color":"yellow","bold":true},{"text":" ] ","color":"dark_gray"},{"text":"往井里丢一枚铜钱","color":"aqua","bold":true},{"text":"   "},{"text":"[ 选择 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_pick2 set 1"},"hoverEvent":{"action":"show_text","contents":"失去 1 金币，回复 4 生命。"}}]
tellraw @s [{"text":"        失去 1 金币，回复 4 生命。","color":"gray"}]
tellraw @s [{"text":"  [ ","color":"dark_gray"},{"text":"3","color":"yellow","bold":true},{"text":" ] ","color":"dark_gray"},{"text":"把绳结系回原处","color":"aqua","bold":true},{"text":"   "},{"text":"[ 选择 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_pick3 set 1"},"hoverEvent":{"action":"show_text","contents":"获得 1 枚印记。"}}]
tellraw @s [{"text":"        获得 1 枚印记。","color":"gray"}]
