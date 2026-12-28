scoreboard players set #run ab_phase 8
execute in minecraft:overworld run kill @e[tag=ab_enemy]
execute in minecraft:overworld run kill @e[tag=ab_anchor]
execute in minecraft:overworld run kill @e[type=item,x=1840,y=245,z=1870,dx=300,dy=25,dz=250]
bossbar set abyss:boss visible false
scoreboard players set #run ab_cooldown 0
