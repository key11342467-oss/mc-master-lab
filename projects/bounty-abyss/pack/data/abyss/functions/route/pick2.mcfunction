execute if score #offer2 ab_tmp matches 0 run tellraw @s [{"text":"这条路是空的，请选择其他道路。","color":"yellow"}]
execute if score #run ab_phase matches 3 if score #offer2 ab_tmp matches 1.. run function abyss:route/take2
