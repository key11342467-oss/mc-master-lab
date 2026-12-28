scoreboard players set #run ab_choose_ev 4
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/4/1
tellraw @s [{"text":"鲜血渗入凹槽，祭坛吐出一卷闪着紫光的秘卷。","color":"green"}]
