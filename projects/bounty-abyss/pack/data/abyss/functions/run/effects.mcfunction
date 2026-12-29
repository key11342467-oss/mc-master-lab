# Refresh passive card buffs; called after each card pick and wave start.
scoreboard players set #run ab_tag_fury 0
scoreboard players set #run ab_tag_shock 0
scoreboard players set #run ab_tag_guard 0
scoreboard players set #run ab_tag_hunt 0
scoreboard players operation #run ab_tag_fury += #run ab_lv1
scoreboard players operation #run ab_tag_guard += #run ab_lv2
scoreboard players operation #run ab_tag_guard += #run ab_lv3
scoreboard players operation #run ab_tag_hunt += #run ab_lv4
scoreboard players operation #run ab_tag_shock += #run ab_lv5
scoreboard players operation #run ab_tag_guard += #run ab_lv6
scoreboard players operation #run ab_tag_hunt += #run ab_lv7
scoreboard players operation #run ab_tag_fury += #run ab_lv8
scoreboard players operation #run ab_tag_guard += #run ab_lv9
scoreboard players operation #run ab_tag_hunt += #run ab_lv10
scoreboard players operation #run ab_tag_guard += #run ab_lv11
scoreboard players operation #run ab_tag_shock += #run ab_lv12
scoreboard players operation #run ab_tag_fury += #run ab_lv13
scoreboard players operation #run ab_tag_hunt += #run ab_lv14
scoreboard players operation #run ab_tag_hunt += #run ab_lv15
scoreboard players operation #run ab_tag_shock += #run ab_lv16
scoreboard players operation #run ab_tag_fury += #run ab_lv17
scoreboard players operation #run ab_tag_fury += #run ab_lv18
scoreboard players operation #run ab_tag_fury += #run ab_lv19
scoreboard players operation #run ab_tag_fury += #run ab_lv20
scoreboard players operation #run ab_tag_shock += #run ab_lv21
scoreboard players operation #run ab_tag_shock += #run ab_lv22
scoreboard players operation #run ab_tag_shock += #run ab_lv23
scoreboard players operation #run ab_tag_shock += #run ab_lv24
scoreboard players operation #run ab_tag_hunt += #run ab_lv25
scoreboard players operation #run ab_tag_hunt += #run ab_lv26
scoreboard players operation #run ab_tag_hunt += #run ab_lv27
scoreboard players operation #run ab_tag_guard += #run ab_lv28
scoreboard players operation #run ab_tag_hunt += #run ab_lv29
scoreboard players operation #run ab_tag_hunt += #run ab_lv30
scoreboard players operation #run ab_tag_hunt += #run ab_lv31
scoreboard players operation #run ab_tag_hunt += #run ab_lv32
scoreboard players operation #run ab_tag_hunt += #run ab_lv33
scoreboard players operation #run ab_tag_hunt += #run ab_lv34
scoreboard players operation #run ab_tag_hunt += #run ab_lv35
scoreboard players operation #run ab_tag_hunt += #run ab_lv36
scoreboard players operation #run ab_tag_hunt += #run ab_lv37
scoreboard players operation #run ab_tag_hunt += #run ab_lv38
scoreboard players operation #run ab_tag_hunt += #run ab_lv39
scoreboard players operation #run ab_tag_hunt += #run ab_lv40
scoreboard players operation #run ab_tag_hunt += #run ab_lv41
scoreboard players operation #run ab_tag_hunt += #run ab_lv42
scoreboard players operation #run ab_tag_guard += #run ab_lv43
scoreboard players operation #run ab_tag_hunt += #run ab_lv44
scoreboard players set #run ab_syn1 0
execute if score #run ab_tag_fury matches 8.. run scoreboard players set #run ab_syn1 1
scoreboard players set #run ab_syn2 0
execute if score #run ab_tag_shock matches 7.. run scoreboard players set #run ab_syn2 1
scoreboard players set #run ab_syn3 0
execute if score #run ab_tag_guard matches 6.. run scoreboard players set #run ab_syn3 1
scoreboard players set #run ab_syn4 0
execute if score #run ab_tag_hunt matches 6.. run scoreboard players set #run ab_syn4 1
scoreboard players set #run ab_maxhp 20
scoreboard players set #t1 ab_tmp 4
scoreboard players operation #t1 ab_tmp *= #run ab_lv2
scoreboard players operation #run ab_maxhp += #t1 ab_tmp
execute if score #run ab_syn1 matches 1 run scoreboard players add #run ab_maxhp 4
execute if score #run ab_syn3 matches 1 run scoreboard players add #run ab_maxhp 4
execute if score #run ab_relic5 matches 1 run scoreboard players add #run ab_maxhp 4
scoreboard players set #t2 ab_tmp 0
scoreboard players operation #t2 ab_tmp = #run ab_maxhp
scoreboard players remove #t2 ab_tmp 20
scoreboard players set #t3 ab_tmp 4
scoreboard players operation #t2 ab_tmp /= #t3 ab_tmp
execute if score #t2 ab_tmp matches 1 run effect give @s minecraft:health_boost infinite 0 true
execute if score #t2 ab_tmp matches 2 run effect give @s minecraft:health_boost infinite 1 true
execute if score #t2 ab_tmp matches 3 run effect give @s minecraft:health_boost infinite 2 true
execute if score #t2 ab_tmp matches 4 run effect give @s minecraft:health_boost infinite 3 true
execute if score #t2 ab_tmp matches 5 run effect give @s minecraft:health_boost infinite 4 true
execute if score #t2 ab_tmp matches 6 run effect give @s minecraft:health_boost infinite 5 true
execute if score #t2 ab_tmp matches 7 run effect give @s minecraft:health_boost infinite 6 true
scoreboard players set #t1 ab_tmp 0
scoreboard players operation #t1 ab_tmp += #run ab_lv1
scoreboard players operation #t1 ab_tmp += #run ab_lv17
execute if score #run ab_syn1 matches 1 run scoreboard players add #t1 ab_tmp 1
execute if score #run ab_relic4 matches 1 run scoreboard players add #t1 ab_tmp 1
execute if score #t1 ab_tmp matches 1 run effect give @s minecraft:strength infinite 0 true
execute if score #t1 ab_tmp matches 2 run effect give @s minecraft:strength infinite 1 true
execute if score #t1 ab_tmp matches 3 run effect give @s minecraft:strength infinite 2 true
execute if score #t1 ab_tmp matches 4 run effect give @s minecraft:strength infinite 3 true
execute if score #t1 ab_tmp matches 5 run effect give @s minecraft:strength infinite 4 true
execute if score #t1 ab_tmp matches 6 run effect give @s minecraft:strength infinite 5 true
execute if score #t1 ab_tmp matches 7 run effect give @s minecraft:strength infinite 6 true
execute if score #run ab_lv3 matches 1 run effect give @s minecraft:resistance infinite 0 true
execute if score #run ab_lv3 matches 2 run effect give @s minecraft:resistance infinite 1 true
execute if score #run ab_lv4 matches 1 run effect give @s minecraft:speed infinite 0 true
execute if score #run ab_lv4 matches 2 run effect give @s minecraft:speed infinite 1 true
execute if score #run ab_lv4 matches 3 run effect give @s minecraft:speed infinite 2 true
