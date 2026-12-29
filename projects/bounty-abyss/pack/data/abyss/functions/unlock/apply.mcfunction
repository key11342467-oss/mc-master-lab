# C4 W2 解锁树开局生效（run/start 在 @s ab_gold 0 之后、run/open_draft 之前调用）
# N1 启程：每局起始金币 +4
execute if entity @s[tag=ab_unlock_1] run scoreboard players add @s ab_gold 4
# N4 旧牌匣：每局首次重抽免费标记（run/reroll_request 读取）
execute if entity @s[tag=ab_unlock_4] run scoreboard players set #run ab_free_reroll 1
# N5 古碑拓片：每局开局额外 1 张随机秘卷（reward/card_random 直接入牌组，不进入选牌）
execute if entity @s[tag=ab_unlock_5] run function abyss:reward/card_random
# N2/N3/N6/N7/N8 分别在 run/cleared_main、C3-3 选职、run/tick_fighting、daily/record、C5 读取 tag
