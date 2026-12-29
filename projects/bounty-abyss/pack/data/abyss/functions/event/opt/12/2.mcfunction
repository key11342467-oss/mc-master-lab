scoreboard players set #run ab_choose_ev 12
scoreboard players set #run ab_choose_opt 2
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/12/2
tellraw @s [{"text":"你把行囊翻了个底朝天，整理出一卷卷轴。","color":"green"}]
