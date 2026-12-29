advancement revoke @s only abyss:unlock_open
function abyss:unlock/count
tellraw @s [{"text":"觉醒祭坛","color":"gold","bold":true},{"text":" · 累计印记 ","color":"gray"},{"score":{"name":"@s","objective":"ab_marks"}},{"text":" · 已觉醒 ","color":"gray"},{"score":{"name":"#uc","objective":"ab_tmp"}},{"text":"/8","color":"gray"}]
function abyss:unlock/line/1
function abyss:unlock/line/2
function abyss:unlock/line/3
function abyss:unlock/line/4
function abyss:unlock/line/5
function abyss:unlock/line/6
function abyss:unlock/line/7
function abyss:unlock/line/8
tellraw @s [{"text":"点击 [解锁] 或输入 /trigger ab_unlock set 1..8 购买；/trigger ab_unlock set 9 刷新页面。","color":"gray"}]
