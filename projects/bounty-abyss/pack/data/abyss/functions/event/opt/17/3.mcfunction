scoreboard players set #run ab_choose_ev 17
scoreboard players set #run ab_choose_opt 3
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/17/3
tellraw @s [{"text":"白地比看着更软，鞋底陷下去半寸。你走得急，还是被碎石划了一下。","color":"green"}]
