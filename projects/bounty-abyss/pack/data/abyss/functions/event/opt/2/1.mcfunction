scoreboard players set #ok ab_tmp 0
execute if predicate abyss:event/2/1 run scoreboard players set #ok ab_tmp 1
execute if score #ok ab_tmp matches 1 run function abyss:event/opt/2/1/s
execute if score #ok ab_tmp matches 0 run function abyss:event/opt/2/1/f
