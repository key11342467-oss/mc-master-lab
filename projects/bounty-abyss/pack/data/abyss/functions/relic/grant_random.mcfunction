scoreboard players set #ok ab_tmp 0
execute if score #t3 ab_tmp matches 0 if predicate abyss:relic/start/1 run scoreboard players set #t3 ab_tmp 1
execute if score #t3 ab_tmp matches 0 if predicate abyss:relic/start/2 run scoreboard players set #t3 ab_tmp 2
execute if score #t3 ab_tmp matches 0 if predicate abyss:relic/start/3 run scoreboard players set #t3 ab_tmp 3
execute if score #t3 ab_tmp matches 0 if predicate abyss:relic/start/4 run scoreboard players set #t3 ab_tmp 4
execute if score #t3 ab_tmp matches 0 if predicate abyss:relic/start/5 run scoreboard players set #t3 ab_tmp 5
execute if score #t3 ab_tmp matches 0 if predicate abyss:relic/start/6 run scoreboard players set #t3 ab_tmp 6
execute if score #t3 ab_tmp matches 0 if predicate abyss:relic/start/7 run scoreboard players set #t3 ab_tmp 7
execute if score #t3 ab_tmp matches 0 run scoreboard players set #t3 ab_tmp 8
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
execute if score #t1 ab_tmp matches 9.. run scoreboard players remove #t1 ab_tmp 8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
scoreboard players add #t1 ab_tmp 1
execute if score #t1 ab_tmp matches 9.. run scoreboard players remove #t1 ab_tmp 8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
scoreboard players add #t1 ab_tmp 2
execute if score #t1 ab_tmp matches 9.. run scoreboard players remove #t1 ab_tmp 8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
scoreboard players add #t1 ab_tmp 3
execute if score #t1 ab_tmp matches 9.. run scoreboard players remove #t1 ab_tmp 8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
scoreboard players add #t1 ab_tmp 4
execute if score #t1 ab_tmp matches 9.. run scoreboard players remove #t1 ab_tmp 8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
scoreboard players add #t1 ab_tmp 5
execute if score #t1 ab_tmp matches 9.. run scoreboard players remove #t1 ab_tmp 8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
scoreboard players add #t1 ab_tmp 6
execute if score #t1 ab_tmp matches 9.. run scoreboard players remove #t1 ab_tmp 8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
scoreboard players add #t1 ab_tmp 7
execute if score #t1 ab_tmp matches 9.. run scoreboard players remove #t1 ab_tmp 8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
