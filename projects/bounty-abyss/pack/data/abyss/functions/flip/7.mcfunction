# B6 里侧翻面：event（block）—— 音效 + 3 条方块指令（改 49 格） + 0 处额外浮字；下一局 world/setup 重放模板复位
execute in minecraft:overworld run playsound minecraft:block.beacon.power_select master @s ~ ~ ~ 0.8 1.4
execute in minecraft:overworld run fill 2053 252 1946 2056 254 1952 polished_blackstone replace deepslate_tiles
execute in minecraft:overworld run fill 2053 252 1946 2056 254 1952 gilded_blackstone replace polished_deepslate
execute in minecraft:overworld run fill 2053 252 1946 2056 254 1952 chiseled_polished_blackstone replace chiseled_deepslate
