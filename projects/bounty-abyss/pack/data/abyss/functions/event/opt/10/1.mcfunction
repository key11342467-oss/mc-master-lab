scoreboard players set #ok ab_tmp 0
execute if predicate abyss:event/10/1 run scoreboard players set #ok ab_tmp 1
execute if score #ok ab_tmp matches 1 run function abyss:event/opt/10/1/s
execute if score #ok ab_tmp matches 0 run function abyss:event/opt/10/1/f
