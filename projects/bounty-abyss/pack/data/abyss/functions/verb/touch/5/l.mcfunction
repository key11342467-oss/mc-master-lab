# elite · 听（回音石）：首触出字，重复触只给短句
scoreboard players set #v_first ab_vflag 0
execute if score #v5l ab_vflag matches 0 run scoreboard players set #v_first ab_vflag 1
execute if score #v_first ab_vflag matches 1 run scoreboard players set #v5l ab_vflag 1
execute if score #v_first ab_vflag matches 1 run scoreboard players add #v5c ab_vflag 1
execute if score #v_first ab_vflag matches 1 run summon minecraft:text_display 2070.5 255.85 2036.5 {Tags:["ab_verb_txt","ab_verb_l_5","ab_verb_l1"],text:'{"text":"它把耳朵贴到石面上，","color":"aqua"}',background:0,alignment:"center",billboard:"center",line_width:200,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.92f,0.92f,0.92f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute if score #v_first ab_vflag matches 1 run summon minecraft:text_display 2070.5 255.32 2036.5 {Tags:["ab_verb_txt","ab_verb_l_5","ab_verb_l2"],text:'{"text":"石里铁链拖地，越来越近。","color":"aqua"}',background:0,alignment:"center",billboard:"center",line_width:200,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.92f,0.92f,0.92f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute if score #v_first ab_vflag matches 1 run playsound minecraft:block.amethyst_block.chime master @s ~ ~ ~ 0.5 1.2
execute if score #v_first ab_vflag matches 0 run tellraw @s {"text":"链子停在它脚边。","color":"gray"}
execute if score #v_first ab_vflag matches 0 run playsound minecraft:block.amethyst_block.resonate master @s ~ ~ ~ 0.3 1.1
execute if score #v_first ab_vflag matches 1 run function abyss:hud/sidebar_update
