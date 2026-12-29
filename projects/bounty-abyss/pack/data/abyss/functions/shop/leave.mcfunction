execute unless score #run ab_rift_on matches 1 run function abyss:route/complete
execute if score #run ab_rift_on matches 1 run function abyss:rift/shop_done
tellraw @s [{"text":"[商店] ","color":"aqua","bold":true},{"text":"你带着货物离开了流浪商人。","color":"gray"}]
