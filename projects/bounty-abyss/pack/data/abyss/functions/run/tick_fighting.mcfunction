scoreboard players add #run ab_beat 1
execute if score #run ab_beat matches 600.. run scoreboard players set #run ab_beat 0
function abyss:beh/tick
function abyss:affix/split
function abyss:affix/thorns
scoreboard players set #alive ab_tmp 0
execute in minecraft:overworld as @e[tag=ab_enemy] run scoreboard players add #alive ab_tmp 1
scoreboard players operation #delta ab_tmp = #run ab_alive_prev
scoreboard players operation #delta ab_tmp -= #alive ab_tmp
execute if score #delta ab_tmp matches 1.. run function abyss:run/on_kills
scoreboard players operation #run ab_alive_prev = #alive ab_tmp
execute in minecraft:overworld if entity @e[tag=ab_boss] if score #run ab_bphase matches 0..1 run function abyss:boss/check
execute in minecraft:overworld if entity @e[tag=ab_boss] if score #run ab_bphase matches 2 run function abyss:boss/p3/tick
execute if score #run ab_lv11 matches 1.. if score #run ab_phx matches 0 run function abyss:run/phoenix_check
execute if score #run ab_lv43 matches 1.. if score #run ab_lv15_act matches 0 run function abyss:run/keep_oath_check
execute if score #run ab_contract matches 5 if score #run ab_contract_act matches 0 run function abyss:contract/revive_check
execute if entity @s[tag=ab_unlock_6] if score #run ab_revive_used matches 0 run function abyss:run/revive_check
# last stand (card 18): refresh regeneration while at or below half health
scoreboard players set #h ab_tmp 0
execute store result score #h ab_tmp run data get entity @s Health 1
scoreboard players set #t1 ab_tmp 1
scoreboard players operation #t1 ab_tmp *= #run ab_maxhp
scoreboard players set #t2 ab_tmp 2
scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp
execute if score #run ab_lv18 matches 1.. if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run function abyss:run/last_stand
execute if score #alive ab_tmp matches 0 run function abyss:run/cleared
