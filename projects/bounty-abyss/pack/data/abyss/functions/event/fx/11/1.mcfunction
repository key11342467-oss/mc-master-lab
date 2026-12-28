scoreboard players add @s ab_gold 16
scoreboard players set #h ab_tmp 0
execute store result score #h ab_tmp run data get entity @s Health 1
execute if score #h ab_tmp matches 9.. run damage @s 8 minecraft:magic
