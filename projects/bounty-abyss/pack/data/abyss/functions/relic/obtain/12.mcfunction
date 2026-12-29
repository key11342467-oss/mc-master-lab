execute unless entity @s[tag=ab_cx_r_wind_chime] run function abyss:codex/entry/r_wind_chime
scoreboard players set #run ab_relic12 1
scoreboard players add #run ab_relic_cnt 1
scoreboard players set #run ab_last_relic 12
scoreboard players set #ok ab_tmp 1
tellraw @s [{"text":"","font":"bounty_abyss:icons"},{"text":" 获得遗物：","color":"light_purple","bold":true},{"text":"风铃","color":"light_purple","bold":true},{"text":" — 全部主动技能冷却缩短 8 tick（与回响铃铛叠加）","color":"gray"}]
function abyss:run/effects
playsound minecraft:item.totem.use master @s ~ ~ ~ 0.5 1.2
playsound bounty_abyss:sfx_relic master @s ~ ~ ~ 0.8 1.0
