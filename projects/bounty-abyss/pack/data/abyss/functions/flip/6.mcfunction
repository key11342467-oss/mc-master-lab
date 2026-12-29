# B6 里侧翻面：rest（light）—— 音效 + 10 条方块指令（改 10 格） + 0 处额外浮字；下一局 world/setup 重放模板复位
execute in minecraft:overworld run playsound minecraft:block.beacon.power_select master @s ~ ~ ~ 0.8 1.4
execute in minecraft:overworld run setblock 2055 252 1992 soul_campfire[lit=true]
execute in minecraft:overworld run setblock 2055 252 2002 soul_campfire[lit=true]
execute in minecraft:overworld run setblock 2067 252 1992 soul_campfire[lit=true]
execute in minecraft:overworld run setblock 2067 252 2002 soul_campfire[lit=true]
execute in minecraft:overworld run setblock 2056 255 1992 soul_lantern[hanging=true]
execute in minecraft:overworld run setblock 2061 255 1992 soul_lantern[hanging=true]
execute in minecraft:overworld run setblock 2066 255 1992 soul_lantern[hanging=true]
execute in minecraft:overworld run setblock 2056 255 2002 soul_lantern[hanging=true]
execute in minecraft:overworld run setblock 2061 255 2002 soul_lantern[hanging=true]
execute in minecraft:overworld run setblock 2066 255 2002 soul_lantern[hanging=true]
