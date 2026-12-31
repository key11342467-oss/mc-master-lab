scoreboard objectives add wf_tide trigger
scoreboard objectives add wf_help trigger
scoreboard objectives add wf_song dummy
scoreboard objectives add wf_lives dummy
scoreboard objectives add wf_fate dummy
scoreboard objectives add wf_pend dummy
scoreboard objectives add wf_hp dummy
scoreboard objectives add wf_state dummy
scoreboard objectives add wf_tmp dummy
scoreboard objectives add wf_const dummy
scoreboard objectives add wf_life_ticks dummy
scoreboard objectives add wf_unlock dummy
scoreboard objectives add wf_gain dummy
scoreboard objectives add wf_deaths deathCount
scoreboard objectives add wf_lvl level
scoreboard objectives add wf_show dummy {"text":"鲸落 · Whale Fall","color":"aqua"}
scoreboard players add #lock wf_state 0
scoreboard players add #dir wf_state 0
scoreboard players add #now wf_tmp 0
scoreboard players set #c5 wf_const 5
scoreboard objectives setdisplay sidebar wf_show
execute as @a run scoreboard players enable @s wf_tide
execute as @a run scoreboard players enable @s wf_help
