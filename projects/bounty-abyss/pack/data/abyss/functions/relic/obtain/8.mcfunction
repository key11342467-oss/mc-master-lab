scoreboard players set #run ab_relic8 1
scoreboard players set #ok ab_tmp 1
tellraw @s [{"text":"✦ 获得遗物：","color":"light_purple","bold":true},{"text":"猎手图腾","color":"light_purple","bold":true},{"text":" — 每击杀 8 个敌人回复 4 点生命","color":"gray"}]
function abyss:run/effects
playsound minecraft:item.totem.use master @s ~ ~ ~ 0.5 1.2
