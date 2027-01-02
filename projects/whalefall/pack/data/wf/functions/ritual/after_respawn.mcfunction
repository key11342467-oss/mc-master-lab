scoreboard players set @s wf_pend 0
scoreboard players set #lock wf_state 0
gamerule keepInventory false
experience set @s 0 levels
experience set @s 0 points
scoreboard players set @s wf_life_ticks 0
execute at @s run spreadplayers ~ ~ 0 16 false @s
execute at @s run fill ~ ~ ~ ~ ~1 ~ air
execute at @s run spawnpoint @s ~ ~ ~ 0
effect clear @s
execute if score @s wf_fate matches 1 run function wf:fate/apply_1
execute if score @s wf_fate matches 2 run function wf:fate/apply_2
execute if score @s wf_fate matches 3 run function wf:fate/apply_3
execute if score @s wf_fate matches 4 run function wf:fate/apply_4
execute if score @s wf_fate matches 5 run function wf:fate/apply_5
execute if score @s wf_fate matches 6 run function wf:fate/apply_6
execute if score @s wf_fate matches 7 run function wf:fate/apply_7
execute if score @s wf_fate matches 8 run function wf:fate/apply_8
execute if score @s wf_song matches 3.. run effect give @s minecraft:health_boost infinite 0 true
execute if score @s wf_song matches 8.. run effect give @s minecraft:water_breathing infinite 0 true
execute if score @s wf_song matches 15.. run effect give @s minecraft:speed infinite 0 true
execute if score @s wf_bless matches 1 run effect give @s minecraft:conduit_power infinite 0 true
function wf:unlock/announce
give @s minecraft:recovery_compass 1
tellraw @s [{"text":"[鲸落] ","color":"aqua","bold":true},{"text":"你被冲上了新的海岸。左手之物仍在；家当留在回潮匣，恢复罗盘指向它。","color":"white"}]
tellraw @s [{"text":"[鲸歌] ","color":"aqua","bold":true},{"text":"本次 +","color":"white"},{"score":{"name":"@s","objective":"wf_gain"},"color":"yellow"},{"text":"　累计 ","color":"white"},{"score":{"name":"@s","objective":"wf_song"},"color":"yellow"},{"text":"　轮回 ","color":"white"},{"score":{"name":"@s","objective":"wf_lives"},"color":"yellow"}]
function wf:fate/announce
function wf:ui/update
playsound minecraft:block.conduit.activate master @s ~ ~ ~ 1 1
