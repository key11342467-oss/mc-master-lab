# 穿云箭 命中：12 伤害
damage @s 12 minecraft:player_attack by @a[tag=ab_owner,limit=1]
execute if score #run ab_lv29 matches 1.. run function abyss:ranger/mark_apply
