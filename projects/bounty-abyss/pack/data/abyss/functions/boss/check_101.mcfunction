scoreboard players set #bhp ab_tmp 0
execute in minecraft:overworld store result score #bhp ab_tmp run data get entity @e[tag=ab_boss,limit=1] Health 1
scoreboard players set #th1 ab_tmp 0
scoreboard players operation #th1 ab_tmp = #run ab_bmax
scoreboard players set #t1 ab_tmp 65
scoreboard players operation #th1 ab_tmp *= #t1 ab_tmp
scoreboard players set #t2 ab_tmp 100
scoreboard players operation #th1 ab_tmp /= #t2 ab_tmp
scoreboard players set #th2 ab_tmp 0
scoreboard players operation #th2 ab_tmp = #run ab_bmax
scoreboard players set #t1 ab_tmp 35
scoreboard players operation #th2 ab_tmp *= #t1 ab_tmp
scoreboard players set #t2 ab_tmp 100
scoreboard players operation #th2 ab_tmp /= #t2 ab_tmp
execute in minecraft:overworld if entity @e[tag=ab_boss] if score #run ab_bphase matches 0 if score #bhp ab_tmp <= #th1 ab_tmp run function abyss:boss/enrage/101
execute in minecraft:overworld if entity @e[tag=ab_boss] if score #run ab_bphase matches 1 if score #bhp ab_tmp <= #th2 ab_tmp run function abyss:boss/p3/101
