scoreboard players set #run ab_relic2 1
scoreboard players set #ok ab_tmp 1
tellraw @s [{"text":"✦ 获得遗物：","color":"light_purple","bold":true},{"text":"金币磁石","color":"light_purple","bold":true},{"text":" — 每波清空额外获得 3 金币","color":"gray"}]
function abyss:run/effects
playsound minecraft:item.totem.use master @s ~ ~ ~ 0.5 1.2
