scoreboard players set @s wf_unlock 4
tellraw @s [{"text":"[鲸歌] ","color":"aqua","bold":true},{"text":"解锁 ","color":"gold"},{"text":"鲸歌的呼唤","color":"yellow","bold":true},{"text":"（终局线索（后续内容））","color":"gray"}]
tellraw @s {"text":"你听见了深海里巨鲸的呼唤……（终局将在后续版本开放）","color":"gray","italic":true}
playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 1
