execute if score @s wf_song matches 3.. unless score @s wf_unlock matches 1.. run function wf:unlock/tier1
execute if score @s wf_song matches 8.. unless score @s wf_unlock matches 2.. run function wf:unlock/tier2
execute if score @s wf_song matches 15.. unless score @s wf_unlock matches 3.. run function wf:unlock/tier3
execute if score @s wf_song matches 25.. unless score @s wf_unlock matches 4.. run function wf:unlock/tier4
