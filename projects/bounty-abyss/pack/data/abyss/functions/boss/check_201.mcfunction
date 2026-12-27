scoreboard players set #bhp ab_tmp 0
execute in minecraft:overworld store result score #bhp ab_tmp run data get entity @e[tag=ab_boss,limit=1] Health 1
execute in minecraft:overworld if entity @e[tag=ab_boss] if score #bhp ab_tmp matches ..60 run function abyss:boss/enrage/201
