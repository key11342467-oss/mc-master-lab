function abyss:presence/vanish
scoreboard players set #gold ab_tmp 0
scoreboard players set #marks ab_tmp 0
execute if score #run ab_node matches 1 run scoreboard players set #gold ab_tmp 12
execute if score #run ab_node matches 1 run scoreboard players set #marks ab_tmp 1
execute if score #run ab_node matches 2 run scoreboard players set #gold ab_tmp 8
execute if score #run ab_node matches 2 run scoreboard players set #marks ab_tmp 2
scoreboard players set #t1 ab_tmp 2
scoreboard players operation #t1 ab_tmp *= #run ab_lv7
scoreboard players operation #gold ab_tmp += #t1 ab_tmp
execute if score #run ab_syn4 matches 1 run scoreboard players add #gold ab_tmp 3
execute if score #run ab_relic2 matches 1 run scoreboard players add #gold ab_tmp 3
execute if score #gold ab_tmp matches ..0 run scoreboard players set #gold ab_tmp 0
execute if score #run ab_contract matches 1 run scoreboard players set #t1 ab_tmp 7
execute if score #run ab_contract matches 1 run scoreboard players set #t2 ab_tmp 5
execute if score #run ab_contract matches 1 run scoreboard players operation #gold ab_tmp *= #t1 ab_tmp
execute if score #run ab_contract matches 1 run scoreboard players operation #gold ab_tmp /= #t2 ab_tmp
execute if score #run ab_contract matches 6 run scoreboard players set #t1 ab_tmp 3
execute if score #run ab_contract matches 6 run scoreboard players set #t2 ab_tmp 2
execute if score #run ab_contract matches 6 run scoreboard players operation #gold ab_tmp *= #t1 ab_tmp
execute if score #run ab_contract matches 6 run scoreboard players operation #gold ab_tmp /= #t2 ab_tmp
execute if score #run ab_contract matches 8 run scoreboard players add #gold ab_tmp 4
function abyss:daily/gold_mod
scoreboard players operation @s ab_gold += #gold ab_tmp
scoreboard players operation #run ab_gold_total += #gold ab_tmp
scoreboard players set #bonus ab_tmp 0
function abyss:marks_award
scoreboard players set #h ab_tmp 0
execute store result score #h ab_tmp run data get entity @s Health 1
scoreboard players set #t1 ab_tmp 50
scoreboard players operation #t1 ab_tmp *= #run ab_maxhp
scoreboard players set #t2 ab_tmp 100
scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp
execute if score #run ab_relic14 matches 1 if score #h ab_tmp <= #t1 ab_tmp run effect give @s minecraft:instant_health 1 1 true
execute if score #run ab_relic1 matches 1 run effect give @s minecraft:instant_health 1 0 true
execute if score #run ab_node matches 2 run function abyss:relic/grant_random
execute if score #run ab_node matches 2 if score #run ab_contract matches 2 run function abyss:relic/grant_extra
execute if score #run ab_node matches 2 if score #ok ab_tmp matches 0 run scoreboard players add @s ab_gold 10
execute if score #run ab_node matches 2 if score #ok ab_tmp matches 0 run tellraw @s [{"text":"[岔路] ","color":"gold","bold":true},{"text":"遗物已集齐，改为获得 10 金币。","color":"yellow"}]
execute at @s run particle minecraft:heart ~ ~1.2 ~ 0.5 0.5 0.5 0.02 6 normal
tellraw @s [{"text":"[岔路] ","color":"gold","bold":true},{"text":"岔路肃清！","color":"green"},{"text":"  金币 +","color":"gray"},{"score":{"name":"#gold","objective":"ab_tmp"}},{"text":"  印记 +","color":"gray"},{"score":{"name":"#marks","objective":"ab_tmp"}}]
playsound minecraft:entity.experience_orb.pickup master @s ~ ~ ~ 0.7 1.2
playsound bounty_abyss:sfx_coin master @s ~ ~ ~ 0.7 1.0
execute if score #run ab_node matches 1 run function abyss:codex/room/route_fight
execute if score #run ab_node matches 2 run function abyss:codex/room/route_elite
function abyss:route/complete
