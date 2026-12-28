# 全量重绘：先清旧碑文实体，再按槽位重绘（槽位为空则不 summon）
execute in minecraft:overworld run kill @e[type=minecraft:text_display,tag=ab_stele_txt]
execute if score #st1 ab_stele matches 1.. run function abyss:stele/paint/1
execute if score #st2 ab_stele matches 1.. run function abyss:stele/paint/2
execute if score #st3 ab_stele matches 1.. run function abyss:stele/paint/3
execute if score #st4 ab_stele matches 1.. run function abyss:stele/paint/4
execute if score #st5 ab_stele matches 1.. run function abyss:stele/paint/5
execute if score #st6 ab_stele matches 1.. run function abyss:stele/paint/6
execute if score #st7 ab_stele matches 1.. run function abyss:stele/paint/7
execute if score #st8 ab_stele matches 1.. run function abyss:stele/paint/8
execute if score #st9 ab_stele matches 1.. run function abyss:stele/paint/9
execute if score #st10 ab_stele matches 1.. run function abyss:stele/paint/10
execute if score #st11 ab_stele matches 1.. run function abyss:stele/paint/11
execute if score #st12 ab_stele matches 1.. run function abyss:stele/paint/12
