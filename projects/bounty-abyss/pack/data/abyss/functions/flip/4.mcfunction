# B6 里侧翻面：fork（visual）—— 音效 + 2 条方块指令（改 25 格） + 1 处额外浮字；下一局 world/setup 重放模板复位
execute in minecraft:overworld run playsound minecraft:block.beacon.power_select master @s ~ ~ ~ 0.8 1.4
execute in minecraft:overworld run fill 2058 251 2090 2064 251 2096 oxidized_copper replace gold_block
execute in minecraft:overworld run fill 2060 251 2092 2062 251 2094 glowstone replace sea_lantern
execute in minecraft:overworld run summon minecraft:text_display 2061.5 254.35 2093.5 {Tags:["ab_flip_txt","ab_flip_fork","ab_flip_fork_x1_1"],text:'{"text":"四面都换了边","color":"aqua"}',background:0,alignment:"center",billboard:"center",line_width:200,view_range:24.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[1.1f,1.1f,1.1f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
