scoreboard players set #run ab_choose_ev 11
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/11/1
tellraw @s [{"text":"你扯开荆棘冲进门，带着一身伤口捡起门后的 16 枚金币。","color":"green"}]
