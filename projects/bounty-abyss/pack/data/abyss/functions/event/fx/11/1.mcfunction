execute if score #run ab_contract matches 1 run scoreboard players add @s ab_gold 22
execute unless score #run ab_contract matches 1 run scoreboard players add @s ab_gold 16
playsound bounty_abyss:sfx_coin master @s ~ ~ ~ 0.6 1.0
scoreboard players set #h ab_tmp 0
execute store result score #h ab_tmp run data get entity @s Health 1
execute if score #h ab_tmp matches 9.. run damage @s 8 minecraft:magic
