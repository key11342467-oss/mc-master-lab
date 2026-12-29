scoreboard players set #run ab_choose_ev 9
scoreboard players set #run ab_choose_opt 2
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/9/2
tellraw @s [{"text":"老兵叹了口气，把一只钱袋推到你面前，12 枚金片在袋口发亮。","color":"green"}]
