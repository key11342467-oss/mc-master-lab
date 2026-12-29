# B9 存在型精英：有存在才尝试安抚
execute unless score #run ab_presence matches 1..3 run function abyss:presence/none
execute if score #run ab_presence matches 1..3 run function abyss:presence/attempt
