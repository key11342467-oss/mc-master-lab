scoreboard players set #run ab_rift1 0
scoreboard players set #run ab_rift2 0
scoreboard players set #run ab_rift_gate 0
function abyss:rift/resume_fight
tellraw @s [{"text":"[裂缝] ","color":"light_purple","bold":true},{"text":"你绕开了裂缝，继续前行。","color":"gray"}]
