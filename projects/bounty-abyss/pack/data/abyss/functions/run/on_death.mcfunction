scoreboard players set #run ab_phase 8
execute in minecraft:overworld run kill @e[tag=ab_enemy]
execute in minecraft:overworld run kill @e[type=item,x=1985,y=250,z=1985,dx=30,dy=14,dz=30]
bossbar set abyss:boss visible false
scoreboard players set #run ab_cooldown 0
