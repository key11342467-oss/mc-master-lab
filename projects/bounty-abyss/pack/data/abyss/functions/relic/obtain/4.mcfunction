execute unless entity @s[tag=ab_cx_r_war_banner] run function abyss:codex/entry/r_war_banner
scoreboard players set #run ab_relic4 1
scoreboard players add #run ab_relic_cnt 1
scoreboard players set #run ab_last_relic 4
scoreboard players set #ok ab_tmp 1
tellraw @s [{"text":"","font":"bounty_abyss:icons"},{"text":" 获得遗物：","color":"light_purple","bold":true},{"text":"战旗残片","color":"light_purple","bold":true},{"text":" — 战斗中获得力量 I","color":"gray"}]
function abyss:run/effects
playsound minecraft:item.totem.use master @s ~ ~ ~ 0.5 1.2
playsound bounty_abyss:sfx_relic master @s ~ ~ ~ 0.8 1.0
