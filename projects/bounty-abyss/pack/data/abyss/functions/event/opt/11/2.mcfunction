scoreboard players set #run ab_choose_ev 11
scoreboard players set #run ab_choose_opt 2
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/11/2
tellraw @s [{"text":"守门人收了金币，扔给你 3 枚印记并让开了路。","color":"green"}]
