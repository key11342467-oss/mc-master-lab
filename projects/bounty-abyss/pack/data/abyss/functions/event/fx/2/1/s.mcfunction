execute if score #run ab_contract matches 1 run scoreboard players add @s ab_gold 21
execute unless score #run ab_contract matches 1 run scoreboard players add @s ab_gold 15
playsound bounty_abyss:sfx_coin master @s ~ ~ ~ 0.6 1.0
scoreboard players set #marks ab_tmp 1
scoreboard players set #bonus ab_tmp 0
function abyss:marks_award
