execute unless entity @s[tag=ab_cx_v_pool_boat] run function abyss:codex/entry/v_pool_boat
tellraw @s [{"text":"【","color":"gold"},{"text":"池边的空舟","color":"gold","bold":true},{"text":"】","color":"gold"}]
tellraw @s [{"text":"静水边系着一条空舟，缆绳松了半扣，舟里积着浅浅一层水。","color":"white"}]
tellraw @s [{"text":"  [ ","color":"dark_gray"},{"text":"1","color":"yellow","bold":true},{"text":" ] ","color":"dark_gray"},{"text":"舀干舟里的水","color":"aqua","bold":true},{"text":"   "},{"text":"[ 选择 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_pick1 set 1"},"hoverEvent":{"action":"show_text","contents":"获得 5 金币与 1 枚印记。"}}]
tellraw @s [{"text":"        获得 5 金币与 1 枚印记。","color":"gray"}]
tellraw @s [{"text":"  [ ","color":"dark_gray"},{"text":"2","color":"yellow","bold":true},{"text":" ] ","color":"dark_gray"},{"text":"下水推舟","color":"aqua","bold":true},{"text":"   "},{"text":"[ 选择 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_pick2 set 1"},"hoverEvent":{"action":"show_text","contents":"失去 2 生命，获得 1 张随机卡牌。"}}]
tellraw @s [{"text":"        失去 2 生命，获得 1 张随机卡牌。","color":"gray"}]
tellraw @s [{"text":"  [ ","color":"dark_gray"},{"text":"3","color":"yellow","bold":true},{"text":" ] ","color":"dark_gray"},{"text":"在舟里坐一会儿","color":"aqua","bold":true},{"text":"   "},{"text":"[ 选择 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_pick3 set 1"},"hoverEvent":{"action":"show_text","contents":"回复 4 生命。"}}]
tellraw @s [{"text":"        回复 4 生命。","color":"gray"}]
