scoreboard players set #run ab_choose_ev 9
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/9/1
tellraw @s [{"text":"老兵把徽章按进你怀里，在你背上划开一道口子——你得到了一件旧物。","color":"green"}]
