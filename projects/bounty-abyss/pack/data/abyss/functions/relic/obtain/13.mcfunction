execute unless entity @s[tag=ab_cx_r_eagle_feather] run function abyss:codex/entry/r_eagle_feather
scoreboard players set #run ab_relic13 1
scoreboard players add #run ab_relic_cnt 1
scoreboard players set #run ab_last_relic 13
scoreboard players set #ok ab_tmp 1
tellraw @s [{"text":"","font":"bounty_abyss:icons"},{"text":" 获得遗物：","color":"light_purple","bold":true},{"text":"鹰羽","color":"light_purple","bold":true},{"text":" — 猎印持续 +2 秒；对带猎印的目标，箭技伤害 +1","color":"gray"}]
function abyss:run/effects
playsound minecraft:item.totem.use master @s ~ ~ ~ 0.5 1.2
playsound bounty_abyss:sfx_relic master @s ~ ~ ~ 0.8 1.0
