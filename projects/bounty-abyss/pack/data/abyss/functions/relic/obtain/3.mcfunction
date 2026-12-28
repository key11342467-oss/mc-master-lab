scoreboard players set #run ab_relic3 1
scoreboard players set #ok ab_tmp 1
tellraw @s [{"text":"✦ 获得遗物：","color":"light_purple","bold":true},{"text":"回响铃铛","color":"light_purple","bold":true},{"text":" — 主动技能冷却缩短 10 tick","color":"gray"}]
function abyss:run/effects
playsound minecraft:item.totem.use master @s ~ ~ ~ 0.5 1.2
