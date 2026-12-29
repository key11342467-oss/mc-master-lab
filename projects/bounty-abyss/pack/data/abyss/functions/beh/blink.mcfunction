scoreboard players set #h ab_tmp 0
execute store result score #h ab_tmp run data get entity @s Health 1
scoreboard players set #m ab_tmp 0
execute store result score #m ab_tmp run data get entity @s Attributes[{Name:"generic.max_health"}].Base 1
scoreboard players set #t1 ab_tmp 50
scoreboard players operation #t1 ab_tmp *= #m ab_tmp
scoreboard players set #t2 ab_tmp 100
scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp
execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp if entity @s[tag=beh_blink_1] unless entity @s[tag=beh_blink_2] run function abyss:beh/blink_second
scoreboard players set #h ab_tmp 0
execute store result score #h ab_tmp run data get entity @s Health 1
scoreboard players set #m ab_tmp 0
execute store result score #m ab_tmp run data get entity @s Attributes[{Name:"generic.max_health"}].Base 1
scoreboard players set #t1 ab_tmp 75
scoreboard players operation #t1 ab_tmp *= #m ab_tmp
scoreboard players set #t2 ab_tmp 100
scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp
execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp unless entity @s[tag=beh_blink_1] run function abyss:beh/blink_first
