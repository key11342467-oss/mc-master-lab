scoreboard players set @s wf_unlock 3
tellraw @s [{"text":"[鲸歌] ","color":"aqua","bold":true},{"text":"解锁 ","color":"gold"},{"text":"归潮者之足","color":"yellow","bold":true},{"text":"（永久速度 I）","color":"gray"}]
tellraw @s {"text":"潮水的节奏留在你的脚上。","color":"gray","italic":true}
playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 1
