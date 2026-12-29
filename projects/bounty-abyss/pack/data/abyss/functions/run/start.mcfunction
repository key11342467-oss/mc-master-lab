# M1-2: place the 10 world rooms, then spawn the player in the entrance hall
execute in minecraft:overworld run function abyss:world/setup
function abyss:run/reset_scores
scoreboard players operation #run ab_contract = @s ab_contract
function abyss:presence/cleanup
function abyss:verb/reset
function abyss:confirm/reset
function abyss:echo/apply
function abyss:word_altar/apply
scoreboard players set #run ab_room 1
scoreboard players set #run ab_phase 2
scoreboard players set #run ab_act 1
scoreboard players set #run ab_stage 1
scoreboard players set #run ab_newact 1
scoreboard players operation #run ab_class = @s ab_class
function abyss:run/clear_kit
function abyss:run/clear_run_effects
# C4 W3 每日深渊：合并顺序 = 复制 @s ab_contract -> #run ab_contract（C3-2）→ daily/apply → contract/apply（C3-2；恰好一次）→ unlock/apply（W2）→ run/open_draft。
# daily/apply 必须在 clear_run_effects 之后（否则开局轻盈/迟滞被清），且不自行调用 contract/apply。
function abyss:daily/apply
function abyss:contract/apply
execute if score #run ab_class matches 1 run function abyss:kit/blade
execute if score #run ab_class matches 2 run function abyss:kit/ranger
execute if score #run ab_class matches 2 run scoreboard players operation #shot_prev ab_shot = @s ab_shot
execute if score #run ab_class matches 2 run scoreboard players operation #bolt_prev ab_bolt = @s ab_bolt
execute if score #run ab_class matches 2 run function abyss:ranger/start
execute if score #run ab_class matches 1 run tellraw @s [{"text":"[职业] ","color":"gold","bold":true},{"text":"剑士","color":"gold","bold":true},{"text":" · 鱼竿释放震荡波","color":"gray"}]
execute if score #run ab_class matches 2 run tellraw @s [{"text":"[职业] ","color":"gold","bold":true},{"text":"游侠","color":"green","bold":true},{"text":" · 弓射击触发追猎箭 · 弩射击触发穿云箭 · 鱼竿释放箭雨 · ","color":"gray"},{"text":"[ 回风 ]","color":"aqua","bold":true,"clickEvent":{"action":"run_command","value":"/trigger ab_skill set 1"},"hoverEvent":{"action":"show_text","contents":"释放回风：获得箭矢与速度"}}]
execute in minecraft:overworld run tp @s 1917.5 252.0 2093.5 0 0
effect give @s minecraft:instant_health 1 20 true
scoreboard players set @s ab_use 0
scoreboard players set @s ab_gold 0
function abyss:unlock/apply
scoreboard players operation @s ab_death_seen = @s ab_deaths
tag @s add ab_owner
scoreboard objectives setdisplay sidebar ab_hud
function abyss:hud/sidebar_update
function abyss:run/open_draft
function abyss:verb/hint
function abyss:confirm/hint
playsound minecraft:block.beacon.activate master @s ~ ~ ~ 0.6 1.3
