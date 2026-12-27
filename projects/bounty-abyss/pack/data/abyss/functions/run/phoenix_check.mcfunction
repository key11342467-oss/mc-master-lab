scoreboard players set #h ab_tmp 0
execute store result score #h ab_tmp run data get entity @s Health 1
scoreboard players set #t1 ab_tmp 1
scoreboard players operation #t1 ab_tmp *= #run ab_maxhp
scoreboard players set #t2 ab_tmp 2
scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp
execute if score #run ab_lv11 matches 1.. if score #run ab_phx matches 0 if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run function abyss:run/phoenix
