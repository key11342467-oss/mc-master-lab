scoreboard players add @s ab_gold 12
playsound bounty_abyss:sfx_coin master @s ~ ~ ~ 0.6 1.0
scoreboard players set #h ab_tmp 0
execute store result score #h ab_tmp run data get entity @s Health 1
execute if score #h ab_tmp matches 5.. run damage @s 4 minecraft:magic
