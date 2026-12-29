scoreboard players set #run ab_choose_ev 15
scoreboard players set #run ab_choose_opt 2
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/15/2
tellraw @s [{"text":"你数了一遍烛台，一共九座。数到第九座时，最边上那支自己矮了一截。","color":"green"}]
