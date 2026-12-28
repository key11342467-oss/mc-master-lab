scoreboard players set #run ab_relic4 1
scoreboard players set #ok ab_tmp 1
tellraw @s [{"text":"✦ 获得遗物：","color":"light_purple","bold":true},{"text":"战旗残片","color":"light_purple","bold":true},{"text":" — 战斗中获得力量 I","color":"gray"}]
function abyss:run/effects
playsound minecraft:item.totem.use master @s ~ ~ ~ 0.5 1.2
