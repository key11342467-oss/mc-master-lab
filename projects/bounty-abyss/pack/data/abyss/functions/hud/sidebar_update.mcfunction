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
function abyss:hud/stage
function abyss:hud/hp
function abyss:hud/gold
function abyss:hud/marks
function abyss:hud/relics
function abyss:hud/kills
function abyss:hud/verb
function abyss:hud/confirm
