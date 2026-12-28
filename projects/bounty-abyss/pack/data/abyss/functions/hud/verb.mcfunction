# B4 动词层侧栏行：当前房间已触层数（分数 3，在「连杀」之下）
scoreboard players set #v_show ab_vflag 0
execute if score #run ab_room matches 1 run scoreboard players operation #v_show ab_vflag = #v1c ab_vflag
execute if score #run ab_room matches 2 run scoreboard players operation #v_show ab_vflag = #v2c ab_vflag
execute if score #run ab_room matches 3 run scoreboard players operation #v_show ab_vflag = #v3c ab_vflag
execute if score #run ab_room matches 8 run scoreboard players operation #v_show ab_vflag = #v4c ab_vflag
execute if score #run ab_room matches 4 run scoreboard players operation #v_show ab_vflag = #v5c ab_vflag
execute if score #run ab_room matches 5 run scoreboard players operation #v_show ab_vflag = #v6c ab_vflag
execute if score #run ab_room matches 6 run scoreboard players operation #v_show ab_vflag = #v7c ab_vflag
execute if score #run ab_room matches 7 run scoreboard players operation #v_show ab_vflag = #v8c ab_vflag
execute if score #run ab_room matches 9 run scoreboard players operation #v_show ab_vflag = #v9c ab_vflag
execute if score #run ab_phase matches 1..6 if score #v_show ab_vflag matches 0 run scoreboard players set §8已触§f0§8/5 ab_hud 3
execute if score #run ab_phase matches 1..6 if score #v_show ab_vflag matches 1 run scoreboard players set §8已触§f1§8/5 ab_hud 3
execute if score #run ab_phase matches 1..6 if score #v_show ab_vflag matches 2 run scoreboard players set §8已触§f2§8/5 ab_hud 3
execute if score #run ab_phase matches 1..6 if score #v_show ab_vflag matches 3 run scoreboard players set §8已触§f3§8/5 ab_hud 3
execute if score #run ab_phase matches 1..6 if score #v_show ab_vflag matches 4 run scoreboard players set §8已触§f4§8/5 ab_hud 3
execute if score #run ab_phase matches 1..6 if score #v_show ab_vflag matches 5 run scoreboard players set §8已触§f5§8/5 ab_hud 3
