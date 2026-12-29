scoreboard players set #h ab_tmp 0
execute store result score #h ab_tmp run data get entity @s Health 1
execute if score #h ab_tmp matches 3.. run damage @s 2 minecraft:magic
execute if score #h ab_tmp matches 2 run damage @s 1 minecraft:magic
