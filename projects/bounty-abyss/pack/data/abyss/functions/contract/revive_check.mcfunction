scoreboard players set #h ab_tmp 0
execute store result score #h ab_tmp run data get entity @s Health 1
scoreboard players set #t1 ab_tmp 3
scoreboard players operation #t1 ab_tmp *= #run ab_maxhp
scoreboard players set #t2 ab_tmp 10
scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp
execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run function abyss:contract/revive
