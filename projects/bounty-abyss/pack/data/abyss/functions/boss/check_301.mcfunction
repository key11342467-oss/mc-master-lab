scoreboard players set #bhp ab_tmp 0
execute in minecraft:overworld store result score #bhp ab_tmp run data get entity @e[tag=ab_boss,limit=1] Health 1
execute in minecraft:overworld if entity @e[tag=ab_boss] if score #run ab_bphase matches 0 if score #bhp ab_tmp matches ..117 run function abyss:boss/enrage/301
execute in minecraft:overworld if entity @e[tag=ab_boss] if score #run ab_bphase matches 1 if score #bhp ab_tmp matches ..63 run function abyss:boss/p3/301
