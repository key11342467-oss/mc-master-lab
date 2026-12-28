scoreboard players set #node ab_tmp 0
execute if score #node ab_tmp matches 0 if predicate abyss:route/node/fight run scoreboard players set #node ab_tmp 1
execute if score #node ab_tmp matches 0 if predicate abyss:route/node/elite run scoreboard players set #node ab_tmp 2
execute if score #node ab_tmp matches 0 if predicate abyss:route/node/rest run scoreboard players set #node ab_tmp 3
execute if score #node ab_tmp matches 0 if predicate abyss:route/node/event run scoreboard players set #node ab_tmp 4
execute if score #node ab_tmp matches 0 run scoreboard players set #node ab_tmp 5
execute if score #node ab_tmp matches 0 run scoreboard players set #node ab_tmp 1
