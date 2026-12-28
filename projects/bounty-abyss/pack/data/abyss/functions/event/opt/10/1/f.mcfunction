scoreboard players set #run ab_choose_ev 10
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 0
function abyss:event/fx/10/1/f
tellraw @s [{"text":"低语撕裂了你的意志——你失去 2 枚印记。","color":"yellow"}]
