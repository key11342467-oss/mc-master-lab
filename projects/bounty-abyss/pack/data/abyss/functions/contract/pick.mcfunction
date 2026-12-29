# C4 W2 契约选择：0 清除并刷新；1..3 选候选槽；4..13 直选契约 1..10（4→1 … 13→10）
execute if score @s ab_contract_pick matches 0 run scoreboard players set @s ab_contract 0
execute if score @s ab_contract_pick matches 0 run tellraw @s [{"text":"[契约] ","color":"gold","bold":true},{"text":"已清除当前契约。","color":"gray"}]
execute if score @s ab_contract_pick matches 0 run function abyss:contract/show
execute if score @s ab_contract_pick matches 1 unless score @s ab_ct_offer1 matches 1..10 run tellraw @s [{"text":"候选 1 为空，请选择其他候选。","color":"yellow"}]
execute if score @s ab_contract_pick matches 1 if score @s ab_ct_offer1 matches 1 run scoreboard players set @s ab_contract 1
execute if score @s ab_contract_pick matches 1 if score @s ab_ct_offer1 matches 1 run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 1 if score @s ab_ct_offer1 matches 2 run scoreboard players set @s ab_contract 2
execute if score @s ab_contract_pick matches 1 if score @s ab_ct_offer1 matches 2 run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 1 if score @s ab_ct_offer1 matches 3 run scoreboard players set @s ab_contract 3
execute if score @s ab_contract_pick matches 1 if score @s ab_ct_offer1 matches 3 run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 1 if score @s ab_ct_offer1 matches 4 run scoreboard players set @s ab_contract 4
execute if score @s ab_contract_pick matches 1 if score @s ab_ct_offer1 matches 4 run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 1 if score @s ab_ct_offer1 matches 5 run scoreboard players set @s ab_contract 5
execute if score @s ab_contract_pick matches 1 if score @s ab_ct_offer1 matches 5 run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 1 if score @s ab_ct_offer1 matches 6 if entity @s[tag=ab_unlock_7] run scoreboard players set @s ab_contract 6
execute if score @s ab_contract_pick matches 1 if score @s ab_ct_offer1 matches 6 if entity @s[tag=ab_unlock_7] run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 1 if score @s ab_ct_offer1 matches 6 unless entity @s[tag=ab_unlock_7] run tellraw @s [{"text":"契约 6 重赏 未解锁：需觉醒日晷 N7。","color":"yellow"}]
execute if score @s ab_contract_pick matches 1 if score @s ab_ct_offer1 matches 7 if entity @s[tag=ab_unlock_7] run scoreboard players set @s ab_contract 7
execute if score @s ab_contract_pick matches 1 if score @s ab_ct_offer1 matches 7 if entity @s[tag=ab_unlock_7] run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 1 if score @s ab_ct_offer1 matches 7 unless entity @s[tag=ab_unlock_7] run tellraw @s [{"text":"契约 7 轻装 未解锁：需觉醒日晷 N7。","color":"yellow"}]
execute if score @s ab_contract_pick matches 1 if score @s ab_ct_offer1 matches 8 if entity @s[tag=ab_unlock_7] run scoreboard players set @s ab_contract 8
execute if score @s ab_contract_pick matches 1 if score @s ab_ct_offer1 matches 8 if entity @s[tag=ab_unlock_7] run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 1 if score @s ab_ct_offer1 matches 8 unless entity @s[tag=ab_unlock_7] run tellraw @s [{"text":"契约 8 增援 未解锁：需觉醒日晷 N7。","color":"yellow"}]
execute if score @s ab_contract_pick matches 1 if score @s ab_ct_offer1 matches 9 if entity @s[tag=ab_unlock_7] run scoreboard players set @s ab_contract 9
execute if score @s ab_contract_pick matches 1 if score @s ab_ct_offer1 matches 9 if entity @s[tag=ab_unlock_7] run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 1 if score @s ab_ct_offer1 matches 9 unless entity @s[tag=ab_unlock_7] run tellraw @s [{"text":"契约 9 偷闲 未解锁：需觉醒日晷 N7。","color":"yellow"}]
execute if score @s ab_contract_pick matches 1 if score @s ab_ct_offer1 matches 10 if entity @s[tag=ab_unlock_7] run scoreboard players set @s ab_contract 10
execute if score @s ab_contract_pick matches 1 if score @s ab_ct_offer1 matches 10 if entity @s[tag=ab_unlock_7] run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 1 if score @s ab_ct_offer1 matches 10 unless entity @s[tag=ab_unlock_7] run tellraw @s [{"text":"契约 10 贪利 未解锁：需觉醒日晷 N7。","color":"yellow"}]
execute if score @s ab_contract_pick matches 2 unless score @s ab_ct_offer2 matches 1..10 run tellraw @s [{"text":"候选 2 为空，请选择其他候选。","color":"yellow"}]
execute if score @s ab_contract_pick matches 2 if score @s ab_ct_offer2 matches 1 run scoreboard players set @s ab_contract 1
execute if score @s ab_contract_pick matches 2 if score @s ab_ct_offer2 matches 1 run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 2 if score @s ab_ct_offer2 matches 2 run scoreboard players set @s ab_contract 2
execute if score @s ab_contract_pick matches 2 if score @s ab_ct_offer2 matches 2 run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 2 if score @s ab_ct_offer2 matches 3 run scoreboard players set @s ab_contract 3
execute if score @s ab_contract_pick matches 2 if score @s ab_ct_offer2 matches 3 run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 2 if score @s ab_ct_offer2 matches 4 run scoreboard players set @s ab_contract 4
execute if score @s ab_contract_pick matches 2 if score @s ab_ct_offer2 matches 4 run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 2 if score @s ab_ct_offer2 matches 5 run scoreboard players set @s ab_contract 5
execute if score @s ab_contract_pick matches 2 if score @s ab_ct_offer2 matches 5 run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 2 if score @s ab_ct_offer2 matches 6 if entity @s[tag=ab_unlock_7] run scoreboard players set @s ab_contract 6
execute if score @s ab_contract_pick matches 2 if score @s ab_ct_offer2 matches 6 if entity @s[tag=ab_unlock_7] run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 2 if score @s ab_ct_offer2 matches 6 unless entity @s[tag=ab_unlock_7] run tellraw @s [{"text":"契约 6 重赏 未解锁：需觉醒日晷 N7。","color":"yellow"}]
execute if score @s ab_contract_pick matches 2 if score @s ab_ct_offer2 matches 7 if entity @s[tag=ab_unlock_7] run scoreboard players set @s ab_contract 7
execute if score @s ab_contract_pick matches 2 if score @s ab_ct_offer2 matches 7 if entity @s[tag=ab_unlock_7] run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 2 if score @s ab_ct_offer2 matches 7 unless entity @s[tag=ab_unlock_7] run tellraw @s [{"text":"契约 7 轻装 未解锁：需觉醒日晷 N7。","color":"yellow"}]
execute if score @s ab_contract_pick matches 2 if score @s ab_ct_offer2 matches 8 if entity @s[tag=ab_unlock_7] run scoreboard players set @s ab_contract 8
execute if score @s ab_contract_pick matches 2 if score @s ab_ct_offer2 matches 8 if entity @s[tag=ab_unlock_7] run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 2 if score @s ab_ct_offer2 matches 8 unless entity @s[tag=ab_unlock_7] run tellraw @s [{"text":"契约 8 增援 未解锁：需觉醒日晷 N7。","color":"yellow"}]
execute if score @s ab_contract_pick matches 2 if score @s ab_ct_offer2 matches 9 if entity @s[tag=ab_unlock_7] run scoreboard players set @s ab_contract 9
execute if score @s ab_contract_pick matches 2 if score @s ab_ct_offer2 matches 9 if entity @s[tag=ab_unlock_7] run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 2 if score @s ab_ct_offer2 matches 9 unless entity @s[tag=ab_unlock_7] run tellraw @s [{"text":"契约 9 偷闲 未解锁：需觉醒日晷 N7。","color":"yellow"}]
execute if score @s ab_contract_pick matches 2 if score @s ab_ct_offer2 matches 10 if entity @s[tag=ab_unlock_7] run scoreboard players set @s ab_contract 10
execute if score @s ab_contract_pick matches 2 if score @s ab_ct_offer2 matches 10 if entity @s[tag=ab_unlock_7] run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 2 if score @s ab_ct_offer2 matches 10 unless entity @s[tag=ab_unlock_7] run tellraw @s [{"text":"契约 10 贪利 未解锁：需觉醒日晷 N7。","color":"yellow"}]
execute if score @s ab_contract_pick matches 3 unless score @s ab_ct_offer3 matches 1..10 run tellraw @s [{"text":"候选 3 为空，请选择其他候选。","color":"yellow"}]
execute if score @s ab_contract_pick matches 3 if score @s ab_ct_offer3 matches 1 run scoreboard players set @s ab_contract 1
execute if score @s ab_contract_pick matches 3 if score @s ab_ct_offer3 matches 1 run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 3 if score @s ab_ct_offer3 matches 2 run scoreboard players set @s ab_contract 2
execute if score @s ab_contract_pick matches 3 if score @s ab_ct_offer3 matches 2 run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 3 if score @s ab_ct_offer3 matches 3 run scoreboard players set @s ab_contract 3
execute if score @s ab_contract_pick matches 3 if score @s ab_ct_offer3 matches 3 run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 3 if score @s ab_ct_offer3 matches 4 run scoreboard players set @s ab_contract 4
execute if score @s ab_contract_pick matches 3 if score @s ab_ct_offer3 matches 4 run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 3 if score @s ab_ct_offer3 matches 5 run scoreboard players set @s ab_contract 5
execute if score @s ab_contract_pick matches 3 if score @s ab_ct_offer3 matches 5 run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 3 if score @s ab_ct_offer3 matches 6 if entity @s[tag=ab_unlock_7] run scoreboard players set @s ab_contract 6
execute if score @s ab_contract_pick matches 3 if score @s ab_ct_offer3 matches 6 if entity @s[tag=ab_unlock_7] run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 3 if score @s ab_ct_offer3 matches 6 unless entity @s[tag=ab_unlock_7] run tellraw @s [{"text":"契约 6 重赏 未解锁：需觉醒日晷 N7。","color":"yellow"}]
execute if score @s ab_contract_pick matches 3 if score @s ab_ct_offer3 matches 7 if entity @s[tag=ab_unlock_7] run scoreboard players set @s ab_contract 7
execute if score @s ab_contract_pick matches 3 if score @s ab_ct_offer3 matches 7 if entity @s[tag=ab_unlock_7] run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 3 if score @s ab_ct_offer3 matches 7 unless entity @s[tag=ab_unlock_7] run tellraw @s [{"text":"契约 7 轻装 未解锁：需觉醒日晷 N7。","color":"yellow"}]
execute if score @s ab_contract_pick matches 3 if score @s ab_ct_offer3 matches 8 if entity @s[tag=ab_unlock_7] run scoreboard players set @s ab_contract 8
execute if score @s ab_contract_pick matches 3 if score @s ab_ct_offer3 matches 8 if entity @s[tag=ab_unlock_7] run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 3 if score @s ab_ct_offer3 matches 8 unless entity @s[tag=ab_unlock_7] run tellraw @s [{"text":"契约 8 增援 未解锁：需觉醒日晷 N7。","color":"yellow"}]
execute if score @s ab_contract_pick matches 3 if score @s ab_ct_offer3 matches 9 if entity @s[tag=ab_unlock_7] run scoreboard players set @s ab_contract 9
execute if score @s ab_contract_pick matches 3 if score @s ab_ct_offer3 matches 9 if entity @s[tag=ab_unlock_7] run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 3 if score @s ab_ct_offer3 matches 9 unless entity @s[tag=ab_unlock_7] run tellraw @s [{"text":"契约 9 偷闲 未解锁：需觉醒日晷 N7。","color":"yellow"}]
execute if score @s ab_contract_pick matches 3 if score @s ab_ct_offer3 matches 10 if entity @s[tag=ab_unlock_7] run scoreboard players set @s ab_contract 10
execute if score @s ab_contract_pick matches 3 if score @s ab_ct_offer3 matches 10 if entity @s[tag=ab_unlock_7] run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 3 if score @s ab_ct_offer3 matches 10 unless entity @s[tag=ab_unlock_7] run tellraw @s [{"text":"契约 10 贪利 未解锁：需觉醒日晷 N7。","color":"yellow"}]
execute if score @s ab_contract_pick matches 4 run scoreboard players set @s ab_contract 1
execute if score @s ab_contract_pick matches 4 run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 5 run scoreboard players set @s ab_contract 2
execute if score @s ab_contract_pick matches 5 run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 6 run scoreboard players set @s ab_contract 3
execute if score @s ab_contract_pick matches 6 run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 7 run scoreboard players set @s ab_contract 4
execute if score @s ab_contract_pick matches 7 run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 8 run scoreboard players set @s ab_contract 5
execute if score @s ab_contract_pick matches 8 run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 9 if entity @s[tag=ab_unlock_7] run scoreboard players set @s ab_contract 6
execute if score @s ab_contract_pick matches 9 if entity @s[tag=ab_unlock_7] run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 9 unless entity @s[tag=ab_unlock_7] run tellraw @s [{"text":"契约 6 重赏 未解锁：需觉醒日晷 N7。","color":"yellow"}]
execute if score @s ab_contract_pick matches 10 if entity @s[tag=ab_unlock_7] run scoreboard players set @s ab_contract 7
execute if score @s ab_contract_pick matches 10 if entity @s[tag=ab_unlock_7] run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 10 unless entity @s[tag=ab_unlock_7] run tellraw @s [{"text":"契约 7 轻装 未解锁：需觉醒日晷 N7。","color":"yellow"}]
execute if score @s ab_contract_pick matches 11 if entity @s[tag=ab_unlock_7] run scoreboard players set @s ab_contract 8
execute if score @s ab_contract_pick matches 11 if entity @s[tag=ab_unlock_7] run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 11 unless entity @s[tag=ab_unlock_7] run tellraw @s [{"text":"契约 8 增援 未解锁：需觉醒日晷 N7。","color":"yellow"}]
execute if score @s ab_contract_pick matches 12 if entity @s[tag=ab_unlock_7] run scoreboard players set @s ab_contract 9
execute if score @s ab_contract_pick matches 12 if entity @s[tag=ab_unlock_7] run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 12 unless entity @s[tag=ab_unlock_7] run tellraw @s [{"text":"契约 9 偷闲 未解锁：需觉醒日晷 N7。","color":"yellow"}]
execute if score @s ab_contract_pick matches 13 if entity @s[tag=ab_unlock_7] run scoreboard players set @s ab_contract 10
execute if score @s ab_contract_pick matches 13 if entity @s[tag=ab_unlock_7] run function abyss:contract/chosen
execute if score @s ab_contract_pick matches 13 unless entity @s[tag=ab_unlock_7] run tellraw @s [{"text":"契约 10 贪利 未解锁：需觉醒日晷 N7。","color":"yellow"}]
