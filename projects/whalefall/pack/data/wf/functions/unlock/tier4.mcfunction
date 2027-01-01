scoreboard players set @s wf_unlock 4
tellraw @s [{"text":"[鲸歌] ","color":"aqua","bold":true},{"text":"解锁 ","color":"gold"},{"text":"鲸歌的呼唤","color":"yellow","bold":true},{"text":"（终局线索 · 鲸歌号角）","color":"gray"}]
tellraw @s {"text":"你听见了深海里巨鲸的呼唤……集齐 4 枚鲸歌残片（沉船、海底废墟、埋藏宝藏），用 /trigger wf_forge 铸成鲸歌号角，去深海吹响它。","color":"gray","italic":true}
playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 1
