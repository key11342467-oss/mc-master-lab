# B9 存在型精英：摆脱（无存在 → none）
execute unless score #run ab_presence matches 1..3 run function abyss:presence/none
execute if score #run ab_presence matches 1..3 run function abyss:presence/dismiss_ok
