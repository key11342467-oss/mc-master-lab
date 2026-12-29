scoreboard players set #run ab_choose_ev 14
scoreboard players set #run ab_choose_opt 2
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/14/2
tellraw @s [{"text":"你朝井底喊了一声。回声撞上石壁，折回来时短了一截，井口的绳结自己转了一圈。","color":"green"}]
