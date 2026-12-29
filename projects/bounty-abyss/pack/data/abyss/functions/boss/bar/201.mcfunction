bossbar set abyss:boss name {"text":"烈焰君王","color":"red"}
bossbar set abyss:boss color red
bossbar set abyss:boss style notched_10
execute unless score #run ab_contract matches 2 unless score #run ab_contract matches 5 run bossbar set abyss:boss max 120
execute if score #run ab_contract matches 2 run bossbar set abyss:boss max 150
execute if score #run ab_contract matches 5 run bossbar set abyss:boss max 156
bossbar set abyss:boss players @a[tag=ab_owner]
bossbar set abyss:boss visible true
