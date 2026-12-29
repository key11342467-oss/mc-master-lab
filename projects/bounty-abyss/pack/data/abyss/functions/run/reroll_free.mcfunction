scoreboard players set #run ab_free_reroll 0
function abyss:draft/roll
function abyss:draft/show
tellraw @s [{"text":"[旧牌匣] ","color":"gold","bold":true},{"text":"本局首次重抽免费。","color":"green"}]
playsound minecraft:ui.button.click master @s ~ ~ ~ 0.7 1.2
