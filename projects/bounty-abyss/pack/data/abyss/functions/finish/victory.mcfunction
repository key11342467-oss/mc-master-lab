scoreboard players set #run ab_daily_win 1
scoreboard players add #run ab_run_marks 5
function abyss:finish/bank
title @s times 10 70 20
title @s title [{"text":"深渊征服者","color":"gold","bold":true}]
title @s subtitle [{"text":"三幕皆破，王座上的回响终于沉寂。","color":"yellow"}]
playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1.0 1.0
# C4 W1 首领图鉴兜底（正常由 codex/room/a{act}s3 解锁；调用方守卫防重复）
execute unless entity @s[tag=ab_cx_b_ravager_warlord] run function abyss:codex/entry/b_ravager_warlord
execute unless entity @s[tag=ab_cx_b_blaze_king] run function abyss:codex/entry/b_blaze_king
execute unless entity @s[tag=ab_cx_b_abyss_lord] run function abyss:codex/entry/b_abyss_lord
function abyss:finish/summary
scoreboard players set #st_mode ab_stele 1
function abyss:stele/carve
function abyss:run/cleanup
function abyss:stele/notify
