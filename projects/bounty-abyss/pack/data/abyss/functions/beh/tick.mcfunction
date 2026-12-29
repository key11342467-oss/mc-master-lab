# C3-2 行为总扫描（tag=ab_enemy + beh_<key>，节拍复用 #run ab_beat）
execute if score #run ab_beat matches 120 as @e[tag=ab_enemy,tag=beh_leap,tag=!beh_leap_3] at @s if entity @a[tag=ab_owner,distance=5..9] run function abyss:beh/leap
execute if score #run ab_beat matches 240 as @e[tag=ab_enemy,tag=beh_leap,tag=!beh_leap_3] at @s if entity @a[tag=ab_owner,distance=5..9] run function abyss:beh/leap
execute if score #run ab_beat matches 360 as @e[tag=ab_enemy,tag=beh_leap,tag=!beh_leap_3] at @s if entity @a[tag=ab_owner,distance=5..9] run function abyss:beh/leap
execute if score #run ab_beat matches 480 as @e[tag=ab_enemy,tag=beh_leap,tag=!beh_leap_3] at @s if entity @a[tag=ab_owner,distance=5..9] run function abyss:beh/leap
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_leap,tag=!beh_leap_3] at @s if entity @a[tag=ab_owner,distance=5..9] run function abyss:beh/leap
execute if score #run ab_beat matches 60 as @e[tag=ab_enemy,tag=beh_strafe] at @s if entity @a[tag=ab_owner,distance=4..10] run function abyss:beh/strafe
execute if score #run ab_beat matches 120 as @e[tag=ab_enemy,tag=beh_strafe] at @s if entity @a[tag=ab_owner,distance=4..10] run function abyss:beh/strafe_left
execute if score #run ab_beat matches 180 as @e[tag=ab_enemy,tag=beh_strafe] at @s if entity @a[tag=ab_owner,distance=4..10] run function abyss:beh/strafe
execute if score #run ab_beat matches 240 as @e[tag=ab_enemy,tag=beh_strafe] at @s if entity @a[tag=ab_owner,distance=4..10] run function abyss:beh/strafe_left
execute if score #run ab_beat matches 300 as @e[tag=ab_enemy,tag=beh_strafe] at @s if entity @a[tag=ab_owner,distance=4..10] run function abyss:beh/strafe
execute if score #run ab_beat matches 360 as @e[tag=ab_enemy,tag=beh_strafe] at @s if entity @a[tag=ab_owner,distance=4..10] run function abyss:beh/strafe_left
execute if score #run ab_beat matches 420 as @e[tag=ab_enemy,tag=beh_strafe] at @s if entity @a[tag=ab_owner,distance=4..10] run function abyss:beh/strafe
execute if score #run ab_beat matches 480 as @e[tag=ab_enemy,tag=beh_strafe] at @s if entity @a[tag=ab_owner,distance=4..10] run function abyss:beh/strafe_left
execute if score #run ab_beat matches 540 as @e[tag=ab_enemy,tag=beh_strafe] at @s if entity @a[tag=ab_owner,distance=4..10] run function abyss:beh/strafe
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_strafe] at @s if entity @a[tag=ab_owner,distance=4..10] run function abyss:beh/strafe_left
execute if score #run ab_beat matches 80 as @e[tag=ab_enemy,tag=beh_retreat,tag=!beh_done_retreat] at @s if entity @a[tag=ab_owner,distance=..4] run function abyss:beh/retreat
execute if score #run ab_beat matches 160 as @e[tag=ab_enemy,tag=beh_retreat,tag=!beh_done_retreat] at @s if entity @a[tag=ab_owner,distance=..4] run function abyss:beh/retreat
execute if score #run ab_beat matches 240 as @e[tag=ab_enemy,tag=beh_retreat,tag=!beh_done_retreat] at @s if entity @a[tag=ab_owner,distance=..4] run function abyss:beh/retreat
execute if score #run ab_beat matches 320 as @e[tag=ab_enemy,tag=beh_retreat,tag=!beh_done_retreat] at @s if entity @a[tag=ab_owner,distance=..4] run function abyss:beh/retreat
execute if score #run ab_beat matches 400 as @e[tag=ab_enemy,tag=beh_retreat,tag=!beh_done_retreat] at @s if entity @a[tag=ab_owner,distance=..4] run function abyss:beh/retreat
execute if score #run ab_beat matches 480 as @e[tag=ab_enemy,tag=beh_retreat,tag=!beh_done_retreat] at @s if entity @a[tag=ab_owner,distance=..4] run function abyss:beh/retreat
execute if score #run ab_beat matches 560 as @e[tag=ab_enemy,tag=beh_retreat,tag=!beh_done_retreat] at @s if entity @a[tag=ab_owner,distance=..4] run function abyss:beh/retreat
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_retreat,tag=!beh_done_retreat] at @s if entity @a[tag=ab_owner,distance=..4] run function abyss:beh/retreat
execute if score #run ab_beat matches 160 as @e[tag=ab_enemy,tag=beh_call,tag=!beh_done_call] at @s run function abyss:beh/call
execute if score #run ab_beat matches 320 as @e[tag=ab_enemy,tag=beh_call,tag=!beh_done_call] at @s run function abyss:beh/call
execute if score #run ab_beat matches 480 as @e[tag=ab_enemy,tag=beh_call,tag=!beh_done_call] at @s run function abyss:beh/call
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_call,tag=!beh_done_call] at @s run function abyss:beh/call
execute as @e[tag=ab_enemy,tag=beh_low_hp_speed,tag=!beh_done_low_hp_speed] at @s run function abyss:beh/low_hp_speed
execute if score #run ab_beat matches 100 as @e[tag=ab_enemy,tag=beh_rally] at @s run function abyss:beh/rally
execute if score #run ab_beat matches 200 as @e[tag=ab_enemy,tag=beh_rally] at @s run function abyss:beh/rally
execute if score #run ab_beat matches 300 as @e[tag=ab_enemy,tag=beh_rally] at @s run function abyss:beh/rally
execute if score #run ab_beat matches 400 as @e[tag=ab_enemy,tag=beh_rally] at @s run function abyss:beh/rally
execute if score #run ab_beat matches 500 as @e[tag=ab_enemy,tag=beh_rally] at @s run function abyss:beh/rally
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_rally] at @s run function abyss:beh/rally
execute if score #run ab_beat matches 100 as @e[tag=ab_enemy,tag=beh_charge,tag=!beh_charging] at @s if entity @a[tag=ab_owner,distance=6..12] run function abyss:beh/charge
execute if score #run ab_beat matches 200 as @e[tag=ab_enemy,tag=beh_charge,tag=!beh_charging] at @s if entity @a[tag=ab_owner,distance=6..12] run function abyss:beh/charge
execute if score #run ab_beat matches 300 as @e[tag=ab_enemy,tag=beh_charge,tag=!beh_charging] at @s if entity @a[tag=ab_owner,distance=6..12] run function abyss:beh/charge
execute if score #run ab_beat matches 400 as @e[tag=ab_enemy,tag=beh_charge,tag=!beh_charging] at @s if entity @a[tag=ab_owner,distance=6..12] run function abyss:beh/charge
execute if score #run ab_beat matches 500 as @e[tag=ab_enemy,tag=beh_charge,tag=!beh_charging] at @s if entity @a[tag=ab_owner,distance=6..12] run function abyss:beh/charge
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_charge,tag=!beh_charging] at @s if entity @a[tag=ab_owner,distance=6..12] run function abyss:beh/charge
execute if score #run ab_beat matches 160 as @e[tag=ab_enemy,tag=beh_slam] at @s if entity @a[tag=ab_owner,distance=3..6] run function abyss:beh/slam
execute if score #run ab_beat matches 320 as @e[tag=ab_enemy,tag=beh_slam] at @s if entity @a[tag=ab_owner,distance=3..6] run function abyss:beh/slam
execute if score #run ab_beat matches 480 as @e[tag=ab_enemy,tag=beh_slam] at @s if entity @a[tag=ab_owner,distance=3..6] run function abyss:beh/slam
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_slam] at @s if entity @a[tag=ab_owner,distance=3..6] run function abyss:beh/slam
execute as @e[type=minecraft:arrow,tag=ab_beh_arrow] at @s run function abyss:beh/arrow_tick
execute if score #run ab_beat matches 120 as @e[tag=ab_enemy,tag=beh_triple] at @s if entity @a[tag=ab_owner,distance=5..14] run function abyss:beh/triple
execute if score #run ab_beat matches 240 as @e[tag=ab_enemy,tag=beh_triple] at @s if entity @a[tag=ab_owner,distance=5..14] run function abyss:beh/triple
execute if score #run ab_beat matches 360 as @e[tag=ab_enemy,tag=beh_triple] at @s if entity @a[tag=ab_owner,distance=5..14] run function abyss:beh/triple
execute if score #run ab_beat matches 480 as @e[tag=ab_enemy,tag=beh_triple] at @s if entity @a[tag=ab_owner,distance=5..14] run function abyss:beh/triple
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_triple] at @s if entity @a[tag=ab_owner,distance=5..14] run function abyss:beh/triple
execute if score #run ab_beat matches 60 as @e[tag=ab_enemy,tag=beh_guard,tag=!beh_guard_1] at @s run function abyss:beh/guard
execute if score #run ab_beat matches 120 as @e[tag=ab_enemy,tag=beh_guard,tag=!beh_guard_1] at @s run function abyss:beh/guard
execute if score #run ab_beat matches 180 as @e[tag=ab_enemy,tag=beh_guard,tag=!beh_guard_1] at @s run function abyss:beh/guard
execute if score #run ab_beat matches 240 as @e[tag=ab_enemy,tag=beh_guard,tag=!beh_guard_1] at @s run function abyss:beh/guard
execute if score #run ab_beat matches 300 as @e[tag=ab_enemy,tag=beh_guard,tag=!beh_guard_1] at @s run function abyss:beh/guard
execute if score #run ab_beat matches 360 as @e[tag=ab_enemy,tag=beh_guard,tag=!beh_guard_1] at @s run function abyss:beh/guard
execute if score #run ab_beat matches 420 as @e[tag=ab_enemy,tag=beh_guard,tag=!beh_guard_1] at @s run function abyss:beh/guard
execute if score #run ab_beat matches 480 as @e[tag=ab_enemy,tag=beh_guard,tag=!beh_guard_1] at @s run function abyss:beh/guard
execute if score #run ab_beat matches 540 as @e[tag=ab_enemy,tag=beh_guard,tag=!beh_guard_1] at @s run function abyss:beh/guard
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_guard,tag=!beh_guard_1] at @s run function abyss:beh/guard
execute as @e[tag=ab_enemy,tag=beh_guard,tag=beh_guard_1,tag=!beh_guard_2] at @s run function abyss:beh/guard_hp
execute if score #run ab_beat matches 80 as @e[tag=ab_enemy,tag=beh_heal_aura,tag=!beh_heal_aura_3] at @s run function abyss:beh/heal_aura
execute if score #run ab_beat matches 160 as @e[tag=ab_enemy,tag=beh_heal_aura,tag=!beh_heal_aura_3] at @s run function abyss:beh/heal_aura
execute if score #run ab_beat matches 240 as @e[tag=ab_enemy,tag=beh_heal_aura,tag=!beh_heal_aura_3] at @s run function abyss:beh/heal_aura
execute if score #run ab_beat matches 320 as @e[tag=ab_enemy,tag=beh_heal_aura,tag=!beh_heal_aura_3] at @s run function abyss:beh/heal_aura
execute if score #run ab_beat matches 400 as @e[tag=ab_enemy,tag=beh_heal_aura,tag=!beh_heal_aura_3] at @s run function abyss:beh/heal_aura
execute if score #run ab_beat matches 480 as @e[tag=ab_enemy,tag=beh_heal_aura,tag=!beh_heal_aura_3] at @s run function abyss:beh/heal_aura
execute if score #run ab_beat matches 560 as @e[tag=ab_enemy,tag=beh_heal_aura,tag=!beh_heal_aura_3] at @s run function abyss:beh/heal_aura
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_heal_aura,tag=!beh_heal_aura_3] at @s run function abyss:beh/heal_aura
execute as @e[tag=ab_enemy,tag=beh_blink,tag=!beh_blink_2] at @s run function abyss:beh/blink
execute as @e[tag=ab_enemy,tag=beh_cloud,tag=!beh_done_cloud] at @s run function abyss:beh/cloud
execute if score #run ab_beat matches 20 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 40 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 60 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 80 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 100 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 120 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 140 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 160 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 180 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 200 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 220 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 240 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 260 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 280 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 300 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 320 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 340 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 360 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 380 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 400 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 420 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 440 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 460 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 480 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 500 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 520 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 540 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 560 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 580 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_clouding] at @s run function abyss:beh/cloud_hit
execute as @e[tag=ab_enemy,tag=beh_stance,tag=!beh_done_stance] at @s run function abyss:beh/stance
execute if score #run ab_beat matches 120 as @e[tag=ab_enemy,tag=beh_rockfall] at @s if entity @a[tag=ab_owner,distance=..6] run function abyss:beh/rockfall
execute if score #run ab_beat matches 240 as @e[tag=ab_enemy,tag=beh_rockfall] at @s if entity @a[tag=ab_owner,distance=..6] run function abyss:beh/rockfall
execute if score #run ab_beat matches 360 as @e[tag=ab_enemy,tag=beh_rockfall] at @s if entity @a[tag=ab_owner,distance=..6] run function abyss:beh/rockfall
execute if score #run ab_beat matches 480 as @e[tag=ab_enemy,tag=beh_rockfall] at @s if entity @a[tag=ab_owner,distance=..6] run function abyss:beh/rockfall
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_rockfall] at @s if entity @a[tag=ab_owner,distance=..6] run function abyss:beh/rockfall
execute if score #run ab_beat matches 100 as @e[tag=ab_enemy,tag=beh_alley] at @s if entity @a[tag=ab_owner,distance=8..] run function abyss:beh/alley
execute if score #run ab_beat matches 200 as @e[tag=ab_enemy,tag=beh_alley] at @s if entity @a[tag=ab_owner,distance=8..] run function abyss:beh/alley
execute if score #run ab_beat matches 300 as @e[tag=ab_enemy,tag=beh_alley] at @s if entity @a[tag=ab_owner,distance=8..] run function abyss:beh/alley
execute if score #run ab_beat matches 400 as @e[tag=ab_enemy,tag=beh_alley] at @s if entity @a[tag=ab_owner,distance=8..] run function abyss:beh/alley
execute if score #run ab_beat matches 500 as @e[tag=ab_enemy,tag=beh_alley] at @s if entity @a[tag=ab_owner,distance=8..] run function abyss:beh/alley
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_alley] at @s if entity @a[tag=ab_owner,distance=8..] run function abyss:beh/alley
execute if score #run ab_beat matches 100 as @e[tag=ab_enemy,tag=beh_chant] at @s run function abyss:beh/chant
execute if score #run ab_beat matches 200 as @e[tag=ab_enemy,tag=beh_chant] at @s run function abyss:beh/chant
execute if score #run ab_beat matches 300 as @e[tag=ab_enemy,tag=beh_chant] at @s run function abyss:beh/chant
execute if score #run ab_beat matches 400 as @e[tag=ab_enemy,tag=beh_chant] at @s run function abyss:beh/chant
execute if score #run ab_beat matches 500 as @e[tag=ab_enemy,tag=beh_chant] at @s run function abyss:beh/chant
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_chant] at @s run function abyss:beh/chant
execute if score #run ab_beat matches 140 as @e[tag=ab_enemy,tag=beh_candle] at @s if entity @a[tag=ab_owner,distance=4..10] run function abyss:beh/candle
execute if score #run ab_beat matches 280 as @e[tag=ab_enemy,tag=beh_candle] at @s if entity @a[tag=ab_owner,distance=4..10] run function abyss:beh/candle
execute if score #run ab_beat matches 420 as @e[tag=ab_enemy,tag=beh_candle] at @s if entity @a[tag=ab_owner,distance=4..10] run function abyss:beh/candle
execute if score #run ab_beat matches 560 as @e[tag=ab_enemy,tag=beh_candle] at @s if entity @a[tag=ab_owner,distance=4..10] run function abyss:beh/candle
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_candle] at @s if entity @a[tag=ab_owner,distance=4..10] run function abyss:beh/candle
execute if score #run ab_beat matches 160 as @e[tag=ab_enemy,tag=beh_ring] at @s if entity @a[tag=ab_owner,distance=..4] run function abyss:beh/ring
execute if score #run ab_beat matches 320 as @e[tag=ab_enemy,tag=beh_ring] at @s if entity @a[tag=ab_owner,distance=..4] run function abyss:beh/ring
execute if score #run ab_beat matches 480 as @e[tag=ab_enemy,tag=beh_ring] at @s if entity @a[tag=ab_owner,distance=..4] run function abyss:beh/ring
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_ring] at @s if entity @a[tag=ab_owner,distance=..4] run function abyss:beh/ring
execute if score #run ab_beat matches 120 as @e[tag=ab_enemy,tag=beh_stele] at @s if entity @a[tag=ab_owner,distance=..7] run function abyss:beh/stele
execute if score #run ab_beat matches 240 as @e[tag=ab_enemy,tag=beh_stele] at @s if entity @a[tag=ab_owner,distance=..7] run function abyss:beh/stele
execute if score #run ab_beat matches 360 as @e[tag=ab_enemy,tag=beh_stele] at @s if entity @a[tag=ab_owner,distance=..7] run function abyss:beh/stele
execute if score #run ab_beat matches 480 as @e[tag=ab_enemy,tag=beh_stele] at @s if entity @a[tag=ab_owner,distance=..7] run function abyss:beh/stele
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_stele] at @s if entity @a[tag=ab_owner,distance=..7] run function abyss:beh/stele
execute if score #run ab_beat matches 100 as @e[tag=ab_enemy,tag=beh_stillwater] at @s if entity @a[tag=ab_owner,distance=..8] run function abyss:beh/stillwater
execute if score #run ab_beat matches 200 as @e[tag=ab_enemy,tag=beh_stillwater] at @s if entity @a[tag=ab_owner,distance=..8] run function abyss:beh/stillwater
execute if score #run ab_beat matches 300 as @e[tag=ab_enemy,tag=beh_stillwater] at @s if entity @a[tag=ab_owner,distance=..8] run function abyss:beh/stillwater
execute if score #run ab_beat matches 400 as @e[tag=ab_enemy,tag=beh_stillwater] at @s if entity @a[tag=ab_owner,distance=..8] run function abyss:beh/stillwater
execute if score #run ab_beat matches 500 as @e[tag=ab_enemy,tag=beh_stillwater] at @s if entity @a[tag=ab_owner,distance=..8] run function abyss:beh/stillwater
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_stillwater] at @s if entity @a[tag=ab_owner,distance=..8] run function abyss:beh/stillwater
execute as @e[tag=ab_enemy,tag=beh_final_pressure,tag=!beh_done_final_pressure] at @s run function abyss:beh/final_pressure
execute if score #run ab_beat matches 100 as @e[tag=ab_enemy,tag=beh_volley] at @s if entity @a[tag=ab_owner,distance=6..14] run function abyss:beh/volley
execute if score #run ab_beat matches 200 as @e[tag=ab_enemy,tag=beh_volley] at @s if entity @a[tag=ab_owner,distance=6..14] run function abyss:beh/volley
execute if score #run ab_beat matches 300 as @e[tag=ab_enemy,tag=beh_volley] at @s if entity @a[tag=ab_owner,distance=6..14] run function abyss:beh/volley
execute if score #run ab_beat matches 400 as @e[tag=ab_enemy,tag=beh_volley] at @s if entity @a[tag=ab_owner,distance=6..14] run function abyss:beh/volley
execute if score #run ab_beat matches 500 as @e[tag=ab_enemy,tag=beh_volley] at @s if entity @a[tag=ab_owner,distance=6..14] run function abyss:beh/volley
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_volley] at @s if entity @a[tag=ab_owner,distance=6..14] run function abyss:beh/volley
execute if score #run ab_beat matches 60 as @e[tag=ab_enemy,tag=beh_kite] at @s run function abyss:beh/kite
execute if score #run ab_beat matches 120 as @e[tag=ab_enemy,tag=beh_kite] at @s run function abyss:beh/kite
execute if score #run ab_beat matches 180 as @e[tag=ab_enemy,tag=beh_kite] at @s run function abyss:beh/kite
execute if score #run ab_beat matches 240 as @e[tag=ab_enemy,tag=beh_kite] at @s run function abyss:beh/kite
execute if score #run ab_beat matches 300 as @e[tag=ab_enemy,tag=beh_kite] at @s run function abyss:beh/kite
execute if score #run ab_beat matches 360 as @e[tag=ab_enemy,tag=beh_kite] at @s run function abyss:beh/kite
execute if score #run ab_beat matches 420 as @e[tag=ab_enemy,tag=beh_kite] at @s run function abyss:beh/kite
execute if score #run ab_beat matches 480 as @e[tag=ab_enemy,tag=beh_kite] at @s run function abyss:beh/kite
execute if score #run ab_beat matches 540 as @e[tag=ab_enemy,tag=beh_kite] at @s run function abyss:beh/kite
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_kite] at @s run function abyss:beh/kite
execute if score #run ab_beat matches 120 as @e[tag=ab_enemy,tag=beh_crush] at @s if entity @a[tag=ab_owner,distance=..2.5] run function abyss:beh/crush
execute if score #run ab_beat matches 240 as @e[tag=ab_enemy,tag=beh_crush] at @s if entity @a[tag=ab_owner,distance=..2.5] run function abyss:beh/crush
execute if score #run ab_beat matches 360 as @e[tag=ab_enemy,tag=beh_crush] at @s if entity @a[tag=ab_owner,distance=..2.5] run function abyss:beh/crush
execute if score #run ab_beat matches 480 as @e[tag=ab_enemy,tag=beh_crush] at @s if entity @a[tag=ab_owner,distance=..2.5] run function abyss:beh/crush
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_crush] at @s if entity @a[tag=ab_owner,distance=..2.5] run function abyss:beh/crush
execute if score #run ab_beat matches 140 as @e[tag=ab_enemy,tag=beh_stomp] at @s if entity @a[tag=ab_owner,distance=..3] run function abyss:beh/stomp
execute if score #run ab_beat matches 280 as @e[tag=ab_enemy,tag=beh_stomp] at @s if entity @a[tag=ab_owner,distance=..3] run function abyss:beh/stomp
execute if score #run ab_beat matches 420 as @e[tag=ab_enemy,tag=beh_stomp] at @s if entity @a[tag=ab_owner,distance=..3] run function abyss:beh/stomp
execute if score #run ab_beat matches 560 as @e[tag=ab_enemy,tag=beh_stomp] at @s if entity @a[tag=ab_owner,distance=..3] run function abyss:beh/stomp
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_stomp] at @s if entity @a[tag=ab_owner,distance=..3] run function abyss:beh/stomp
execute if score #run ab_beat matches 100 as @e[tag=ab_enemy,tag=beh_pounce] at @s if entity @a[tag=ab_owner,distance=6..10] run function abyss:beh/pounce
execute if score #run ab_beat matches 200 as @e[tag=ab_enemy,tag=beh_pounce] at @s if entity @a[tag=ab_owner,distance=6..10] run function abyss:beh/pounce
execute if score #run ab_beat matches 300 as @e[tag=ab_enemy,tag=beh_pounce] at @s if entity @a[tag=ab_owner,distance=6..10] run function abyss:beh/pounce
execute if score #run ab_beat matches 400 as @e[tag=ab_enemy,tag=beh_pounce] at @s if entity @a[tag=ab_owner,distance=6..10] run function abyss:beh/pounce
execute if score #run ab_beat matches 500 as @e[tag=ab_enemy,tag=beh_pounce] at @s if entity @a[tag=ab_owner,distance=6..10] run function abyss:beh/pounce
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_pounce] at @s if entity @a[tag=ab_owner,distance=6..10] run function abyss:beh/pounce
execute if score #run ab_beat matches 120 as @e[tag=ab_enemy,tag=beh_whirl] at @s if entity @a[tag=ab_owner,distance=..2.5] run function abyss:beh/whirl
execute if score #run ab_beat matches 240 as @e[tag=ab_enemy,tag=beh_whirl] at @s if entity @a[tag=ab_owner,distance=..2.5] run function abyss:beh/whirl
execute if score #run ab_beat matches 360 as @e[tag=ab_enemy,tag=beh_whirl] at @s if entity @a[tag=ab_owner,distance=..2.5] run function abyss:beh/whirl
execute if score #run ab_beat matches 480 as @e[tag=ab_enemy,tag=beh_whirl] at @s if entity @a[tag=ab_owner,distance=..2.5] run function abyss:beh/whirl
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_whirl] at @s if entity @a[tag=ab_owner,distance=..2.5] run function abyss:beh/whirl
execute if score #run ab_beat matches 140 as @e[tag=ab_enemy,tag=beh_decay_touch] at @s if entity @a[tag=ab_owner,distance=..3] run function abyss:beh/decay_touch
execute if score #run ab_beat matches 280 as @e[tag=ab_enemy,tag=beh_decay_touch] at @s if entity @a[tag=ab_owner,distance=..3] run function abyss:beh/decay_touch
execute if score #run ab_beat matches 420 as @e[tag=ab_enemy,tag=beh_decay_touch] at @s if entity @a[tag=ab_owner,distance=..3] run function abyss:beh/decay_touch
execute if score #run ab_beat matches 560 as @e[tag=ab_enemy,tag=beh_decay_touch] at @s if entity @a[tag=ab_owner,distance=..3] run function abyss:beh/decay_touch
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_decay_touch] at @s if entity @a[tag=ab_owner,distance=..3] run function abyss:beh/decay_touch
execute if score #run ab_beat matches 120 as @e[tag=ab_enemy,tag=beh_fireball] at @s if entity @a[tag=ab_owner,distance=6..16] run function abyss:beh/fireball
execute if score #run ab_beat matches 240 as @e[tag=ab_enemy,tag=beh_fireball] at @s if entity @a[tag=ab_owner,distance=6..16] run function abyss:beh/fireball
execute if score #run ab_beat matches 360 as @e[tag=ab_enemy,tag=beh_fireball] at @s if entity @a[tag=ab_owner,distance=6..16] run function abyss:beh/fireball
execute if score #run ab_beat matches 480 as @e[tag=ab_enemy,tag=beh_fireball] at @s if entity @a[tag=ab_owner,distance=6..16] run function abyss:beh/fireball
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_fireball] at @s if entity @a[tag=ab_owner,distance=6..16] run function abyss:beh/fireball
execute if score #run ab_beat matches 60 as @e[tag=ab_enemy,tag=beh_shadow_strike,tag=!beh_done_shadow_strike] at @s if entity @a[tag=ab_owner,distance=9..] run function abyss:beh/shadow_strike
execute if score #run ab_beat matches 160 as @e[tag=ab_enemy,tag=beh_shadow_strike] at @s if entity @a[tag=ab_owner,distance=9..] run function abyss:beh/shadow_strike
execute if score #run ab_beat matches 320 as @e[tag=ab_enemy,tag=beh_shadow_strike] at @s if entity @a[tag=ab_owner,distance=9..] run function abyss:beh/shadow_strike
execute if score #run ab_beat matches 480 as @e[tag=ab_enemy,tag=beh_shadow_strike] at @s if entity @a[tag=ab_owner,distance=9..] run function abyss:beh/shadow_strike
execute if score #run ab_beat matches 0 as @e[tag=ab_enemy,tag=beh_shadow_strike] at @s if entity @a[tag=ab_owner,distance=9..] run function abyss:beh/shadow_strike
