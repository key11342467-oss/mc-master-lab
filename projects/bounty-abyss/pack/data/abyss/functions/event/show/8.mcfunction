execute unless entity @s[tag=ab_cx_v_bounty_note] run function abyss:codex/entry/v_bounty_note
tellraw @s [{"text":"【","color":"gold"},{"text":"悬赏告示","color":"gold","bold":true},{"text":"】","color":"gold"}]
tellraw @s [{"text":"墙上钉着一张未撕干净的悬赏告示，字迹潦草。","color":"white"}]
tellraw @s [{"text":"  [ ","color":"dark_gray"},{"text":"1","color":"yellow","bold":true},{"text":" ] ","color":"dark_gray"},{"text":"撕下","color":"aqua","bold":true},{"text":"   "},{"text":"[ 选择 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_pick1 set 1"},"hoverEvent":{"action":"show_text","contents":"获得 12 金币，但告示后的机关擦伤你 4 点生命"}}]
tellraw @s [{"text":"        获得 12 金币，但告示后的机关擦伤你 4 点生命","color":"gray"}]
tellraw @s [{"text":"  [ ","color":"dark_gray"},{"text":"2","color":"yellow","bold":true},{"text":" ] ","color":"dark_gray"},{"text":"追查（60% 成功）","color":"aqua","bold":true},{"text":"   "},{"text":"[ 选择 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_pick2 set 1"},"hoverEvent":{"action":"show_text","contents":"六成几率获得 18 金币，四成几率失去 6 金币"}}]
tellraw @s [{"text":"        六成几率获得 18 金币，四成几率失去 6 金币","color":"gray"}]
tellraw @s [{"text":"  [ ","color":"dark_gray"},{"text":"3","color":"yellow","bold":true},{"text":" ] ","color":"dark_gray"},{"text":"离开","color":"aqua","bold":true},{"text":"   "},{"text":"[ 选择 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_pick3 set 1"},"hoverEvent":{"action":"show_text","contents":"不理会这张告示"}}]
tellraw @s [{"text":"        不理会这张告示","color":"gray"}]
