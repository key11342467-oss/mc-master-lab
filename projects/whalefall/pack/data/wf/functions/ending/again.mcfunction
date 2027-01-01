scoreboard players set @s wf_again 0
scoreboard players enable @s wf_again
execute if score @s wf_ending matches 1.. run tellraw @s [{"text":"[鲸落] ","color":"aqua","bold":true},{"text":"这一次的结局已经选过了；等下一次鲸灵胜利后再选。","color":"gray"}]
execute if score @s wf_ending matches 0 run function wf:ending/again_do
