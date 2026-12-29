execute unless entity @s[tag=ab_cx_r_gold_magnet] run function abyss:codex/entry/r_gold_magnet
scoreboard players set #run ab_relic2 1
scoreboard players add #run ab_relic_cnt 1
scoreboard players set #run ab_last_relic 2
scoreboard players set #ok ab_tmp 1
tellraw @s [{"text":"","font":"bounty_abyss:icons"},{"text":" 获得遗物：","color":"light_purple","bold":true},{"text":"聚金磁石","color":"light_purple","bold":true},{"text":" — 每波清空额外获得 3 金币","color":"gray"}]
function abyss:run/effects
playsound minecraft:item.totem.use master @s ~ ~ ~ 0.5 1.2
playsound bounty_abyss:sfx_relic master @s ~ ~ ~ 0.8 1.0
