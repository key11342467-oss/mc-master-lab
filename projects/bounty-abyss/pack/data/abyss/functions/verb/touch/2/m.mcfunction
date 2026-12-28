# combat_a · 摸（纹石）：首触出字，重复触只给短句
scoreboard players set #v_first ab_vflag 0
execute if score #v2m ab_vflag matches 0 run scoreboard players set #v_first ab_vflag 1
execute if score #v_first ab_vflag matches 1 run scoreboard players set #v2m ab_vflag 1
execute if score #v_first ab_vflag matches 1 run scoreboard players add #v2c ab_vflag 1
execute if score #v_first ab_vflag matches 1 run summon minecraft:text_display 1955.5 255.85 2083.5 {Tags:["ab_verb_txt","ab_verb_m_2","ab_verb_l1"],text:'{"text":"它摸到石面被磨得发亮，","color":"white"}',background:0,alignment:"center",billboard:"center",line_width:200,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.92f,0.92f,0.92f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute if score #v_first ab_vflag matches 1 run summon minecraft:text_display 1955.5 255.32 2083.5 {Tags:["ab_verb_txt","ab_verb_m_2","ab_verb_l2"],text:'{"text":"细纹快没了。","color":"white"}',background:0,alignment:"center",billboard:"center",line_width:200,view_range:1.0f,shadow:1b,see_through:0b,transformation:{translation:[0.0f,0.0f,0.0f],left_rotation:[0.0f,0.0f,0.0f,1.0f],scale:[0.92f,0.92f,0.92f],right_rotation:[0.0f,0.0f,0.0f,1.0f]}}
execute if score #v_first ab_vflag matches 1 run playsound minecraft:block.amethyst_block.chime master @s ~ ~ ~ 0.5 1.2
execute if score #v_first ab_vflag matches 0 run tellraw @s {"text":"凹处是温的。","color":"gray"}
execute if score #v_first ab_vflag matches 0 run playsound minecraft:block.amethyst_block.resonate master @s ~ ~ ~ 0.3 1.1
execute if score #v_first ab_vflag matches 1 run function abyss:hud/sidebar_update
