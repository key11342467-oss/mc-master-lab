execute unless entity @s[tag=ab_cx_r_blood_stone] run function abyss:codex/entry/r_blood_stone
scoreboard players set #run ab_relic1 1
scoreboard players add #run ab_relic_cnt 1
scoreboard players set #run ab_last_relic 1
scoreboard players set #ok ab_tmp 1
tellraw @s [{"text":"","font":"bounty_abyss:icons"},{"text":" 获得遗物：","color":"light_purple","bold":true},{"text":"赤石护符","color":"light_purple","bold":true},{"text":" — 每波清空后回复 4 点生命","color":"gray"}]
function abyss:run/effects
playsound minecraft:item.totem.use master @s ~ ~ ~ 0.5 1.2
playsound bounty_abyss:sfx_relic master @s ~ ~ ~ 0.8 1.0
