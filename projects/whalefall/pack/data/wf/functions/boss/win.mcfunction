scoreboard players set #boss wf_state 0
bossbar set wf:whale visible false
tag @s remove wf_fighter
scoreboard players set @s wf_fid 0
scoreboard players add @s wf_kills 1
scoreboard players set @s wf_ending 0
scoreboard players add @s wf_song 3
scoreboard players set @s wf_gain 3
give @s minecraft:heart_of_the_sea{whalefall:"heart",CustomModelData:103,display:{Name:'{"text":"鲸灵之心","color":"gold","bold":true,"italic":false}',Lore:['{"text":"鲸灵沉回海沟前，留在你掌心的那一小片海。","color":"gray","italic":false}']}} 1
title @s times 10 80 30
title @s title {"text":"鲸灵归海","color":"aqua","bold":true}
title @s subtitle {"text":"它的歌，有一半留在了你心里。","color":"gray"}
tellraw @s [{"text":"[鲸落] ","color":"aqua","bold":true},{"text":"鲸灵沉回海沟，留下【鲸灵之心】与 +3 鲸歌。","color":"white"}]
tellraw @s [{"text":"[结局] ","color":"gold","bold":true},{"text":"海在等你的回答：","color":"white"},{"text":"[ 留下 ]","color":"green","bold":true,"clickEvent":{"action":"run_command","value":"/trigger wf_stay"}},{"text":" 或 ","color":"white"},{"text":"[ 再落潮一次 ]","color":"aqua","bold":true,"clickEvent":{"action":"run_command","value":"/trigger wf_again"}}]
scoreboard players enable @s wf_stay
scoreboard players enable @s wf_again
function wf:unlock/announce
function wf:ui/update
playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 1
