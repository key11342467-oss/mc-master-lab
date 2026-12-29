execute unless entity @s[tag=ab_cx_v_blood_spring] run function abyss:codex/entry/v_blood_spring
tellraw @s [{"text":"【","color":"gold"},{"text":"赤泉","color":"gold","bold":true},{"text":"】","color":"gold"}]
tellraw @s [{"text":"林间渗出一眼猩红泉水，雾气里带着铁锈味。","color":"white"}]
tellraw @s [{"text":"  [ ","color":"dark_gray"},{"text":"1","color":"yellow","bold":true},{"text":" ] ","color":"dark_gray"},{"text":"饮下泉水","color":"aqua","bold":true},{"text":"   "},{"text":"[ 选择 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_pick1 set 1"},"hoverEvent":{"action":"show_text","contents":"回复 8 点生命，失去 5 金币（金币不足时不扣）"}}]
tellraw @s [{"text":"        回复 8 点生命，失去 5 金币（金币不足时不扣）","color":"gray"}]
tellraw @s [{"text":"  [ ","color":"dark_gray"},{"text":"2","color":"yellow","bold":true},{"text":" ] ","color":"dark_gray"},{"text":"投入金片","color":"aqua","bold":true},{"text":"   "},{"text":"[ 选择 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_pick2 set 1"},"hoverEvent":{"action":"show_text","contents":"失去 8 金币，获得 2 枚印记"}}]
tellraw @s [{"text":"        失去 8 金币，获得 2 枚印记","color":"gray"}]
tellraw @s [{"text":"  [ ","color":"dark_gray"},{"text":"3","color":"yellow","bold":true},{"text":" ] ","color":"dark_gray"},{"text":"离开","color":"aqua","bold":true},{"text":"   "},{"text":"[ 选择 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_pick3 set 1"},"hoverEvent":{"action":"show_text","contents":"不碰这眼诡异的泉水"}}]
tellraw @s [{"text":"        不碰这眼诡异的泉水","color":"gray"}]
