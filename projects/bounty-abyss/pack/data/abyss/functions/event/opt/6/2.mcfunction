scoreboard players set #run ab_choose_ev 6
scoreboard players set #run ab_choose_opt 2
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/6/2
tellraw @s [{"text":"迷雾被火焰驱散，一枚印记落在灰烬里。","color":"green"}]
