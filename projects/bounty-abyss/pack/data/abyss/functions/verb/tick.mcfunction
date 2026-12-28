# B4 动词层：滑石站位检测（站上去才累计；离开清零）
scoreboard players set #v_onpad ab_vflag 0
execute as @a[tag=ab_owner] at @s if entity @s[x=1916.0,y=252.0,z=2100.0,dx=2.0,dy=2.0,dz=2.0] run function abyss:verb/pad/1
execute as @a[tag=ab_owner] at @s if entity @s[x=1964.0,y=252.0,z=2100.0,dx=2.0,dy=2.0,dz=2.0] run function abyss:verb/pad/2
execute as @a[tag=ab_owner] at @s if entity @s[x=2012.0,y=252.0,z=2100.0,dx=2.0,dy=2.0,dz=2.0] run function abyss:verb/pad/3
execute as @a[tag=ab_owner] at @s if entity @s[x=2060.0,y=252.0,z=2101.0,dx=2.0,dy=2.0,dz=2.0] run function abyss:verb/pad/4
execute as @a[tag=ab_owner] at @s if entity @s[x=2060.0,y=252.0,z=2053.0,dx=2.0,dy=2.0,dz=2.0] run function abyss:verb/pad/5
execute as @a[tag=ab_owner] at @s if entity @s[x=2060.0,y=252.0,z=1996.0,dx=2.0,dy=2.0,dz=2.0] run function abyss:verb/pad/6
execute as @a[tag=ab_owner] at @s if entity @s[x=2060.0,y=252.0,z=1956.0,dx=2.0,dy=2.0,dz=2.0] run function abyss:verb/pad/7
execute as @a[tag=ab_owner] at @s if entity @s[x=2060.0,y=252.0,z=1900.0,dx=2.0,dy=2.0,dz=2.0] run function abyss:verb/pad/8
execute as @a[tag=ab_owner] at @s if entity @s[x=2108.0,y=252.0,z=1904.0,dx=2.0,dy=2.0,dz=2.0] run function abyss:verb/pad/9
execute if score #v_onpad ab_vflag matches 0 run scoreboard players set #v_wait ab_vflag 0
