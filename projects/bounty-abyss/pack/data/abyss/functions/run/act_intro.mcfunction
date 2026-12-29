title @s times 10 45 10
execute if score #run ab_act matches 1 run title @s title [{"text":"第一幕 · 锈铁斗场","color":"gold","bold":true}]
execute if score #run ab_act matches 1 run title @s subtitle [{"text":"铁锈里藏着第一道旧伤。","color":"gray"}]
execute if score #run ab_act matches 2 run title @s title [{"text":"第二幕 · 余烬回廊","color":"gold","bold":true}]
execute if score #run ab_act matches 2 run title @s subtitle [{"text":"火会熄灭，灰烬记得每一次灼烧。","color":"gray"}]
execute if score #run ab_act matches 3 run title @s title [{"text":"第三幕 · 永夜王座","color":"gold","bold":true}]
execute if score #run ab_act matches 3 run title @s subtitle [{"text":"王座之下，所有名字都只剩回声。","color":"gray"}]
execute if score #run ab_relic6 matches 1 run scoreboard players add @s ab_gold 6
execute if score #run ab_relic20 matches 1 run scoreboard players add @s ab_gold 1
execute if score #run ab_relic20 matches 1 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 6
execute if score #run ab_contract matches 9 run scoreboard players add @s ab_gold 6
execute if score #run ab_contract matches 9 run scoreboard players add #run ab_gold_total 6
execute if score #run ab_contract matches 10 run function abyss:contract/greed_act
execute if score #run ab_act matches 2.. run stopsound @s music bounty_abyss:bgm_act1
scoreboard players set #run ab_bphase 0
scoreboard players set #run ab_phx 0
scoreboard players set #run ab_lv15_act 0
scoreboard players set #run ab_contract_act 0
scoreboard players set #run ab_newact 0
playsound minecraft:entity.ender_dragon.growl master @s ~ ~ ~ 0.5 0.8
