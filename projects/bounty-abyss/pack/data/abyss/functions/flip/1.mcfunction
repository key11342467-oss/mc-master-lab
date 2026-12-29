# B6 里侧翻面：entrance（block）—— 音效 + 1 条方块指令（改 133 格） + 0 处额外浮字；下一局 world/setup 重放模板复位
execute in minecraft:overworld run playsound minecraft:block.beacon.power_select master @s ~ ~ ~ 0.8 1.4
execute in minecraft:overworld run fill 1904 251 2080 1930 254 2106 oxidized_copper replace gold_block
