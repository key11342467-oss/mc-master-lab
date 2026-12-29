scoreboard players set #run ab_choose_ev 13
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/13/1
scoreboard players set #run ab_evnext 14
tellraw @s [{"text":"绳头出水，串着两枚铜扣。你把它们收进褡裢，又拢了拢箭囊。","color":"green"}]
