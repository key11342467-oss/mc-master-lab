scoreboard players set @s wf_unlock 1
tellraw @s [{"text":"[鲸歌] ","color":"aqua","bold":true},{"text":"解锁 ","color":"gold"},{"text":"记忆的潮汐 I","color":"yellow","bold":true},{"text":"（永久生命提升 I）","color":"gray"}]
tellraw @s {"text":"您听见了鲸歌，记起如何多承受一口潮水。","color":"gray","italic":true}
playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 1
