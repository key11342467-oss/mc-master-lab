scoreboard players set #run ab_choose_ev 5
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/5/1
tellraw @s [{"text":"冒险者感激地递给你 3 枚刻着悬赏纹章的印记。","color":"green"}]
