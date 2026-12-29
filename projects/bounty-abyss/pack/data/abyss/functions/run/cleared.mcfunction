execute if score #run ab_class matches 2 run give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 4
execute if score #run ab_node matches 1..2 run function abyss:route/cleared
execute if score #run ab_rift_fight matches 1..2 run function abyss:rift/cleared
execute if score #run ab_phase matches 1 run function abyss:run/cleared_main
