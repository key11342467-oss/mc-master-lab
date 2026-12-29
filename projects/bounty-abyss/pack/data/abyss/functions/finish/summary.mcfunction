tellraw @s [{"text":"──────── 悬赏结算 ────────","color":"dark_gray"}]
tellraw @s [{"text":"深渊印记 +","color":"light_purple","bold":true},{"score":{"name":"#m","objective":"ab_tmp"}},{"text":"   金币 +","color":"yellow"},{"score":{"name":"#g","objective":"ab_tmp"}},{"text":"   击杀 ","color":"gray"},{"score":{"name":"#k","objective":"ab_tmp"}}]
tellraw @s [{"text":"当前总印记：","color":"gray"},{"score":{"name":"@s","objective":"ab_marks"}}]
execute if score #run ab_daily_on matches 1 run function abyss:daily/summary
