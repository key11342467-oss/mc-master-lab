scoreboard players set #run ab_choose_ev 8
scoreboard players set #run ab_choose_opt 1
scoreboard players set #run ab_choose_br 1
function abyss:event/fx/8/1
tellraw @s [{"text":"金币到手，告示后的机关也在你手臂上留下一道血痕。","color":"green"}]
