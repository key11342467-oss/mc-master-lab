scoreboard players set #run ab_choose_ev 9
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/9/1
tellraw @s [{"text":"老兵把徽章塞进你手里，顺手在你肩上留下一道血口——你得到了一件遗物。","color":"green"}]
