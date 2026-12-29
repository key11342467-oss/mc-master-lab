# B5 确认协议：entrance 的「等」是否翻面（有词 1..9 / 未翻 / 额度 2）
execute if score #run ab_phase matches 1..6 if score #fl1 ab_confirm matches 0 if score #c_cnt ab_confirm matches ..1 if score #cw1 ab_confirm matches 1..9 run function abyss:confirm/go/1
