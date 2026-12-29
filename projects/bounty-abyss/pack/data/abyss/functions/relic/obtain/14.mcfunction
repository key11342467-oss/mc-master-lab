execute unless entity @s[tag=ab_cx_r_bronze_whistle] run function abyss:codex/entry/r_bronze_whistle
scoreboard players set #run ab_relic14 1
scoreboard players add #run ab_relic_cnt 1
scoreboard players set #run ab_last_relic 14
scoreboard players set #ok ab_tmp 1
tellraw @s [{"text":"","font":"bounty_abyss:icons"},{"text":" 获得遗物：","color":"light_purple","bold":true},{"text":"赤铜哨","color":"light_purple","bold":true},{"text":" — 每波清空时，若生命不高于一半，额外回复 8 生命","color":"gray"}]
function abyss:run/effects
playsound minecraft:item.totem.use master @s ~ ~ ~ 0.5 1.2
playsound bounty_abyss:sfx_relic master @s ~ ~ ~ 0.8 1.0
