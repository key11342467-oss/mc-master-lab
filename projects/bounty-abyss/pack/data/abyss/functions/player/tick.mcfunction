execute unless score @s ab_class matches 1.. run scoreboard players set @s ab_class 1
execute unless score @s ab_marks matches 0.. run scoreboard players add @s ab_marks 0
execute unless score @s ab_vita matches 0.. run scoreboard players add @s ab_vita 0
execute unless score @s ab_death_seen matches 0.. run scoreboard players operation @s ab_death_seen = @s ab_deaths
execute unless score @s ab_codex_count matches 0.. run scoreboard players add @s ab_codex_count 0
execute unless score @s ab_codex_e matches 0.. run scoreboard players add @s ab_codex_e 0
execute unless score @s ab_codex_z matches 0.. run scoreboard players add @s ab_codex_z 0
execute unless score @s ab_codex_b matches 0.. run scoreboard players add @s ab_codex_b 0
execute unless score @s ab_codex_r matches 0.. run scoreboard players add @s ab_codex_r 0
execute unless score @s ab_codex_v matches 0.. run scoreboard players add @s ab_codex_v 0
execute unless score @s ab_stele_read matches 0.. run scoreboard players add @s ab_stele_read 0
execute unless score @s ab_unlock_mask matches 0.. run scoreboard players add @s ab_unlock_mask 0
execute unless score @s ab_daily_best matches 0.. run scoreboard players add @s ab_daily_best 0
execute unless score @s ab_daily_bestd matches 0.. run scoreboard players add @s ab_daily_bestd 0
execute unless score @s ab_daily_today matches 0.. run scoreboard players add @s ab_daily_today 0
execute unless score @s ab_daily_day matches 0.. run scoreboard players add @s ab_daily_day 0
execute unless score @s ab_daily_clear matches 0.. run scoreboard players add @s ab_daily_clear 0
execute unless score @s ab_ct_offer1 matches 0.. run scoreboard players add @s ab_ct_offer1 0
execute unless score @s ab_ct_offer2 matches 0.. run scoreboard players add @s ab_ct_offer2 0
execute unless score @s ab_ct_offer3 matches 0.. run scoreboard players add @s ab_ct_offer3 0
execute unless entity @s[tag=ab_init] run function abyss:player/init
execute if score #run ab_quiet matches 1 if entity @s[tag=ab_owner] run function abyss:stele/quiet_greet
function abyss:player/triggers
