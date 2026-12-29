scoreboard players set #run ab_choose_ev 4
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/4/1
tellraw @s [{"text":"凹槽吞下你的痛楚，祭坛吐出一卷泛着紫光的卷轴。","color":"green"}]
