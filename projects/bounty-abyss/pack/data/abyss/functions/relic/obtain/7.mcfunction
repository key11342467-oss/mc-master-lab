scoreboard players set #run ab_relic7 1
scoreboard players set #ok ab_tmp 1
tellraw @s [{"text":"✦ 获得遗物：","color":"light_purple","bold":true},{"text":"幸运硬币","color":"light_purple","bold":true},{"text":" — 重抽费用减少 2 金币","color":"gray"}]
function abyss:run/effects
playsound minecraft:item.totem.use master @s ~ ~ ~ 0.5 1.2
