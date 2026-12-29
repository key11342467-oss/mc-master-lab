# B9 存在型精英：ab_soothe 2=摆脱 / 1=安抚
execute if score @s ab_soothe matches 2 run function abyss:presence/dismiss
execute if score @s ab_soothe matches 1 run function abyss:presence/try
