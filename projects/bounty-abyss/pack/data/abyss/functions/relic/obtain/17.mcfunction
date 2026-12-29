execute unless entity @s[tag=ab_cx_r_gale_box] run function abyss:codex/entry/r_gale_box
scoreboard players set #run ab_relic17 1
scoreboard players add #run ab_relic_cnt 1
scoreboard players set #run ab_last_relic 17
scoreboard players set #ok ab_tmp 1
tellraw @s [{"text":"","font":"bounty_abyss:icons"},{"text":" 获得遗物：","color":"light_purple","bold":true},{"text":"回风匣","color":"light_purple","bold":true},{"text":" — 每击杀 4 个敌人获得 1 金币；游侠额外获得 2 支箭；每波首次箭矢少于 4 支时补到 8 支","color":"gray"}]
function abyss:run/effects
playsound minecraft:item.totem.use master @s ~ ~ ~ 0.5 1.2
playsound bounty_abyss:sfx_relic master @s ~ ~ ~ 0.8 1.0
