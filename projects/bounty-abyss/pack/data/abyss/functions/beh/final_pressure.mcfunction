scoreboard players set #h ab_tmp 0
execute store result score #h ab_tmp run data get entity @s Health 1
scoreboard players set #m ab_tmp 0
execute store result score #m ab_tmp run data get entity @s Attributes[{Name:"generic.max_health"}].Base 1
scoreboard players set #t1 ab_tmp 50
scoreboard players operation #t1 ab_tmp *= #m ab_tmp
scoreboard players set #t2 ab_tmp 100
scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp
execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run tag @s add beh_done_final_pressure
execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run tag @s add beh_done
execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run attribute @s minecraft:generic.attack_damage modifier add 00000000-0000-0000-0000-0000000000c8 beh_pressure 2 addition
execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run effect give @s minecraft:speed 6 0 true
