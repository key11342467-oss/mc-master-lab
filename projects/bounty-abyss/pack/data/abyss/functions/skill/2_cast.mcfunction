# C3-3 箭雨 档案：基础 + 卡/遗物/协同 + 条件；带印/远距在逐目标 hit 中结算并封顶
scoreboard players set #vl ab_tmp 0
scoreboard players set #run ab_sdmg 3
scoreboard players set #t1 ab_tmp 1
scoreboard players operation #t1 ab_tmp *= #run ab_lv30
scoreboard players operation #run ab_sdmg += #t1 ab_tmp
execute if score #run ab_relic11 matches 1 run scoreboard players add #run ab_sdmg 1
execute if score #run ab_syn2 matches 1 run scoreboard players add #run ab_sdmg 1
scoreboard players set #h ab_tmp 0
execute store result score #h ab_tmp run data get entity @s Health 1
scoreboard players set #t1 ab_tmp 1
scoreboard players operation #t1 ab_tmp *= #run ab_maxhp
scoreboard players set #t2 ab_tmp 2
scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp
scoreboard players set #t2 ab_tmp 2
scoreboard players operation #t2 ab_tmp *= #run ab_lv35
execute if score #h ab_tmp matches 1.. if score #h ab_tmp <= #t1 ab_tmp run scoreboard players operation #run ab_sdmg += #t2 ab_tmp
execute if score #run ab_lz matches 3 if score #run ab_lv39 matches 1.. run scoreboard players set #vl ab_tmp 1
scoreboard players set #t1 ab_tmp 2
execute if score #vl ab_tmp matches 1 run scoreboard players operation #t1 ab_tmp *= #run ab_lv39
execute if score #vl ab_tmp matches 1 run scoreboard players operation #run ab_sdmg += #t1 ab_tmp
scoreboard players set #rm ab_tmp 0
scoreboard players set #t1 ab_tmp 1
scoreboard players operation #t1 ab_tmp *= #run ab_lv29
scoreboard players operation #rm ab_tmp += #t1 ab_tmp
scoreboard players set #t1 ab_tmp 2
scoreboard players operation #t1 ab_tmp *= #run ab_lv42
scoreboard players operation #rm ab_tmp += #t1 ab_tmp
execute if score #run ab_relic13 matches 1 run scoreboard players add #rm ab_tmp 1
execute if score #run ab_relic16 matches 1 run scoreboard players add #rm ab_tmp 2
scoreboard players set #rl ab_tmp 0
scoreboard players set #mk ab_tmp 4
scoreboard players set #t1 ab_tmp 2
scoreboard players operation #t1 ab_tmp *= #run ab_lv31
scoreboard players operation #mk ab_tmp += #t1 ab_tmp
scoreboard players operation #mk ab_tmp += #run ab_lv37
execute if score #run ab_relic13 matches 1 run scoreboard players add #mk ab_tmp 2
execute if score #run ab_relic16 matches 1 run scoreboard players add #mk ab_tmp 3
scoreboard players set #rad ab_tmp 5
scoreboard players set #t1 ab_tmp 1
scoreboard players operation #t1 ab_tmp *= #run ab_lv42
scoreboard players operation #rad ab_tmp += #t1 ab_tmp
execute if score #run ab_syn2 matches 1 run scoreboard players add #rad ab_tmp 1
execute if score #rad ab_tmp matches 7.. run scoreboard players set #rad ab_tmp 6
execute if score #rad ab_tmp matches ..0 run scoreboard players set #rad ab_tmp 1
scoreboard players set #cd ab_tmp 120
scoreboard players set #t1 ab_tmp 10
scoreboard players operation #t1 ab_tmp *= #run ab_lv30
scoreboard players operation #cd ab_tmp -= #t1 ab_tmp
execute if score #run ab_syn2 matches 1 run scoreboard players remove #cd ab_tmp 10
execute if score #run ab_relic3 matches 1 run scoreboard players remove #cd ab_tmp 10
execute if score #run ab_relic12 matches 1 run scoreboard players remove #cd ab_tmp 8
# C3 契约 7「轻装」：冷却 -15 tick（下限之前结算）
execute if score #run ab_contract matches 7 run scoreboard players remove #cd ab_tmp 15
execute if score #cd ab_tmp matches ..69 run scoreboard players set #cd ab_tmp 70
execute if score #rad ab_tmp matches 1 at @s as @e[tag=ab_enemy,distance=..1] run function abyss:skill/2/hit
execute if score #rad ab_tmp matches 2 at @s as @e[tag=ab_enemy,distance=..2] run function abyss:skill/2/hit
execute if score #rad ab_tmp matches 3 at @s as @e[tag=ab_enemy,distance=..3] run function abyss:skill/2/hit
execute if score #rad ab_tmp matches 4 at @s as @e[tag=ab_enemy,distance=..4] run function abyss:skill/2/hit
execute if score #rad ab_tmp matches 5 at @s as @e[tag=ab_enemy,distance=..5] run function abyss:skill/2/hit
execute if score #rad ab_tmp matches 6 at @s as @e[tag=ab_enemy,distance=..6] run function abyss:skill/2/hit
scoreboard players operation #run ab_cooldown = #cd ab_tmp
function abyss:ranger/wind_step
function abyss:ranger/volley_tick
execute at @s run particle minecraft:crit ~ ~1.2 ~ 2.6 0.5 2.6 0.05 30 normal
playsound minecraft:entity.arrow.shoot master @s ~ ~ ~ 0.8 1.0
