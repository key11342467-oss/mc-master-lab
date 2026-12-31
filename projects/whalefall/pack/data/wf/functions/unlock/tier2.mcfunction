scoreboard players set @s wf_unlock 2
tellraw @s [{"text":"[鲸歌] ","color":"aqua","bold":true},{"text":"解锁 ","color":"gold"},{"text":"肺的记忆","color":"yellow","bold":true},{"text":"（永久水下呼吸）","color":"gray"}]
tellraw @s {"text":"海不再呛你。它开始认得你了。","color":"gray","italic":true}
playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 1
