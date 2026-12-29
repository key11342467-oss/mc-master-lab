scoreboard players set #run ab_choose_ev 15
scoreboard players set #run ab_choose_opt 3
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/15/3
tellraw @s [{"text":"你取走半截残烛。铜台底下压着一枚铜钱，铜钱边沿磨得发亮。","color":"green"}]
