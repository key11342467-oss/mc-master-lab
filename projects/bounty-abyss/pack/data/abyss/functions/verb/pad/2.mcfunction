# combat_a · 等（滑石）：站 50 tick 首触；之后每 80 tick 重复触一次
scoreboard players set #v_onpad ab_vflag 1
scoreboard players add #v_wait ab_vflag 1
execute if score #v2w ab_vflag matches 0 if score #v_wait ab_vflag matches 50.. run scoreboard players set #v_wait ab_vflag 0
execute if score #v2w ab_vflag matches 1 if score #v_wait ab_vflag matches 80.. run scoreboard players set #v_wait ab_vflag 0
execute if score #v_wait ab_vflag matches 0 run function abyss:verb/touch/2/w
