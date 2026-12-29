scoreboard players add #run ab_act 1
scoreboard players set #run ab_stage 1
scoreboard players set #run ab_newact 1
scoreboard players set #run ab_dmode 2
scoreboard players set #run ab_heal_used 0
give @s minecraft:arrow{abyss_kit:1b,display:{Name:'{"text":"悬赏箭矢","color":"gray","italic":false}'}} 16
function abyss:daily/on_stage
function abyss:run/open_draft
