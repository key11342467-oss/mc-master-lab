scoreboard players set #ok ab_tmp 0
execute if predicate abyss:event/3/2 run scoreboard players set #ok ab_tmp 1
execute if score #ok ab_tmp matches 1 run function abyss:event/opt/3/2/s
execute if score #ok ab_tmp matches 0 run function abyss:event/opt/3/2/f
