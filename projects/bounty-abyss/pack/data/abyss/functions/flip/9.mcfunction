# B6 里侧翻面：boss（visual）—— 音效 + 2 条方块指令（改 2 格） + 1 处额外浮字；下一局 world/setup 重放模板复位
execute in minecraft:overworld run playsound minecraft:block.beacon.power_select master @s ~ ~ ~ 0.8 1.4
execute in minecraft:overworld run setblock 2105 252 1890 white_banner[rotation=0]
execute in minecraft:overworld run setblock 2113 252 1890 white_banner[rotation=0]
execute in minecraft:overworld run summon minecraft:text_display 2109.5 254.25 1893.5 {Tags:["ab_flip_txt","ab_flip_boss","ab_flip_boss_x1_1"],text:'{"text":"王座背过身去","color":"aqua"}',background:0,alignment:"center",billboard:"center",line_width:200,view_range:24.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[1.1f,1.1f,1.1f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
