# 无主进行中（无 ab_owner 但有 run）：phase 1..7 或 8 累计 200 tick 即静默刻碑；有主/其它阶段清零
execute if entity @a[tag=ab_owner] run scoreboard players set #run ab_orphan 0
execute unless entity @a[tag=ab_owner] if score #run ab_phase matches 1..7 run scoreboard players add #run ab_orphan 1
execute unless entity @a[tag=ab_owner] if score #run ab_phase matches 8 run scoreboard players add #run ab_orphan 1
execute unless entity @a[tag=ab_owner] unless score #run ab_phase matches 1..7 unless score #run ab_phase matches 8 run scoreboard players set #run ab_orphan 0
execute if score #run ab_orphan matches 200.. run function abyss:stele/quiet
