scoreboard players add @s wf_song 0
scoreboard players add @s wf_lives 0
scoreboard players add @s wf_fate 0
scoreboard players add @s wf_pend 0
scoreboard players add @s wf_life_ticks 0
scoreboard players add @s wf_unlock 0
scoreboard players add @s wf_gain 0
scoreboard players add @s wf_kills 0
scoreboard players add @s wf_ending 0
scoreboard players add @s wf_bless 0
function wf:fate/draw
execute if score @s wf_fate matches 1 run function wf:fate/apply_1
execute if score @s wf_fate matches 2 run function wf:fate/apply_2
execute if score @s wf_fate matches 3 run function wf:fate/apply_3
execute if score @s wf_fate matches 4 run function wf:fate/apply_4
execute if score @s wf_fate matches 5 run function wf:fate/apply_5
execute if score @s wf_fate matches 6 run function wf:fate/apply_6
execute if score @s wf_fate matches 7 run function wf:fate/apply_7
execute if score @s wf_fate matches 8 run function wf:fate/apply_8
function wf:fate/announce
function wf:guide/give
scoreboard players enable @s wf_tide
scoreboard players enable @s wf_forge
scoreboard players enable @s wf_blow
give @s minecraft:bread 4
function wf:ui/update
tellraw @s [{"text":"[鲸落] ","color":"aqua","bold":true},{"text":"欢迎来到这条海岸。点击 ","color":"white"},{"text":"[落潮]","color":"aqua","bold":true,"clickEvent":{"action":"run_command","value":"/trigger wf_tide"}},{"text":" 或输入 /trigger wf_tide；点击 ","color":"white"},{"text":"[手记]","color":"yellow","bold":true,"clickEvent":{"action":"run_command","value":"/trigger wf_help"}},{"text":" 重读规则。","color":"white"}]
