execute as @a[tag=ab_owner,limit=1] run function abyss:finish/abandon
execute in minecraft:overworld run kill @e[tag=ab_enemy]
execute in minecraft:overworld run kill @e[tag=ab_anchor]
bossbar set abyss:boss players
bossbar set abyss:boss visible false
function abyss:run/reset_scores
tellraw @a [{"text":"[悬赏深渊] 管理员已重置进行中的悬赏。","color":"yellow"}]
