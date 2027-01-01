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
scoreboard objectives add wf_forge trigger
scoreboard objectives add wf_blow trigger
scoreboard objectives add wf_stay trigger
scoreboard objectives add wf_again trigger
scoreboard objectives add wf_kills dummy
scoreboard objectives add wf_ending dummy
scoreboard objectives add wf_bless dummy
scoreboard objectives add wf_fid dummy
scoreboard objectives add wf_boss_hp dummy
scoreboard objectives add wf_show dummy {"text":"鲸落 · Whale Fall","color":"aqua"}
scoreboard players add #lock wf_state 0
scoreboard players add #dir wf_state 0
scoreboard players add #boss wf_state 0
scoreboard players add #boss wf_fid 0
scoreboard players add #now wf_tmp 0
scoreboard players set #c5 wf_const 5
scoreboard players set #c300 wf_const 300
scoreboard players add #hp wf_boss_hp 0
scoreboard players add #pct wf_boss_hp 0
bossbar add wf:whale {"text":"鲸灵","color":"aqua"}
bossbar set wf:whale color blue
bossbar set wf:whale style notched_10
bossbar set wf:whale max 100
bossbar set wf:whale value 100
bossbar set wf:whale visible false
scoreboard objectives setdisplay sidebar wf_show
execute as @a run scoreboard players enable @s wf_tide
execute as @a run scoreboard players enable @s wf_help
execute as @a run scoreboard players enable @s wf_forge
execute as @a run scoreboard players enable @s wf_blow
