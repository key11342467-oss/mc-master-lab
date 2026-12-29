execute if score #run ab_contract matches 1 run scoreboard players add @s ab_gold 4
execute unless score #run ab_contract matches 1 run scoreboard players add @s ab_gold 3
playsound bounty_abyss:sfx_coin master @s ~ ~ ~ 0.6 1.0
scoreboard players add #run ab_ev_arrows 6
give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 6
