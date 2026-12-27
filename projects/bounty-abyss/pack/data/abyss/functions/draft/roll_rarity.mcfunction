scoreboard players set #rarity ab_tmp 0
execute if score #run ab_dmode matches 0 if score #rarity ab_tmp matches 0 run scoreboard players set #rarity ab_tmp 1
execute if score #run ab_dmode matches 1 if score #run ab_act matches 1 if score #rarity ab_tmp matches 0 if predicate abyss:draft/r/normal/1/common run scoreboard players set #rarity ab_tmp 1
execute if score #run ab_dmode matches 1 if score #run ab_act matches 1 if score #rarity ab_tmp matches 0 if predicate abyss:draft/r/normal/1/rare run scoreboard players set #rarity ab_tmp 2
execute if score #run ab_dmode matches 1 if score #run ab_act matches 1 if score #rarity ab_tmp matches 0 run scoreboard players set #rarity ab_tmp 3
execute if score #run ab_dmode matches 1 if score #run ab_act matches 2 if score #rarity ab_tmp matches 0 if predicate abyss:draft/r/normal/2/common run scoreboard players set #rarity ab_tmp 1
execute if score #run ab_dmode matches 1 if score #run ab_act matches 2 if score #rarity ab_tmp matches 0 if predicate abyss:draft/r/normal/2/rare run scoreboard players set #rarity ab_tmp 2
execute if score #run ab_dmode matches 1 if score #run ab_act matches 2 if score #rarity ab_tmp matches 0 run scoreboard players set #rarity ab_tmp 3
execute if score #run ab_dmode matches 1 if score #run ab_act matches 3 if score #rarity ab_tmp matches 0 if predicate abyss:draft/r/normal/3/common run scoreboard players set #rarity ab_tmp 1
execute if score #run ab_dmode matches 1 if score #run ab_act matches 3 if score #rarity ab_tmp matches 0 if predicate abyss:draft/r/normal/3/rare run scoreboard players set #rarity ab_tmp 2
execute if score #run ab_dmode matches 1 if score #run ab_act matches 3 if score #rarity ab_tmp matches 0 run scoreboard players set #rarity ab_tmp 3
execute if score #run ab_dmode matches 2 if score #run ab_act matches 1 if score #rarity ab_tmp matches 0 if predicate abyss:draft/r/boss/1/rare run scoreboard players set #rarity ab_tmp 2
execute if score #run ab_dmode matches 2 if score #run ab_act matches 1 if score #rarity ab_tmp matches 0 run scoreboard players set #rarity ab_tmp 3
execute if score #run ab_dmode matches 2 if score #run ab_act matches 2 if score #rarity ab_tmp matches 0 if predicate abyss:draft/r/boss/2/rare run scoreboard players set #rarity ab_tmp 2
execute if score #run ab_dmode matches 2 if score #run ab_act matches 2 if score #rarity ab_tmp matches 0 run scoreboard players set #rarity ab_tmp 3
execute if score #run ab_dmode matches 2 if score #run ab_act matches 3 if score #rarity ab_tmp matches 0 if predicate abyss:draft/r/boss/3/rare run scoreboard players set #rarity ab_tmp 2
execute if score #run ab_dmode matches 2 if score #run ab_act matches 3 if score #rarity ab_tmp matches 0 run scoreboard players set #rarity ab_tmp 3
execute if score #rarity ab_tmp matches 0 run scoreboard players set #rarity ab_tmp 1
