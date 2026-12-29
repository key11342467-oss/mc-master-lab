execute unless entity @s[tag=ab_cx_r_night_lamp] run function abyss:codex/entry/r_night_lamp
scoreboard players set #run ab_relic18 1
scoreboard players add #run ab_relic_cnt 1
scoreboard players set #run ab_last_relic 18
scoreboard players set #ok ab_tmp 1
tellraw @s [{"text":"","font":"bounty_abyss:icons"},{"text":" 获得遗物：","color":"light_purple","bold":true},{"text":"守夜灯","color":"light_purple","bold":true},{"text":" — 首领战开始时获得 8 点伤害吸收；首领进入第三阶段时获得速度 I 8 秒与 4 点伤害吸收","color":"gray"}]
function abyss:run/effects
playsound minecraft:item.totem.use master @s ~ ~ ~ 0.5 1.2
playsound bounty_abyss:sfx_relic master @s ~ ~ ~ 0.8 1.0
