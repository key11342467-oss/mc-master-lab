execute if score #run ab_act matches 1 if score #run ab_stage matches 1 run function abyss:codex/room/a1s1
execute if score #run ab_act matches 1 if score #run ab_stage matches 2 run function abyss:codex/room/a1s2
execute if score #run ab_act matches 1 if score #run ab_stage matches 3 run function abyss:codex/room/a1s3
execute if score #run ab_act matches 2 if score #run ab_stage matches 1 run function abyss:codex/room/a2s1
execute if score #run ab_act matches 2 if score #run ab_stage matches 2 run function abyss:codex/room/a2s2
execute if score #run ab_act matches 2 if score #run ab_stage matches 3 run function abyss:codex/room/a2s3
execute if score #run ab_act matches 3 if score #run ab_stage matches 1 run function abyss:codex/room/a3s1
execute if score #run ab_act matches 3 if score #run ab_stage matches 2 run function abyss:codex/room/a3s2
execute if score #run ab_act matches 3 if score #run ab_stage matches 3 run function abyss:codex/room/a3s3
# run/cleared: phase 1 and zero living enemies
scoreboard players set #gold ab_tmp 0
execute if score #run ab_act matches 1 if score #run ab_stage matches 1 run scoreboard players set #gold ab_tmp 8
execute if score #run ab_act matches 1 if score #run ab_stage matches 2 run scoreboard players set #gold ab_tmp 10
execute if score #run ab_act matches 1 if score #run ab_stage matches 3 run scoreboard players set #gold ab_tmp 18
execute if score #run ab_act matches 2 if score #run ab_stage matches 1 run scoreboard players set #gold ab_tmp 12
execute if score #run ab_act matches 2 if score #run ab_stage matches 2 run scoreboard players set #gold ab_tmp 14
execute if score #run ab_act matches 2 if score #run ab_stage matches 3 run scoreboard players set #gold ab_tmp 24
execute if score #run ab_act matches 3 if score #run ab_stage matches 1 run scoreboard players set #gold ab_tmp 16
execute if score #run ab_act matches 3 if score #run ab_stage matches 2 run scoreboard players set #gold ab_tmp 18
execute if score #run ab_act matches 3 if score #run ab_stage matches 3 run scoreboard players set #gold ab_tmp 30
scoreboard players set #t1 ab_tmp 2
scoreboard players operation #t1 ab_tmp *= #run ab_lv7
scoreboard players operation #gold ab_tmp += #t1 ab_tmp
execute if score #run ab_syn4 matches 1 run scoreboard players add #gold ab_tmp 3
execute if score #run ab_relic2 matches 1 run scoreboard players add #gold ab_tmp 3
scoreboard players set #scav ab_tmp 0
execute if score #run ab_lv25 matches 1 if predicate abyss:clear/scavenger/1 run scoreboard players set #scav ab_tmp 1
execute if score #run ab_lv25 matches 2 if predicate abyss:clear/scavenger/2 run scoreboard players set #scav ab_tmp 1
execute if score #run ab_lv25 matches 3 if predicate abyss:clear/scavenger/3 run scoreboard players set #scav ab_tmp 1
execute if score #scav ab_tmp matches 1 run scoreboard players add #gold ab_tmp 4
scoreboard players set #t1 ab_tmp 2
scoreboard players operation #t1 ab_tmp *= #run ab_lv17
scoreboard players operation #gold ab_tmp -= #t1 ab_tmp
execute if score #run ab_lv24 matches 1.. run scoreboard players remove #gold ab_tmp 3
execute if score #gold ab_tmp matches ..0 run scoreboard players set #gold ab_tmp 0
scoreboard players set #h ab_tmp 0
execute store result score #h ab_tmp run data get entity @s Health 1
scoreboard players set #t1 ab_tmp 9
scoreboard players operation #t1 ab_tmp *= #run ab_maxhp
scoreboard players set #t2 ab_tmp 0
scoreboard players operation #t2 ab_tmp = #h ab_tmp
scoreboard players set #s ab_tmp 10
scoreboard players operation #t2 ab_tmp *= #s ab_tmp
execute if score #run ab_lv14 matches 1 if score #t2 ab_tmp >= #t1 ab_tmp run scoreboard players add #gold ab_tmp 4
execute if score #run ab_lv14 matches 2 if score #t2 ab_tmp >= #t1 ab_tmp run scoreboard players add #gold ab_tmp 8
execute if score #run ab_contract matches 1 run scoreboard players set #t1 ab_tmp 7
execute if score #run ab_contract matches 1 run scoreboard players set #t2 ab_tmp 5
execute if score #run ab_contract matches 1 run scoreboard players operation #gold ab_tmp *= #t1 ab_tmp
execute if score #run ab_contract matches 1 run scoreboard players operation #gold ab_tmp /= #t2 ab_tmp
execute if score #run ab_contract matches 6 run scoreboard players set #t1 ab_tmp 3
execute if score #run ab_contract matches 6 run scoreboard players set #t2 ab_tmp 2
execute if score #run ab_contract matches 6 run scoreboard players operation #gold ab_tmp *= #t1 ab_tmp
execute if score #run ab_contract matches 6 run scoreboard players operation #gold ab_tmp /= #t2 ab_tmp
execute if score #run ab_contract matches 8 run scoreboard players add #gold ab_tmp 4
execute if entity @s[tag=ab_unlock_2] run scoreboard players add #gold ab_tmp 2
function abyss:daily/gold_mod
scoreboard players operation @s ab_gold += #gold ab_tmp
scoreboard players operation #run ab_gold_total += #gold ab_tmp
scoreboard players set #marks ab_tmp 0
scoreboard players set #bonus ab_tmp 0
execute if score #run ab_act matches 1 if score #run ab_stage matches 1 run scoreboard players set #marks ab_tmp 1
execute if score #run ab_act matches 1 if score #run ab_stage matches 2 run scoreboard players set #marks ab_tmp 1
execute if score #run ab_act matches 1 if score #run ab_stage matches 3 run scoreboard players set #marks ab_tmp 2
execute if score #run ab_act matches 2 if score #run ab_stage matches 1 run scoreboard players set #marks ab_tmp 2
execute if score #run ab_act matches 2 if score #run ab_stage matches 2 run scoreboard players set #marks ab_tmp 2
execute if score #run ab_act matches 2 if score #run ab_stage matches 3 run scoreboard players set #marks ab_tmp 4
execute if score #run ab_act matches 3 if score #run ab_stage matches 1 run scoreboard players set #marks ab_tmp 3
execute if score #run ab_act matches 3 if score #run ab_stage matches 2 run scoreboard players set #marks ab_tmp 3
execute if score #run ab_act matches 3 if score #run ab_stage matches 3 run scoreboard players set #marks ab_tmp 6
execute if score #run ab_relic19 matches 1 if score #run ab_stage matches 3 run scoreboard players add #bonus ab_tmp 2
execute if score #run ab_daily_on matches 1 if score #run ab_daily_p matches 2 run scoreboard players add #bonus ab_tmp 1
execute if score #run ab_daily_on matches 1 if score #run ab_daily_n matches 2 run scoreboard players remove #bonus ab_tmp 1
function abyss:marks_award
execute if score #run ab_lv15 matches 1 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 4
execute if score #run ab_lv15 matches 2 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 8
execute if score #run ab_syn4 matches 1 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 4
execute if score #scav ab_tmp matches 1 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 4
scoreboard players set #h ab_tmp 0
execute store result score #h ab_tmp run data get entity @s Health 1
scoreboard players set #t1 ab_tmp 1
scoreboard players operation #t1 ab_tmp *= #run ab_maxhp
scoreboard players set #t2 ab_tmp 2
scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp
execute if score #run ab_lv28 matches 2 if score #h ab_tmp <= #t1 ab_tmp run effect give @s minecraft:instant_health 1 0 true
execute if score #run ab_lv28 matches 2 if score #h ab_tmp <= #t1 ab_tmp run effect give @s minecraft:instant_health 1 0 true
execute if score #run ab_lv28 matches 1 if score #h ab_tmp <= #t1 ab_tmp run effect give @s minecraft:instant_health 1 0 true
scoreboard players set #h ab_tmp 0
execute store result score #h ab_tmp run data get entity @s Health 1
scoreboard players set #t1 ab_tmp 50
scoreboard players operation #t1 ab_tmp *= #run ab_maxhp
scoreboard players set #t2 ab_tmp 100
scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp
execute if score #run ab_relic14 matches 1 if score #h ab_tmp <= #t1 ab_tmp run effect give @s minecraft:instant_health 1 1 true
execute if score #run ab_lv6 matches 1 run effect give @s minecraft:instant_health 1 0 true
execute if score #run ab_lv6 matches 2 run effect give @s minecraft:instant_health 1 0 true
execute if score #run ab_lv6 matches 2 run effect give @s minecraft:instant_health 1 0 true
execute if score #run ab_syn3 matches 1 run effect give @s minecraft:instant_health 1 0 true
execute if score #run ab_relic1 matches 1 run effect give @s minecraft:instant_health 1 0 true
execute at @s run particle minecraft:heart ~ ~1.2 ~ 0.5 0.5 0.5 0.02 6 normal
tellraw @s [{"text":"[深渊] ","color":"gold","bold":true},{"text":"本波肃清！","color":"green"},{"text":"  金币 +","color":"gray"},{"score":{"name":"#gold","objective":"ab_tmp"}},{"text":"  印记 +","color":"gray"},{"score":{"name":"#marks","objective":"ab_tmp"}}]
playsound minecraft:entity.experience_orb.pickup master @s ~ ~ ~ 0.7 1.2
playsound bounty_abyss:sfx_coin master @s ~ ~ ~ 0.7 1.0
scoreboard players set #done ab_tmp 0
execute if score #run ab_act matches 3 if score #run ab_stage matches 3 run function abyss:finish/victory
execute if score #run ab_phase matches 1 if score #run ab_stage matches 1 run function abyss:run/next_stage
execute if score #run ab_phase matches 1 if score #run ab_stage matches 2 run function abyss:run/go_fork
execute if score #run ab_phase matches 1 if score #run ab_stage matches 3 run function abyss:run/next_act
