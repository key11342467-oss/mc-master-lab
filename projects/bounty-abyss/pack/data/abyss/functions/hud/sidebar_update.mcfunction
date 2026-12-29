scoreboard objectives setdisplay sidebar ab_hud
scoreboard players reset * ab_hud
scoreboard players set #hud ab_tmp 0
execute if score #run ab_relic1 matches 1 run scoreboard players add #hud ab_tmp 1
execute if score #run ab_relic2 matches 1 run scoreboard players add #hud ab_tmp 1
execute if score #run ab_relic3 matches 1 run scoreboard players add #hud ab_tmp 1
execute if score #run ab_relic4 matches 1 run scoreboard players add #hud ab_tmp 1
execute if score #run ab_relic5 matches 1 run scoreboard players add #hud ab_tmp 1
execute if score #run ab_relic6 matches 1 run scoreboard players add #hud ab_tmp 1
execute if score #run ab_relic7 matches 1 run scoreboard players add #hud ab_tmp 1
execute if score #run ab_relic8 matches 1 run scoreboard players add #hud ab_tmp 1
execute if score #run ab_relic9 matches 1 run scoreboard players add #hud ab_tmp 1
execute if score #run ab_relic10 matches 1 run scoreboard players add #hud ab_tmp 1
execute if score #run ab_relic11 matches 1 run scoreboard players add #hud ab_tmp 1
execute if score #run ab_relic12 matches 1 run scoreboard players add #hud ab_tmp 1
execute if score #run ab_relic13 matches 1 run scoreboard players add #hud ab_tmp 1
execute if score #run ab_relic14 matches 1 run scoreboard players add #hud ab_tmp 1
execute if score #run ab_relic15 matches 1 run scoreboard players add #hud ab_tmp 1
execute if score #run ab_relic16 matches 1 run scoreboard players add #hud ab_tmp 1
execute if score #run ab_relic17 matches 1 run scoreboard players add #hud ab_tmp 1
execute if score #run ab_relic18 matches 1 run scoreboard players add #hud ab_tmp 1
execute if score #run ab_relic19 matches 1 run scoreboard players add #hud ab_tmp 1
execute if score #run ab_relic20 matches 1 run scoreboard players add #hud ab_tmp 1
scoreboard players set #hud2 ab_tmp 0
scoreboard players operation #hud2 ab_tmp += #run ab_lv1
scoreboard players operation #hud2 ab_tmp += #run ab_lv2
scoreboard players operation #hud2 ab_tmp += #run ab_lv3
scoreboard players operation #hud2 ab_tmp += #run ab_lv4
scoreboard players operation #hud2 ab_tmp += #run ab_lv5
scoreboard players operation #hud2 ab_tmp += #run ab_lv6
scoreboard players operation #hud2 ab_tmp += #run ab_lv7
scoreboard players operation #hud2 ab_tmp += #run ab_lv8
scoreboard players operation #hud2 ab_tmp += #run ab_lv9
scoreboard players operation #hud2 ab_tmp += #run ab_lv10
scoreboard players operation #hud2 ab_tmp += #run ab_lv11
scoreboard players operation #hud2 ab_tmp += #run ab_lv12
scoreboard players operation #hud2 ab_tmp += #run ab_lv13
scoreboard players operation #hud2 ab_tmp += #run ab_lv14
scoreboard players operation #hud2 ab_tmp += #run ab_lv15
scoreboard players operation #hud2 ab_tmp += #run ab_lv16
scoreboard players operation #hud2 ab_tmp += #run ab_lv17
scoreboard players operation #hud2 ab_tmp += #run ab_lv18
scoreboard players operation #hud2 ab_tmp += #run ab_lv19
scoreboard players operation #hud2 ab_tmp += #run ab_lv20
scoreboard players operation #hud2 ab_tmp += #run ab_lv21
scoreboard players operation #hud2 ab_tmp += #run ab_lv22
scoreboard players operation #hud2 ab_tmp += #run ab_lv23
scoreboard players operation #hud2 ab_tmp += #run ab_lv24
scoreboard players operation #hud2 ab_tmp += #run ab_lv25
scoreboard players operation #hud2 ab_tmp += #run ab_lv26
scoreboard players operation #hud2 ab_tmp += #run ab_lv27
scoreboard players operation #hud2 ab_tmp += #run ab_lv28
scoreboard players operation #hud2 ab_tmp += #run ab_lv29
scoreboard players operation #hud2 ab_tmp += #run ab_lv30
scoreboard players operation #hud2 ab_tmp += #run ab_lv31
scoreboard players operation #hud2 ab_tmp += #run ab_lv32
scoreboard players operation #hud2 ab_tmp += #run ab_lv33
scoreboard players operation #hud2 ab_tmp += #run ab_lv34
scoreboard players operation #hud2 ab_tmp += #run ab_lv35
scoreboard players operation #hud2 ab_tmp += #run ab_lv36
scoreboard players operation #hud2 ab_tmp += #run ab_lv37
scoreboard players operation #hud2 ab_tmp += #run ab_lv38
scoreboard players operation #hud2 ab_tmp += #run ab_lv39
scoreboard players operation #hud2 ab_tmp += #run ab_lv40
scoreboard players operation #hud2 ab_tmp += #run ab_lv41
scoreboard players operation #hud2 ab_tmp += #run ab_lv42
scoreboard players operation #hud2 ab_tmp += #run ab_lv43
scoreboard players operation #hud2 ab_tmp += #run ab_lv44
function abyss:hud/stage
function abyss:hud/hp
function abyss:hud/gold
function abyss:hud/marks
function abyss:hud/runmarks
function abyss:hud/deck
function abyss:hud/relics
function abyss:hud/stele
function abyss:hud/contract
function abyss:hud/daily
function abyss:hud/codex
function abyss:hud/kills
function abyss:hud/verb
function abyss:hud/confirm
