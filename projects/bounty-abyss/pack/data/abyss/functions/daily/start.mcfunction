# C4 W3 每日开局门（与 lobby/start_request 同款四门）：通过后置 pending=1 再调 run/start（由 daily/apply 消费）
execute if entity @s[tag=ab_owner] run tellraw @s [{"text":"你已在悬赏深渊中。完成或放弃当前悬赏后才能再次开始。","color":"yellow"}]
execute if entity @s[tag=!ab_owner] if score #run ab_phase matches 1.. run tellraw @s [{"text":"已有玩家正在挑战深渊，同一时间只允许一人。","color":"yellow"}]
execute if entity @s[tag=!ab_owner] if score #run ab_phase matches 0 if entity @a[tag=ab_owner] run tellraw @s [{"text":"已有玩家正在挑战深渊，同一时间只允许一人。","color":"yellow"}]
execute if entity @s[tag=!ab_owner] if score #run ab_phase matches 0 unless entity @a[tag=ab_owner] unless dimension minecraft:overworld run tellraw @s [{"text":"请先回到主世界，再开始每日深渊。","color":"red"}]
execute if entity @s[tag=!ab_owner] if score #run ab_phase matches 0 unless entity @a[tag=ab_owner] if dimension minecraft:overworld run scoreboard players set #daily ab_daily_pending 1
execute if entity @s[tag=!ab_owner] if score #run ab_phase matches 0 unless entity @a[tag=ab_owner] if dimension minecraft:overworld run function abyss:run/start
