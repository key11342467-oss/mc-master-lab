scoreboard players operation #run ab_kills += #delta ab_tmp
execute if score #run ab_lv8 matches 1.. run scoreboard players operation #run ab_blood += #delta ab_tmp
execute if score #run ab_lv8 matches 1.. run function abyss:run/blood_tick
execute if score #run ab_lv8 matches 1.. run function abyss:run/blood_tick
execute if score #run ab_lv8 matches 1.. run function abyss:run/blood_tick
execute if score #run ab_lv19 matches 1 run effect give @s minecraft:speed 3 0 true
execute if score #run ab_lv19 matches 2 run effect give @s minecraft:speed 4 1 true
execute if score #run ab_relic8 matches 1 run function abyss:relic/kill_heal_8
execute if score #run ab_relic10 matches 1 run function abyss:relic/kill_gold_10
execute if score #run ab_relic17 matches 1 run function abyss:relic/kill_gold_17
execute if score #run ab_relic10 matches 1 run function abyss:relic/kill_arrows_10
execute if score #run ab_relic17 matches 1 run function abyss:relic/kill_arrows_17
execute if score #run ab_class matches 2 if score #run ab_lv32 matches 1.. run function abyss:ranger/on_kill
execute if score #run ab_class matches 2 if score #run ab_lv33 matches 1.. run function abyss:ranger/hunt_wind
execute if score #run ab_contract matches 10 run scoreboard players operation @s ab_gold += #delta ab_tmp
execute if score #run ab_contract matches 10 run scoreboard players operation #run ab_gold_total += #delta ab_tmp
