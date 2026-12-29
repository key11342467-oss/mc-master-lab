execute unless entity @s[tag=ab_cx_r_bronze_string_box] run function abyss:codex/entry/r_bronze_string_box
scoreboard players set #run ab_relic15 1
scoreboard players add #run ab_relic_cnt 1
scoreboard players set #run ab_last_relic 15
scoreboard players set #ok ab_tmp 1
tellraw @s [{"text":"","font":"bounty_abyss:icons"},{"text":" 获得遗物：","color":"light_purple","bold":true},{"text":"铜弦匣","color":"light_purple","bold":true},{"text":" — 每波开始时获得 2 支箭与 2 金币","color":"gray"}]
function abyss:run/effects
playsound minecraft:item.totem.use master @s ~ ~ ~ 0.5 1.2
playsound bounty_abyss:sfx_relic master @s ~ ~ ~ 0.8 1.0
