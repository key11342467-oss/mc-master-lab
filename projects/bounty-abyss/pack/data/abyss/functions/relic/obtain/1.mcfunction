scoreboard players set #run ab_relic1 1
scoreboard players set #ok ab_tmp 1
tellraw @s [{"text":"✦ 获得遗物：","color":"light_purple","bold":true},{"text":"血石护符","color":"light_purple","bold":true},{"text":" — 每波清空后回复 4 点生命","color":"gray"}]
function abyss:run/effects
playsound minecraft:item.totem.use master @s ~ ~ ~ 0.5 1.2
