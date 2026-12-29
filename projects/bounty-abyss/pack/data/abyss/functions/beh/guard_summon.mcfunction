execute store result score #t1 ab_tmp if entity @e[tag=ab_enemy,tag=beh_add]
execute if score #t1 ab_tmp matches ..2 run function abyss:beh/guard_spawn
