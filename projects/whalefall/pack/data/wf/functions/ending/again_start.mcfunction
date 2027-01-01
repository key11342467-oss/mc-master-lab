scoreboard players set @s wf_ending 2
tellraw @s [{"text":"[鲸落] ","color":"aqua","bold":true},{"text":"你选择再落潮一次。海应了一声——+5 鲸歌。","color":"white"}]
scoreboard players add @s wf_song 5
function wf:ui/update
function wf:ritual/begin
