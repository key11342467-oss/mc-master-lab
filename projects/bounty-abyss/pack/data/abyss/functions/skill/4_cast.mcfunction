# C3-3 穿云箭 档案：基础 + 卡/遗物/协同 + 条件；带印/远距在逐目标 hit 中结算并封顶
scoreboard players set #vl ab_tmp 0
scoreboard players set #run ab_sdmg 7
scoreboard players set #t1 ab_tmp 2
scoreboard players operation #t1 ab_tmp *= #run ab_lv36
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
scoreboard players operation #t1 ab_tmp *= #run ab_lv41
scoreboard players operation #rm ab_tmp += #t1 ab_tmp
execute if score #run ab_relic13 matches 1 run scoreboard players add #rm ab_tmp 1
execute if score #run ab_relic16 matches 1 run scoreboard players add #rm ab_tmp 2
scoreboard players add #rm ab_tmp 2
scoreboard players set #rl ab_tmp 0
scoreboard players set #t1 ab_tmp 2
scoreboard players operation #t1 ab_tmp *= #run ab_lv40
scoreboard players operation #rl ab_tmp += #t1 ab_tmp
scoreboard players set #mk ab_tmp 4
scoreboard players set #t1 ab_tmp 2
scoreboard players operation #t1 ab_tmp *= #run ab_lv31
scoreboard players operation #mk ab_tmp += #t1 ab_tmp
scoreboard players operation #mk ab_tmp += #run ab_lv37
execute if score #run ab_relic13 matches 1 run scoreboard players add #mk ab_tmp 2
execute if score #run ab_relic16 matches 1 run scoreboard players add #mk ab_tmp 3
scoreboard players set #rad ab_tmp 14
scoreboard players set #t1 ab_tmp 2
scoreboard players operation #t1 ab_tmp *= #run ab_lv37
scoreboard players operation #rad ab_tmp += #t1 ab_tmp
execute if score #run ab_syn2 matches 1 run scoreboard players add #rad ab_tmp 1
execute if score #rad ab_tmp matches 21.. run scoreboard players set #rad ab_tmp 20
execute if score #rad ab_tmp matches ..0 run scoreboard players set #rad ab_tmp 1
scoreboard players set #cd ab_tmp 160
scoreboard players set #t1 ab_tmp 10
scoreboard players operation #t1 ab_tmp *= #run ab_lv36
scoreboard players operation #cd ab_tmp -= #t1 ab_tmp
scoreboard players set #t1 ab_tmp 30
scoreboard players operation #t1 ab_tmp *= #run ab_lv41
scoreboard players operation #cd ab_tmp -= #t1 ab_tmp
execute if score #run ab_syn2 matches 1 run scoreboard players remove #cd ab_tmp 10
execute if score #run ab_relic3 matches 1 run scoreboard players remove #cd ab_tmp 10
execute if score #run ab_relic12 matches 1 run scoreboard players remove #cd ab_tmp 8
# C3 契约 7「轻装」：冷却 -15 tick（下限之前结算）
execute if score #run ab_contract matches 7 run scoreboard players remove #cd ab_tmp 15
execute if score #cd ab_tmp matches ..119 run scoreboard players set #cd ab_tmp 120
execute if score #rad ab_tmp matches 1 at @s as @e[tag=ab_enemy,distance=..1,sort=nearest,limit=2] run function abyss:skill/4/hit
execute if score #rad ab_tmp matches 2 at @s as @e[tag=ab_enemy,distance=..2,sort=nearest,limit=2] run function abyss:skill/4/hit
execute if score #rad ab_tmp matches 3 at @s as @e[tag=ab_enemy,distance=..3,sort=nearest,limit=2] run function abyss:skill/4/hit
execute if score #rad ab_tmp matches 4 at @s as @e[tag=ab_enemy,distance=..4,sort=nearest,limit=2] run function abyss:skill/4/hit
execute if score #rad ab_tmp matches 5 at @s as @e[tag=ab_enemy,distance=..5,sort=nearest,limit=2] run function abyss:skill/4/hit
execute if score #rad ab_tmp matches 6 at @s as @e[tag=ab_enemy,distance=..6,sort=nearest,limit=2] run function abyss:skill/4/hit
execute if score #rad ab_tmp matches 7 at @s as @e[tag=ab_enemy,distance=..7,sort=nearest,limit=2] run function abyss:skill/4/hit
execute if score #rad ab_tmp matches 8 at @s as @e[tag=ab_enemy,distance=..8,sort=nearest,limit=2] run function abyss:skill/4/hit
execute if score #rad ab_tmp matches 9 at @s as @e[tag=ab_enemy,distance=..9,sort=nearest,limit=2] run function abyss:skill/4/hit
execute if score #rad ab_tmp matches 10 at @s as @e[tag=ab_enemy,distance=..10,sort=nearest,limit=2] run function abyss:skill/4/hit
execute if score #rad ab_tmp matches 11 at @s as @e[tag=ab_enemy,distance=..11,sort=nearest,limit=2] run function abyss:skill/4/hit
execute if score #rad ab_tmp matches 12 at @s as @e[tag=ab_enemy,distance=..12,sort=nearest,limit=2] run function abyss:skill/4/hit
execute if score #rad ab_tmp matches 13 at @s as @e[tag=ab_enemy,distance=..13,sort=nearest,limit=2] run function abyss:skill/4/hit
execute if score #rad ab_tmp matches 14 at @s as @e[tag=ab_enemy,distance=..14,sort=nearest,limit=2] run function abyss:skill/4/hit
execute if score #rad ab_tmp matches 15 at @s as @e[tag=ab_enemy,distance=..15,sort=nearest,limit=2] run function abyss:skill/4/hit
execute if score #rad ab_tmp matches 16 at @s as @e[tag=ab_enemy,distance=..16,sort=nearest,limit=2] run function abyss:skill/4/hit
execute if score #rad ab_tmp matches 17 at @s as @e[tag=ab_enemy,distance=..17,sort=nearest,limit=2] run function abyss:skill/4/hit
execute if score #rad ab_tmp matches 18 at @s as @e[tag=ab_enemy,distance=..18,sort=nearest,limit=2] run function abyss:skill/4/hit
execute if score #rad ab_tmp matches 19 at @s as @e[tag=ab_enemy,distance=..19,sort=nearest,limit=2] run function abyss:skill/4/hit
execute if score #rad ab_tmp matches 20 at @s as @e[tag=ab_enemy,distance=..20,sort=nearest,limit=2] run function abyss:skill/4/hit
scoreboard players operation #run ab_cd3 = #cd ab_tmp
function abyss:ranger/wind_step
function abyss:ranger/volley_tick
playsound minecraft:item.crossbow.shoot master @s ~ ~ ~ 0.8 1.0
