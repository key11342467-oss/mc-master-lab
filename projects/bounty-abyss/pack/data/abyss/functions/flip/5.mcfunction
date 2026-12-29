# B6 里侧翻面：elite（light）—— 音效 + 1 条方块指令（改 8 格） + 0 处额外浮字；下一局 world/setup 重放模板复位
execute in minecraft:overworld run playsound minecraft:block.beacon.power_select master @s ~ ~ ~ 0.8 1.4
execute in minecraft:overworld run fill 2056 251 2040 2066 251 2050 redstone_lamp[lit=false] replace redstone_lamp
