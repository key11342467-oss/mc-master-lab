execute store result score @s ab_ehp run data get entity @s Health 1
scoreboard players operation #t1 ab_tmp = #run ab_beat
scoreboard players set #t2 ab_tmp 20
scoreboard players operation #t1 ab_tmp %= #t2 ab_tmp
execute if score #t1 ab_tmp matches 0 if score @s ab_ehp < @s ab_ehp_prev run function abyss:affix/thorns_hit
execute if score @s ab_ehp >= @s ab_ehp_prev run scoreboard players operation @s ab_ehp_prev = @s ab_ehp
