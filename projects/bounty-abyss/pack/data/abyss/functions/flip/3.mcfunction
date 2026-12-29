# B6 里侧翻面：combat_b（block）—— 音效 + 5 条方块指令（改 1127 格） + 0 处额外浮字；下一局 world/setup 重放模板复位
execute in minecraft:overworld run playsound minecraft:block.beacon.power_select master @s ~ ~ ~ 0.8 1.4
execute in minecraft:overworld run fill 2000 251 2080 2026 256 2106 deepslate_bricks replace blackstone
execute in minecraft:overworld run fill 2000 251 2080 2026 256 2106 polished_deepslate replace polished_blackstone
execute in minecraft:overworld run fill 2000 251 2080 2026 256 2106 deepslate_tiles replace polished_blackstone_bricks
execute in minecraft:overworld run fill 2000 251 2080 2026 256 2106 chiseled_deepslate replace chiseled_polished_blackstone
execute in minecraft:overworld run setblock 2023 252 2103 chiseled_polished_blackstone
