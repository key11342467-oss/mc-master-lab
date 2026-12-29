# C3-3 回风（技能 5）：回复箭矢 + 速度 I；冷却槽 ab_cd4
scoreboard players set #ar ab_tmp 4
scoreboard players set #t1 ab_tmp 2
scoreboard players operation #t1 ab_tmp *= #run ab_lv38
scoreboard players operation #ar ab_tmp += #t1 ab_tmp
execute if score #ar ab_tmp matches 9.. run scoreboard players set #ar ab_tmp 8
execute if score #ar ab_tmp matches 1 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 1
execute if score #ar ab_tmp matches 2 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 2
execute if score #ar ab_tmp matches 3 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 3
execute if score #ar ab_tmp matches 4 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 4
execute if score #ar ab_tmp matches 5 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 5
execute if score #ar ab_tmp matches 6 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 6
execute if score #ar ab_tmp matches 7 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 7
execute if score #ar ab_tmp matches 8 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 8
scoreboard players set #cd ab_tmp 120
scoreboard players set #t1 ab_tmp 10
scoreboard players operation #t1 ab_tmp *= #run ab_lv38
scoreboard players operation #cd ab_tmp -= #t1 ab_tmp
execute if score #run ab_syn2 matches 1 run scoreboard players remove #cd ab_tmp 10
execute if score #run ab_relic3 matches 1 run scoreboard players remove #cd ab_tmp 10
execute if score #run ab_relic12 matches 1 run scoreboard players remove #cd ab_tmp 8
# C3 契约 7「轻装」：冷却 -15 tick（下限之前结算）
execute if score #run ab_contract matches 7 run scoreboard players remove #cd ab_tmp 15
execute if score #cd ab_tmp matches ..89 run scoreboard players set #cd ab_tmp 90
scoreboard players operation #run ab_cd4 = #cd ab_tmp
effect give @s minecraft:speed 3 0 true
playsound minecraft:block.beacon.power_select master @s ~ ~ ~ 0.7 1.2
function abyss:ranger/count_arrows
