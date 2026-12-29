execute unless entity @s[tag=ab_cx_r_backup_string] run function abyss:codex/entry/r_backup_string
scoreboard players set #run ab_relic20 1
scoreboard players add #run ab_relic_cnt 1
scoreboard players set #run ab_last_relic 20
scoreboard players set #ok ab_tmp 1
tellraw @s [{"text":"","font":"bounty_abyss:icons"},{"text":" 获得遗物：","color":"light_purple","bold":true},{"text":"备份弦","color":"light_purple","bold":true},{"text":" — 每幕开始时获得 6 支箭与 1 金币","color":"gray"}]
function abyss:run/effects
playsound minecraft:item.totem.use master @s ~ ~ ~ 0.5 1.2
playsound bounty_abyss:sfx_relic master @s ~ ~ ~ 0.8 1.0
