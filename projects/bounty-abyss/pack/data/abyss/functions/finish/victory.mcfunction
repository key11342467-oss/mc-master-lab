scoreboard players set #run ab_daily_win 1
scoreboard players add #run ab_run_marks 5
function abyss:finish/bank
title @s times 10 70 20
title @s title [{"text":"深渊征服者","color":"gold","bold":true}]
title @s subtitle [{"text":"三幕皆破，王座上的回响终于沉寂。","color":"yellow"}]
playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1.0 1.0
function abyss:finish/summary
scoreboard players set #st_mode ab_stele 1
function abyss:stele/carve
function abyss:run/cleanup
function abyss:stele/notify
