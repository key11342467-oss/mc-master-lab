scoreboard players set #run ab_choose_ev 17
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/17/1
scoreboard players set #run ab_evnext 18
tellraw @s [{"text":"辙沟引你绕过两棵歪树。尽头横着一块断碑，碑背朝上。","color":"green"}]
