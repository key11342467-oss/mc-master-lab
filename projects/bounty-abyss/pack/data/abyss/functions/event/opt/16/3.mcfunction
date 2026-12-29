scoreboard players set #run ab_choose_ev 16
scoreboard players set #run ab_choose_opt 3
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/16/3
tellraw @s [{"text":"铜环底下压着一小袋碎银。你把铜环挪回原处，灰落了一地。","color":"green"}]
