scoreboard players set #ok ab_tmp 0
execute if score #t3 ab_tmp matches 0 if predicate abyss:relic/start/1 run scoreboard players set #t3 ab_tmp 1
execute if score #t3 ab_tmp matches 0 if predicate abyss:relic/start/2 run scoreboard players set #t3 ab_tmp 2
execute if score #t3 ab_tmp matches 0 if predicate abyss:relic/start/3 run scoreboard players set #t3 ab_tmp 3
execute if score #t3 ab_tmp matches 0 if predicate abyss:relic/start/4 run scoreboard players set #t3 ab_tmp 4
execute if score #t3 ab_tmp matches 0 if predicate abyss:relic/start/5 run scoreboard players set #t3 ab_tmp 5
execute if score #t3 ab_tmp matches 0 if predicate abyss:relic/start/6 run scoreboard players set #t3 ab_tmp 6
execute if score #t3 ab_tmp matches 0 if predicate abyss:relic/start/7 run scoreboard players set #t3 ab_tmp 7
execute if score #t3 ab_tmp matches 0 if predicate abyss:relic/start/8 run scoreboard players set #t3 ab_tmp 8
execute if score #t3 ab_tmp matches 0 if predicate abyss:relic/start/9 run scoreboard players set #t3 ab_tmp 9
execute if score #t3 ab_tmp matches 0 if predicate abyss:relic/start/10 run scoreboard players set #t3 ab_tmp 10
execute if score #t3 ab_tmp matches 0 if predicate abyss:relic/start/11 run scoreboard players set #t3 ab_tmp 11
execute if score #t3 ab_tmp matches 0 if predicate abyss:relic/start/12 run scoreboard players set #t3 ab_tmp 12
execute if score #t3 ab_tmp matches 0 if predicate abyss:relic/start/13 run scoreboard players set #t3 ab_tmp 13
execute if score #t3 ab_tmp matches 0 if predicate abyss:relic/start/14 run scoreboard players set #t3 ab_tmp 14
execute if score #t3 ab_tmp matches 0 if predicate abyss:relic/start/15 run scoreboard players set #t3 ab_tmp 15
execute if score #t3 ab_tmp matches 0 if predicate abyss:relic/start/16 run scoreboard players set #t3 ab_tmp 16
execute if score #t3 ab_tmp matches 0 if predicate abyss:relic/start/17 run scoreboard players set #t3 ab_tmp 17
execute if score #t3 ab_tmp matches 0 if predicate abyss:relic/start/18 run scoreboard players set #t3 ab_tmp 18
execute if score #t3 ab_tmp matches 0 if predicate abyss:relic/start/19 run scoreboard players set #t3 ab_tmp 19
execute if score #t3 ab_tmp matches 0 run scoreboard players set #t3 ab_tmp 20
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
execute if score #t1 ab_tmp matches 21.. run scoreboard players remove #t1 ab_tmp 20
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 9 if score #run ab_relic9 matches 0 run function abyss:relic/obtain/9
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 10 if score #run ab_relic10 matches 0 run function abyss:relic/obtain/10
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 11 if score #run ab_relic11 matches 0 run function abyss:relic/obtain/11
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 12 if score #run ab_relic12 matches 0 run function abyss:relic/obtain/12
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 13 if score #run ab_relic13 matches 0 run function abyss:relic/obtain/13
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 14 if score #run ab_relic14 matches 0 run function abyss:relic/obtain/14
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 15 if score #run ab_relic15 matches 0 run function abyss:relic/obtain/15
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 16 if score #run ab_relic16 matches 0 run function abyss:relic/obtain/16
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 17 if score #run ab_relic17 matches 0 run function abyss:relic/obtain/17
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 18 if score #run ab_relic18 matches 0 run function abyss:relic/obtain/18
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 19 if score #run ab_relic19 matches 0 run function abyss:relic/obtain/19
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 20 if score #run ab_relic20 matches 0 run function abyss:relic/obtain/20
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
scoreboard players add #t1 ab_tmp 1
execute if score #t1 ab_tmp matches 21.. run scoreboard players remove #t1 ab_tmp 20
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 9 if score #run ab_relic9 matches 0 run function abyss:relic/obtain/9
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 10 if score #run ab_relic10 matches 0 run function abyss:relic/obtain/10
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 11 if score #run ab_relic11 matches 0 run function abyss:relic/obtain/11
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 12 if score #run ab_relic12 matches 0 run function abyss:relic/obtain/12
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 13 if score #run ab_relic13 matches 0 run function abyss:relic/obtain/13
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 14 if score #run ab_relic14 matches 0 run function abyss:relic/obtain/14
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 15 if score #run ab_relic15 matches 0 run function abyss:relic/obtain/15
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 16 if score #run ab_relic16 matches 0 run function abyss:relic/obtain/16
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 17 if score #run ab_relic17 matches 0 run function abyss:relic/obtain/17
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 18 if score #run ab_relic18 matches 0 run function abyss:relic/obtain/18
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 19 if score #run ab_relic19 matches 0 run function abyss:relic/obtain/19
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 20 if score #run ab_relic20 matches 0 run function abyss:relic/obtain/20
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
scoreboard players add #t1 ab_tmp 2
execute if score #t1 ab_tmp matches 21.. run scoreboard players remove #t1 ab_tmp 20
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 9 if score #run ab_relic9 matches 0 run function abyss:relic/obtain/9
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 10 if score #run ab_relic10 matches 0 run function abyss:relic/obtain/10
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 11 if score #run ab_relic11 matches 0 run function abyss:relic/obtain/11
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 12 if score #run ab_relic12 matches 0 run function abyss:relic/obtain/12
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 13 if score #run ab_relic13 matches 0 run function abyss:relic/obtain/13
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 14 if score #run ab_relic14 matches 0 run function abyss:relic/obtain/14
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 15 if score #run ab_relic15 matches 0 run function abyss:relic/obtain/15
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 16 if score #run ab_relic16 matches 0 run function abyss:relic/obtain/16
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 17 if score #run ab_relic17 matches 0 run function abyss:relic/obtain/17
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 18 if score #run ab_relic18 matches 0 run function abyss:relic/obtain/18
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 19 if score #run ab_relic19 matches 0 run function abyss:relic/obtain/19
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 20 if score #run ab_relic20 matches 0 run function abyss:relic/obtain/20
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
scoreboard players add #t1 ab_tmp 3
execute if score #t1 ab_tmp matches 21.. run scoreboard players remove #t1 ab_tmp 20
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 9 if score #run ab_relic9 matches 0 run function abyss:relic/obtain/9
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 10 if score #run ab_relic10 matches 0 run function abyss:relic/obtain/10
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 11 if score #run ab_relic11 matches 0 run function abyss:relic/obtain/11
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 12 if score #run ab_relic12 matches 0 run function abyss:relic/obtain/12
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 13 if score #run ab_relic13 matches 0 run function abyss:relic/obtain/13
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 14 if score #run ab_relic14 matches 0 run function abyss:relic/obtain/14
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 15 if score #run ab_relic15 matches 0 run function abyss:relic/obtain/15
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 16 if score #run ab_relic16 matches 0 run function abyss:relic/obtain/16
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 17 if score #run ab_relic17 matches 0 run function abyss:relic/obtain/17
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 18 if score #run ab_relic18 matches 0 run function abyss:relic/obtain/18
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 19 if score #run ab_relic19 matches 0 run function abyss:relic/obtain/19
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 20 if score #run ab_relic20 matches 0 run function abyss:relic/obtain/20
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
scoreboard players add #t1 ab_tmp 4
execute if score #t1 ab_tmp matches 21.. run scoreboard players remove #t1 ab_tmp 20
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 9 if score #run ab_relic9 matches 0 run function abyss:relic/obtain/9
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 10 if score #run ab_relic10 matches 0 run function abyss:relic/obtain/10
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 11 if score #run ab_relic11 matches 0 run function abyss:relic/obtain/11
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 12 if score #run ab_relic12 matches 0 run function abyss:relic/obtain/12
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 13 if score #run ab_relic13 matches 0 run function abyss:relic/obtain/13
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 14 if score #run ab_relic14 matches 0 run function abyss:relic/obtain/14
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 15 if score #run ab_relic15 matches 0 run function abyss:relic/obtain/15
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 16 if score #run ab_relic16 matches 0 run function abyss:relic/obtain/16
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 17 if score #run ab_relic17 matches 0 run function abyss:relic/obtain/17
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 18 if score #run ab_relic18 matches 0 run function abyss:relic/obtain/18
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 19 if score #run ab_relic19 matches 0 run function abyss:relic/obtain/19
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 20 if score #run ab_relic20 matches 0 run function abyss:relic/obtain/20
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
scoreboard players add #t1 ab_tmp 5
execute if score #t1 ab_tmp matches 21.. run scoreboard players remove #t1 ab_tmp 20
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 9 if score #run ab_relic9 matches 0 run function abyss:relic/obtain/9
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 10 if score #run ab_relic10 matches 0 run function abyss:relic/obtain/10
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 11 if score #run ab_relic11 matches 0 run function abyss:relic/obtain/11
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 12 if score #run ab_relic12 matches 0 run function abyss:relic/obtain/12
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 13 if score #run ab_relic13 matches 0 run function abyss:relic/obtain/13
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 14 if score #run ab_relic14 matches 0 run function abyss:relic/obtain/14
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 15 if score #run ab_relic15 matches 0 run function abyss:relic/obtain/15
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 16 if score #run ab_relic16 matches 0 run function abyss:relic/obtain/16
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 17 if score #run ab_relic17 matches 0 run function abyss:relic/obtain/17
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 18 if score #run ab_relic18 matches 0 run function abyss:relic/obtain/18
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 19 if score #run ab_relic19 matches 0 run function abyss:relic/obtain/19
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 20 if score #run ab_relic20 matches 0 run function abyss:relic/obtain/20
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
scoreboard players add #t1 ab_tmp 6
execute if score #t1 ab_tmp matches 21.. run scoreboard players remove #t1 ab_tmp 20
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 9 if score #run ab_relic9 matches 0 run function abyss:relic/obtain/9
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 10 if score #run ab_relic10 matches 0 run function abyss:relic/obtain/10
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 11 if score #run ab_relic11 matches 0 run function abyss:relic/obtain/11
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 12 if score #run ab_relic12 matches 0 run function abyss:relic/obtain/12
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 13 if score #run ab_relic13 matches 0 run function abyss:relic/obtain/13
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 14 if score #run ab_relic14 matches 0 run function abyss:relic/obtain/14
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 15 if score #run ab_relic15 matches 0 run function abyss:relic/obtain/15
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 16 if score #run ab_relic16 matches 0 run function abyss:relic/obtain/16
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 17 if score #run ab_relic17 matches 0 run function abyss:relic/obtain/17
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 18 if score #run ab_relic18 matches 0 run function abyss:relic/obtain/18
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 19 if score #run ab_relic19 matches 0 run function abyss:relic/obtain/19
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 20 if score #run ab_relic20 matches 0 run function abyss:relic/obtain/20
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
scoreboard players add #t1 ab_tmp 7
execute if score #t1 ab_tmp matches 21.. run scoreboard players remove #t1 ab_tmp 20
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 9 if score #run ab_relic9 matches 0 run function abyss:relic/obtain/9
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 10 if score #run ab_relic10 matches 0 run function abyss:relic/obtain/10
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 11 if score #run ab_relic11 matches 0 run function abyss:relic/obtain/11
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 12 if score #run ab_relic12 matches 0 run function abyss:relic/obtain/12
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 13 if score #run ab_relic13 matches 0 run function abyss:relic/obtain/13
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 14 if score #run ab_relic14 matches 0 run function abyss:relic/obtain/14
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 15 if score #run ab_relic15 matches 0 run function abyss:relic/obtain/15
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 16 if score #run ab_relic16 matches 0 run function abyss:relic/obtain/16
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 17 if score #run ab_relic17 matches 0 run function abyss:relic/obtain/17
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 18 if score #run ab_relic18 matches 0 run function abyss:relic/obtain/18
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 19 if score #run ab_relic19 matches 0 run function abyss:relic/obtain/19
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 20 if score #run ab_relic20 matches 0 run function abyss:relic/obtain/20
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
scoreboard players add #t1 ab_tmp 8
execute if score #t1 ab_tmp matches 21.. run scoreboard players remove #t1 ab_tmp 20
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 9 if score #run ab_relic9 matches 0 run function abyss:relic/obtain/9
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 10 if score #run ab_relic10 matches 0 run function abyss:relic/obtain/10
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 11 if score #run ab_relic11 matches 0 run function abyss:relic/obtain/11
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 12 if score #run ab_relic12 matches 0 run function abyss:relic/obtain/12
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 13 if score #run ab_relic13 matches 0 run function abyss:relic/obtain/13
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 14 if score #run ab_relic14 matches 0 run function abyss:relic/obtain/14
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 15 if score #run ab_relic15 matches 0 run function abyss:relic/obtain/15
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 16 if score #run ab_relic16 matches 0 run function abyss:relic/obtain/16
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 17 if score #run ab_relic17 matches 0 run function abyss:relic/obtain/17
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 18 if score #run ab_relic18 matches 0 run function abyss:relic/obtain/18
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 19 if score #run ab_relic19 matches 0 run function abyss:relic/obtain/19
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 20 if score #run ab_relic20 matches 0 run function abyss:relic/obtain/20
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
scoreboard players add #t1 ab_tmp 9
execute if score #t1 ab_tmp matches 21.. run scoreboard players remove #t1 ab_tmp 20
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 9 if score #run ab_relic9 matches 0 run function abyss:relic/obtain/9
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 10 if score #run ab_relic10 matches 0 run function abyss:relic/obtain/10
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 11 if score #run ab_relic11 matches 0 run function abyss:relic/obtain/11
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 12 if score #run ab_relic12 matches 0 run function abyss:relic/obtain/12
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 13 if score #run ab_relic13 matches 0 run function abyss:relic/obtain/13
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 14 if score #run ab_relic14 matches 0 run function abyss:relic/obtain/14
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 15 if score #run ab_relic15 matches 0 run function abyss:relic/obtain/15
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 16 if score #run ab_relic16 matches 0 run function abyss:relic/obtain/16
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 17 if score #run ab_relic17 matches 0 run function abyss:relic/obtain/17
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 18 if score #run ab_relic18 matches 0 run function abyss:relic/obtain/18
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 19 if score #run ab_relic19 matches 0 run function abyss:relic/obtain/19
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 20 if score #run ab_relic20 matches 0 run function abyss:relic/obtain/20
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
scoreboard players add #t1 ab_tmp 10
execute if score #t1 ab_tmp matches 21.. run scoreboard players remove #t1 ab_tmp 20
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 9 if score #run ab_relic9 matches 0 run function abyss:relic/obtain/9
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 10 if score #run ab_relic10 matches 0 run function abyss:relic/obtain/10
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 11 if score #run ab_relic11 matches 0 run function abyss:relic/obtain/11
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 12 if score #run ab_relic12 matches 0 run function abyss:relic/obtain/12
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 13 if score #run ab_relic13 matches 0 run function abyss:relic/obtain/13
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 14 if score #run ab_relic14 matches 0 run function abyss:relic/obtain/14
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 15 if score #run ab_relic15 matches 0 run function abyss:relic/obtain/15
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 16 if score #run ab_relic16 matches 0 run function abyss:relic/obtain/16
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 17 if score #run ab_relic17 matches 0 run function abyss:relic/obtain/17
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 18 if score #run ab_relic18 matches 0 run function abyss:relic/obtain/18
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 19 if score #run ab_relic19 matches 0 run function abyss:relic/obtain/19
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 20 if score #run ab_relic20 matches 0 run function abyss:relic/obtain/20
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
scoreboard players add #t1 ab_tmp 11
execute if score #t1 ab_tmp matches 21.. run scoreboard players remove #t1 ab_tmp 20
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 9 if score #run ab_relic9 matches 0 run function abyss:relic/obtain/9
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 10 if score #run ab_relic10 matches 0 run function abyss:relic/obtain/10
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 11 if score #run ab_relic11 matches 0 run function abyss:relic/obtain/11
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 12 if score #run ab_relic12 matches 0 run function abyss:relic/obtain/12
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 13 if score #run ab_relic13 matches 0 run function abyss:relic/obtain/13
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 14 if score #run ab_relic14 matches 0 run function abyss:relic/obtain/14
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 15 if score #run ab_relic15 matches 0 run function abyss:relic/obtain/15
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 16 if score #run ab_relic16 matches 0 run function abyss:relic/obtain/16
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 17 if score #run ab_relic17 matches 0 run function abyss:relic/obtain/17
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 18 if score #run ab_relic18 matches 0 run function abyss:relic/obtain/18
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 19 if score #run ab_relic19 matches 0 run function abyss:relic/obtain/19
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 20 if score #run ab_relic20 matches 0 run function abyss:relic/obtain/20
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
scoreboard players add #t1 ab_tmp 12
execute if score #t1 ab_tmp matches 21.. run scoreboard players remove #t1 ab_tmp 20
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 9 if score #run ab_relic9 matches 0 run function abyss:relic/obtain/9
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 10 if score #run ab_relic10 matches 0 run function abyss:relic/obtain/10
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 11 if score #run ab_relic11 matches 0 run function abyss:relic/obtain/11
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 12 if score #run ab_relic12 matches 0 run function abyss:relic/obtain/12
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 13 if score #run ab_relic13 matches 0 run function abyss:relic/obtain/13
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 14 if score #run ab_relic14 matches 0 run function abyss:relic/obtain/14
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 15 if score #run ab_relic15 matches 0 run function abyss:relic/obtain/15
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 16 if score #run ab_relic16 matches 0 run function abyss:relic/obtain/16
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 17 if score #run ab_relic17 matches 0 run function abyss:relic/obtain/17
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 18 if score #run ab_relic18 matches 0 run function abyss:relic/obtain/18
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 19 if score #run ab_relic19 matches 0 run function abyss:relic/obtain/19
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 20 if score #run ab_relic20 matches 0 run function abyss:relic/obtain/20
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
scoreboard players add #t1 ab_tmp 13
execute if score #t1 ab_tmp matches 21.. run scoreboard players remove #t1 ab_tmp 20
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 9 if score #run ab_relic9 matches 0 run function abyss:relic/obtain/9
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 10 if score #run ab_relic10 matches 0 run function abyss:relic/obtain/10
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 11 if score #run ab_relic11 matches 0 run function abyss:relic/obtain/11
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 12 if score #run ab_relic12 matches 0 run function abyss:relic/obtain/12
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 13 if score #run ab_relic13 matches 0 run function abyss:relic/obtain/13
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 14 if score #run ab_relic14 matches 0 run function abyss:relic/obtain/14
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 15 if score #run ab_relic15 matches 0 run function abyss:relic/obtain/15
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 16 if score #run ab_relic16 matches 0 run function abyss:relic/obtain/16
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 17 if score #run ab_relic17 matches 0 run function abyss:relic/obtain/17
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 18 if score #run ab_relic18 matches 0 run function abyss:relic/obtain/18
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 19 if score #run ab_relic19 matches 0 run function abyss:relic/obtain/19
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 20 if score #run ab_relic20 matches 0 run function abyss:relic/obtain/20
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
scoreboard players add #t1 ab_tmp 14
execute if score #t1 ab_tmp matches 21.. run scoreboard players remove #t1 ab_tmp 20
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 9 if score #run ab_relic9 matches 0 run function abyss:relic/obtain/9
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 10 if score #run ab_relic10 matches 0 run function abyss:relic/obtain/10
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 11 if score #run ab_relic11 matches 0 run function abyss:relic/obtain/11
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 12 if score #run ab_relic12 matches 0 run function abyss:relic/obtain/12
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 13 if score #run ab_relic13 matches 0 run function abyss:relic/obtain/13
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 14 if score #run ab_relic14 matches 0 run function abyss:relic/obtain/14
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 15 if score #run ab_relic15 matches 0 run function abyss:relic/obtain/15
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 16 if score #run ab_relic16 matches 0 run function abyss:relic/obtain/16
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 17 if score #run ab_relic17 matches 0 run function abyss:relic/obtain/17
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 18 if score #run ab_relic18 matches 0 run function abyss:relic/obtain/18
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 19 if score #run ab_relic19 matches 0 run function abyss:relic/obtain/19
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 20 if score #run ab_relic20 matches 0 run function abyss:relic/obtain/20
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
scoreboard players add #t1 ab_tmp 15
execute if score #t1 ab_tmp matches 21.. run scoreboard players remove #t1 ab_tmp 20
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 9 if score #run ab_relic9 matches 0 run function abyss:relic/obtain/9
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 10 if score #run ab_relic10 matches 0 run function abyss:relic/obtain/10
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 11 if score #run ab_relic11 matches 0 run function abyss:relic/obtain/11
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 12 if score #run ab_relic12 matches 0 run function abyss:relic/obtain/12
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 13 if score #run ab_relic13 matches 0 run function abyss:relic/obtain/13
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 14 if score #run ab_relic14 matches 0 run function abyss:relic/obtain/14
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 15 if score #run ab_relic15 matches 0 run function abyss:relic/obtain/15
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 16 if score #run ab_relic16 matches 0 run function abyss:relic/obtain/16
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 17 if score #run ab_relic17 matches 0 run function abyss:relic/obtain/17
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 18 if score #run ab_relic18 matches 0 run function abyss:relic/obtain/18
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 19 if score #run ab_relic19 matches 0 run function abyss:relic/obtain/19
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 20 if score #run ab_relic20 matches 0 run function abyss:relic/obtain/20
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
scoreboard players add #t1 ab_tmp 16
execute if score #t1 ab_tmp matches 21.. run scoreboard players remove #t1 ab_tmp 20
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 9 if score #run ab_relic9 matches 0 run function abyss:relic/obtain/9
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 10 if score #run ab_relic10 matches 0 run function abyss:relic/obtain/10
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 11 if score #run ab_relic11 matches 0 run function abyss:relic/obtain/11
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 12 if score #run ab_relic12 matches 0 run function abyss:relic/obtain/12
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 13 if score #run ab_relic13 matches 0 run function abyss:relic/obtain/13
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 14 if score #run ab_relic14 matches 0 run function abyss:relic/obtain/14
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 15 if score #run ab_relic15 matches 0 run function abyss:relic/obtain/15
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 16 if score #run ab_relic16 matches 0 run function abyss:relic/obtain/16
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 17 if score #run ab_relic17 matches 0 run function abyss:relic/obtain/17
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 18 if score #run ab_relic18 matches 0 run function abyss:relic/obtain/18
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 19 if score #run ab_relic19 matches 0 run function abyss:relic/obtain/19
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 20 if score #run ab_relic20 matches 0 run function abyss:relic/obtain/20
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
scoreboard players add #t1 ab_tmp 17
execute if score #t1 ab_tmp matches 21.. run scoreboard players remove #t1 ab_tmp 20
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 9 if score #run ab_relic9 matches 0 run function abyss:relic/obtain/9
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 10 if score #run ab_relic10 matches 0 run function abyss:relic/obtain/10
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 11 if score #run ab_relic11 matches 0 run function abyss:relic/obtain/11
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 12 if score #run ab_relic12 matches 0 run function abyss:relic/obtain/12
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 13 if score #run ab_relic13 matches 0 run function abyss:relic/obtain/13
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 14 if score #run ab_relic14 matches 0 run function abyss:relic/obtain/14
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 15 if score #run ab_relic15 matches 0 run function abyss:relic/obtain/15
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 16 if score #run ab_relic16 matches 0 run function abyss:relic/obtain/16
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 17 if score #run ab_relic17 matches 0 run function abyss:relic/obtain/17
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 18 if score #run ab_relic18 matches 0 run function abyss:relic/obtain/18
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 19 if score #run ab_relic19 matches 0 run function abyss:relic/obtain/19
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 20 if score #run ab_relic20 matches 0 run function abyss:relic/obtain/20
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
scoreboard players add #t1 ab_tmp 18
execute if score #t1 ab_tmp matches 21.. run scoreboard players remove #t1 ab_tmp 20
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 9 if score #run ab_relic9 matches 0 run function abyss:relic/obtain/9
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 10 if score #run ab_relic10 matches 0 run function abyss:relic/obtain/10
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 11 if score #run ab_relic11 matches 0 run function abyss:relic/obtain/11
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 12 if score #run ab_relic12 matches 0 run function abyss:relic/obtain/12
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 13 if score #run ab_relic13 matches 0 run function abyss:relic/obtain/13
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 14 if score #run ab_relic14 matches 0 run function abyss:relic/obtain/14
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 15 if score #run ab_relic15 matches 0 run function abyss:relic/obtain/15
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 16 if score #run ab_relic16 matches 0 run function abyss:relic/obtain/16
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 17 if score #run ab_relic17 matches 0 run function abyss:relic/obtain/17
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 18 if score #run ab_relic18 matches 0 run function abyss:relic/obtain/18
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 19 if score #run ab_relic19 matches 0 run function abyss:relic/obtain/19
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 20 if score #run ab_relic20 matches 0 run function abyss:relic/obtain/20
scoreboard players operation #t1 ab_tmp = #t3 ab_tmp
scoreboard players add #t1 ab_tmp 19
execute if score #t1 ab_tmp matches 21.. run scoreboard players remove #t1 ab_tmp 20
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 1 if score #run ab_relic1 matches 0 run function abyss:relic/obtain/1
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 2 if score #run ab_relic2 matches 0 run function abyss:relic/obtain/2
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 3 if score #run ab_relic3 matches 0 run function abyss:relic/obtain/3
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 4 if score #run ab_relic4 matches 0 run function abyss:relic/obtain/4
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 5 if score #run ab_relic5 matches 0 run function abyss:relic/obtain/5
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 6 if score #run ab_relic6 matches 0 run function abyss:relic/obtain/6
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 7 if score #run ab_relic7 matches 0 run function abyss:relic/obtain/7
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 8 if score #run ab_relic8 matches 0 run function abyss:relic/obtain/8
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 9 if score #run ab_relic9 matches 0 run function abyss:relic/obtain/9
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 10 if score #run ab_relic10 matches 0 run function abyss:relic/obtain/10
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 11 if score #run ab_relic11 matches 0 run function abyss:relic/obtain/11
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 12 if score #run ab_relic12 matches 0 run function abyss:relic/obtain/12
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 13 if score #run ab_relic13 matches 0 run function abyss:relic/obtain/13
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 14 if score #run ab_relic14 matches 0 run function abyss:relic/obtain/14
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 15 if score #run ab_relic15 matches 0 run function abyss:relic/obtain/15
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 16 if score #run ab_relic16 matches 0 run function abyss:relic/obtain/16
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 17 if score #run ab_relic17 matches 0 run function abyss:relic/obtain/17
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 18 if score #run ab_relic18 matches 0 run function abyss:relic/obtain/18
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 19 if score #run ab_relic19 matches 0 run function abyss:relic/obtain/19
execute if score #ok ab_tmp matches 0 if score #t1 ab_tmp matches 20 if score #run ab_relic20 matches 0 run function abyss:relic/obtain/20
