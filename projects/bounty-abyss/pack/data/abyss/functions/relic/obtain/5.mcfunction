scoreboard players set #run ab_relic5 1
scoreboard players set #ok ab_tmp 1
tellraw @s [{"text":"✦ 获得遗物：","color":"light_purple","bold":true},{"text":"巨人心脏","color":"light_purple","bold":true},{"text":" — 最大生命 +4","color":"gray"}]
function abyss:run/effects
playsound minecraft:item.totem.use master @s ~ ~ ~ 0.5 1.2
