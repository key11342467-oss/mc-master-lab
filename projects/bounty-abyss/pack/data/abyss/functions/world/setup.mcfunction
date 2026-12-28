# Place the 10 first-act rooms (operator command; safe to re-run).
# Marker entities are the gate triggers walked into in phase 6 (see gen_world.GATES).
execute in minecraft:overworld run kill @e[type=minecraft:marker,tag=ab_gate]
execute in minecraft:overworld run place template abyss:rooms/camp 1856 251 2080
execute in minecraft:overworld run place template abyss:rooms/entrance 1904 251 2080
execute in minecraft:overworld run place template abyss:rooms/combat_a 1952 251 2080
execute in minecraft:overworld run place template abyss:rooms/combat_b 2000 251 2080
execute in minecraft:overworld run place template abyss:rooms/fork 2048 251 2080
execute in minecraft:overworld run place template abyss:rooms/elite 2048 251 2032
execute in minecraft:overworld run place template abyss:rooms/rest 2048 251 1984
execute in minecraft:overworld run place template abyss:rooms/event 2048 251 1936
execute in minecraft:overworld run place template abyss:rooms/shop 2048 251 1888
execute in minecraft:overworld run place template abyss:rooms/boss 2096 251 1888
execute in minecraft:overworld run summon minecraft:marker 1869.5 252.0 2105.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 1917.5 252.0 2081.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 1917.5 252.0 2105.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 1965.5 252.0 2081.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 1965.5 252.0 2105.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2013.5 252.0 2081.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2013.5 252.0 2105.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2061.5 252.0 2081.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2073.5 252.0 2093.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2061.5 252.0 2105.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2049.5 252.0 2093.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2061.5 252.0 2033.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2061.5 252.0 2057.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2061.5 252.0 1985.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2061.5 252.0 2009.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2061.5 252.0 1937.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2061.5 252.0 1961.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2061.5 252.0 1889.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2061.5 252.0 1913.5 {Tags:["ab_gate"]}
execute in minecraft:overworld run summon minecraft:marker 2109.5 252.0 1913.5 {Tags:["ab_gate"]}
