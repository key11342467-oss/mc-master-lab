scoreboard players set #run ab_cooldown 100
scoreboard players set #t1 ab_tmp 0
scoreboard players operation #t1 ab_tmp = #run ab_kills
scoreboard players set #t2 ab_tmp 5
scoreboard players operation #t1 ab_tmp /= #t2 ab_tmp
scoreboard players set #t2 ab_tmp 20
scoreboard players operation #t1 ab_tmp *= #t2 ab_tmp
scoreboard players operation #run ab_cooldown -= #t1 ab_tmp
execute if score #run ab_cooldown matches ..59 run scoreboard players set #run ab_cooldown 60
execute at @s as @e[tag=ab_enemy,distance=..4] run damage @s 4 minecraft:player_attack by @a[tag=ab_owner,limit=1]
execute at @s run particle minecraft:sonic_boom ~ ~1.2 ~ 0.1 0.1 0.1 0 1 normal
execute at @s run particle minecraft:crit ~ ~1.2 ~ 2.6 0.5 2.6 0.05 50 normal
execute at @s run particle minecraft:end_rod ~ ~1.0 ~ 2.0 0.3 1.8 0.02 24 normal
playsound minecraft:item.trident.thunder master @s ~ ~ ~ 0.7 1.1
