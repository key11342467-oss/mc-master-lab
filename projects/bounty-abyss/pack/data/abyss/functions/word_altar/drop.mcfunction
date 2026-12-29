# B10 读碑掉词：把 #wa_word 记到玩家身上（@s ab_waltar = 1..11）并播报
scoreboard players operation @s ab_waltar = #wa_word ab_waltar
execute if score @s ab_waltar matches 1 run tellraw @s {"text":"碑名磨掉末字：字，这一字收下了。","color":"aqua"}
execute if score @s ab_waltar matches 2 run tellraw @s {"text":"碑名磨掉末字：遇，这一字收下了。","color":"aqua"}
execute if score @s ab_waltar matches 3 run tellraw @s {"text":"碑名磨掉末字：遗，这一字收下了。","color":"aqua"}
execute if score @s ab_waltar matches 4 run tellraw @s {"text":"碑名磨掉末字：去，这一字收下了。","color":"aqua"}
execute if score @s ab_waltar matches 5 run tellraw @s {"text":"碑名磨掉末字：竟，这一字收下了。","color":"aqua"}
execute if score @s ab_waltar matches 6 run tellraw @s {"text":"碑名磨掉末字：歇，这一字收下了。","color":"aqua"}
execute if score @s ab_waltar matches 7 run tellraw @s {"text":"碑名磨掉末字：章，这一字收下了。","color":"aqua"}
execute if score @s ab_waltar matches 8 run tellraw @s {"text":"碑名磨掉末字：取，这一字收下了。","color":"aqua"}
execute if score @s ab_waltar matches 9 run tellraw @s {"text":"碑名磨掉末字：物，这一字收下了。","color":"aqua"}
execute if score @s ab_waltar matches 10 run tellraw @s {"text":"碑名磨掉末字：伏，这一字收下了。","color":"aqua"}
execute if score @s ab_waltar matches 11 run tellraw @s {"text":"碑名磨掉末字：刃，这一字收下了。","color":"aqua"}
playsound minecraft:block.amethyst_block.chime master @s ~ ~ ~ 0.6 1.1
